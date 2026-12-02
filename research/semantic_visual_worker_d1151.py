"""Persistencia terminal inyectable para evaluadores semánticos D115.1."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Mapping

from research.semantic_visual_contracts_d1151 import build_association_prediction, process_relevance_raw, process_representativeness_raw
from research.visual_signal_infrastructure_d1131 import build_prediction, digest, file_sha256
from research.visual_question_telemetry_v1 import write_json_atomic


RAW_LIMIT = 512


def process_semantic_generation(*, dimension: str, raw: str, output_tokens: int, max_new_tokens: int, termination_reason: str, decoder_metrics: Mapping[str, Any], candidate_id: str, image_id: str, image_sha256: str, schema: Mapping[str, Any], evaluator, output_root: Path, association_context: Mapping[str, Any] | None = None, association_task_payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
    if dimension not in {"stable_urban_relevance", "cell_representativeness"}:
        raise ValueError("dimensión semántica D115.1 inválida")
    if output_root.exists():
        raise ValueError("output root D115.1 usado")
    output_root.mkdir(parents=True)
    if dimension == "stable_urban_relevance":
        if association_context is not None:
            raise ValueError("relevance no admite contexto de asociación")
        observation, outcome = process_relevance_raw(raw, schema, termination_reason=termination_reason)
    else:
        if association_context is None:
            raise ValueError("representativeness requiere contexto de asociación")
        observation, outcome = process_representativeness_raw(raw, schema, association_context, termination_reason=termination_reason)
    diagnostic = {"schema_version": "1.0", "contract_version": "d1151-semantic-generation-diagnostic-v1", "dimension": dimension, "raw_output": raw[:RAW_LIMIT], "raw_output_sha256": hashlib.sha256(raw.encode()).hexdigest(), "raw_output_truncated_for_persistence": len(raw) > RAW_LIMIT, "persisted_characters": min(len(raw), RAW_LIMIT), "output_tokens": output_tokens, "maximum_new_tokens": max_new_tokens, "termination_reason": termination_reason, "structured_decoder": {"engine": "xgrammar", "metrics": dict(decoder_metrics)}, "association_context_sha256": digest(association_context) if association_context is not None else None, "validation": {"strict_json": observation is not None, "json_schema": observation is not None, "contract_invariants": observation is not None, "host_mapping": True, "error_code": outcome.error_code}, "automatic_retry": False}
    write_json_atomic(output_root / "diagnostic.json", diagnostic)
    if observation is not None:
        write_json_atomic(output_root / "observation.json", {"schema_version": "1.0", "contract_version": "d1151-semantic-observation-normalized-v1", "dimension": dimension, "observation": observation, "observation_sha256": digest(observation)})
    if dimension == "stable_urban_relevance":
        prediction = build_prediction(candidate_id=candidate_id, image_id=image_id, image_sha256=image_sha256, outcome=outcome, evaluator=evaluator, source="executed", cache_entry_sha256="0" * 64)
    else:
        if association_task_payload is None:
            raise ValueError("representativeness requiere task payload association-aware")
        prediction = build_association_prediction(candidate_ref=candidate_id, image_ref=image_id, image_sha256=image_sha256, context=association_context, outcome=outcome, evaluator_identity=evaluator, task_payload=association_task_payload, source="executed", cache_entry_sha256="0" * 64)
    write_json_atomic(output_root / "prediction.json", prediction)
    commit = {"schema_version": "1.0", "contract_version": "d1151-semantic-worker-commit-v1", "status": "committed", "dimension": dimension, "diagnostic_sha256": file_sha256(output_root / "diagnostic.json"), "observation_sha256": file_sha256(output_root / "observation.json") if (output_root / "observation.json").exists() else None, "prediction_sha256": file_sha256(output_root / "prediction.json"), "decision": outcome.decision, "automatic_retry": False}
    write_json_atomic(output_root / "commit.json", commit)
    return {"observation": observation, "outcome": outcome.as_dict(), "commit": commit}
