from copy import deepcopy
from datetime import datetime, timedelta, timezone
from threading import Event, RLock
from types import SimpleNamespace

import pytest

from backend.atlas_api import dialogue_passive_window
from backend.atlas_api.dialogue_passive_window import CADENCE_NS, DURATION_NS, ContinuousStability, RollingStability
from backend.atlas_api.dialogue_sessions import DialogueSessions
from backend.atlas_api.dialogue_workers import StagePending, StageStopped
from src.tfg_phase0 import dq_iterative_context, dq_recovery_policy
from src.tfg_phase0.dialogue_text_blocks import digest


@pytest.mark.parametrize(("original", "turns", "rejected", "expected"), [
    ("Veo una farmacia. La calle es asfaltada.", [], None, ("La calle", "anchura")),
    ("Veo una farmacia. La calle es asfaltada.", [],
     "¿Qué anchura tiene la calle?", ("La calle", "trazado")),
    ("Veo un edificio de varias plantas. A mi derecha se ve una cafetería.",
     [{"question": "¿Qué rasgo físico destaca en el edificio de varias plantas?", "clarifications": [],
       "answer": "El edificio tiene fachada de color beige y elementos de piedra gris en la planta baja."}],
     None, ("una cafetería", "acceso exterior")),
    ("No veo una calle. No sé si hay un edificio.", [], None, None),
    ("Veo una plaza. Hay un edificio. Veo también un edificio.", [],
     "¿De qué color es el edificio?", ("una plaza", "pavimento")),
])
def test_focused_observation_uses_confirmed_referents_and_pending_dimensions(
    original, turns, rejected, expected,
):
    recovery = {"version": dq_recovery_policy.FOCUSED_OBSERVATION_VERSION}
    if rejected:
        recovery["rejected_question"] = rejected
    request = {
        "round_index": len(turns), "history": {"native_text": f"Witness: {original}"},
        "iterative_context": {"original": original, "turns": turns}, "question_recovery": recovery,
    }
    assert dq_iterative_context.pending_observation(request) == expected


def question_run(outcomes):
    seen = []
    saved = []
    panel = {"images": [{"sha256": "image"}]}
    session = {"round": 1, "question_policy": dq_recovery_policy.VERSION, "workers": [],
               "rankings": [{"round": 1, "ranking": {"gallery_id": "test", "results": list(range(20))}}]}

    def generate(state, event, request):
        assert request["panel"] is panel
        code, release = outcomes[len(seen)]
        seen.append(request["question_recovery"]["retry"])
        operation = {"operation_id": str(len(seen)), "stage": "question", "round": 1}
        state["workers"].append({"operation": operation, "terminal": {**operation, "released": release}})
        if code:
            raise StageStopped(code)
        return "¿Tiene arcos el edificio?", []

    store = SimpleNamespace(validated_question=generate, lock=RLock(), sync_cancellation=lambda _: None,
                            save=lambda state: saved.append(deepcopy(state)))
    return store, session, panel, seen, saved


@pytest.mark.parametrize(("failures", "seen"), [
    ([(None, True)], [None]),
    ([("INVALID_QUESTION", True), (None, True)], [None, "semantic"]),
    ([("STOPPED_MEMORY", True), (None, True)], [None, "computational"]),
])
def test_recovers_only_a_failed_question(failures, seen):
    store, session, panel, actual, _ = question_run(failures)
    assert DialogueSessions.generate_question(store, session, Event(), {"panel": panel}) == (
        "¿Tiene arcos el edificio?", [],
    )
    assert actual == seen
    assert len(session["workers"]) == 1


def test_exhaustion_preserves_last_top10_and_never_uses_third_slot():
    store, session, panel, seen, saved = question_run([("STOPPED_MEMORY", True), ("INVALID_QUESTION", True)])
    for _ in range(2):
        with pytest.raises(StageStopped) as stopped:
            DialogueSessions.generate_question(store, session, Event(), {"panel": panel})
        assert stopped.value.code == dq_recovery_policy.TECHNICAL_END
    assert seen == [None, "computational"]
    assert len(saved) == 2
    assert session["technical_ranking"]["results"] == list(range(10))


def test_unverified_release_prevents_recovery():
    store, session, panel, seen, saved = question_run([("STOPPED_MEMORY", False)])
    with pytest.raises(StageStopped) as stopped:
        DialogueSessions.generate_question(store, session, Event(), {"panel": panel})
    assert stopped.value.code == "STOPPED_MEMORY"
    assert seen == [None] and not saved


