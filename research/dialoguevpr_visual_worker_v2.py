"""Publicación fail-closed del output visual V2, preservando raw antes del parse."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator

from research.dialoguevpr_qwen3_vl_visual_questions_v1 import materialize_decision
from research.visual_question_telemetry_v1 import write_json_atomic


def termination_reason(*, output_tokens: int, maximum_new_tokens: int, final_token_id: int | None,
                       stop_token_ids: tuple[int, ...]) -> str:
    if final_token_id in stop_token_ids:
        return "stop_token"
    if output_tokens >= maximum_new_tokens:
        return "max_new_tokens"
    return "other"


def preserve_raw_output(*, output_root: Path, raw: str, output_tokens: int, maximum_new_tokens: int,
                        reason: str, identity: Mapping[str, Any]) -> dict[str, Any]:
    document = {
        "schema_version": "1.0",
        "contract_version": "dialoguevpr-qwen3-vl-visual-raw-output-v2",
        "raw_output": raw,
        "raw_output_sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "output_tokens": output_tokens,
        "maximum_new_tokens": maximum_new_tokens,
        "termination_reason": reason,
        "stage": "generated_before_parse",
        "identity": dict(identity),
        "automatic_retries": 0,
        "valid_question_published": False,
        "automatic_repair_attempted": False,
    }
    write_json_atomic(output_root / "raw-output.json", document)
    return document


def process_raw_output(*, output_root: Path, raw: str, output_tokens: int, maximum_new_tokens: int,
                       reason: str, identity: Mapping[str, Any], schema: Mapping[str, Any],
                       context: Mapping[str, Any], aliases: Mapping[str, Any], model: Mapping[str, Any]) -> dict[str, Any]:
    preserve_raw_output(output_root=output_root, raw=raw, output_tokens=output_tokens,
                        maximum_new_tokens=maximum_new_tokens, reason=reason, identity=identity)
    payload = json.loads(raw)
    Draft202012Validator(schema).validate(payload)
    return materialize_decision(payload, context, aliases, model)
