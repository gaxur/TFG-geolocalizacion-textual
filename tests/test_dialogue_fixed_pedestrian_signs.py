"""Regresión del veto léxico en el runtime nativo de Flexible."""

import pytest


TRAFFIC_SIGNS = "¿Qué tipo de señales de tráfico se pueden ver en esta calle?"
SIGN_OPTIONS = "¿Son de peatones, de entrada, de salida o de otro tipo?"


@pytest.fixture
def flexible():
    return pytest.importorskip("research.dq_pilot_flexible_v1")


def project(flexible, question, *, previous=()):
    request = {
        "round_index": len(previous),
        "history": {"prior_questions": list(previous), "turn_count": len(previous)},
        "request_id": "fixture",
        "source_panel_sha256": "a" * 64,
        "source_ranking_sha256": "b" * 64,
    }
    output = f"<think>Las vistas muestran señales y pavimentos distintos.</think><question>{question}</question>"
    return flexible.project_flexible_round(output, request=request, request_sha256="c" * 64)


def test_traffic_sign_clarification_preserves_literal_and_joint_answer(flexible):
    result = project(flexible, f"{TRAFFIC_SIGNS} {SIGN_OPTIONS}")
    assert result["main_question"] == TRAFFIC_SIGNS
    assert result["clarifications"] == [SIGN_OPTIONS]
    assert result["answer_count"] == 1
    assert result["automatic_approval"] is False
    assert result["semantic_review_required"] is True


@pytest.mark.parametrize("question", [
    "¿Hay un paso de peatones junto a la esquina?",
    "¿Ves una señal para peatones junto a la esquina?",
    "¿Qué material se usa para el pavimento en la plaza? ¿Es de baldosas grandes, de adoquines, de piedra o de hormigón?",
    "¿Qué tipo de edificios están presentes en la intersección y qué tonos caracterizan sus fachadas?",
])
def test_stable_or_previously_admitted_questions_keep_literal(flexible, question):
    assert project(flexible, question)["public_question"] == question


@pytest.mark.parametrize("question,reason", [
    ("¿Ves peatones junto a un paso de peatones?", "question:temporary"),
    ("¿Hay coches aparcados junto a la señal de peatones?", "question:temporary"),
    ("¿Se ven sombras de las personas en la entrada?", "question:temporary"),
    ("¿Se distingue una fuente en la plaza? ¿Es de peatones?", "question:temporary"),
    (f"{TRAFFIC_SIGNS} ¿Son de peatones o se ven peatones cruzando?", "question:temporary"),
    (f"{TRAFFIC_SIGNS} ¿Son de peatones o de otro tipo en la imagen I9?", "question:internal_or_ambiguous_reference"),
    (f"{TRAFFIC_SIGNS} ¿Son de peatones en el candidato correcto?", "question:internal_or_ambiguous_reference"),
    (f"{TRAFFIC_SIGNS} ¿Son de peatones en 40.42, -3.71?", "question:incomplete"),
])
def test_exemption_preserves_public_question_vetoes(flexible, question, reason):
    with pytest.raises(flexible.DQPilotHostError) as raised:
        project(flexible, question)
    assert raised.value.reasons == (reason,)


def test_prior_sign_question_remains_redundant(flexible):
    question = f"{TRAFFIC_SIGNS} {SIGN_OPTIONS}"
    with pytest.raises(flexible.DQPilotHostError) as raised:
        project(flexible, question, previous=(question,))
    assert raised.value.reasons == ("question:redundant",)


def test_repeated_clarification_remains_redundant_with_new_main_question(flexible):
    options = "¿Es un edificio moderno, de ladrillo rojizo, o de otro tipo?"
    q1 = f"¿Qué tipo de edificio se encuentra en la parte derecha de la plaza? {options}"
    q2 = f"¿Qué tipo de edificio se encuentra en el extremo opuesto de la plaza? {options}"
    with pytest.raises(flexible.DQPilotHostError) as raised:
        project(flexible, q2, previous=(q1,))
    assert raised.value.reasons == ("question:redundant",)
