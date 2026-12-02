"""Usuario de la sonda DQ56 para el panel Q1 histórico de nueve fotos."""

from contextlib import ExitStack
from hashlib import sha256
import gc
from pathlib import Path
from time import perf_counter

from run_gb10_ats_probe import check_gb10, cuda_alias, read_only_mapping
from run_qwen3_gb10_load_worker import checkpoint_layout
from probe_qwen3_safetensors_dropbehind import BLOCK_BYTES, RWF_DONTCACHE, read_exact
from research.dq_pilot_gb10_runtime_v1 import TransformersGB10Backend, load_and_validate_request
from research.dq_pilot_e1_multivisual import ADAPTIVE
from scripts.dq_gb10_verified_shards import verified_shards
from scripts.prepare_dq_pilot52_visual import file_digest, native_bytes, publish, read, require
from src.tfg_phase0.dialogue_vpr_phase_trace import DialoguePhaseTrace


def checked_packet(packet):
    from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest

    request, fingerprint = load_and_validate_request(packet / "request.json")
    manifest = load_runtime_manifest(packet / "runtime.json")
    panel = read(packet / "panel.json")
    require(request["round_index"] == 0 and request["visual_profile"] == ADAPTIVE
            and not request.get("automatic_abstention") and len(request["images"]) == 9
            and panel["image_count"] == panel["minimum_images"] == 9 and panel["candidate_count"] == 10
            and request["processor_expectation"]["input_tokens"] == 3236
            and file_digest((Path(manifest.checkpoint_root) / "atlas-checkpoint-manifest.json").read_bytes())
            == manifest.checkpoint_manifest_sha256, "Entrada histórica Q1 o checkpoint divergente")
    return request, fingerprint, manifest


def verified_payloads(shards, manifest, phase):
    buf = memoryview(bytearray(BLOCK_BYTES))
    for expected in manifest["shards"]:
        name = expected["filename"]
        shard = shards[name]
        digest = sha256()
        end = expected["size_bytes"]
        for offset in range(0, end, BLOCK_BYTES):
            shard.check_lease()
            view = buf[:min(BLOCK_BYTES, end - offset)]
            read_exact(shard.stream.fileno(), view, offset, RWF_DONTCACHE)
            digest.update(view)
        shard.check()
        require(digest.hexdigest() == expected["sha256"], "SHA-256 de shard DQ-Pilot divergente")
        phase("shard_verified", shard=name)


def current_name(key):
    if key.startswith("visual."):
        return "model." + key
    if key.startswith("model."):
        return "model.language_model." + key.removeprefix("model.")
    return key


def load_mapper(torch, model, shards, layout, mappings, owners, *, rename=current_name, tensors=729):
    expected = {rename(name): shape for rows in layout.values() for name, shape, _, _ in rows}
    require(expected == {key: tuple(tensor.shape) for key, tensor in model.named_parameters()}
            and len(expected) == tensors, "Formas o traducción de claves divergentes")
    allocated = torch.cuda.memory_allocated()
    for filename, shard in shards.items():
        shard.check()
        base = read_only_mapping(mappings, shard.stream.fileno(), shard.info[2])
        for key, shape, offset, _ in layout[filename]:
            alias, owner = cuda_alias(torch, base + offset, shape)
            owners.append(owner)
            require(alias.data_ptr() == base + offset and alias.is_cuda and alias.dtype == torch.bfloat16,
                    "Tensor DQ-Pilot no respaldado por su shard BF16")
            parent, _, leaf = rename(key).rpartition(".")
            model.get_submodule(parent).register_parameter(leaf, torch.nn.Parameter(alias, requires_grad=False))
    require(allocated == torch.cuda.memory_allocated(), "Asignaciones CUDA inesperadas durante el mapeo")


def materialize_rope(torch, model):
    visual = model.model.visual.rotary_pos_emb
    visual.inv_freq = 1.0 / (visual.theta ** (torch.arange(
        0, visual.dim, 2, dtype=torch.float32, device="cuda:0",
    ) / visual.dim))
    text = model.model.language_model.rotary_emb
    text.inv_freq, text.attention_scaling = text.compute_default_rope_parameters(text.config, device="cuda:0")
    text.original_inv_freq = text.inv_freq.clone()
    require(len(dict(model.named_buffers())) == 3
            and all(item.dtype == torch.float32 and item.is_cuda for item in model.buffers()),
            "Buffers RoPE fuera de contrato")


def encode_images_sequentially(original, pixel_values, image_grid_thw, **kwargs):
    """Return the same ordered pooler outputs with one image in the encoder at a time."""
    from transformers.modeling_outputs import BaseModelOutputWithPooling

    patch_counts = image_grid_thw.prod(-1).tolist()
    embeddings = []
    for pixels, grid in zip(pixel_values.split(patch_counts), image_grid_thw.split(1), strict=True):
        (embedding,) = original(pixels, grid, **kwargs).pooler_output
        embeddings.append(embedding)
    return BaseModelOutputWithPooling(pooler_output=tuple(embeddings))


