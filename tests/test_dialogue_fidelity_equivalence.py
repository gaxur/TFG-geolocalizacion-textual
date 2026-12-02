import json
from pathlib import Path

import pytest

from tfg_phase0 import dialogue_fidelity_equivalence as candidate


CONTROLS = json.loads((Path(__file__).parent / "fixtures/qwen_fidelity_independent.json").read_bytes())
NEWLY_COVERED = {"park-uncovered-paraphrase", "urban-uncovered-attribute"}


@pytest.mark.parametrize("case", CONTROLS, ids=lambda case: case["id"])
def test_frozen_labels_under_candidate(case):
    result = candidate.assess(case["source"], case["target"], prior_sources=case.get("prior", ()),
                              active_units=case.get("active", {}))
    if case["id"] in NEWLY_COVERED:
        assert result["decision"] == "admit"
    elif case["label"] == "ambiguous":
        assert result["decision"] == "terminal"
        assert result["category"] == "ambiguity"
    else:
        assert result["decision"] == case["decision"]
        if "reason" in case:
            assert result["reason"] == case["reason"]


@pytest.mark.parametrize(("source", "target", "category"), [
    ("Me quedan tres farolas a mano derecha.", "There are three lamps on my right.", "valid_paraphrase"),
    ("Veo la puerta a mi izquierda.", "I can see the door to my left.", "valid_paraphrase"),
    ("No veo la torre a mi izquierda.", "I cannot see the tower to my left.", "valid_paraphrase"),
    ("Hay dos bancos a mano derecha.", "There are two benches on my left.", "semantic_error"),
    ("Veo un muro a mi derecha.", "There is a wall on my right.", "semantic_error"),
    ("Me quedan dos senderos a mano izquierda.", "There are three paths on my left.", "semantic_error"),
    ("Veo un puente a mi derecha.", "I see a bridge to the right of the wall.", "lack_of_coverage"),
    ("Veo dos bancos secos.", "I see two dry benches.", "faithful_translation"),
    ("No veo adoquines húmedos.", "I cannot see wet cobblestones.", "faithful_translation"),
    ("Quizás hay puertas secas.", "Maybe there are dry doors.", "faithful_translation"),
    ("No veo puertas húmedas.", "There are no wet doors.", "semantic_error"),
    ("Quizás hay adoquines secos.", "There are dry cobblestones.", "semantic_error"),
    ("Veo dos bancos secos.", "I see two wet benches.", "semantic_error"),
    ("Veo dos puertas secas.", "I see two doors.", "semantic_error"),
    ("Veo una puerta. Hay un banco húmedo.", "I see a wet door. There is a bench.", "semantic_error"),
    ("Veo adoquines húmedos.", "I see shiny cobblestones.", "lack_of_coverage"),
])
def test_equivalence_keeps_direction_referents_polarity_and_scope(source, target, category):
    result = candidate.assess(source, [target])
    assert result["category"] == category
    assert result["decision"] == ("admit" if category in {"valid_paraphrase", "faithful_translation"} else "terminal")


def test_extended_history_still_requires_equivalence_and_detects_redundancy():
    observation = "Veo los adoquines húmedos."
    prior = [observation]
    assert candidate.assess(observation, [], prior_sources=prior,
                            active_units={"0.1": "I see the wet cobblestones."})["category"] == "redundant_turn"
    assert candidate.assess(observation, [], prior_sources=prior,
                            active_units={"0.1": "I see the dry cobblestones."})["reason"] == "HISTORY_UNVERIFIED"
