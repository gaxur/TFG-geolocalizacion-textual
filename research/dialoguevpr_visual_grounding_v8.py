"""Política V8 CPU para grounding prudente y utilidad discriminativa."""
from __future__ import annotations

import re
from typing import Any, Mapping

from research.dialoguevpr_visual_contract_v6 import fold, validate_v6

POLICY_ID = "dialoguevpr_qwen3_vl_visual_grounding_v8"
POLICY_VERSION = "8.0.0"
PROMPT_VERSION = "dialoguevpr-qwen3-vl-visual-grounding-v8"

EXTERNAL_KNOWLEDGE = re.compile(r"\b(c[oó]mo se llama|nombre de la calle|qu[eé] intersecci[oó]n|d[oó]nde est[aá]s|coordenadas?|latitud|longitud|barrio)\b", re.I)
PROXY_ACCESS = re.compile(r"\b(en (esta |la )?(imagen|foto|fotograf[ií]a)|visible en (esta |la )?(imagen|foto)|seg[uú]n la (imagen|foto))\b", re.I)
CAMERA_RELATION = re.compile(r"\b(a la izquierda|a la derecha|delante de|detr[aá]s de|en primer plano|al fondo|fuera del encuadre|a trav[eé]s de|junto a|al lado de|frente a|enfrente de|entre)\b", re.I)
EXACT_TEXT = re.compile(r"['\"«].{3,}['\"»]|\b(dice|se lee|texto exacto|letras que dicen|cartel que pone|cartel que dice)\b", re.I)
MUTABLE_DISTINCTIVE = re.compile(r"\b(farmacia|cafeter[ií]a|restaurante|tienda|comercio|banco|publicidad|anuncio|cartel|letrero|r[oó]tulo|toldo|escaparate)\b", re.I)
OUT_OF_FRAME_INFERENCE = re.compile(r"\b(subterr[aá]neo|contin[uú]a por debajo|interior del edificio|detr[aá]s de la fachada|fuera de la vista)\b", re.I)
GENERIC_FEATURE = re.compile(r"\b(edificio|calle|fachada|balc[oó]n|balcones|intersecci[oó]n|plaza|estructura|acera)\b", re.I)
DURABLE_FEATURE = re.compile(r"\b(arco|arcos|soportal|soportales|pasaje|rampa|puente|torre|columnas?|escaleras?|rotonda|fuente|iglesia|monumento|bolardos?|sem[aá]foro|señal|carriles?|calzada|portal)\b", re.I)
VISIBLE_ATTRIBUTE = re.compile(r"\b(curv[ao]|circular|triangular|amarill[ao]|rojiz[ao]|rojo|gris|piedra|ladrillo|met[aá]lic[ao]|hierro|cristal|varios|dos|tres|\d+[,.]?\d*)\b", re.I)
OBSERVATIONAL = re.compile(r"^¿?(hay|ves|puedes ver|puedes observar|observas|tiene|se distingue|puedes comprobar si hay)\b", re.I)


class VisualGroundingV8Error(ValueError):
    def __init__(self, reasons: list[str]):
        self.reasons = tuple(reasons)
        super().__init__("visual_grounding_v8: " + ",".join(reasons))


def grounding_signal_v8(question: str) -> dict[str, Any]:
    normalized = fold(" ".join(question.strip().split()))
    generic = sorted(set(fold(value) for value in GENERIC_FEATURE.findall(question)))
    durable = sorted(set(fold(value) for value in DURABLE_FEATURE.findall(question)))
    attributes = sorted(set(fold(value) for value in VISIBLE_ATTRIBUTE.findall(question)))
    exact_text = bool(EXACT_TEXT.search(question))
    mutable = sorted(set(fold(value) for value in MUTABLE_DISTINCTIVE.findall(question)))
    camera = sorted(set(fold(value) for value in CAMERA_RELATION.findall(question)))
    proxy_access = bool(PROXY_ACCESS.search(question))
    inferred = sorted(set(fold(value) for value in OUT_OF_FRAME_INFERENCE.findall(question)))
    external = bool(EXTERNAL_KNOWLEDGE.search(question))
    observational = bool(OBSERVATIONAL.search(normalized))
    durable_contrast_count = len(set(durable + attributes))
    generic_only = bool(generic) and durable_contrast_count == 0 and not mutable
    return {
        "observational_form": observational,
        "requires_external_location_knowledge": external,
        "requires_proxy_image_access": proxy_access,
        "camera_dependent_relations": camera,
        "exact_text_claim": exact_text,
        "mutable_distinctive_features": mutable,
        "out_of_frame_inferences": inferred,
        "generic_features": generic,
        "durable_features": durable,
        "visible_attribute_terms": attributes,
        "durable_contrast_count": durable_contrast_count,
        "generic_only": generic_only,
        "perceptual_grounding": "requires_independent_pixel_review",
        "object_visibility_verified_by_cpu": False,
        "discriminative_utility_verified_by_cpu": False,
        "proxy_perspective_equals_user_perspective": False,
        "negative_answer_interpretation": "non_exclusionary_due_to_proxy_occlusion_perspective_and_time",
    }


