#!/usr/bin/env python3
"""Prepara raíz segura y recuperación pending sin inferencias."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.atomic_output_runtime import prepare_output_tree
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

CONSUMED_AUTH = "c12d5322bb61a8ee57d53ecd3c606c81e7475db60dd83fb0c1e10ec076535fca"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--output-root", type=Path, required=True); parser.add_argument("--artifact-root", type=Path, required=True); parser.add_argument("--historical-run", type=Path, required=True); parser.add_argument("--historical-result", type=Path, required=True); args = parser.parse_args()
    if args.artifact_root.exists(): raise SystemExit("artefactos DQ-DEV.6.32 existentes")
    historical = {"attempt_sha256": sha(args.historical_run / "attempt.json"), "supervisor_sha256": sha(args.historical_run / "supervisor.json"), "result_sha256": sha(args.historical_result / "result.json"), "manifest_sha256": sha(args.historical_result / "manifest.json"), "root_mode": oct(args.historical_run.stat().st_mode & 0o777), "qwen_dir_mode": oct((args.historical_run / "qwen-text").stat().st_mode & 0o777)}
    records = prepare_output_tree(args.output_root, ("qwen-text", "ct2l", "visual", "visual/package", "supervisor", "blind-review"), uid=os.getuid(), gid=os.getgid(), mode=0o750)
    args.artifact_root.mkdir(parents=True)
    plan = {"schema_version": "1.0", "contract_version": "dq-dev632-qwen-publication-recovery-plan-v1", "status": "PREPARED_NOT_AUTHORIZED", "query_id": "H28", "stage": "E0", "cause": {"host_uid": 1000, "host_gid": 1000, "container_default_uid": 0, "container_default_gid": 0, "historical_directory_mode": "0o775", "container_os_access_writable": False, "failure": "PermissionError creating atomic temporary"}, "correction": {"container_user": "1000:1000", "new_output_root": str(args.output_root.resolve()), "directory_mode": "0o750", "owner_uid": os.getuid(), "owner_gid": os.getgid(), "world_permissions": "none", "historical_permissions_modified": False, "atomic_mechanism": "backend.atlas_api.dialogue_sessions.atomic_write"}, "prepared_directories": records, "required_seams": ["qwen_text_atomic_write", "ct2l_atomic_public_json", "visual_raw_and_telemetry", "supervisor_atomic_json", "blind_review_atomic_json"], "execution_prohibited": True, "previous_qwen_call_consumed": True, "consumed_authorization_sha256": CONSUMED_AUTH, "retry_requires_independent_authorization": True, "historical_before": historical}
    finalize_public_json_atomic(output_path=args.artifact_root / "plan.json", document=plan)
    authorization = {"schema_version": "1.0", "contract_version": "dq-dev632-qwen-recovery-authorization-request-v1", "status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False, "plan_sha256": sha(args.artifact_root / "plan.json"), "supersedes_consumed_authorization_sha256": CONSUMED_AUTH, "previous_qwen_text_calls_consumed": 1, "previous_qwen_text_loads_consumed": 1, "maximum_calls": 0, "maximum_model_loads": 0, "proposed_future_limits_not_authorized": {"qwen_text_calls": 1, "qwen_text_loads": 1, "ct2l_calls": 1, "ct2l_loads": 1, "qwen3_vl_calls": 1, "qwen3_vl_loads": 1}, "automatic_retries": 0, "fallback_permitted": False, "human_answers_permitted": False, "e1_permitted": False, "ground_truth_permitted": False, "h38_h61_permitted": False, "runtime_activation_permitted": False, "output_root": str(args.output_root.resolve())}
    finalize_public_json_atomic(output_path=args.artifact_root / "authorization.request.json", document=authorization)
    print(json.dumps({"status": "PREPARED_NOT_AUTHORIZED", "plan_sha256": sha(args.artifact_root / "plan.json"), "authorization_request_sha256": sha(args.artifact_root / "authorization.request.json")}, sort_keys=True)); return 0


if __name__ == "__main__": raise SystemExit(main())
