from copy import deepcopy
from hashlib import sha256
import json
from types import SimpleNamespace

import pytest

from backend.atlas_api.dialogue_checkpoint import CheckpointSessions, QUESTION_REVIEW
from backend.atlas_api.dialogue_workers import StagePending, StageStopped, operation_for
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0 import dq_iterative_context


ORIGINAL = "La plaza tiene soportales y un edificio de ladrillo."
ACCUMULATED = "The plaza has arcades and a brick building with pale stone ornaments."
MAIN = "¿Qué tipo de edificio se encuentra en la parte derecha de la plaza?"
CLARIFICATION = "¿Es un edificio moderno, de ladrillo rojizo, o de otro tipo?"
ANSWER = "Es un edificio de aspecto histórico, de ladrillo rojizo, con ornamentos de piedra clara."


def example():
    return {
        "round_index": 2,
        "visual_profile": "B_adaptive",
        "accumulated_description": ACCUMULATED,
        "history": {
            "prior_questions": [f"{MAIN} {CLARIFICATION}", "¿Hay una fuente bajo los soportales?"],
            "native_text": f"Witness: {ORIGINAL}\nYou: {MAIN} {CLARIFICATION}\nWitness: {ANSWER}\n"
                           "You: ¿Hay una fuente bajo los soportales?\nWitness: No alcanzo a verlo.",
            "turn_count": 2,
        },
        "iterative_context": dq_iterative_context.from_session(ORIGINAL, [
            {"round": 1, "question": MAIN, "clarifications": [CLARIFICATION], "answer": ANSWER,
             "private_metadata": "MADP_PRIVATE_ID"},
            {"round": 2, "question": "¿Hay una fuente bajo los soportales?", "clarifications": [],
             "answer": "No alcanzo a verlo."},
        ]),
    }


def test_history_preserves_both_rounds_and_literal_uncertainty():
    request = example()
    assert dq_iterative_context.render(request).splitlines() == [
        "", "Descripción inicial del testigo:", ORIGINAL, "", "Diálogo anterior:",
        f"Pregunta principal 1: {MAIN}", f"Aclaración: {CLARIFICATION}",
        f"Respuesta literal del testigo: {ANSWER}",
        "Pregunta principal 2: ¿Hay una fuente bajo los soportales?",
        "Respuesta literal del testigo: No alcanzo a verlo.",
    ]


def test_divergent_clarification_is_rejected():
    request = example()
    request["iterative_context"]["turns"][0]["clarifications"] = []
    with pytest.raises(ValueError, match="diverge del historial"):
        dq_iterative_context.render(request)


def test_observation_prompt_keeps_the_literal_and_marks_uncertainty():
    request = example()
    request["iterative_context"]["turns"][1]["answer"] = "No lo sé."
    request["history"]["native_text"] = request["history"]["native_text"].replace(
        "No alcanzo a verlo.", "No lo sé.",
    )
    prompt = dq_iterative_context.render_observations(request)
    assert ORIGINAL in prompt and ANSWER in prompt
    assert "Respuesta con incertidumbre: No lo sé." in prompt
    assert "Dato ya preguntado 1:" in prompt
    assert ACCUMULATED not in prompt


def test_unnumbered_followup_allows_one_question_and_retains_the_views():
    request = example()
    image = {"type": "image", "image_ref": "I1"}
    system = {"role": "system", "content": "Contrato Flexible."}
    user = {"role": "user", "content": [image]}
    task = dq_iterative_context.unnumbered_observer_prompt({"messages": [system, user]}, request)
    assert "Si la pregunta principal basta, termina ahí" in task
    assert "precisa esa misma propiedad" in task
    assert "nombra el referente" in task
    assert user["content"][1] is image
    assert ANSWER in user["content"][-1]["text"]


def test_shared_compact_profile_preserves_q1_and_archived_versions():
    version = dq_iterative_context.observer_version
    assert version(0, compact=True) == dq_iterative_context.CONCISE_OBSERVER_VERSION
    assert version(1, compact=True) == dq_iterative_context.CONCISE_OBSERVER_VERSION
    assert version(2) == dq_iterative_context.CONCISE_OBSERVER_VERSION
    assert version(2, compact=True) == dq_iterative_context.COMPACT_OBSERVER_VERSION
    assert version(2, compact=True, archived=dq_iterative_context.ANCHORED_OBSERVER_VERSION
                   ) == dq_iterative_context.ANCHORED_OBSERVER_VERSION


