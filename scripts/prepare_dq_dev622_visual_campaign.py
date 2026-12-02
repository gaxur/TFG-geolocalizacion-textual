#!/usr/bin/env python3
"""Materializa campaña V7 DQ-DEV.6.22 sin autorización ni ejecución."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.ct2l_supervisor_v3 import atomic, sha

IDS = ("H28", "H29", "H31", "H33", "H36", "H37")
COPY = ("request.json", "profile.json", "context.json", "aliases.json", "decision-schema.json", "cache-manifest.json")
MODEL = {"id": "Qwen/Qwen3-VL-8B-Instruct", "revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b", "snapshot_sha256": "c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe"}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-campaign", type=Path, required=True)
    parser.add_argument("--cohort-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--future-run-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists() or args.future_run_root.exists():
        raise SystemExit("output nuevo ya existe")
    args.output_root.mkdir(parents=True)
    source = json.loads((args.source_campaign / "manifest.json").read_text())
    source_rows = {row["query_id"]: row for row in source["records"]}
    records = []
    for order, query_id in enumerate(IDS, 1):
        target = args.output_root / query_id
        target.mkdir()
        for name in COPY:
            shutil.copyfile(args.source_campaign / query_id / name, target / name)
        row = source_rows[query_id]
        records.append({**{key: value for key, value in row.items() if key != "output_root"}, "order": order, "output_root": str(args.future_run_root / query_id), "source_package_sha256": sha(args.source_campaign / query_id / "profile.json")})
    runner = ROOT / "scripts/run_dq_dev622_visual_campaign.py"
    container = ROOT / "scripts/run_dq_dev622_visual_container.py"
    worker = ROOT / "scripts/qwen3_vl_visual_question_worker_v9.py"
    manifest = {
        "schema_version": "1.0",
        "contract_version": "dq-dev622-v7-campaign-preparation-v1",
        "status": "PREPARED_PENDING_NEW_EXPLICIT_AUTHORIZATION",
        "parent_campaign_sha256": sha(args.source_campaign / "manifest.json"),
        "ordered_query_ids": list(IDS),
        "denominator": 6,
        "budget": {"maximum_calls": 6, "maximum_model_loads": 6, "maximum_new_tokens": 512, "automatic_retries": 0, "fallback": False, "batching": False},
        "model": MODEL,
        "runner_sha256": sha(runner),
        "container_sha256": sha(container),
        "worker_sha256": sha(worker),
        "worker_support_sha256": sha(ROOT / "research/dialoguevpr_visual_worker_v9.py"),
        "policy_sha256": sha(ROOT / "research/dialoguevpr_visual_answerability_v7.py"),
        "prompt_schema_unchanged": all(sha(args.output_root / query_id / name) == sha(args.source_campaign / query_id / name) for query_id in IDS for name in ("request.json", "decision-schema.json")),
        "cache_policy_sha256": sha(ROOT / "config/dq_dev66_triton_cache_policy.json"),
        "protocol_sha256": sha(args.cohort_root / "visual-protocol.json"),
        "cohort_sha256": sha(args.cohort_root / "cohort.json"),
        "rankings_manifest_sha256": sha(args.cohort_root / "rankings-manifest.json"),
        "historical_h28_included": True,
        "historical_outputs_reused": False,
        "historical_authorizations_reused": False,
        "records": records,
    }
    atomic(args.output_root / "manifest.json", manifest)
    request = {
        "schema_version": "1.0",
        "contract_version": "dq-dev622-v7-campaign-authorization-request-v1",
        "status": "PENDING_NEW_EXPLICIT_AUTHORIZATION",
        "approved": False,
        "gpu_authorized": False,
        "manifest_sha256": sha(args.output_root / "manifest.json"),
        "runner_sha256": manifest["runner_sha256"],
        "container_sha256": manifest["container_sha256"],
        "ordered_query_ids": list(IDS),
        "maximum_calls": 6,
        "maximum_model_loads": 6,
        "maximum_new_tokens": 512,
        "automatic_retries": 0,
        "fallback_permitted": False,
        "batching": False,
        "authorization_consumed": False,
        "supersedes_or_reuses_historical_authorization": False,
        "output_root": str(args.future_run_root),
    }
    atomic(args.output_root / "authorization.request.json", request)
    print(json.dumps({"status": manifest["status"], "manifest_sha256": sha(args.output_root / "manifest.json"), "authorization_request_sha256": sha(args.output_root / "authorization.request.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
