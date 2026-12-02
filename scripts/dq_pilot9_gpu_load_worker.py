#!/usr/bin/env python3
"""Carga GPU one-shot de DQ-Pilot sin processor, consulta o generación."""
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


def monitor_host_memory(process, stop: threading.Event, samples: list[dict]) -> None:
    import psutil

    while not stop.is_set():
        memory = psutil.virtual_memory()
        samples.append({
            "monotonic_s": time.monotonic(),
            "process_rss_bytes": process.memory_info().rss,
            "host_available_bytes": memory.available,
            "host_used_bytes": memory.used,
        })
        stop.wait(0.1)


def validate_chain(runtime_path: Path, model_root: Path, authorization_path: Path, *, require_approved: bool) -> tuple[dict, dict, dict]:
    runtime = json.loads(runtime_path.read_text(encoding="utf-8"))
    checkpoint = json.loads((model_root / "atlas-checkpoint-manifest.json").read_text(encoding="utf-8"))
    authorization = json.loads(authorization_path.read_text(encoding="utf-8"))
    if runtime.get("status") != "CPU_RUNTIME_PREPARED_GPU_NOT_AUTHORIZED":
        raise SystemExit("runtime incompatible")
    if checkpoint.get("status") != "CHECKPOINT_WEIGHTS_COMPLETE_SHA256_VERIFIED_SAFETENSORS_VALID":
        raise SystemExit("checkpoint incompatible")
    expected = {
        "contract_version": "dq-pilot9-gpu-load-authorization-v1",
        "runtime_sha256": sha256(runtime_path),
        "checkpoint_manifest_sha256": sha256(model_root / "atlas-checkpoint-manifest.json"),
        "worker_sha256": sha256(Path(__file__)),
        "model_loads": 1,
        "inferences": 0,
        "generate_permitted": False,
        "queries_permitted": False,
        "images_permitted": False,
        "network_permitted": False,
        "downloads_permitted": False,
        "training_permitted": False,
        "automatic_retries": 0,
        "one_shot": True,
        "reusable": False,
        "authorization_consumed": False,
    }
    for key, value in expected.items():
        if authorization.get(key) != value:
            raise SystemExit(f"autorización incompatible: {key}")
    if authorization.get("model_root") != str(model_root):
        raise SystemExit("model_root no autorizado")
    if require_approved and (authorization.get("approved") is not True or authorization.get("gpu_authorized") is not True):
        raise SystemExit("carga GPU no autorizada")
    if not require_approved and (authorization.get("approved") not in {False, True} or authorization.get("gpu_authorized") not in {False, True}):
        raise SystemExit("estado de autorización inválido")
    for shard in checkpoint["shards"]:
        path = model_root / shard["filename"]
        if not path.is_file() or path.is_symlink() or path.stat().st_size != shard["size_bytes"]:
            raise SystemExit("shard ausente o divergente")
    return runtime, checkpoint, authorization


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    runtime, checkpoint, authorization = validate_chain(args.runtime, args.model_root, args.authorization, require_approved=not args.validate_only)
    if args.output_root.exists():
        raise SystemExit("output-root preexistente")
    if args.validate_only:
        print(json.dumps({"status": "VALIDATION_PASS_NO_GPU", "model_loads": 0, "inferences": 0, "generate_called": False}, sort_keys=True))
        return 0

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    import psutil
    import torch
    import transformers
    from transformers import AutoConfig, Qwen2_5_VLForConditionalGeneration

    if not torch.cuda.is_available():
        raise SystemExit("CUDA no disponible")
    if torch.cuda.device_count() != 1:
        raise SystemExit("se esperaba exactamente una GPU visible")
    process = psutil.Process()
    memory_before = psutil.virtual_memory()
    rss_before = process.memory_info().rss
    cuda_before = torch.cuda.memory_allocated(0)
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats(0)
    config = AutoConfig.from_pretrained(args.model_root, local_files_only=True)
    config._attn_implementation = "sdpa"
    started = time.perf_counter()
    model = None
    memory_samples: list[dict] = []
    stop_monitor = threading.Event()
    monitor = threading.Thread(target=monitor_host_memory, args=(process, stop_monitor, memory_samples), daemon=True)
    monitor.start()
    captured_warnings = []
    try:
        with warnings.catch_warnings(record=True) as warning_records:
            warnings.simplefilter("always")
            with torch.inference_mode():
                model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
                    args.model_root,
                    config=config,
                    local_files_only=True,
                    dtype=torch.bfloat16,
                    attn_implementation="sdpa",
                    device_map={"": "cuda:0"},
                    low_cpu_mem_usage=True,
                    use_safetensors=True,
                )
            captured_warnings = [{"category": record.category.__name__, "message": str(record.message)[:1000]} for record in warning_records]
        torch.cuda.synchronize(0)
        load_ms = (time.perf_counter() - started) * 1000
        model.eval()
        parameter_devices = sorted({str(parameter.device) for parameter in model.parameters()})
        parameter_dtypes = sorted({str(parameter.dtype) for parameter in model.parameters()})
        buffer_devices = sorted({str(buffer.device) for buffer in model.buffers()})
        parameter_count = sum(parameter.numel() for parameter in model.parameters())
        telemetry = {
            "schema_version": "1.0",
            "contract_version": "dq-pilot9-gpu-load-telemetry-v1",
            "status": "MODEL_LOADED_NO_GENERATION",
            "runtime_sha256": sha256(args.runtime),
            "checkpoint_manifest_sha256": sha256(args.model_root / "atlas-checkpoint-manifest.json"),
            "authorization_sha256": sha256(args.authorization),
            "worker_sha256": sha256(Path(__file__)),
            "platform": {"machine": platform.machine(), "python": platform.python_version(), "torch": torch.__version__, "transformers": transformers.__version__, "cuda_build": torch.version.cuda, "device_name": torch.cuda.get_device_name(0), "compute_capability": list(torch.cuda.get_device_capability(0))},
            "model": {"class": type(model).__name__, "parameter_count": parameter_count, "parameter_devices": parameter_devices, "parameter_dtypes": parameter_dtypes, "buffer_devices": buffer_devices, "training": model.training, "attention": config._attn_implementation},
            "resources": {"load_ms": load_ms, "process_rss_before_bytes": rss_before, "process_rss_after_bytes": process.memory_info().rss, "process_peak_rss_bytes": max((sample["process_rss_bytes"] for sample in memory_samples), default=process.memory_info().rss), "host_available_before_bytes": memory_before.available, "host_available_after_bytes": psutil.virtual_memory().available, "host_minimum_available_bytes": min((sample["host_available_bytes"] for sample in memory_samples), default=psutil.virtual_memory().available), "memory_monitor_samples": len(memory_samples), "cuda_allocated_before_bytes": cuda_before, "cuda_allocated_after_bytes": torch.cuda.memory_allocated(0), "cuda_reserved_after_bytes": torch.cuda.memory_reserved(0), "cuda_peak_allocated_bytes": torch.cuda.max_memory_allocated(0), "cuda_peak_reserved_bytes": torch.cuda.max_memory_reserved(0)},
            "warnings": captured_warnings,
            "execution": {"model_loads": 1, "processor_loaded": False, "queries_processed": 0, "images_processed": 0, "generate_called": False, "inferences": 0, "network_used": False, "downloads": 0, "training": False},
        }
        write_json(args.output_root / "telemetry.json", telemetry)
    except Exception as error:
        failure = {"schema_version": "1.0", "contract_version": "dq-pilot9-gpu-load-failure-v1", "status": "LOAD_FAILED", "error_type": type(error).__name__, "error_message": str(error)[:2000], "model_loads_attempted": 1, "generate_called": False, "inferences": 0, "automatic_retries": 0}
        write_json(args.output_root / "failure.json", failure)
        raise
    finally:
        stop_monitor.set()
        monitor.join(timeout=2)
        if model is not None:
            del model
        gc.collect()
        torch.cuda.empty_cache()
        try:
            torch.cuda.synchronize(0)
        except Exception:
            pass
        release = {"schema_version": "1.0", "contract_version": "dq-pilot9-gpu-release-v1", "status": "RESOURCES_RELEASED", "cuda_allocated_after_release_bytes": torch.cuda.memory_allocated(0), "cuda_reserved_after_release_bytes": torch.cuda.memory_reserved(0), "process_rss_after_release_bytes": process.memory_info().rss, "generate_called": False, "inferences": 0}
        write_json(args.output_root / "release.json", release)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
