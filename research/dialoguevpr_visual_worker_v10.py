"""Finalización V10: raw-first V8 con gate de grounding perceptual V8."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from jsonschema import Draft202012Validator

from research.dialoguevpr_visual_contract_v6 import audit_sidecar_v6, materialize_v6
from research.dialoguevpr_visual_grounding_v8 import validate_grounding_v8
from research.dialoguevpr_visual_worker_v8 import persist_raw_v8, sha
from research.visual_question_telemetry_v1 import write_json_atomic


def finalize_generated_v10(*, output_root: Path, raw: str, output_tokens: int, maximum_new_tokens: int, termination_reason: str, identity: Mapping[str, Any], request: Mapping[str, Any], context: Mapping[str, Any], history: Sequence[Mapping[str, Any]], aliases: Mapping[str, Any], schema: Mapping[str, Any], model: Mapping[str, Any], recorder, writer: Callable = write_json_atomic) -> dict[str, Any]:
    if context.get("history") != list(history):
        raise ValueError("history/context divergente")
    try:
        persist_raw_v8(output_root=output_root, raw=raw, output_tokens=output_tokens, maximum_new_tokens=maximum_new_tokens, termination_reason=termination_reason, identity=identity, writer=writer)
    except Exception as error:
        try:
            write_json_atomic(output_root / "failure.json", {"status": "failed", "error_type": type(error).__name__, "error_message": str(error)[:1000], "failure_stage": "raw_persistence", "raw_output_preserved": False, "automatic_retries": 0, "fallback_executed": False, "automatic_repair_attempted": False})
        except Exception:
            pass
        raise
    try:
        payload = json.loads(raw)
        Draft202012Validator(schema).validate(payload)
        grounding = validate_grounding_v8(payload, aliases, history)
        decision = materialize_v6(payload, aliases, model, history)
        audit = audit_sidecar_v6(payload, decision)
        audit["context_id"] = context["context_id"]
        audit["history_sha256"] = hashlib.sha256(json.dumps(list(history), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        audit["grounding_v8"] = grounding
        audit["perceptual_validation_required"] = payload["action"] == "ASK"
        writer(output_root / "audit-sidecar.json", audit)
        response = {"schema_version": "1.0", "contract_version": "dialoguevpr-qwen3-vl-visual-worker-response-v10", "request_id": request["request_id"], "context_id": context["context_id"], "raw_output_sha256": hashlib.sha256(raw.encode()).hexdigest(), "decision": decision, "generation": {"output_tokens": output_tokens, "maximum_new_tokens": maximum_new_tokens, "termination_reason": termination_reason}, "automatic_retries": 0}
        writer(output_root / "response.json", response)
        recorder.finish(status="completed")
        writer(output_root / "commit.json", {"schema_version": "1.0", "contract_version": "dialoguevpr-visual-worker-commit-v10", "status": "committed", "response_sha256": sha(output_root / "response.json"), "raw_output_sha256": sha(output_root / "raw-output.json"), "audit_sidecar_sha256": sha(output_root / "audit-sidecar.json"), "telemetry_sha256": sha(output_root / "telemetry.json"), "automatic_retries": 0})
        return decision
    except Exception as error:
        try:
            recorder.finish(status="failed", error_type=type(error).__name__, error_message=str(error))
        finally:
            writer(output_root / "failure.json", {"status": "failed", "error_type": type(error).__name__, "error_message": str(error)[:1000], "failure_stage": "post_raw_persistence_validation", "raw_output_preserved": (output_root / "raw-output.json").is_file(), "automatic_retries": 0, "fallback_executed": False, "automatic_repair_attempted": False, "reasons": list(getattr(error, "reasons", ()))})
        raise
