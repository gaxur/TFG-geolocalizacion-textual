"""Conservación del sujeto de una posición en las preguntas de propiedad."""
import pytest

from src.tfg_phase0.dq_observation_ledger import ObservationLedger


@pytest.mark.parametrize("question", [
    "¿Qué tipo de edificio hay junto al primer arco?",
    "¿De qué color es el edificio junto al primer arco?",
    "¿Qué material tiene el edificio situado junto al primer arco?",
    "¿Cómo es el edificio junto al primer arco?",
    "¿Qué altura tiene el edificio que hay junto al primer arco?",
    "¿Qué color tiene la fachada del edificio junto al primer arco?",
])
def test_location_is_attached_to_the_correct_subject(question):
    source = "A mano derecha hay un edificio con soportales. Junto al primer arco veo un cartel."
    assert ObservationLedger(source).premise_check(question)[0] == "P"
    assert ObservationLedger(source + " El edificio está junto al primer arco.").premise_check(question)[0] is None


@pytest.mark.parametrize(("description", "question", "expected"), [
    ("Veo una torre. Una reja está detrás del banco.", "¿Qué forma tiene la torre detrás del banco?", "P"),
    ("Veo una torre. Una reja está detrás del banco.", "¿Qué forma tiene la torre delante del banco?", None),
    ("Veo una torre. El banco está delante de una reja.", "¿Qué forma tiene la torre detrás del banco?", "P"),
    ("Veo una torre. El banco está delante de una reja.", "¿Qué forma tiene la reja detrás del banco?", None),
    ("Veo una torre. Una reja está detrás del banco.", "¿Ves una torre detrás del banco?", None),
    ("Veo una torre. Una reja está detrás del banco.", "¿Está la torre detrás del banco?", None),
    ("Veo una torre. Un cartel está a la izquierda de la puerta.", "¿Cómo es la torre a la izquierda de la puerta?", "P"),
    ("Veo una torre. Junto a la puerta hay un cartel.", "¿Qué forma tiene el cartel junto a la puerta?", None),
    ("Veo una torre. Junto a la puerta hay un cartel.", "¿Qué forma tiene la torre junto al banco?", None),
    ("Veo una torre. Hay una reja en la plaza.", "¿Qué forma tiene la torre en la plaza?", None),
])
def test_only_veto_with_specific_evidence(description, question, expected):
    assert ObservationLedger(description).premise_check(question)[0] == expected