@pytest.mark.parametrize("code,review_status,expected", [
    ("INVALID_QUESTION", "REJECTED", True),
    ("INVALID_QUESTION", "ACCEPTED", False),
    ("STOPPED_MEMORY", "REJECTED", False),
])
def test_witness_retry_cites_only_a_released_semantic_rejection(code, review_status, expected):
    store, session, panel, _, _ = question_run([(code, True), (None, True)])
    session["question_policy"] = dq_recovery_policy.WITNESS_VERSION
    generate = store.validated_question
    literal = "¿Qué tipo de fachada curva puedes ver en una esquina?"
    records = []

    def generate_with_review(state, event, request):
        records.append(request["question_recovery"])
        try:
            return generate(state, event, request)
        except StageStopped:
            state["workers"][-1]["question_review"] = {
                "status": review_status, "rejected_literal": literal, "review_issue": "discriminative",
            }
            raise

    store.validated_question = generate_with_review
    DialogueSessions.generate_question(store, session, Event(), {"panel": panel})
    assert records[0] == {"version": dq_recovery_policy.WITNESS_VERSION, "retry": None}
    assert records[1].get("rejected_question") == (literal if expected else None)
    assert records[1].get("review_issue") == ("discriminative" if expected else None)


@pytest.mark.parametrize("main,repeated", [
    ("¿Qué clase de ventana se observa a la izquierda?", True),
    ("¿Qué tipo de ventana se ve a la izquierda que ves?", True),
    ("¿Qué clase de ventana se observa a la derecha?", False),
])
def test_retry_checks_the_main_question_even_with_a_clarification(tmp_path, monkeypatch, main, repeated):
    rejected = "¿Qué tipo de ventana se ve a la izquierda?"
    question = {"main_question": main, "clarifications": ["¿Tiene contraventanas?"]}
    monkeypatch.setattr(DialogueSessions, "local_question_review_projection",
                        staticmethod(lambda *_: (question, None, [])))
    operation_root = tmp_path / "operation"
    operation_root.mkdir()
    record = {"operation": {"operation_id": operation_root.name}}
    session = {"question_policy": dq_recovery_policy.FLEXIBLE_VERSION, "round": 0, "workers": [record]}
    payload = {"original": "Veo dos fachadas con ventanas.", "history": [],
               "accumulated_description": "Two facades with windows are visible.",
               "question_recovery": {"retry": "semantic", "rejected_question": rejected}}
    coordinator = SimpleNamespace(workers=SimpleNamespace(root=tmp_path))
    with pytest.raises(StageStopped if repeated else StagePending) as result:
        DialogueSessions.review_question(coordinator, session, payload, question)
    if repeated:
        assert result.value.code == "INVALID_QUESTION"
        assert record["question_repetition"]["source"] == "rejected_in_same_round"
        assert record["question_review"]["review_issue"] == "nonredundant"
        assert record["question_review"]["rejected_literal"] == main
        assert not (operation_root / "question-review.request.json").exists()
    else:
        assert (operation_root / "question-review.request.json").is_file()


def test_common_prompt_keeps_panel_and_literal_history():
    original = "Veo una cruz en un espacio pavimentado."
    previous = {"round": 1, "question": "¿De qué material es el pavimento?",
                "clarifications": [], "answer": "Es de piedra."}
    picture = {"type": "image", "image": "I1"}
    native = {"messages": [{"content": "Formato Flexible."}, {"content": [picture, {"type": "text", "text": ""}]}]}
    request = {
        "visual_profile": "B_adaptive", "round_index": 1,
        "iterative_context": dq_iterative_context.from_session(original, [previous]),
        "history": {"prior_questions": [previous["question"]],
                    "native_text": f"Witness: {original}\nYou: {previous['question']}\nWitness: {previous['answer']}"},
        "question_recovery": {"version": dq_recovery_policy.VERSION, "retry": "semantic"},
        "accumulated_description": "There is a cross on a stone-paved surface.",
    }
    task = dq_iterative_context.unnumbered_observer_prompt(native, request)
    content = native["messages"][1]["content"]
    assert content[1] is picture
    for text in (original, previous["answer"], request["accumulated_description"], task):
        assert text in content[-1]["text"]
    assert dq_recovery_policy.SEMANTIC_RETRY in task


