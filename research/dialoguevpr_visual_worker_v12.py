"""Worker V12/V9b: raw-first, contraste auditable y outcome v2."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from jsonschema import Draft202012Validator, ValidationError

from research.dialoguevpr_visual_contract_v6 import VisualContractV6Error
from research.dialoguevpr_visual_v9a import VisualV9aError
from research.dialoguevpr_visual_v9b import VisualV9bError, materialize_v9b, validate_v9b
from research.dialoguevpr_visual_worker_v8 import persist_raw_v8, sha
from research.visual_question_telemetry_v1 import write_json_atomic
from src.tfg_phase0.question_policy_outcome_v2 import build_outcome, digest_text

EXPECTED_REJECTIONS = (VisualContractV6Error, VisualV9aError, VisualV9bError, ValidationError)


def _generation(payload: Any, raw_document: Mapping[str, Any]) -> dict[str, Any]:
    return {"action": payload.get("action") if isinstance(payload, dict) else None, "raw_output_sha256": raw_document.get("raw_output_sha256"), "raw_question": payload.get("public_question") if isinstance(payload, dict) else None, "raw_preserved": True}


def finalize_generated_v12(*, output_root: Path, raw: str, output_tokens: int, maximum_new_tokens: int, termination_reason: str, identity: Mapping[str, Any], request: Mapping[str, Any], context: Mapping[str, Any], history: Sequence[Mapping[str, Any]], aliases: Mapping[str, Any], schema: Mapping[str, Any], model: Mapping[str, Any], recorder, writer: Callable = write_json_atomic) -> dict[str, Any]:
    if context.get("history") != list(history):
        raise ValueError("history/context divergente")
    try:
        persist_raw_v8(output_root=output_root, raw=raw, output_tokens=output_tokens, maximum_new_tokens=maximum_new_tokens, termination_reason=termination_reason, identity=identity, writer=writer)
    except Exception as error:
        writer(output_root / "failure.json", {"status": "failed", "error_type": type(error).__name__, "error_message": str(error)[:1000], "failure_stage": "raw_persistence", "raw_output_preserved": False, "automatic_retries": 0, "fallback_executed": False, "automatic_repair_attempted": False})
        raise
    raw_document = json.loads((output_root / "raw-output.json").read_text())
    payload = None
    try:
        payload = json.loads(raw)
        Draft202012Validator(schema).validate(payload)
        grounding = validate_v9b(payload, aliases, context["description_original"], history)
        decision = materialize_v9b(payload, aliases, model, history)
        audit = {"schema_version": "1.0", "contract_version": "dialoguevpr-visual-question-audit-v9b", "decision_id": decision.get("decision_id"), "action": payload["action"], "context_id": context["context_id"], "history_sha256": hashlib.sha256(json.dumps(list(history), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest(), "grounding_v9b": grounding, "perceptual_validation_required": payload["action"] == "ASK", "model_self_report_is_not_pixel_verification": True, "hard_candidate_exclusion_permitted": False}
        writer(output_root / "audit-sidecar.json", audit)
        response = {"schema_version": "1.0", "contract_version": "dialoguevpr-qwen3-vl-visual-worker-response-v12", "request_id": request["request_id"], "context_id": context["context_id"], "raw_output_sha256": hashlib.sha256(raw.encode()).hexdigest(), "decision": decision, "generation": {"output_tokens": output_tokens, "maximum_new_tokens": maximum_new_tokens, "termination_reason": termination_reason}, "automatic_retries": 0}
        writer(output_root / "response.json", response)
        recorder.finish(status="completed")
        if payload["action"] == "ASK":
            publication = {"action": "ASK", "question": decision["question"], "question_sha256": digest_text(decision["question"]), "reason": None}; final_outcome = "PUBLISHED_ASK"; validation = {"status": "PASSED", "stage": "grounding_v9b", "reason_codes": []}
        else:
            kind = payload["action"]; publication = {"action": kind, "question": None, "question_sha256": None, "reason": payload["reason"]}; final_outcome = kind; validation = {"status": "NOT_APPLICABLE", "stage": None, "reason_codes": []}
        outcome = build_outcome(execution={"status": "SUCCEEDED", "completed_stage": "publication", "error": None}, generation=_generation(payload, raw_document), validation=validation, publication=publication, final_outcome=final_outcome, lineage={"request_id": request["request_id"], "context_id": context["context_id"], "response_sha256": sha(output_root / "response.json")})
        writer(output_root / "outcome.json", outcome)
        writer(output_root / "commit.json", {"schema_version": "1.0", "contract_version": "dialoguevpr-visual-worker-commit-v12", "status": "committed", "response_sha256": sha(output_root / "response.json"), "raw_output_sha256": sha(output_root / "raw-output.json"), "audit_sidecar_sha256": sha(output_root / "audit-sidecar.json"), "telemetry_sha256": sha(output_root / "telemetry.json"), "outcome_sha256": sha(output_root / "outcome.json"), "automatic_retries": 0})
        return {"status": "published", "decision": decision, "outcome": outcome}
    except EXPECTED_REJECTIONS as error:
        reasons = list(getattr(error, "reasons", ())) or [f"{type(error).__name__}:{str(error)[:500]}"]
        failure = {"status": "validation_rejected", "error_type": type(error).__name__, "error_message": str(error)[:1000], "failure_stage": "post_raw_persistence_validation", "raw_output_preserved": True, "automatic_retries": 0, "fallback_executed": False, "automatic_repair_attempted": False, "reasons": reasons}
        writer(output_root / "failure.json", failure); recorder.finish(status="failed", error_type=type(error).__name__, error_message=str(error))
        outcome = build_outcome(execution={"status": "SUCCEEDED", "completed_stage": "generation", "error": None}, generation=_generation(payload, raw_document), validation={"status": "REJECTED", "stage": "grounding_v9b", "reason_codes": reasons}, publication={"action": "NONE", "question": None, "question_sha256": None, "reason": None}, final_outcome="VALIDATION_REJECTED", lineage={"request_id": request["request_id"], "context_id": context["context_id"], "failure_sha256": sha(output_root / "failure.json")})
        writer(output_root / "outcome.json", outcome)
        return {"status": "validation_rejected", "decision": None, "outcome": outcome}
    except Exception as error:
        failure = {"status": "failed", "error_type": type(error).__name__, "error_message": str(error)[:1000], "failure_stage": "post_raw_persistence_technical", "raw_output_preserved": True, "automatic_retries": 0, "fallback_executed": False, "automatic_repair_attempted": False, "reasons": []}
        writer(output_root / "failure.json", failure); recorder.finish(status="failed", error_type=type(error).__name__, error_message=str(error))
        outcome = build_outcome(execution={"status": "FAILED", "completed_stage": recorder.document.get("completed_stage"), "error": failure}, generation=_generation(payload, raw_document), validation={"status": "NOT_RUN", "stage": failure["failure_stage"], "reason_codes": []}, publication={"action": "NONE", "question": None, "question_sha256": None, "reason": None}, final_outcome="TECHNICAL_FAILURE", lineage={"request_id": request["request_id"], "context_id": context["context_id"], "failure_sha256": sha(output_root / "failure.json")})
        writer(output_root / "outcome.json", outcome)
        raise
