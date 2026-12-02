#!/usr/bin/env python3
"""Campaña Qwen3-VL independiente: una carga, seis anotaciones secuenciales."""
from __future__ import annotations

import argparse
import hashlib
import json
import signal
import sys
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.ndev_syn_visual_annotation_v1 import MODEL_ID, MODEL_REVISION, MODEL_SNAPSHOT_SHA256, NdevSynVisualError, annotation_schema, file_sha256, finalize_raw_annotation
from research.dialoguevpr_visual_worker_v2 import termination_reason
from research.visual_question_telemetry_v1 import write_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor, build_xgrammar_profile, compile_json_schema, resolve_text_vocab_size


@contextmanager
def deadline(seconds: int):
    def handler(signum, frame):
        raise TimeoutError("generation_timeout")
    old = signal.signal(signal.SIGALRM, handler)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


def artifact_sha(root: Path) -> str:
    rows = [{"path": path.relative_to(root).as_posix(), "sha256": file_sha256(path)} for path in sorted(item for item in root.rglob("*") if item.is_file())]
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def validate_inputs(args):
    campaign = json.loads((args.campaign_root / "manifest.json").read_text())
    assets = json.loads(args.assets.read_text())
    authorization = json.loads(args.authorization.read_text())
    inference_count = len(campaign.get("records", []))
    expected_limits = {"maximum_model_loads": 1, "maximum_inferences": inference_count, "maximum_calls_per_image": 1, "maximum_new_tokens_per_inference": 512, "automatic_retries": 0, "fallback": False, "batching": False}
    if inference_count not in {1, 6} or campaign.get("budget") != expected_limits or campaign.get("effective_authorized_budget") != {"maximum_model_loads": 0, "maximum_inferences": 0}:
        raise SystemExit("campaña NDEV-SYN incompatible")
    approved = authorization.get("status") == "OPERATOR_AUTHORIZED" and authorization.get("approved") is True and authorization.get("gpu_authorized") is True
    if not approved:
        return campaign, assets, authorization, [], False
    required = {
        "campaign_sha256": file_sha256(args.campaign_root / "manifest.json"),
        "assets_sha256": file_sha256(args.assets),
        "worker_sha256": file_sha256(Path(__file__)),
        "policy_sha256": file_sha256(ROOT / "research/ndev_syn_visual_annotation_v1.py"),
        "limits": expected_limits,
        "ground_truth_permitted": False,
        "coordinates_permitted": False,
        "osm_permitted": False,
        "rankings_permitted": False,
        "network_permitted": False,
        "docker_image_id": "sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df",
        "output_root": "/run-output/worker",
        "one_shot": True,
        "authorization_consumed": False,
        "reusable": False,
    }
    if any(authorization.get(key) != value for key, value in required.items()):
        raise SystemExit("autorización NDEV-SYN incompatible")
    by_query = {row["query_id"]: row for row in assets["assets"]}
    paths = []
    for record in campaign["records"]:
        asset = by_query[record["query_id"]]
        path = (args.authorized_images / asset["logical_path"]).resolve()
        if args.authorized_images.resolve() not in path.parents or path.is_symlink() or not path.is_file() or file_sha256(path) != asset["sha256"] or path.stat().st_size != asset["size_bytes"]:
            raise SystemExit("asset NDEV-SYN divergente")
        paths.append((record, asset, path))
    return campaign, assets, authorization, paths, True


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--authorized-images", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()
    campaign, assets, authorization, paths, approved = validate_inputs(args)
    if args.validate_only:
        print(json.dumps({"status": "VALIDATION_PASS" if approved else "BLOCKED_PENDING_EXPLICIT_AUTHORIZATION", "gpu_used": False, "cuda_initialized": False, "models_loaded": False, "approved": approved, "raw_first": True}, sort_keys=True))
        return 0 if approved else 2
    if not approved:
        raise SystemExit("autorización explícita ausente")
    if args.output_root.exists():
        raise SystemExit("output de campaña preexistente")
    if artifact_sha(args.model_root) != MODEL_SNAPSHOT_SHA256:
        raise SystemExit("snapshot Qwen3-VL divergente")
    import torch
    from PIL import Image
    from transformers import AutoConfig, AutoProcessor, Qwen3VLForConditionalGeneration
    args.output_root.mkdir(parents=True)
    telemetry = {"schema_version": "1.0", "contract_version": "ndev-syn-visual-campaign-telemetry-v1", "model_loads": 0, "inferences": [], "automatic_retries": 0, "fallback": False, "batching": False}
    processor = model = None
    try:
        load_started = time.perf_counter()
        processor = AutoProcessor.from_pretrained(args.model_root, local_files_only=True)
        config = AutoConfig.from_pretrained(args.model_root, local_files_only=True)
        model = Qwen3VLForConditionalGeneration.from_pretrained(args.model_root, local_files_only=True, dtype=torch.bfloat16, device_map="cuda", attn_implementation="sdpa")
        model.eval(); torch.cuda.synchronize(); telemetry["model_loads"] = 1; telemetry["model_load_ms"] = (time.perf_counter() - load_started) * 1000
        stops = (151643, 151645)
        for record, asset, path in paths:
            compiled = compile_json_schema(build_xgrammar_profile(tokenizer=processor.tokenizer, vocab_size=resolve_text_vocab_size(config), stop_token_ids=stops), annotation_schema())
            logits_processor = build_transformers_logits_processor(compiled)
            request = json.loads((args.campaign_root / record["query_id"] / "request.json").read_text())
            with Image.open(path) as image:
                content = [{"type": "image", "image": image.convert("RGB").copy()}, {"type": "text", "text": request["prompt"]}]
            inputs = processor.apply_chat_template([{"role": "user", "content": content}], tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="pt").to(model.device)
            started = time.perf_counter()
            with deadline(180), torch.inference_mode():
                generated = model.generate(**inputs, max_new_tokens=512, do_sample=False, logits_processor=[logits_processor])
            torch.cuda.synchronize()
            output = generated[:, inputs.input_ids.shape[1]:]
            tokens = int(output.shape[1]); final = int(output[0, -1].item()) if tokens else None
            raw = processor.batch_decode(output, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
            inference = {"query_id": record["query_id"], "input_tokens": int(inputs.input_ids.shape[1]), "output_tokens": tokens, "latency_ms": (time.perf_counter() - started) * 1000, "status": "generated_pending_grounding_validation"}
            telemetry["inferences"].append(inference)
            write_json_atomic(args.output_root / "telemetry.json", telemetry)
            try:
                finalize_raw_annotation(output_root=args.output_root / record["query_id"], query_id=record["query_id"], raw=raw, output_tokens=tokens, maximum_new_tokens=512, termination_reason=termination_reason(output_tokens=tokens, maximum_new_tokens=512, final_token_id=final, stop_token_ids=stops), image_sha256=asset["sha256"])
                inference["status"] = "proposal_pending_review"
            except (NdevSynVisualError, json.JSONDecodeError) as error:
                inference["status"] = "validation_rejected_no_retry"
                inference["validation_error"] = type(error).__name__
            write_json_atomic(args.output_root / "telemetry.json", telemetry)
        return 0
    finally:
        if model is not None:
            del model, processor
            import gc
            gc.collect(); torch.cuda.empty_cache()


if __name__ == "__main__":
    raise SystemExit(main())