@pytest.mark.parametrize("retry", [None, "computational", "semantic"])
def test_third_round_prioritizes_a_new_physical_property_with_full_history(retry):
    original = "Veo una plaza y un edificio con balcones."
    turns = [
        {"round": 1, "question": "¿Cómo es el edificio?", "clarifications": [],
         "answer": "Tiene la fachada roja."},
        {"round": 2, "question": "¿Se ve una fuente?", "clarifications": [],
         "answer": "No puedo confirmarlo."},
    ]
    history = "\n".join([f"Witness: {original}", *(text for turn in turns for text in (
        f"You: {turn['question']}", f"Witness: {turn['answer']}"))])
    request = {
        "visual_profile": "B_adaptive", "round_index": 2,
        "iterative_context": dq_iterative_context.from_session(original, turns),
        "history": {"prior_questions": [turn["question"] for turn in turns], "native_text": history},
        "question_recovery": {"version": dq_recovery_policy.VERSION, "retry": retry},
    }
    picture = {"type": "image", "image": "I1"}
    instruction = {"type": "text", "text": "Instrucción histórica."}
    before = [instruction, picture, {"type": "text", "text": history}]
    native = {"messages": [{"content": "Formato Flexible."}, {"content": before.copy()}]}
    task = dq_iterative_context.unnumbered_observer_prompt(native, request)
    content = native["messages"][1]["content"]
    assert content[1] is picture
    assert all(turn["question"].removeprefix("¿").removesuffix("?") in content[-1]["text"] for turn in turns)
    assert all(turn["answer"] in content[-1]["text"] for turn in turns)
    if retry == "semantic":
        assert all(text in task for text in ("una única interrogativa", "atributo nuevo y concreto", "<think>"))
    else:
        assert content[:-1] == before[:-1]
        assert task == instruction["text"]
        assert content[-1]["text"] == "\n" + dq_iterative_context.render_observations(request)
        assert native["messages"][0]["content"] == "Formato Flexible."


@pytest.mark.parametrize("retry", [None, "computational"])
def test_qualified_round_uses_the_historical_prompt_for_initial_and_computational_attempt(retry):
    request = {"round_index": 0, "history": {"native_text": "Witness: Hay una torre de piedra."}}
    messages = [
        {"content": "Formato Flexible."},
        {"content": [{"type": "image", "image": "I1"}, {"type": "text", "text": ""}]},
    ]
    historical = {"messages": deepcopy(messages)}
    active = {"messages": deepcopy(messages)}
    assert dq_iterative_context.unnumbered_observer_prompt(active, {
        **request, "question_recovery": {"version": dq_recovery_policy.VERSION, "retry": retry},
    }) == dq_iterative_context.unnumbered_observer_prompt(historical, request)
    assert active == historical


def test_witness_prompt_changes_semantic_retry_and_preserves_input_photos():
    original = "Veo una fachada beige."
    image = {"type": "image", "image_ref": "I1"}
    messages = [{"content": "Formato Flexible."}, {"content": [image]}]
    request = {"round_index": 0, "history": {"native_text": f"Witness: {original}"}}

    def render(retry, **feedback):
        native = {"messages": deepcopy(messages)}
        task = dq_iterative_context.unnumbered_observer_prompt(
            native, {**request, "question_recovery": {"version": dq_recovery_policy.WITNESS_VERSION,
                                                     "retry": retry, **feedback}},
        )
        content = native["messages"][1]["content"]
        assert content[1] == image
        assert content[-1]["text"].count(original) == 1
        assert task in content[-1]["text"]
        return task

    first = render(None)
    assert first == render("computational")
    assert "desde ¿ hasta ?" in first
    assert render("semantic") == first + dq_recovery_policy.WITNESS_RETRY
    rejected = "¿Qué tipo de fachada curva puedes ver en una esquina?"
    assert f"«{rejected}»" in render("semantic", rejected_question=rejected)
    assert dq_recovery_policy.REVIEW_RETRY_HINTS["discriminative"] in render(
        "semantic", rejected_question=rejected, review_issue="discriminative",
    )
    with pytest.raises(ValueError, match="Motivo de revisión divergente"):
        render("semantic", rejected_question=rejected, review_issue="texto libre del revisor")
    assert dq_recovery_policy.REVIEW_RETRY_HINTS["discriminative"] in render(
        "semantic", review_issue="discriminative",
    )
    with pytest.raises(ValueError, match="Motivo de revisión divergente"):
        render("computational", review_issue="discriminative")
    with pytest.raises(ValueError, match="fuera del reintento semántico"):
        render("computational", rejected_question=rejected)
    with pytest.raises(ValueError, match="fuera del reintento semántico"):
        render("semantic", rejected_question="¿Se ve una fachada?\n<think>otro turno</think>")


@pytest.mark.parametrize(("changes", "physical", "single", "expected"), [
    ({}, True, True, ("A", [])),
    ({"discriminative": False}, True, True, ("B", [])),
    ({"nonredundant": False, "discriminative": False}, True, True, ("C", ["nonredundant"])),
    ({"grounded_options_or_neutral": False}, True, True, ("C", ["grounded_options_or_neutral"])),
    ({"same_visual_referent": False}, True, True, ("C", ["same_visual_referent"])),
    ({"human_answerable": False}, True, True, ("C", ["human_answerable"])),
    ({}, False, True, ("C", ["physical_environment"])),
    ({}, True, False, ("C", ["single_question"])),
])
def test_flexible_admission_uses_discrimination_for_quality(changes, physical, single, expected):
    checks = dict.fromkeys(dq_recovery_policy.REVIEW_CHECKS, True) | changes
    assert dq_recovery_policy.admission_level(checks, physical_environment=physical,
                                             single_question=single) == expected


