"""V9c: percepción por imagen; comparación y pregunta deterministas en host."""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from typing import Any, Mapping, Sequence

from jsonschema import Draft202012Validator

POLICY_ID = "dialoguevpr_visual_v9c"
POLICY_VERSION = "9.2.0-experimental"
PERCEPTION_PROMPT_VERSION = "dialoguevpr-v9c-perception-es-v1"
NEUTRAL_ANSWER = "No puedo determinarlo"

VALUES = {
    "road_termination": {
        "continues_straight": "Continúa recta",
        "opens_to_square": "Desemboca en una plaza",
        "ends_at_building": "Termina frente a un edificio",
    },
    "road_grade": {"uphill": "Asciende", "downhill": "Desciende", "level": "Es llana"},
    "intersection_form": {"t_junction": "Forma un cruce en T", "crossroads": "Forma un cruce de cuatro vías"},
    "pedestrian_structure": {"stairs": "Hay escaleras", "arcade": "Hay soportales", "covered_passage": "Hay un pasaje cubierto"},
    "building_configuration": {"corner_building": "Hay un edificio en esquina", "continuous_frontage": "Las fachadas forman un frente continuo", "detached_building": "Hay un edificio aislado"},
    "open_space": {"enclosed_square": "Hay una plaza cerrada por edificios", "broad_open_space": "Hay un espacio abierto amplio"},
}

QUESTIONS = {
    "road_termination": "¿La calle {a} o {b}?",
    "road_grade": "¿La calle {a} o {b}?",
    "intersection_form": "¿La vía {a} o {b}?",
    "pedestrian_structure": "¿En el entorno {a} o {b}?",
    "building_configuration": "¿En ese punto {a} o {b}?",
    "open_space": "¿Al continuar {a} o {b}?",
}

KNOWN_TERMS = {
    "road_termination": {"continues_straight": ("continua recta", "sigue recta"), "opens_to_square": ("desemboca en una plaza", "veo una plaza", "hay una plaza"), "ends_at_building": ("termina frente a un edificio",)},
    "road_grade": {"uphill": ("asciende", "pendiente ascendente", "sube"), "downhill": ("desciende", "pendiente descendente", "baja"), "level": ("llana", "sin pendiente")},
    "intersection_form": {"t_junction": ("cruce en t",), "crossroads": ("cruce de cuatro", "interseccion")},
    "pedestrian_structure": {"stairs": ("escaleras",), "arcade": ("soportales",), "covered_passage": ("pasaje cubierto",)},
    "building_configuration": {"corner_building": ("edificio de esquina",), "continuous_frontage": ("frente continuo",), "detached_building": ("edificio aislado",)},
    "open_space": {"enclosed_square": ("plaza",), "broad_open_space": ("espacio abierto",)},
}

TEMPORARY = re.compile(r"\b(coche|vehículo|autobús|moto|peatón|persona|sombra|luz|iluminación|sol|nube|lluvia|tráfico|obra|andamio|tienda|comercio|cartel|letrero|publicidad)\b", re.I)


class VisualV9cError(ValueError):
    pass


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def fold(text: str) -> str:
    value = unicodedata.normalize("NFKD", text.casefold())
    return " ".join("".join(char for char in value if not unicodedata.combining(char)).split())


def perception_schema() -> dict[str, Any]:
    family_values = []
    for family, values in VALUES.items():
        family_values.append({"type": "object", "additionalProperties": False, "required": ["family", "value", "status", "permanent", "perspective_dependency", "confidence", "visual_basis_es"], "properties": {"family": {"const": family}, "value": {"enum": list(values)}, "status": {"enum": ["OBSERVED", "AMBIGUOUS", "NOT_VERIFIABLE"]}, "permanent": {"type": "boolean"}, "perspective_dependency": {"enum": ["NONE", "CAMERA_DEPENDENT", "UNKNOWN"]}, "confidence": {"enum": ["HIGH", "MEDIUM", "LOW"]}, "visual_basis_es": {"type": "string", "minLength": 4, "maxLength": 100}}})
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "object", "additionalProperties": False, "required": ["observations", "limitations_es"], "properties": {"observations": {"type": "array", "maxItems": 4, "items": {"oneOf": family_values}}, "limitations_es": {"type": "array", "maxItems": 2, "items": {"type": "string", "minLength": 3, "maxLength": 100}}}}


def perception_prompt(image_alias: str) -> str:
    vocabulary = "; ".join(f"{family}={','.join(values)}" for family, values in VALUES.items())
    return f'''Analiza solo la fotografía {image_alias}. Devuelve JSON según el schema y como máximo 4 observaciones.
Usa exclusivamente estos family/value: {vocabulary}.
OBSERVED solo si el rasgo se ve directamente; AMBIGUOUS si admite otra interpretación; NOT_VERIFIABLE si el encuadre no basta. permanent=false para elementos temporales. perspective_dependency=NONE solo si no depende de trasladar izquierda/derecha o la orientación de cámara al usuario.
No describas coches, personas, sombras, luz, meteorología, obras, comercios, carteles, colores o materiales. No infieras ausencias fuera del encuadre. No menciones candidatos, ranking, OSM, coordenadas ni ubicación. visual_basis_es debe indicar brevemente la forma visible. Si no hay rasgos seguros, observations puede estar vacío. Cierra el JSON.'''


