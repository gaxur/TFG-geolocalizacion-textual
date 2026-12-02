"""Contrato visual grounded para proponer descripciones NDEV-SYN-V1."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Mapping

from jsonschema import Draft202012Validator

from research.visual_question_telemetry_v1 import write_json_atomic

MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
MODEL_SNAPSHOT_SHA256 = "c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe"
POLICY_ID = "ndev_syn_visual_annotation_v1"
POLICY_VERSION = "1.0.0"
PROMPT_VERSION = "ndev-syn-visual-annotation-es-v1"
STATUSES = ("OBSERVED", "AMBIGUOUS", "NOT_VERIFIABLE")
CATEGORIES = (
    "road_geometry",
    "intersection",
    "facade_or_building",
    "square_or_open_space",
    "stairs_or_slope",
    "permanent_urban_structure",
    "other_stable_feature",
)
REGIONS = ("whole_scene", "foreground", "background", "left", "center", "right", "upper", "lower")
FORBIDDEN_PUBLIC = (
    "mapillary", "imagen", "fotografía", "foto", "cámara", "coordenada",
    "candidate", "candidato", "ranking", "score", "gt", "ndev-syn",
)
TEMPORARY = (
    "vehículo", "coche", "autobús", "moto", "bicicleta", "peatón", "persona",
    "sombra", "sol", "nube", "lluvia", "tiempo", "iluminación", "tráfico",
)


class NdevSynVisualError(ValueError):
    def __init__(self, message: str, reasons: list[str] | None = None):
        self.reasons = reasons or [message]
        super().__init__(message)


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def annotation_schema() -> dict[str, Any]:
    observation = {
        "type": "object",
        "additionalProperties": False,
        "required": ["claim_id", "status", "category", "text_es", "permanent", "grounding"],
        "properties": {
            "claim_id": {"type": "string", "pattern": "^C[1-8]$"},
            "status": {"enum": list(STATUSES)},
            "category": {"enum": list(CATEGORIES)},
            "text_es": {"type": "string", "minLength": 4, "maxLength": 180},
            "permanent": {"type": "boolean"},
            "grounding": {
                "type": "object",
                "additionalProperties": False,
                "required": ["image_alias", "region", "visual_basis_es"],
                "properties": {
                    "image_alias": {"const": "ESCENA"},
                    "region": {"enum": list(REGIONS)},
                    "visual_basis_es": {"type": "string", "minLength": 4, "maxLength": 180},
                },
            },
        },
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "oneOf": [
            {
                "type": "object",
                "additionalProperties": False,
                "required": ["status", "observations", "description_es", "description_claim_ids", "limitations_es"],
                "properties": {
                    "status": {"const": "PROPOSED"},
                    "observations": {"type": "array", "minItems": 2, "maxItems": 3, "items": observation},
                    "description_es": {"type": "string", "minLength": 35, "maxLength": 420},
                    "description_claim_ids": {"type": "array", "minItems": 2, "maxItems": 6, "uniqueItems": True, "items": {"type": "string", "pattern": "^C[1-8]$"}},
                    "limitations_es": {"type": "array", "maxItems": 2, "items": {"type": "string", "minLength": 4, "maxLength": 120}},
                },
            },
            {
                "type": "object",
                "additionalProperties": False,
                "required": ["status", "observations", "reason_es", "limitations_es"],
                "properties": {
                    "status": {"const": "INSUFFICIENT_EVIDENCE"},
                    "observations": {"type": "array", "maxItems": 3, "items": observation},
                    "reason_es": {"type": "string", "minLength": 8, "maxLength": 240},
                    "limitations_es": {"type": "array", "minItems": 1, "maxItems": 2, "items": {"type": "string", "minLength": 4, "maxLength": 120}},
                },
            },
        ],
    }


def build_prompt() -> str:
    return """Devuelve solo JSON válido sobre la escena. Usa como máximo 3 observaciones breves.