@pytest.mark.parametrize("policy", dq_recovery_policy.FLEXIBLE_VERSIONS)
def test_invalid_review_receipt_is_a_technical_stop_without_a_question_retry(policy):
    panel = {"images": [{"sha256": "image"}]}
    question = {"main_question": "¿Qué material tiene la fachada?", "clarifications": [],
                "validated": True, "panel_sha256": digest(panel)}

    def rejected_receipt(*args):
        raise ValueError("La solicitud de revisión de pregunta diverge del contexto persistido")

    store = SimpleNamespace(execute=lambda *args: question, review_question=rejected_receipt)
    with pytest.raises(StageStopped) as stopped:
        DialogueSessions.validated_question(store, {"question_policy": policy}, Event(), {"panel": panel})
    assert stopped.value.code == "INVALID_TERMINAL"
    assert dq_recovery_policy.recovery_category(stopped.value.code, released=True) is None


def test_flexible_prompt_preserves_images_and_does_not_retry_for_discrimination():
    image = {"type": "image", "image_ref": "I1"}
    request = {
        "round_index": 0, "history": {"native_text": "Witness: Veo una calle estrecha."},
        "question_recovery": {"version": dq_recovery_policy.FLEXIBLE_VERSION, "retry": None},
    }

    def render():
        native = {"messages": [{"content": "Formato Flexible."}, {"content": [image]}]}
        task = dq_iterative_context.unnumbered_observer_prompt(native, request)
        assert native["messages"][1]["content"][1] is image
        assert "Veo una calle estrecha." in native["messages"][1]["content"][-1]["text"]
        return task

    assert render() == dq_recovery_policy.FLEXIBLE_TASK
    request["question_recovery"].update(retry="semantic", review_issue="discriminative")
    with pytest.raises(ValueError, match="Motivo de revisión divergente"):
        render()
    request["question_recovery"]["review_issue"] = "nonredundant"
    assert dq_recovery_policy.FLEXIBLE_RETRY in render()



def test_focused_prompt_keeps_rejected_literal_out_of_the_model_input():
    original = "Veo una plaza pequeña."
    turn = {"round": 1, "question": "¿Se ve una fuente?", "clarifications": [],
            "answer": "No puedo confirmarlo."}
    image = {"type": "image", "image_ref": "I1"}
    native = {"messages": [{"content": "Formato Flexible."}, {"content": [image]}]}
    rejected = "¿Qué propiedad física fija y observable se puede ver en la plaza?"
    request = {
        "round_index": 1, "visual_profile": "B_adaptive",
        "iterative_context": dq_iterative_context.from_session(original, [turn]),
        "history": {"prior_questions": [turn["question"]],
                    "native_text": f"Witness: {original}\nYou: {turn['question']}\nWitness: {turn['answer']}"},
        "question_recovery": {"version": dq_recovery_policy.FOCUSED_FLEXIBLE_VERSION, "retry": "semantic",
                              "rejected_question": rejected, "review_issue": "human_answerable"},
    }
    task = dq_iterative_context.unnumbered_observer_prompt(native, request)
    assert task.startswith(dq_recovery_policy.FOCUSED_TASK)
    assert dq_recovery_policy.FOCUSED_RETRY in task
    assert rejected not in native["messages"][1]["content"][-1]["text"]
    assert native["messages"][1]["content"][1] is image
    assert original in native["messages"][1]["content"][-1]["text"]
    assert turn["answer"] in native["messages"][1]["content"][-1]["text"]
    assert request["question_recovery"]["rejected_question"] == rejected