def test_compact_profile_reaches_native_prompt_without_altering_panel():
    runtime = pytest.importorskip("research.dq_pilot_gb10_runtime_v1")
    request = example()
    request.update(session_id="dq-dev-b-flexible-00000000-0000-4000-8000-000000000000",
                   images=[{"image_ref": f"I{i}"} for i in range(1, 11) if i != 4],
                   missing_candidate_refs=["C4"], observer_context_version=dq_iterative_context.ANCHORED_OBSERVER_VERSION)
    previous = runtime.concise_request_messages(request)
    request["observer_context_version"] = dq_iterative_context.observer_version(2, compact=True)
    compact = runtime.concise_request_messages(request)
    assert compact["messages"][0] == previous["messages"][0]
    user, previous_user = (native["messages"][1]["content"] for native in (compact, previous))
    assert user[:-1] == previous_user[:-1]
    assert user[-1]["text"] == "\n" + dq_iterative_context.render_observations(request)


def test_contextual_repeat_requires_a_bound_referent_and_same_property():
    previous = ["¿Qué tipo de pavimento se ve en este espacio?"]
    context = {"original": "Estoy en un espacio cubierto junto a un pilar."}
    repeat = dq_iterative_context.contextual_repeat
    assert repeat("¿Qué clase de pavimento se ve en este espacio cubierto?", previous, context)
    assert not repeat("¿Qué dibujo tiene el pavimento en este espacio cubierto?", previous, context)
    assert not repeat("¿Qué tipo de pavimento se ve en este espacio abierto?", previous, context)
    ambiguous = {"original": "Estoy en un espacio cubierto. A lo lejos se ve otro espacio."}
    assert not repeat("¿Qué tipo de pavimento se ve en este espacio cubierto?", previous, ambiguous)


@pytest.mark.parametrize("round_index", [0, 1, 2])
def test_concise_observer_preserves_the_historical_message_layout(round_index):
    runtime = pytest.importorskip("research.dq_pilot_gb10_runtime_v1")
    request = example()
    turns = request["iterative_context"]["turns"][:round_index]
    transcript = [f"Witness: {ORIGINAL}"]
    prior = request["history"]["prior_questions"][:round_index]
    for turn, question in zip(turns, prior, strict=True):
        transcript.extend([f"You: {question}", f"Witness: {turn['answer']}"])
    request.update(round_index=round_index, session_id="dq-dev-b-flexible-00000000-0000-4000-8000-000000000000",
                   images=[{"image_ref": f"I{i}"} for i in range(1, 11) if i != 4],
                   missing_candidate_refs=["C4"],
                   history={"native_text": "\n".join(transcript), "turn_count": round_index, "prior_questions": prior})
    del request["iterative_context"]
    historical = runtime.concise_request_messages(request)
    if turns:
        request["iterative_context"] = dq_iterative_context.from_session(ORIGINAL, turns)
    request["observer_context_version"] = dq_iterative_context.CONCISE_OBSERVER_VERSION

    compact = runtime.concise_request_messages(request)
    old_user, new_user = (prompt["messages"][1]["content"] for prompt in (historical, compact))
    assert new_user == old_user
    assert compact["messages"][0]["content"] == dq_iterative_context.CONCISE_OBSERVER_PROMPT
    assert len(compact["messages"][0]["content"]) < len(historical["messages"][0]["content"])
    assert compact["observer_context_version"] == request["observer_context_version"]


@pytest.mark.parametrize("question", [
    "What can you see in the square?",
    "¿Qué tipo de edificio destaca? (a) De ladrillo, (b) de piedra.",
    "En la plaza, ¿qué tipo de pavimento ves?",
])
def test_concise_observer_requires_complete_spanish_interrogatives(question):
    flexible = pytest.importorskip("research.dq_pilot_flexible_v1")
    request = example()
    request.update(observer_context_version=dq_iterative_context.CONCISE_OBSERVER_VERSION)
    with pytest.raises(flexible.DQPilotHostError) as rejected:
        flexible.project_flexible_round(
            f"<think>Contraste visual.</think><question>{question}</question>",
            request=request, request_sha256="c" * 64,
        )
    assert rejected.value.reasons == ("question:incomplete",)


def test_native_prompt_retains_panel_and_historical_path():
    runtime = pytest.importorskip("research.dq_pilot_gb10_runtime_v1")
    request = example()
    request.update(session_id="dq-dev-b-flexible-00000000-0000-4000-8000-000000000000",
                   images=[{"image_ref": f"I{i}"} for i in range(1, 11) if i != 4],
                   missing_candidate_refs=["C4"])
    historical = deepcopy(request)
    del historical["iterative_context"]
    before = runtime.concise_request_messages(historical)
    after = runtime.concise_request_messages(request)
    old_user, new_user = (prompt["messages"][1]["content"] for prompt in (before, after))
    assert old_user[:-1] == new_user[:-1]
    assert new_user[-1]["text"].endswith(ACCUMULATED)
    assert "Sin evidencia visual disponible." in [item.get("text") for item in new_user]
    assert dq_iterative_context.render(request) in new_user[-1]["text"]
    assert "MADP_PRIVATE_ID" not in str(after)
    system = after["messages"][0]["content"]
    assert dq_iterative_context.INSTRUCTION in system
    assert after["system_prompt_sha256"] == sha256(system.encode()).hexdigest()
    assert after["iterative_context_version"] == dq_iterative_context.VERSION
    assert "iterative_context_version" not in before


