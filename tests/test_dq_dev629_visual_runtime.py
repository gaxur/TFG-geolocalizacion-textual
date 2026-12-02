import hashlib
import json
import sys
from pathlib import Path

import pytest

from src.tfg_phase0.dialogue_freetext_v1 import FreeTextDialogueExecutor
from src.tfg_phase0.question_policy import VisualV8QuestionPolicyAdapter
from src.tfg_phase0.visual_question_runtime_v8 import VisualContextBuilderV8, WorkerV10Invoker, canonical

ROOT = Path(__file__).resolve().parents[1]


def ranking(order=("c001", "c002", "c003"), offset=0):
    ids = list(order) + [f"c{index:03d}" for index in range(1, 254) if f"c{index:03d}" not in order]
    return {"query_id": "X-V8", "gallery_id": "madrid-50m", "gallery_count": 253, "requested_k": 253, "effective_k": 253, "ranking_method": "exhaustive_cosine", "tie_break": "candidate_id_ascending", "results": [{"rank": rank, "candidate_id": candidate, "latitude": 40 + rank / 10000, "longitude": -3, "cosine_similarity": 1 - rank / 1000 - offset / 10000} for rank, candidate in enumerate(ids, 1)]}


def fixture(tmp_path):
    images = tmp_path / "images"; images.mkdir(parents=True)
    records = []
    for index, candidate in enumerate(("c001", "c002", "c003"), 1):
        payload = f"image-{index}".encode(); path = images / f"i{index}.jpg"; path.write_bytes(payload)
        records.append({"candidate_id": candidate, "image_id": f"i{index}", "logical_path": f"images/i{index}.jpg", "image_sha256": hashlib.sha256(payload).hexdigest(), "size_bytes": len(payload), "sequence_id": f"s{index}", "geometry_status": "camera_inside_candidate", "ambiguity_status": "spatially_unique", "quality_score": .9, "license": "fixture", "attribution": "fixture"})
    catalogue = {"contract_version": "dq-dev629-visual-evidence-catalogue-v1", "catalogue_sha256": "a" * 64, "ground_truth_used": False, "records": records}
    features = {candidate: [{"feature": "structure", "source_refs": [f"node/{index}"], "ambiguous": False}] for index, candidate in enumerate(("c001", "c002", "c003"), 1)}
    return VisualContextBuilderV8(evidence_catalogue=catalogue, cache_root=tmp_path, f3_features=features, maximum_candidates=2), catalogue


def test_builder_rebuilds_panel_from_current_ranking(tmp_path):
    builder, _ = fixture(tmp_path)
    first = builder(original_description="Descripción", literal_history=[], ranking=ranking(("c001", "c002", "c003")), stage="E0", remaining_questions=3)
    second = builder(original_description="Descripción", literal_history=[], ranking=ranking(("c003", "c002", "c001"), 1), stage="E1", remaining_questions=2)
    assert first["context"]["selection"]["coverage"]["selected_candidate_ids"] == ["c001", "c002"]
    assert second["context"]["selection"]["coverage"]["selected_candidate_ids"] == ["c003", "c002"]
    assert first["context"]["ranking"]["ranking_sha256"] != second["context"]["ranking"]["ranking_sha256"]
    assert second["context"]["selection"]["panel_rebuilt_for_stage"] == "E1"


def test_missing_coverage_is_audited_without_ranking_removal(tmp_path):
    builder, _ = fixture(tmp_path)
    full = ranking(("c010", "c001", "c002"))
    bundle = builder(original_description="Descripción", literal_history=[], ranking=full, stage="E0", remaining_questions=3)
    audit = bundle["selection_audit"]
    missing = next(row for row in audit["considered"] if row["candidate_id"] == "c010")
    assert missing["reason_codes"] == ["no_visual_catalogue_entry"] and missing["selected"] is False
    assert audit["coverage"]["ranking_candidates"] == 253 and audit["coverage"]["missing_visual_coverage"] == 250
    assert len(full["results"]) == 253 and full["results"][0]["candidate_id"] == "c010"
    assert bundle["context"]["ranking"]["full_ranking_stored_separately"] is True


def test_history_and_budget_are_literal_and_stage_bound(tmp_path):
    builder, _ = fixture(tmp_path)
    history = [{"index": 1, "question": {"literal": "¿Pregunta literal?", "sha256": "q" * 64}, "answer": {"literal": "No sé; quizá no pueda verlo.", "sha256": "r" * 64}}]
    bundle = builder(original_description="Descripción original", literal_history=history, ranking=ranking(), stage="E1", remaining_questions=2)
    assert bundle["context"]["description_original"] == "Descripción original"
    assert bundle["context"]["history"][0]["answer_literal"] == history[0]["answer"]["literal"]
    assert bundle["context"]["question_budget"] == {"maximum": 3, "used": 1, "remaining": 2}
    assert bundle["context"]["provenance"]["h38_h61_opened"] is False


