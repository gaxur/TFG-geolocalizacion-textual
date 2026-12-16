"""La cita permite conservar una lectura abierta sin inferir un sentido."""
import pytest

from src.tfg_phase0.qwen_bilingual_alignment import (
    exterior_alignment, exterior_conflict, literal_restitution,
)
from src.tfg_phase0.qwen_evidence_recovery import recover_evidence


def test_partitive_side_and_repeated_existential():
    source = "En uno de sus lados hay árboles y en otro un edificio."
    raw = "On one side there are trees and on another there is a building."
    repaired = recover_evidence(source, [raw])
    assert repaired["changes"][0]["source"]["literal"] == "En uno de sus lados"
    text, = repaired["units"]
    assert text == "On one of its sides there are trees and on another there is a building."
    assert exterior_alignment(source, [text], [], {})
    assert not recover_evidence(source, [text])
    for changed in ("on my right", "on both sides", "on another there is not"):
        assert not exterior_alignment(source, [text.replace("on another there is", changed)], [], {})
    assert not exterior_alignment(source, [text.replace("trees", "three trees")], [], {})
    assert not exterior_alignment(source, [text.replace("a building", "a tower")], [], {})
    assert not recover_evidence(source.replace("En uno de sus lados", "A un lado"), [raw])
    assert not recover_evidence(source, [raw.replace("On one side", "On my right")])


@pytest.mark.parametrize("source, proposed, cited", [
    ("Hay dos bancos.", "There are two banks.", 'There are two "bancos".'),
    ("Veo un banco.", "I see a bench.", 'I see a "banco".'),
    ("A mi derecha hay bancos.", "On my right there are benches.", 'On my right there are "bancos".'),
])
def test_quote_has_two_anchors_and_no_sense_selection(source, proposed, cited):
    revised, edit = literal_restitution(source, [proposed], set())
    assert revised == [cited]
    assert proposed[slice(*edit["span"])] == edit["from"]
    noun = source[slice(*edit["source"]["span"])]
    assert edit["to"] == f'"{noun}"'
    assert exterior_alignment(source, revised, [], {})["preserved_ambiguity"] == [noun]
    assert not exterior_alignment(source, [proposed], [], {})
    assert not literal_restitution(source, revised, set())
    assert not literal_restitution(source, [proposed], {0})


@pytest.mark.parametrize("source, proposed", [
    ("Veo un banco comercial.", "I see a bench."),
    ("Veo un banco para sentarse.", "I see a bank."),
    ("Veo dos bancos.", "I see three banks."),
    ("Veo un banco.", "I see banks."),
    ("No veo bancos.", "I see benches."),
    ("Quizá hay bancos.", "There are banks."),
    ("Veo bancos y bancos.", "I see benches and benches."),
    ("Veo dos bancos desde los que se puede ver.", "I see two benches from which one can see."),
    ("Veo dos bancos.", "I see two benches on my right."),
    ('Veo "bancos".', "I see benches."),
])
def test_do_not_neutralize_other_losses_or_explicit_clues(source, proposed):
    assert not literal_restitution(source, [proposed], set())


def test_independent_later_fact_needs_full_proof():
    history = ["Veo bancos y una estatua.", "No distingo ese detalle."]
    active = {"0.1": 'I see "bancos" and a statue.'}
    source = "La estatua tiene forma humana."
    assert exterior_alignment(source, ["The statue has a human shape."], history, active)
    for changed in ("The statue has a round shape.", "The street has a human shape."):
        assert not exterior_alignment(source, [changed], history, active)
        assert exterior_conflict(source, [changed], history, active)["applied"] is False
    for altered in ('I see "banco" and a statue.', 'I see "bancos" and two statues.',
                    'I see banks and a statue.', 'I see "bancos" and a "statue".'):
        assert not exterior_alignment(source, ["The statue has a human shape."], history, {"0.1": altered})


def test_width_requires_matching_subject_units_and_precision_after_abstention():
    prior = ["Veo un camino y un puente.", "El camino es curvo.", "No distingo ese detalle."]
    active = {"0.1": "I see a path and a bridge.", "1.1": "The path is curved."}
    source = "El camino mide unos tres metros de ancho."
    for width in ("about three meters", "approximately 3 metres", "around 3 meters"):
        proof = exterior_alignment(source, [f"The path is {width} wide."], prior, active)
        assert proof and proof["segments"][-1][-1][-1] == "width"
    for other in ("three meters wide", "about three meters long", "about two meters wide",
                  "about 30 metres wide", "about three feet wide", "about three meters",
                  "exactly three meters wide", "at most three metres wide", "more than three meters wide"):
        unit = f"The path is {other}."
        assert not exterior_alignment(source, [unit], prior, active)
        assert exterior_conflict(source, [unit], prior, active)["applied"] is False
    switched = "The bridge is about three metres wide."
    assert exterior_conflict(source, [switched], prior, active)["feature"] == "referent"
    for text in ("The path is not about 3 meters wide.", "The path is about 3 meters wide and straight."):
        assert not exterior_alignment(source, [text], prior, active)


def test_different_width_and_unknown_or_repeated_antecedents():
    source = "El puente mide 5 metros de ancho."
    target = ["The bridge is five metres wide."]
    previous = ["Veo un puente."]
    active = {"0.1": "I see a bridge."}
    assert exterior_alignment(source, target, previous, active)
    assert not exterior_alignment(source, ["The bridge is about five metres wide."], previous, active)
    for es, en in (("Veo un camino.", "I see a path."),
                   ("Veo un puente y un puente.", "I see a bridge and a bridge."),
                   ("Veo un puente estrecho.", "I see a narrow bridge.")):
        assert not exterior_alignment(source, target, [es], {"0.1": en})
    for other in ("El puente no mide 5 metros de ancho.", "El puente mide 5 metros de alto.",
                  "El puente mide entre 5 y 6 metros de ancho.", "El puente mide 5,2 metros de ancho."):
        assert not exterior_alignment(other, target, previous, active)
