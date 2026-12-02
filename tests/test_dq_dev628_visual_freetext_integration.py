import hashlib
import json
from pathlib import Path

import pytest

from backend.atlas_api.freetext_sessions import FreeTextSessionService
from backend.atlas_api.dialogue_freetext_executor import FreeTextRuntimeExecutor, RuntimeQuestionPort
from src.tfg_phase0.dialogue_freetext_v1 import FreeTextDialogueExecutor
from src.tfg_phase0.question_policy import QuestionPolicyDecision, VisualV8QuestionPolicyAdapter, canonical, normalize_visual_v10_result

ROOT = Path(__file__).resolve().parents[1]


def ranking(offset=0):
    return {"gallery_id": "madrid-50m", "gallery_count": 253, "requested_k": 253, "effective_k": 253, "ranking_method": "exhaustive_cosine", "tie_break": "candidate_id_ascending", "results": [{"rank": index, "candidate_id": f"c{index:03d}", "latitude": 40 + index / 10000, "longitude": -3, "cosine_similarity": 1 - index / 1000 - offset / 10000} for index in range(1, 254)]}


class FakeQwen:
    def __init__(self):
        self.calls = []

    def transform(self, *, stage, transcript, prompt):
        self.calls.append({"stage": stage, "transcript": transcript, "prompt": prompt})
        text = f"English cartographic {stage}"
        return {"text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest(), "raw_output": text, "duration_ms": 1, "real_model_inference": False}


class FakeRetriever:
    def __init__(self):
        self.calls = []

    def retrieve(self, *, stage, query_id, text):
        self.calls.append({"stage": stage, "query_id": query_id, "text": text})
        return ranking(len(self.calls))


class FakeVisualInvoker:
    def __init__(self, actions=None):
        self.actions = list(actions or ("ASK", "ASK", "ASK"))
        self.requests = []

    def __call__(self, request):
        self.requests.append(request)
        action = self.actions.pop(0)
        stage = request["stage"]
        if action == "ASK":
            question = f"¿Rasgo visual generado literalmente para {stage}?"
            return {"action": "ASK", "question": question, "question_origin": "qwen3_vl_visual", "question_type": "visual_contrast", "evidence": [{"candidate_ref": "C1", "image_ref": "I1", "image_sha256": "a" * 64}, {"candidate_ref": "C2", "image_ref": "I2", "image_sha256": "b" * 64}], "raw": {"raw_output": json.dumps({"action": "ASK", "question": question})}, "telemetry": {"generated_tokens": 17, "latency_ms": 2}, "lineage": {"worker": "fake-v10", "worker_sha256": "c" * 64}}
        if action in {"STOP", "ABSTAIN"}:
            return {"action": action, "reason": "NO_SAFE_DISCRIMINATIVE_FEATURE" if action == "STOP" else "GROUNDING_UNVERIFIABLE", "question_origin": "vlm_model_abstention", "raw": {"action": action}, "telemetry": {"generated_tokens": 3}}
        return {"action": "ERROR", "question_origin": "technical_failure", "error": {"error_type": "FakeWorkerError", "message": "worker failed"}, "telemetry": {"generated_tokens": 0}}


def context_builder(**kwargs):
    return {"contract_version": "fixture-visual-context-v8", "stage": kwargs["stage"], "description_sha256": hashlib.sha256(kwargs["original_description"].encode()).hexdigest(), "history_count": len(kwargs["literal_history"]), "ranking_sha256": hashlib.sha256(canonical(kwargs["ranking"])).hexdigest(), "remaining_questions": kwargs["remaining_questions"], "evidence_manifest_sha256": "d" * 64}


def executor(actions=None):
    qwen, retriever, invoke = FakeQwen(), FakeRetriever(), FakeVisualInvoker(actions)
    policy = VisualV8QuestionPolicyAdapter(identity={"policy_id": "dialoguevpr_visual_v8", "policy_sha256": "e" * 64, "worker_id": "worker_v10", "worker_sha256": "f" * 64}, context_builder=context_builder, invoke=invoke)
    return FreeTextDialogueExecutor(qwen=qwen, retriever=retriever, question_policy=policy), qwen, retriever, invoke


def test_visual_policy_runs_e0_e3_with_three_free_answers():
    core, qwen, retriever, visual = executor()
    original = "Descripción original completa con dudas y negaciones."
    state = core.start(query_id="X-V8", description=original)
    answers = ("No puedo comprobarlo; quizá esté oculto.", "No, no veo eso, pero hay una rampa.", "Me corrijo: la señal está a mi derecha.")
    for answer in answers:
        state = core.answer(state=state, answer_literal=answer)
    assert state["status"] == "completed" and state["final_stage"] == "E3"
    assert [row["stage"] for row in state["stages"]] == ["E0", "E1", "E2", "E3"]
    assert [row["stage"] for row in state["question_policy_decisions"]] == ["E0", "E1", "E2"]
    assert len(qwen.calls) == len(retriever.calls) == 4 and len(visual.requests) == 3
    assert state["description"]["literal"] == original
    assert [turn["answer"]["literal"] for turn in state["turns"]] == list(answers)
    assert qwen.calls[-1]["transcript"].endswith(answers[-1])
    assert visual.requests[2]["literal_history"][1]["answer"]["literal"] == answers[1]
    assert visual.requests[2]["ranking"]["results"][0]["cosine_similarity"] == ranking(3)["results"][0]["cosine_similarity"]


def test_visual_questions_are_not_rewritten_or_templated():
    core, _, _, visual = executor(("ASK",))
    state = core.start(query_id="X-V8", description="Descripción")
    generated = json.loads(state["question_policy_decisions"][0]["raw"]["raw_output"])["question"]
    assert state["turns"][0]["question"]["literal"] == generated
    assert state["turns"][0]["question"]["origin"] == "qwen3_vl_visual"
    assert state["turns"][0]["question"]["evidence"] == [{"candidate_ref": "C1", "image_ref": "I1", "image_sha256": "a" * 64}, {"candidate_ref": "C2", "image_ref": "I2", "image_sha256": "b" * 64}]
    assert "Sin asumir que sea visible" not in generated


@pytest.mark.parametrize("action,reason", [("STOP", "question_policy_stop:NO_SAFE_DISCRIMINATIVE_FEATURE"), ("ABSTAIN", "question_policy_abstain:GROUNDING_UNVERIFIABLE")])
def test_stop_and_abstain_finish_without_human_answer(action, reason):
    core, qwen, retriever, visual = executor((action,))
    state = core.start(query_id="X-V8", description="Descripción")
    assert state["status"] == "completed" and state["stop_reason"] == reason and state["final_stage"] == "E0"
    assert state["turns"] == [] and len(qwen.calls) == len(retriever.calls) == len(visual.requests) == 1


def test_technical_error_is_not_abstention():
    core, _, _, _ = executor(("ERROR",))
    state = core.start(query_id="X-V8", description="Descripción")
    assert state["status"] == "failed" and state["stop_reason"] == "question_policy_technical_error"
    assert state["failure"]["error_type"] == "FakeWorkerError" and state["turns"] == []
    assert state["question_policy_decisions"][0]["action"] == "ERROR"


def test_stop_after_answer_occurs_after_updated_qwen_and_ct2l():
    core, qwen, retriever, visual = executor(("ASK", "STOP"))
    state = core.start(query_id="X-V8", description="Descripción")
    state = core.answer(state=state, answer_literal="No lo sé, pero veo dos señales.")
    assert state["status"] == "completed" and state["final_stage"] == "E1"
    assert [row["stage"] for row in state["stages"]] == ["E0", "E1"]
    assert [row["stage"] for row in state["question_policy_decisions"]] == ["E0", "E1"]
    assert len(qwen.calls) == len(retriever.calls) == len(visual.requests) == 2
    assert len(state["turns"]) == 1 and state["turns"][0]["answer"]["literal"] == "No lo sé, pero veo dos señales."


def test_round_persistence_contains_raw_evidence_telemetry_and_lineage(tmp_path):
    core, _, _, _ = executor(("ASK",))
    state = core.start(query_id="X-V8", description="Descripción literal")
    decision = state["question_policy_decisions"][0]
    assert decision["raw"] and decision["telemetry"]["generated_tokens"] == 17
    assert decision["evidence"][0]["image_sha256"] == "a" * 64
    assert decision["lineage"]["worker_sha256"] == "c" * 64
    assert decision["ranking_sha256"] == state["stages"][0]["ranking_sha256"]
    path = tmp_path / "state.json"
    path.write_bytes(canonical(state) + b"\n")
    recovered = json.loads(path.read_text())
    assert recovered == state
    assert recovered["stages"][0]["transcript"].startswith("[DESCRIPCIÓN ORIGINAL]\nDescripción literal")
    assert len(recovered["stages"][0]["ranking"]["results"]) == 253


class FakeDQPolicy:
    identity = {"policy_id": "dq_pilot_adapted_future_fixture", "native_stop": False}

    def decide(self, **kwargs):
        return QuestionPolicyDecision(action="ABSTAIN", policy_id=self.identity["policy_id"], reason="NO_NATIVE_STOP_ADAPTER_DECISION", question_origin="dq_pilot_adapted", lineage={"stage": kwargs["stage"]})


def test_common_port_accepts_future_dq_pilot_shape():
    qwen, retriever = FakeQwen(), FakeRetriever()
    state = FreeTextDialogueExecutor(qwen=qwen, retriever=retriever, question_policy=FakeDQPolicy()).start(query_id="X-DQ", description="Descripción")
    assert state["status"] == "completed"
    assert state["question_policy_identity"]["policy_id"] == "dq_pilot_adapted_future_fixture"
    assert state["question_policy_decisions"][0]["action"] == "ABSTAIN"


def test_real_worker_v10_projection_preserves_question_and_evidence():
    question = "¿Hay una rampa descendente con dos señales circulares? Si no lo sabes o no puedes comprobarlo, indícalo."
    evidence = [{"candidate_ref": "C1", "image_ref": "I1", "osm_refs": ["O1"]}, {"candidate_ref": "C2", "image_ref": "I2", "osm_refs": []}]
    projected = normalize_visual_v10_result({"decision": {"status": "ask", "question": question, "question_origin": "qwen3_vl_visual", "question_type": None, "decision_id": "visual-id", "selected_evidence": evidence}, "raw": {"raw_output": "literal"}, "telemetry": {"generated_tokens": 20}, "response_sha256": "a" * 64})
    assert projected["action"] == "ASK" and projected["question"] == question
    assert projected["evidence"] == evidence and projected["lineage"]["decision_id"] == "visual-id"


@pytest.mark.parametrize("kind", ["stop", "abstain"])
def test_real_worker_v10_abstention_projection(kind):
    projected = normalize_visual_v10_result({"decision": {"status": "abstained", "abstention_kind": kind, "abstention_reason": "NO_SAFE_DISCRIMINATIVE_FEATURE", "question_origin": "vlm_model_abstention"}})
    assert projected["action"] == kind.upper() and projected["question_origin"] == "vlm_model_abstention"


def test_real_worker_v10_failure_projection_is_error():
    projected = normalize_visual_v10_result({"status": "failed", "failure": {"error_type": "RuntimeError", "failure_stage": "model_load"}})
    assert projected["action"] == "ERROR" and projected["error"]["failure_stage"] == "model_load"


class ServiceExecutor:
    identity = {"executor_sha256": "e" * 64, "worker_sha256": "w" * 64, "answer_parser_sha256": "p" * 64, "text_transform_sha256": "t" * 64, "freetext_executor_sha256": "r" * 64, "freetext_core_sha256": "c" * 64, "freetext_worker_sha256": "q" * 64, "freetext_policy_sha256": "f" * 64}

    def __init__(self):
        self.core, _, _, _ = executor()

    def start(self, *, query_id, description, session_root):
        return self.core.start(query_id=query_id, description=description)

    def answer(self, *, state, answer, answer_kind, session_root):
        assert answer_kind == "free_text"
        return self.core.answer(state=state, answer_literal=answer)


def test_visual_state_persists_and_recovers_through_session_service(tmp_path):
    auth, images, sessions = tmp_path / "auth", tmp_path / "images", tmp_path / "sessions"
    auth.mkdir(); images.mkdir()
    description = "Descripción visual original."
    query_id = "X-DIALOGUE-VISUAL-V8-01"
    (images / "proxy.jpg").write_bytes(b"proxy")
    plan = auth / "plan.json"
    plan.write_text(json.dumps({"experimental_query_id": query_id, "description_es": description}))
    document = {"contract_version": "atlas-dialogue-freetext-authorization-v1", "authorization_id": "auth-visual-v8", "status": "OPERATOR_AUTHORIZED", "approved": True, "experimental_query_id": query_id, "source_query_id": "H28", "description_sha256": hashlib.sha256(description.encode()).hexdigest(), "reference_image_filename": "proxy.jpg", "reference_image_sha256": hashlib.sha256(b"proxy").hexdigest(), "plan_file": "plan.json", "plan_sha256": hashlib.sha256(plan.read_bytes()).hexdigest(), "policy_id": "dialogue-vpr-freetext-v1", "maximum_questions": 3, "maximum_qwen_loads": 4, "maximum_qwen_calls": 4, "maximum_ct2l_loads": 4, "maximum_ct2l_calls": 4, "automatic_retries": 0, "memory_policy": "stable-swap-v2", "network_permitted": False, "ground_truth_permitted": False, "references_permitted": False, "vlm_permitted": False, "h38_h61_permitted": False, "semantic_parser_permitted": False, "literal_transcript_required": True, "full_e0_e3_required": True, "reusable_for_other_session": False, "core_sha256": "c" * 64, "runtime_executor_sha256": "r" * 64, "qwen_worker_sha256": "q" * 64, "policy_sha256": "f" * 64, "executor_sha256": "e" * 64, "worker_sha256": "w" * 64, "answer_parser_sha256": "p" * 64, "text_transform_sha256": "t" * 64}
    (auth / "authorization.json").write_text(json.dumps(document))
    runtime = ServiceExecutor()
    service = FreeTextSessionService(session_root=sessions, image_root=images, authorization_root=auth, authorization_file="authorization.json", executor=runtime, enabled=True)
    saved = service.start(query_id, description)
    recovered = service.load(saved["session_id"])
    decision = recovered["state"]["question_policy_decisions"][0]
    assert decision["raw"] and decision["telemetry"] and decision["lineage"] and decision["evidence"]
    assert recovered["state"]["description"]["literal"] == description
    assert len(recovered["state"]["stages"][0]["ranking"]["results"]) == 253


def test_exactly_one_question_interface_is_required():
    with pytest.raises(ValueError):
        FreeTextDialogueExecutor(qwen=FakeQwen(), retriever=FakeRetriever())
    with pytest.raises(ValueError):
        FreeTextDialogueExecutor(qwen=FakeQwen(), retriever=FakeRetriever(), questions=object(), question_policy=FakeDQPolicy())


def test_runtime_defaults_to_legacy_and_supports_disabled_policy_factory():
    source = Path(FreeTextRuntimeExecutor.__module__.replace(".", "/") + ".py")
    if not source.is_file():
        source = ROOT / "backend/atlas_api/dialogue_freetext_executor.py"
    text = source.read_text()
    assert "question_policy_factory=None" in text
    assert "questions=RuntimeQuestionPort(self)" in text
    assert "question_policy=self._question_policy_factory(self,root)" in text
    assert "self._question_policy_factory is None" in text