@pytest.mark.parametrize(("policy", "initial_task", "retry_task"), [
    (dq_recovery_policy.GROUNDED_FLEXIBLE_VERSION, dq_recovery_policy.GROUNDED_TASK,
     dq_recovery_policy.GROUNDED_RETRY),
    (dq_recovery_policy.NEUTRAL_FLEXIBLE_VERSION, dq_recovery_policy.NEUTRAL_TASK,
     dq_recovery_policy.NEUTRAL_RETRY),
    (dq_recovery_policy.FOCUSED_OBSERVATION_VERSION, dq_recovery_policy.NEUTRAL_TASK,
     dq_recovery_policy.NEUTRAL_RETRY),
])
def test_grounded_prompt_distinguishes_questions_and_uncertainty_from_facts(policy, initial_task, retry_task):
    original = "Veo una plaza. No puedo confirmar que haya una fuente."
    turn = {"round": 1, "question": "¿Cuántas plantas tiene el edificio?", "clarifications": [],
            "answer": "Veo un edificio de cinco plantas. Quizá hay un carril bici."}
    request = {
        "round_index": 1, "visual_profile": "B_adaptive",
        "iterative_context": dq_iterative_context.from_session(original, [turn]),
        "history": {"prior_questions": [turn["question"]],
                    "native_text": f"Witness: {original}\nYou: {turn['question']}\nWitness: {turn['answer']}"},
        "question_recovery": {"version": policy, "retry": "semantic",
                              "rejected_question": "¿Qué detalle tiene el carril bici?", "review_issue": "single_question"},
    }
    image = {"type": "image", "image_ref": "I1"}
    native = {"messages": [{"content": "Formato Flexible."}, {"content": [image]}]}
    task = dq_iterative_context.unnumbered_observer_prompt(native, request)
    content = native["messages"][1]["content"]
    assert content[1] is image
    if policy == dq_recovery_policy.FOCUSED_OBSERVATION_VERSION:
        assert "«una plaza»" in content[0]["text"]
        assert "pavimento" in content[0]["text"]
        assert "fuente" not in content[0]["text"]
    expected = ("Hechos explícitos del testigo:\nVeo una plaza.\nVeo un edificio de cinco plantas.\n"
                "Incertidumbre o negación, sin acreditar presencia:\nNo puedo confirmar que haya una fuente.\n"
                "Quizá hay un carril bici.\nDatos ya preguntados:\n¿Cuántas plantas tiene el edificio?")
    assert expected in content[-1]["text"]
    assert request["question_recovery"]["rejected_question"] not in content[-1]["text"]
    assert task.startswith(initial_task + retry_task)
    assert dq_recovery_policy.REVIEW_RETRY_HINTS["single_question"] in task


def test_simple_retry_carries_the_released_rejection_into_the_model_history():
    store, session, panel, _, _ = question_run([("INVALID_QUESTION", True), (None, True)])
    session["question_policy"] = dq_recovery_policy.SIMPLE_RETRY_VERSION
    generate = store.validated_question
    initial = "Veo una plaza."
    previous = {"round": 1, "question": "¿Cómo es la forma de la plaza?", "clarifications": [],
                "answer": "Es rectangular."}
    rejected = "¿Qué suelo tiene la plaza y de qué color es?"

    def observe(state, event, request):
        native = {"messages": [{"content": "Formato Flexible."}, {"content": [{"type": "image"}]}]}
        task = dq_iterative_context.unnumbered_observer_prompt(native, request)
        if request["question_recovery"]["retry"] is None:
            assert task == dq_recovery_policy.NEUTRAL_TASK
        else:
            message = native["messages"][1]["content"][-1]["text"]
            assert all(literal in message for literal in (initial, previous["answer"], previous["question"], rejected))
            assert task == (dq_recovery_policy.SIMPLE_RETRY_TASK + " "
                            + dq_recovery_policy.REVIEW_RETRY_HINTS["single_question"])
        try:
            return generate(state, event, request)
        except StageStopped:
            DialogueSessions.record_question_rejection(state, "single_question", rejected)
            raise

    store.validated_question = observe
    payload = {"panel": panel, "round_index": 1, "visual_profile": "B_adaptive",
               "iterative_context": dq_iterative_context.from_session(initial, [previous]),
               "history": {"prior_questions": [previous["question"]],
                           "native_text": f"Witness: {initial}\nYou: {previous['question']}\nWitness: {previous['answer']}"}}
    assert DialogueSessions.generate_question(store, session, Event(), payload)[0] == "¿Tiene arcos el edificio?"


@pytest.mark.parametrize(("version", "original", "task", "target"), [
    (dq_recovery_policy.DIRECTED_OBSERVATION_VERSION, "Veo una calle asfaltada.",
     dq_recovery_policy.NEUTRAL_TASK, None),
    (dq_recovery_policy.DIRECTED_FIRST_OBSERVATION_VERSION, "Veo una calle asfaltada.",
     dq_recovery_policy.DIRECTED_RETRY_TASK, "Único dato pendiente «anchura»"),
    (dq_recovery_policy.DIRECTED_FIRST_OBSERVATION_VERSION, "Quizá se ve una fuente.",
     dq_recovery_policy.DIRECTED_UNANCHORED_TASK, None),
])
def test_first_attempt_focus_is_separately_versioned(version, original, task, target):
    image = {"type": "image", "image_ref": "I1"}
    raw = {"messages": [{"content": "Formato Flexible."}, {"content": [image]}]}
    request = {
        "round_index": 0, "visual_profile": "B_adaptive",
        "history": {"prior_questions": [], "native_text": f"Witness: {original}"},
        "question_recovery": {"version": version, "retry": None},
        "reserved_testimony": {"statement": "control-fuera-del-prompt"},
    }
    assert dq_iterative_context.unnumbered_observer_prompt(raw, request) == task
    opening, same_image, ending = raw["messages"][1]["content"]
    assert same_image is image
    assert (target in opening["text"]) if target else ("Objetivo de la pregunta" not in opening["text"])
    assert original in ending["text"]
    assert "control-fuera-del-prompt" not in repr(raw)


