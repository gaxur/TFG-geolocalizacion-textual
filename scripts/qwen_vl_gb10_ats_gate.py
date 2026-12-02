"""Gate visual V4 sobre la entrada CPU archivada, con pesos ATS y sin cambios semánticos."""

from contextlib import ExitStack
import gc
from pathlib import Path
from time import perf_counter

from dq_gb10_ats_q1 import load_mapper, materialize_rope, verified_payloads
from run_gb10_ats_probe import check_gb10
from run_qwen3_gb10_load_worker import checkpoint_layout
from scripts.dq_gb10_verified_shards import verified_shards
from scripts.prepare_dq_pilot52_visual import file_digest, read, require
from src.tfg_phase0.dialogue_vpr_phase_trace import DialoguePhaseTrace

ROOT = Path(__file__).resolve().parents[1]
QUALITY_CODE = ROOT.with_name(f"{ROOT.name}-maplibre-pgx") / "src/tfg_phase0/visual_quality_gate.py"
MODEL = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"


def checked_gate(packet):
    expected = read(packet / "pending.json")["expected"]
    policy = read(packet / "inputs/quality-policy.json")["quality_model"]
    archived = read(packet / "out/run.json")["quality"]["attempts"]
    require(len(archived) == 1 and expected["ground_truth_used"] is False
            and expected["model"] == {"model_id": MODEL, "revision": REVISION}
            and policy["model_id"] == MODEL and policy["revision"] == REVISION
            and (policy["dtype"], policy["attention"]) == ("bfloat16", "sdpa")
            and policy["generation"] == {"do_sample": False, "max_new_tokens": 48, "batch_size": 1},
            "Identidad del gate histórico divergente")
    photo = packet / "inputs/photo.jpg"
    require(file_digest(photo.read_bytes()) == archived[0]["image_sha256"], "Foto distinta del gate CPU")
    checkpoint = Path(expected["model_path"]).resolve(strict=True)
    names = sorted(set(read(checkpoint / "model.safetensors.index.json")["weight_map"].values()))
    require(names == [f"model-{index:05d}-of-00004.safetensors" for index in range(1, 5)],
            "Shards visuales incompatibles")
    return photo, checkpoint, {
        "shards": [{"filename": name, "size_bytes": (checkpoint / name).stat().st_size, "sha256": digest}
                   for name, digest in zip(names, policy["weight_sha256"], strict=True)],
    }, archived[0]["quality_decision"]


def vlm_ats_gate(packet, output, operation_sha, trace):
    import torch
    from transformers import AutoConfig, AutoProcessor, GenerationConfig, PreTrainedTokenizerBase, Qwen3VLForConditionalGeneration
    from importlib import import_module

    import_module("transformers.tokenization_utils").PreTrainedTokenizerBase = PreTrainedTokenizerBase
    from lmformatenforcer import RegexParser
    from lmformatenforcer.integrations.transformers import build_transformers_prefix_allowed_tokens_fn
    from PIL import Image
    from research.dq_pilot_gb10_runtime_v1 import _FirstTokenTimer
    from src import tfg_phase0

    tfg_phase0.__path__.insert(0, str(QUALITY_CODE.parent))
    from src.tfg_phase0.visual_quality_gate import (
        parse_quality_decision, quality_generation_pattern, quality_prompt, validate_generated_quality,
    )

    torch.set_num_threads(8)
    torch.set_num_interop_threads(1)
    photo, checkpoint, manifest, expected_decision = checked_gate(packet)
    phase = DialoguePhaseTrace(output / "phase-resources.jsonl", operation_sha)
    phase.mark("checkpoint_verification_started")
    with verified_shards(checkpoint, manifest, probe_only=True) as shards, ExitStack() as mappings:
        verified_payloads(shards, manifest, phase.mark)
        phase.mark("checkpoint_verification_finished")
        started = perf_counter()
        layout = checkpoint_layout(checkpoint, shards)
        config = AutoConfig.from_pretrained(checkpoint, local_files_only=True)
        config.dtype = torch.bfloat16
        config._attn_implementation = "sdpa"
        processor = AutoProcessor.from_pretrained(checkpoint, local_files_only=True)
        with torch.device("meta"):
            model = Qwen3VLForConditionalGeneration(config).eval()
        model.generation_config = GenerationConfig.from_pretrained(checkpoint, local_files_only=True)
        check_gb10(torch, trace)
        torch.cuda.reset_peak_memory_stats()
        owners, hooks = [], {}
        try:
            load_mapper(torch, model, shards, layout, mappings, owners, rename=lambda key: key, tensors=750)
            materialize_rope(torch, model)
            load_seconds = perf_counter() - started
            phase.mark("weights_mapped", tensors=len(owners), load_seconds=load_seconds)
            with Image.open(photo) as original, original.convert("RGB") as image:
                messages = [{"role": "user", "content": [
                    {"type": "image", "image": image}, {"type": "text", "text": quality_prompt()},
                ]}]
                inputs = processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                       return_dict=True, return_tensors="pt").to("cuda:0")
            prefix = build_transformers_prefix_allowed_tokens_fn(processor.tokenizer, RegexParser(quality_generation_pattern()))
            hooks.update(phase.instrument(model))
            timer = _FirstTokenTimer(perf_counter, lambda: phase.mark("first_token"))
            phase.mark("generation_started")
            started = perf_counter()
            with torch.inference_mode():
                generated = model.generate(**inputs, max_new_tokens=48, do_sample=False,
                                           prefix_allowed_tokens_fn=prefix, streamer=timer)
                torch.cuda.synchronize()
            duration = perf_counter() - started
            token_ids = generated[0, inputs.input_ids.shape[1]:].tolist()
            raw = processor.tokenizer.decode(token_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
            validate_generated_quality(raw, eos_reached=bool(token_ids and token_ids[-1] == processor.tokenizer.eos_token_id))
            verdict = parse_quality_decision(raw)
            phase.mark("generation_finished", reason="eos", generated_tokens=len(token_ids))
            require(verdict["decision"] == expected_decision
                    and (expected_decision != "ACCEPT" or verdict["reason_codes"] == ["USABLE_SCENE"]),
                    "El gate CUDA y su referencia CPU discrepan")
            require(timer.first_token_at is not None, "TTFT del gate no registrado")
            ttft_seconds = timer.first_token_at - started
            peak = torch.cuda.max_memory_allocated()
            del generated, inputs
        finally:
            for handle in hooks.values():
                handle.remove()
            torch.cuda.synchronize()
            del model
            gc.collect()
        require(all(owner[-1] == [True] for owner in owners), "Referencias VLM activas al desmontar")
        for shard in shards.values():
            shard.check()
    phase.mark("references_released")
    return dict(tensors=len(owners), cuda_weight_allocator_delta=0, cuda_peak_allocated=peak,
                photo_sha256=file_digest(photo.read_bytes()), gate_equal=True, native_gate=raw,
                generations=1, forwards=None, load_seconds=load_seconds, generation_seconds=duration,
                ttft_seconds=ttft_seconds, tokens=len(token_ids), tokens_per_second=len(token_ids) / duration,
                vlm_phase_sha256=file_digest((output / "phase-resources.jsonl").read_bytes()))
