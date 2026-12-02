#!/usr/bin/env python3
"""Autoriza H29-H37 tras éxito H28 y fallo host post-contenedor."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.authorize_dq_dev623_visual_campaign import IDS, MANIFEST_SHA256, REQUEST_SHA256, call_id, now, sha
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

REMAINING = IDS[1:]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--prior-authorization", type=Path, required=True)
    parser.add_argument("--h28-run-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--operator", required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("autorización continuation ya existe")
    manifest = json.loads((args.campaign_root / "manifest.json").read_text())
    prior = json.loads(args.prior_authorization.read_text())
    supervisor = json.loads((args.h28_run_root / "supervisor.json").read_text())
    attempt = json.loads((args.h28_run_root / "attempt.json").read_text())
    if sha(args.campaign_root / "manifest.json") != MANIFEST_SHA256 or prior.get("contract_version") != "dq-dev623-v7-campaign-authorization-v1" or supervisor.get("status") != "SUCCEEDED" or supervisor.get("recovery", {}).get("inference_repeated") is not False or attempt.get("authorization_consumed") is not True:
        raise SystemExit("lineage H28/continuation incompatible")
    runner = ROOT / "scripts/run_dq_dev623_visual_campaign.py"
    entrypoint = ROOT / "scripts/run_dq_dev623_visual_container.py"
    rows = {row["query_id"]: row for row in manifest["records"]}
    records = [{"query_id": query_id, "call_id": call_id(MANIFEST_SHA256, query_id, rows[query_id]["request_sha256"]), "profile_sha256": rows[query_id]["profile_sha256"], "request_sha256": rows[query_id]["request_sha256"], "output_root": rows[query_id]["output_root"], "maximum_calls": 1, "maximum_model_loads": 1, "automatic_retries": 0} for query_id in REMAINING]
    authorization = {
        "schema_version": "1.0",
        "contract_version": "dq-dev623-v7-campaign-continuation-authorization-v2",
        "status": "OPERATOR_AUTHORIZED",
        "approved": True,
        "gpu_authorized": True,
        "approved_by": args.operator,
        "approved_at_utc": now(),
        "authorization_source": "explicit_operator_instruction_dq_dev623_continuation_after_host_permission_fix",
        "manifest_sha256": MANIFEST_SHA256,
        "authorization_request_sha256": REQUEST_SHA256,
        "supersedes_authorization_sha256": sha(args.prior_authorization),
        "h28_attempt_sha256": sha(args.h28_run_root / "attempt.json"),
        "h28_supervisor_sha256": sha(args.h28_run_root / "supervisor.json"),
        "consumed_query_ids": ["H28"],
        "ordered_query_ids": REMAINING,
        "records": records,
        "execution_supervisor_sha256": sha(runner),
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
        "maximum_calls": 5,
        "maximum_model_loads": 5,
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
        "h28_retry_permitted": False,
        "reusable": False,
    }
    args.output_root.mkdir(parents=True)
    finalize_public_json_atomic(output_path=args.output_root / "authorization.approved.json", document=authorization)
    print(json.dumps({"status": "FIVE_CALL_CONTINUATION_AUTHORIZED_PENDING_PREFLIGHT", "authorization_sha256": sha(args.output_root / "authorization.approved.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
