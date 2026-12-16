"""Generación textual Qwen ATS con los contratos nativos de E0–E3 y F5.3."""

from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from time import monotonic

from scripts.dq_pilot32_e0_contract import GEN
from scripts.prepare_dq_pilot52_visual import digest, read, require

ROOT = Path(__file__).resolve().parents[1]
F53_SOURCE = ROOT.with_name(f"{ROOT.name}-maplibre-pgx")
DECODER_CODE = F53_SOURCE / "scripts/run_osm_extraction_supervised.py"
TEXT_PREFILL_MLP_TOKENS = 256


def decoder_module(path=DECODER_CODE):
    spec = spec_from_file_location("ats_f53_decoder", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def decoder_assets(root, code=DECODER_CODE):
    decoder = decoder_module(code)
    observed = digest(decoder.decoder_assets(root))
    require(observed == decoder.DECODER_ASSETS_SHA256, "Decodificador F5.3 distinto del perfil sellado")
    return observed


def arguments(expected, decoder_root=None, decoder_code=DECODER_CODE):
    from scripts.run_dq_qwen_cpu_worker import GENERATION_KEYS
    from src.tfg_phase0 import qwen_cartographic_blocks as blocks

    inp = expected["input"]
    if decoder_root is None:
        blocks.validate_input(inp, stage=expected["stage"])
        config = blocks.generation_config(GEN, inp)
    else:
        from src.tfg_phase0 import f53_budgeted_contract as bounded
        from src.tfg_phase0 import f53_selector_contract as selector

        decoder = decoder_module(decoder_code)
        require(inp["constrained_decoding"] == decoder.CONSTRAINED_DECODING
                and inp["native_format"] in {"f53-compact-literal-v1", selector.FORMAT, *bounded.VERSIONS.values()}
                and digest(inp["native_schema"]) == inp["native_schema_sha256"],
                "Contrato nativo F5.3 divergente")
        if inp["native_format"] in bounded.VERSIONS.values():
            require(expected.get("f53_independent_runtime") is not None
                    and bounded.VERSIONS.get(inp["prompt_version"]) == inp["native_format"]
                    and inp["native_schema"] == bounded.schema_for(
                        inp["native_base_schema"], inp["native_observations"], inp["generation"]["max_new_tokens"],
                        native_format=inp["native_format"]),
                    "Contrato de presupuesto F5.3 divergente")
        if inp["native_format"] == selector.FORMAT:
            require(expected.get("f53_independent_runtime") is not None, "El selector F5.3 requiere sello independiente")
            selector.validate_selection_input(inp)
        config = {**GEN, "max_new_tokens": inp["generation"]["max_new_tokens"]}
    return config, {key: config[key] for key in GENERATION_KEYS}


def f53_static_cache_spec(input_tokens, max_new_tokens):
    require(type(input_tokens) is int and input_tokens > 0
            and type(max_new_tokens) is int and max_new_tokens > 0,
            "Longitud de caché F5.3 incompatible")
    return {"implementation": "static", "max_cache_len": input_tokens + max_new_tokens,
            "input_tokens": input_tokens, "disable_compile": True}


def f53_tokenization(inputs, size):
    ids, mask = inputs["input_ids"], inputs["attention_mask"]
    require(tuple(ids.shape) == tuple(mask.shape) == (1, size) and mask.eq(1).all().item(),
            "F5.3 requiere una sola secuencia sin relleno")
    return digest(ids[0].tolist())


def f53_constraint(tokenizer, inp, decoder_code=DECODER_CODE):
    import transformers.tokenization_utils as tokenizer_utils
    from transformers import PreTrainedTokenizerBase
    from src.tfg_phase0 import f53_budgeted_contract as bounded

    if not hasattr(tokenizer_utils, "PreTrainedTokenizerBase"):
        tokenizer_utils.PreTrainedTokenizerBase = PreTrainedTokenizerBase
    if inp["native_format"] in bounded.VERSIONS.values():
        return bounded.constraint(bounded.ascii_tokenizer_data(tokenizer), inp)
    return decoder_module(decoder_code).compact_prefix(tokenizer, inp["native_schema"])


def generate(torch, model, tokenizer, expected, trace, *, decoder_root=None, static_cache=None,
             decoder_code=DECODER_CODE, installed_decoder=False, completion_receipt=None):
    from transformers import StoppingCriteria, StoppingCriteriaList
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize
    from src.tfg_phase0.qwen_cartographic_blocks import completion_telemetry

    inp = expected["input"]
    config, kwargs = arguments(expected, decoder_root, decoder_code)
    inputs, size = tokenize(tokenizer, {"prompt": inp["prompt"], "generation": config})
    constraint = None
    if decoder_root is not None:
        if not installed_decoder:
            sys.path.insert(0, str(decoder_root))
        constraint = f53_constraint(tokenizer, inp, decoder_code)
        kwargs["prefix_allowed_tokens_fn"] = constraint
    active_fidelity = expected.get("cartographic_fidelity")
    if active_fidelity is not None:
        from src.tfg_phase0 import qwen_cartographic_normalization as textual

        binding = textual.format_binding(inp["request"])
        require(decoder_root is None and active_fidelity["format"] == binding,
                "Gramática contextual divergente")
        if "input_tokens" in active_fidelity:
            require(active_fidelity["input_tokens"] == size
                    and active_fidelity["input_ids_sha256"] == f53_tokenization(inputs, size),
                    "Tokens del E0 de referencia divergentes")
        textual_constraint = textual.constrained.constraint(textual.constrained.tokenizer_data(tokenizer),
                                                            textual.grammar(inp["request"]))
        kwargs["prefix_allowed_tokens_fn"] = textual_constraint
    if static_cache is not None:
        from transformers import StaticCache

        require(decoder_root is not None and
                static_cache == f53_static_cache_spec(size, config["max_new_tokens"]),
                "La caché estática requiere el paquete F5.3 y su longitud sellada")
        token_sha256 = f53_tokenization(inputs, size)
        require(expected.get("f53_input_ids_sha256", token_sha256) == token_sha256,
                "Los tokens efectivos F5.3 difieren del plan")
        capacity = static_cache["max_cache_len"]
        require(capacity <= model.config.max_position_embeddings
                and model.generation_config.use_cache is not False
                and model.generation_config.cache_implementation is None,
                "El modelo no admite la caché estática F5.3 sellada")
        kwargs["past_key_values"] = StaticCache(config=model.config, max_cache_len=capacity)
        kwargs.update(use_cache=True, disable_compile=True)
        trace("generation_cache_selected", **static_cache)
    if prefill_tokens := expected.get("text_prefill_mlp_tokens"):
        from run_qwen3_gb10_load_worker import block_prefill_mlp
        from transformers.models.qwen3.modeling_qwen3 import Qwen3MLP

        modules = [layer.mlp for layer in model.model.layers]
        require(active_fidelity is not None and prefill_tokens == TEXT_PREFILL_MLP_TOKENS
                and modules and all(type(module) is Qwen3MLP and not module.training for module in modules),
                "Bloques MLP fuera del perfil Qwen textual BF16")
        for module in modules:
            block_prefill_mlp(module, torch, tokens=prefill_tokens)
        trace("text_prefill_mlp_blocked", tokens=prefill_tokens)
    inputs = inputs.to("cuda:0")
    first = None

    class FirstToken(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            nonlocal first
            if first is None:
                torch.cuda.synchronize()
                first = monotonic()
                trace("first_token")
            return False

    trace("prefill_start", input_tokens=size)
    started = monotonic()
    with torch.inference_mode():
        generated = model.generate(**inputs, **kwargs, stopping_criteria=StoppingCriteriaList([FirstToken()]))
        torch.cuda.synchronize()
    finished = monotonic()
    completion = generated[0, size:].tolist()
    raw = tokenizer.decode(completion, skip_special_tokens=True, clean_up_tokenization_spaces=False)
    telemetry = completion_telemetry(completion, eos_ids=config["eos_token_id"], limit=config["max_new_tokens"])
    forbidden = {tokenizer.convert_tokens_to_ids(tag) for tag in ("<think>", "</think>")}
    reasoning = sorted(forbidden.intersection(completion))
    if constraint is not None:
        from lmformatenforcer.exceptions import LMFormatEnforcerException

        try:
            parser = f53_parser_state(constraint.token_enforcer, inputs["input_ids"][0].tolist(),
                                      completion, telemetry["eos_token_id"], config["eos_token_id"])
        except (LMFormatEnforcerException, ValueError, TypeError, KeyError) as error:
            parser = {"parser_can_end": None, "parser_eos_ids_allowed": [], "observed_eos_allowed": False,
                      "parser_error_type": type(error).__name__}
        validation = f53_json_status(raw, inp["native_schema"], inp=inp)
        if completion_receipt is not None:
            completion_receipt({
                **telemetry, **parser, **validation, "raw_output": raw, "generated_ids": completion,
                "finish_reason": {"eos": "stop", "token_limit": "length", "other": "other"}[telemetry["stop_reason"]],
                "first_token_observed": first is not None, "forbidden_token_ids": reasoning,
                "input_tokens": size, "max_new_tokens": config["max_new_tokens"], "static_cache": static_cache,
                "eos_ids_configured": config["eos_token_id"],
                "decoder_eos_token_id": constraint.token_enforcer.eos_token_id,
                "last_token_id": completion[-1] if completion else None,
                "forced_eos_token_id": model.generation_config.forced_eos_token_id,
                "native_schema_sha256": inp["native_schema_sha256"],
                "generation_seconds": finished - started,
                "ttft_seconds": first - started if first is not None else None,
            })
        require(parser["parser_can_end"] and parser["observed_eos_allowed"]
                and validation["json_validation"] == "valid", "Terminación F5.3 fuera del contrato nativo")
    format_proof = {}
    if active_fidelity is not None:
        format_proof = {**binding, **f53_parser_state(textual_constraint.token_enforcer, inputs["input_ids"][0].tolist(),
                                                     completion, telemetry["eos_token_id"], config["eos_token_id"]),
                        "stop_reason": telemetry["stop_reason"]}
        if completion_receipt is not None:
            completion_receipt({**telemetry, **format_proof, "raw_output": raw})
        textual.verify_format(inp["request"], raw, format_proof)
    require(first is not None and telemetry["stop_reason"] == "eos" and not reasoning,
            "La generación Qwen CUDA no terminó con una salida nativa completa")
    trace("generation_finished", input_tokens=size, generated_tokens=len(completion),
          generation_seconds=finished - started, ttft_seconds=first - started)
    return dict(raw_output=raw, input_tokens=size, generation_seconds=finished - started,
                ttft_seconds=first - started, **telemetry, forwards=None, generations=1,
                **({"text_prefill_mlp_tokens": prefill_tokens} if prefill_tokens else {}),
                **({"format_proof": format_proof} if format_proof else {}),
                **({"static_cache": static_cache, "input_ids_sha256": token_sha256}
                   if static_cache is not None else {}))


def f53_parser_state(enforcer, input_ids, completion, eos, eos_ids):
    prefix = input_ids + (completion[:-1] if eos is not None else completion)
    allowed = enforcer.get_allowed_tokens(prefix).allowed_tokens
    state = enforcer.prefix_states[tuple(prefix)]
    return {"parser_can_end": state.parser.can_end(),
            "parser_eos_ids_allowed": [token for token in eos_ids if token in allowed],
            "observed_eos_allowed": eos is not None and eos in allowed}


def f53_json_status(raw, schema, *, inp=None):
    from jsonschema import ValidationError
    from src.tfg_phase0.f53_budgeted_contract import OutputError

    try:
        validate_f53_json(raw, schema, inp=inp)
    except json.JSONDecodeError as error:
        return {"json_validation": "syntax_error", "json_error_offset": error.pos}
    except ValidationError as error:
        return {"json_validation": "schema_error", "json_error_path": list(error.absolute_path)}
    except OutputError as error:
        return {"json_validation": "compact_contract_error", "json_error_code": str(error)}
    except ValueError as error:
        return {"json_validation": "compact_contract_error", "json_error_type": type(error).__name__}
    return {"json_validation": "valid"}


def validate_f53_json(raw, schema, *, inp=None):
    from jsonschema import Draft202012Validator
    from src.tfg_phase0.compact_osm_extraction import expand_compact_output
    from src.tfg_phase0 import f53_budgeted_contract as bounded
    from src.tfg_phase0 import f53_selector_contract as selector

    if inp is not None and inp.get("native_format") == selector.FORMAT:
        return selector.validate_selection_output(raw, schema)
    if inp is not None and inp.get("native_format") in bounded.VERSIONS.values():
        return expand_compact_output(bounded.to_compact(raw, inp), inp["native_base_schema"])
    Draft202012Validator(schema).validate(json.loads(raw))
    return expand_compact_output(raw, schema)


def f53_reference(packet):
    from research.dq_pilot_stage_lease_v1 import StageLease

    sealed = read(packet / "pending.json")
    expected, plan = sealed["expected"], sealed["plan"]
    key = digest(expected)
    terminal = read(packet / "inbox/terminals" / f"{expected['operation_id']}.json")
    decision = read(packet / "state" / key / "decision.json")
    release = read(StageLease.for_host().root / f"{key}.release.json")
    receipt = read(packet / "execution/worker-cpu.json")
    result = read(packet / "execution/result.json")["result"]
    require(expected["component"] == "qwen" and expected["ground_truth_used"] is False
            and expected["input_sha256"] == digest(expected["input"])
            and plan["operation_sha256"] == key and decision["terminal"] == terminal
            and terminal["status"] == "SUCCEEDED" and terminal["result"] == result
            and decision["postflight"]["policy_compliant"] is True
            and release["terminal_sha256"] == digest(terminal)
            and release["cgroup_state"] == "removed"
            and receipt["result_sha256"] == digest(result)
            and receipt["device"] == "cpu" and receipt["dtype"] == "bfloat16"
            and receipt["stop_reason"] == "eos", "Referencia CPU F5.3 sin admisión y liberación verificadas")
    return expected, result["raw_output"], receipt, key


def compare_f53(torch, model, tokenizer, packet, decoder_root, trace, *, static_cache=None):
    from src.tfg_phase0.compact_osm_extraction import expand_compact_output

    expected, raw_cpu, archived, key = f53_reference(packet)
    result = generate(torch, model, tokenizer, expected, trace, decoder_root=decoder_root,
                      static_cache=static_cache)
    schema = expected["input"]["native_schema"]
    result.update(cpu_reference_sha256=key,
                  same_raw=result["raw_output"] == raw_cpu,
                  same_expanded=expand_compact_output(result["raw_output"], schema) == expand_compact_output(raw_cpu, schema),
                  cpu_generation_seconds=archived["inference_ms"] / 1000)
    require(result["input_tokens"] == archived["input_tokens"], "Entrada F5.3 tokenizada distinta del archivo CPU")
    return result
