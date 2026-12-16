"""Muestreo acotado de DQ-Pilot, incorporado por bytes al worker de desarrollo.

Una llamada produce dos secuencias. El caché se limita a ese lote,
sin estado compartido con otras operaciones ni persistencia en disco.
"""


def _identical_chunk(torch, value, n, dim):
    if value.size(dim) % n:
        raise ValueError("Expansión no divisible por el número de alternativas")
    rows = value.chunk(n, dim=dim)
    if len(rows) != n or not all(torch.equal(rows[0], row) for row in rows[1:]):
        raise ValueError("Los prefijos no son idénticos")
    return rows[0]


class _Prefix:
    """Observa la expansión de Transformers y, si se autoriza, comparte el prefill."""

    def __init__(self, torch, n, share):
        self.torch, self.n, self.share = torch, n, share
        self.stats = {"shared": share, "visual_calls": 0, "prefill_calls": 0}
        self.prefilling = False

    def before(self, module, args, data):
        ids = data["input_ids"]
        cache = data["past_key_values"]
        if args or ids.size(0) != self.n:
            raise ValueError("Entrada de lote incompatible")
        if cache.get_seq_length():
            if ids.size(1) != 1 or data.get("pixel_values") is not None:
                raise ValueError("Decodificación incremental divergente")
            self.stats["decode_steps"] = self.stats.get("decode_steps", 0) + 1
            return
        if self.stats["prefill_calls"]:
            raise ValueError("Prefijo repetido dentro de la misma generación")
        self.prefilling = True
        self.stats.update(prefill_calls=1, expanded_images=len(data["image_grid_thw"]),
                          expanded_rows=ids.size(0), prompt_tokens=ids.size(1))
        reduced = dict(data)
        for key, value in data.items():
            if not self.torch.is_tensor(value):
                continue
            if key not in {"input_ids", "position_ids", "mm_token_type_ids", "attention_mask",
                           "token_type_ids", "pixel_values", "image_grid_thw"}:
                raise ValueError("Tensor de prefijo desconocido " + key)
            dim = 1 if key == "position_ids" and value.ndim == 3 else 0
            first = _identical_chunk(self.torch, value, self.n, dim)
            if self.share:
                reduced[key] = first
        self.stats["prefill_rows"] = reduced["input_ids"].size(0)
        return args, reduced

    def after(self, module, args, output):
        if not self.prefilling:
            return
        self.prefilling = False
        cache = output.past_key_values
        self.stats["kv_in"] = list(cache.layers[0].keys.shape)
        if self.share:
            if output.logits.size(0) != 1 or self.stats["kv_in"][0] != 1:
                raise ValueError("La caché de prefijo requiere una única fila")
            cache.batch_repeat_interleave(self.n)
            output.logits = output.logits.repeat_interleave(self.n, dim=0)
        for layer in cache.layers:
            for tensor in (layer.keys, layer.values):
                if tensor.size(0) != self.n or tensor.stride(0) == 0:
                    raise ValueError("Ramas KV sin almacenamiento independiente")
        self.stats["kv_out"] = list(cache.layers[0].keys.shape)
        if cache.get_seq_length() != self.stats["prompt_tokens"]:
            raise ValueError("Longitud incorrecta del prefijo KV")

    def visual(self, *args):
        self.stats["visual_calls"] += 1


class _Branches:
    """Separa el estado de cada decodificador y su frontera de cierre."""

    def __init__(self, torch, masks, stops, timer, eos):
        self.torch, self.masks, self.stops = torch, masks, stops
        self.timer, self.eos = timer, eos
        self.ends = [None] * len(stops)
        self.count = 0

    def put(self, value):
        self.count += 1
        if self.count == 1:
            self.timer.put(value)
            return
        tokens = value.reshape(-1).tolist()
        self.timer.put(value.reshape(-1)[:1])
        for i, (mask, token) in enumerate(zip(self.masks, tokens, strict=True)):
            if self.ends[i] is None:
                mask.observe(token)

    def end(self):
        self.timer.end()

    def logits(self, input_ids, scores):
        if len(input_ids) != len(self.masks):
            raise ValueError("Lote inesperado")
        for i, mask in enumerate(self.masks):
            if self.ends[i] is None:
                scores[i:i+1] = mask(input_ids[i:i+1], scores[i:i+1])
        return scores

    def stop(self, input_ids, scores, **kwargs):
        for i, stop in enumerate(self.stops):
            if self.ends[i] is None and (input_ids[i, -1].item() in self.eos
                                         or stop(input_ids[i:i+1], scores, **kwargs).item()):
                self.ends[i] = input_ids.shape[1] - stop.prompt_tokens
        return self.torch.tensor([end is not None for end in self.ends], device=input_ids.device)


