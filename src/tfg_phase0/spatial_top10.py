"""Agrupamiento geométrico del Top-10 a partir de las celdas candidatas."""

from itertools import combinations
from math import isfinite
from typing import Any, Mapping, Sequence

from .crs import wgs84_to_epsg25830
from .interactive_dialogue import cluster_ranked_candidates


TOP10_SIZE = 10
DEFAULT_MINIMUM_CANDIDATES = 5
DEFAULT_MAXIMUM_GAP_M = 100.0
DISTANCE_TOLERANCE_M = 1e-6


def validate_group_limits(minimum_candidates, maximum_gap_m):
    if type(minimum_candidates) is not int or not 2 <= minimum_candidates <= TOP10_SIZE:
        raise ValueError("El mínimo de candidatos debe estar entre 2 y 10")
    if maximum_gap_m is not None and (not isfinite(maximum_gap_m) or maximum_gap_m < 0):
        raise ValueError("El límite de dispersión debe ser finito y no negativo")


def _connected(start, allowed, graph):
    connected = {start}
    pending = [start]
    while pending:
        neighbours = (graph[pending.pop()] & allowed) - connected
        connected.update(neighbours)
        pending.extend(neighbours)
    return connected


def _maximum_gap(members, distances):
    return max((distances[frozenset(pair)] for pair in combinations(members, 2)), default=0.0)


def _group_order(ranks):
    return -len(ranks), -sum(1 / rank for rank in ranks), ranks


def _compact_subsets(members, graph, distances, minimum_candidates, maximum_gap_m):
    if len(members) < minimum_candidates:
        return
    gap = _maximum_gap(members, distances)
    if maximum_gap_m is None or gap <= maximum_gap_m + DISTANCE_TOLERANCE_M:
        yield members, gap
        return
    for size in range(len(members) - 1, minimum_candidates - 1, -1):
        for subset in combinations(members, size):
            gap = _maximum_gap(subset, distances)
            if gap <= maximum_gap_m + DISTANCE_TOLERANCE_M and len(
                _connected(subset[0], set(subset), graph)
            ) == size:
                yield subset, gap


def _shares_edge_or_area(left, right):
    from shapely.ops import snap

    aligned = snap(right, left, DISTANCE_TOLERANCE_M)
    overlap = left.intersection(aligned)
    # Ignore sub-micrometre overlap strips produced by numerical noise.
    return (left.boundary.intersection(aligned.boundary).length > DISTANCE_TOLERANCE_M
            or overlap.area > min(left.length, aligned.length) * DISTANCE_TOLERANCE_M)


def _polygon_groups(rows, cells, radius_m, minimum_candidates, maximum_gap_m, include_diagonal):
    from shapely.geometry import mapping, shape
    from shapely.ops import transform, unary_union

    indices = [row["candidate_id"] for row in rows]
    missing = set(indices) - cells.keys()
    if missing:
        raise ValueError("Faltan polígonos del Top-10")
    polygons = {key: shape(cells[key]) for key in indices}
    if any(poly.geom_type not in {"Polygon", "MultiPolygon"} or not poly.is_valid or poly.is_empty
           for poly in polygons.values()):
        raise ValueError("Geometría de celda inválida")
    projected = {key: transform(lambda lon, lat: wgs84_to_epsg25830(lat, lon), poly)
                 for key, poly in polygons.items()}
    graph = {key: set() for key in indices}
    distances = {}
    for left, right in combinations(indices, 2):
        distance = projected[left].distance(projected[right])
        distances[frozenset((left, right))] = distance
        if distance > radius_m + DISTANCE_TOLERANCE_M:
            continue
        if (not include_diagonal and distance <= DISTANCE_TOLERANCE_M
                and not _shares_edge_or_area(projected[left], projected[right])):
            continue
        graph[left].add(right)
        graph[right].add(left)
    remaining = set(indices)
    proposals = []
    for start in indices:
        if start not in remaining:
            continue
        connected = _connected(start, remaining, graph)
        remaining.difference_update(connected)
        members = tuple(key for key in indices if key in connected)
        proposals.extend(_compact_subsets(members, graph, distances, minimum_candidates, maximum_gap_m))

    ranks = {key: index for index, key in enumerate(indices, 1)}
    proposals.sort(key=lambda item: _group_order(tuple(ranks[key] for key in item[0])))
    assigned = set()
    groups = []
    for members, gap in proposals:
        if assigned.intersection(members):
            continue
        assigned.update(members)
        union = unary_union([polygons[key] for key in members])
        area = unary_union([projected[key] for key in members]).area
        groups.append((members, mapping(union), round(gap, 6), round(area, 2)))
    summary = {
        "radius_m": radius_m,
        "minimum_candidates": minimum_candidates,
        "maximum_group_gap_m": maximum_gap_m,
        "include_diagonal": include_diagonal,
        "isolated_candidate_ids": [key for key in indices if not graph[key]],
        "ungrouped_candidate_ids": [key for key in indices if key not in assigned],
        "includes_top1_in_group": bool(indices and indices[0] in assigned),
        "maximum_intercell_gap_m": round(max(distances.values(), default=0.0), 6),
    }
    return groups, summary