def dq_ats_q1(packet, output, operation_sha, trace, *, sequential_vision=False):
    import torch
    import transformers
    from transformers import AutoConfig, AutoProcessor, Qwen2_5_VLForConditionalGeneration
    from research.dq_pilot_gb10_runtime_v1 import project_flexible_round
    from research.dq_pilot_gb10_runtime_v1 import GENERATION

    request, request_sha, spec = checked_packet(packet)
    require(torch.__version__ == spec.versions.torch and transformers.__version__ == spec.versions.transformers
            and torch.version.cuda == spec.versions.cuda_build, "Runtime DQ-Pilot divergente")
    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    checkpoint = Path(spec.checkpoint_root)
    checkpoint_manifest = read(checkpoint / "atlas-checkpoint-manifest.json")
    phase = DialoguePhaseTrace(output / "phase-resources.jsonl", operation_sha)
    backend = TransformersGB10Backend(model_root=checkpoint, runtime_manifest=spec)
    backend.ats_adaptive_cuda = True
    backend.torch = torch
    started = perf_counter()
    with verified_shards(checkpoint, checkpoint_manifest, probe_only=True) as shards, ExitStack() as mappings:
        verified_payloads(shards, checkpoint_manifest, phase.mark)
        layout = checkpoint_layout(checkpoint, shards)
        config = AutoConfig.from_pretrained(checkpoint, local_files_only=True)
        config._attn_implementation = "sdpa"
        config.dtype = torch.bfloat16
        backend.processor = AutoProcessor.from_pretrained(checkpoint, local_files_only=True)
        with torch.device("meta"):
            backend.model = Qwen2_5_VLForConditionalGeneration(config).eval()
        check_gb10(torch, trace)
        torch.cuda.reset_peak_memory_stats()
        owners = []
        handles = {}
        try:
            load_mapper(torch, backend.model, shards, layout, mappings, owners)
            materialize_rope(torch, backend.model)
            load_seconds = perf_counter() - started
            phase.mark("weights_mapped", tensors=len(owners), load_seconds=load_seconds)
            require(backend.processor.tokenizer.pad_token_id == GENERATION["pad_token_id"],
                    "Tokenizer histórico divergente")

            def begin():
                handles.update(phase.instrument(backend.model))
                phase.mark("generation_started")

            if sequential_vision:
                core = backend.model.model
                original = core.get_image_features

                def features(pixel_values, image_grid_thw, **kwargs):
                    result = encode_images_sequentially(original, pixel_values, image_grid_thw, **kwargs)
                    torch.cuda.synchronize(0)
                    before = torch.cuda.memory_reserved(0)
                    torch.cuda.empty_cache()
                    phase.mark("vision_cache_released", images=len(result.pooler_output),
                               reserved_before_bytes=before, reserved_after_bytes=torch.cuda.memory_reserved(0),
                               allocated_bytes=torch.cuda.memory_allocated(0))
                    return result

                core.get_image_features = features

            backend.on_model_generate = begin
            backend.on_first_token = lambda: phase.mark("first_token")
            try:
                result = backend.generate(request=request, request_root=packet)
            finally:
                if sequential_vision:
                    del core.get_image_features
                    del original, core
            phase.mark("generation_finished", reason=result["termination_reason"], generated_tokens=result["generated_tokens"])
            raw = result.pop("raw_output")
            publish(output / "raw.private.json", native_bytes({"raw": raw, "request_sha256": request_sha}))
            require(result["termination_reason"] in {"eos_or_stop_token", "question_block_closed"},
                    "La pregunta no terminó bajo el contrato histórico")
            checked = project_flexible_round(raw, request=request, request_sha256=request_sha)
            publish(output / "question.json", native_bytes({
                "source": "dq_pilot", "request_sha256": request_sha, "question": checked["public_question"],
                "generation": result, "load_seconds": load_seconds, "ground_truth_used": False,
            }))
        finally:
            for handle in handles.values():
                handle.remove()
            torch.cuda.synchronize()
            backend.model = backend.processor = None
            gc.collect()
        require(all(owner[-1] == [True] for owner in owners), "Referencias DQ activas al desmontar")
        for shard in shards.values():
            shard.check()
    phase.mark("references_released")
    return dict(load_seconds=load_seconds, tensors=729, weights_bytes=sum(row[3] for rows in layout.values() for row in rows),
                cuda_weight_allocator_delta=0, request_sha256=request_sha,
                sequential_vision=sequential_vision, first_token_ms=result["time_to_first_token_ms"],
                generation_ms=result["generation_ms"],
                output_tokens=result["generated_tokens"], generations=1, forwards=None,
                question_sha256=file_digest((output / "question.json").read_bytes()),
                dq_phase_sha256=file_digest((output / "phase-resources.jsonl").read_bytes()))
