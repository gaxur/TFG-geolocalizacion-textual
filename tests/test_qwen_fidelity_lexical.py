import json
from pathlib import Path

import pytest

from tfg_phase0 import qwen_cartographic_lexicon as lexicon
from tfg_phase0 import qwen_fidelity_lexical as profile


FIXTURES = Path(__file__).parent / "fixtures"
HELD_OUT = json.loads((FIXTURES / "qwen_fidelity_lexical_e0.json").read_bytes())


def native(units):
    return json.dumps([{"turn": 0, "units": [{"text": text, "replaces": []} for text in units]}])


@pytest.mark.parametrize("source,target,decision", [
    ("Veo tres fuentes naturales en el parque.", "I can see three springs in the park.", "admit"),
    ("Veo tres fuentes naturales en el parque.", "I see three fountains in the park.", "SEMANTIC_MISMATCH"),
    ("Hay un surtidor de agua potable.", "There is a water fountain for drinking.", "admit"),
    ("Hay una entidad bancaria.", "There is a banking institution.", "admit"),
    ("Hay una entidad bancaria.", "There is a bench.", "SEMANTIC_MISMATCH"),
    ("Veo un banco de madera.", "I see a wooden bench.", "admit"),
    ("Veo el estanque. El cenador está junto al estanque.",
     "I see the pond. The gazebo is beside the pond.", "admit"),
    ("No distingo el paso subterráneo.", "I don't see the underpass.", "admit"),
    ("No distingo el paso subterráneo.", "There is no underpass.", "SEMANTIC_MISMATCH"),
    ("Me queda un monumento a mano derecha.", "There's a monument on my right.", "admit"),
    ("Veo un seto en el jardín.", "I see a hedge in the garden.", "admit"),
    ("Veo una farmacia. Hay un paso de peatones.", "I see a pharmacy. There is a crosswalk.", "admit"),
    ("Veo una farmacia.", "I see a health center.", "UNVERIFIED"),
    ("Veo un sendero y hay dos arcos.", "I can see a path. There are two arches.", "admit"),
    ("Hay un banco.", "There is a bench.", "AMBIGUOUS_LEXEME"),
    ("Veo la glorieta.", "I see the roundabout.", "AMBIGUOUS_LEXEME"),
    ("Veo el muelle.", "I see the pier.", "AMBIGUOUS_LEXEME"),
    ("Hay una vía.", "There is a railway track.", "AMBIGUOUS_LEXEME"),
    ("Veo un edificio.", "I see a tall building.", "UNVERIFIED"),
])
def test_contextual_senses_and_conservative_abstention(source, target, decision):
    verdict = lexicon.assess(source, [target])
    assert verdict.get("reason", verdict["decision"]) == decision


def test_ambiguous_literal_is_retained_and_never_promoted_to_fact():
    verdict = lexicon.assess("No veo fuentes.", ["I do not see any 'fuentes'."])
    assert verdict["category"] == "ambiguity"
    assert verdict["terms"] == ["fuentes"]
    assert verdict["quoted_source"] is True


@pytest.mark.parametrize("case", HELD_OUT, ids=lambda case: case["id"])
def test_independent_e0_references_are_outside_model_input(case):
    inp = profile.operation_input(profile.blocks.begin_cartographic("fixture", case["source"]), [])
    assert all(text not in inp["prompt"] for text in case["reference"])
    assert profile.GRAMMAR == profile.constrained.GRAMMAR
    assert profile.assess(inp, native(case["reference"]))["decision"] == "admit"
    assert profile.assess(inp, native([" ".join(case["reference"])]))["decision"] == "admit"
    assert "Elige el sentido cartográfico" not in profile.baseline_input(inp, stage="E0")["prompt"]
    with pytest.raises(profile.blocks.BlockError):
        profile.decode(inp["request"], '{"turn":0,"units":[]}')


@pytest.mark.parametrize("index,old,new", [
    (0, "two decorative fountains", "three decorative fountains"),
    (0, "decorative fountains", "natural springs"),
    (0, "behind the bridge", "in front of the bridge"),
    (0, "The roundabout", "A roundabout"),
    (0, "I cannot see the spring.", "There is no spring."),
    (0, "There are no gates.", "There are no gates. The spring is behind the bridge."),
    (1, "a bench", "a bank"),
    (1, "I cannot confirm whether there is", "There is"),
    (1, "I see the crosswalk.", "I see a crosswalk."),
    (1, "the tower", "the bridge"),
])
def test_independent_controls_reject_changed_propositions(index, old, new):
    case = HELD_OUT[index]
    target = [text.replace(old, new) for text in case["reference"]]
    assert target != case["reference"]
    assert lexicon.assess(case["source"], target)["decision"] == "terminal"


def test_shared_comparison_replays_history_and_stops_ambiguity():
    history = {"prior_sources": ["Veo un cenador."], "active_units": {"0.1": "I see a gazebo."}}
    assert lexicon.assess("Hay un estanque.", ["There is a pond."], **history)["decision"] == "admit"
    assert lexicon.assess("Veo un cenador.", [], **history)["decision"] == "keep_previous"
    assert lexicon.assess("Hay un banco.", ["There is a bench."], **history)["category"] == "ambiguity"
