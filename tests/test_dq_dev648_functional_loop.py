import hashlib

from backend.atlas_api.dialogue_visual_postprocessor import DialogueVisualPostprocessor
from src.tfg_phase0.dialogue_freetext_v1 import FreeTextDialogueExecutor
from src.tfg_phase0.question_policy import QuestionPolicyDecision


def ranking(offset=0):
    return {"gallery_id": "madrid-50m", "gallery_count": 253, "requested_k": 253, "effective_k": 253, "ranking_method": "exhaustive_cosine", "tie_break": "candidate_id_ascending", "visual_dataset_id": "visual", "embedding_dataset_id": "embedding", "results": [{"rank": index, "candidate_id": f"c{index:03d}", "latitude": 40 + index / 10000, "longitude": -3.0, "cosine_similarity": 1 - index / 1000 - offset / 10000} for index in range(1, 254)]}


class Qwen:
    def __init__(self): self.calls = []
    def transform(self, *, stage, transcript, prompt):
        self.calls.append((stage, transcript)); text = f"cartographic {stage}"
        return {"text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest()}


class Retriever:
    def __init__(self): self.calls = []
    def retrieve(self, *, stage, query_id, text):
        self.calls.append((stage, text)); return ranking(len(self.calls))


class Policy:
    identity = {"policy_id": "v9b-functional-fixture", "real_model_inference": False}
    def __init__(self, actions=("ASK", "STOP")): self.actions = list(actions); self.calls = []
    def decide(self, **kwargs):
        self.calls.append(kwargs); action = self.actions.pop(0)
        if action == "STOP": return QuestionPolicyDecision(action="STOP", policy_id=self.identity["policy_id"], reason="NO_SAFE_DISCRIMINATIVE_FEATURE", question_origin="vlm_model_abstention", lineage={"stage": kwargs["stage"]})
        question = "¿La fachada principal tiene arcos o balcones rectangulares? Ambas, ninguna o no puedo comprobarlo"
        evidence = ({"candidate_ref": "C1", "image_ref": "I1", "feature": "arcos", "group": "A"}, {"candidate_ref": "C2", "image_ref": "I2", "feature": "balcones rectangulares", "group": "B"})
        return QuestionPolicyDecision(action="ASK", policy_id=self.identity["policy_id"], question=question, question_origin="qwen3_vl_visual_v9b", question_type="free_text_visual_contrast", evidence=evidence, lineage={"stage": kwargs["stage"], "stable_feature": {"kind": "FACADE_FORM"}, "candidate_groups": {"A": ["C1"], "B": ["C2"]}})


class FinalVisual:
    def __init__(self, fail=False): self.calls = []; self.fail = fail
    def apply(self, *, stage, query_text, retrieval):
        self.calls.append((stage, query_text, len(retrieval["results"])))
        if self.fail: raise RuntimeError("fixture visual failure")
        baseline = retrieval["results"][:10]; final = [dict(row) for row in baseline]
        final[0], final[1] = final[1], final[0]
        for index, row in enumerate(final, 1): row["rank"] = index
        return {"status": "applied", "source": "fixture", "request_id": "fixture", "reason": None, "model": {"id": "fixture"}, "policy_id": "fixture-topn", "baseline_results": baseline, "final_results": final, "evidence": [{"candidate_id": final[0]["candidate_id"], "reason": "fixture_only"}]}


def test_e0_human_answer_e1_stop_and_final_visual_are_connected():
    qwen, retriever, policy, visual = Qwen(), Retriever(), Policy(), FinalVisual()
    core = FreeTextDialogueExecutor(qwen=qwen, retriever=retriever, question_policy=policy, final_ranking_postprocessor=visual)
    state = core.start(query_id="NDEV-FIXTURE", description="Veo una calle entre edificios.")
    assert state["status"] == "awaiting_answer" and "Ambas, ninguna" in state["turns"][0]["question"]["literal"]
    answer = "Veo balcones rectangulares; no distingo arcos."
    state = core.answer(state=state, answer_literal=answer)
    assert state["status"] == "completed" and state["final_stage"] == "E1"
    assert [row[0] for row in qwen.calls] == ["E0", "E1"] == [row[0] for row in retriever.calls]
    assert qwen.calls[-1][1].endswith(answer)
    stage = state["stages"][-1]; envelope = stage["visual_postprocessing"]
    assert len(stage["ranking"]["results"]) == 253 and stage["ranking"]["results"][0]["candidate_id"] == "c001"
    assert envelope["status"] == "applied" and envelope["final_results"][0]["candidate_id"] == "c002"
    assert visual.calls == [("E1", "cartographic E1", 253)]


def test_human_stop_does_not_run_qwen_or_ct2l_and_visual_falls_back_exactly():
    qwen, retriever, policy, visual = Qwen(), Retriever(), Policy(("ASK",)), FinalVisual(fail=True)
    core = FreeTextDialogueExecutor(qwen=qwen, retriever=retriever, question_policy=policy, final_ranking_postprocessor=visual)
    state = core.start(query_id="NDEV-FIXTURE", description="Descripción")
    state = core.answer(state=state, answer_literal="Quiero terminar el diálogo.")
    assert state["status"] == "completed" and state["stop_reason"] == "human_requested_stop" and state["final_stage"] == "E0"
    assert len(qwen.calls) == len(retriever.calls) == 1
    envelope = state["stages"][0]["visual_postprocessing"]
    assert envelope["status"] == "fallback_baseline"
    assert envelope["baseline_results"] == envelope["final_results"] == state["stages"][0]["ranking"]["results"][:10]


class ExistingVisualPostprocessor:
    reserve_k = 50
    def __init__(self): self.received = None
    def apply(self, **kwargs):
        self.received = kwargs; baseline = kwargs["retrieval"]["results"][:10]
        return {"status": "fallback_baseline", "source": "precomputed", "request_id": "id", "reason": "fixture", "model": None, "policy_id": None, "baseline_results": baseline, "final_results": baseline, "evidence": []}


def test_existing_topn_postprocessor_receives_slice_and_full_ct2l_is_preserved():
    visual = ExistingVisualPostprocessor(); adapter = DialogueVisualPostprocessor(visual)
    result = adapter.apply(stage="E2", query_text="text", retrieval=ranking())
    assert len(visual.received["retrieval"]["results"]) == 50
    assert result["ct2l_full_reserve_count"] == 253 and result["visual_reserve_count"] == 50
    assert result["ct2l_ranking_preserved"] is True and result["stage"] == "E2"
