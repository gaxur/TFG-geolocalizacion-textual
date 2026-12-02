import hashlib
import json
from pathlib import Path

import pytest

import research.dq_pilot_real_adapters_v1 as adapters
from research.dq_pilot_iterative_controller_v1 import IterativeDialogueError, digest

ROOT = Path(__file__).resolve().parents[1]


def full_ranking(round_index=0):
    return {
        "gallery_id": "madrid-50m", "gallery_count": 253, "requested_k": 253,
        "effective_k": 253, "ranking_method": "exhaustive_cosine",
        "tie_break": "candidate_id_ascending", "visual_dataset_id": "visual-v1",
        "embedding_dataset_id": "embedding-v1",
        "results": [{"rank": index, "candidate_id": f"c{index:03d}", "latitude": 40 + index / 10000, "longitude": -3.0, "cosine_similarity": 1 - index / 1000 - round_index / 10000} for index in range(1, 254)],
    }


class QwenPort:
    def __init__(self): self.calls = []
    def transform(self, *, stage, transcript, prompt):
        self.calls.append({"stage": stage, "transcript": transcript, "prompt": prompt})
        text = "I am on a street and I can see a building."
        model = {key: value for key, value in adapters.QWEN_IDENTITY.items() if key != "prompt_version"}
        model["real_model_inference"] = True
        return {"contract_version": "atlas-dialogue-freetext-en-v1", "stage": stage, "transcript_sha256": hashlib.sha256(transcript.encode()).hexdigest(), "prompt_version": adapters.PROMPT_VERSION, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest(), "raw_output": text, "duration_ms": 1.0, "model": model}


class RetrievalPort:
    def __init__(self): self.calls = []
    def retrieve(self, *, stage, query_id, text):
        self.calls.append((stage, query_id, text))
        ranking = full_ranking(int(stage[1:]))
        return {"contract_version": "crosstext2loc-retrieval-response-v1", "query": {"query_id": query_id, "text": text, "language": "en"}, "model": {"name": "CLIP-L/14@336", "checkpoint_sha256": adapters.CT2L_IDENTITY["checkpoint_sha256"]}, "retrievals": [ranking], "timings_ms": {"total": 1.0}}


def test_public_resident_ports_project_existing_runtime_contracts():
    class QwenRuntime:
        metadata = type("Metadata", (), {})()
        metadata.model_id = "Qwen/Qwen3-8B"
        metadata.revision = adapters.QWEN_IDENTITY["revision"]
        metadata.artifact_manifest_sha256 = adapters.QWEN_IDENTITY["artifact_manifest_sha256"]
        metadata.real_model_inference = True
        def generate_prompt(self, prompt, config):
            return type("Result", (), {"text": "A square.", "raw_output": "A square.", "duration_ms": 1.0})()
    qwen = adapters.ResidentQwenFreetextPort(QwenRuntime()).transform(stage="E0", transcript="literal", prompt="prompt")
    assert qwen["prompt_version"] == adapters.PROMPT_VERSION and qwen["transcript_sha256"] == hashlib.sha256(b"literal").hexdigest()

    class CT2LRuntime:
        def retrieve_many(self, **kwargs): return kwargs
    ct2l = adapters.ResidentCT2LPort(CT2LRuntime()).retrieve(stage="E0", query_id="q-E0", text="A square.")
    assert ct2l == {"gallery_ids": ("madrid-50m",), "query_id": "q-E0", "text": "A square.", "language": "en", "k": 253}


def test_text_interpreter_preserves_question_answer_relation():
    qwen = QwenPort(); adapter = adapters.RealTextInterpreterAdapter(qwen)
    history = [{"index": 1, "question_original": "Is there a building?", "question_es": "¿Hay un edificio?", "answer_literal": "Sí, veo un edificio."}]
    accumulated = "Estoy en una calle.\nRespuesta 1: Sí, veo un edificio."
    output = adapter.interpret(round_index=1, original_description="Estoy en una calle.", accumulated_description=accumulated, dialogue_history=history)
    transcript = qwen.calls[0]["transcript"]
    assert "[TURNO 1 — PREGUNTA]\n¿Hay un edificio?" in transcript
    assert "[TURNO 1 — RESPUESTA LITERAL]\nSí, veo un edificio." in transcript
    assert output["dialogue_history_sha256"] == digest(history)
    assert output["ground_truth_used"] is False


