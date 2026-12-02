"""Conservative intersection of observer constraints in EPSG:25830."""

from dataclasses import dataclass
from itertools import product
from math import prod
from typing import Callable, Mapping

from shapely import Point, box, get_parts, union_all
from shapely.geometry import mapping
from shapely.geometry.base import BaseGeometry


@dataclass(frozen=True)
class ObserverOption:
    search: BaseGeometry
    outer: BaseGeometry
    accepts: Callable[[Point], bool]
    bindings: tuple[tuple[str, str], ...]
    osm_refs: tuple[str, ...]


@dataclass(frozen=True)
class JointCompatibility:
    status: str
    reason: str
    claim_ids: tuple[str, ...]
    unresolved_claim_ids: tuple[str, ...]
    witness: tuple[float, float] | None = None
    witness_osm_refs: tuple[tuple[str, ...], ...] = ()
    search_region: Mapping | None = None
    search_area_fraction: float | None = None


def distance_regions(cell, target, low, high):
    """Search in an approximate annulus, with a safe envelope for exclusion."""
    x0, y0, x1, y1 = target.bounds
    outer = cell.intersection(box(x0 - high, y0 - high, x1 + high, y1 + high)) if high else cell.intersection(target)
    search = cell.intersection(target.buffer(high) if high else target)
    if low:
        search = search.difference(target.buffer(low))
    return search, outer


def witnesses(region):
    for part in get_parts(region):
        if part.is_empty:
            continue
        yield part.representative_point()
        if part.geom_type in {"Polygon", "LineString"}:
            boundary = part.exterior if part.geom_type == "Polygon" else part
            yield from (Point(x, y) for x, y in boundary.coords)


def assess_joint(
    cell: BaseGeometry, options_by_claim: Mapping[str, tuple[ObserverOption, ...]], *,
    unresolved: tuple[str, ...], all_bound: bool, max_combinations: int,
) -> JointCompatibility:
    claim_ids = tuple(options_by_claim)
    if len(claim_ids) < 2:
        return JointCompatibility("unverifiable", "fewer_than_two_evaluable_constraints", claim_ids, unresolved)
    if prod(map(len, options_by_claim.values())) > max_combinations:
        return JointCompatibility("unverifiable", "combination_limit", claim_ids, unresolved)

    regions = []
    coherent = possible = False
    witness = None
    witness_refs = ()
    for options in product(*options_by_claim.values()):
        bindings = {}
        for option in options:
            for key, ref in option.bindings:
                bindings.setdefault(key, set()).add(ref)
        if any(len(refs) > 1 for refs in bindings.values()):
            continue
        coherent = True
        outer = search = cell
        for option in options:
            outer = outer.intersection(option.outer)
            if outer.is_empty:
                break
            search = search.intersection(option.search)
        if outer.is_empty:
            continue
        possible = True
        regions.append(search)
        if witness is None:
            witness = next((point for point in witnesses(search)
                            if all(option.accepts(point) for option in options)), None)
            if witness is not None:
                witness_refs = tuple(option.osm_refs for option in options)

    if witness is not None and not unresolved:
        status, reason = "supported", "common_position_witness"
    elif coherent and not possible and all_bound and not unresolved:
        status, reason = "contradicted", "disjoint_bound_constraints"
    else:
        status, reason = "unverifiable", (
            "unresolved_constraints" if unresolved else
            "no_coherent_reference_assignment" if not coherent else
            "no_common_position_among_mapped_alternatives" if not possible else
            "no_exact_witness_in_search_region"
        )
    region = union_all(regions) if regions else None
    return JointCompatibility(
        status, reason, claim_ids, unresolved,
        (witness.x, witness.y) if witness is not None else None, witness_refs,
        mapping(region) if region is not None else None,
        min(1.0, region.area / cell.area) if region is not None else 0.0 if not possible else None,
    )
