#!/usr/bin/env python3
"""Worker multiimagen Qwen3-VL para ASK/STOP; bloqueado sin perfil aprobado."""

from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import signal
import sys
import time

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from jsonschema import Draft202012Validator

from research.dialogue_visual_generative_v1 import (
    MODEL_ID,
    MODEL_REVISION,
    artifact_sha256,
    build_question_prompt,
    canonical_bytes,
    fail_closed_stop,
    file_sha256,
    validate_decision,
)
from research.lmfe_transformers_compat_v1 import install_lmfe_transformers_compatibility
from research.visual_question_telemetry_v1 import (
    GenerationTelemetryStreamer,
    InstrumentedPrefix,
    TelemetryRecorder,
    generate_with_telemetry,
    write_emergency_error,
    write_json_atomic,
)


class WorkerTimeout(TimeoutError):
    def __init__(self, stage: str, seconds: int):
        self.stage = stage
        self.seconds = seconds
        super().__init__(f"{stage}_timeout")


@contextmanager
def deadline(seconds: int, stage: str):
    if seconds <= 0:
        raise ValueError("timeout debe ser positivo")
    def handler(signum, frame):
        raise WorkerTimeout(stage, seconds)

    previous = signal.signal(signal.SIGALRM, handler)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)


def atomic_write(path: Path, value: dict) -> None:
    write_json_atomic(path,value)


