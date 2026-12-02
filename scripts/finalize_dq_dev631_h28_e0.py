#!/usr/bin/env python3
"""Cierra H28/E0 tras fallo Qwen sin repetir ni continuar."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--run-root", type=Path, required=True); parser.add_argument("--authorization", type=Path, required=True); parser.add_argument("--output-root", type=Path, required=True); args = parser.parse_args()
    if args.output_root.exists(): raise SystemExit("cierre DQ-DEV.6.31 existente")
    attempt = json.loads((args.run_root / "attempt.json").read_text()); supervisor = json.loads((args.run_root / "supervisor.json").read_text())
    if attempt.get("authorization_consumed") is not True or supervisor.get("status") != "FAILED" or len(supervisor.get("stages", [])) != 1 or supervisor["stages"][0].get("component") != "qwen_text": raise SystemExit("run DQ-DEV.6.31 no coincide con fallo esperado")
    stage = supervisor["stages"][0]; stderr = stage.get("stderr", "")
    if stage.get("returncode") == 0 or "PermissionError" not in stderr or "/run-output/.compiled-query.json" not in stderr: raise SystemExit("causa de fallo Qwen no verificable")
    observed = [row for sample in stage["gpu_snapshots"] for row in sample["processes"]]
    args.output_root.mkdir(parents=True)
    result = {"schema_version": "1.0", "contract_version": "dq-dev631-h28-e0-result-v1", "decision": "VISUAL_V8_H28_E0_TECHNICAL_FAILED", "query_id": "H28", "stage": "E0", "failure": {"component": "qwen_text", "kind": "QWEN_TEXT_PUBLICATION_FAILED_AFTER_INFERENCE", "error_type": "PermissionError", "failure_boundary": "atomic_output_publication", "model_loaded": True, "physical_inference_started_and_completed_generation": True, "generated_output_recoverable": False, "compiled_query_persisted": False, "cause": "host run-output directory was not writable by container root under current mapping"}, "budget_consumption": {"qwen_text_calls": 1, "qwen_text_loads": 1, "ct2l_calls": 0, "ct2l_loads": 0, "qwen3_vl_calls": 0, "qwen3_vl_loads": 0, "total_calls": 1, "total_model_loads": 1, "automatic_retries": 0, "fallbacks": 0}, "resources": {"qwen_stage_duration_ms": stage["duration_ms"], "gpu_samples": len(stage["gpu_snapshots"]), "maximum_reported_memory_mib": max((int(row["used_memory_mib"]) for row in observed if row["used_memory_mib"].isdigit()), default=None)}, "artifacts": {"attempt_sha256": sha(args.run_root / "attempt.json"), "supervisor_sha256": sha(args.run_root / "supervisor.json"), "description_sha256": sha(args.run_root / "description-original.json"), "transcript_sha256": sha(args.run_root / "literal-transcript-E0.json"), "qwen_request_sha256": sha(args.run_root / "qwen-text/request.json"), "compiled_query_exists": (args.run_root / "qwen-text/compiled-query.json").exists(), "ct2l_root_exists": (args.run_root / "ct2l").exists(), "visual_worker_exists": (args.run_root / "visual/worker").exists(), "question_policy_decision_exists": (args.run_root / "question-policy-decision.json").exists()}, "protocol": {"authorization_sha256": sha(args.authorization), "authorization_consumed": True, "retry_executed": False, "ct2l_started": False, "qwen3_vl_started": False, "human_answer_requested": False, "e1_executed": False, "ground_truth_used": False, "h38_h61_opened": False, "blind_review_package_created": False}, "prospective_fix_not_executed": {"require_writable_chmod_or_container_user_alignment_before_model_call": True, "new_supervisor_identity_required": True, "new_preflight_required": True, "new_authorization_required": True, "qwen_retry_requires_explicit_new_authorization": True}}
    finalize_public_json_atomic(output_path=args.output_root / "result.json", document=result)
    manifest = {"schema_version": "1.0", "contract_version": "dq-dev631-h28-e0-final-manifest-v1", "decision": result["decision"], "result_sha256": sha(args.output_root / "result.json"), "authorization_sha256": sha(args.authorization), "attempt_sha256": result["artifacts"]["attempt_sha256"], "supervisor_sha256": result["artifacts"]["supervisor_sha256"], "physical_calls_consumed": 1, "model_loads_consumed": 1, "automatic_retries": 0, "ct2l_calls": 0, "qwen3_vl_calls": 0, "ask": 0, "stop": 0, "abstain": 0, "error": 1, "human_answers": 0, "e1_executed": False}
    finalize_public_json_atomic(output_path=args.output_root / "manifest.json", document=manifest)
    print(json.dumps({"decision": manifest["decision"], "manifest_sha256": sha(args.output_root / "manifest.json"), "calls_consumed": 1}, sort_keys=True)); return 0


if __name__ == "__main__": raise SystemExit(main())
