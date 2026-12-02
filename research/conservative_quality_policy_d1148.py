"""Política D114.8 offline: solo degrada FAIL ambiguo a ABSTAIN."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


VALID_OUTCOMES = {"PASS", "FAIL", "ABSTAIN", "ERROR"}
CORROBORATING_DEFECTS = frozenset({"BLUR", "UNDEREXPOSED", "OBSTRUCTED_LENS"})


@dataclass(frozen=True)
class ConservativeQualityDecision:
    baseline_outcome: str
    outcome: str
    reason: str


def apply_conservative_quality_policy(
    *,
    baseline_outcome: str,
    defects: Iterable[str],
    width_px: int | None,
    height_px: int | None,
) -> ConservativeQualityDecision:
    if baseline_outcome not in VALID_OUTCOMES:
        raise ValueError("outcome baseline desconocido")
    defect_set = frozenset(defects)
    if baseline_outcome != "FAIL":
        return ConservativeQualityDecision(baseline_outcome, baseline_outcome, "baseline_preserved")
    if not isinstance(width_px, int) or not isinstance(height_px, int) or width_px <= 0 or height_px <= 0:
        return ConservativeQualityDecision("FAIL", "FAIL", "missing_format_fail_closed")
    panoramic = width_px / height_px >= 1.9
    if panoramic and "SEVERE_ARTIFACTS" in defect_set:
        return ConservativeQualityDecision("FAIL", "ABSTAIN", "panoramic_severe_artifacts_ambiguous")
    if "OVEREXPOSED" in defect_set and not defect_set.intersection(CORROBORATING_DEFECTS):
        return ConservativeQualityDecision("FAIL", "ABSTAIN", "uncorroborated_overexposure")
    return ConservativeQualityDecision("FAIL", "FAIL", "severe_defect_preserved")
