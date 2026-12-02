#!/usr/bin/env python3
"""Congela el último piloto Direct V3 H37 sin autorizar ni ejecutar GPU."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_ID, MODEL_REVISION, MODEL_SNAPSHOT_SHA256  # noqa: E402
from research.dialoguevpr_visual_direct_v3 import POLICY_ID, POLICY_VERSION, PROMPT_VERSION, review_schema  # noqa: E402
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, document: dict) -> None:
    finalize_public_json_atomic(output_path=path, document=document)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--visual-root", type=Path, required=True)
    parser.add_argument("--context-source", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output piloto Direct V3 preexistente")
    visual_manifest = json.loads((args.visual_root / "manifest.json").read_text(encoding="utf-8"))
    request = json.loads((args.visual_root / "request-direct-v3-atlas.json").read_text(encoding="utf-8"))
    source_context = json.loads(args.context_source.read_text(encoding="utf-8"))
    if visual_manifest.get("status") != "HIGHRES_VISUAL_INPUT_READY_GPU_NOT_AUTHORIZED":
        raise SystemExit("entrada visual DQ-DEV.6.72 incompatible")
    if request.get("policy_id") != POLICY_ID or request.get("configuration") != "ATLAS_4_HIGHRES":
        raise SystemExit("request Direct V3 incompatible")
    if len(request.get("images", ())) != 2 or {row.get("candidate_group") for row in request["images"]} != {"A", "B"}:
        raise SystemExit("request debe contener dos atlas simétricos")

    media = args.output_root / "media"
    media.mkdir(parents=True)
    frozen_images = []
    for row in request["images"]:
        source = args.visual_root / "blind" / row["logical_path"]
        if sha256(source) != row["sha256"]:
            raise SystemExit("atlas fuente incompatible")
        target = media / Path(row["logical_path"]).name
        shutil.copyfile(source, target)
        frozen_images.append({**row, "logical_path": f"media/{target.name}"})
    request["images"] = frozen_images
    request["model"] = {
        "model_id": MODEL_ID,
        "revision": MODEL_REVISION,
        "snapshot_sha256": MODEL_SNAPSHOT_SHA256,
        "dtype": "bfloat16",
        "attention": "sdpa",
    }
    request["generation"] = {"do_sample": False, "max_new_tokens": 512, "automatic_retries": 0}
    request["request_id"] = ""
    request["request_id"] = "direct-v3-request-sha256-" + hashlib.sha256(
        json.dumps({key: value for key, value in request.items() if key != "request_id"}, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    write(args.output_root / "request.json", request)
    context = {
        "schema_version": "1.0",
        "contract_version": "dq-dev672-direct-v3-host-validation-context-v1",
        "query_id": "H37",
        "description_original": source_context["description_original"],
        "history": [],
        "sent_to_visual_model": False,
        "purpose": "post_generation_novelty_validation_only",
        "ground_truth_used": False,
        "rankings_used": False,
    }
    write(args.output_root / "host-validation-context.json", context)
    write(args.output_root / "perceptual-review.schema.json", review_schema())
    budget = {
        "maximum_model_loads": 1,
        "maximum_multimodal_inferences": 1,
        "input_atlases": 2,
        "maximum_new_tokens": 512,
        "automatic_retries": 0,
        "fallbacks": 0,
        "batching": False,
    }
    manifest = {
        "schema_version": "1.0",
        "contract_version": "dq-dev672-direct-v3-pilot-preparation-v1",
        "status": "DIRECT_V3_HIGHRES_PILOT_PREPARED_NOT_GPU_AUTHORIZED",
        "query_id": "H37",
        "visual_manifest_sha256": sha256(args.visual_root / "manifest.json"),
        "request_sha256": sha256(args.output_root / "request.json"),
        "host_validation_context_sha256": sha256(args.output_root / "host-validation-context.json"),
        "review_schema_sha256": sha256(args.output_root / "perceptual-review.schema.json"),
        "image_sha256": {row["candidate_group"]: row["sha256"] for row in frozen_images},
        "policy": {"policy_id": POLICY_ID, "version": POLICY_VERSION, "prompt_version": PROMPT_VERSION},
        "model": request["model"],
        "prompt_audit": {
            "description_in_model_prompt": False,
            "history_in_model_prompt": False,
            "description_host_validation_only": True,
            "ground_truth_in_prompt": False,
            "rankings_in_prompt": False,
            "question_templates": False,
            "closed_ontology": False,
        },
        "budget": budget,
        "effective_budget": {"model_loads": 0, "multimodal_inferences": 0},
        "ground_truth_used": False,
        "h38_h61_opened": False,
        "i01_i20_used": False,
    }
    write(args.output_root / "manifest.json", manifest)
    authorization = {
        "schema_version": "1.0",
        "contract_version": "dq-dev672-direct-v3-gpu-authorization-request-v1",
        "status": "PENDING_EXPLICIT_GPU_AUTHORIZATION",
        "approved": False,
        "gpu_authorized": False,
        "manifest_sha256": sha256(args.output_root / "manifest.json"),
        "request_sha256": manifest["request_sha256"],
        "host_validation_context_sha256": manifest["host_validation_context_sha256"],
        "worker_sha256": sha256(ROOT / "scripts/qwen3_vl_direct_v3_worker.py"),
        "proposed_budget_not_authorized": budget,
        "effective_budget": manifest["effective_budget"],
        "constraints": {
            "network_permitted": False,
            "downloads_permitted": False,
            "ground_truth_permitted": False,
            "other_cases_permitted": False,
            "human_answers_permitted": False,
            "ct2l_e1_permitted": False,
            "reranking_permitted": False,
        },
        "one_shot": True,
        "reusable": False,
        "authorization_consumed": False,
    }
    write(args.output_root / "authorization.request.json", authorization)
    print(json.dumps({"status": manifest["status"], "sha256": sha256(args.output_root / "manifest.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
