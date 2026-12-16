"""Conserva el dictamen semántico al admitir una salida utilizable para CT2L."""
from . import qwen_coverage_policy as coverage
from . import qwen_observation_frames as frames


POLICY = "qwen-retrieval-continuity-v2"
BASE_VERSION = "dialogue-en-cartographic-observations-base-v5"
UNITS_VERSION = "dialogue-en-cartographic-observations-units-v11"
SEMANTIC_CATEGORIES = {"ambiguity", "contradiction", "lack_of_coverage", "redundant_turn",
                       "semantic_error", "unresolved_turn"}


def decide(strict, source, units, prior, active, assess_clause):
    observed = coverage.decide(strict, source, units, prior, active, assess_clause)
    if not units:
        return observed
    if strict["decision"] == "admit":
        source_parts = coverage._parts([source])
        target_parts = coverage._parts(units)
        if frames.plan(source) and len(source_parts) == len(target_parts):
            for es, en in zip(source_parts, target_parts, strict=True):
                left, right = frames.structure(es, "es"), frames.structure(en, "en")
                if left is not None and right is not None and left != right:
                    observed = {"decision": "terminal", "reason": "SEMANTIC_MISMATCH",
                                "category": "semantic_error", "policy": frames.VERSION}
                    break
    category, reason = observed.get("category"), observed.get("reason")
    if category not in SEMANTIC_CATEGORIES and reason != "SOURCE_UNIT_COUNT_MISMATCH":
        return observed
    return {"decision": "continue_with_warning", "reason": reason, "category": category,
            "policy": POLICY, "warning": "SEMANTIC_COVERAGE_UNVERIFIED" if category == "lack_of_coverage"
            else "SEMANTIC_PROBLEM", "comparator": strict, "semantic_diagnostic": observed}
