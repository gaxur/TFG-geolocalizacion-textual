"""Composición de los módulos opcionales sobre el handoff obligatorio Qwen/CT2L."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from itertools import product
from time import monotonic
from typing import Any, Callable, Mapping

from .dialogue_continuity import PARTIAL_POLICY, PARTIAL_STOP
from .mapillary_visual_pilot import reject_ground_truth


@dataclass(frozen=True)
class RefinementModules:
    dialogue: bool = False
    osm: bool = False
    vlm: bool = False


FACTORIAL_LOCATION_COUNT = 50
FACTORIAL_REGIONS = ("centro", "retiro")
FACTORIAL_PROVISIONAL_STRATA = {"short": 8, "medium": 9, "long": 8}

# Proyección del ejecutor de Centro ya admitida por la instalación de PGX.
# No ampliar las particiones históricas ni publicar el texto o la referencia.
PGX_DEVELOPMENT_ID_SHA256 = "558f9b02db0bb486d73c4360977b8532574fba24fcbd5936b041a0ccc6c43f9f"
PGX_DEVELOPMENT_TEXT_SHA256 = "bd322fb6aa89e4789f2281590ccd6c919288596e6a403992204b4aaea803693c"


def pgx_development_case(identifier: str) -> bool:
    return isinstance(identifier, str) and sha256(identifier.encode()).hexdigest() == PGX_DEVELOPMENT_ID_SHA256


def plan_factorial_runs(locations: list[Mapping[str, str]], *, development=False) -> list[dict[str, Any]]:
    """Materializa las combinaciones del protocolo sin leer observaciones ni lanzar etapas."""
    if any(set(row) != {"location_id", "region", "description_length"} for row in locations):
        raise ValueError("Se requieren identificadores y estratos de las ubicaciones")
    identifiers = [row["location_id"] for row in locations]
    case_count = 1 if development else FACTORIAL_LOCATION_COUNT
    if (len(locations) != case_count
            or any(not isinstance(value, str) or not value or value != value.strip() for value in identifiers)
            or len(set(identifiers)) != case_count):
        raise ValueError(f"El factorial requiere {case_count} identificadores de ubicación distintos")
    expected = {(region, length): count for region in FACTORIAL_REGIONS
                for length, count in FACTORIAL_PROVISIONAL_STRATA.items()}
    observed = Counter((row["region"], row["description_length"]) for row in locations)
    if development:
        from .h26_h37_reference_access import ALLOWED_IDS

        pgx = pgx_development_case(identifiers[0]) and locations[0]["region"] == "centro"
        if (identifiers[0] not in ALLOWED_IDS and not pgx) or not observed.keys() <= expected.keys():
            raise ValueError("El bloque requiere una escena admitida de desarrollo y su estrato")
    elif any(pgx_development_case(identifier) for identifier in identifiers):
        raise ValueError("El expediente de desarrollo de PGX queda fuera de campaña")
    elif observed != expected:
        raise ValueError("La distribución provisional de longitudes debe ser 8/9/8 por región")

    variants = tuple(
        (f"D{int(dialogue)}-O{int(osm)}-V{int(vlm)}", RefinementModules(dialogue, osm, vlm))
        for dialogue, osm, vlm in product((False, True), repeat=3)
    )
    return [
        {**location, "variant": name, "modules": stages}
        for location in sorted(locations, key=lambda row: row["location_id"])
        for name, stages in variants
    ]


@dataclass(frozen=True)
class OptionalStage:
    candidate_order: tuple[str, ...]
    scores: Mapping[str, Any]
    evidence: Any
    fallback: str | None = None


@dataclass(frozen=True)
class ReleasedOptionalFailure:
    code: str


def run_refinements(
    handoff: Mapping[str, Any],
    modules: RefinementModules,
    *,
    osm: Callable[[Mapping[str, Any]], OptionalStage | ReleasedOptionalFailure] | None = None,
    vlm: Callable[[Mapping[str, Any], OptionalStage | None], OptionalStage | ReleasedOptionalFailure] | None = None,
) -> dict[str, Any]:
    """Las etapas reciben la misma reserva y el VLM puede consultar la evidencia OSM."""
    reject_ground_truth(handoff)
    refinement = handoff["refinement_result"]
    provenance = handoff["provenance"]
    literal_osm_development = (
        provenance.get("ct2l_input_mode") == "archived_development_literal"
        and isinstance(refinement.get("original_description"), str)
        and bool(refinement["original_description"].strip())
        and modules == RefinementModules(osm=True)
    )
    if (refinement["contract_version"] != "refinement_result/v1"
            or not (refinement["cartographic_description"] or literal_osm_development)
            or provenance.get("dialogue_enabled", True) is not modules.dialogue):
        raise ValueError("El handoff Qwen/CT2L no corresponde a la variante de diálogo")
    if not modules.dialogue and (refinement["final_stage"] != "E0" or refinement["human_answers"]):
        raise ValueError("El recorrido sin diálogo debe partir del E0 persistido")
    dialogue_state = "completed" if modules.dialogue else "disabled"
    if provenance.get("stop_code") == PARTIAL_STOP:
        continuation = provenance.get("dialogue_continuation", {})
        rounds = continuation.get("completed_rounds")
        if (not modules.dialogue or continuation.get("policy") != PARTIAL_POLICY
                or rounds not in range(3) or refinement["final_stage"] != f"E{rounds}"
                or len(refinement["human_answers"]) != rounds):
            raise ValueError("El handoff no acredita el diálogo parcial")
        dialogue_state = "partial"
    if (modules.osm and osm is None) or (modules.vlm and vlm is None):
        raise ValueError("Falta el adaptador de un módulo activado")

    reserve = tuple(refinement["reserve_top_n"])
    rows = refinement["last_valid_ranking"]["results"]
    if len(reserve) != 50 or len(set(reserve)) != 50 or reserve != tuple(
        row["candidate_id"] for row in rows[:50]
    ):
        raise ValueError("La reserva debe ser el Top-50 CT2L en su orden original")

    def validate(stage: OptionalStage, prior: tuple[str, ...]) -> None:
        if len(stage.candidate_order) != len(reserve) or set(stage.candidate_order) != set(reserve):
            raise ValueError("El módulo debe conservar los 50 candidatos de CT2L")
        if set(stage.scores) != set(reserve):
            raise ValueError("El módulo debe preservar una entrada de puntuación por candidato")
        if stage.fallback is not None and stage.candidate_order != prior:
            raise ValueError("El fallback requiere el orden exacto de entrada")

    latencies = {}
    failures = {}
    osm_stage = vlm_stage = None
    order = reserve
    if modules.osm and osm is not None:
        start = monotonic()
        osm_stage = osm(handoff)
        latencies["osm"] = monotonic() - start
        if isinstance(osm_stage, ReleasedOptionalFailure):
            failures["osm"], osm_stage = osm_stage.code, None
        else:
            validate(osm_stage, order)
            order = osm_stage.candidate_order
    if modules.vlm and vlm is not None:
        start = monotonic()
        vlm_stage = vlm(handoff, osm_stage)
        latencies["vlm"] = monotonic() - start
        if isinstance(vlm_stage, ReleasedOptionalFailure):
            failures["vlm"], vlm_stage = vlm_stage.code, None
        else:
            validate(vlm_stage, order)
            order = vlm_stage.candidate_order
    return {
        "refinement_result": refinement,
        "provenance": provenance,
        "modules": modules,
        "osm": osm_stage,
        "vlm": vlm_stage,
        "final_order": order,
        "visible_top10": order[:10],
        "latencies_seconds": latencies,
        **({"released_failures": failures} if failures else {}),
        "execution_states": {
            "dialogue": dialogue_state,
            "osm": "technical_failure" if "osm" in failures else _status(osm_stage),
            "vlm": "technical_failure" if "vlm" in failures else _status(vlm_stage),
        },
    }


def _status(stage: OptionalStage | None) -> str:
    if stage is None:
        return "disabled"
    return "fallback" if stage.fallback is not None else "completed"