def spatial_top10_summary(
    results: Sequence[Mapping[str, Any]], *, radius_m: float,
    cell_geometries: Mapping[str, Mapping[str, Any]] | None = None,
    minimum_candidates: int = 2,
    maximum_gap_m: float | None = None,
    include_diagonal: bool = True,
) -> dict[str, Any]:
    """Evalúa grupos conectados del prefijo de diez y conserva el ranking."""
    if not isfinite(radius_m) or radius_m < 0:
        raise ValueError("El radio debe ser finito y no negativo")
    validate_group_limits(minimum_candidates, maximum_gap_m)
    rows = [{**row, "rank": index} for index, row in enumerate(results[:TOP10_SIZE], 1)]
    by_id = {row["candidate_id"]: row for row in rows}
    if len(by_id) != len(rows):
        raise ValueError("El Top-10 contiene candidatos duplicados")
    summary = None
    if cell_geometries is None:
        if radius_m == 0:
            raise ValueError("Radio cero requiere geometrías de celda")
        if maximum_gap_m is not None:
            raise ValueError("El límite entre polígonos requiere geometrías de celda")
        groups = cluster_ranked_candidates({"results": rows}, None, reserve_size=TOP10_SIZE, radius_m=radius_m)
        members_and_geometry = (
            (group.candidate_ids, {"type": "MultiPoint", "coordinates": [
                [by_id[key]["longitude"], by_id[key]["latitude"]] for key in group.candidate_ids
            ]}, None, None) for group in groups if len(group.candidate_ids) >= minimum_candidates
        )
    else:
        members_and_geometry, summary = _polygon_groups(
            rows, cell_geometries, radius_m, minimum_candidates, maximum_gap_m, include_diagonal
        )
    features = []
    for keys, geometry, gap, area in members_and_geometry:
        members = [by_id[key] for key in keys]
        features.append({
            "type": "Feature",
            "geometry": geometry,
            "properties": {
                "candidate_ids": list(keys),
                "ranks": [row["rank"] for row in members],
                "candidate_count": len(members),
                "best_rank": members[0]["rank"],
                "includes_top1": members[0]["rank"] == 1,
                "maximum_intercell_gap_m": gap,
                "area_m2": area,
                "reciprocal_rank_sum": sum(1 / row["rank"] for row in members),
            },
        })
    features.sort(key=lambda feature: _group_order(tuple(feature["properties"]["ranks"])))
    for group_id, feature in enumerate(features, 1):
        feature["properties"]["group_id"] = group_id
    collection = {"type": "FeatureCollection", "features": features}
    if summary is not None:
        collection["summary"] = summary
    return collection