def validate_profile(profile: dict, schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(profile)
    if (
        not profile.get("approved")
        or profile.get("status") != "OPERATOR_APPROVED"
        or not profile.get("gpu_inference_permitted")
        or profile.get("runtime_modification_permitted")
        or any(profile["constraints"].get(key) for key in ("network_permitted", "ground_truth_permitted", "reserved_sets_permitted"))
        or profile["constraints"].get("automatic_retries") != 0
    ):
        raise PermissionError("perfil visual no autoriza esta inferencia")


def system_memory() -> dict:
    values = {}
    for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        key, raw = line.split(":", 1)
        values[key] = int(raw.strip().split()[0]) * 1024
    return {"total_bytes": values["MemTotal"], "available_bytes": values["MemAvailable"], "swap_total_bytes": values["SwapTotal"], "swap_free_bytes": values["SwapFree"]}


def cuda_memory(torch) -> dict:
    return {"allocated_bytes": int(torch.cuda.memory_allocated()), "reserved_bytes": int(torch.cuda.memory_reserved()), "peak_allocated_bytes": int(torch.cuda.max_memory_allocated()), "peak_reserved_bytes": int(torch.cuda.max_memory_reserved())}


def safe_resources(torch=None) -> dict | None:
    try:
        return {"cuda": cuda_memory(torch) if torch is not None else None, "system": system_memory()}
    except Exception:
        return None


def profile_identity(path: Path, profile: dict) -> dict:
    return {"profile_id":profile["profile_id"],"policy_id":profile["policy_id"],"profile_sha256":file_sha256(path),"profile_canonical_sha256":hashlib.sha256(canonical_bytes(profile)).hexdigest()}


def verify_profile_artifacts(profile: dict, *, policy_path: Path, execution_plan_path: Path, model_root: Path, inventory_path: Path, cache_manifest_path: Path) -> None:
    observed = {
        "policy_sha256": file_sha256(policy_path),
        "execution_plan_sha256": file_sha256(execution_plan_path),
        "executor_sha256": file_sha256(Path(__file__)),
        "compatibility_sha256": file_sha256(ROOT / "research/lmfe_transformers_compat_v1.py"),
        "telemetry_sha256": file_sha256(ROOT / "research/visual_question_telemetry_v1.py"),
        "model_snapshot_sha256": artifact_sha256(model_root),
        "mapillary_inventory_sha256": file_sha256(inventory_path),
        "cache_manifest_sha256": file_sha256(cache_manifest_path),
    }
    for key, value in observed.items():
        if profile.get(key) != value:
            raise PermissionError(f"perfil visual divergente: {key}")
    dependencies = {
        "python": platform.python_version(),
        "torch": importlib.metadata.version("torch"),
        "transformers": importlib.metadata.version("transformers"),
        "tokenizers": importlib.metadata.version("tokenizers"),
        "lm_format_enforcer": importlib.metadata.version("lm-format-enforcer"),
        "compatibility_id": "lmfe-transformers-pretrained-tokenizer-base-alias-v1",
    }
    if profile.get("dependency_identity") != dependencies:
        raise PermissionError("perfil visual divergente: dependencias efectivas")


def validate_request(request: dict, context: dict, schema_path: Path, authorized_root: Path) -> list[Path]:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(request)
    expected = "dialogue-visual-request-sha256-" + hashlib.sha256(canonical_bytes({key: value for key, value in request.items() if key != "request_id"})).hexdigest()
    if request["request_id"] != expected or request["context_id"] != context.get("context_id"):
        raise ValueError("identidad de request visual divergente")
    if request["model"].get("model_id") != MODEL_ID or request["model"].get("revision") != MODEL_REVISION:
        raise ValueError("modelo visual divergente")
    root = authorized_root.resolve()
    paths = []
    for image in request["images"]:
        logical = Path(image["logical_path"])
        if logical.is_absolute() or ".." in logical.parts:
            raise ValueError("ruta visual insegura")
        path = (root / logical).resolve()
        if root not in path.parents or not path.is_file() or path.is_symlink() or file_sha256(path) != image["sha256"] or path.stat().st_size != image["size_bytes"]:
            raise ValueError("imagen visual ausente o sin integridad")
        paths.append(path)
    return paths


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--execution-plan", type=Path)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--cache-manifest", type=Path, required=True)
    parser.add_argument("--context", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--authorized-root", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    try:
        validate_profile(profile, ROOT / "schemas/dialogue_visual_generative_profile_v1.schema.json")
    except Exception as error:
        if args.validate_only:
            print(json.dumps(fail_closed_stop("POLICY_BLOCKED"), ensure_ascii=False, sort_keys=True))
            return 0
        raise SystemExit(str(error))
    verify_profile_artifacts(profile, policy_path=args.policy, execution_plan_path=args.execution_plan or args.policy, model_root=args.model_root, inventory_path=args.inventory, cache_manifest_path=args.cache_manifest)
    context = json.loads(args.context.read_text(encoding="utf-8"))
    request = json.loads(args.request.read_text(encoding="utf-8"))
    fixture = profile["fixture_identity"]
    if fixture != {
        "checkpoint_sha256": fixture["checkpoint_sha256"],
        "context_sha256": file_sha256(args.context),
        "request_sha256": file_sha256(args.request),
        "candidate_count": len(context.get("candidates", [])),
        "image_count": len(request.get("images", [])),
    }:
        raise PermissionError("perfil visual divergente: fixture")
    image_paths = validate_request(request, context, ROOT / "schemas/dialogue_visual_generative_worker_request_v1.schema.json", args.authorized_root)
    if args.validate_only:
        return 0

    import torch
    from PIL import Image
    from transformers import AutoProcessor, Qwen3VLForConditionalGeneration

    identity = profile_identity(args.profile, profile)
    recorder = TelemetryRecorder(args.output_root / "telemetry.json", profile_identity=identity, request_id=request["request_id"], context_id=context["context_id"])
    recorder.record_generation_limit(request["generation"]["max_new_tokens"])
    recorder.record_input(image_count=len(image_paths))
    model = processor = inputs = generated = prefix = streamer = None
    started = time.perf_counter()
    load_ms = inference_ms = 0.0
    try:
        if not args.model_root.is_dir():
            raise FileNotFoundError("snapshot Qwen3-VL ausente")
        recorder.start_stage("model_load")
        with deadline(150, "load"):
            load_started = time.perf_counter()
            processor = AutoProcessor.from_pretrained(args.model_root, local_files_only=True)
            compatibility = install_lmfe_transformers_compatibility(tokenizer=processor.tokenizer)
            from src.tfg_phase0.fail_closed_lmfe import build_fail_closed_transformers_prefix
            model = Qwen3VLForConditionalGeneration.from_pretrained(args.model_root, local_files_only=True, dtype=torch.bfloat16, device_map="cuda", attn_implementation="sdpa")
            model.eval()
            torch.cuda.synchronize()
            load_ms = (time.perf_counter() - load_started) * 1000
        recorder.complete_stage("model_load")
        torch.cuda.reset_peak_memory_stats()
        loaded_memory = {"cuda": cuda_memory(torch), "system": system_memory()}
        recorder.record_resources("after_load", loaded_memory)
        recorder.start_stage("image_decode")
        content = []
        dimensions=[]
        for path in image_paths:
            with Image.open(path) as source:
                dimensions.append([source.width,source.height]);image=source.convert("RGB").copy()
            content.append({"type": "image", "image": image})
        recorder.record_input(original_dimensions=dimensions)
        recorder.complete_stage("image_decode")
        content.append({"type": "text", "text": build_question_prompt(context)})
        messages = [{"role": "user", "content": content}]
        recorder.start_stage("multimodal_processing")
        inputs = processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="pt").to(model.device)
        grid=inputs.get("image_grid_thw");merge_size=getattr(processor.image_processor,"merge_size",None);visual_tokens=int(grid.prod(dim=1).sum().item()//(merge_size**2)) if grid is not None and merge_size else None
        recorder.record_input(input_tokens=int(inputs.input_ids.shape[1]),pixel_values_shape=list(inputs.pixel_values.shape) if "pixel_values" in inputs else None,image_grid_thw=grid.tolist() if grid is not None else None,visual_tokens=visual_tokens,processor={"size":getattr(processor.image_processor,"size",None),"patch_size":getattr(processor.image_processor,"patch_size",None),"merge_size":merge_size,"min_pixels":getattr(processor.image_processor,"min_pixels",None),"max_pixels":getattr(processor.image_processor,"max_pixels",None)})
        recorder.complete_stage("multimodal_processing")
        recorder.record_resources("after_multimodal_processing",safe_resources(torch))
        recorder.start_stage("guidance_setup")
        schema = json.loads((ROOT / "schemas/dialogue_visual_generative_decision_v1.schema.json").read_text(encoding="utf-8"))
        eos = model.generation_config.eos_token_id
        eos_ids = [eos] if isinstance(eos, int) else list(eos or [processor.tokenizer.eos_token_id])
        prefix = build_fail_closed_transformers_prefix(tokenizer=processor.tokenizer, schema=schema, eos_token_ids=eos_ids)
        instrumented_prefix=InstrumentedPrefix(prefix,recorder)
        streamer=GenerationTelemetryStreamer(recorder,input_token_count=int(inputs.input_ids.shape[1]))
        recorder.complete_stage("guidance_setup")
        recorder.start_stage("generation")
        with deadline(90, "inference"), torch.inference_mode():
            inference_started = time.perf_counter()
            generated = generate_with_telemetry(model=model,inputs=inputs,max_new_tokens=request["generation"]["max_new_tokens"],prefix_allowed_tokens_fn=instrumented_prefix,streamer=streamer)
            torch.cuda.synchronize()
            inference_ms = (time.perf_counter() - inference_started) * 1000
        recorder.complete_stage("generation")
        recorder.record_lmfe(prefix.metrics_snapshot())
        recorder.record_resources("after_generation",safe_resources(torch))
        recorder.start_stage("decode")
        output = generated[:, inputs.input_ids.shape[1]:]
        raw = processor.batch_decode(output, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
        recorder.complete_stage("decode")
        recorder.start_stage("decision_validation")
        decision = validate_decision(json.loads(raw), context)
        recorder.complete_stage("decision_validation")
        response_path=args.output_root/"response.json";atomic_write(response_path, {
            "schema_version": "1.0",
            "contract_version": "dialogue-visual-generative-worker-response-v1",
            "request_id": request["request_id"],
            "context_id": context["context_id"],
            "decision": decision,
            "input_tokens": int(inputs.input_ids.shape[1]),
            "output_tokens": int(output.shape[1]),
            "elapsed_ms": (time.perf_counter() - started) * 1000,
            "latencies_ms": {"load": load_ms, "inference": inference_ms},
            "resources": {"after_load": loaded_memory, "after_inference": {"cuda": cuda_memory(torch), "system": system_memory()}},
            "compatibility": compatibility.__dict__,
            "profile_identity":identity,"telemetry_path":"telemetry.json",
            "automatic_retry": False,
        })
        recorder.finish(status="completed")
        atomic_write(args.output_root/"commit.json",{"schema_version":"1.0","contract_version":"dialogue-visual-worker-commit-v1","request_id":request["request_id"],"context_id":context["context_id"],"response_sha256":file_sha256(response_path),"telemetry_sha256":file_sha256(recorder.path),"status":"committed","automatic_retry":False})
        return 0
    except WorkerTimeout as error:
        secondary=[]
        try:
            if prefix is not None:recorder.record_lmfe(prefix.metrics_snapshot())
            recorder.record_resources("at_timeout",safe_resources(torch if 'torch' in locals() else None));recorder.finish(status="timeout",timeout_stage=error.stage,timeout_seconds=error.seconds,error_type=type(error).__name__,error_message=str(error))
        except Exception as telemetry_error:secondary.append(telemetry_error)
        try:atomic_write(args.output_root / "response.json", {"schema_version":"1.0","contract_version":"dialogue-visual-generative-worker-response-v1","request_id":request["request_id"],"context_id":context["context_id"],"profile_identity":identity,"decision": fail_closed_stop("WORKER_TIMEOUT"),"active_stage":recorder.document["active_stage"],"completed_stage":recorder.document["completed_stage"],"timeout":{"stage":error.stage,"limit_seconds":error.seconds},"telemetry_path":"telemetry.json","automatic_retry": False})
        except Exception as response_error:secondary.append(response_error)
        write_emergency_error(args.output_root/"emergency-error.json",primary=error,request_id=request["request_id"],context_id=context["context_id"],active_stage=recorder.document.get("active_stage"),completed_stage=recorder.document.get("completed_stage"),secondary_errors=tuple(secondary))
        return 1
    except Exception as error:
        secondary=[]
        try:
            if prefix is not None:recorder.record_lmfe(prefix.metrics_snapshot())
            recorder.record_resources("at_failure",safe_resources(torch if 'torch' in locals() else None));recorder.finish(status="failed",error_type=type(error).__name__,error_message=str(error))
        except Exception as telemetry_error:secondary.append(telemetry_error)
        try:atomic_write(args.output_root / "response.json", {"schema_version":"1.0","contract_version":"dialogue-visual-generative-worker-response-v1","request_id":request["request_id"],"context_id":context["context_id"],"profile_identity":identity,"decision": fail_closed_stop("OUTPUT_INVALID"), "error_type": type(error).__name__, "error_message": str(error)[:1000],"active_stage":recorder.document["active_stage"],"completed_stage":recorder.document["completed_stage"],"telemetry_path":"telemetry.json","automatic_retry": False})
        except Exception as response_error:secondary.append(response_error)
        write_emergency_error(args.output_root/"emergency-error.json",primary=error,request_id=request["request_id"],context_id=context["context_id"],active_stage=recorder.document.get("active_stage"),completed_stage=recorder.document.get("completed_stage"),secondary_errors=tuple(secondary))
        return 1
    finally:
        if model is not None:
            del generated, inputs, model, processor
            import gc
            gc.collect()
            torch.cuda.empty_cache()


if __name__ == "__main__":
    raise SystemExit(main())
