#!/usr/bin/env python3
"""Materializa el unico smoke D102 autorizado, sin cargar modelos ni abrir red."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dialogue_visual_generative_v1 import (
    artifact_sha256,
    build_cached_visual_context,
    build_worker_request,
    file_sha256,
)
from research.lmfe_transformers_compat_v1 import COMPATIBILITY_ID


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--operator-approved", action="store_true")
    parser.add_argument("--profile-id",default="d102-qwen3-vl-8b-isolated-smoke-compat-20261116-v2")
    parser.add_argument("--panel-candidates",type=int,default=6)
    parser.add_argument("--maximum-images",type=int,default=8)
    parser.add_argument("--maximum-images-per-candidate",type=int,default=2)
    parser.add_argument("--max-new-tokens",type=int,default=512)
    parser.add_argument("--execution-plan",type=Path)
    parser.add_argument("--prompt-variant",choices=("full","compact"),default="full")
    args = parser.parse_args()
    checkpoint = load(args.checkpoint)
    if checkpoint.get("provenance", {}).get("ground_truth_used") is not False or checkpoint.get("provenance", {}).get("mapillary_location_used") is not False:
        raise SystemExit("checkpoint development no cumple aislamiento D102")
    ranking = checkpoint["ranking_initial"]
    description = checkpoint["session"]["description"]["literal"] if "session" in checkpoint else "Estoy en una plaza y estoy rodeado de edificios con balcones."
    context = build_cached_visual_context(
        session_id="d102-smoke-development-20261116",
        iteration=0,
        description_original=description,
        description_effective="I am in a square surrounded by buildings with balconies.",
        history=[],
        ranking=ranking,
        catalog=load(args.catalog),
        inventory=load(args.inventory),
        cache_root=args.cache_root,
        panel_candidates=args.panel_candidates,
        maximum_images=args.maximum_images,
        maximum_images_per_candidate=args.maximum_images_per_candidate,
    )
    if not context["coverage_summary"]["evidence_sufficient_for_vlm"]:
        raise SystemExit("la fixture no tiene al menos dos candidatos con evidencia cacheada")
    write(args.output_root / "ranking.json", ranking)
    write(args.output_root / "context.json", context)
    request = build_worker_request(context,max_new_tokens=args.max_new_tokens,prompt_variant=args.prompt_variant)
    write(args.output_root / "request.json", request)
    metadata = {}
    for image in context["images"]:
        path = args.cache_root / "metadata" / f"{image['image_id']}.json"
        metadata[image["image_id"]] = load(path)
    cache_manifest = {
        "schema_version": "1.0",
        "contract_version": "d102-smoke-cache-manifest-v1",
        "asset_count": len(metadata),
        "assets": metadata,
    }
    write(args.output_root / "cache-manifest.json", cache_manifest)
    policy = ROOT / "config/dialogue_visual_generative_offline_v1.json"
    worker = ROOT / "scripts/qwen3_vl_visual_question_worker.py"
    compatibility = ROOT / "research/lmfe_transformers_compat_v1.py"
    telemetry = ROOT / "research/visual_question_telemetry_v1.py"
    profile = {
        "schema_version": "1.0",
        "contract_version": "dialogue-visual-generative-profile-v1",
        "profile_id": args.profile_id,
        "policy_id": "dialogue-vpr-visual-generative-offline-v1",
        "status": "OPERATOR_APPROVED" if args.operator_approved else "PENDING_OPERATOR_AUTHORIZATION",
        "approved": args.operator_approved,
        "policy_sha256": file_sha256(policy),
        "execution_plan_sha256": file_sha256(args.execution_plan) if args.execution_plan else file_sha256(policy),
        "executor_sha256": file_sha256(worker),
        "compatibility_sha256": file_sha256(compatibility),
        "telemetry_sha256": file_sha256(telemetry),
        "model_snapshot_sha256": artifact_sha256(args.model_root),
        "mapillary_inventory_sha256": file_sha256(args.inventory),
        "cache_manifest_sha256": file_sha256(args.output_root / "cache-manifest.json"),
        "dependency_identity": {
            "python": platform.python_version(),
            "torch": importlib.metadata.version("torch"),
            "transformers": importlib.metadata.version("transformers"),
            "tokenizers": importlib.metadata.version("tokenizers"),
            "lm_format_enforcer": importlib.metadata.version("lm-format-enforcer"),
            "compatibility_id": COMPATIBILITY_ID,
        },
        "fixture_identity": {
            "checkpoint_sha256": file_sha256(args.checkpoint),
            "context_sha256": file_sha256(args.output_root / "context.json"),
            "request_sha256": file_sha256(args.output_root / "request.json"),
            "candidate_count": len(context["candidates"]),
            "image_count": len(context["images"]),
        },
        "runtime_modification_permitted": False,
        "gpu_inference_permitted": args.operator_approved,
        "constraints": {
            "network_permitted": False,
            "ground_truth_permitted": False,
            "reserved_sets_permitted": False,
            "automatic_retries": 0,
        },
    }
    write(args.output_root / "profile.json", profile)
    summary = {
        "profile_id": profile["profile_id"],
        "checkpoint_sha256": file_sha256(args.checkpoint),
        "candidate_count": len(context["candidates"]),
        "image_count": len(context["images"]),
        "covered_candidates": context["coverage_summary"]["covered_candidates"],
        "context_id": context["context_id"],
        "request_id": request["request_id"],
    }
    write(args.output_root / "preflight.json", summary)
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
