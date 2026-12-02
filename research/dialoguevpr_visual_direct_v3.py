"""Direct V3: comparación libre de grupos panorámicos multimodales."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator

POLICY_ID = "dialoguevpr_visual_direct_v3"
POLICY_VERSION = "3.0.0-experimental"
PROMPT_VERSION = "dialoguevpr-direct-v3-candidate-groups-es-v1"
NEUTRAL = "No puedo determinarlo"
ACTIONS = ("ASK", "STOP", "ABSTAIN")
REASONS = (
    "NONE",
    "NO_RELIABLE_POSITIVE_DIFFERENCE",
    "INSUFFICIENT_VISUAL_COVERAGE",
    "AMBIGUOUS_OR_COEXISTENT_FEATURES",
    "PERSPECTIVE_UNRESOLVED",
    "GROUNDING_UNVERIFIABLE",
)
FORBIDDEN = re.compile(
    r"\b(imagen|imágenes|foto|fotografía|cámara|mapillary|candidato|ranking|rank|score|alias|ground truth|yaw)\b",
    re.I,
)
TEMPORARY = re.compile(
    r"\b(coche|vehículo|autobús|moto|bicicleta|peatón|persona|sombra|iluminación|clima|lluvia|obra|andamio|tienda|comercio|cartel|publicidad)\b",
    re.I,
)
ABSENCE = re.compile(r"\b(no hay|no tiene|sin [a-záéíóúñ]+|ausencia|carece de|no se ve)\b", re.I)
STOPWORDS = {
    "este", "esta", "esto", "tramo", "espacio", "edificio", "calle", "tiene",
    "presenta", "encuentra", "visual", "zona", "forma", "lado",
}


class DirectV3Error(ValueError):
    def __init__(self, reasons: Sequence[str]):
        self.reasons = tuple(sorted(set(reasons)))
        super().__init__("direct_v3:" + ",".join(self.reasons))


def fold(text: str) -> str:
    value = unicodedata.normalize("NFKD", text.casefold())
    return " ".join("".join(char for char in value if not unicodedata.combining(char)).split())


def tokens(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-záéíóúñ]+", fold(text)) if len(token) > 3 and token not in STOPWORDS}


def similarity(left: str, right: str) -> float:
    a, b = tokens(left), tokens(right)
    return len(a & b) / max(1, len(a | b))


def schema() -> dict[str, Any]:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "additionalProperties": False,
        "required": [
            "action", "reason", "evidence_A", "evidence_B", "visual_difference",
            "alternative_A", "alternative_B", "neutral_answer", "public_question",
        ],
        "properties": {
            "action": {"enum": list(ACTIONS)},
            "reason": {"enum": list(REASONS)},
            "evidence_A": {"type": "string", "maxLength": 140},
            "evidence_B": {"type": "string", "maxLength": 140},
            "visual_difference": {"type": "string", "maxLength": 160},
            "alternative_A": {"type": "string", "maxLength": 60},
            "alternative_B": {"type": "string", "maxLength": 60},
            "neutral_answer": {"enum": ["NONE", NEUTRAL]},
            "public_question": {"type": "string", "maxLength": 220},
        },
    }


def review_schema() -> dict[str, Any]:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "additionalProperties": False,
        "required": [
            "reviewer", "configuration", "evidence_A_grounded", "evidence_B_grounded",
            "difference_real", "permanent", "practically_exclusive", "perspective_safe",
            "observable_by_user", "alternatives_semantically_coherent", "question_clear",
            "decision", "notes_es",
        ],
        "properties": {
            "reviewer": {"type": "string", "minLength": 2},
            "configuration": {"enum": ["PANO", "ATLAS_4", "MULTI_4"]},
            "evidence_A_grounded": {"type": "boolean"},
            "evidence_B_grounded": {"type": "boolean"},
            "difference_real": {"type": "boolean"},
            "permanent": {"type": "boolean"},
            "practically_exclusive": {"type": "boolean"},
            "perspective_safe": {"type": "boolean"},
            "observable_by_user": {"type": "boolean"},
            "alternatives_semantically_coherent": {"type": "boolean"},
            "question_clear": {"type": "boolean"},
            "decision": {"enum": ["approve", "reject", "insufficient"]},
            "notes_es": {"type": ["string", "null"], "maxLength": 1000},
        },
    }


def prompt() -> str:
    return f"""Compara dos grupos visuales, GRUPO A y GRUPO B. Todas las vistas de un grupo pertenecen a una sola ubicación candidata y son complementarias, no candidatos independientes. Las orientaciones nominales solo ordenan la cobertura del panorama; no supongas que una orientación de A equivale geográficamente a la misma orientación de B.
