"""Política CPU reproducible para agrupar panoramas y vistas complementarias."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

YAW_ORDER = (0, 90, 180, 270)
CONFIGURATIONS = ("PANO", "ATLAS_4", "MULTI_4")


class VisualInputError(ValueError):
    pass


def select_views(records: Sequence[Mapping[str, Any]], configuration: str) -> dict[str, list[dict[str, Any]]]:
    if configuration not in CONFIGURATIONS:
        raise VisualInputError("configuración visual desconocida")
    forbidden = ("ground_truth", "latitude", "longitude", "rank", "score", "query_id")
    grouped: dict[str, list[Mapping[str, Any]]] = {"A": [], "B": []}
    for record in records:
        if any(key in record for key in forbidden):
            raise VisualInputError("la selección contiene GT, ranking o posición")
        group = record.get("candidate_group")
        if group not in grouped:
            raise VisualInputError("grupo de candidato inválido")
        grouped[group].append(record)
    selected: dict[str, list[dict[str, Any]]] = {}
    for group in ("A", "B"):
        rows = grouped[group]
        if configuration == "PANO":
            matches = [row for row in rows if row.get("role") == "panorama"]
        elif configuration == "ATLAS_4":
            matches = [row for row in rows if row.get("role") == "rectilinear_atlas_4"]
        else:
            by_yaw = {row.get("yaw_deg"): row for row in rows if row.get("role") == "rectilinear_perspective"}
            matches = [by_yaw[yaw] for yaw in YAW_ORDER if yaw in by_yaw]
            if tuple(by_yaw) != YAW_ORDER:
                raise VisualInputError("MULTI_4 requiere exactamente los cuatro yaw ordenados")
        expected = 4 if configuration == "MULTI_4" else 1
        if len(matches) != expected:
            raise VisualInputError(f"{configuration} incompleta para grupo {group}")
        selected[group] = [
            {
                "image_alias": row["image_alias"],
                "role": row["role"],
                "yaw_deg": row.get("yaw_deg"),
                "logical_path": row["logical_path"],
                "sha256": row["sha256"],
            }
            for row in matches
        ]
    if len(selected["A"]) != len(selected["B"]):
        raise VisualInputError("presupuesto visual asimétrico")
    return selected
