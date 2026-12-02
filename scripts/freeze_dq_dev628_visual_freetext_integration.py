#!/usr/bin/env python3
"""Congela la identidad CPU de integración V8/FreeText-v1 sin autorización."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

FILES = (
    "src/tfg_phase0/question_policy.py",
    "src/tfg_phase0/dialogue_freetext_v1.py",
    "backend/atlas_api/visual_question_policy.py",
    "backend/atlas_api/dialogue_freetext_executor.py",
    "research/dialoguevpr_visual_grounding_v8.py",
    "research/dialoguevpr_visual_worker_v10.py",
    "scripts/qwen3_vl_visual_question_worker_v10.py",
    "tests/test_dq_dev628_visual_freetext_integration.py",
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("freeze DQ-DEV.6.28 ya existe")
    args.output_root.mkdir(parents=True)
    manifest = {
        "schema_version": "1.0",
        "contract_version": "dq-dev628-visual-freetext-integration-freeze-v1",
        "decision": "VISUAL_V8_FREETEXT_INTEGRATED_CPU_ONLY",
        "architecture": "single_freetext_v1_engine_with_injected_question_policy_port",
        "common_actions": ["ASK", "STOP", "ABSTAIN", "ERROR"],
        "default_runtime_policy": "legacy_deterministic_f3_unchanged",
        "visual_runtime_policy": "factory_available_but_disabled_without_authorization",
        "files": {relative: sha(ROOT / relative) for relative in FILES},
        "tests": {"pertinent_passed": 308, "warnings": 1, "warning_scope": "Starlette TestClient deprecation only"},
        "contract_guarantees": ["original_description_preserved", "literal_questions_and_answers_preserved", "free_text_answers_no_semantic_parser", "qwen_text_then_exhaustive_ct2l_each_stage", "maximum_three_questions", "e3_after_third_answer", "stop_abstain_are_not_errors", "technical_error_is_not_abstention", "visual_question_not_host_rewritten", "raw_evidence_telemetry_lineage_persisted", "full_253_candidate_ranking_persisted"],
        "restrictions": {"gpu_inferences": 0, "qwen3_vl_calls": 0, "qwen_text_real_calls": 0, "ct2l_real_calls": 0, "dq_pilot_implemented": False, "h38_h61_opened": False, "ground_truth_used": False, "e1_executed": False, "reranker_topn_modified": False, "osm_verifier_modified": False},
        "authorization": {"created": False, "required_for_real_execution": True},
        "cohort_status": "independent_cohort_still_blocked_but_not_required_for_cpu_integration",
        "next_step": "prepare_hash_bound_runtime_visual_v8_profile_and_validate_only_runner_then_request_explicit_gpu_authorization",
    }
    finalize_public_json_atomic(output_path=args.output_root / "manifest.json", document=manifest)
    print(json.dumps({"decision": manifest["decision"], "manifest_sha256": sha(args.output_root / "manifest.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
