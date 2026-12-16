"""Separación entre falta de cobertura y evidencia de alteración en el desarrollo personal."""
import pytest

from src.tfg_phase0 import qwen_cartographic_normalization as normalization
from src.tfg_phase0 import qwen_coverage_policy as coverage


def evaluate(source, units, prior=(), active=None):
    active = active or {}
    strict = normalization._verdict(source, units, prior, active, source_bound=True)
    return coverage.decide(strict, source, units, prior, active, normalization._verdict)


def test_unknown_predicate_keeps_the_comparator_and_literal_units():
    source = "Los helechos sobresalen de una jardinera agrietada."
    units = ["The ferns protrude from a cracked planter."]
    verdict = evaluate(source, units)
    assert verdict["decision"] == "continue_with_warning"
    assert verdict["warning"] == "SEMANTIC_COVERAGE_UNVERIFIED"
    assert verdict["comparator"]["decision"] == "terminal"
    assert verdict["comparator"]["category"] == "lack_of_coverage"


@pytest.mark.parametrize("source,units", [
    ("Veo una puerta roja. Distingo una voluta irisada.", ["I see a green door.", "I distinguish an iridescent volute."]),
    ("Veo una voluta irisada y una puerta roja.", ["I see an iridescent volute and a green door."]),
    ("Veo una puerta roja y una voluta irisada.", ["I see a green door and an iridescent volute."]),
    ("Distingo una voluta con la inscripción «UNO».", ["I distinguish a volute with the inscription «DOS»."]),
    ("Hay un banco. Distingo una voluta irisada.", ["There is a bank.", "I distinguish an iridescent volute."]),
    ("Veo una torre. Distingo una voluta irisada.", ["I see a tower."]),
])
def test_known_error_survives_unknown_material(source, units):
    assert evaluate(source, units)["decision"] == "terminal"


def test_understood_contradiction_after_an_uncovered_observation_stops():
    previous = ["El suelo tiene desconchones.", "Veo una torre."]
    active = {"0.1": "The ground is chipped.", "1.1": "I see a tower."}
    result = evaluate("No veo una torre.", ["I do not see a tower."], previous, active)
    assert result["decision"] == "terminal"
    assert result["category"] == "contradiction"


def test_personal_view_keeps_warning_distinct_from_verified_and_stopped_rounds():
    from backend.atlas_api.dialogue_coverage_view import personal_view

    state = {"id": "test", "mode": "normal", "source": "supervised", "events": [], "queries": [],
             "description": "Un patio.", "turns": [], "text_admissions": {
                 "0": {"admitted_units": ["A courtyard."], "final_verdict": {"decision": "admit"}},
                 "1": {"admitted_units": ["A sign."], "final_verdict": {"decision": "continue_with_warning",
                       "warning": "SEMANTIC_COVERAGE_UNVERIFIED", "reason": "UNVERIFIED"}},
                 "2": {"admitted_units": None, "final_verdict": {"decision": "terminal", "reason": "CONTRADICTION"}},
             }}
    rows = personal_view(state, authorized_session="test")["interpretations"]
    assert rows[0]["verified"] and "coverage_warning" not in rows[0]
    assert not rows[1]["verified"] and rows[1]["coverage_warning"] and rows[1]["units"] == ["A sign."]
    assert not rows[2]["verified"] and "coverage_warning" not in rows[2]
    assert personal_view(state, authorized_session="other") == {}
