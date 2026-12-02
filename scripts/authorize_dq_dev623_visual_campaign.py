#!/usr/bin/env python3
"""Materializa autorización DQ-DEV.6.23 ligada a campaña V7 v4."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

MANIFEST_SHA256 = "dbbe36467581be120ebd55463b5c23886b74202242e07461e8ddcbff67e5be48"
REQUEST_SHA256 = "b9fb29e16f19811a746ccf7d775ab88ff3a53bdc9452892a65c97e87b887bf31"
IDS = ["H28", "H29", "H31", "H33", "H36", "H37"]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def call_id(manifest_sha256: str, query_id: str, request_sha256: str) -> str:
    payload = json.dumps({"manifest_sha256": manifest_sha256, "query_id": query_id, "request_sha256": request_sha256}, sort_keys=True, separators=(",", ":")).encode()
    return "dq-dev623-call-sha256-" + hashlib.sha256(payload).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--operator", required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("autorización DQ-DEV.6.23 ya existe")
    manifest_path = args.campaign_root / "manifest.json"
    request_path = args.campaign_root / "authorization.request.json"
    if sha(manifest_path) != MANIFEST_SHA256 or sha(request_path) != REQUEST_SHA256:
        raise SystemExit("identidad v4 divergente")
    manifest = json.loads(manifest_path.read_text())
    request = json.loads(request_path.read_text())
    if manifest.get("status") != "PREPARED_PENDING_NEW_EXPLICIT_AUTHORIZATION" or request.get("status") != "PENDING_NEW_EXPLICIT_AUTHORIZATION" or request.get("approved") is not False or request.get("gpu_authorized") is not False:
        raise SystemExit("solicitud pending incompatible")
    if manifest.get("ordered_query_ids") != IDS or manifest.get("budget") != {"maximum_calls": 6, "maximum_model_loads": 6, "maximum_new_tokens": 512, "automatic_retries": 0, "fallback": False, "batching": False}:
        raise SystemExit("cohorte o presupuesto divergente")
    supervisor = ROOT / "scripts/run_dq_dev623_visual_campaign.py"
    entrypoint = ROOT / "scripts/run_dq_dev623_visual_container.py"
    records = []
    for row in manifest["records"]:
        records.append({"query_id": row["query_id"], "call_id": call_id(MANIFEST_SHA256, row["query_id"], row["request_sha256"]), "profile_sha256": row["profile_sha256"], "request_sha256": row["request_sha256"], "output_root": row["output_root"], "maximum_calls": 1, "maximum_model_loads": 1, "automatic_retries": 0})
    authorization = {
        "schema_version": "1.0",
        "contract_version": "dq-dev623-v7-campaign-authorization-v1",
        "status": "OPERATOR_AUTHORIZED",
        "approved": True,
        "gpu_authorized": True,
        "approved_by": args.operator,
        "approved_at_utc": now(),
        "authorization_source": "explicit_operator_instruction_dq_dev623",
        "manifest_sha256": MANIFEST_SHA256,
        "authorization_request_sha256": REQUEST_SHA256,
        "execution_supervisor_sha256": sha(supervisor),
        "container_entrypoint_sha256": sha(entrypoint),
        "validated_launcher_sha256": manifest["runner_sha256"],
        "validated_container_sha256": manifest["container_sha256"],
        "cache_policy_sha256": manifest["cache_policy_sha256"],
        "worker_sha256": manifest["worker_sha256"],
        "worker_support_sha256": manifest["worker_support_sha256"],
        "policy_sha256": manifest["policy_sha256"],
        "protocol_sha256": manifest["protocol_sha256"],
        "cohort_sha256": manifest["cohort_sha256"],
        "rankings_manifest_sha256": manifest["rankings_manifest_sha256"],
        "model": manifest["model"],
        "ordered_query_ids": IDS,
        "records": records,
        "maximum_calls": 6,
        "maximum_model_loads": 6,
        "maximum_new_tokens": 512,
        "automatic_retries": 0,
        "fallback_permitted": False,
        "batching": False,
        "ground_truth_permitted": False,
        "ct2l_permitted": False,
        "qwen_text_permitted": False,
        "dq_pilot_permitted": False,
        "e1_permitted": False,
        "human_answers_permitted": False,
        "h38_h61_permitted": False,
        "reusable": False,
    }
    args.output_root.mkdir(parents=True)
    finalize_public_json_atomic(output_path=args.output_root / "authorization.approved.json", document=authorization)
    print(json.dumps({"status": "AUTHORIZED_PENDING_CURRENT_PREFLIGHT", "authorization_sha256": sha(args.output_root / "authorization.approved.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
