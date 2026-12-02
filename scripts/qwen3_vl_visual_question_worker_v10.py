#!/usr/bin/env python3
"""Worker V10 explícito para contrato V6 y grounding perceptual V8."""
from __future__ import annotations

import argparse
import hashlib
import json
import signal
import sys
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_ID, MODEL_REVISION, MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_worker_v2 import termination_reason
from research.dialoguevpr_visual_worker_v10 import finalize_generated_v10
from research.visual_question_telemetry_v1 import GenerationTelemetryStreamer, InstrumentedLogitsProcessor, TelemetryRecorder, generate_with_logits_processor_telemetry, write_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor, build_xgrammar_profile, compile_json_schema, resolve_text_vocab_size


@contextmanager
def deadline(seconds):
    def handler(signum, frame):
        raise TimeoutError("generation_timeout")
    previous = signal.signal(signal.SIGALRM, handler)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)


def load(path: Path) -> dict:
    return json.loads(path.read_text())


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def artifact_sha(root: Path) -> str:
    rows = [{"path": path.relative_to(root).as_posix(), "sha256": sha(path)} for path in sorted(item for item in root.rglob("*") if item.is_file())]
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate_inputs(args):
    profile, auth = load(args.profile), load(args.authorization)
    request, context = load(args.root / "request.json"), load(args.root / "context.json")
    aliases, schema = load(args.root / "aliases.json"), load(args.root / "decision-schema.json")
    cache = load(args.root / "cache-manifest.json")
    generation = {"do_sample": False, "max_new_tokens": 512, "automatic_retries": 0, "attention": "sdpa", "dtype": "bfloat16"}
    if profile.get("contract_version") != "dialoguevpr-qwen3-vl-visual-profile-v10" or profile.get("model") != {"model_id": MODEL_ID, "revision": MODEL_REVISION, "snapshot_sha256": MODEL_SNAPSHOT_SHA256} or profile.get("generation") != generation:
        raise SystemExit("profile visual V10 incompatible")
    files = {"request_sha256": args.root / "request.json", "context_sha256": args.root / "context.json", "aliases_sha256": args.root / "aliases.json", "schema_sha256": args.root / "decision-schema.json", "cache_manifest_sha256": args.root / "cache-manifest.json", "worker_sha256": Path(__file__), "worker_support_sha256": ROOT / "research/dialoguevpr_visual_worker_v10.py", "contract_policy_sha256": ROOT / "research/dialoguevpr_visual_contract_v6.py", "grounding_policy_sha256": ROOT / "research/dialoguevpr_visual_grounding_v8.py", "policy_module_sha256": ROOT / "research/dialoguevpr_qwen3_vl_visual_questions_v1.py", "evidence_module_sha256": ROOT / "research/dialoguevpr_visual_evidence_v1.py"}
    if any(profile.get(key) != sha(path) for key, path in files.items()):
        raise SystemExit("profile/hashes visual V10 divergentes")
    if request.get("prompt_sha256") != hashlib.sha256(request["prompt"].encode()).hexdigest() or request.get("prompt_version") != "dialoguevpr-qwen3-vl-visual-grounding-v8" or request.get("generation") != {"do_sample": False, "max_new_tokens": 512, "automatic_retries": 0}:
        raise SystemExit("request visual V10 divergente")
    paths = []
    for row in request["images"]:
        cached = cache["assets"].get(row["image_alias"])
        logical = Path(cached["logical_path"]) if cached else Path("missing")
        path = (args.authorized_images / logical).resolve()
        if args.authorized_images.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha(path) != row["sha256"] or path.stat().st_size != row["size_bytes"]:
            raise SystemExit("imagen visual divergente")
        paths.append(path)
    return profile, auth, request, context, aliases, schema, paths


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--authorized-images", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    profile, auth, request, context, aliases, schema, paths = validate_inputs(args)
    if args.validate_only:
        print(json.dumps({"status": "VALIDATION_PASS", "worker": "explicit_v10", "post_generation_finalizer": "finalize_generated_v10", "grounding_policy": "v8", "maximum_new_tokens": 512, "raw_output_persistence": "first_post_generation_action", "perceptual_grounding": "requires_independent_pixel_review", "gpu_used": False, "models_loaded": False}))
        return 0
    if auth.get("status") != "OPERATOR_AUTHORIZED" or auth.get("approved") is not True or auth.get("profile_sha256") != sha(args.profile) or auth.get("request_sha256") != sha(args.root / "request.json") or auth.get("maximum_calls") != 1 or auth.get("automatic_retries") != 0 or profile["model"]["snapshot_sha256"] != artifact_sha(args.model_root):
        raise SystemExit("autorización/snapshot visual ausente")
    if args.output_root.exists():
        raise SystemExit("output visual existe")
    args.output_root.mkdir(parents=True)
    import torch
    from PIL import Image
    from transformers import AutoConfig, AutoProcessor, Qwen3VLForConditionalGeneration
    identity = {"profile_sha256": sha(args.profile), "authorization_sha256": sha(args.authorization), "request_id": request["request_id"]}
    recorder = TelemetryRecorder(args.output_root / "telemetry.json", profile_identity=identity, request_id=request["request_id"], context_id=context["context_id"])
    recorder.record_generation_limit(512)
    recorder.record_input(image_count=len(paths))
    model = processor = None
    try:
        recorder.start_stage("model_load")
        processor = AutoProcessor.from_pretrained(args.model_root, local_files_only=True)
        config = AutoConfig.from_pretrained(args.model_root, local_files_only=True)
        model = Qwen3VLForConditionalGeneration.from_pretrained(args.model_root, local_files_only=True, dtype=torch.bfloat16, device_map="cuda", attn_implementation="sdpa")
        model.eval()
        torch.cuda.synchronize()
        recorder.complete_stage("model_load")
        content = []
        for path in paths:
            with Image.open(path) as image:
                content.append({"type": "image", "image": image.convert("RGB").copy()})
        content.append({"type": "text", "text": request["prompt"]})
        inputs = processor.apply_chat_template([{"role": "user", "content": content}], tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="pt").to(model.device)
        stops = (151643, 151645)
        xprofile = build_xgrammar_profile(tokenizer=processor.tokenizer, vocab_size=resolve_text_vocab_size(config), stop_token_ids=stops)
        compiled = compile_json_schema(xprofile, schema)
        structured = InstrumentedLogitsProcessor(build_transformers_logits_processor(compiled), recorder)
        streamer = GenerationTelemetryStreamer(recorder, input_token_count=int(inputs.input_ids.shape[1]))
        recorder.start_stage("generation")
        with deadline(180), torch.inference_mode():
            generated = generate_with_logits_processor_telemetry(model=model, inputs=inputs, max_new_tokens=512, logits_processor=structured, streamer=streamer)
        torch.cuda.synchronize()
        recorder.complete_stage("generation")
        output = generated[:, inputs.input_ids.shape[1]:]
        tokens = int(output.shape[1])
        final = int(output[0, -1].item()) if tokens else None
        reason = termination_reason(output_tokens=tokens, maximum_new_tokens=512, final_token_id=final, stop_token_ids=stops)
        raw = processor.batch_decode(output, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
        metadata = {"model_id": MODEL_ID, "revision": MODEL_REVISION, "snapshot_sha256": MODEL_SNAPSHOT_SHA256, "real_model_inference": True}
        try:
            finalize_generated_v10(output_root=args.output_root, raw=raw, output_tokens=tokens, maximum_new_tokens=512, termination_reason=reason, identity=identity, request=request, context=context, history=context.get("history", []), aliases=aliases, schema=schema, model=metadata, recorder=recorder)
        except Exception:
            return 1
        return 0
    except Exception as error:
        try:
            recorder.finish(status="failed", error_type=type(error).__name__, error_message=str(error))
        finally:
            write_json_atomic(args.output_root / "failure.json", {"status": "failed", "error_type": type(error).__name__, "error_message": str(error)[:1000], "failure_stage": recorder.document.get("active_stage"), "raw_output_preserved": (args.output_root / "raw-output.json").is_file(), "automatic_retries": 0, "fallback_executed": False, "automatic_repair_attempted": False})
        return 1
    finally:
        if model is not None:
            del model, processor
            import gc
            gc.collect()
            torch.cuda.empty_cache()


if __name__ == "__main__":
    raise SystemExit(main())
