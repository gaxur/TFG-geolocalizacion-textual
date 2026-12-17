"""Regresión de R1 con variaciones del historial, sin nuevas consultas."""
import pytest

from src.tfg_phase0.qwen_reference_continuity import reference_conflicts


ORIGINAL = ("Estoy en un paseo ancho rodeado de árboles. "
            "A un lado hay una zona de césped y se ve un sendero más pequeño.")
BASE = {"0.1": "I am on a wide walkway surrounded by trees.",
        "0.2": "On one side there is a grassy area and a smaller path is visible."}
ANSWER = "El sendero es curvo."
ACTIVE = {**BASE, "1.1": "The path is curved."}
UPDATE = "El paseo es recto."


def test_referent_switch_is_detected_in_both_directions():
    assert not reference_conflicts([ORIGINAL], BASE, ANSWER, ["The path is curved."])
    assert not reference_conflicts([ORIGINAL, ANSWER], ACTIVE, UPDATE, ["The walkway is straight."])
    conflict, = reference_conflicts([ORIGINAL, ANSWER], ACTIVE, UPDATE, ["The path is straight."])
    assert conflict["original_unit"] == "0.1" and conflict["other_unit"] == "0.2"
    assert conflict["expected_noun"] == "walkway" and conflict["other_source"] == "sendero"
    reverse, = reference_conflicts([ORIGINAL], BASE, ANSWER, ["The walkway is curved."])
    assert reverse["expected_noun"] == "path" and reverse["observed_noun"] == "walkway"


@pytest.mark.parametrize("changes", [
    {}, {"0.2": BASE["0.2"]}, {"0.1": BASE["0.1"]}, dict(reversed(BASE.items())),
    {**BASE, "0.1": BASE["0.1"].replace("walkway", "path")},
    {**BASE, "0.2": BASE["0.2"].replace("path", "path or trail")},
    {**BASE, "0.3": "The path is curved."},
])
def test_ambiguous_or_replaced_prefix_is_not_proof(changes):
    assert not reference_conflicts([ORIGINAL], changes, UPDATE, ["The path is straight."])


def test_synonym_is_not_a_collision_and_abstention_is_unchanged():
    assert not reference_conflicts([ORIGINAL], BASE, UPDATE, ["The promenade is straight."])
    assert not reference_conflicts([ORIGINAL, ANSWER], ACTIVE, "No distingo ese detalle.", [])
    assert not reference_conflicts([], {}, ORIGINAL, list(BASE.values()))
    updated = {**BASE, "0.2": BASE["0.2"].replace("path", "trail")}
    assert not reference_conflicts([ORIGINAL], updated, UPDATE, ["The path is straight."])
    assert reference_conflicts([ORIGINAL], updated, UPDATE, ["The trail is straight."])


def test_never_treat_signage_as_a_reference():
    literal = ORIGINAL.replace("un paseo", "«un paseo»")
    assert not reference_conflicts([literal], ACTIVE, UPDATE, ["The path is straight."])


def test_empty_turn_with_no_prefix():
    assert not reference_conflicts([], [], ORIGINAL, list(BASE.values()))
    assert not reference_conflicts([ORIGINAL], [], UPDATE, ["The path is straight."])


def test_integrated_policy_stops_only_the_conflicting_answer():
    from pathlib import Path
    from types import ModuleType
    from scripts.development_target_profile import literal_source
    from src.tfg_phase0 import qwen_cartographic_normalization as norm
    from src.tfg_phase0 import qwen_retrieval_continuity as runtime

    def replace_once(source, old, new):
        assert source.count(old) == 1
        return source.replace(old, new)

    source = literal_source(runtime.__name__, Path(runtime.__file__).read_bytes(), replace_once)
    module = ModuleType(runtime.__name__)
    module.__package__ = runtime.__package__
    exec(compile(source, runtime.__name__, "exec"), module.__dict__)
    strict = dict(decision="terminal", reason="AMBIGUOUS_LEXEME", category="ambiguity")

    def decide(units):
        return module.decide(strict, UPDATE, units, [ORIGINAL, ANSWER], ACTIVE, norm._verdict)

    wrong = decide(["The path is straight."])
    assert wrong["decision"] == "terminal" and wrong["category"] == "semantic_error"
    assert wrong["literal_review"][0]["kind"] == "reference_collision"
    assert decide(["The walkway is straight."])["decision"] == "continue_with_warning"
