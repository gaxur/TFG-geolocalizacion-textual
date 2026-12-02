"""Prompt y validación semántica V2 para preguntas visuales generadas por VLM."""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Mapping

from research.dialoguevpr_qwen3_vl_visual_questions_v1 import QUESTION_TYPES

PROMPT_VERSION = "dialoguevpr-qwen3-vl-visual-question-v2"
POLICY_ID = "dialoguevpr_qwen3_vl_visual_questions_v2"
POLICY_VERSION = "2.0.0"


class VisualSemanticValidationError(ValueError):
    def __init__(self, reasons: list[str]):
        self.reasons = tuple(reasons)
        super().__init__("semantic_validation: " + ",".join(reasons))


def fold(text: str) -> str:
    return "".join(char for char in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(char))


def build_prompt_v2(context: Mapping[str, Any], aliases: Mapping[str, Any]) -> str:
    history = " | ".join(f"P{i}:{row['question']} R{i}:{row['answer_literal']}" for i, row in enumerate(context.get("history", []), 1)) or "ninguno"
    panel = "; ".join(f"{candidate}={','.join(aliases['candidate_images'][candidate]) or 'sin evidencia'}" for candidate in aliases["candidates"])
    osm = ", ".join(f"{ref}:{aliases['osm_descriptions'][ref]['feature']}@{aliases['osm_descriptions'][ref]['candidate_alias']}" for ref in aliases["osm"]) or "ninguna"
    return f'''Genera una decisión visual JSON. ASK requiere action, question, question_type, candidates, images, osm_evidence y justification. STOP requiere action, reason y justification.
Eres el generador visual de preguntas de DialogueVPR. Tú decides ASK o STOP, el par de candidatos, las evidencias y la pregunta. Las fotografías Mapillary son evidencias aproximadas de candidatos: no son fotografías de la posición exacta del usuario y no garantizan que un objeto fotografiado sea visible desde donde está la persona.
Si ASK, formula una sola pregunta breve, concreta y comprensible en español, contestable observando o recordando el entorno. Pregunta de forma abierta, condicional o de presencia, por ejemplo «¿Ves algún ...?» o «¿Puedes observar ...?», sin convertir esos ejemplos en plantilla. No presentes como existente o visible un elemento proxy no confirmado. No pidas leer nombres, rótulos o texto pequeño salvo que sea claramente legible y sea la diferencia elegida. No menciones imágenes, fotos, cámaras, paneles, candidatos, aliases, IDs, coordenadas, rankings ni puntuaciones.
Usa question_type coherente: object_presence para «¿ves/hay...?», visual_attribute para color/material/forma, text_or_signage para leer nombres/rótulos/texto, qualitative_proximity para cercanía y spatial_relation para relaciones espaciales. En question y justification no escribas aliases: ya están en candidates, images y osm_evidence. La justification debe explicar brevemente la utilidad discriminativa sin repetir referencias internas. Usa STOP si no hay una pregunta segura, grounded y contestable. No incluyas la cláusula de incertidumbre: el host la añade. Evita caracteres corruptos, fragmentos o mezclas incomprensibles. Sin markdown ni texto fuera del JSON.
Descripción original: {context['description_original']}
Transcript/respuestas: {context['description_effective']}
Historial: {history}
Panel visual interno: {panel}
Evidencia OSM interna: {osm}'''


def _alias_leaks(text: str, aliases: Mapping[str, Any]) -> bool:
    values = [*aliases["candidates"], *aliases["images"], *aliases["osm"]]
    return any(re.search(rf"(?<![A-Za-z0-9]){re.escape(value)}(?![A-Za-z0-9])", text) for value in values)


def _identifier_leak(text: str, aliases: Mapping[str, Any]) -> bool:
    real = [*aliases["candidates"].values(), *aliases["images"].values(), *aliases["osm"].values()]
    lowered = text.casefold()
    return any(value.casefold() in lowered for value in real) or bool(re.search(r"-?\d{1,3}\.\d{3,}\s*[,;]\s*-?\d{1,3}\.\d{3,}", text))


def validate_natural_language_fields(raw: Mapping[str, Any], aliases: Mapping[str, Any]) -> None:
    fields = {"justification": raw.get("justification", "")}
    if raw.get("action") == "ASK":
        fields["question"] = raw.get("question", "")
    reasons: list[str] = []
    for name, text in fields.items():
        if not isinstance(text, str):
            continue
        if _alias_leaks(text, aliases): reasons.append(f"{name}:internal_alias")
        if _identifier_leak(text, aliases): reasons.append(f"{name}:identifier_or_coordinate")
        folded = fold(text)
        if re.search(r"\b(ground truth|geo ?recall|ranking|rank|score|puntuacion|candidato correcto)\b", folded): reasons.append(f"{name}:gt_rank_score")
        if any(unicodedata.category(char) in {"Cc", "Cs"} for char in text): reasons.append(f"{name}:control_character")
        if re.search(r"(?:[,;:]\s*|\s)[\u3400-\u4dbf\u4e00-\u9fff]$", text): reasons.append(f"{name}:spurious_trailing_character")
    if raw.get("action") == "ASK":
        question = raw.get("question", "")
        normalized = fold(question)
        qtype = raw.get("question_type")
        asks_text = bool(re.search(r"\b(nombre|rotulo|cartel|texto|letrero|que dice|como se llama)\b", normalized))
        presence = bool(re.match(r"^¿?(ves|hay|puedes ver|puedes observar|observas|recuerdas si)\b", normalized))
        attribute = bool(re.match(r"^¿?(de que color|que color|que forma|de que material|como es)\b", normalized))
        spatial = bool(re.search(r"\b(a la derecha|a la izquierda|delante|detras|entre|junto a|al otro lado)\b", normalized))
        definite_attribute = bool(re.match(r"^¿?(que|cual|como|donde|cuantos?|cuantas?)\b", normalized) and re.search(r"\b(el|la|los|las)\b", normalized) and not presence)
        if definite_attribute: reasons.append("question:unsafe_definite_presupposition")
        if asks_text and qtype != "text_or_signage": reasons.append("question:type_requires_text_or_signage")
        if presence and not asks_text and qtype != "object_presence": reasons.append("question:type_requires_object_presence")
        if attribute and qtype != "visual_attribute": reasons.append("question:type_requires_visual_attribute")
        if spatial and not presence and qtype != "spatial_relation": reasons.append("question:type_requires_spatial_relation")
        if qtype not in QUESTION_TYPES: reasons.append("question:unknown_type")
    if reasons:
        raise VisualSemanticValidationError(sorted(set(reasons)))
