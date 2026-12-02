import pytest

from tfg_phase0 import dialogue_append_admission as legacy
from tfg_phase0 import dialogue_general_admission_candidate as candidate


@pytest.mark.parametrize("source,target", [
    ("Hay dos árboles.", "There are two trees."),
    ("No veo árboles.", "I cannot see trees."),
    ("No puedo confirmar si hay árboles.", "I can't confirm whether there are trees."),
    ("No existen túneles.", "There are no tunnels."),
    ("La puerta está detrás del estante.", "The door is behind the shelf."),
    ("El estante no está delante de la puerta.", "The shelf is not in front of the door."),
    ("Veo dos puertas de metal en el almacén.", "I see 2 metal doors in the warehouse."),
    ("Veo dos ventanas. No veo una puerta.", "I cannot see a door. I see two windows."),
])
def test_equivalent_propositions(source, target):
    assert candidate.general_checks(source, [target], (), ()) == ("admitted", None)


@pytest.mark.parametrize("source,target", [
    ("Hay dos árboles.", "There are three trees."),
    ("No veo árboles.", "There are no trees."),
    ("No puedo confirmar si hay árboles.", "There are no trees."),
    ("La puerta está detrás del estante.", "The door is not behind the shelf."),
    ("La puerta está detrás del estante.", "The shelf is behind the door."),
    ("Veo dos puertas de metal en el almacén.", "I see 2 wooden doors in the warehouse."),
    ("Veo dos puertas de metal en el almacén.", "I see 2 metal doors in the park."),
    ("Veo dos puertas de metal.", "I see 2 doors."),
    ("Veo dos puertas. Hay una ventana.", "I see two doors."),
    ("Veo dos puertas.", "I see two doors. There is a window."),
])
def test_mismatched_propositions_are_not_admitted(source, target):
    assert candidate.general_checks(source, [target], (), ()) == ("human_review", "proposition_mismatch")


def test_same_number_and_entities_do_not_ground_an_added_part_whole_relation():
    source = "Veo una puerta de metal. Hay dos ventanas."
    units = ["I see a metal door with two windows."]
    assert legacy.general_checks(source, units, (), ()) == ("admitted", None)
    assert candidate.general_checks(source, units, (), ()) == ("human_review", "unverified_propositions")


def test_explicit_correction_is_distinct_from_an_accidental_contradiction():
    initial = ["Hay dos ventanas en el almacén."]
    active = ["There are two windows in the warehouse."]
    units = ["There are three windows in the warehouse."]
    assert candidate.general_checks("Hay tres ventanas en el almacén.", units, initial, active) == (
        "detected_conflict", "incompatible_propositions")
    assert candidate.general_checks("Me equivoqué. Hay tres ventanas en el almacén.", units, initial, active) == (
        "explicit_correction", "literal_correction_marker")


def test_relation_conflict_with_previous_context():
    source = "La puerta no está detrás del estante."
    target = ["The door is not behind the shelf."]
    initial = ["La puerta está detrás del estante."]
    active = ["The door is behind the shelf."]
    assert candidate.general_checks(source, target, initial, active)[0] == "detected_conflict"


def test_distinct_visibility_and_existence_can_both_be_true():
    assert candidate.general_checks(
        "No veo puertas.", ["I cannot see doors."], ["Hay dos puertas."], ["There are two doors."],
    ) == ("admitted", None)


def test_unsupported_language_needs_review():
    assert candidate.general_checks("La sala estaba alborotada.", ["The hall was buzzing."], (), ()) == (
        "human_review", "unverified_propositions")