@pytest.mark.parametrize("round_index", [0, 1, 2])
def test_observer_prompt_replaces_only_task_and_extends_system(round_index):
    runtime = pytest.importorskip("research.dq_pilot_gb10_runtime_v1")
    request = example()
    request.update(round_index=round_index, session_id="dq-dev-b-flexible-00000000-0000-4000-8000-000000000000",
                   images=[{"image_ref": f"I{i}"} for i in range(1, 11) if i != 4],
                   missing_candidate_refs=["C4"])
    context = request.pop("iterative_context")
    turns = context["turns"][:round_index]
    transcript = [f"Witness: {ORIGINAL}"]
    prior = []
    for turn in turns:
        prior.append(" ".join([turn["question"], *turn["clarifications"]]))
        transcript.extend([f"You: {prior[-1]}", f"Witness: {turn['answer']}"])
    request["history"] = dict(native_text="\n".join(transcript), turn_count=round_index, prior_questions=prior)
    if turns:
        request["iterative_context"] = dq_iterative_context.from_session(ORIGINAL, turns)
    before = runtime.concise_request_messages(request)
    request["observer_context_version"] = dq_iterative_context.OBSERVER_CONTEXT_VERSION
    after = runtime.concise_request_messages(request)
    system, user = after["messages"]
    assert before["messages"][0]["content"] == system["content"].replace(dq_iterative_context.OBSERVER_SYSTEM_INSTRUCTION, "")
    assert before["messages"][1]["content"][1:] == user["content"][1:]
    assert user["content"][0]["text"] == dq_iterative_context.OBSERVER_TASK
    assert after["instruction_sha256"] == sha256(dq_iterative_context.OBSERVER_TASK.encode()).hexdigest()
    assert after["system_prompt_sha256"] == sha256(system["content"].encode()).hexdigest()
    assert after["observer_context_version"] == request["observer_context_version"]
    assert after.get("iterative_context_version") == (dq_iterative_context.VERSION if turns else None)
    assert "MADP_PRIVATE_ID" not in str(after)


def test_paraphrase_is_rejected_by_directed_semantic_review():
    flexible = pytest.importorskip("research.dq_pilot_flexible_v1")
    request = example()
    request.update(request_id="fixture", source_panel_sha256="a" * 64, source_ranking_sha256="b" * 64)
    projection = flexible.project_flexible_round(
        "<think>El edificio tiene rasgos arquitectónicos reconocibles.</think>"
        "<question>¿De qué estilo es el edificio que ves a tu derecha en la plaza?</question>",
        request=request, request_sha256="c" * 64,
    )
    assert projection["semantic_review_required"] is True
    receipt = {
        "round_sha256": flexible.canonical_sha256(projection),
        "ground_truth_used": False,
        "reviewer": "fixture",
        "checks": dict(same_visual_referent=True, nonredundant=False, grounded_options_or_neutral=True,
                       discriminative=True, human_answerable=True),
    }
    with pytest.raises(flexible.DQPilotHostError) as raised:
        flexible.confirm_flexible_review(projection, receipt)
    assert raised.value.reasons == ("flexible:directed_review_required",)


