#!/usr/bin/env python3
"""Autoriza una inferencia DQ-DEV.6.6 tras cache validate y stable-swap-v2."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

CONSUMED = [
    "1d45f0791088e41957b48d6e962fcaba76334e62b4f1fb051ec469d9ae2d359c",
    "1e0d865beff959d593656303c79b6cce91376215fe3013d3dd1433bda9b6832e",
]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pilot-root", type=Path, required=True)
    parser.add_argument("--validate-supervisor", type=Path, required=True)
    parser.add_argument("--resource-preflight", type=Path, required=True)
    parser.add_argument("--panel-gate", type=Path, required=True)
    parser.add_argument("--human-review", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--operator", required=True)
    args = parser.parse_args()
    if args.output_root.exists() or args.run_root.exists():
        raise SystemExit("authorization/output ya existe")
    profile = json.loads((args.pilot_root / "profile.json").read_text())
    plan = json.loads((args.pilot_root / "plan.json").read_text())
    validation = json.loads(args.validate_supervisor.read_text())
    preflight = json.loads(args.resource_preflight.read_text())
    gate = json.loads(args.panel_gate.read_text())
    review = json.loads(args.human_review.read_text())
    states = subprocess.run(["docker", "inspect", "-f", "{{.State.Status}}", "f8d9f5e13bd5", "01465c8a4c70", "c924cd13ecd6"],
                            capture_output=True, text=True, check=True).stdout.split()
    compute = subprocess.run(["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, check=True).stdout.strip()
    validation_stdout = validation.get("stdout", "")
    passed = (plan["status"] == "PREPARED_NOT_AUTHORIZED" and validation["status"] == "VALIDATION_PASS"
              and "DQ_DEV66_CONTAINER_PREFLIGHT_PASS" in validation_stdout and '"loaded_with_ctypes": true' in validation_stdout
              and preflight["status"] == "PASS" and preflight["gate"]["passed"] is True
              and gate["status"] == "H26_VISUAL_PANEL_APPROVED" and gate["human_review_sha256"] == sha(args.human_review)
              and review["context_sha256"] == gate["context_sha256"] == sha(args.pilot_root / "context.json")
              and states == ["exited"] * 3 and not compute)
    args.output_root.mkdir(parents=True)
    check = {"schema_version": "1.0", "contract_version": "dq-dev66-combined-preflight-v1",
             "status": "PASS" if passed else "BLOCKED", "recorded_at_utc": now(), "container_states": states,
             "compute_processes": [] if not compute else compute.splitlines(), "profile_sha256": sha(args.pilot_root / "profile.json"),
             "plan_sha256": sha(args.pilot_root / "plan.json"), "validate_supervisor_sha256": sha(args.validate_supervisor),
             "resource_preflight_sha256": sha(args.resource_preflight), "panel_gate_sha256": sha(args.panel_gate),
             "human_review_sha256": sha(args.human_review), "consumed_authorizations_reused": False}
    finalize_public_json_atomic(output_path=args.output_root / "combined-preflight.json", document=check)
    if not passed:
        print(json.dumps({"status": "BLOCKED_BY_PREFLIGHT"}))
        return 2
    authorization = {"schema_version": "1.0", "contract_version": "dq-dev66-visual-pilot-authorization-v1",
                     "status": "OPERATOR_AUTHORIZED", "approved": True, "gpu_authorized": True,
                     "approved_by": args.operator, "approved_at_utc": now(),
                     "profile_sha256": sha(args.pilot_root / "profile.json"), "plan_sha256": sha(args.pilot_root / "plan.json"),
                     "request_sha256": sha(args.pilot_root / "request.json"), "context_sha256": sha(args.pilot_root / "context.json"),
                     "launcher_sha256": profile["launcher_sha256"], "container_supervisor_sha256": profile["container_supervisor_sha256"],
                     "cache_policy_sha256": profile["cache_policy_sha256"], "worker_sha256": profile["worker_sha256"],
                     "resource_preflight_sha256": sha(args.resource_preflight),
                     "combined_preflight_sha256": sha(args.output_root / "combined-preflight.json"),
                     "maximum_calls": 1, "automatic_retries": 0, "output_root": str(args.run_root / "worker"),
                     "qwen_text_authorized": False, "ct2l_authorized": False, "network_permitted": False,
                     "ground_truth_permitted": False, "h38_h61_permitted": False, "fallback_permitted": False,
                     "consumed_authorization_sha256": None, "supersedes_consumed_authorization_sha256": CONSUMED[-1],
                     "all_prior_consumed_authorization_sha256": CONSUMED}
    finalize_public_json_atomic(output_path=args.output_root / "authorization.approved.json", document=authorization)
    print(json.dumps({"status": "AUTHORIZED_NOT_CONSUMED", "authorization_sha256": sha(args.output_root / "authorization.approved.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
