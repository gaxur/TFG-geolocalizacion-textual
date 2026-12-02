#!/usr/bin/env python3
"""Recupera el supervisor H28 sin repetir la inferencia consumida."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_dq_dev622_visual_campaign import atomic
from scripts.dq_dev622_environment import sha256


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, required=True)
    args = parser.parse_args()
    attempt = json.loads((args.run_root / "attempt.json").read_text())
    worker = args.run_root / "worker"
    telemetry = json.loads((worker / "telemetry.json").read_text())
    commit = json.loads((worker / "commit.json").read_text())
    required = ("raw-output.json", "response.json", "audit-sidecar.json", "telemetry.json", "commit.json")
    if attempt.get("authorization_consumed") is not True or telemetry.get("status") != "completed" or commit.get("status") != "committed" or any(not (worker / name).is_file() for name in required):
        raise SystemExit("H28 no recuperable como éxito")
    document = {
        "schema_version": "1.0",
        "contract_version": "dq-dev623-v7-supervisor-recovered-v1",
        "query_id": "H28",
        "call_id": attempt["call_id"],
        "status": "SUCCEEDED",
        "duration_ms": telemetry["elapsed_ms"],
        "returncode": None,
        "returncode_not_persisted_due_to_host_permission_error": True,
        "worker_commit": True,
        "worker_failure": False,
        "raw_output_preserved": True,
        "automatic_retries": 0,
        "fallback": False,
        "physical_inferences": 1,
        "model_loads": 1,
        "generated_tokens": telemetry["generation"]["generated_tokens_observed"],
        "gpu_monitor": {"sample_count": None, "compute_process_observations": None, "maximum_reported_memory_mib": None, "snapshots_not_persisted_due_to_host_permission_error": True},
        "recovery": {"inference_repeated": False, "permissions_only_repaired": True, "commit_sha256": sha256(worker / "commit.json"), "telemetry_sha256": sha256(worker / "telemetry.json")},
    }
    atomic(args.run_root / "supervisor.json", document)
    print(json.dumps({"status": "H28_SUPERVISOR_RECOVERED_NO_RETRY", "supervisor_sha256": sha256(args.run_root / "supervisor.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
