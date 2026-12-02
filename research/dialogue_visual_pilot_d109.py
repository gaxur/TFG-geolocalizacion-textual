"""Contratos CPU para preparar el piloto comparativo D109 sin inferencia."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from research.dialogue_visual_uncertainty_d106 import UNCERTAINTY_SUFFIX


PROTOCOL_ID = "d109-qwen3-vl-v0-v1-paired-development-v1"
V1_PROMPT_VERSION = "visual-question-user-environment-v1"
V1_INSTRUCTION = (
    "En ASK formula una sola pregunta visual breve en español dirigida a una persona que está en el lugar, "
    "terminada en ?, y permite que responda libremente. Las fotografías Mapillary son evidencias aproximadas "
    "tomadas por cámaras: no son la vista del usuario, no prueban por sí solas ausencia en el lugar y una relación "
    "dentro del encuadre no es necesariamente respondible in situ. Prioriza la diferencia visual comprobable que "
    "mejor separe dos slots. Evita presuposiciones no justificadas y usa relaciones espaciales solo si la persona "
    "podría comprobarlas desde su entorno. No menciones imágenes, fotos, fotografías, cámaras, encuadres, paneles, "
    "candidatos, slots, aliases, IDs, coordenadas ni ranks. Emite STOP si solo hay presencia en una vista, ausencia "
    "no verificable, una relación relativa al encuadre, cobertura insuficiente o ninguna pregunta segura y "
    "discriminativa."
)


class D109ContractError(ValueError):
    pass


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_sha256(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def build_v1_prompt(context: Mapping[str, Any], alias_map: Mapping[str, Any]) -> str:
    history = " | ".join(
        f"P{index}:{row.get('question', '')} R{index}:{row.get('answer_literal', '')} "
        f"({row.get('answer_interpretation', {}).get('kind', 'unknown')})"
        for index, row in enumerate(context.get("history", []), 1)
    ) or "ninguno"
    panel = "; ".join(f"{slot}={','.join(images) or 'sin imagen'}" for slot, images in alias_map["associations"].items())
    return (
        'Genera JSON visual compacto. ASK={"a":"A","q":"núcleo de pregunta?","c":["C?","C?"],'
        '"i":["I?","I?"]}. STOP={"a":"S","r":"D|C|Q|A"}.\n'
        f"{V1_INSTRUCTION} No incluyas cláusula de «no lo sé»: el host añadirá exactamente «{UNCERTAINTY_SUFFIX}» "
        "Sin markdown ni explicación.\n"
        f"Original: {context['description_original']}\n"
        f"Texto CT2L: {context['description_effective']}\n"
        f"Historial: {history}\nPanel: {panel}"
    )


def validate_protocol(config: Mapping[str, Any]) -> None:
    if config.get("protocol_id") != PROTOCOL_ID or config.get("status") != "frozen_design_not_authorized_for_inference":
        raise D109ContractError("identidad o estado D109 inválido")
    if config.get("enabled") is not False:
        raise D109ContractError("D109 debe permanecer deshabilitado")
    constraints = config.get("constraints", {})
    if any(constraints.get(key) is not False for key in constraints):
        raise D109ContractError("D109 contiene una capacidad no autorizada")
    if config.get("reserved_variants") != ["V2", "V3", "V4", "V5"]:
        raise D109ContractError("variantes posteriores no reservadas")
    panel = config.get("panel_policy", {})
    query_ids = panel.get("query_ids", [])
    if not query_ids or len(query_ids) != len(set(query_ids)) or any(value.startswith("H3") and int(value[1:]) >= 38 for value in query_ids):
        raise D109ContractError("cohorte development inválida")
    if panel.get("selection_uses_ground_truth") or panel.get("selection_uses_references"):
        raise D109ContractError("selección contaminada")


def validate_prepared_package(package: Mapping[str, Any]) -> None:
    if package.get("contract_version") != "dialogue-visual-questioner-pilot-package-d109-v1":
        raise D109ContractError("contrato de paquete inválido")
    if package.get("status") != "prepared_awaiting_authorization_and_outputs":
        raise D109ContractError("paquete D109 no debe contener resultados")
    if package.get("ground_truth_used") is not False or package.get("reference_images_used") is not False:
        raise D109ContractError("paquete contaminado")
    panels = package.get("panels")
    if not isinstance(panels, list) or len(panels) < 4:
        raise D109ContractError("se requieren varios paneles")
    seen_queries: set[str] = set()
    seen_panels: set[str] = set()
    for panel in panels:
        if panel["query_id"] in seen_queries or panel["panel_id"] in seen_panels:
            raise D109ContractError("panel o consulta duplicado")
        seen_queries.add(panel["query_id"])
        seen_panels.add(panel["panel_id"])
        if len(panel.get("candidates", [])) != 4 or len(panel.get("images", [])) != 4:
            raise D109ContractError("panel no simétrico 4/4")
        if panel.get("outputs") != []:
            raise D109ContractError("D109 no puede contener inferencias")
        candidate_refs = {row["candidate_ref"] for row in panel["candidates"]}
        if len(candidate_refs) != 4 or {row["candidate_ref"] for row in panel["images"]} != candidate_refs:
            raise D109ContractError("asociación panel-imagen inválida")
        for image in panel["images"]:
            if image.get("visual_quality_status") not in {"metadata_only_not_human_reviewed", "human_reviewed"}:
                raise D109ContractError("estado de calidad inválido")


def metric_definitions() -> dict[str, str]:
    return {
        "formal_ask_rate": "ASK committed y válido / outputs planificados",
        "model_stop_rate": "STOP emitido por el modelo / outputs planificados",
        "technical_fallback_rate": "fallback técnico / outputs planificados",
        "accept_transform_reject_rate": "categorías D107 sobre ASK; TRANSFORM no altera el texto evaluado",
        "verifiable_grounding_rate": "outputs con grounding verificable / outputs semánticamente evaluables",
        "discriminative_question_rate": "ASK con discriminación supported / ASK evaluables",
        "in_situ_answerable_rate": "ASK respondibles in situ / ASK evaluables",
        "unsafe_presupposition_rate": "ASK con presupposition fail / ASK evaluables",
        "latency_ms": "carga, prefill/generación y total por output, sin imputar fallos",
        "tokens": "tokens de entrada, visuales y salida por output",
        "memory_bytes": "pico CUDA asignado/reservado y RAM disponible por ejecución"
    }


def validate_blind_review(review: Mapping[str, Any]) -> None:
    status = review.get("status")
    if status == "template_pending_outputs":
        if review.get("records") != [] or review.get("reviewer_pseudonym") is not None or review.get("reviewed_at_utc") is not None:
            raise D109ContractError("plantilla previa contiene revisión")
        return
    if status not in {"pending", "reviewed"}:
        raise D109ContractError("estado de revisión inválido")
    records = review.get("records", [])
    if not records:
        raise D109ContractError("revisión sin casos")
    for record in records:
        arms = record.get("arm_reviews", [])
        if len(arms) != 2 or len({row.get("blind_output_id") for row in arms}) != 2:
            raise D109ContractError("brazos ciegos inválidos")
        for arm in arms:
            outcome = arm.get("outcome_class")
            decision = arm.get("overall_decision")
            if outcome == "technical_fallback":
                if decision != "technical_failure" or arm.get("assessment_status") != "not_applicable_technical":
                    raise D109ContractError("fallback técnico puntuado semánticamente")
            elif status == "reviewed":
                if arm.get("assessment_status") != "reviewed" or decision == "pending" or not arm.get("justification_es"):
                    raise D109ContractError("brazo semántico incompleto")
                if decision == "acceptable" and not (
                    arm.get("candidate_discrimination") == "supported"
                    and arm.get("evidence_sufficiency") == "sufficient"
                    and arm.get("user_answerable_in_situ") == "yes"
                    and arm.get("presupposition_safe") == "pass"
                    and arm.get("media_reference") == "none"
                    and arm.get("ask_stop_appropriateness") == "appropriate"
                ):
                    raise D109ContractError("aceptación sin gates D109")
