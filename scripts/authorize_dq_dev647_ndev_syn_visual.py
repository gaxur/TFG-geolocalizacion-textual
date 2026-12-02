#!/usr/bin/env python3
"""Materializa la autorización explícita DQ-DEV.6.47 ligada a la campaña exacta."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

ROOT = Path(__file__).resolve().parents[1]
IMAGE_ID = "sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df"
LIMITS = {"maximum_model_loads": 1, "maximum_inferences": 6, "maximum_calls_per_image": 1, "maximum_new_tokens_per_inference": 512, "automatic_retries": 0, "fallback": False, "batching": False}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--assets", type=Path, default=ROOT / "config/ndev_syn_v1_visual_generation_assets.json")
    parser.add_argument("--pending-request", type=Path, default=ROOT / "config/ndev_syn_v1_visual_generation_gpu.request.json")
    parser.add_argument("--preflight", type=Path, required=True)
    parser.add_argument("--operator", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    campaign = json.loads((args.campaign_root / "manifest.json").read_text())
    pending = json.loads(args.pending_request.read_text())
    preflight = json.loads(args.preflight.read_text())
    if pending.get("approved") is not False or pending.get("gpu_authorized") is not False or pending.get("effective_authorized_budget") != {"maximum_model_loads": 0, "maximum_inferences": 0}:
        raise SystemExit("solicitud pending incompatible")
    if pending.get("proposed_future_limits_not_authorized") != LIMITS or campaign.get("budget") != LIMITS or campaign.get("status") != "PREPARED_PENDING_EXPLICIT_GPU_AUTHORIZATION":
        raise SystemExit("presupuesto/campaña incompatible")
    if preflight.get("status") != "PASS" or preflight.get("compute_processes") != [] or preflight.get("equivalent_completed_run_found") is not False or preflight.get("input_privacy_passed") is not True or preflight.get("assets_verified") != 6 or preflight.get("model_snapshot_verified") is not True:
        raise SystemExit("preflight DQ-DEV.6.47 incompatible")
    authorization = {
        "schema_version": "1.0",
        "contract_version": "dq-dev647-ndev-syn-visual-authorization-v1",
        "authorization_id": "",
        "status": "OPERATOR_AUTHORIZED",
        "approved": True,
        "gpu_authorized": True,
        "approved_by": args.operator,
        "approved_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "authorization_source": "explicit_user_instruction_DQ-DEV.6.47",
        "campaign_sha256": sha(args.campaign_root / "manifest.json"),
        "assets_sha256": sha(args.assets),
        "pending_request_sha256": sha(args.pending_request),
        "preflight_sha256": sha(args.preflight),
        "worker_sha256": sha(ROOT / "scripts/qwen3_vl_ndev_syn_description_worker.py"),
        "policy_sha256": sha(ROOT / "research/ndev_syn_visual_annotation_v1.py"),
        "docker_image_id": IMAGE_ID,
        "model": campaign["model"],
        "limits": LIMITS,
        "ground_truth_permitted": False,
        "coordinates_permitted": False,
        "candidate_identity_permitted": False,
        "osm_permitted": False,
        "rankings_permitted": False,
        "ct2l_permitted": False,
        "dialoguevpr_permitted": False,
        "h38_h61_permitted": False,
        "i01_i20_permitted": False,
        "network_permitted": False,
        "downloads_permitted": False,
        "output_root": "/run-output/worker",
        "one_shot": True,
        "reusable": False,
        "authorization_consumed": False,
        "historical_authorizations_reused": False,
    }
    authorization["authorization_id"] = "dq-dev647-authorization-sha256-" + hashlib.sha256(canonical({key: value for key, value in authorization.items() if key != "authorization_id"})).hexdigest()
    finalize_public_json_atomic(output_path=args.output, document=authorization)
    print(json.dumps({"status": "AUTHORIZED_NOT_CONSUMED", "authorization_sha256": sha(args.output), "authorization_id": authorization["authorization_id"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
