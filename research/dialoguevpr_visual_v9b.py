"""V9b prospectiva: contraste interno y pregunta pública observacional."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator

from research.dialoguevpr_visual_contract_v6 import ABSTAIN_REASONS, STOP_REASONS, fold

POLICY_ID = "dialoguevpr_qwen3_vl_visual_v9b"
POLICY_VERSION = "9.1.0-proposed"
PROMPT_VERSION = "dialoguevpr-qwen3-vl-visual-v9b"
FEATURE_KINDS = ("ROAD_GEOMETRY", "FACADE_FORM", "PERMANENT_STRUCTURE", "FIXED_SIGNAGE", "STREET_FURNITURE")
FEATURE_OSM_FAMILIES = {
    "ROAD_GEOMETRY": {"intersection", "road", "street", "square"},
    "FACADE_FORM": {"facade", "building"},
    "PERMANENT_STRUCTURE": {"building", "monument", "stairs", "bridge", "square"},
    "FIXED_SIGNAGE": {"fixed_signage", "traffic_sign", "crossing"},
    "STREET_FURNITURE": {"street_furniture", "bollard", "bench"},
}
NEUTRAL_ANSWER = "Ambas, ninguna o no puedo comprobarlo"

PROXY_REFERENCE = re.compile(r"\b(imagen|imágenes|foto|fotos|fotografía|fotografías|vista|vistas|proxy|mapillary|primera|segunda|tercera|cuarta|ambas)\b", re.I)
INTERNAL_REFERENCE = re.compile(r"\b(candidato|ranking|rank|score|puntuación|ground truth)\b", re.I)
CAMERA_RELATION = re.compile(r"\b(a (mi|tu|la) (izquierda|derecha)|delante de (mí|mi|ti)|detrás de (mí|mi|ti)|en primer plano|al fondo|fuera del encuadre)\b", re.I)
TEMPORARY = re.compile(r"\b(coche|automóvil|vehículo|autobús|moto|peatón|persona|sombra|lluvia|nieve|nublado|soleado|iluminación|obra provisional|andamio)\b", re.I)
MUTABLE = re.compile(r"\b(farmacia|cafetería|restaurante|tienda|comercio|publicidad|anuncio|cartel|letrero|rótulo|toldo|escaparate)\b", re.I)
OUT_OF_FRAME = re.compile(r"\b(fuera de la vista|continúa detrás|detrás de la fachada|interior del edificio|subterráneo)\b", re.I)
OBSERVATIONAL = re.compile(r"^¿?(hay|ves|observas|puedes (ver|observar|comprobar)|la |el |esta |este )", re.I)
TOKEN = re.compile(r"[a-z0-9áéíóúñ]+", re.I)
STOP = {"la", "el", "una", "uno", "unos", "unas", "de", "del", "con", "que", "por", "para", "puedes", "ver", "observar", "hay", "esta", "este", "es"}


class VisualV9bError(ValueError):
    def __init__(self, reasons: Sequence[str]):
        self.reasons = tuple(sorted(set(reasons)))
        super().__init__("visual_v9b: " + ",".join(self.reasons))


def _tokens(text: str) -> set[str]:
    return {fold(value) for value in TOKEN.findall(text) if len(value) > 2 and fold(value) not in STOP}


def _observation_schema(aliases: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "type": "object", "additionalProperties": False,
        "required": ["candidate", "image", "group", "feature", "verifiability", "reliability", "perspective_dependency", "osm_evidence"],
        "properties": {
            "candidate": {"enum": list(aliases["candidates"])},
            "image": {"enum": list(aliases["images"])},
            "group": {"enum": ["A", "B"]},
            "feature": {"type": "string", "minLength": 3, "maxLength": 100},
            "verifiability": {"enum": ["OBSERVED", "AMBIGUOUS", "NOT_VERIFIABLE", "CONTRADICTED"]},
            "reliability": {"enum": ["HIGH", "MEDIUM", "LOW"]},
            "perspective_dependency": {"enum": ["NONE", "UNKNOWN", "CAMERA_DEPENDENT"]},
            "osm_evidence": {"type": "array", "maxItems": 6, "uniqueItems": True, "items": {"enum": list(aliases["osm"])}}
        }
    }


def _group_schema(aliases: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "type": "object", "additionalProperties": False, "required": ["answer", "candidates"],
        "properties": {
            "answer": {"type": "string", "minLength": 1, "maxLength": 50},
            "candidates": {"type": "array", "minItems": 1, "uniqueItems": True, "items": {"enum": list(aliases["candidates"])}}
        }
    }


def schema_v9b(aliases: Mapping[str, Any]) -> dict[str, Any]:
    ask = {
        "type": "object", "additionalProperties": False,
        "required": ["action", "stable_feature", "observations", "groups", "neutral_answer", "public_question"],
        "properties": {
            "action": {"const": "ASK"},
            "stable_feature": {
                "type": "object", "additionalProperties": False, "required": ["kind", "text"],
                "properties": {"kind": {"enum": list(FEATURE_KINDS)}, "text": {"type": "string", "minLength": 3, "maxLength": 80}}
            },
            "observations": {"type": "array", "minItems": 2, "maxItems": 2, "items": _observation_schema(aliases)},
            "groups": {
                "type": "object", "additionalProperties": False, "required": ["A", "B"],
                "properties": {"A": _group_schema(aliases), "B": _group_schema(aliases)}
            },
            "neutral_answer": {"const": NEUTRAL_ANSWER},
            "public_question": {"type": "string", "minLength": 12, "maxLength": 220}
        }
    }
    terminal = lambda action, reasons: {"type": "object", "additionalProperties": False, "required": ["action", "reason"], "properties": {"action": {"const": action}, "reason": {"enum": list(reasons)}}}
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "oneOf": [ask, terminal("STOP", STOP_REASONS), terminal("ABSTAIN", ABSTAIN_REASONS)]}


def validate_v9b(payload: Mapping[str, Any], aliases: Mapping[str, Any], description_original: str, history: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    errors = list(Draft202012Validator(schema_v9b(aliases)).iter_errors(payload))
    if errors:
        raise VisualV9bError(["schema:" + errors[0].message])
    if payload["action"] != "ASK":
        return {"action": payload["action"], "deterministic_status": "valid_terminal_decision"}

    reasons: list[str] = []
    observations = payload["observations"]
    candidates = [row["candidate"] for row in observations]
    images = [row["image"] for row in observations]
    groups = payload["groups"]
    members_a, members_b = set(groups["A"]["candidates"]), set(groups["B"]["candidates"])
    if len(set(candidates)) != 2: reasons.append("grounding:duplicate_candidate")
    if len(set(images)) != 2: reasons.append("grounding:duplicate_image")
    if {row["group"] for row in observations} != {"A", "B"}: reasons.append("discrimination:groups_not_represented")
    if members_a & members_b: reasons.append("discrimination:overlapping_candidate_groups")
    if fold(groups["A"]["answer"]) == fold(groups["B"]["answer"]): reasons.append("discrimination:identical_answers")
    for row in observations:
        if row["image"] not in aliases["candidate_images"].get(row["candidate"], []): reasons.append("grounding:image_mismatch")
        if row["candidate"] not in set(groups[row["group"]]["candidates"]): reasons.append("discrimination:observation_group_mismatch")
        if any(aliases["osm_descriptions"].get(ref, {}).get("candidate_alias") != row["candidate"] for ref in row["osm_evidence"]): reasons.append("grounding:osm_mismatch")
        if PROXY_REFERENCE.search(row["feature"]) or CAMERA_RELATION.search(row["feature"]): reasons.append("grounding:unsafe_observation_text")
        if TEMPORARY.search(row["feature"]) or MUTABLE.search(row["feature"]): reasons.append("grounding:unstable_observation")
        if row["verifiability"] != "OBSERVED" or row["reliability"] == "LOW": reasons.append("grounding:observation_not_reliable_positive")
        if row["perspective_dependency"] != "NONE": reasons.append("grounding:perspective_not_resolved")
        compatible = FEATURE_OSM_FAMILIES[payload["stable_feature"]["kind"]]
        if any(aliases["osm_descriptions"].get(ref, {}).get("feature") not in compatible for ref in row["osm_evidence"]): reasons.append("grounding:osm_feature_family_mismatch")

    question = " ".join(payload["public_question"].strip().split())
    normalized = fold(question)
    if not question.endswith("?") or question.count("?") != 1: reasons.append("question:incomplete_or_not_simple")
    if not OBSERVATIONAL.search(question): reasons.append("question:not_directly_observational")
    if PROXY_REFERENCE.search(question): reasons.append("question:proxy_reference")
    if INTERNAL_REFERENCE.search(question) or any(re.search(rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])", question) for alias in [*aliases["candidates"], *aliases["images"], *aliases["osm"]]): reasons.append("question:internal_reference")
    if CAMERA_RELATION.search(question): reasons.append("question:camera_dependent_spatial_relation")
    if TEMPORARY.search(question): reasons.append("question:temporary_feature")
    if MUTABLE.search(question): reasons.append("question:mutable_commercial_feature")
    if OUT_OF_FRAME.search(question): reasons.append("question:out_of_frame_inference")
    if any(answer.casefold() not in question.casefold() for answer in (groups["A"]["answer"], groups["B"]["answer"])): reasons.append("discrimination:answers_not_in_question")

    target_tokens = _tokens(payload["stable_feature"]["text"])
    if not target_tokens or any(not (target_tokens & _tokens(row["feature"])) for row in observations): reasons.append("grounding:target_observation_mismatch")
    if not (target_tokens & _tokens(question)): reasons.append("grounding:target_question_mismatch")
    known = _tokens(description_original) | set().union(*(_tokens(row.get("answer_literal", "")) for row in history))
    if target_tokens and target_tokens <= known: reasons.append("question:target_already_known")
    for previous in history:
        old = _tokens(previous.get("question", "")); current = _tokens(question)
        if len(old & current) / max(1, len(old | current)) >= .72: reasons.append("question:repeated")
    if reasons:
        raise VisualV9bError(reasons)
    return {
        "action": "ASK", "deterministic_status": "eligible_for_independent_pixel_review",
        "perceptual_grounding": "not_verified_by_model_self_report", "hard_exclusion_permitted": False,
        "neutral_answer_supported": True, "candidate_groups": {"A": sorted(members_a), "B": sorted(members_b)}
    }


def materialize_v9b(payload: Mapping[str, Any], aliases: Mapping[str, Any], model: Mapping[str, Any], history: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    validation = validate_v9b(payload, aliases, "", history) if payload["action"] != "ASK" else None
    if payload["action"] in {"STOP", "ABSTAIN"}:
        return {"schema_version": "1.0", "contract_version": "dialoguevpr-visual-question-decision-v9b", "status": "abstained", "question": None, "question_origin": "vlm_model_abstention", "abstention_kind": payload["action"].casefold(), "abstention_reason": payload["reason"], "selected_evidence": [], "model": dict(model)}
    evidence = [{"candidate_ref": row["candidate"], "image_ref": row["image"], "osm_refs": list(row["osm_evidence"]), "group": row["group"], "feature": row["feature"], "verifiability": row["verifiability"], "reliability": row["reliability"], "perspective_dependency": row["perspective_dependency"], "resolved_candidate_id": aliases["candidates"][row["candidate"]], "resolved_image_id": aliases["images"][row["image"]]} for row in payload["observations"]]
    document = {"schema_version": "1.0", "contract_version": "dialoguevpr-visual-question-decision-v9b", "status": "ask", "question": payload["public_question"], "question_core": payload["public_question"], "question_origin": "qwen3_vl_visual_v9b", "question_type": "free_text_visual_contrast", "stable_feature": payload["stable_feature"], "candidate_groups": payload["groups"], "neutral_answer": payload["neutral_answer"], "selected_evidence": evidence, "model": dict(model), "fallback": None}
    document["question_sha256"] = hashlib.sha256(document["question"].encode()).hexdigest()
    document["decision_id"] = "dialoguevpr-visual-v9b-sha256-" + hashlib.sha256(json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return document


def build_prompt_v9b(context: Mapping[str, Any], aliases: Mapping[str, Any]) -> str:
    rows = []
    for candidate in context["candidates"]:
        rows.append(f"{candidate['candidate_alias']}[images={','.join(candidate['image_aliases'])};families={','.join(candidate.get('osm_feature_families', [])) or 'ninguna'}]")
    history = " | ".join(f"P{x['index']}:{x['question']} R{x['index']}:{x['answer_literal']}" for x in context.get("history", [])) or "ninguno"
    return f'''Devuelve solo JSON V9b según el schema: ASK, STOP o ABSTAIN.
Compara internamente las imágenes para encontrar una diferencia estable entre candidatos. La persona NO ve las imágenes, aliases ni candidatos. Nunca menciones imagen, foto, vista, primera/segunda, candidato, proxy o Mapillary en public_question.
Si no existe una diferencia visual fiable, nueva y directamente observable por la persona, usa STOP o ABSTAIN. No hay cuota mínima de ASK.

CONTEXTO HUMANO YA CONOCIDO:
{context['description_original']}
HISTORIAL LITERAL:
{history}
ASOCIACIONES INTERNAS, NO PUBLICABLES:
{'; '.join(rows)}

Para ASK elige un único stable_feature, dos observaciones OBSERVED de candidatos distintos, fiabilidad HIGH/MEDIUM, perspective_dependency=NONE y grupos A/B no solapados. public_question debe preguntar por el entorno real, contener las dos respuestas A/B y admitir "{NEUTRAL_ANSWER}". Prioriza geometría vial, intersecciones, forma de fachadas, escaleras, plazas y estructuras permanentes. No uses coches, autobuses, peatones, sombras, iluminación, meteorología, obras provisionales, comercios o publicidad. No transfieras la orientación de cámara al usuario. OSM solo apoya su misma familia y no demuestra visibilidad. CONTRADICTED exige evidencia positiva incompatible; una ausencia parcial es NOT_VERIFIABLE, no contradicción.'''


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