def validate_perception(payload: Mapping[str, Any], *, image_alias: str) -> dict[str, Any]:
    errors = list(Draft202012Validator(perception_schema()).iter_errors(payload))
    if errors:
        raise VisualV9cError("schema perception: " + errors[0].message)
    seen, observations = set(), []
    for row in payload["observations"]:
        key = (row["family"], row["value"])
        if key in seen:
            raise VisualV9cError("observación duplicada")
        seen.add(key)
        if TEMPORARY.search(row["visual_basis_es"]):
            raise VisualV9cError("grounding temporal")
        observations.append({**dict(row), "image_alias": image_alias, "eligible_positive": row["status"] == "OBSERVED" and row["permanent"] and row["perspective_dependency"] == "NONE" and row["confidence"] in {"HIGH", "MEDIUM"}})
    return {"schema_version": "1.0", "contract_version": "dialoguevpr-v9c-perception-v1", "image_alias": image_alias, "observations": observations, "limitations_es": list(payload["limitations_es"]), "perception_id": "v9c-perception-sha256-" + digest({"image_alias": image_alias, "payload": payload})}


def known_values(description: str, history: Sequence[Mapping[str, Any]] = ()) -> set[tuple[str, str]]:
    text = fold(description + " " + " ".join(str(row.get("answer_literal", "")) for row in history))
    return {(family, value) for family, values in KNOWN_TERMS.items() for value, terms in values.items() if terms and any(term in text for term in terms)}


def associate_perceptions(*, associations: Mapping[str, Mapping[str, Any]], perceptions: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    if set(perceptions) - set(associations):
        raise VisualV9cError("percepción sin asociación host")
    output = []
    for image_alias, perception in perceptions.items():
        association = associations[image_alias]
        if perception.get("image_alias") != image_alias or not association.get("candidate_id") or not association.get("image_sha256"):
            raise VisualV9cError("asociación candidato-imagen inválida")
        for row in perception["observations"]:
            output.append({**row, "candidate_alias": association["candidate_alias"], "candidate_id": association["candidate_id"], "candidate_rank": association["candidate_rank"], "candidate_score": association.get("candidate_score"), "image_id": association["image_id"], "image_sha256": association["image_sha256"], "osm_evidence": []})
    return output


def _balanced(groups: Mapping[str, set[str]]) -> tuple[str, str] | None:
    values = sorted(groups, key=lambda value: (-len(groups[value]), value))
    best = None
    for index, left in enumerate(values):
        for right in values[index + 1:]:
            if groups[left] & groups[right]:
                continue
            score = (min(len(groups[left]), len(groups[right])), -abs(len(groups[left]) - len(groups[right])), len(groups[left]) + len(groups[right]))
            if best is None or score > best[0]:
                best = (score, left, right)
    return None if best is None else (best[1], best[2])


def select_comparison(*, observations: Sequence[Mapping[str, Any]], original_description: str, history: Sequence[Mapping[str, Any]] = (), maximum_rank: int = 20) -> dict[str, Any]:
    known = known_values(original_description, history)
    eligible = [dict(row) for row in observations if row.get("eligible_positive") is True and row.get("candidate_rank", maximum_rank + 1) <= maximum_rank and (row["family"], row["value"]) not in known]
    by_family: dict[str, dict[str, set[str]]] = {}
    evidence: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in eligible:
        by_family.setdefault(row["family"], {}).setdefault(row["value"], set()).add(row["candidate_alias"])
        evidence.setdefault((row["family"], row["value"]), []).append(row)
    candidates = []
    for family, groups in by_family.items():
        pair = _balanced(groups)
        if pair:
            left, right = pair
            rows = [row for value in pair for row in evidence[(family, value)]];ranks=[row["candidate_rank"] for row in rows];scores=[float(row["candidate_score"]) for row in rows if isinstance(row.get("candidate_score"),(int,float))]
            candidates.append(((min(len(groups[left]), len(groups[right])), -abs(len(groups[left])-len(groups[right])), sum(scores)/len(scores) if scores else -sum(ranks)/len(ranks)), family, left, right))
    if not candidates:
        return {"action": "STOP", "reason": "NO_RELIABLE_NOVEL_VISUAL_CONTRAST", "eligible_observation_count": len(eligible), "known_values": sorted(list(known))}
    _, family, left, right = max(candidates, key=lambda row: row[0])
    return {"action": "ASK", "family": family, "values": {"A": left, "B": right}, "groups": {"A": sorted(by_family[family][left]), "B": sorted(by_family[family][right])}, "evidence": {"A": evidence[(family, left)], "B": evidence[(family, right)]}, "known_values": sorted(list(known))}


def formulate_question(comparison: Mapping[str, Any]) -> dict[str, Any]:
    if comparison["action"] != "ASK":
        return {"action": "STOP", "reason": comparison["reason"], "question": None, "alternatives": None, "evidence": []}
    family, left, right = comparison["family"], comparison["values"]["A"], comparison["values"]["B"]
    answer_a, answer_b = VALUES[family][left], VALUES[family][right]
    question = QUESTIONS[family].format(a=answer_a.casefold(), b=answer_b.casefold())
    if any(token in fold(question) for token in ("imagen", "foto", "mapillary", "candidato", "ranking")) or not question.endswith("?"):
        raise VisualV9cError("pregunta pública insegura")
    return {"action": "ASK", "question": question, "alternatives": {"A": answer_a, "B": answer_b, "neutral": NEUTRAL_ANSWER}, "family": family, "values": {"A": left, "B": right}, "groups": comparison["groups"], "evidence": [*comparison["evidence"]["A"], *comparison["evidence"]["B"]], "question_origin": "deterministic_v9c_from_independent_perception", "potentially_discriminative": True, "perceptual_review_required": True}