Cada observación: claim_id C1..C3, status OBSERVED/AMBIGUOUS/NOT_VERIFIABLE, category, text_es, permanent y grounding {image_alias:"ESCENA", region, visual_basis_es}.
Prioriza rasgos permanentes: vía, cruce, fachada, edificio, plaza, escalera, desnivel o estructura. Excluye vehículos, personas, sombras, luz, meteorología y objetos temporales. No deduzcas nombres, funciones, materiales, relaciones o ausencias no comprobables.
Con 2 o más claims OBSERVED permanentes devuelve status PROPOSED, description_es natural y breve, description_claim_ids y hasta 2 limitations_es. La descripción usa solo esos claims, conserva ambigüedad natural y no menciona foto, cámara, Mapillary, IDs, coordenadas, celdas, ranking, score o GT.
Si no basta, devuelve status INSUFFICIENT_EVIDENCE, observations, reason_es y limitations_es. Nunca conviertas AMBIGUOUS/NOT_VERIFIABLE en certeza. Sin markdown ni texto adicional. Cierra siempre el objeto JSON antes del límite."""


def _clean_text(text: Any) -> str:
    return " ".join(str(text).split())


def validate_annotation(payload: Mapping[str, Any]) -> dict[str, Any]:
    errors = sorted(Draft202012Validator(annotation_schema()).iter_errors(payload), key=lambda row: list(row.path))
    if errors:
        raise NdevSynVisualError("schema inválido", [f"schema:{errors[0].message}"])
    observations = list(payload["observations"])
    ids = [row["claim_id"] for row in observations]
    reasons: list[str] = []
    if len(ids) != len(set(ids)):
        reasons.append("duplicate_claim_id")
    for row in observations:
        text = _clean_text(row["text_es"])
        basis = _clean_text(row["grounding"]["visual_basis_es"])
        if row["status"] != "OBSERVED" and row["permanent"]:
            reasons.append(f"{row['claim_id']}:uncertain_marked_permanent")
        if any(token in text.casefold() for token in TEMPORARY) and row["permanent"]:
            reasons.append(f"{row['claim_id']}:temporary_marked_permanent")
        if not basis or basis.casefold() == text.casefold():
            reasons.append(f"{row['claim_id']}:grounding_not_explanatory")
    if payload["status"] == "PROPOSED":
        description = _clean_text(payload["description_es"])
        used = set(payload["description_claim_ids"])
        by_id = {row["claim_id"]: row for row in observations}
        if any(claim_id not in by_id for claim_id in used):
            reasons.append("description_unknown_claim")
        if any(by_id[claim_id]["status"] != "OBSERVED" or not by_id[claim_id]["permanent"] for claim_id in used if claim_id in by_id):
            reasons.append("description_uses_unconfirmed_claim")
        if len(used) < 2:
            reasons.append("description_too_few_grounded_claims")
        if any(token in description.casefold() for token in FORBIDDEN_PUBLIC):
            reasons.append("description_internal_leak")
        if any(token in description.casefold() for token in TEMPORARY):
            reasons.append("description_temporary_feature")
        if re.search(r"\b(?:NDEV|MADP|C[1-8])\b", description, re.IGNORECASE):
            reasons.append("description_identifier_leak")
    if reasons:
        raise NdevSynVisualError("anotación visual rechazada", sorted(set(reasons)))
    normalized = json.loads(json.dumps(payload, ensure_ascii=False))
    if payload["status"] == "PROPOSED":
        normalized["description_es"] = _clean_text(payload["description_es"])
        normalized["description_sha256"] = hashlib.sha256(normalized["description_es"].encode()).hexdigest()
    normalized["annotation_id"] = "ndev-syn-annotation-sha256-" + digest(normalized)
    normalized["human_review_required"] = True
    normalized["approved"] = False
    return normalized


def review_schema() -> dict[str, Any]:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "additionalProperties": False,
        "required": ["query_id", "annotation_sha256", "reviewer", "reviewed_at_utc", "claim_decisions", "description_decision", "notes_es"],
        "properties": {
            "query_id": {"type": "string", "pattern": "^NDEV-SYN-00[1-6]$"},
            "annotation_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
            "reviewer": {"type": "string", "minLength": 2},
            "reviewed_at_utc": {"type": "string", "format": "date-time"},
            "claim_decisions": {"type": "array", "minItems": 1, "maxItems": 8, "items": {"type": "object", "additionalProperties": False, "required": ["claim_id", "decision", "reason_es"], "properties": {"claim_id": {"type": "string", "pattern": "^C[1-8]$"}, "decision": {"enum": ["accept", "ambiguous", "reject"]}, "reason_es": {"type": ["string", "null"], "maxLength": 240}}}},
            "description_decision": {"enum": ["approve", "reject", "insufficient_evidence"]},
            "notes_es": {"type": ["string", "null"], "maxLength": 500},
        },
    }


def finalize_raw_annotation(
    *,
    output_root: Path,
    query_id: str,
    raw: str,
    output_tokens: int,
    maximum_new_tokens: int,
    termination_reason: str,
    image_sha256: str,
    writer=write_json_atomic,
) -> dict[str, Any]:
    if output_root.exists():
        raise NdevSynVisualError("output preexistente")
    output_root.mkdir(parents=True)
    raw_document = {
        "schema_version": "1.0",
        "contract_version": "ndev-syn-visual-raw-output-v1",
        "query_id": query_id,
        "raw": raw,
        "raw_sha256": hashlib.sha256(raw.encode()).hexdigest(),
        "image_sha256": image_sha256,
        "output_tokens": output_tokens,
        "maximum_new_tokens": maximum_new_tokens,
        "termination_reason": termination_reason,
        "stage": "generated_before_any_parse_or_validation",
        "automatic_retries": 0,
        "fallback_executed": False,
    }
    writer(output_root / "raw-output.json", raw_document)
    try:
        payload = json.loads(raw)
        annotation = validate_annotation(payload)
        proposal = {
            "schema_version": "1.0",
            "contract_version": "ndev-syn-visual-description-proposal-v1",
            "query_id": query_id,
            "image_sha256": image_sha256,
            "raw_output_sha256": file_sha256(output_root / "raw-output.json"),
            "annotation": annotation,
            "review_status": "pending_independent_human_review",
            "approved": False,
            "eligible_for_dataset_freeze": False,
        }
        writer(output_root / "proposal.json", proposal)
        writer(output_root / "commit.json", {
            "schema_version": "1.0",
            "contract_version": "ndev-syn-visual-worker-commit-v1",
            "status": "committed_pending_review",
            "raw_output_sha256": file_sha256(output_root / "raw-output.json"),
            "proposal_sha256": file_sha256(output_root / "proposal.json"),
            "automatic_retries": 0,
        })
        return proposal
    except Exception as error:
        reasons = list(getattr(error, "reasons", ())) or [f"{type(error).__name__}:{str(error)[:500]}"]
        writer(output_root / "failure.json", {
            "schema_version": "1.0",
            "contract_version": "ndev-syn-visual-validation-failure-v1",
            "status": "validation_rejected",
            "query_id": query_id,
            "raw_output_preserved": True,
            "failure_stage": "post_raw_parse_or_grounding_validation",
            "reasons": reasons,
            "automatic_retries": 0,
            "fallback_executed": False,
            "automatic_repair_attempted": False,
        })
        raise


def build_review_package(*, campaign_root: Path, assets: Mapping[str, Any]) -> dict[str, Any]:
    by_query = {row["query_id"]: row for row in assets["assets"]}
    records = []
    available = sorted(path.name for path in campaign_root.glob("NDEV-SYN-*") if path.is_dir() and path.name in by_query)
    if not available:
        raise NdevSynVisualError("campaña sin resultados")
    for query_id in available:
        run_root = campaign_root / query_id
        proposal_path = run_root / "proposal.json"
        asset = by_query[query_id]
        if proposal_path.is_file():
            proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
            if proposal.get("image_sha256") != asset["sha256"] or proposal.get("approved") is not False:
                raise NdevSynVisualError(f"propuesta divergente: {query_id}")
            proposal_value, proposal_sha, failure_value, raw_sha = proposal["annotation"], file_sha256(proposal_path), None, proposal["raw_output_sha256"]
        else:
            raw_path, failure_path = run_root / "raw-output.json", run_root / "failure.json"
            if not raw_path.is_file() or not failure_path.is_file():
                raise NdevSynVisualError(f"resultado ausente: {query_id}")
            raw_document = json.loads(raw_path.read_text(encoding="utf-8")); failure_value = json.loads(failure_path.read_text(encoding="utf-8"))
            if raw_document.get("image_sha256") != asset["sha256"] or failure_value.get("raw_output_preserved") is not True:
                raise NdevSynVisualError(f"rechazo divergente: {query_id}")
            proposal_value, proposal_sha, raw_sha = None, None, file_sha256(raw_path)
        records.append({
            "query_id": query_id,
            "image": {key: asset[key] for key in ("logical_path", "sha256", "size_bytes", "license", "attribution", "source_page_url")},
            "proposal": proposal_value,
            "proposal_sha256": proposal_sha,
            "raw_output_sha256": raw_sha,
            "validation_failure": failure_value,
            "review": None,
        })
    package = {
        "schema_version": "1.0",
        "contract_version": "ndev-syn-visual-independent-review-package-v1",
        "dataset_id": "NDEV-SYN-V1",
        "instructions": {
            "inspect_original_pixels": True,
            "verify_each_claim_and_grounding": True,
            "model_output_is_not_approval": True,
            "description_changes_require_new_version": True,
            "ground_truth_available": False,
        },
        "review_schema": review_schema(),
        "records": records,
        "status": "PENDING_INDEPENDENT_HUMAN_REVIEW" if all(row["proposal"] is not None for row in records) else "REJECTED_OUTPUTS_DIAGNOSTIC_REVIEW_ONLY",
    }
    package["package_id"] = "ndev-syn-review-package-sha256-" + digest(package)
    return package
