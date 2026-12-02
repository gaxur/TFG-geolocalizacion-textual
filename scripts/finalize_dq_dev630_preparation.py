#!/usr/bin/env python3
"""Congela DQ-DEV.6.30 sin convertir propuesta en autorización."""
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
    parser = argparse.ArgumentParser()
    parser.add_argument("--preparation-root", type=Path, required=True)
    parser.add_argument("--preflight", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): raise SystemExit("manifest final DQ-DEV.6.30 existente")
    preparation = json.loads((args.preparation_root / "manifest.json").read_text())
    authorization = json.loads((args.preparation_root / "authorization.request.json").read_text())
    preflight = json.loads(args.preflight.read_text())
    if preparation.get("query_id") != "H28" or preflight.get("status") != "PASS": raise SystemExit("preparación/preflight incompatible")
    if authorization.get("approved") is not False or authorization.get("gpu_authorized") is not False or authorization.get("maximum_calls") != 0 or authorization.get("maximum_model_loads") != 0: raise SystemExit("autorización pending divergente")
    document = {"schema_version": "1.0", "contract_version": "dq-dev630-first-visual-trajectory-final-manifest-v1", "decision": "VISUAL_V8_FIRST_TRAJECTORY_READY_FOR_EXPLICIT_AUTHORIZATION", "query_id": "H28", "stage": "E0", "preparation_manifest_sha256": sha(args.preparation_root / "manifest.json"), "plan_sha256": sha(args.preparation_root / "plan.json"), "authorization_request_sha256": sha(args.preparation_root / "authorization.request.json"), "blind_review_template_sha256": sha(args.preparation_root / "blind-review.template.json"), "preflight_sha256": sha(args.preflight), "plan_runner_sha256": sha(ROOT / "scripts/run_dq_dev630_visual_e0.py"), "approved": False, "gpu_authorized": False, "maximum_calls": 0, "maximum_model_loads": 0, "proposed_future_physical_calls": {"qwen_text": 1, "ct2l": 1, "qwen3_vl": 1}, "automatic_retries": 0, "fallback": False, "runtime_activated": False, "attempt_created": False, "models_loaded": 0, "physical_inferences": 0, "human_answers_requested": 0, "e1_executed": False, "ground_truth_used": False, "h38_h61_opened": False, "awaiting_operator_decision": True}
    finalize_public_json_atomic(output_path=args.output, document=document)
    print(json.dumps({"decision": document["decision"], "manifest_sha256": sha(args.output)}, sort_keys=True))
    return 0


if __name__ == "__main__": raise SystemExit(main())
