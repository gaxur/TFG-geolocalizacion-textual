#!/usr/bin/env python3
"""Materializa la campaña DQ-DEV.6.46 sin leer el manifest privado de GT."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from research.ndev_syn_visual_annotation_v1 import (
    MODEL_ID, MODEL_REVISION, MODEL_SNAPSHOT_SHA256, POLICY_ID, POLICY_VERSION,
    PROMPT_VERSION, annotation_schema, build_prompt, digest, file_sha256,
)
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

ROOT = Path(__file__).resolve().parents[4]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, default=ROOT / "config/ndev_syn_v1_visual_generation_assets.json")
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--query-id")
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output de preparación preexistente")
    assets = json.loads(args.assets.read_text(encoding="utf-8"))
    if args.query_id:
        assets = {**assets, "assets": [row for row in assets["assets"] if row["query_id"] == args.query_id]}
        if len(assets["assets"]) != 1:
            raise SystemExit("query one-shot ausente o duplicada")
    if any(assets.get(key) is not False for key in ("ground_truth_included", "coordinates_included", "candidate_identity_included", "ranking_included")):
        raise SystemExit("asset manifest filtra contexto prohibido")
    cache_root = args.cache_root.resolve()
    prompt = build_prompt()
    records = []
    args.output_root.mkdir(parents=True)
    for row in assets["assets"]:
        path = (cache_root / row["logical_path"]).resolve()
        if cache_root not in path.parents or path.is_symlink() or not path.is_file() or file_sha256(path) != row["sha256"] or path.stat().st_size != row["size_bytes"]:
            raise SystemExit(f"asset visual divergente: {row['query_id']}")
        request = {
            "schema_version": "1.0",
            "contract_version": "ndev-syn-visual-worker-request-v1",
            "request_id": "",
            "query_id": row["query_id"],
            "image_alias": "ESCENA",
            "image_sha256": row["sha256"],
            "prompt_version": PROMPT_VERSION,
            "prompt": prompt,
            "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
            "generation": {"do_sample": False, "maximum_new_tokens": 512, "automatic_retries": 0},
            "forbidden_context": ["ground_truth", "coordinates", "candidate_identity", "osm", "rankings", "scores", "dialogue_outputs"],
        }
        request["request_id"] = "ndev-syn-visual-request-sha256-" + digest({key: value for key, value in request.items() if key != "request_id"})
        target = args.output_root / row["query_id"]
        target.mkdir()
        finalize_public_json_atomic(output_path=target / "request.json", document=request)
        records.append({"query_id": row["query_id"], "request_sha256": file_sha256(target / "request.json"), "image_sha256": row["sha256"], "output_relative_path": row["query_id"]})
    finalize_public_json_atomic(output_path=args.output_root / "decision-schema.json", document=annotation_schema())
    manifest = {
        "schema_version": "1.0",
        "contract_version": "ndev-syn-v1-visual-generation-campaign-v1",
        "dataset_id": "NDEV-SYN-V1",
        "status": "PREPARED_PENDING_EXPLICIT_GPU_AUTHORIZATION",
        "policy": {"policy_id": POLICY_ID, "version": POLICY_VERSION, "prompt_version": PROMPT_VERSION},
        "model": {"model_id": MODEL_ID, "revision": MODEL_REVISION, "snapshot_sha256": MODEL_SNAPSHOT_SHA256},
        "assets_manifest_sha256": file_sha256(args.assets),
        "schema_sha256": file_sha256(args.output_root / "decision-schema.json"),
        "records": records,
        "budget": {"maximum_model_loads": 1, "maximum_inferences": len(records), "maximum_calls_per_image": 1, "maximum_new_tokens_per_inference": 512, "automatic_retries": 0, "fallback": False, "batching": False},
        "effective_authorized_budget": {"maximum_model_loads": 0, "maximum_inferences": 0},
        "privacy": {"ground_truth_used": False, "coordinates_used": False, "candidate_identity_used": False, "osm_used": False, "rankings_used": False, "h38_h61_opened": False, "i01_i20_used": False},
        "raw_first": True,
        "human_review_required": True,
        "worker_sha256": file_sha256(ROOT / "scripts/qwen3_vl_ndev_syn_description_worker.py"),
        "policy_sha256": file_sha256(ROOT / "research/ndev_syn_visual_annotation_v1.py"),
    }
    manifest["campaign_id"] = "ndev-syn-visual-campaign-sha256-" + digest(manifest)
    finalize_public_json_atomic(output_path=args.output_root / "manifest.json", document=manifest)
    finalize_public_json_atomic(output_path=args.output_root / "review-package.pending.json", document={"schema_version": "1.0", "contract_version": "ndev-syn-visual-review-package-placeholder-v1", "campaign_id": manifest["campaign_id"], "status": "PENDING_SIX_MODEL_OUTPUTS", "records": [{"query_id": row["query_id"], "proposal": None, "review": None} for row in records]})
    print(json.dumps({"status": manifest["status"], "campaign_sha256": file_sha256(args.output_root / "manifest.json"), "cases": len(records)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