def test_text_interpreter_rejects_flat_answer_not_bound_to_history():
    adapter = adapters.RealTextInterpreterAdapter(QwenPort())
    with pytest.raises(IterativeDialogueError, match="acumulada"):
        adapter.interpret(round_index=1, original_description="Original", accumulated_description="Original\nRespuesta 1: Sí", dialogue_history=[{"index": 1, "question_original": "Q", "question_es": "¿Q?", "answer_literal": "No"}])


def test_ct2l_adapter_uses_complete_gallery_and_preserves_universe():
    port = RetrievalPort(); adapter = adapters.RealCT2LRetrieverAdapter(port, query_id="session", visual_dataset_id="visual-v1", embedding_dataset_id="embedding-v1")
    first = adapter.retrieve(round_index=0, interpreted_text="text 0")
    second = adapter.retrieve(round_index=1, interpreted_text="text 1")
    assert len(first["results"]) == len(second["results"]) == 253
    assert [(call[0], call[1]) for call in port.calls] == [("E0", "session-E0"), ("E1", "session-E1")]
    assert first["interpreted_text_sha256"] == hashlib.sha256(b"text 0").hexdigest()
    assert first["ranking_method"] == "exhaustive_cosine" and first["ground_truth_used"] is False


def test_ct2l_adapter_rejects_changed_candidate_universe():
    class Changed(RetrievalPort):
        def retrieve(self, *, stage, query_id, text):
            value = super().retrieve(stage=stage, query_id=query_id, text=text)
            if stage == "E1": value["retrievals"][0]["results"][-1]["candidate_id"] = "other"
            return value
    adapter = adapters.RealCT2LRetrieverAdapter(Changed(), query_id="session", visual_dataset_id="visual-v1", embedding_dataset_id="embedding-v1")
    adapter.retrieve(round_index=0, interpreted_text="a")
    with pytest.raises(ValueError, match="universo"):
        adapter.retrieve(round_index=1, interpreted_text="b")


def context_fixture(ranking, cache_root, *, complete=True):
    candidates=[];images=[];associations=[]
    for index, row in enumerate(ranking["results"][:4], 1):
        image_id=f"image-{index}";path=cache_root/f"images/{image_id}.jpg";path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(f"bytes-{index}".encode());sha=hashlib.sha256(path.read_bytes()).hexdigest()
        selected=[image_id] if complete or index<4 else []
        candidates.append({"candidate_id":row["candidate_id"],"ct2l_rank":row["rank"],"ct2l_score":row["cosine_similarity"],"coverage_status":"selected" if selected else "insufficient_evidence","selected_image_ids":selected})
        if selected:
            images.append({"image_id":image_id,"sha256":sha,"logical_path":f"images/{image_id}.jpg","media_type":"image/jpeg","size_bytes":path.stat().st_size})
            associations.append({"candidate_id":row["candidate_id"],"image_id":image_id,"classification":"camera_inside_candidate","surface_distance_m":0.0,"center_distance_m":1.0,"orientation_status":"metadata","ambiguity_status":"spatially_unique","competing_candidate_ids":[row["candidate_id"]],"limitations":["fixture"]})
    return {"candidates":candidates,"images":images,"associations":associations,"selection":{"candidate_method":"fixture"},"coverage_summary":{"requested_candidates":4,"covered_candidates":len(images),"selected_images":len(images),"evidence_sufficient_for_vlm":len(images)>=2}}


def test_dynamic_panel_adapter_binds_current_ranking_and_requires_four(monkeypatch, tmp_path):
    ranking = full_ranking(2);cache=tmp_path/"cache"
    monkeypatch.setattr(adapters,"build_cached_visual_context",lambda **kwargs: context_fixture(kwargs["ranking"],cache,complete=True))
    adapter=adapters.MetadataOnlyMapillaryPanelAdapter(catalog={},inventory={},cache_root=cache,original_description="Original",session_id="session")
    panel=adapter.build(round_index=2,ranking=ranking,reserve=ranking["results"][:20])
    assert panel["status"]=="prepared_pending_review" and panel["review_required"] is True and panel["round_index"]==2
    assert panel["source_ranking_sha256"]==digest(ranking)
    assert panel["candidate_ids"]==[row["candidate_id"] for row in ranking["results"][:4]]
    assert "representativeness_not_validated" in panel["limitations"]
    monkeypatch.setattr(adapters,"build_cached_visual_context",lambda **kwargs: context_fixture(kwargs["ranking"],cache,complete=False))
    assert adapter.build(round_index=3,ranking=ranking,reserve=ranking["results"][:20])["status"]=="insufficient_visual_evidence"