def sample_branches(backend, inputs, request, mask, stop, timer, config, project, host_error, sha, request_hash):
    from copy import copy
    from time import perf_counter
    from transformers import StoppingCriteriaList, LogitsProcessorList
    from research.dq_pilot_question_stop import QUESTION_CLOSED
    from src.tfg_phase0 import dq_flexible_abstention as termination

    torch, model = backend.torch, backend.model
    n = config["num_return_sequences"]
    if (backend.execution_device.split(":")[0] != "cuda" or n != 2 or mask.catalogue is not None
            or request["question_recovery"]["retry"] is not None or not config["do_sample"]
            or request["generation"] != config or not torch.is_inference_mode_enabled()):
        raise ValueError("Perfil ajeno al ensayo de dos alternativas propias en GB10")
    timer.on_generated_token = None
    other = copy(mask)
    other.output = bytearray()
    rows = _Branches(torch, [mask, other], [stop, copy(stop)], timer, config["eos_token_ids"])
    prefix = _Prefix(torch, n, config["share_prefill"])
    handles = [
        model.register_forward_pre_hook(prefix.before, with_kwargs=True),
        model.register_forward_hook(prefix.after),
        model.model.visual.register_forward_pre_hook(prefix.visual),
    ]
    try:
        torch.manual_seed(config["seed"])
        started = perf_counter()
        sequences = model.generate(
            **inputs, **{key: config[key] for key in ("do_sample", "temperature", "top_p", "top_k",
                "num_return_sequences", "num_beams", "max_new_tokens", "repetition_penalty",
                "pad_token_id", "use_cache")}, eos_token_id=config["eos_token_ids"],
            streamer=rows, return_dict_in_generate=False,
            logits_processor=LogitsProcessorList([rows.logits]),
            stopping_criteria=StoppingCriteriaList([rows.stop]),
        )
        torch.cuda.synchronize(0)
        duration = (perf_counter() - started) * 1000
    finally:
        for handle in handles:
            handle.remove()
    size = inputs.input_ids.shape[1]
    if (sequences.shape[0] != n or not sequences.is_cuda or
            prefix.stats["visual_calls"] != len(request["images"]) * prefix.stats["prefill_rows"]):
        raise ValueError("La ejecución visual no coincide con el perfil")
    candidates, raw_outputs = [], []
    for i, stopper in enumerate(rows.stops):
        tokens = sequences[i, size:].tolist()
        end = rows.ends[i] or len(tokens)
        if any(t != config["pad_token_id"] for t in tokens[end:]):
            raise ValueError("Datos tras el final de una alternativa")
        tokens = tokens[:end]
        raw = backend.processor.decode(tokens, skip_special_tokens=True, clean_up_tokenization_spaces=False)
        reason = "maximum_new_tokens"
        if stopper.matched_at == end:
            reason = QUESTION_CLOSED
            if not raw.endswith(stopper.token_overhang):
                raise ValueError("Frontera divergente")
            raw = raw.removesuffix(stopper.token_overhang)
        elif tokens[-1] in config["eos_token_ids"]:
            reason = "eos_or_stop_token"
        raw_outputs.append(raw)
        detail = dict(index=i, raw_sha256=sha(raw.encode()), generated_tokens=end, termination_reason=reason,
                      exact_repeat_masked_steps=rows.masks[i].masked_steps,
                      termination_evidence=termination.termination_evidence(
                          backend.processor.tokenizer, tokens, eos_ids=config["eos_token_ids"],
                          pad_id=config["pad_token_id"], maximum=config["max_new_tokens"],
                          stopper=stopper, reason=reason))
        try:
            if reason == "maximum_new_tokens":
                raise host_error(["native_output:termination_incomplete"])
            detail["question"] = project(raw, request=request, request_sha256=request_hash)["public_question"]
        except host_error as error:
            detail.update(question=None, issues=list(error.reasons))
        candidates.append(detail)
    # La proyección nativa solo expresa el formato. Ambas pasan a la
    # revisión independiente después de la liberación del worker.
    index = next((i for i, item in enumerate(candidates) if item["question"]), 0)
    return dict(raw_output=raw_outputs[index], input_tokens=size, generation_ms=duration,
                time_to_first_token_ms=(timer.first_token_at - started)*1000 if timer.first_token_at else None,
                tokens_per_second=sum(c["generated_tokens"] for c in candidates) * 1000 / duration,
                alternatives=candidates, prefix_measurement=prefix.stats, projection_index=index,
                **{k: candidates[index][k] for k in ("generated_tokens", "termination_reason",
                                                     "termination_evidence", "exact_repeat_masked_steps")})
