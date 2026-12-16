"""Contrastes localizados. El comparador no emite una traducción sustitutiva."""
import pytest
from src.tfg_phase0.qwen_bilingual_alignment import exterior_alignment, exterior_conflict


@pytest.mark.parametrize("es,observed,kind", [
    ("Hay varios árboles.", "There are trees.", "missing_quantifier"),
    ("Hay algunos edificios.", "There are all buildings.", "amount"),
    ("Veo una puerta a mi derecha.", "I see a door on my left.", "orientation"),
    ("Veo un árbol cerca de una puerta.", "I see a tree far from a door.", "proximity"),
    ("Hay varios árboles.", "There are several pines.", "referent"),
    ("Hay una puerta roja.", "There is a blue door.", "modifier"),
    ("Hay una calle estrecha.", "There is a wide street.", "modifier"),
    ("Hay árboles en las aceras.", "There are bushes on the sidewalks.", "referent"),
    ("Veo una zona de agua.", "I see a pond.", "referent"),
    ("Veo una puerta.", "I see a statue.", "referent"),
    ("Veo dos bancos desde los que se puede ver.", "I see two banks from which one can see.", "referent"),
    ("Veo una calle con edificios a ambos lados.", "I see a street with buildings on one side.", "orientation"),
])
def test_one_supported_contrast_requires_a_full_alignment(es, observed, kind):
    units = [observed]
    report = exterior_conflict(es, units, [], {})
    assert report["feature"] == kind and report["applied"] is False
    a,b = report["span"]
    assert observed[a:b] == report["observed"] and report["source"] == es
    assert units == [observed] and "units" not in report


@pytest.mark.parametrize("es,en", [
    ("Hay pasos de peatones.", "There are crosswalks."),
    ("Hay pasos de peatones.", "There are pedestrian crossings."),
    ("Veo varios coches.", "I see several cars."),
    ("Veo varios comercios.", "I see several stores."),
    ("Veo varios comercios.", "I see several shops."),
    ("Veo un edificio.", "I can see a building."),
    ("A mi izquierda hay dos edificios.", "To my left there are 2 buildings."),
    ("Veo un sendero.", "I see a path."),
    ("Veo un sendero.", "I see a trail."),
    ("Estoy junto a una puerta.", "I am beside a door."),
])
def test_lexical_alternatives_do_not_trigger_negative_proof(es, en):
    assert exterior_alignment(es, [en], [], {})
    assert not exterior_conflict(es, [en], [], {})


@pytest.mark.parametrize("en", ["I see benches.", "I see banks."])
def test_ambiguity_alone_justifies_neither_admission_nor_contradiction(en):
    assert exterior_alignment("Veo bancos.", [en], [], {}) is None
    assert exterior_conflict("Veo bancos.", [en], [], {}) is None


def test_independent_later_fact_while_earlier_ambiguity_is_still_open():
    es = ["Estoy en una plaza con bancos y una estatua."]
    active = {"0.1": "I am in a square with benches and a statue."}
    answer = "La estatua tiene forma humana."
    assert not exterior_alignment(answer, ["The statue has a human shape."], es, active)
    assert not exterior_conflict(answer, ["The statue has a human shape."], es, active)
    item = exterior_conflict(answer, ["The statue has a round shape."], es, active)
    assert item["feature"]=="shape" and item["unresolved"]==["banco"]


def test_unrecognized_clause_cannot_be_ignored():
    assert not exterior_conflict("Quizá hay árboles.", ["There are pines."], [], {})
    assert not exterior_conflict("Hay varios árboles.", ["There are pines near it."], [], {})
    assert not exterior_conflict("Hay varios árboles.", ["There are several pines."], ["Otra cosa."], {})
    assert not exterior_conflict("Hay varios árboles.", ["There are pines.", "Extra."], [], {})