def test_directed_retry_binds_one_new_dimension_and_retains_literal_context():
    original = "Veo una calle peatonal estrecha. Quizá hay una fuente."
    previous = {"round": 1, "question": "¿El suelo de la calle es de piedra?",
                "clarifications": [], "answer": "No puedo confirmarlo."}
    request = {
        "round_index": 1, "visual_profile": "B_adaptive",
        "iterative_context": dq_iterative_context.from_session(original, [previous]),
        "history": {"prior_questions": [previous["question"]],
                    "native_text": f"Witness: {original}\nYou: {previous['question']}\nWitness: {previous['answer']}"},
        "question_recovery": {"version": dq_recovery_policy.DIRECTED_OBSERVATION_VERSION, "retry": "semantic",
                              "rejected_question": "¿Hay una fuente en la plaza?",
                              "review_issue": "grounded_options_or_neutral"},
        "coordinates": [0, 0],
        "reserved_testimony": "privileged-content",
    }
    image = {"type": "image", "image_ref": "I1"}
    native = {"messages": [{"content": "Formato Flexible."}, {"content": [image]}]}
    task = dq_iterative_context.unnumbered_observer_prompt(native, request)
    opening, same_image, ending = native["messages"][1]["content"]
    assert same_image is image
    assert "«una calle peatonal estrecha»" in opening["text"]
    assert "Único dato pendiente «trazado»" in opening["text"]
    assert all(literal in ending["text"] for literal in
               (original.split(". ")[0], previous["question"], previous["answer"],
                request["question_recovery"]["rejected_question"]))
    assert "Defecto del intento anterior" in ending["text"]
    assert "privileged-content" not in repr(native)
    assert task == dq_recovery_policy.DIRECTED_RETRY_TASK


@pytest.mark.parametrize(("original", "expected"), [
    ("No veo una calle. Creo que hay una fuente.", None),
    ("Veo una calle. Veo también otra calle.", None),
    ("Veo una fuente de piedra. Hay una plaza rectangular.", ("una fuente de piedra", "forma")),
])
def test_directed_target_requires_an_affirmed_and_unambiguous_referent(original, expected):
    request = {"round_index": 0, "history": {"native_text": f"Witness: {original}"}}
    assert dq_iterative_context.directed_observation(request) == expected


def test_directed_decoder_reserves_rejections_for_the_complete_question():
    transformers = pytest.importorskip("transformers")
    from scripts.dq_exact_question_repetition import ExactQuestionRepetition

    assert transformers
    decoder = ExactQuestionRepetition.__new__(ExactQuestionRepetition)
    decoder.reference_tokens = {b" y ": [1]}
    decoder.previous = {b"previous"}
    decoder.presence_probe = True
    decoder.bind_semantic_retry({"version": dq_recovery_policy.DIRECTED_OBSERVATION_VERSION,
                                 "retry": "semantic", "rejected_question": "¿Ves una plaza?"})
    assert decoder.reference_tokens == {}
    assert decoder.previous == set()
    assert decoder.rejected_question is None
    assert decoder.presence_probe is False
    assert dq_iterative_context.grounded_question_findings(
        "¿Ves árboles y puedes ver bancos?", "Veo una plaza.", [], directed=True,
    ) == ("single_question", [])
    assert dq_iterative_context.grounded_question_findings(
        "¿El suelo es de piedra o de hormigón?", "Veo una plaza.", [], directed=True,
    ) == (None, [])


@pytest.mark.parametrize(("question", "expected"), [
    ("¿Hay algún elemento que se use para separar el carril de la acera?", (None, ["carril"])),
    ("¿Hay algún carril bici junto a la acera?", (None, [])),
    ("¿Qué tipo de edificio se puede ver en la plaza?", (None, [])),
    ("¿Qué característica física se puede observar en la plaza?", ("human_answerable", [])),
    ("¿Qué tipo de edificio se ve y qué detalles destacan?", ("single_question", [])),
    ("¿Cómo es el pavimento y de qué color es la fachada?", ("single_question", [])),
    ("¿Qué color tiene el edificio y cuándo se encuentra la cafetería en relación con él?", ("single_question", [])),
    ("¿El suelo es de piedra o de hormigón?", (None, [])),
    ("¿Hay bancos y árboles junto a la plaza?", (None, [])),
])
def test_grounded_question_checks_preserve_neutral_presence(question, expected):
    original = "Hay una plaza y veo la acera. No puedo confirmar que haya un carril."
    assert dq_iterative_context.grounded_question_findings(question, original, []) == expected


