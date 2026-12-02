#!/usr/bin/env python3
"""Materializa la autorización explícita y limitada DQ-DEV.6.31."""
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


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--plan", type=Path, required=True); parser.add_argument("--preflight", type=Path, required=True); parser.add_argument("--runtime-final", type=Path, required=True); parser.add_argument("--output", type=Path, required=True); parser.add_argument("--operator", required=True); parser.add_argument("--supersedes-unconsumed", type=Path); args = parser.parse_args()
    if args.output.exists(): raise SystemExit("autorización DQ-DEV.6.31 existente")
    plan, preflight, runtime = (json.loads(path.read_text()) for path in (args.plan, args.preflight, args.runtime_final))
    if plan.get("query_id") != "H28" or plan.get("stage") != "E0" or preflight.get("status") != "PASS" or runtime.get("decision") != "VISUAL_V8_RUNTIME_READY_FOR_AUTHORIZATION": raise SystemExit("lineage DQ-DEV.6.31 incompatible")
    supervisor = ROOT / "scripts/run_dq_dev631_h28_e0.py"; entrypoint = ROOT / "scripts/run_dq_dev631_visual_container.py"
    supersedes = sha(args.supersedes_unconsumed) if args.supersedes_unconsumed else None
    authorization = {"schema_version": "1.0", "contract_version": "dq-dev631-h28-e0-authorization-v1", "status": "OPERATOR_AUTHORIZED", "approved": True, "gpu_authorized": True, "approved_by": args.operator, "approved_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"), "authorization_source": "explicit_operator_instruction_dq_dev631", "supersedes_unconsumed_authorization_sha256": supersedes, "supersession_reason": "pre_execution_preflight_field_fix_no_attempt_created" if supersedes else None, "query_id": "H28", "stage": "E0", "plan_sha256": sha(args.plan), "preflight_sha256": sha(args.preflight), "runtime_final_manifest_sha256": sha(args.runtime_final), "execution_supervisor_sha256": sha(supervisor), "visual_entrypoint_sha256": sha(entrypoint), "qwen_text_worker_sha256": sha(ROOT / "scripts/run_dialogue_freetext_worker.py"), "ct2l_worker_sha256": sha(ROOT / "scripts/run_mvp_dialogue_worker.py"), "qwen3_vl_worker_sha256": sha(ROOT / "scripts/qwen3_vl_visual_question_worker_v10.py"), "policy_v8_sha256": sha(ROOT / "research/dialoguevpr_visual_grounding_v8.py"), "support_v10_sha256": sha(ROOT / "research/dialoguevpr_visual_worker_v10.py"), "maximum_calls": 3, "maximum_model_loads": 3, "qwen_text_calls": 1, "qwen_text_loads": 1, "ct2l_calls": 1, "ct2l_loads": 1, "qwen3_vl_calls": 1, "qwen3_vl_loads": 1, "maximum_new_tokens": 512, "automatic_retries": 0, "fallback_permitted": False, "batching": False, "sequential_models_only": True, "release_between_models_required": True, "human_answers_permitted": False, "e1_permitted": False, "ground_truth_permitted": False, "references_permitted": False, "h38_h61_permitted": False, "dq_pilot_permitted": False, "reranker_permitted": False, "osm_verifier_permitted": False, "network_permitted": False, "output_root": "/tmp/opencode/dq-dev631-v8-h28-e0-run-v1", "reusable": False}
    finalize_public_json_atomic(output_path=args.output, document=authorization)
    print(json.dumps({"status": "AUTHORIZED_H28_E0_ONLY", "authorization_sha256": sha(args.output)}, sort_keys=True)); return 0


if __name__ == "__main__": raise SystemExit(main())
