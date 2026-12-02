"""V9d: Qwen selecciona y redacta preguntas sobre percepción V9c validada."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator

from research.dialoguevpr_visual_v9c import TEMPORARY, VALUES, canonical, fold, known_values

POLICY_ID = "dialoguevpr_visual_v9d"
POLICY_VERSION = "9.3.0-experimental"
PROMPT_VERSION = "dialoguevpr-v9d-generative-question-es-v1"
NEUTRAL_ANSWER = "No puedo determinarlo"
STOP_REASONS = ("NO_RELIABLE_NOVEL_VISUAL_CONTRAST", "INSUFFICIENT_VISUAL_COVERAGE", "NO_CONTESTABLE_QUESTION")
ABSTAIN_REASONS = ("GROUNDING_UNVERIFIABLE", "PERSPECTIVE_UNRESOLVED", "EVIDENCE_AMBIGUOUS")
FORBIDDEN = re.compile(r"\b(imagen|imágenes|foto|fotografía|cámara|mapillary|candidato|ranking|rank|score|alias|ground truth)\b", re.I)
ANCHORS = {
    "continues_straight": ("rect", "continúa"), "opens_to_square": ("plaza", "desemboca"), "ends_at_building": ("termina", "edificio"),
    "uphill": ("asciende", "sube", "pendiente"), "downhill": ("desciende", "baja", "pendiente"), "level": ("llana", "plana"),
    "t_junction": ("cruce", " t"), "crossroads": ("cruce", "cuatro", "intersección"),
    "stairs": ("escalera",), "arcade": ("soportal",), "covered_passage": ("pasaje", "cubierto"),
    "corner_building": ("esquina",), "continuous_frontage": ("continu", "fachada"), "detached_building": ("aislado",),
    "enclosed_square": ("plaza", "cerrada"), "broad_open_space": ("espacio", "abierto"),
}


def perception_schema_v9d() -> dict[str, Any]:
    choices = []
    for family, values in VALUES.items():
        choices.append({"type": "object", "additionalProperties": False, "required": ["family", "value", "status", "permanent", "perspective_dependency", "confidence", "visual_basis_es"], "properties": {"family": {"const": family}, "value": {"enum": list(values)}, "status": {"enum": ["OBSERVED", "AMBIGUOUS", "NOT_VERIFIABLE"]}, "permanent": {"type": "boolean"}, "perspective_dependency": {"enum": ["NONE", "CAMERA_DEPENDENT", "UNKNOWN"]}, "confidence": {"enum": ["HIGH", "MEDIUM", "LOW"]}, "visual_basis_es": {"type": "string", "minLength": 4, "maxLength": 60}}})
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "object", "additionalProperties": False, "required": ["observations", "limitations_es"], "properties": {"observations": {"type": "array", "maxItems": 2, "items": {"oneOf": choices}}, "limitations_es": {"type": "array", "maxItems": 1, "items": {"type": "string", "minLength": 3, "maxLength": 60}}}}


def perception_prompt_v9d(image_alias: str) -> str:
    vocabulary = "; ".join(f"{family}={','.join(values)}" for family, values in VALUES.items())
    return f'''Analiza solo la fotografía {image_alias}. Devuelve JSON completo con máximo 2 observaciones.
Vocabulario family=value: {vocabulary}.
Cada observación contiene family, value, status, permanent, perspective_dependency, confidence y visual_basis_es (máximo 60 caracteres).
permanent indica estabilidad estructural; no uses false solo por duda visual. status=OBSERVED solo si se verifica directamente; usa AMBIGUOUS/NOT_VERIFIABLE si hay duda. perspective_dependency=NONE solo si no depende de trasladar orientación de cámara al usuario.
Excluye vehículos, personas, sombras, iluminación, meteorología, obras, comercios, carteles, colores, materiales y ausencias fuera del encuadre. No menciones candidatos, ranking, score, OSM, coordenadas, GT u otras imágenes. Una limitación breve máximo. observations puede ser vacío. Cierra obligatoriamente el JSON antes del límite.'''


def validate_perception_v9d(payload: Mapping[str, Any], *, image_alias: str) -> dict[str, Any]:
    errors = list(Draft202012Validator(perception_schema_v9d()).iter_errors(payload))
    if errors: raise VisualV9dError(["perception_schema:" + errors[0].message])
    seen, rows = set(), []
    for row in payload["observations"]:
        key = (row["family"], row["value"])
        if key in seen: raise VisualV9dError(["perception:duplicate_observation"])
        seen.add(key)
        if TEMPORARY.search(row["visual_basis_es"]): raise VisualV9dError(["perception:temporary_grounding"])
        rows.append({**dict(row), "image_alias": image_alias, "eligible_positive": row["status"] == "OBSERVED" and row["permanent"] and row["perspective_dependency"] == "NONE" and row["confidence"] in {"HIGH", "MEDIUM"}})
    return {"schema_version": "1.0", "contract_version": "dialoguevpr-v9d-perception-v2", "image_alias": image_alias, "observations": rows, "limitations_es": list(payload["limitations_es"]), "perception_id": "v9d-perception-sha256-" + hashlib.sha256(canonical({"image_alias": image_alias, "payload": payload})).hexdigest()}


class VisualV9dError(ValueError):
    def __init__(self, reasons: Sequence[str]):
        self.reasons = tuple(sorted(set(reasons)))
        super().__init__("visual_v9d: " + ",".join(self.reasons))


def generation_schema(candidate_aliases: Sequence[str]) -> dict[str, Any]:
    ask = {
        "type": "object", "additionalProperties": False,
        "required": ["action", "selected_evidence", "groups", "alternatives", "neutral_answer", "public_question", "reasoning_summary"],
        "properties": {
            "action": {"const": "ASK"},
            "selected_evidence": {"type": "array", "minItems": 2, "maxItems": 2, "uniqueItems": True, "items": {"type": "string", "pattern": "^E[1-9][0-9]?$"}},
            "groups": {"type": "object", "additionalProperties": False, "required": ["A", "B"], "properties": {"A": {"type": "array", "minItems": 1, "uniqueItems": True, "items": {"enum": list(candidate_aliases)}}, "B": {"type": "array", "minItems": 1, "uniqueItems": True, "items": {"enum": list(candidate_aliases)}}}},
            "alternatives": {"type": "object", "additionalProperties": False, "required": ["A", "B"], "properties": {"A": {"type": "string", "minLength": 3, "maxLength": 40}, "B": {"type": "string", "minLength": 3, "maxLength": 40}}},
            "neutral_answer": {"const": NEUTRAL_ANSWER},
            "public_question": {"type": "string", "minLength": 15, "maxLength": 180},
            "reasoning_summary": {"type": "string", "minLength": 5, "maxLength": 160},
        },
    }
    terminal = lambda action, reasons: {"type": "object", "additionalProperties": False, "required": ["action", "reason"], "properties": {"action": {"const": action}, "reason": {"enum": list(reasons)}}}
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "oneOf": [ask, terminal("STOP", STOP_REASONS), terminal("ABSTAIN", ABSTAIN_REASONS)]}


def build_evidence_catalogue(*, observations: Sequence[Mapping[str, Any]], original_description: str, history: Sequence[Mapping[str, Any]] = (), maximum_rank: int = 20) -> dict[str, Any]:
    known = known_values(original_description, history)
    rows = []
    for observation in observations:
        if observation.get("eligible_positive") is not True or observation.get("candidate_rank", maximum_rank + 1) > maximum_rank or (observation["family"], observation["value"]) in known:
            continue
        rows.append({"evidence_ref": f"E{len(rows)+1}", "candidate_alias": observation["candidate_alias"], "family": observation["family"], "value": observation["value"], "visual_basis_es": observation["visual_basis_es"], "confidence": observation["confidence"], "candidate_rank": observation["candidate_rank"], "plausibility": "HIGH" if observation["candidate_rank"] <= 5 else "MEDIUM", "image_sha256": observation["image_sha256"], "perception_id": observation.get("perception_id")})
    candidates = sorted({row["candidate_alias"] for row in rows})
    return {"schema_version": "1.0", "contract_version": "dialoguevpr-v9d-evidence-catalogue-v1", "observations": rows, "candidate_aliases": candidates, "known_values": sorted([{"family": family, "value": value} for family, value in known], key=lambda row: (row["family"], row["value"])), "ground_truth_used": False, "scores_exposed": False, "catalogue_id": "v9d-catalogue-sha256-" + hashlib.sha256(canonical(rows)).hexdigest()}


def build_generation_prompt(*, catalogue: Mapping[str, Any], original_description: str, history: Sequence[Mapping[str, Any]]) -> str:
    observations = "; ".join(f"{row['evidence_ref']}:{row['candidate_alias']}:{row['family']}={row['value']} ({row['confidence']},{row['plausibility']}) base={row['visual_basis_es']}" for row in catalogue["observations"]) or "ninguna"
    transcript = " | ".join(f"P:{row.get('question','')} R:{row.get('answer_literal','')}" for row in history) or "ninguno"
    return f'''Genera solo JSON ASK, STOP o ABSTAIN. Tú decides qué diferencia visual fiable merece una pregunta y redactas libremente una pregunta natural en español.
Descripción ya conocida: {original_description}
Historial: {transcript}
Observaciones visuales host-validadas: {observations}
Para ASK selecciona exactamente dos evidence_ref de candidatos distintos, de la misma family y values distintos. Define grupos A/B, alternativas completas de máximo 40 caracteres, neutral "{NEUTRAL_ANSWER}" y public_question. Las alternativas A y B deben aparecer literalmente completas en public_question. La pregunta debe aportar información no conocida, ser contestable en el lugar y referirse a rasgos permanentes. No menciones fotos, imágenes, cámaras, Mapillary, candidatos, aliases, ranks o scores. No uses ausencias, colores, materiales, comercios, iluminación, objetos temporales ni orientación izquierda/derecha. Si no hay contraste suficiente usa STOP/ABSTAIN. No hay cuota mínima de ASK. reasoning_summary no se publica.'''


def build_generation_request(*, catalogue: Mapping[str, Any], original_description: str, history: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    prompt = build_generation_prompt(catalogue=catalogue, original_description=original_description, history=history)
    document = {"schema_version": "1.0", "contract_version": "dialoguevpr-v9d-generation-request-v1", "request_id": "", "policy_id": POLICY_ID, "policy_version": POLICY_VERSION, "prompt_version": PROMPT_VERSION, "prompt": prompt, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "schema": generation_schema(catalogue["candidate_aliases"]), "catalogue": catalogue, "generation": {"do_sample": False, "max_new_tokens": 384, "automatic_retries": 0}, "constraints": {"ground_truth_used": False, "question_templates_used": False, "model_selects_feature_groups_wording": True}}
    document["request_id"] = "dialoguevpr-v9d-request-sha256-" + hashlib.sha256(canonical({key: value for key, value in document.items() if key != "request_id"})).hexdigest()
    return document


def _contains_anchor(text: str, value: str) -> bool:
    normalized = fold(text)
    return any(anchor in normalized for anchor in ANCHORS[value])


def validate_generated_question(payload: Mapping[str, Any], *, request: Mapping[str, Any], original_description: str, history: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    errors = list(Draft202012Validator(request["schema"]).iter_errors(payload))
    if errors:
        raise VisualV9dError(["schema:" + errors[0].message])
    if payload["action"] != "ASK":
        return {"action": payload["action"], "status": "valid_terminal"}
    reasons = []
    by_ref = {row["evidence_ref"]: row for row in request["catalogue"]["observations"]}
    if any(ref not in by_ref for ref in payload["selected_evidence"]):
        reasons.append("grounding:unknown_evidence")
        selected = []
    else:
        selected = [by_ref[ref] for ref in payload["selected_evidence"]]
    if selected:
        if len({row["candidate_alias"] for row in selected}) != 2: reasons.append("discrimination:same_candidate")
        if len({row["family"] for row in selected}) != 1: reasons.append("discrimination:incoherent_families")
        if len({row["value"] for row in selected}) != 2: reasons.append("discrimination:identical_values")
        if selected[0]["candidate_alias"] not in payload["groups"]["A"] or selected[1]["candidate_alias"] not in payload["groups"]["B"]: reasons.append("grounding:group_evidence_mismatch")
        for group, row in zip(("A", "B"), selected):
            if not _contains_anchor(payload["alternatives"][group], row["value"]): reasons.append(f"grounding:alternative_{group}_mismatch")
            if (row["family"], row["value"]) in known_values(original_description, history): reasons.append("question:target_already_known")
    question = " ".join(payload["public_question"].split())
    if not question.endswith("?") or question.count("?") != 1: reasons.append("question:not_simple_complete")
    if FORBIDDEN.search(question): reasons.append("question:internal_or_proxy_reference")
    if TEMPORARY.search(question): reasons.append("question:temporary_or_mutable")
    for group in ("A", "B"):
        answer = " ".join(payload["alternatives"][group].split())
        if answer.casefold() not in question.casefold(): reasons.append(f"question:alternative_{group}_not_literal")
        if answer.endswith((" de", " con", " hacia", " un", " una", " y", " o")): reasons.append(f"question:alternative_{group}_incomplete")
    if set(payload["groups"]["A"]) & set(payload["groups"]["B"]): reasons.append("discrimination:overlapping_groups")
    if reasons:
        raise VisualV9dError(reasons)
    return {"action": "ASK", "status": "eligible_for_perceptual_review", "question": question, "alternatives": {**payload["alternatives"], "neutral": payload["neutral_answer"]}, "selected_observations": selected, "candidate_groups": payload["groups"], "model_selected_feature": selected[0]["family"], "potentially_discriminative": True, "perceptual_review_required": True}


def materialize_decision(payload: Mapping[str, Any], validation: Mapping[str, Any], *, model: Mapping[str, Any]) -> dict[str, Any]:
    if payload["action"] != "ASK":
        return {"status": "abstained", "action": payload["action"], "reason": payload["reason"], "question": None, "model": dict(model)}
    document = {"status": "ask", "action": "ASK", "question": validation["question"], "question_origin": "qwen3_vl_visual_v9d_generative", "question_type": "model_generated_visual_contrast", "alternatives": validation["alternatives"], "candidate_groups": validation["candidate_groups"], "selected_evidence": validation["selected_observations"], "model_selected_feature": validation["model_selected_feature"], "model": dict(model), "perceptual_review_required": True, "potentially_discriminative": True}
    document["question_sha256"] = hashlib.sha256(document["question"].encode()).hexdigest()
    document["decision_id"] = "dialoguevpr-v9d-decision-sha256-" + hashlib.sha256(canonical(document)).hexdigest()
    return document