def runtime_profile(worker):
    return {"contract_version": "freetext-v1-visual-v8-runtime-profile-v1", "enabled_by_default": False, "python_executable": sys.executable, "generation": {"do_sample": False, "max_new_tokens": 512, "automatic_retries": 0}, "model": {"model_id": "Qwen/Qwen3-VL-8B-Instruct", "revision": "fixture", "snapshot_sha256": "m" * 64}, "worker_profile_template": {"schema_version": "1.0", "contract_version": "dialoguevpr-qwen3-vl-visual-profile-v10", "status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_inference_permitted": False, "model": {"model_id": "Qwen/Qwen3-VL-8B-Instruct", "revision": "fixture", "snapshot_sha256": "m" * 64}, "generation": {"do_sample": False, "max_new_tokens": 512, "automatic_retries": 0, "attention": "sdpa", "dtype": "bfloat16"}, "worker_sha256": hashlib.sha256(worker.read_bytes()).hexdigest()}}


def success_worker(tmp_path):
    worker = tmp_path / "worker.py"
    worker.write_text("import json,sys\nassert '--validate-only' in sys.argv\nprint(json.dumps({'status':'VALIDATION_PASS','gpu_used':False,'models_loaded':False}))\n")
    return worker


def test_invoker_materializes_hash_bound_round_and_only_validates(tmp_path):
    builder, _ = fixture(tmp_path / "cache")
    bundle = builder(original_description="Descripción", literal_history=[], ranking=ranking(), stage="E0", remaining_questions=3)
    worker = success_worker(tmp_path)
    invoker = WorkerV10Invoker(runtime_profile=runtime_profile(worker), worker=worker, authorized_images=tmp_path / "cache", model_root=tmp_path / "model", package_root=tmp_path / "packages")
    request = {"stage": "E0", "visual_context": bundle}
    result = invoker(request)
    package = tmp_path / "packages/E0"
    assert result["action"] == "ABSTAIN" and result["reason"] == "VALIDATE_ONLY_NO_MODEL_DECISION"
    assert json.loads((package / "authorization.request.json").read_text())["maximum_calls"] == 0
    assert not (package / "worker-output-must-not-exist").exists()
    assert result["lineage"]["profile_sha256"] == hashlib.sha256((package / "profile.json").read_bytes()).hexdigest()
    with pytest.raises(PermissionError): invoker.command(package, execute=True)


def test_invoker_classifies_infrastructure_failure_as_error(tmp_path):
    builder, _ = fixture(tmp_path / "cache")
    bundle = builder(original_description="Descripción", literal_history=[], ranking=ranking(), stage="E0", remaining_questions=3)
    worker = tmp_path / "broken.py"; worker.write_text("raise SystemExit(7)\n")
    invoker = WorkerV10Invoker(runtime_profile=runtime_profile(worker), worker=worker, authorized_images=tmp_path / "cache", model_root=tmp_path / "model", package_root=tmp_path / "packages")
    result = invoker({"stage": "E0", "visual_context": bundle})
    assert result["action"] == "ERROR" and result["error"]["error_kind"] == "infrastructure" and result["error"]["returncode"] == 7


class FakeQwen:
    def transform(self, *, stage, transcript, prompt):
        return {"text": f"EN {stage}", "text_sha256": hashlib.sha256(f"EN {stage}".encode()).hexdigest()}


class ChangingRetriever:
    def __init__(self): self.calls = 0
    def retrieve(self, *, stage, query_id, text):
        self.calls += 1
        orders = (("c001", "c002", "c003"), ("c003", "c002", "c001"), ("c002", "c001", "c003"), ("c003", "c001", "c002"))
        return ranking(orders[self.calls - 1], self.calls)


class AskInvoker:
    def __init__(self): self.requests = []
    def __call__(self, request):
        self.requests.append(request); stage = request["stage"]
        return {"action": "ASK", "question": f"¿Pregunta visual literal {stage}?", "question_origin": "qwen3_vl_visual", "question_type": "visual", "evidence": [], "raw": {"stage": stage}, "telemetry": {"model_loads": 0}, "lineage": {"fixture": True}}


def test_end_to_end_builder_reacts_each_round_and_e3_has_no_question(tmp_path):
    builder, _ = fixture(tmp_path)
    invoke = AskInvoker()
    policy = VisualV8QuestionPolicyAdapter(identity={"policy_id": "v8-fixture"}, context_builder=builder, invoke=invoke)
    core = FreeTextDialogueExecutor(qwen=FakeQwen(), retriever=ChangingRetriever(), question_policy=policy)
    state = core.start(query_id="X-V8", description="Descripción")
    for answer in ("No puedo verlo.", "Quizá haya una señal.", "No; me corrijo, veo una rampa."):
        state = core.answer(state=state, answer_literal=answer)
    assert state["final_stage"] == "E3" and len(state["stages"]) == 4 and len(invoke.requests) == 3
    panels = [row["visual_context"]["selection_audit"]["coverage"]["selected_candidate_ids"] for row in invoke.requests]
    assert panels == [["c001", "c002"], ["c003", "c002"], ["c002", "c001"]]
    assert [row["stage"] for row in invoke.requests] == ["E0", "E1", "E2"]


def test_legacy_selector_remains_default_in_runtime_source():
    source = (ROOT / "backend/atlas_api/dialogue_freetext_executor.py").read_text()
    assert "question_policy_factory=None" in source and "questions=RuntimeQuestionPort(self)" in source
