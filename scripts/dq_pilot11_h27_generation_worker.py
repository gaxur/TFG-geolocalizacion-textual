#!/usr/bin/env python3
"""Una carga y una generación DQ-Pilot H27; sin retries, answerer o retrieval."""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import platform
import sys
import threading
import time
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dq_pilot_zero_shot_v1 import DQPilotHostError, parse_native_output, validate_native_question  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, document: dict) -> None:
    payload = json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise RuntimeError("output preexistente")
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(payload)
    os.chmod(temporary, 0o644)
    temporary.replace(path)


def monitor_memory(process, stop: threading.Event, samples: list[dict]) -> None:
    import psutil
    import torch

    while not stop.is_set():
        memory = psutil.virtual_memory()
        samples.append({
            "monotonic_s": time.monotonic(),
            "process_rss_bytes": process.memory_info().rss,
            "host_available_bytes": memory.available,
            "cuda_allocated_bytes": torch.cuda.memory_allocated(0),
            "cuda_reserved_bytes": torch.cuda.memory_reserved(0),
        })
        stop.wait(0.1)


class FirstTokenTimer:
    """Streamer sin output: distingue el put inicial del prompt y el primer token."""

    def __init__(self) -> None:
        self.put_calls = 0
        self.first_generated_monotonic: float | None = None
        self.ended = False

    def put(self, value) -> None:
        self.put_calls += 1
        if self.put_calls == 2 and self.first_generated_monotonic is None:
            self.first_generated_monotonic = time.perf_counter()

    def end(self) -> None:
        self.ended = True