@pytest.mark.parametrize("round_index,question,details", [
    (0, "¿Hay soportales?", [("presencia de soportales", False, "E0 los menciona de forma explícita")]),
    (0, "¿Hay una galería cubierta frente a los edificios?",
     [("presencia de soportales", False, "El revisor identifica la galería como los soportales de E0")]),
    (1, "¿De qué son los ornamentos del edificio de ladrillo?",
     [("material de los ornamentos", False, "La respuesta por el lado derecho indica piedra clara")]),
    (2, "¿Alcanza a verse alguna fuente debajo de la galería?",
     [("presencia de fuente", False, "La Q2 anterior pidió el mismo dato y el testigo dijo que no lo veía")]),
    (0, "¿Los soportales rodean la plaza por completo o solo uno de sus lados?",
     [("extensión de los soportales", True, "E0 confirma su presencia y deja abierta su extensión")]),
    (0, "¿Ves una torre con reloj junto a la plaza?",
     [("presencia de una torre con reloj", True, "La torre no aparece en la descripción")]),
    (0, "¿Hasta dónde llegan los soportales? ¿Son una galería cubierta?",
     [("extensión", True, "E0 solo confirma presencia"),
      ("si están cubiertos", False, "La aclaración vuelve a preguntar por una propiedad de los soportales ya dada")]),
    (2, "¿Hasta dónde llegan los soportales? ¿Están a un lado o a varios?",
     [("extensión", True, "El historial confirma presencia y deja abierta su extensión"),
      ("número de lados cubiertos", True, "Las opciones ayudan a responder sobre la extensión")]),
    (0, "¿Qué tipo de señales de tráfico se pueden ver en esta calle? ¿Son de peatones, de entrada, de salida o de otro tipo?",
     [("tipo de señalización fija", True, "E0 no trata la señalización"),
      ("categorías de señalización", True, "Las opciones concretan la misma propiedad")]),
])
def test_directed_review_of_each_interrogative(tmp_path, round_index, question, details):
    flexible = pytest.importorskip("research.dq_pilot_flexible_v1")
    request = example()
    turns = request["iterative_context"]["turns"][:round_index]
    prior = request["history"]["prior_questions"][:round_index]
    request.update(round_index=round_index, history={"prior_questions": prior, "turn_count": round_index},
                   request_id="fixture", source_panel_sha256="a" * 64, source_ranking_sha256="b" * 64)
    payload = {"original": ORIGINAL, "accumulated_description": ACCUMULATED, "history": turns}
    operation = operation_for("session", "question", round_index, "supervised", payload)
    operation_root = tmp_path / operation["operation_id"]
    raw_path = operation_root / "execution/private/native-output.json"
    raw_path.parent.mkdir(parents=True)
    request_sha = blocks.digest(request)
    raw = f"<think>Contraste visual.</think><question>{question}</question>"
    raw_path.write_text(json.dumps({"raw_output": raw, "request_sha256": request_sha}))
    expected = {"input": {"request": request, "request_sha256": request_sha}}
    (operation_root / "pending.json").write_text(json.dumps({"expected": expected}))
    native = {"status": "SUCCEEDED", "operation_sha256": blocks.digest(expected), "result": {
        "private_output_sha256": sha256(raw_path.read_bytes()).hexdigest(),
        "request_sha256": request_sha, "raw_output_sha256": blocks.text_digest(raw),
    }}
    record = {"operation": operation, "terminal": {"status": "SUCCEEDED", "released": True,
              "telemetry": {"supervisor_terminal": native}}}
    session = {"workers": [record], "checkpoint_import": {"question_review": QUESTION_REVIEW}, "turns": turns}
    store = SimpleNamespace(workers=SimpleNamespace(root=tmp_path))
    literals = flexible.split_interrogatives(question)
    projected = {"main_question": literals[0], "clarifications": literals[1:]}

    with pytest.raises(StagePending) as pause:
        CheckpointSessions.review_question(store, session, payload, projected)
    assert pause.value.status == "awaiting_question_review"
    scope = json.loads((operation_root / "question-review.request.json").read_bytes())
    assert (scope["description_initial"], scope["description_accumulated"], scope["previous_turns"]) == (
        ORIGINAL, ACCUMULATED, turns,
    )
    assert scope["projection"]["public_question"] == question
    passed = all(verdict for _, verdict, _ in details)
    verdicts = [{"question": literal, "requested_detail": detail, "nonredundant": verdict, "basis": basis}
                for literal, (detail, verdict, basis) in zip(literals, details, strict=True)]
    receipt = {"round_sha256": scope["round_sha256"], "review_request_sha256": blocks.digest(scope),
               "reviewer": "fixture", "ground_truth_used": False, "interrogatives": verdicts,
               "checks": dict(same_visual_referent=True, nonredundant=passed, grounded_options_or_neutral=True,
                              discriminative=True, human_answerable=True)}
    pause.value.ready_file.write_text(json.dumps(receipt))
    if passed:
        CheckpointSessions.review_question(store, session, payload, projected)
        assert record["question_review"]["status"] == "ACCEPTED"
    else:
        with pytest.raises(StageStopped) as stopped:
            CheckpointSessions.review_question(store, session, payload, projected)
        assert stopped.value.code == "INVALID_QUESTION"
        assert record["question_review"]["status"] == "REJECTED"
    assert record["terminal"]["telemetry"]["supervisor_terminal"]["status"] == "SUCCEEDED"

    if len(verdicts) > 1:
        receipt["interrogatives"] = verdicts[:1]
        pause.value.ready_file.write_text(json.dumps(receipt))
        with pytest.raises(ValueError, match="por separado"):
            CheckpointSessions.review_question(store, session, payload, projected)