def test_dq_questioner_prepares_native_history_and_four_images_without_execution(tmp_path):
    cache=tmp_path/"cache";ranking=full_ranking();context=context_fixture(ranking,cache);candidates=[];images=[]
    for index,row in enumerate(context["candidates"],1):candidates.append({"candidate_ref":f"C{index}","candidate_id":row["candidate_id"]})
    for index,row in enumerate(context["images"],1):images.append({"candidate_ref":f"C{index}","image_ref":f"I{index}",**row})
    panel={"status":"ready","round_index":1,"source_ranking_sha256":digest(ranking),"candidate_ids":[x["candidate_id"] for x in candidates],"candidates":candidates,"images":images}
    history=[{"index":1,"question_original":"Is there an arch?","question_es":"¿Hay un arco?","answer_literal":"Sí."}]
    adapter=adapters.PreparedDQPilotQuestionerAdapter(cache_root=cache)
    result=adapter.generate(session_id="s",query_id="q",round_index=1,panel=panel,original_description="Original.",dialogue_history=history,operation_root=tmp_path/"operation")
    request=json.loads((tmp_path/"operation/request.json").read_text())
    assert result["status"]=="prepared_not_executed" and result["question"] is None
    assert request["history"]["native_text"]=="Witness: Original.\nYou: Is there an arch?\nWitness: Sí."
    assert [x["image_ref"] for x in request["images"]]==["I1","I2","I3","I4"]
    assert request["constraints"]["ground_truth_used"] is False
    assert not any(key in json.dumps(request["native_messages"]).casefold() for key in ("candidate_id","ct2l_rank","cosine_similarity"))


def test_dq_questioner_accepts_hash_bound_private_worker_projection(tmp_path):
    cache=tmp_path/"cache";ranking=full_ranking();context=context_fixture(ranking,cache);candidates=[];images=[]
    for index,row in enumerate(context["candidates"],1):candidates.append({"candidate_ref":f"C{index}","candidate_id":row["candidate_id"]})
    for index,row in enumerate(context["images"],1):images.append({"candidate_ref":f"C{index}","image_ref":f"I{index}",**row})
    panel={"status":"ready","round_index":0,"source_ranking_sha256":digest(ranking),"candidate_ids":[x["candidate_id"] for x in candidates],"candidates":candidates,"images":images}
    class Execution:
        def execute(self,*,request_path,operation_root):
            request=json.loads(request_path.read_text())
            return {"schema_version":"1.0","contract_version":"dq-pilot14-public-generation-v1","status":"generated","request_id":request["request_id"],"request_sha256":hashlib.sha256(request_path.read_bytes()).hexdigest(),"panel_sha256":request["source_panel_sha256"],"source_ranking_sha256":request["source_ranking_sha256"],"question":"Is the entrance arched?","raw_output_sha256":"c"*64,"private_output_retained":True,"private_output_sha256":"d"*64,"reasoning_public":False,"ground_truth_used":False,"host_validation":{"format":True,"text_safety":True,"exact_redundancy":True},"telemetry_sha256":"e"*64}
    result=adapters.PreparedDQPilotQuestionerAdapter(cache_root=cache,execution_port=Execution()).generate(session_id="s",query_id="q",round_index=0,panel=panel,original_description="Original.",dialogue_history=[],operation_root=tmp_path/"operation")
    assert result["status"]=="generated" and result["question"]=="Is the entrance arched?"
    assert "raw_output" not in result and result["reasoning_public"] is False


def test_dq_questioner_recovers_nested_runtime_projection_without_execute(tmp_path):
    cache=tmp_path/"cache";ranking=full_ranking();context=context_fixture(ranking,cache);candidates=[];images=[]
    for index,row in enumerate(context["candidates"],1):candidates.append({"candidate_ref":f"C{index}","candidate_id":row["candidate_id"]})
    for index,row in enumerate(context["images"],1):images.append({"candidate_ref":f"C{index}","image_ref":f"I{index}",**row})
    panel={"status":"ready","round_index":0,"source_ranking_sha256":digest(ranking),"candidate_ids":[x["candidate_id"] for x in candidates],"candidates":candidates,"images":images};operation=tmp_path/"operation"
    preparer=adapters.PreparedDQPilotQuestionerAdapter(cache_root=cache);prepared=preparer.generate(session_id="s",query_id="q",round_index=0,panel=panel,original_description="Original.",dialogue_history=[],operation_root=operation);request_path=operation/"request.json";runtime=operation/"runtime";runtime.mkdir();projection={"schema_version":"1.0","contract_version":"dq-pilot14-public-generation-v1","status":"generated","request_id":json.loads(request_path.read_text())["request_id"],"request_sha256":hashlib.sha256(request_path.read_bytes()).hexdigest(),"panel_sha256":digest(panel),"source_ranking_sha256":panel["source_ranking_sha256"],"question":"Is the entrance arched?","raw_output_sha256":"c"*64,"private_output_retained":True,"private_output_sha256":"d"*64,"reasoning_public":False,"ground_truth_used":False,"host_validation":{"format":True,"text_safety":True,"exact_redundancy":True},"telemetry_sha256":"e"*64};(runtime/"generation-projection.json").write_text(json.dumps(projection))
    class Forbidden:
        def execute(self,**kwargs):raise AssertionError("execute no debe repetirse")
    recovered=adapters.PreparedDQPilotQuestionerAdapter(cache_root=cache,execution_port=Forbidden()).generate(session_id="s",query_id="q",round_index=0,panel=panel,original_description="Original.",dialogue_history=[],operation_root=operation)
    assert recovered==projection and json.loads((operation/"generation-projection.json").read_text())==projection


