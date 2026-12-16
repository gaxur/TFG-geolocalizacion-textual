from src.tfg_phase0.dq_presence_selection import (
    CompleteQuestionChoices, PRESENCE_FAMILIES, native_presence_choices, presence_choices,
)
import pytest


def test_literal_history_excludes_mentions_even_if_negative_uncertain_or_rejected():
    context = {"original": "Junto al pórtico no veo asientos. Desconozco si hay un farol.",
               "turns": [{"question": "¿Hay algún paso elevado?", "clarifications": ["¿Ves una verja?"],
                          "answer": "No sé si hay una pasarela, pero distingo dos peldaños."}]}
    request = {"iterative_context": context, "question_recovery": {
        "previous_rejections": ["¿Ves un pivote?"], "rejected_question": "¿Qué color tiene la señalización?"}}
    assert set(native_presence_choices(request)) == {"fuente", "papelera", "rampa"}
    assert native_presence_choices({**request, "images": []}) == native_presence_choices(request)


def test_all_topics_seen_abstains():
    questions = [question for _, question, _ in PRESENCE_FAMILIES]
    assert presence_choices("", [], questions) == {}


def test_decoder_never_offers_a_fragment_from_another_path():
    class Tokenizer:
        all_special_ids = []
        encode = staticmethod(lambda literal, **_: list(map(ord, literal)))
        decode = staticmethod(lambda values, **_: "".join(map(chr, values)))
    options = ["¿Ves algún banco?", "¿Ves alguna fuente?"]
    for literal in options:
        catalogue = CompleteQuestionChoices(Tokenizer(), options)
        for token in map(ord, literal + "</question>"):
            assert token in catalogue.allowed()
            catalogue.observe(token)
        assert not catalogue.allowed()
    with pytest.raises(ValueError):
        CompleteQuestionChoices(Tokenizer(), [])


def test_development_fallback_waits_for_three_released_dispatches(tmp_path, monkeypatch):
    import json
    from threading import Event
    from research.dq_pilot_stage_lease_v1 import StageLease
    from scripts import personal_dq_cpu, personal_dq_fallback
    from src.tfg_phase0 import dq_property_choices

    store = personal_dq_fallback.DevelopmentQuestionFallback()
    store.root = tmp_path / "expanded" / "sessions"
    permit = {"id": "test-dev", "description": "Veo una puerta.", "development_only": True}
    (tmp_path / "scope.json").write_text(json.dumps({
        "development_question_fallback": permit, "campaign_authorized": False, "ground_truth_used": False,
    }))
    session = {"id": permit["id"], "description": permit["description"], "round": 0,
               "question_maximum_attempts": 3, "question_recoveries": {"0": []}}
    attempts = session["question_recoveries"]["0"]
    monkeypatch.setattr(StageLease, "for_host", lambda: pytest.fail("No debe adquirir una cuarta etapa"))
    for number in range(3):
        assert store._review_fallback(session, Event(), {}) is None
        attempts.append({"attempt": {"slot": number + 1}})

    monkeypatch.setattr(StageLease, "for_host", lambda: object())
    checked = []
    def verify_release(_session, _index, attempt, folder, _lease, _operations):
        checked.append((attempt["attempt"]["slot"], folder.name))
        if len(checked) == 3:
            raise ValueError("Liberación ausente")
        return {"verified": True}

    monkeypatch.setattr(personal_dq_cpu, "_released_attempt", verify_release)
    monkeypatch.setattr(dq_property_choices, "property_choices",
                        lambda *_: pytest.fail("Una liberación incompleta debe impedir la selección"))
    with pytest.raises(ValueError, match="Liberación ausente"):
        store._review_fallback(session, Event(), {})
    assert checked == [(i, f"dq-q1-slot{i}") for i in (1, 2, 3)]