def validate_grounding_v8(payload: Mapping[str, Any], aliases: Mapping[str, Any], history=()) -> dict[str, Any]:
    validate_v6(payload, aliases, history)
    if payload["action"] != "ASK":
        return {"action": payload["action"], "deterministic_grounding": "not_applicable"}
    signal = grounding_signal_v8(payload["question"])
    reasons = []
    if signal["requires_external_location_knowledge"]:
        reasons.append("question:requires_external_location_knowledge")
    if signal["requires_proxy_image_access"]:
        reasons.append("question:requires_proxy_image_access")
    if signal["camera_dependent_relations"]:
        reasons.append("question:camera_dependent_spatial_relation")
    if signal["exact_text_claim"]:
        reasons.append("question:exact_text_not_cpu_accredited")
    if signal["mutable_distinctive_features"]:
        reasons.append("question:mutable_commercial_feature")
    if signal["out_of_frame_inferences"]:
        reasons.append("question:out_of_frame_inference")
    if signal["generic_only"]:
        reasons.append("question:generic_without_contrastive_attribute")
    if not signal["observational_form"]:
        reasons.append("question:not_directly_observational")
    if reasons:
        raise VisualGroundingV8Error(sorted(set(reasons)))
    return {**signal, "deterministic_grounding": "eligible_for_independent_perceptual_review"}


def build_prompt_v8(context: Mapping[str, Any], aliases: Mapping[str, Any]) -> str:
    rows = []
    for candidate in aliases["candidates"]:
        images = ",".join(aliases["candidate_images"][candidate])
        osm = ",".join(f"{ref}:{aliases['osm_descriptions'][ref]['feature']}" for ref in aliases["osm"] if aliases["osm_descriptions"][ref]["candidate_alias"] == candidate) or "ninguna"
        rows.append(f"{candidate}[image={images};osm={osm}]")
    history = " | ".join(f"P{index}:{row.get('question', '')} R{index}:{row.get('answer_literal', '')}" for index, row in enumerate(context.get("history", []), 1)) or "ninguno"
    return f'''Genera solo JSON V8 con el contrato mínimo V6.
ASK={{"action":"ASK","question":"¿...?","selected_evidence":[dos objetos grounded]}}.
STOP={{"action":"STOP","reason":"..."}}. ABSTAIN={{"action":"ABSTAIN","reason":"..."}}.

Decide libremente ASK, STOP o ABSTAIN. No existe una tasa mínima de ASK. Usa STOP o ABSTAIN si la cobertura es insuficiente, las vistas son ambiguas, no hay contraste visual fiable o solo puedes formular una hipótesis no sustentada.

Si usas ASK, formula una única pregunta breve en español que una persona pueda responder mirando su entorno sin mapa, nombre de calle, ubicación conocida ni fotografía proxy. No digas “en la imagen” o “en la foto”. Permite no saber o no poder comprobarlo; una respuesta negativa nunca excluye automáticamente una ubicación.

Apoya la pregunta únicamente en objetos y propiedades inequívocamente visibles en los píxeles. No conviertas hipótesis en hechos, no infieras interiores, continuidad fuera del encuadre o naturaleza subterránea no visible. No atribuyas materiales, estilos o funciones arquitectónicas dudosas. Evita texto literal salvo que sea completo e inequívocamente legible; ante duda, no lo uses.

Busca una combinación contrastiva de rasgos permanentes: geometría vial, intersecciones reconocibles desde el entorno, fachadas, arcos, soportales, pasajes visibles, balcones, rampas, señalización fija o estructuras permanentes. Un objeto genérico aislado no es discriminativo. Evita comercios, publicidad, carteles, toldos y otros rasgos mutables como base distintiva.

No uses relaciones dependientes de orientación o cámara como izquierda, derecha, delante, detrás, al fondo o a través de. La cámara proxy no representa exactamente la posición ni mirada del usuario. No inventes visibilidad, GT, coordenadas, rankings, scores, aliases o IDs. El host no reescribirá la pregunta ni aplicará fallback generativo.

Descripción: {context['description_original']}
Transcript: {context['description_effective']}
Historial: {history}
Asociaciones internas autorizadas: {'; '.join(rows)}'''