def test_validator_never_auto_approves_visual_grounding():
    schema=json.loads((ROOT / "schemas/dq_pilot_host_outcome_v1.schema.json").read_text())
    raw="<think>Compare stable facades.</think><question>Is the entrance arched?</question>"
    generation={"status":"generated","question":"Is the entrance arched?","raw_output":raw}
    panel={"status":"ready","candidate_ids":["a","b","c","d"]}
    result=adapters.DQPilotHostValidatorAdapter(outcome_schema=schema).validate(session_id="s",query_id="q",round_index=0,panel=panel,generation=generation,accumulated_description="Original",dialogue_history=[])
    assert result["status"]=="pending_review" and result["automatic_approval"] is False
    assert set(result["perceptual_checks"].values())=={"pending"}


def test_validator_accepts_private_worker_projection_without_exposing_think():
    schema=json.loads((ROOT / "schemas/dq_pilot_host_outcome_v1.schema.json").read_text())
    generation={"status":"generated","question":"Is the entrance arched?","raw_output_sha256":"a"*64,"private_output_retained":True,"reasoning_public":False,"host_validation":{"format":True,"text_safety":True,"exact_redundancy":True}}
    panel={"status":"ready","candidate_ids":["a","b","c","d"]}
    result=adapters.DQPilotHostValidatorAdapter(outcome_schema=schema).validate(session_id="s",query_id="q",round_index=0,panel=panel,generation=generation,accumulated_description="Original",dialogue_history=[])
    assert result["status"]=="pending_review" and result["question"]==generation["question"]


def test_translation_strategy_is_selected_but_fails_closed_without_local_model():
    translator=adapters.PendingMarianTranslatorAdapter()
    assert translator.identity["translator_id"] is None
    assert translator.identity["candidate"]=="Helsinki-NLP/opus-mt-en-es"
    assert translator.identity["status"]=="candidate_not_selected_no_validated_local_model"
    with pytest.raises(IterativeDialogueError,match="no existe"):
        translator.translate(round_index=0,question="Is there an arch?")


def test_interpreter_rejects_output_from_other_prompt():
    class WrongPrompt(QwenPort):
        def transform(self, *, stage, transcript, prompt):
            value = super().transform(stage=stage, transcript=transcript, prompt=prompt)
            value["prompt_sha256"] = "0" * 64
            return value
    with pytest.raises(IterativeDialogueError, match="transcript/prompt"):
        adapters.RealTextInterpreterAdapter(WrongPrompt()).interpret(round_index=0, original_description="Estoy en una calle.", accumulated_description="Estoy en una calle.", dialogue_history=[])


def test_questioner_rejects_duplicate_physical_image_bytes(tmp_path):
    cache=tmp_path/"cache";ranking=full_ranking();context=context_fixture(ranking,cache);candidates=[];images=[]
    for index,row in enumerate(context["candidates"],1):candidates.append({"candidate_ref":f"C{index}","candidate_id":row["candidate_id"]})
    for index,row in enumerate(context["images"],1):images.append({"candidate_ref":f"C{index}","image_ref":f"I{index}",**row})
    images[1]["sha256"] = images[0]["sha256"]
    panel={"status":"ready","round_index":0,"source_ranking_sha256":digest(ranking),"candidate_ids":[x["candidate_id"] for x in candidates],"candidates":candidates,"images":images}
    with pytest.raises(IterativeDialogueError, match="físicamente únicas"):
        adapters.PreparedDQPilotQuestionerAdapter(cache_root=cache).generate(session_id="s",query_id="q",round_index=0,panel=panel,original_description="Original.",dialogue_history=[],operation_root=tmp_path/"operation")
