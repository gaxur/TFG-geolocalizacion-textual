import json
from pathlib import Path

import pytest

from importlib import import_module

conservative_quality_policy_d1148 = import_module("fases.05_experimentos.VLM.research.conservative_quality_policy_d1148")
apply_conservative_quality_policy = conservative_quality_policy_d1148.apply_conservative_quality_policy


ROOT = Path(__file__).resolve().parents[4]


@pytest.mark.parametrize("state", ["PASS", "ABSTAIN", "ERROR"])
def test_non_fail_states_are_preserved(state):
    result = apply_conservative_quality_policy(baseline_outcome=state, defects=["SEVERE_ARTIFACTS"], width_px=1024, height_px=512)
    assert result.outcome == state


def test_panorama_severe_artifacts_abstains_never_passes():
    result = apply_conservative_quality_policy(baseline_outcome="FAIL", defects=["SEVERE_ARTIFACTS"], width_px=1024, height_px=512)
    assert result.outcome == "ABSTAIN"
    assert result.reason == "panoramic_severe_artifacts_ambiguous"


def test_uncorroborated_overexposure_abstains():
    result = apply_conservative_quality_policy(baseline_outcome="FAIL", defects=["OVEREXPOSED", "LOW_CONTRAST"], width_px=1024, height_px=768)
    assert result.outcome == "ABSTAIN"


@pytest.mark.parametrize("defect", ["BLUR", "UNDEREXPOSED", "OBSTRUCTED_LENS"])
def test_corroborated_overexposure_remains_fail(defect):
    result = apply_conservative_quality_policy(baseline_outcome="FAIL", defects=["OVEREXPOSED", defect], width_px=1024, height_px=768)
    assert result.outcome == "FAIL"


def test_missing_format_fails_closed():
    result = apply_conservative_quality_policy(baseline_outcome="FAIL", defects=["SEVERE_ARTIFACTS"], width_px=None, height_px=None)
    assert result.outcome == "FAIL"


def test_policy_config_is_offline_and_never_promotes_to_pass():
    policy = json.loads((ROOT / "fases/05_experimentos/VLM/config/d1148_conservative_quality_policy.json").read_text())
    assert policy["status"] == "frozen_offline_not_integrated"
    assert policy["safety_invariants"]["fail_to_pass_permitted"] is False
    assert policy["compatibility"]["automatic_promotion"] is False
    assert policy["compatibility"]["runtime_integration"] is False
