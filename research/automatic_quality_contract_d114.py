"""Contrato D114: observaciones técnicas del modelo y decisión derivada por host."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator

from research.visual_signal_infrastructure_d1131 import DimensionOutcome


DEFECTS = ("BLUR", "UNDEREXPOSED", "OVEREXPOSED", "LOW_CONTRAST", "OCCLUDED", "OBSTRUCTED_LENS", "SEVERE_ARTIFACTS")
SEVERITIES = ("NONE", "LIMITED", "SEVERE", "UNKNOWN")
OBSERVABILITY = ("FULL", "PARTIAL", "NONE", "UNKNOWN")
RAW_LIMIT = 512


class AutomaticQualityContractError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message);self.code=code


def load_schema(path: Path) -> dict[str, Any]:
    value=json.loads(path.read_text(encoding="utf-8"));Draft202012Validator.check_schema(value);return value


def quality_observation_prompt() -> str:
    return (
        "Evalúa únicamente defectos técnicos visibles de esta fotografía. No recibes descripción, candidato, "
        "coordenadas, geometría, ranking, score ni ground truth. Devuelve solo JSON estricto con: "
        "defects (lista única de BLUR, UNDEREXPOSED, OVEREXPOSED, LOW_CONTRAST, OCCLUDED, "
        "OBSTRUCTED_LENS, SEVERE_ARTIFACTS; máximo 4), severity (NONE, LIMITED, SEVERE, UNKNOWN) y "
        "observability (FULL, PARTIAL, NONE, UNKNOWN). No emitas una decisión. NONE requiere defects vacío. "
        "LIMITED o SEVERE requieren algún defecto. Observability NONE requiere severity SEVERE. "
        "Un defecto leve puede ser LIMITED si la escena sigue siendo reconocible. Sin markdown ni explicación."
    )


def parse_observation(raw: str, schema: Mapping[str, Any], *, termination_reason: str = "eos") -> dict[str, Any]:
    if termination_reason not in {"eos", "stop_token"}:raise AutomaticQualityContractError("max_tokens_termination" if termination_reason=="max_new_tokens" else "generation_termination_error", "terminación no aceptada")
    if len(raw)>RAW_LIMIT:raise AutomaticQualityContractError("raw_output_too_long", "salida excede límite")
    if raw!=raw.strip() or raw.startswith("```"):raise AutomaticQualityContractError("strict_json_error", "salida no es JSON estricto")
    try:value=json.loads(raw)
    except json.JSONDecodeError as error:raise AutomaticQualityContractError("strict_json_error", "JSON inválido") from error
    errors=list(Draft202012Validator(schema).iter_errors(value))
    if errors:raise AutomaticQualityContractError("json_schema_error", errors[0].message)
    if not isinstance(value,dict) or set(value)!={"defects","severity","observability"}:raise AutomaticQualityContractError("contract_invariant_error", "objeto no canónico")
    return {"defects":sorted(value["defects"]),"severity":value["severity"],"observability":value["observability"]}


def derive_quality_outcome(observation: Mapping[str, Any]) -> DimensionOutcome:
    defects=observation["defects"];severity=observation["severity"];observability=observation["observability"]
    if severity=="SEVERE":return DimensionOutcome("technical_quality","FAIL","reject")
    if not defects and severity=="NONE" and observability=="FULL":return DimensionOutcome("technical_quality","PASS","acceptable")
    if severity=="UNKNOWN" or observability=="UNKNOWN":reason="model_uncertain"
    elif observability=="PARTIAL":reason="partial_observability"
    elif severity=="LIMITED":reason="nonsevere_defect_observed"
    else:reason="quality_not_proven"
    return DimensionOutcome("technical_quality","ABSTAIN",None,abstention_reason=reason)


def process_raw_observation(raw: str, schema: Mapping[str, Any], *, termination_reason: str = "eos") -> tuple[dict[str, Any] | None, DimensionOutcome]:
    try:observation=parse_observation(raw,schema,termination_reason=termination_reason);return observation,derive_quality_outcome(observation)
    except AutomaticQualityContractError as error:return None,DimensionOutcome("technical_quality","ERROR",None,error_code=error.code)