def validate_chain(args, *, require_approved: bool) -> tuple[dict, dict, dict, dict]:
    runtime = json.loads(args.runtime.read_text(encoding="utf-8"))
    checkpoint = json.loads((args.model_root / "atlas-checkpoint-manifest.json").read_text(encoding="utf-8"))
    request = json.loads((args.request_root / "request.json").read_text(encoding="utf-8"))
    authorization = json.loads(args.authorization.read_text(encoding="utf-8"))
    expected = {
        "contract_version": "dq-pilot11-h27-generation-authorization-v1",
        "runtime_sha256": sha256(args.runtime),
        "checkpoint_manifest_sha256": sha256(args.model_root / "atlas-checkpoint-manifest.json"),
        "request_sha256": sha256(args.request_root / "request.json"),
        "blind_package_sha256": sha256(args.request_root / "blind/package.json"),
        "private_lineage_sha256": sha256(args.request_root / "private-lineage.json"),
        "worker_sha256": sha256(Path(__file__)),
        "model_loads": 1,
        "generate_calls": 1,
        "queries": 1,
        "dialogue_rounds": 1,
        "images": 4,
        "do_sample": False,
        "num_beams": 1,
        "max_new_tokens": 1024,
        "automatic_retries": 0,
        "fallbacks": 0,
        "training": False,
        "answerer_permitted": False,
        "cmpl_permitted": False,
        "ct2l_e1_permitted": False,
        "network_permitted": False,
        "downloads_permitted": False,
        "one_shot": True,
        "reusable": False,
        "authorization_consumed": False,
    }
    for key, value in expected.items():
        if authorization.get(key) != value:
            raise SystemExit(f"autorización incompatible: {key}")
    if require_approved and (authorization.get("approved") is not True or authorization.get("gpu_authorized") is not True):
        raise SystemExit("generación GPU no autorizada")
    if authorization.get("model_root") != str(args.model_root) or authorization.get("request_root") != str(args.request_root):
        raise SystemExit("roots no autorizados")
    if runtime.get("status") != "CPU_RUNTIME_PREPARED_GPU_NOT_AUTHORIZED" or checkpoint.get("status") != "CHECKPOINT_WEIGHTS_COMPLETE_SHA256_VERIFIED_SAFETENSORS_VALID":
        raise SystemExit("runtime/checkpoint incompatible")
    if request.get("query_id") != "H27" or request["constraints"] != {"answerer_used": False, "cmpl_used": False, "coordinates_sent": False, "description_language": "es", "ground_truth_used": False, "native_stop_supported": False, "question_templates_used": False, "ranks_sent": False, "scores_sent": False, "translation_performed": False}:
        raise SystemExit("request H27 incompatible")
    if [row["image_ref"] for row in request["images"]] != ["I1", "I2", "I3", "I4"]:
        raise SystemExit("orden H27 incompatible")
    for row in request["images"]:
        path = args.request_root / "blind" / row["logical_path"]
        if not path.is_file() or path.is_symlink() or sha256(path) != row["sha256"] or path.stat().st_size != row["size_bytes"]:
            raise SystemExit("imagen H27 incompatible")
    for shard in checkpoint["shards"]:
        path = args.model_root / shard["filename"]
        if not path.is_file() or path.is_symlink() or path.stat().st_size != shard["size_bytes"]:
            raise SystemExit("shard incompatible")
    return runtime, checkpoint, request, authorization


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--request-root", type=Path, required=True)
    parser.add_argument("--outcome-schema", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    runtime, checkpoint, request, authorization = validate_chain(args, require_approved=not args.validate_only)
    if args.output_root.exists():
        raise SystemExit("output-root preexistente")
    if args.validate_only:
        print(json.dumps({"status": "VALIDATION_PASS_NO_GPU", "model_loads": 0, "generate_calls": 0, "images": 4, "inferences": 0}, sort_keys=True))
        return 0

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import psutil
    import torch
    import transformers
    from PIL import Image
    from transformers import AutoConfig, AutoProcessor, Qwen2_5_VLForConditionalGeneration

    if not torch.cuda.is_available() or torch.cuda.device_count() != 1:
        raise SystemExit("se requiere exactamente una GPU CUDA visible")
    process = psutil.Process()
    memory_before = psutil.virtual_memory()
    rss_before = process.memory_info().rss
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats(0)
    memory_samples: list[dict] = []
    stop_monitor = threading.Event()
    monitor = threading.Thread(target=monitor_memory, args=(process, stop_monitor, memory_samples), daemon=True)
    monitor.start()
    model = processor = inputs = output = None
    warnings_captured = []
    load_ms = processor_ms = generation_ms = None
    try:
        config = AutoConfig.from_pretrained(args.model_root, local_files_only=True)
        config._attn_implementation = "sdpa"
        processor = AutoProcessor.from_pretrained(args.model_root, local_files_only=True)
        load_started = time.perf_counter()
        with warnings.catch_warnings(record=True) as warning_records:
            warnings.simplefilter("always")
            with torch.inference_mode():
                model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
                    args.model_root, config=config, local_files_only=True, dtype=torch.bfloat16,
                    attn_implementation="sdpa", device_map={"": "cuda:0"}, low_cpu_mem_usage=True,
                    use_safetensors=True,
                )
            warnings_captured.extend({"stage": "load", "category": row.category.__name__, "message": str(row.message)[:1000]} for row in warning_records)
        torch.cuda.synchronize(0)
        load_ms = (time.perf_counter() - load_started) * 1000
        model.eval()

        images = {}
        for row in request["images"]:
            with Image.open(args.request_root / "blind" / row["logical_path"]) as image:
                images[row["image_ref"]] = image.convert("RGB").copy()
        messages = []
        image_order = []
        for message in request["native_messages"]:
            if isinstance(message["content"], str):
                messages.append(message)
                continue
            content = []
            for item in message["content"]:
                if item["type"] == "image":
                    image_order.append(item["image_ref"])
                    content.append({"type": "image", "image": images[item["image_ref"]]})
                else:
                    content.append(item)
            messages.append({"role": message["role"], "content": content})
        processor_started = time.perf_counter()
        inputs = processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="pt")
        processor_ms = (time.perf_counter() - processor_started) * 1000
        for image in images.values():
            image.close()
        expected_grids = [[1, 54, 74], [1, 54, 74], [1, 54, 74], [1, 36, 74]]
        if image_order != ["I1", "I2", "I3", "I4"] or inputs.image_grid_thw.tolist() != expected_grids or int(inputs.input_ids.shape[1]) != 3967:
            raise RuntimeError("processor H27 divergente antes de generate")
        inputs = inputs.to("cuda:0")

        streamer = FirstTokenTimer()
        generation_started = time.perf_counter()
        with warnings.catch_warnings(record=True) as warning_records:
            warnings.simplefilter("always")
            with torch.inference_mode():
                output = model.generate(
                    **inputs,
                    do_sample=False,
                    num_beams=1,
                    max_new_tokens=1024,
                    streamer=streamer,
                    return_dict_in_generate=True,
                )
            warnings_captured.extend({"stage": "generate", "category": row.category.__name__, "message": str(row.message)[:1000]} for row in warning_records)
        torch.cuda.synchronize(0)
        generation_finished = time.perf_counter()
        generation_ms = (generation_finished - generation_started) * 1000
        input_length = int(inputs.input_ids.shape[1])
        generated_ids = output.sequences[0, input_length:].detach().cpu().tolist()
        raw = processor.decode(generated_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
        eos_ids = {151645, 151643}
        termination = "eos_or_stop_token" if generated_ids and generated_ids[-1] in eos_ids else "maximum_new_tokens" if len(generated_ids) >= 1024 else "generation_completed_without_known_stop"
        raw_doc = {
            "schema_version": "1.0", "contract_version": "dq-pilot11-h27-raw-v1",
            "request_sha256": sha256(args.request_root / "request.json"), "raw_output": raw,
            "raw_output_sha256": hashlib.sha256(raw.encode()).hexdigest(), "generated_token_ids": generated_ids,
            "generated_tokens": len(generated_ids), "input_tokens": input_length,
            "last_token_id": generated_ids[-1] if generated_ids else None, "termination_reason": termination,
            "streamer_put_calls": streamer.put_calls, "streamer_ended": streamer.ended,
            "time_to_first_token_ms": (streamer.first_generated_monotonic - generation_started) * 1000 if streamer.first_generated_monotonic is not None else None,
            "do_sample": False, "num_beams": 1, "max_new_tokens": 1024,
            "automatic_retries": 0, "fallbacks": 0, "generate_calls": 1,
        }
        write_json(args.output_root / "raw-output.json", raw_doc)

        parsed = None
        try:
            parsed = parse_native_output(raw)
            write_json(args.output_root / "internal-reasoning.json", {"schema_version": "1.0", "contract_version": "dq-pilot11-internal-reasoning-v1", "raw_output_sha256": raw_doc["raw_output_sha256"], "reasoning_internal": parsed["reasoning_internal"], "public": False, "scientific_evidence": False})
        except DQPilotHostError as error:
            write_json(args.output_root / "parse-failure.json", {"schema_version": "1.0", "contract_version": "dq-pilot11-parse-failure-v1", "status": "NATIVE_OUTPUT_INVALID", "reasons": list(error.reasons), "raw_preserved": True})

        outcome_schema = json.loads(args.outcome_schema.read_text(encoding="utf-8"))
        if parsed is not None:
            try:
                checked = validate_native_question(raw, history_questions=[], outcome_schema=outcome_schema)
                public = {key: value for key, value in checked.items() if key not in {"reasoning_internal", "reasoning_public"}}
                public.update({"format_valid": True, "automatic_safety_valid": True, "visual_grounded": "PENDING_PERCEPTUAL_REVIEW", "discriminative": "PENDING_PERCEPTUAL_REVIEW", "user_answerable": "PENDING_PERCEPTUAL_REVIEW"})
                write_json(args.output_root / "host-outcome.json", public)
            except DQPilotHostError as error:
                write_json(args.output_root / "host-rejection.json", {"schema_version": "1.0", "contract_version": "dq-pilot11-host-rejection-v1", "status": "ABSTAIN", "decision_source": "atlas_post_inference_gate", "reasons": list(error.reasons), "native_question": parsed["question"], "public_question": "", "raw_preserved": True, "automatic_retries": 0})

        telemetry = {
            "schema_version": "1.0", "contract_version": "dq-pilot11-h27-telemetry-v1", "status": "GENERATION_COMPLETED",
            "authorization_sha256": sha256(args.authorization), "worker_sha256": sha256(Path(__file__)),
            "platform": {"machine": platform.machine(), "python": platform.python_version(), "torch": torch.__version__, "transformers": transformers.__version__, "cuda_build": torch.version.cuda, "device_name": torch.cuda.get_device_name(0), "compute_capability": list(torch.cuda.get_device_capability(0))},
            "model": {"class": type(model).__name__, "parameter_count": sum(parameter.numel() for parameter in model.parameters()), "parameter_devices": sorted({str(parameter.device) for parameter in model.parameters()}), "parameter_dtypes": sorted({str(parameter.dtype) for parameter in model.parameters()}), "attention": config._attn_implementation},
            "input": {"query_id": "H27", "image_order": image_order, "images": 4, "input_tokens": input_length, "pixel_values_shape": list(inputs.pixel_values.shape), "image_grid_thw": inputs.image_grid_thw.detach().cpu().tolist()},
            "generation": {"load_ms": load_ms, "processor_ms": processor_ms, "generation_ms": generation_ms, "time_to_first_token_ms": raw_doc["time_to_first_token_ms"], "generated_tokens": len(generated_ids), "termination_reason": termination, "do_sample": False, "num_beams": 1, "max_new_tokens": 1024, "generate_calls": 1},
            "resources": {"process_rss_before_bytes": rss_before, "process_peak_rss_bytes": max((sample["process_rss_bytes"] for sample in memory_samples), default=process.memory_info().rss), "host_available_before_bytes": memory_before.available, "host_minimum_available_bytes": min((sample["host_available_bytes"] for sample in memory_samples), default=psutil.virtual_memory().available), "host_available_after_bytes": psutil.virtual_memory().available, "cuda_peak_allocated_bytes": torch.cuda.max_memory_allocated(0), "cuda_peak_reserved_bytes": torch.cuda.max_memory_reserved(0), "cuda_allocated_after_generation_bytes": torch.cuda.memory_allocated(0), "cuda_reserved_after_generation_bytes": torch.cuda.memory_reserved(0), "memory_monitor_samples": len(memory_samples)},
            "warnings": warnings_captured,
            "execution": {"model_loads": 1, "generate_calls": 1, "queries": 1, "dialogue_rounds": 1, "images": 4, "automatic_retries": 0, "fallbacks": 0, "training": False, "answerer": False, "cmpl": False, "ct2l_e1": False, "network_used": False, "downloads": 0},
        }
        write_json(args.output_root / "telemetry.json", telemetry)
    except Exception as error:
        if not args.output_root.exists():
            args.output_root.mkdir(parents=True)
        write_json(args.output_root / "failure.json", {"schema_version": "1.0", "contract_version": "dq-pilot11-h27-failure-v1", "status": "GENERATION_FAILED", "error_type": type(error).__name__, "error_message": str(error)[:2000], "raw_preserved": (args.output_root / "raw-output.json").is_file(), "generate_calls_maximum": 1, "automatic_retries": 0, "fallbacks": 0})
        raise
    finally:
        stop_monitor.set()
        monitor.join(timeout=2)
        del output, inputs, processor, model
        gc.collect()
        torch.cuda.empty_cache()
        try:
            torch.cuda.synchronize(0)
        except Exception:
            pass
        if not args.output_root.exists():
            args.output_root.mkdir(parents=True)
        write_json(args.output_root / "release.json", {"schema_version": "1.0", "contract_version": "dq-pilot11-h27-release-v1", "status": "RESOURCES_RELEASED", "cuda_allocated_after_release_bytes": torch.cuda.memory_allocated(0), "cuda_reserved_after_release_bytes": torch.cuda.memory_reserved(0), "process_rss_after_release_bytes": process.memory_info().rss, "generate_calls": 1 if generation_ms is not None else 0, "inferences": 1 if generation_ms is not None else 0})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
