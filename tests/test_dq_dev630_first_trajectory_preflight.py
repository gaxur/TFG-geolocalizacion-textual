import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PREP = Path("/tmp/opencode/dq-dev630-v8-h28-e0-preparation-v1")
PREFLIGHT = Path("/tmp/opencode/dq-dev630-v8-h28-e0-preflight-v1.json")


def test_selection_is_coverage_then_frozen_order_without_results():
    plan = json.loads((PREP / "plan.json").read_text())
    selection = plan["selection"]
    assert selection["selected_query_id"] == "H28"
    assert selection["tie"] == {"maximum_coverage": 4, "tied_query_ids": ["H28", "H33"], "resolved_by": "frozen_cohort_order", "selected": "H28"}
    assert selection["ground_truth_used"] is False and selection["geographic_results_used"] is False and selection["perceptual_results_used"] is False
    assert all(row["ranking_complete"] and row["cache_and_plan_integrity"] for row in selection["records"])


def test_plan_requires_new_e0_ranking_and_sequential_release():
    plan = json.loads((PREP / "plan.json").read_text())
    assert plan["baseline_capability_evidence"]["future_ranking_must_be_new"] is True
    assert plan["flow"][:6] == ["persist_original_description", "qwen3_8b_compile_en_cartographic_E0", "release_qwen3_8b", "ct2l_exhaustive_253_E0", "release_ct2l", "build_visual_context_from_new_E0_ranking"]
    assert plan["execution"]["sequential_models_only"] is True and plan["execution"]["cross_model_coexistence_permitted"] is False
    assert plan["execution"]["e1_permitted"] is False


def test_authorization_is_pending_zero_with_separate_proposal():
    authorization = json.loads((PREP / "authorization.request.json").read_text())
    assert authorization["approved"] is False and authorization["gpu_authorized"] is False
    assert authorization["maximum_calls"] == authorization["maximum_model_loads"] == 0
    assert set(authorization["effective_limits"].values()) == {0}
    assert authorization["proposed_future_limits_not_authorized"] == {"qwen_text_calls": 1, "qwen_text_loads": 1, "ct2l_calls": 1, "ct2l_loads": 1, "qwen3_vl_calls": 1, "qwen3_vl_loads": 1, "visual_maximum_new_tokens": 512}
    assert authorization["human_answers_permitted"] is False and authorization["e1_permitted"] is False


def test_persistence_and_blind_review_are_prepared_not_fabricated():
    plan = json.loads((PREP / "plan.json").read_text())
    required = {"description-original.json", "qwen-text/raw-output.json", "ct2l/ranking.json", "visual/context.json", "visual/worker/raw-output.json", "visual/worker/telemetry.json", "question-policy-decision.json", "lineage.json", "blind-review/package.json"}
    assert required <= set(plan["persistence"]["artifacts"])
    review = json.loads((PREP / "blind-review.template.json").read_text())
    assert review["status"] == "NOT_MATERIALIZED_UNTIL_ASK" and review["question"] is None and review["views"] == []
    assert review["review_performed"] is False and review["answer_question"] is False and review["advance_e1"] is False


def test_preflight_passes_without_claiming_dedicated_gpu_memory():
    preflight = json.loads(PREFLIGHT.read_text())
    assert preflight["status"] == "PASS" and all(preflight["checks"].values())
    assert preflight["resources"]["dedicated_gpu_memory_free"] == "NOT_AVAILABLE_UNIFIED_MEMORY"
    assert preflight["resources"]["execution_policy"] == "strict_sequential_ephemeral_release_between_models"
    assert preflight["models_loaded"] == preflight["physical_inferences"] == 0
    assert preflight["authorization_consumed"] is False and preflight["future_output_created"] is False


def test_future_command_is_exact_but_runner_blocks_execute():
    plan = json.loads((PREP / "plan.json").read_text())
    authorization = json.loads((PREP / "authorization.request.json").read_text())
    assert plan["future_execution_command"] == authorization["future_execution_command"]
    source = (ROOT / "scripts/run_dq_dev630_visual_e0.py").read_text()
    assert "DQ-DEV.6.30 no contiene autorización efectiva de ejecución" in source
    assert "ejecución requiere supervisor autorizado posterior" in source


def test_future_output_and_attempt_do_not_exist():
    root = Path("/tmp/opencode/dq-dev630-v8-h28-e0-run-v1")
    assert not root.exists() and not (root / "attempt.json").exists()