def clean_window():
    host = SimpleNamespace(POLICY=SimpleNamespace(minimum_host_available_bytes=40,
                                                  maximum_available_spread_bytes=12,
                                                  maximum_psi_avg10=0.1), COUNTERS=("oom_kill",))
    stability = RollingStability(host)
    row = {"stagelease_owner": False, "compute_contexts": 0, "previous_cgroups": {}, "ollama": [],
           "available_bytes": 60, "swap_used_bytes": 0, "boot_id": "test", "lease_revision": "a",
           "host_psi": {name: {"avg10": 0.0, "total_us": 4} for name in ("some", "full")},
           "vmstat": {"oom_kill": 0}}
    for instant in range(0, DURATION_NS + 1, CADENCE_NS):
        stability.observe({**row, "monotonic_ns": instant})
    return stability, row


def test_quiet_window_loses_continuity_at_release_or_gap():
    stability, row = clean_window()
    assert len(stability.evidence(now_ns=DURATION_NS, boot_id="test", lease_revision="a")) == 31
    assert stability.evidence(now_ns=DURATION_NS, boot_id="test", lease_revision="b") is None
    assert stability.evidence(now_ns=DURATION_NS + CADENCE_NS + 1, boot_id="test", lease_revision="a") is None
    stability.observe({**row, "monotonic_ns": DURATION_NS + CADENCE_NS, "lease_revision": "b"})
    assert len(stability.samples) == 1
    stability.observe({**row, "monotonic_ns": DURATION_NS + 3 * CADENCE_NS, "lease_revision": "b"})
    assert len(stability.samples) == 1
    stability.invalidate()
    assert not stability.samples


@pytest.mark.parametrize("event", [
    {"stagelease_owner": True},
    {"compute_contexts": 1},
    {"previous_cgroups": {"worker": True}},
    {"ollama": ["resident"]},
    {"clock_offset_ns": 10_000_001},
    {"boot_id": "reboot"},
    {"swap_used_bytes": 1},
    {"vmstat": {"oom_kill": 1}},
    {"host_psi": {"some": {"avg10": 0.0, "total_us": 5}, "full": {"avg10": 0.0, "total_us": 4}}},
])
def test_quiet_window_rejects_evidence_preceding_a_resource_transition(event):
    stability, row = clean_window()
    instant = DURATION_NS + CADENCE_NS
    observation = {**row, **event, "monotonic_ns": instant}
    stability.observe(observation)
    assert stability.evidence(now_ns=instant, boot_id=observation["boot_id"], lease_revision="a") is None


def test_preflight_vetoes_window_expired_while_persisting_receipt(monkeypatch):
    rolling, _ = clean_window()
    monitor = ContinuousStability.__new__(ContinuousStability)
    monitor.lock = RLock()
    monitor.window = rolling
    monitor._identity = lambda: ("test", "a", False)
    monitor._collect = lambda: None
    clock = [DURATION_NS]
    monkeypatch.setattr(dialogue_passive_window, "monotonic_ns", lambda: clock[0])

    def persist(_):
        clock[0] += CADENCE_NS + 1

    expires = datetime.now(timezone.utc) + timedelta(minutes=2)
    with pytest.raises(dialogue_passive_window.StabilityVeto, match="caducó al persistir"):
        monitor.preflight(lambda: {"native": True}, cancelled=Event(), expires=expires, save=persist)


@pytest.mark.parametrize(("suffix", "expected"), [
    ("¿Hay un edificio de tres plantas con una fachada de piedra gris y una torre de tres niveles"
     " en la plaza que has visto?", "nonredundant"),
    ("¿Qué edificio de tres plantas con una fachada de piedra gris y una torre de tres niveles"
     " puedes ver en la plaza?", "nonredundant"),
    ("¿Qué edificio de tres plantas con una fachada de piedra blanca y una torre de tres niveles"
     " puedes ver en la plaza?", None),
    ("¿Qué edificio de tres plantas con una fachada de piedra gris y una torre de dos niveles"
     " puedes ver en la plaza?", None),
    ("¿Qué edificio de tres plantas con una fachada de piedra gris y una torre de tres niveles"
     " puedes ver en la calle?", None),
    ("¿Cuántas plantas tiene el edificio junto al arco?", None),
])
def test_grounded_policy_detects_only_same_unconfirmed_presence(suffix, expected):
    earlier = {"round": 1, "question": "¿Hay un edificio de tres plantas con una fachada de piedra gris y "
                                      "una torre de tres niveles en la plaza?",
               "clarifications": [], "answer": "No puedo confirmarlo."}
    observations = "Veo un arco de piedra. Veo una plaza."
    assert dq_iterative_context.grounded_question_findings(suffix, observations, [earlier]) == (expected, [])


