import json
from pathlib import Path

import pytest

from research.dialoguevpr_visual_grounding_v8 import VisualGroundingV8Error, build_prompt_v8, grounding_signal_v8, validate_grounding_v8
from research.dialoguevpr_visual_worker_v10 import finalize_generated_v10
from research.visual_question_telemetry_v1 import TelemetryRecorder

ROOT = Path(__file__).resolve().parents[4]
PILOT = Path("/tmp/opencode/dq-dev615-h27-v8-readiness-v1")
ALIASES = json.loads((PILOT / "aliases.json").read_text())
CONTEXT = json.loads((PILOT / "context.json").read_text())
REQUEST = json.loads((PILOT / "request.json").read_text())
SCHEMA = json.loads((PILOT / "decision-schema.json").read_text())
IDENTITY = {"profile_sha256": "a" * 64, "authorization_sha256": "b" * 64, "request_id": REQUEST["request_id"]}
MODEL = {"model_id": "fixture", "revision": "cpu", "real_model_inference": False}


def rows():
    candidates = list(ALIASES["candidates"])[:2]
    return [{"candidate": candidate, "image": ALIASES["candidate_images"][candidate][0], "osm_evidence": [ref for ref, value in ALIASES["osm_descriptions"].items() if value["candidate_alias"] == candidate][:1]} for candidate in candidates]


def ask(question):
    return {"action": "ASK", "question": question, "selected_evidence": rows()}


def recorder(root):
    value = TelemetryRecorder(root / "telemetry.json", profile_identity=IDENTITY, request_id=REQUEST["request_id"], context_id=CONTEXT["context_id"])
    value.record_generation_limit(512)
    value.record_input(image_count=2)
    value.start_stage("generation")
    value.record_tokens(30)
    value.stream_ended()
    value.complete_stage("generation")
    return value


def finish(root, payload):
    return finalize_generated_v10(output_root=root, raw=json.dumps(payload, ensure_ascii=False), output_tokens=30, maximum_new_tokens=512, termination_reason="stop_token", identity=IDENTITY, request=REQUEST, context=CONTEXT, history=[], aliases=ALIASES, schema=SCHEMA, model=MODEL, recorder=recorder(root))


@pytest.mark.parametrize("question,reason", [
    ("¿Hay un letrero que dice 'Farmacia Central'?", "exact_text_not_cpu_accredited"),
    ("¿Hay una cafetería con cartel verde?", "mutable_commercial_feature"),
    ("¿Hay una torre a la izquierda de la fachada?", "camera_dependent_spatial_relation"),
    ("¿Hay un pasaje visible en la imagen?", "requires_proxy_image_access"),
    ("¿Hay un pasaje subterráneo?", "out_of_frame_inference"),
    ("¿Hay un edificio en la calle?", "generic_without_contrastive_attribute"),
])
def test_v8_rejects_cpu_detectable_risks(question, reason):
    with pytest.raises(Exception, match=reason):
        validate_grounding_v8(ask(question), ALIASES)


def test_v8_valid_ask_remains_pending_pixel_review():
    signal = validate_grounding_v8(ask("¿Hay una rampa descendente con dos señales circulares?"), ALIASES)
    assert signal["deterministic_grounding"] == "eligible_for_independent_perceptual_review"
    assert signal["object_visibility_verified_by_cpu"] is False
    assert signal["discriminative_utility_verified_by_cpu"] is False


def test_invisible_object_cannot_be_proven_by_cpu():
    signal = grounding_signal_v8("¿Hay un arco de piedra con dos columnas?")
    assert signal["perceptual_grounding"] == "requires_independent_pixel_review"
    assert signal["object_visibility_verified_by_cpu"] is False


def test_stop_and_abstain_are_valid_decisions():
    assert validate_grounding_v8({"action": "STOP", "reason": "NO_SAFE_DISCRIMINATIVE_FEATURE"}, ALIASES)["action"] == "STOP"
    assert validate_grounding_v8({"action": "ABSTAIN", "reason": "GROUNDING_UNVERIFIABLE"}, ALIASES)["action"] == "ABSTAIN"


def test_raw_is_persisted_before_v8_rejection(tmp_path):
    with pytest.raises(Exception):
        finish(tmp_path, ask("¿Hay una cafetería con un cartel que dice 'Abierto'?"))
    assert (tmp_path / "raw-output.json").is_file()
    failure = json.loads((tmp_path / "failure.json").read_text())
    assert failure["raw_output_preserved"] is True and failure["failure_stage"] == "post_raw_persistence_validation"
    assert not (tmp_path / "commit.json").exists()


def test_valid_ask_and_abstentions_complete(tmp_path):
    decision = finish(tmp_path / "ask", ask("¿Hay una rampa descendente con dos señales circulares?"))
    audit = json.loads((tmp_path / "ask/audit-sidecar.json").read_text())
    assert decision["status"] == "ask" and audit["perceptual_validation_required"] is True
    assert finish(tmp_path / "stop", {"action": "STOP", "reason": "INSUFFICIENT_VISUAL_COVERAGE"})["status"] == "abstained"
    assert finish(tmp_path / "abstain", {"action": "ABSTAIN", "reason": "PROXY_EVIDENCE_AMBIGUOUS"})["status"] == "abstained"


def test_prompt_v8_is_model_choice_without_host_rewrite():
    prompt = build_prompt_v8(CONTEXT, ALIASES)
    for text in ("No existe una tasa mínima de ASK", "No digas “en la imagen”", "texto literal", "Un objeto genérico aislado no es discriminativo", "El host no reescribirá la pregunta"):
        assert text in prompt
    assert "ground truth" not in prompt.casefold()


def test_worker_v10_is_explicit_and_v9_untouched():
    source = (ROOT / "scripts/qwen3_vl_visual_question_worker_v10.py").read_text()
    assert "source.replace" not in source and "exec(compile" not in source
    assert "finalize_generated_v10(" in source and "--validate-only" in source
