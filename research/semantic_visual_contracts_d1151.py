"""Contratos D115.1: observaciones visuales y mappings host conservadores."""
from __future__ import annotations

import json
import hashlib
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator

from research.visual_signal_infrastructure_d1131 import DimensionOutcome
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes


RELEVANCE_KEYS = {"stable_environment_visible", "usable_urban_context", "transient_content_dominance", "observability"}
SUITABILITY_KEYS = {"scene_context_scope", "frame_coverage", "observability"}
CONTEXT_KEYS = {"association_ref", "association_mode", "geometry_gate", "ambiguity_gate", "geometry_source_sha256"}
RAW_LIMIT = 512
FORBIDDEN_CONTEXT_KEYS = {"latitude", "longitude", "coordinates", "polygon", "address", "place_name", "osm_id", "osm_tags", "query", "query_text", "description", "rank", "score", "ground_truth", "candidate_id", "image_id", "heading", "bearing", "distance_m"}


class SemanticVisualContractError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def load_schema(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(value)
    return value


def relevance_prompt() -> str:
    return (
        "Evalúa solo evidencia visual intrínseca de esta fotografía, sin inferir lugar, ciudad, candidato o ubicación. "
        "Determina si se observa contexto urbano exterior estable e inspeccionable: edificios, trazado de calle, "
        "infraestructura fija o estructura persistente del espacio público. Personas, coches, clima, sombras y señales "
        "temporales no prueban relevancia estable. Devuelve solo JSON estricto con stable_environment_visible "
        "(YES, NO, UNCERTAIN), usable_urban_context (SUFFICIENT, LIMITED, ABSENT, UNCERTAIN), "
        "transient_content_dominance (NONE, PARTIAL, DOMINANT, UNCERTAIN) y observability "
        "(FULL, PARTIAL, NONE, UNKNOWN). No emitas decisión, confianza, texto libre ni identidad geográfica."
    )


def suitability_prompt(context: Mapping[str, Any]) -> str:
    validate_association_context(context)
    return (
        "Evalúa solo si la fotografía ofrece una vista amplia e interpretable como evidencia visual bajo una asociación "
        "externa ya establecida. No verifiques ni infieras ubicación, celda, dirección, candidato o correspondencia "
        "geográfica. El contexto abstracto es association_mode=" + context["association_mode"] + 
        ", geometry_gate=" + context["geometry_gate"] +
        ". Esos gates no prueban soporte visual. Devuelve solo JSON estricto con scene_context_scope "
        "(BROAD, LOCALIZED, ABSENT, UNCERTAIN), frame_coverage (SUFFICIENT, LIMITED, INSUFFICIENT, UNCERTAIN) "
        "y observability (FULL, PARTIAL, NONE, UNKNOWN). No emitas decisión, confianza, identidad ni hechos geográficos."
    )


def _reject_forbidden(value: Any) -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            if str(key).casefold() in FORBIDDEN_CONTEXT_KEYS:
                raise SemanticVisualContractError("forbidden_context", f"campo prohibido: {key}")
            _reject_forbidden(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _reject_forbidden(item)


def validate_association_context(context: Mapping[str, Any]) -> None:
    _reject_forbidden(context)
    if set(context) != CONTEXT_KEYS:
        raise SemanticVisualContractError("association_context_error", "contexto de asociación no canónico")
    if not isinstance(context["association_ref"], str) or len(context["association_ref"]) != 13 or not context["association_ref"].startswith("A"):
        raise SemanticVisualContractError("association_context_error", "association_ref inválido")
    if context["association_mode"] not in {"STRICT_INTERIOR", "PROXY_EXTERIOR"} or context["geometry_gate"] not in {"SUPPORTED", "LIMITED", "NOT_PASSING"} or context["ambiguity_gate"] not in {"UNIQUE", "NOT_UNIQUE_OR_UNKNOWN"}:
        raise SemanticVisualContractError("association_context_error", "enum de asociación inválido")
    value = context["geometry_source_sha256"]
    if not isinstance(value, str) or len(value) != 64 or not set(value) <= set("0123456789abcdef"):
        raise SemanticVisualContractError("association_context_error", "hash geométrico inválido")


def relevance_task_payload(*, image_sha256: str, evaluator_identity: Mapping[str, Any], schema_sha256: str, prompt_sha256: str, generation_sha256: str, preprocessing_sha256: str, policy_sha256: str) -> dict[str, Any]:
    return {"contract_version": "d1151-relevance-task-v1", "image_sha256": image_sha256, "dimension": "stable_urban_relevance", "evaluator_identity": dict(evaluator_identity), "schema_sha256": schema_sha256, "prompt_sha256": prompt_sha256, "generation_sha256": generation_sha256, "preprocessing_sha256": preprocessing_sha256, "policy_sha256": policy_sha256}


def representativeness_task_payload(*, image_sha256: str, evaluator_identity: Mapping[str, Any], schema_sha256: str, prompt_sha256: str, generation_sha256: str, preprocessing_sha256: str, policy_sha256: str, context: Mapping[str, Any]) -> dict[str, Any]:
    validate_association_context(context)
    return {"contract_version": "d1151-representativeness-task-v1", "image_sha256": image_sha256, "dimension": "cell_representativeness", "association_context": dict(context), "association_context_sha256": hashlib.sha256(canonical_bytes(context)).hexdigest(), "evaluator_identity": dict(evaluator_identity), "schema_sha256": schema_sha256, "prompt_sha256": prompt_sha256, "generation_sha256": generation_sha256, "preprocessing_sha256": preprocessing_sha256, "policy_sha256": policy_sha256}


def task_id(payload: Mapping[str, Any]) -> str:
    prefix = "d1151-relevance-task" if payload.get("dimension") == "stable_urban_relevance" else "d1151-representativeness-task"
    return prefix + "-sha256-" + hashlib.sha256(canonical_bytes(payload)).hexdigest()


def build_association_prediction(*, candidate_ref: str, image_ref: str, image_sha256: str, context: Mapping[str, Any], outcome: DimensionOutcome, evaluator_identity: Mapping[str, Any], task_payload: Mapping[str, Any], source: str, cache_entry_sha256: str) -> dict[str, Any]:
    validate_association_context(context)
    if outcome.dimension != "cell_representativeness" or outcome.decision == "NOT_IMPLEMENTED" or source not in {"executed", "cache"}:
        raise SemanticVisualContractError("association_prediction_error", "outcome/source association-aware inválido")
    context_sha = hashlib.sha256(canonical_bytes(context)).hexdigest()
    if task_payload.get("association_context_sha256") != context_sha:
        raise SemanticVisualContractError("association_prediction_error", "task/context divergen")
    document = {"schema_version": "1.0", "contract_version": "d1151-association-prediction-v1", "prediction_id": "", "task_id": task_id(task_payload), "candidate_ref": candidate_ref, "image_ref": image_ref, "image_sha256": image_sha256, "association_context_sha256": context_sha, "dimension": outcome.dimension, "decision": outcome.decision, "predicted_label": outcome.predicted_label, "abstention_reason": outcome.abstention_reason, "error_code": outcome.error_code, "evaluator_identity": dict(evaluator_identity), "source": source, "cache_entry_sha256": cache_entry_sha256}
    document["prediction_id"] = "d1151-association-prediction-sha256-" + hashlib.sha256(canonical_bytes({key: value for key, value in document.items() if key != "prediction_id"})).hexdigest()
    return document


def parse_strict_observation(raw: str, schema: Mapping[str, Any], *, expected_keys: set[str], termination_reason: str = "eos") -> dict[str, Any]:
    if termination_reason not in {"eos", "stop_token"}:
        raise SemanticVisualContractError("max_tokens_termination" if termination_reason == "max_new_tokens" else "generation_termination_error", "terminación no aceptada")
    if len(raw) > RAW_LIMIT:
        raise SemanticVisualContractError("raw_output_too_long", "salida excede límite")
    if raw != raw.strip() or raw.startswith("```"):
        raise SemanticVisualContractError("strict_json_error", "salida no es JSON estricto")
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as error:
        raise SemanticVisualContractError("strict_json_error", "JSON inválido") from error
    errors = list(Draft202012Validator(schema).iter_errors(value))
    if errors:
        raise SemanticVisualContractError("json_schema_error", errors[0].message)
    if not isinstance(value, dict) or set(value) != expected_keys:
        raise SemanticVisualContractError("contract_invariant_error", "objeto no canónico")
    return {key: value[key] for key in sorted(expected_keys)}


def derive_relevance_outcome(observation: Mapping[str, Any]) -> DimensionOutcome:
    visible, context, transient, observable = (observation["stable_environment_visible"], observation["usable_urban_context"], observation["transient_content_dominance"], observation["observability"])
    if visible == "NO" and context == "ABSENT" and observable == "FULL":
        return DimensionOutcome("stable_urban_relevance", "FAIL", "irrelevant")
    if visible == "YES" and context == "SUFFICIENT" and transient in {"NONE", "PARTIAL"} and observable == "FULL":
        return DimensionOutcome("stable_urban_relevance", "PASS", "relevant_stable_environment")
    return DimensionOutcome("stable_urban_relevance", "ABSTAIN", None, abstention_reason="relevance_not_proven")


def derive_representativeness_outcome(observation: Mapping[str, Any], context: Mapping[str, Any]) -> DimensionOutcome:
    validate_association_context(context)
    scope, coverage, observable = observation["scene_context_scope"], observation["frame_coverage"], observation["observability"]
    if context["geometry_gate"] == "NOT_PASSING":
        return DimensionOutcome("cell_representativeness", "ABSTAIN", None, abstention_reason="geometry_not_passing")
    if context["association_mode"] == "PROXY_EXTERIOR":
        return DimensionOutcome("cell_representativeness", "ABSTAIN", None, abstention_reason="proxy_exterior_not_visually_grounded")
    if scope == "ABSENT" and coverage == "INSUFFICIENT" and observable == "FULL":
        return DimensionOutcome("cell_representativeness", "FAIL", "not_representative")
    if scope == "BROAD" and coverage == "SUFFICIENT" and observable == "FULL" and context["association_mode"] == "STRICT_INTERIOR" and context["geometry_gate"] in {"SUPPORTED", "LIMITED"}:
        return DimensionOutcome("cell_representativeness", "PASS", "representative")
    return DimensionOutcome("cell_representativeness", "ABSTAIN", None, abstention_reason="representativeness_not_proven")


def process_relevance_raw(raw: str, schema: Mapping[str, Any], *, termination_reason: str = "eos") -> tuple[dict[str, Any] | None, DimensionOutcome]:
    try:
        observation = parse_strict_observation(raw, schema, expected_keys=RELEVANCE_KEYS, termination_reason=termination_reason)
        return observation, derive_relevance_outcome(observation)
    except SemanticVisualContractError as error:
        return None, DimensionOutcome("stable_urban_relevance", "ERROR", None, error_code=error.code)


def process_representativeness_raw(raw: str, schema: Mapping[str, Any], context: Mapping[str, Any], *, termination_reason: str = "eos") -> tuple[dict[str, Any] | None, DimensionOutcome]:
    try:
        validate_association_context(context)
        observation = parse_strict_observation(raw, schema, expected_keys=SUITABILITY_KEYS, termination_reason=termination_reason)
        return observation, derive_representativeness_outcome(observation, context)
    except SemanticVisualContractError as error:
        return None, DimensionOutcome("cell_representativeness", "ERROR", None, error_code=error.code)