Observa libremente, identifica solo diferencias positivas, permanentes y fiables entre ambas ubicaciones, y elige la más útil para una persona presente allí. Evita personas, vehículos, posiciones circunstanciales, iluminación, sombras, clima, obras, comercios, carteles, colores o materiales dudosos. No infieras ausencia en la ubicación por falta de encuadre. Si la diferencia puede coexistir en ambos lugares o no es fiable, decide STOP o ABSTAIN.
Devuelve un único JSON plano completo. Tú decides ASK, STOP o ABSTAIN. Para ASK: reason=NONE; evidence_A y evidence_B deben describir observaciones positivas distintas; visual_difference debe explicar el contraste; alternative_A y alternative_B deben ser respuestas declarativas semánticamente distintas; neutral_answer="{NEUTRAL}"; public_question debe ser una pregunta natural completa coherente con ambas alternativas. No menciones grupos, imágenes, candidatos, aliases, orientaciones, ranks ni scores. Para STOP/ABSTAIN usa un reason distinto de NONE y deja vacíos evidencias, diferencia, alternativas y pregunta, con neutral_answer=NONE. No hay ontología ni plantilla de pregunta."""


def build_request(*, image_groups: Mapping[str, Sequence[Mapping[str, Any]]], configuration: str) -> dict[str, Any]:
    if tuple(image_groups) != ("A", "B") or not all(image_groups[group] for group in ("A", "B")):
        raise DirectV3Error(["request:invalid_image_groups"])
    aliases: set[str] = set()
    groups: dict[str, list[dict[str, Any]]] = {}
    for group in ("A", "B"):
        rows = []
        for image in image_groups[group]:
            alias = image.get("image_alias")
            if not isinstance(alias, str) or not alias or alias in aliases:
                raise DirectV3Error(["request:invalid_image_alias"])
            aliases.add(alias)
            rows.append({"image_alias": alias, "role": image.get("role"), "yaw_deg": image.get("yaw_deg")})
        groups[group] = rows
    text = prompt()
    document = {
        "schema_version": "1.0",
        "contract_version": "dialoguevpr-direct-v3-request-v1",
        "request_id": "",
        "policy_id": POLICY_ID,
        "policy_version": POLICY_VERSION,
        "prompt_version": PROMPT_VERSION,
        "configuration": configuration,
        "prompt": text,
        "prompt_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "schema": schema(),
        "image_groups": groups,
        "generation": {"do_sample": False, "max_new_tokens": 512, "automatic_retries": 0},
        "constraints": {
            "description_sent_to_model": False,
            "history_sent_to_model": False,
            "ground_truth_used": False,
            "rankings_used": False,
            "question_templates_used": False,
            "candidate_groups_symmetric": len(groups["A"]) == len(groups["B"]),
            "perceptual_review_required": True,
        },
    }
    identity = {key: value for key, value in document.items() if key != "request_id"}
    document["request_id"] = "direct-v3-request-sha256-" + hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    return document


def validate(
    payload: Mapping[str, Any],
    *,
    request: Mapping[str, Any],
    description_original: str,
    history: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    errors = list(Draft202012Validator(request["schema"]).iter_errors(payload))
    if errors:
        raise DirectV3Error(["schema:" + errors[0].message])
    if payload["action"] != "ASK":
        text_fields = ("evidence_A", "evidence_B", "visual_difference", "alternative_A", "alternative_B", "public_question")
        if payload["reason"] == "NONE" or any(payload[field] for field in text_fields) or payload["neutral_answer"] != "NONE":
            raise DirectV3Error(["terminal:invariant_violation"])
        return {"action": payload["action"], "status": "valid_terminal", "reason": payload["reason"]}

    reasons: list[str] = []
    if payload["reason"] != "NONE":
        reasons.append("ask:reason_not_none")
    evidence_a = payload["evidence_A"].strip()
    evidence_b = payload["evidence_B"].strip()
    difference = payload["visual_difference"].strip()
    alternative_a = payload["alternative_A"].strip()
    alternative_b = payload["alternative_B"].strip()
    for side, evidence in (("A", evidence_a), ("B", evidence_b)):
        if not evidence:
            reasons.append(f"grounding:evidence_{side}_empty")
        if TEMPORARY.search(evidence):
            reasons.append(f"grounding:evidence_{side}_temporary")
        if ABSENCE.search(evidence):
            reasons.append(f"grounding:evidence_{side}_absence")
    if fold(evidence_a) == fold(evidence_b) or similarity(evidence_a, evidence_b) >= 0.72:
        reasons.append("discrimination:evidence_not_distinct")
    if not difference:
        reasons.append("discrimination:difference_empty")
    if TEMPORARY.search(difference) or ABSENCE.search(difference):
        reasons.append("discrimination:difference_unsafe")
    if fold(alternative_a) == fold(alternative_b) or similarity(alternative_a, alternative_b) >= 0.72:
        reasons.append("discrimination:alternatives_not_distinct")
    for side, alternative in (("A", alternative_a), ("B", alternative_b)):
        if not alternative or "¿" in alternative or "?" in alternative:
            reasons.append(f"alternative_{side}:not_declarative")
        if TEMPORARY.search(alternative) or ABSENCE.search(alternative):
            reasons.append(f"alternative_{side}:unsafe")
    question = " ".join(payload["public_question"].split())
    if not question.endswith("?") or question.count("?") != 1:
        reasons.append("question:not_single_complete")
    if FORBIDDEN.search(question) or TEMPORARY.search(question):
        reasons.append("question:unsafe_or_internal")
    if payload["neutral_answer"] != NEUTRAL:
        reasons.append("question:neutral_invalid")
    known = fold(description_original + " " + " ".join(str(row.get("answer_literal", "")) for row in history))
    if evidence_a and fold(evidence_a) in known and evidence_b and fold(evidence_b) in known:
        reasons.append("question:copied_known_description")
    if reasons:
        raise DirectV3Error(reasons)
    return {
        "action": "ASK",
        "status": "contract_valid_pending_semantic_and_pixel_review",
        "question": question,
        "alternatives": {"A": alternative_a, "B": alternative_b, "neutral": NEUTRAL},
        "evidence": {"A": evidence_a, "B": evidence_b},
        "visual_difference": difference,
        "image_groups": request["image_groups"],
        "semantic_coherence_automatically_approved": False,
        "semantic_review_required": True,
        "perceptual_review_required": True,
    }
