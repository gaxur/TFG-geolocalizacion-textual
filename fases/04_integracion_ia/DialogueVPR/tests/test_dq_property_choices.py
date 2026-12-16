from pathlib import Path
from unittest.mock import patch

from scripts import personal_dq_cpu
from scripts.personal_review_worker import stated_arrangement
from src.tfg_phase0.dq_property_choices import native_property_choices, property_choices


def test_catalogue_reuses_affirmed_referents_and_omits_treated_attributes():
    original = "Veo una puerta de madera. Hay una escalera estrecha."
    turns = [{"question": "¿Qué color tiene la puerta?", "clarifications": [],
              "answer": "No puedo determinarlo."}]
    rejected = ["¿Qué forma tiene la escalera?"]
    choices = property_choices(original, turns, rejected)
    assert choices == {
        "puerta:forma": "¿Qué forma tiene la puerta?",
        "escalera:color": "¿De qué color es la escalera?",
        "escalera:material": "¿De qué material es la escalera?",
    }
    request = {"iterative_context": {"original":original, "turns":turns},
               "question_recovery": {"previous_rejections": rejected}}
    assert native_property_choices(request) == choices


def test_catalogue_does_not_infer_objects_from_negation_doubt_or_questions():
    assert not property_choices("Creo que veo una puerta. No distingo un puente.", [], [])
    assert not property_choices("Veo un banco. Más allá hay otro banco.", [], [])
    assert not property_choices("Veo una fachada.", [
        {"question":"¿Ves una rampa?", "answer":"No distingo ninguna."}
    ], ["¿Qué forma tiene la fachada?", "¿De qué color es la fachada?", "¿De qué material es la fachada?"])


def test_arrangement_is_tied_to_the_same_subject_and_relation():
    request = {"turns":[], "description":"Las columnas están en círculo bajo la cúpula.",
               "question":"¿Cómo se disponen las columnas bajo la cúpula?"}
    assert stated_arrangement(request) == "Las columnas están en círculo bajo la cúpula"
    assert stated_arrangement({**request, "question":"¿Cómo se disponen las columnas junto a la entrada?"}) is None
    assert stated_arrangement({**request, "question":"¿De qué material son las columnas?"}) is None
    assert stated_arrangement({**request, "description":"Creo que las columnas están en círculo bajo la cúpula."}) is None
    assert stated_arrangement({**request, "description":"Las columnas están en círculo bajo la cúpula. Hay otras columnas."}) is None


def test_gb10_uses_only_gb10_and_keeps_real_vetoes_for_fallback():
    stage = Path("round") / "dq-q1-slot2"
    session = {"question_recoveries":{"0":[{"category":"computational","code":"STOPPED_MEMORY"}]}}
    released = {"device":personal_dq_cpu.dq.PROFILE, "status":"STOPPED_MEMORY"}
    with patch.object(personal_dq_cpu, "_released_attempt", return_value=released):
        with patch.object(personal_dq_cpu, "_transient_memory_stop", return_value=None):
            assert personal_dq_cpu.recovery_parent(session,0,stage,None,Path("ops"),gb10_only=True) == (
                None,None,[released])
        with patch.object(personal_dq_cpu, "_transient_memory_stop", return_value={"reason":"transitorio"}):
            assert personal_dq_cpu.recovery_parent(session,0,stage,None,Path("ops"),gb10_only=True) == (
                None,None,None)