def test_same_descriptors_with_two_reported_places_require_review():
    history = [{"round": 1, "question": "¿Hay un edificio de tres plantas en la plaza?",
                "clarifications": [], "answer": "No lo sé."}]
    assert dq_iterative_context.grounded_question_findings(
        "¿Qué edificio de tres plantas ves en la plaza?", "Veo una plaza. Más allá hay otra plaza.", history,
    ) == (None, [])


def test_clause_generation_isolates_the_target_but_preserves_the_review_history():
    original = "Veo un edificio de varias plantas y a mi derecha hay una cafetería."
    request = {"round_index": 0, "history": {"native_text": "Witness: " + original},
               "question_recovery": {"version": dq_recovery_policy.CLAUSE_OBSERVATION_VERSION, "retry": None}}
    image = {"type": "image", "image_ref": "I1"}
    raw = {"messages": [{"content": "Ofrece aclaraciones."}, {"content": [image]}]}
    task = dq_iterative_context.unnumbered_observer_prompt(raw, request)
    assert "«un edificio de varias plantas»" in task and "«color exterior»" in task
    assert "a mi derecha" not in repr(raw) and "cafetería" not in repr(raw)
    assert "aclaraciones" not in raw["messages"][0]["content"]
    assert request["history"]["native_text"] == "Witness: " + original
    assert raw["messages"][1]["content"][1] is image


def test_clause_selector_binds_the_answer_to_the_asked_reference():
    original = "Hay una plaza rectangular y un edificio."
    turns = [{"question": "¿Cuántas plantas tiene el edificio?", "clarifications": [],
              "answer": "Son tres y es azul."}]
    first = dq_iterative_context.clause_observation(original, turns, {})
    assert (first["referent"], first["property"]) == ("una plaza rectangular", "pavimento")
    building = original.index("un edificio")
    focus = dq_iterative_context.clause_observation(original, turns, {
        "admitted_spans": [[0, building, building + len("un edificio")]],
        "previous_rejections": ["¿Cuántos accesos tiene la plaza?"],
    })
    assert (focus["referent"], focus["property"]) == ("un edificio", "material visible")
    start, end = focus["span"]
    assert original[start:end] == focus["referent"]


def test_clause_semantic_retry_changes_target_and_skips_the_actual_rejected_property():
    original = "Hay un edificio y una cafetería de piedra."
    first = dq_iterative_context.clause_observation(original, [], {})
    technical = dq_iterative_context.clause_observation(original, [], {"retry": "computational"})
    assert first == technical
    retry = dq_iterative_context.clause_observation(original, [], {
        "retry": "semantic", "rejected_question": "¿De qué material es el edificio a tu derecha?",
    })
    assert first["property"] == "color exterior"
    assert (retry["referent"], retry["property"]) == ("un edificio", "número de plantas")


@pytest.mark.parametrize("literal", ["No sé si hay un arco y una torre.", "Si hubiera una torre al fondo.",
                                      "Veo una torre y otra torre.", "Hay una torre. Corrijo, es una chimenea."])
def test_clause_selector_requires_one_asserted_referent(literal):
    assert dq_iterative_context.clause_observation(literal, [], {}) is None


def test_clause_policy_carries_admitted_spans_and_rejections_through_the_session():
    store, session, panel, _, _ = question_run([(None, True)])
    session["question_policy"] = dq_recovery_policy.CLAUSE_OBSERVATION_VERSION
    original = "Veo una plaza."
    rejected = "¿Cómo es la forma de la plaza de la derecha?"
    session["text_admissions"] = {"0": {"admitted_units": ["A plaza is visible."],
                                      "final_verdict": {"grounded_clauses": [
                                          {"source": original[0:13], "source_span": [0, 13]}]}}}
    session["question_recoveries"] = {"0": [{"category": "semantic", "attempt": {"question_review": {
        "status": "REJECTED", "rejected_literal": rejected}}}]}
    generate = store.validated_question
    saved = []
    def inspect(state, event, request):
        saved.append(request["question_recovery"])
        return generate(state, event, request)

    store.validated_question = inspect
    payload = {"original": original, "panel": panel, "history": [{"answer": "No lo sé."}]}
    DialogueSessions.generate_question(store, session, Event(), payload)
    assert saved == [{"version": dq_recovery_policy.CLAUSE_OBSERVATION_VERSION, "retry": None,
                      "previous_rejections": [rejected], "admitted_spans": [[0, 0, 13]]}]
    session["text_admissions"]["0"]["final_verdict"]["grounded_clauses"][0]["source"] = "Una torre."
    with pytest.raises(StageStopped) as stopped:
        DialogueSessions.generate_question(store, session, Event(), payload)
    assert stopped.value.code == "INVALID_TEXT"
