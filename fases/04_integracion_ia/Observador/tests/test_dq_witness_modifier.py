"""Contrastes mínimos de calificadores literales con el perfil seleccionado."""
from importlib import import_module
from dataclasses import replace
import pytest

from src.tfg_phase0.dq_observation_ledger import ObservationLedger
from src.tfg_phase0.dq_semantic_targets import eligible_targets, target_issue
PANEL = import_module("fases.04_integracion_ia.DialogueVPR.tests.test_dq_semantic_targets").PANEL


def issue(source, question, *, key="edificio", attr="plantas", prior=()):
    ledger = ObservationLedger(source, (), prior)
    options = [t for t in eligible_targets(ledger, PANEL) if (t.entity,t.attribute)==(key, attr)]
    if not options:
        return "ineligible"
    target, = options
    return target_issue(ledger, target, question)


@pytest.mark.parametrize("source,key,prop,question", [
    ("Hay un edificio alto enfrente.", "edificio", "plantas", "¿Cuántas plantas tiene el edificio alto enfrente?"),
    ("Hay un edificio alto enfrente.", "edificio", "material", "¿Qué material predomina en el edificio alto enfrente?"),
    ("Hay un edificio alto enfrente.", "edificio", "plantas", "¿Cuántas plantas tiene el edificio alto?"),
    ("Veo una puerta alta enfrente.", "puerta", "color", "¿Qué color tiene la puerta alta enfrente?"),
    ("Veo una puerta baja enfrente.", "puerta", "forma", "¿Qué forma tiene la puerta baja enfrente?"),
    ("Veo una farola alta.", "farola", "material", "¿De qué material es la farola alta?"),
    ("Hay una calle ancha enfrente.", "calle", "forma", "¿Qué forma tiene la calle ancha enfrente?"),
])
def test_known_dimension_and_exact_witness_frame(source, key, prop, question):
    assert issue(source, question, key=key, attr=prop) is None
    assert issue(source, question, key=key, attr=prop, prior=[question]) is not None
    ledger = ObservationLedger(source)
    target, = [t for t in eligible_targets(ledger,PANEL) if (t.entity,t.attribute)==(key, prop)]
    assert target_issue(ledger, replace(target, evidence=()), question) == "stale_target"


@pytest.mark.parametrize("source", [
    "Veo un edificio.", "El edificio es alto.", "Hay un edificio alto enfrente de la torre.",
    "Veo un edificio bajo y otro edificio alto enfrente.", "Parece que hay un edificio alto enfrente.",
    "Hay dos edificios altos enfrente.", "Quizá hay un edificio alto enfrente.",
    "No veo un edificio alto enfrente.", "Veo un edificio. Hay una puerta alta enfrente.",
    "Hay un edificio alto a mi derecha.", "Hay un edificio alto enfrente. Tiene ocho plantas.",
])
def test_no_missing_adjective_or_reassigned_relation(source):
    assert issue(source, "¿Cuántas plantas tiene el edificio alto enfrente?") is not None


@pytest.mark.parametrize("tail", [
    "alto detrás", "bajo enfrente", "alto frente a la puerta", "alto a tu izquierda", "alto de enfrente",
    "alto de la izquierda", "rojo", "del centro", "que hay en la plaza", "alto enfrente del parque",
    "alto enfrente por dentro", "alto enfrente y la puerta",
])
def test_new_restrictions_rejected(tail):
    assert issue("Veo un edificio alto enfrente.", f"¿Cuántas plantas tiene el edificio {tail}?") is not None

def test_no_repeat_when_qualifier_is_shortened():
    question = "¿Cuántas plantas tiene el edificio alto?"
    earlier = ["¿Cuántas plantas tiene el edificio alto enfrente?"]
    assert issue("Veo un edificio alto enfrente.", question, prior=earlier) is not None
    assert issue("Veo un edificio alto enfrente de la torre.", question) is not None
    assert issue("Veo un edificio alto enfrente.", "¿Qué material predomina en el edificio alto?",
                 attr="material", prior=earlier) is None


@pytest.mark.parametrize("source,key,noun", [
    ("Hay un arco. Una valla lo oculta por completo.", "arco", "el arco"),
    ("Veo una estatua. Una lona la cubre por completo.", "escultura", "la estatua"),
    ("Hay un banco, unos arbustos lo tapan.", "banco", "el banco"),
    ("Hay una puerta. Un toldo la está tapando.", "puerta", "la puerta"),
    ("Hay un banco. Un toldo cubre por completo el banco.", "banco", "el banco"),
])
def test_occlusion_blocks_target_even_with_pronoun(source, key, noun):
    question = f"¿De qué material es {noun}?"
    assert issue(source.split(".")[0].split(",")[0] + ".", question, key=key, attr="material") is None
    assert issue(source, question, key=key, attr="material") == "ineligible"


@pytest.mark.parametrize("source", [
    "Hay un arco. Una valla queda a un lado.",
    "Hay un arco. La lona no lo tapa.",
    "Hay un arco. Veo una fuente. Una lona la cubre por completo.",
    "Hay un arco. Una lona cubre la fuente.",
])
def test_visible_or_unrelated_target_is_retained(source):
    assert issue(source, "¿De qué material es el arco?", key="arco", attr="material") is None


def test_obstruction_with_explicit_object():
    text = "El portal da a la calle. Desde la acera, un camión bloquea toda vista del portal."
    assert issue(text, "¿De qué material es el portal?", key="portal", attr="material") == "ineligible"


@pytest.mark.parametrize("base,extra,key,attr,question", [
    ("El portal da a la calle.", "Desde la acera de enfrente se aprecia que es de madera.",
     "portal", "material", "¿De qué material es el portal?"),
    ("En el paseo hay una farola.", "Entre las ramas se ve que es verde.",
     "farola", "color", "¿De qué color es la farola?"),
])
def test_location_is_not_the_subject_of_an_elliptical_predicate(base, extra, key, attr, question):
    assert issue(base, question, key=key, attr=attr) is None
    assert issue(base + " " + extra, question, key=key, attr=attr) == "ineligible"


def test_named_object_keeps_its_own_attribute():
    text = "En el paseo hay una farola. Entre las ramas se ve que el banco es verde."
    assert issue(text, "¿De qué color es la farola?", key="farola", attr="color") is None


@pytest.mark.parametrize("source,key", [
    ("Veo una reja a cada lado de la entrada.", "reja"),
    ("Desde la orilla veo un puente río arriba y otro río abajo.", "puente"),
    ("Veo una puerta a la izquierda y otra a la derecha.", "puerta"),
    ("Hay una farola en cada esquina.", "farola"),
    ("Hay un arco con una puerta a cada lado.", "puerta"),
])
def test_singular_form_does_not_certify_a_unique_referent(source, key):
    assert not any(t.entity == key for t in eligible_targets(ObservationLedger(source), PANEL))


@pytest.mark.parametrize("source,key", [
    ("Hay un arco con una puerta a cada lado.", "arco"),
    ("Veo una farola junto a otra calle.", "farola"),
    ("Veo una farola y otra puerta.", "farola"),
])
def test_distribution_does_not_spread_to_other_objects(source, key):
    assert any(t.entity == key for t in eligible_targets(ObservationLedger(source), PANEL))
