#!/usr/bin/env python3
"""Prepara H28/E0 V8 sin ejecutar Qwen, CT2L o Qwen3-VL."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

RUNTIME_FINAL_SHA256 = "227095329cfde966b335c6a3c43d56633c6e254055a1fffc8c66cb3ee48c7c3a"
RUNTIME_PROFILE_SHA256 = "308b1c3e8f36f231081b93774ffaee01b170a59b1faf911d487bf2a0fc7d3bb7"
QUERY_IDS = ("H28", "H29", "H31", "H33", "H36", "H37")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def write(path: Path, document: dict) -> None:
    finalize_public_json_atomic(output_path=path, document=document)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--runtime-final-manifest", type=Path, required=True)
    parser.add_argument("--rankings-manifest", type=Path, required=True)
    parser.add_argument("--dq59-root", type=Path, required=True)
    parser.add_argument("--resource-preflight", type=Path, required=True)
    parser.add_argument("--qwen-preflight", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--future-run-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists() or args.future_run_root.exists():
        raise SystemExit("output/future run DQ-DEV.6.30 existente")
    if sha(args.runtime_final_manifest) != RUNTIME_FINAL_SHA256 or sha(args.runtime_root / "runtime-profile.json") != RUNTIME_PROFILE_SHA256:
        raise SystemExit("runtime DQ-DEV.6.29 divergente")
    coverage = json.loads((args.runtime_root / "coverage.json").read_text())
    rankings = json.loads(args.rankings_manifest.read_text())
    ranking_by = {row["query_id"]: row for row in rankings["records"]}
    candidates = []
    for order, query_id in enumerate(QUERY_IDS, 1):
        row = next(item for item in coverage["records"] if item["query_id"] == query_id)
        ranking = ranking_by[query_id]
        plan_path = args.dq59_root / f"pending/{query_id}/A0-R0/plan.json"
        integrity = plan_path.is_file() and ranking["status"] == "VALID" and ranking["validation"]["candidate_count"] == 253 and sha(Path(ranking["ranking_path"])) == ranking["ranking_sha256"]
        candidates.append({"query_id": query_id, "frozen_order": order, "visual_coverage": row["eligible_cached_proxies"], "ranking_complete": ranking["validation"]["candidate_count"] == 253, "ranking_sha256": ranking["ranking_sha256"], "cache_and_plan_integrity": integrity, "selection_score": [-row["eligible_cached_proxies"], order]})
    eligible = [row for row in candidates if row["ranking_complete"] and row["cache_and_plan_integrity"] and row["visual_coverage"] >= 2]
    selected = sorted(eligible, key=lambda row: (row["selection_score"], row["query_id"]))[0]
    if selected["query_id"] != "H28":
        raise SystemExit("selección predeclarada no produce H28")
    query_id = selected["query_id"]
    source_plan_path = args.dq59_root / f"pending/{query_id}/A0-R0/plan.json"
    source_plan = json.loads(source_plan_path.read_text())
    description = source_plan["retrieval_input"]["text"]
    future_command = [sys.executable, str(ROOT / "scripts/run_dq_dev630_visual_e0.py"), "--mode", "execute", "--plan", str((args.output_root / "plan.json").resolve()), "--authorization", str((args.output_root / "authorization.request.json").resolve()), "--resource-preflight", str(args.resource_preflight.resolve()), "--output-root", str(args.future_run_root.resolve())]
    persistence = {"root": str(args.future_run_root.resolve()), "must_not_exist_before_execution": True, "artifacts": ["attempt.json", "supervisor.json", "description-original.json", "literal-transcript-E0.json", "qwen-text/request.json", "qwen-text/raw-output.json", "qwen-text/compiled-query.json", "qwen-text/telemetry.json", "ct2l/request.json", "ct2l/ranking.json", "ct2l/telemetry.json", "visual/context.json", "visual/aliases.json", "visual/decision-schema.json", "visual/cache-manifest.json", "visual/selection-audit.json", "visual/request.json", "visual/profile.json", "visual/worker/raw-output.json", "visual/worker/telemetry.json", "visual/worker/response.json", "visual/worker/audit-sidecar.json", "visual/worker/commit.json", "visual/worker/failure.json", "question-policy-decision.json", "lineage.json", "blind-review/package.json"]}
    plan = {"schema_version": "1.0", "contract_version": "dq-dev630-freetext-v8-e0-plan-v1", "status": "PREPARED_NOT_AUTHORIZED", "query_id": query_id, "stage": "E0", "scope": "single_development_exploratory_E0_only", "selection": {"policy": "maximum_verified_visual_coverage_then_frozen_cohort_order_v1", "ground_truth_used": False, "geographic_results_used": False, "perceptual_results_used": False, "records": candidates, "selected_query_id": query_id, "tie": {"maximum_coverage": 4, "tied_query_ids": ["H28", "H33"], "resolved_by": "frozen_cohort_order", "selected": "H28"}}, "description": {"literal": description, "sha256": hashlib.sha256(description.encode()).hexdigest(), "source_plan_sha256": sha(source_plan_path)}, "baseline_capability_evidence": {"ranking_sha256": selected["ranking_sha256"], "purpose": "preflight_only_not_future_E0_output", "future_ranking_must_be_new": True, "candidate_count": 253}, "flow": ["persist_original_description", "qwen3_8b_compile_en_cartographic_E0", "release_qwen3_8b", "ct2l_exhaustive_253_E0", "release_ct2l", "build_visual_context_from_new_E0_ranking", "qwen3_vl_8b_worker_v10_once", "release_qwen3_vl", "persist_common_question_policy_decision", "prepare_blind_review_if_ASK", "stop_before_human_answer_and_E1"], "execution": {"sequential_models_only": True, "cross_model_coexistence_permitted": False, "automatic_retries": 0, "fallback_generative": False, "batching": False, "network": False, "ground_truth": False, "h38_h61": False, "e1_permitted": False}, "identities": {"runtime_final_manifest_sha256": sha(args.runtime_final_manifest), "runtime_profile_sha256": sha(args.runtime_root / "runtime-profile.json"), "evidence_catalogue_sha256": sha(args.runtime_root / "evidence-catalogue.json"), "coverage_sha256": sha(args.runtime_root / "coverage.json"), "qwen_text_snapshot_preflight_sha256": sha(args.qwen_preflight), "resource_preflight_sha256": sha(args.resource_preflight), "ct2l_checkpoint_sha256": source_plan["calls"][0]["model_artifact_sha256"], "ct2l_clip_sha256": source_plan["runtime_identity"]["clip_weights_sha256"], "ct2l_runtime_config_sha256": source_plan["runtime_identity"]["runtime_config_sha256"], "ct2l_region_config_sha256": source_plan["runtime_identity"]["region_config_sha256"], "cvg_commit": source_plan["runtime_identity"]["cvg_commit"], "cvg_utils_sha256": source_plan["runtime_identity"]["cvg_utils_sha256"]}, "persistence": persistence, "blind_review": {"prepared_only_if_action": "ASK", "status": "PERCEPTUAL_REVIEW_PENDING", "hide": ["ground_truth", "coordinates", "correct_candidate", "ranking", "scores", "historical_results"], "human_answer_requested": False, "advance_e1": False}, "future_execution_command": future_command}
    args.output_root.mkdir(parents=True)
    write(args.output_root / "plan.json", plan)
    authorization = {"schema_version": "1.0", "contract_version": "dq-dev630-freetext-v8-e0-authorization-request-v1", "status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False, "plan_sha256": sha(args.output_root / "plan.json"), "query_id": query_id, "stage": "E0", "maximum_calls": 0, "maximum_model_loads": 0, "effective_limits": {"qwen_text_calls": 0, "qwen_text_loads": 0, "ct2l_calls": 0, "ct2l_loads": 0, "qwen3_vl_calls": 0, "qwen3_vl_loads": 0}, "proposed_future_limits_not_authorized": {"qwen_text_calls": 1, "qwen_text_loads": 1, "ct2l_calls": 1, "ct2l_loads": 1, "qwen3_vl_calls": 1, "qwen3_vl_loads": 1, "visual_maximum_new_tokens": 512}, "automatic_retries": 0, "fallback_permitted": False, "batching": False, "sequential_models_only": True, "human_answers_permitted": False, "e1_permitted": False, "ground_truth_permitted": False, "h38_h61_permitted": False, "runtime_activation_permitted": False, "historical_authorizations_reused": False, "future_run_root": str(args.future_run_root.resolve()), "future_execution_command": future_command}
    write(args.output_root / "authorization.request.json", authorization)
    review_template = {"schema_version": "1.0", "contract_version": "dq-dev630-v8-e0-blind-review-template-v1", "status": "NOT_MATERIALIZED_UNTIL_ASK", "query_ref": "BLIND_PENDING", "question": None, "question_sha256": None, "views": [], "rubric": ["photographic_grounding", "observability", "contestability", "presupposition_safety", "discriminative_utility", "temporal_stability", "spatial_relation_safety"], "blindness": {"ground_truth": False, "coordinates": False, "candidate_identity": False, "rankings": False, "scores": False, "historical_results": False}, "review_performed": False, "answer_question": False, "advance_e1": False}
    write(args.output_root / "blind-review.template.json", review_template)
    manifest = {"schema_version": "1.0", "contract_version": "dq-dev630-first-visual-trajectory-preparation-v1", "decision": "PREFLIGHT_PENDING", "query_id": query_id, "plan_sha256": sha(args.output_root / "plan.json"), "authorization_request_sha256": sha(args.output_root / "authorization.request.json"), "blind_review_template_sha256": sha(args.output_root / "blind-review.template.json"), "future_run_root_absent": not args.future_run_root.exists(), "approved": False, "gpu_authorized": False, "maximum_calls": 0, "maximum_model_loads": 0, "models_loaded": 0, "physical_inferences": 0, "e1_executed": False}
    write(args.output_root / "manifest.json", manifest)
    print(json.dumps({"status": "PREPARED_NOT_AUTHORIZED", "query_id": query_id, "manifest_sha256": sha(args.output_root / "manifest.json")}, sort_keys=True))
    return 0


if __name__ == "__main__": raise SystemExit(main())
