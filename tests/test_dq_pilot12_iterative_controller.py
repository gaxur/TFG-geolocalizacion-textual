import hashlib
import json
from pathlib import Path

from research.dq_pilot_iterative_controller_v1 import (
    IterativeDialogueController,
    IterativeRunStore,
    accumulated_description,
    digest,
)


def ranking(round_index):
    offset = round_index * 10
    return {
        "contract_version": "fixture-ranking-v1",
        "round_index": round_index,
        "results": [
            {
                "rank": rank,
                "candidate_id": f"round-{round_index}-candidate-{rank + offset:03d}",
                "cosine_similarity": 1.0 - rank / 1000 - round_index / 10000,
            }
            for rank in range(1, 254)
        ],
        "ground_truth_used": False,
    }


class Interpreter:
    def __init__(self): self.calls = []
    def interpret(self, *, round_index, original_description, accumulated_description, dialogue_history):
        self.calls.append((round_index, accumulated_description, list(dialogue_history)))
        text = f"EN round {round_index}: {accumulated_description}"
        return {"contract_version": "fixture-interpretation-v1", "text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest(), "ground_truth_used": False}


class Retriever:
    def __init__(self): self.calls = []
    def retrieve(self, *, round_index, interpreted_text):
        self.calls.append((round_index, interpreted_text))
        return ranking(round_index)


class Panel:
    def __init__(self, insufficient_round=None, review_required=False): self.calls = []; self.insufficient_round = insufficient_round; self.review_required = review_required
    def build(self, *, round_index, ranking, reserve):
        ids = [row["candidate_id"] for row in reserve[:4]]
        self.calls.append((round_index, ids))
        return {
            "contract_version": "fixture-panel-v1",
            "status": "insufficient" if round_index == self.insufficient_round else "ready",
            "review_required": self.review_required,
            "round_index": round_index,
            "source_ranking_sha256": digest(ranking),
            "candidate_ids": ids,
            "candidates": [{"candidate_id": candidate_id, "candidate_ref": f"C{index}"} for index, candidate_id in enumerate(ids, 1)],
            "images": [{"candidate_ref": f"C{index}", "image_ref": f"I{index}", "sha256": str(index) * 64} for index in range(1, 5)],
            "ground_truth_used": False,
        }


class Questioner:
    identity = {"adapter_id": "fixture-questioner"}
    def __init__(self): self.calls = []
    def generate(self, *, session_id, query_id, round_index, panel, original_description, dialogue_history, operation_root):
        ids = list(panel["candidate_ids"])
        self.calls.append((round_index, ids, list(dialogue_history)))
        question=f"What distinguishes the facade in round {round_index}?"
        return {"contract_version": "fixture-dq-v1", "status": "generated", "question": question, "raw_output_sha256": hashlib.sha256(question.encode()).hexdigest(), "private_output_retained": True, "private_output_sha256": str(round_index + 1) * 64, "reasoning_public": False, "host_validation": {"format": True, "text_safety": True, "exact_redundancy": True}, "panel_candidate_ids": ids, "panel_sha256": digest(panel), "source_ranking_sha256": panel["source_ranking_sha256"], "ground_truth_used": False}


class Validator:
    identity = {"adapter_id": "fixture-validator"}
    def __init__(self, invalid_round=None): self.calls = []; self.invalid_round = invalid_round
    def validate(self, *, session_id, query_id, round_index, panel, generation, accumulated_description, dialogue_history):
        self.calls.append((round_index, generation["question"], accumulated_description))
        status = "pending_review" if self.invalid_round == "pending" else "invalid" if round_index == self.invalid_round else "valid"
        return {"contract_version": "fixture-validation-v1", "status": status, "question": generation["question"], "generation_sha256": digest(generation), "panel_sha256": digest(panel), "automatic_approval": False}


class Translator:
    identity = {"translator_id": "fixture-light-translator", "version": "1.0", "artifact_manifest_sha256": "f" * 64, "runtime": "cpu-fixture", "local": True, "real_model": False, "cpu_fixture_auto_review": True}
    def __init__(self): self.calls = []
    def translate(self, *, round_index, question):
        self.calls.append((round_index, question))
        translated=f"¿Qué distingue la fachada en la ronda {round_index}?"
        return {"schema_version": "1.0", "contract_version": "dq-pilot-translation-result-v1", "status": "translated_pending_human_review", "round_index": round_index, "source_language": "en", "target_language": "es", "source_question": question, "source_question_sha256": hashlib.sha256(question.encode()).hexdigest(), "translated_question": translated, "translated_question_sha256": hashlib.sha256(translated.encode()).hexdigest(), "translator": dict(self.identity), "semantic_repair_performed": False, "automatic_retries": 0, "fallback_used": False, "network_used": False, "validation": {"structural": "passed", "semantic": "pending_human_review", "source_question_preserved": True, "human_review_required": True}}


def prepare(tmp_path, *, invalid_round=None, insufficient_round=None, panel_review_required=False, translation_auto_review=True):
    ports = Interpreter(), Retriever(), Panel(insufficient_round, panel_review_required), Questioner(), Validator(invalid_round), Translator()
    ports[5].identity = {**ports[5].identity, "cpu_fixture_auto_review": translation_auto_review}
    controller = IterativeDialogueController(interpreter=ports[0], retriever=ports[1], panel=ports[2], questioner=ports[3], validator=ports[4], translator=ports[5], top_n=20)
    store = IterativeRunStore.prepare(tmp_path / "run", session_id="fixture-session", query_id="FIXTURE", original_description="Descripción original inmutable.", top_n=20, identities={"interpreter": "fixture", "ct2l": "fixture", "dq_pilot": "fixture", "translator": ports[5].identity})
    return controller, store, ports


def test_every_answer_triggers_new_llm_ct2l_and_dynamic_candidates(tmp_path):
    controller, store, ports = prepare(tmp_path)
    state = controller.start(store)
    assert state["controller_state"] == "AWAITING_USER"
    state = controller.answer(store, answer_literal="Respuesta literal uno.")
    state = controller.answer(store, answer_literal="Respuesta literal dos.")
    state = controller.answer(store, answer_literal="Respuesta literal tres.")
    assert state["controller_state"] == "COMPLETED"
    assert [row[0] for row in ports[0].calls] == [0, 1, 2, 3]
    assert [row[0] for row in ports[1].calls] == [0, 1, 2, 3]
    assert [row[0] for row in ports[2].calls] == [0, 1, 2]
    assert [row[0] for row in ports[3].calls] == [0, 1, 2]
    assert len({tuple(row[1]) for row in ports[2].calls}) == 3
    assert [row[1] for row in ports[3].calls] == [row[1] for row in ports[2].calls]


def test_questions_are_spanish_and_original_plus_literal_answers_accumulate(tmp_path):
    controller, store, ports = prepare(tmp_path)
    controller.start(store)
    state = controller.answer(store, answer_literal="Veo una torre literal.")
    assert state["turns"][0]["question_original"].startswith("What distinguishes")
    assert state["turns"][0]["question_es"].startswith("¿")
    assert state["pending_question"]["question_es"] == "¿Qué distingue la fachada en la ronda 1?"
    assert state["original_description"] == "Descripción original inmutable."
    assert state["accumulated_description"] == "Descripción original inmutable.\nRespuesta 1: Veo una torre literal."
    assert ports[0].calls[1][1] == state["accumulated_description"]
    assert "What distinguishes" not in state["accumulated_description"]


def test_third_answer_runs_final_retrieval_but_never_fourth_question(tmp_path):
    controller, store, ports = prepare(tmp_path)
    controller.start(store)
    controller.answer(store, answer_literal="A1")
    controller.answer(store, answer_literal="A2")
    state = controller.answer(store, answer_literal="A3")
    assert state["questions_asked"] == 3
    assert state["round_index"] == 3 and state["stop_reason"] == "max_questions_reached_after_final_retrieval"
    assert len(ports[0].calls) == len(ports[1].calls) == 4
    assert len(ports[2].calls) == len(ports[3].calls) == len(ports[5].calls) == 3
    assert (store.root / "rounds/round-3/ct2l-ranking.json").is_file()
    assert not (store.root / "rounds/round-3/mapillary-panel.json").exists()


def test_all_intermediate_rankings_reserves_and_scores_are_preserved(tmp_path):
    controller, store, _ = prepare(tmp_path)
    controller.start(store)
    controller.answer(store, answer_literal="A1")
    controller.answer(store, answer_literal="A2")
    state = controller.answer(store, answer_literal="A3")
    assert [row["round_index"] for row in state["rounds"]] == [0, 1, 2, 3]
    for round_index in range(4):
        ranking_path = store.root / f"rounds/round-{round_index}/ct2l-ranking.json"
        reserve_path = store.root / f"rounds/round-{round_index}/top-n-reserve.json"
        ranking_doc = json.loads(ranking_path.read_text())
        reserve_doc = json.loads(reserve_path.read_text())
        assert len(ranking_doc["results"]) == 253 and len(reserve_doc["results"]) == 20
        assert reserve_doc["source_ranking_sha256"] == digest(ranking_doc)
        assert "cosine_similarity" in ranking_doc["results"][0]


def test_early_invalid_question_stops_after_updated_retrieval(tmp_path):
    controller, store, ports = prepare(tmp_path, invalid_round=1)
    controller.start(store)
    state = controller.answer(store, answer_literal="Respuesta real.")
    assert state["controller_state"] == "COMPLETED" and state["stop_reason"] == "question_invalid_or_abstained"
    assert [row[0] for row in ports[0].calls] == [0, 1]
    assert [row[0] for row in ports[1].calls] == [0, 1]
    assert len(ports[5].calls) == 1
    assert state["rounds"][-1]["ranking_ref"].endswith("round-1/ct2l-ranking.json")


def test_user_stop_still_runs_llm_and_ct2l_then_uses_updated_final_ranking(tmp_path):
    controller, store, ports = prepare(tmp_path)
    controller.start(store)
    state = controller.answer(store, answer_literal="Quiero terminar.", user_requests_stop=True)
    assert state["controller_state"] == "COMPLETED"
    assert state["stop_reason"] == "human_requested_stop_after_updated_retrieval"
    assert [row[0] for row in ports[0].calls] == [0, 1]
    assert [row[0] for row in ports[1].calls] == [0, 1]
    assert [row[0] for row in ports[2].calls] == [0]
    assert state["rounds"][-1]["round_index"] == 1


def test_insufficient_new_panel_stops_without_reusing_previous_panel(tmp_path):
    controller, store, ports = prepare(tmp_path, insufficient_round=1)
    controller.start(store)
    state = controller.answer(store, answer_literal="A1")
    assert state["controller_state"] == "COMPLETED" and state["stop_reason"] == "insufficient_visual_evidence"
    assert [row[0] for row in ports[2].calls] == [0, 1]
    assert len(ports[3].calls) == 1
    assert ports[2].calls[0][1] != ports[2].calls[1][1]


def test_resume_reuses_completed_round_artifacts_without_repeating_calls(tmp_path):
    controller, store, ports = prepare(tmp_path)
    controller.start(store)
    state = store.load_state()
    turn = state["turns"][-1]
    # Simula caída tras persistir respuesta y estado ACCUMULATE_ANSWER.
    store.transition(state, "ACCUMULATE_ANSWER")
    answer = {"schema_version": "1.0", "round_index": 1, "step": "human-answer", "contract_version": "dq-pilot12-human-answer-v1", "turn_index": 1, "literal": "Respuesta durable.", "literal_sha256": hashlib.sha256(b"Respuesta durable.").hexdigest(), "human_attested": True, "synthetic": False, "user_requests_stop": False}
    from research.dq_pilot_iterative_controller_v1 import atomic_json
    atomic_json(store.root / "rounds/round-1/human-answer.json", answer)
    before = tuple(len(port.calls) for port in ports)
    resumed = controller.resume(store)
    assert resumed["controller_state"] == "AWAITING_USER" and resumed["round_index"] == 1
    after = tuple(len(port.calls) for port in ports)
    assert after[0] == before[0] + 1 and after[1] == before[1] + 1
    controller.resume(store)
    assert tuple(len(port.calls) for port in ports) == after


def test_resume_from_existing_llm_and_ranking_artifacts_does_not_repeat_them(tmp_path):
    controller, store, ports = prepare(tmp_path)
    controller.start(store)
    state = store.load_state();turn = state["turns"][-1]
    turn["answer"] = {"literal": "A1", "sha256": hashlib.sha256(b"A1").hexdigest(), "human_attested": True, "synthetic": False, "user_requests_stop": False}
    state["pending_question"] = None;state["round_index"] = 1;state["accumulated_description"] = accumulated_description(state["original_description"], state["turns"]);store.transition(state, "LLM_INTERPRETATION")
    interpretation = ports[0].interpret(round_index=1, original_description=state["original_description"], accumulated_description=state["accumulated_description"], dialogue_history=[])
    from research.dq_pilot_iterative_controller_v1 import atomic_json
    atomic_json(store.root / "rounds/round-1/llm-interpretation.json", {**interpretation, "schema_version": "1.0", "round_index": 1, "step": "llm-interpretation"})
    rank = ports[1].retrieve(round_index=1, interpreted_text=interpretation["text"])
    atomic_json(store.root / "rounds/round-1/ct2l-ranking.json", {**rank, "schema_version": "1.0", "round_index": 1, "step": "ct2l-ranking"})
    calls_before = (len(ports[0].calls), len(ports[1].calls))
    controller.resume(store)
    assert (len(ports[0].calls), len(ports[1].calls)) == calls_before


def test_no_ground_truth_and_no_synthetic_answers_in_inference_artifacts(tmp_path):
    controller, store, _ = prepare(tmp_path)
    controller.start(store)
    state = controller.answer(store, answer_literal="Respuesta humana real.")
    configuration = json.loads((store.root / "configuration.json").read_text())
    assert configuration["ground_truth_permitted"] is False
    assert configuration["synthetic_answers_permitted"] is False
    assert all(turn["answer"] is None or turn["answer"]["synthetic"] is False for turn in state["turns"])
    for path in store.root.glob("rounds/**/*.json"):
        text = path.read_text().casefold()
        assert '"ground_truth_used":true' not in text


def test_pending_review_pauses_before_translation_and_approved_review_resumes(tmp_path):
    controller, store, ports = prepare(tmp_path, invalid_round="pending")
    state = controller.start(store)
    assert state["controller_state"] == "AWAITING_QUESTION_REVIEW"
    assert state["questions_asked"] == 0 and ports[5].calls == []
    generation = json.loads((store.root / "rounds/round-0/dq-generation.json").read_text())
    panel = json.loads((store.root / "rounds/round-0/mapillary-panel.json").read_text())
    review = {"generation_sha256": digest(generation), "panel_sha256": digest(panel), "ground_truth_used": False, "reviewer": "human", "decision": "approve"}
    state = controller.apply_question_review(store, approved=True, review=review)
    assert state["controller_state"] == "AWAITING_USER" and state["questions_asked"] == 1
    assert len(ports[5].calls) == 1
    assert (store.root / "rounds/round-0/question-review.json").is_file()
    assert (store.root / "rounds/round-0/question-validation-approved.json").is_file()


def test_rejected_review_stops_without_translation_or_user_question(tmp_path):
    controller, store, ports = prepare(tmp_path, invalid_round="pending")
    controller.start(store)
    generation = json.loads((store.root / "rounds/round-0/dq-generation.json").read_text())
    panel = json.loads((store.root / "rounds/round-0/mapillary-panel.json").read_text())
    state = controller.apply_question_review(store, approved=False, review={"generation_sha256": digest(generation), "panel_sha256": digest(panel), "ground_truth_used": False, "reviewer": "human", "decision": "reject"})
    assert state["controller_state"] == "COMPLETED"
    assert state["stop_reason"] == "question_rejected_by_independent_review"
    assert state["questions_asked"] == 0 and ports[5].calls == []


def test_real_panel_review_gate_precedes_dq_generation(tmp_path):
    controller, store, ports = prepare(tmp_path, panel_review_required=True)
    state = controller.start(store)
    assert state["controller_state"] == "AWAITING_PANEL_REVIEW"
    assert ports[3].calls == [] and ports[5].calls == []
    panel = json.loads((store.root / "rounds/round-0/mapillary-panel.json").read_text())
    ranking_doc = json.loads((store.root / "rounds/round-0/ct2l-ranking.json").read_text())
    state = controller.apply_panel_review(store, approved=True, review={"panel_sha256": digest(panel), "source_ranking_sha256": digest(ranking_doc), "ground_truth_used": False, "reviewer": "human", "decision": "approve"})
    assert state["controller_state"] == "AWAITING_USER"
    assert len(ports[3].calls) == len(ports[5].calls) == 1
    assert (store.root / "rounds/round-0/panel-review.json").is_file()
    assert (store.root / "rounds/round-0/mapillary-panel-approved.json").is_file()


def test_rejected_panel_stops_before_dq_generation(tmp_path):
    controller, store, ports = prepare(tmp_path, panel_review_required=True)
    controller.start(store)
    panel = json.loads((store.root / "rounds/round-0/mapillary-panel.json").read_text())
    ranking_doc = json.loads((store.root / "rounds/round-0/ct2l-ranking.json").read_text())
    state = controller.apply_panel_review(store, approved=False, review={"panel_sha256": digest(panel), "source_ranking_sha256": digest(ranking_doc), "ground_truth_used": False, "reviewer": "human", "decision": "reject"})
    assert state["controller_state"] == "COMPLETED"
    assert state["stop_reason"] == "panel_rejected_by_independent_review"
    assert ports[3].calls == [] and ports[5].calls == []


def test_translation_pending_requires_hash_bound_human_review(tmp_path):
    controller, store, _ = prepare(tmp_path, translation_auto_review=False)
    state = controller.start(store)
    assert state["controller_state"] == "AWAITING_TRANSLATION_REVIEW"
    assert state["questions_asked"] == 0 and state["pending_question"] is None
    translation = json.loads((store.root / "rounds/round-0/spanish-translation.json").read_text())
    checks = {key: True for key in ("polarity_preserved", "alternatives_preserved", "spatial_relations_preserved", "proper_names_preserved", "uncertainty_preserved", "discriminative_content_preserved", "no_added_information", "single_clear_question")}
    review = {"translation_sha256": digest(translation), "source_question_sha256": translation["source_question_sha256"], "translated_question_sha256": translation["translated_question_sha256"], "ground_truth_used": False, "checks": checks, "reviewer": "bilingual-human"}
    state = controller.apply_translation_review(store, approved=True, review=review)
    assert state["controller_state"] == "AWAITING_USER" and state["questions_asked"] == 1
    assert (store.root / "rounds/round-0/translation-review.json").is_file()


def test_translation_review_rejects_semantic_failure_without_presenting_question(tmp_path):
    controller, store, _ = prepare(tmp_path, translation_auto_review=False)
    controller.start(store)
    translation = json.loads((store.root / "rounds/round-0/spanish-translation.json").read_text())
    checks = {key: True for key in ("polarity_preserved", "alternatives_preserved", "spatial_relations_preserved", "proper_names_preserved", "uncertainty_preserved", "discriminative_content_preserved", "no_added_information", "single_clear_question")}
    checks["spatial_relations_preserved"] = False
    review = {"translation_sha256": digest(translation), "source_question_sha256": translation["source_question_sha256"], "translated_question_sha256": translation["translated_question_sha256"], "ground_truth_used": False, "checks": checks}
    state = controller.apply_translation_review(store, approved=True, review=review)
    assert state["controller_state"] == "COMPLETED"
    assert state["stop_reason"] == "translation_rejected_before_user_presentation"
    assert state["questions_asked"] == 0 and state["turns"] == []


def test_unvalidated_pilot_translation_requires_exact_human_decision(tmp_path):
    controller, store, _ = prepare(tmp_path, translation_auto_review=False)
    state = controller.start(store);assert state["controller_state"] == "AWAITING_TRANSLATION_REVIEW"
    translation = json.loads((store.root / "rounds/round-0/spanish-translation.json").read_text())
    review={"translation_sha256":digest(translation),"source_question_sha256":translation["source_question_sha256"],"translated_question_sha256":translation["translated_question_sha256"],"ground_truth_used":False,"reviewer_declaration":"Acepto esta traducción concreta para el piloto técnico."}
    state=controller.apply_pilot_translation_decision(store,decision="accept_for_this_technical_pilot",review=review)
    assert state["controller_state"]=="AWAITING_USER" and state["questions_asked"]==1
    decision=json.loads((store.root/"rounds/round-0/pilot-translation-decision.json").read_text());assert decision["formal_translation_validated"] is False and decision["accepted_for_this_technical_pilot"] is True and decision["automatic_approval"] is False


def test_unvalidated_pilot_translation_rejection_stops_without_question(tmp_path):
    controller, store, _ = prepare(tmp_path, translation_auto_review=False);controller.start(store);translation=json.loads((store.root/"rounds/round-0/spanish-translation.json").read_text());review={"translation_sha256":digest(translation),"source_question_sha256":translation["source_question_sha256"],"translated_question_sha256":translation["translated_question_sha256"],"ground_truth_used":False,"reviewer_declaration":"No acepto esta traducción concreta."};state=controller.apply_pilot_translation_decision(store,decision="reject",review=review);assert state["controller_state"]=="COMPLETED" and state["questions_asked"]==0 and state["stop_reason"]=="pilot_translation_rejected_or_unresolved"
