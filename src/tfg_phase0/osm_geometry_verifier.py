"""Independent OSM geometry verification for a persisted candidate reserve."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from math import atan2, degrees, isfinite
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Mapping

from shapely.geometry import LineString, Point, box, mapping
from shapely.geometry.base import BaseGeometry
from shapely.ops import nearest_points

from .f3_associations import CandidateCell, build_candidate_cell, build_osm_spatial_index
from .f3_geometry import NormalizedGeometryInventory, NormalizedOSMObject, normalize_osm_geometries
from .f3_inputs import CatalogInput, VerifiedF3Inputs
from .osm_observer_compatibility import (
    JointCompatibility, ObserverOption, assess_joint, distance_regions,
)
from .structured_osm_reranking import normalize_text, object_names

if TYPE_CHECKING:
    from .osm_candidate_scoring import CandidateScore, ScoringPolicy

CRS = "EPSG:25830"
STAGES = ("E0", "E1", "E2", "E3")
DISTANCE_RELATIONS = {"near", "next_to", "approximate_distance"}
TOPOLOGICAL_RELATIONS = {"inside", "outside", "intersects"}
CARDINAL_AXES = {"east_of": (0, 1), "west_of": (0, -1), "north_of": (1, 1), "south_of": (1, -1)}
ADDITIONAL_RELATIONS = {"between", "connected_to", "streets_into", "surrounded", *CARDINAL_AXES}
IDENTITY_TAG_KEYS = {"amenity", "building", "historic", "leisure", "man_made", "place", "tourism"}
Status = Literal["supported", "contradicted", "unverifiable"]
Ranking = Mapping[str, Any]


@dataclass(frozen=True)
class RefinementResult:
    original_description: str
    accumulated_description: str
    human_answers: tuple[str, ...]
    final_stage: str
    last_valid_ranking: Ranking
    reserve_top_n: tuple[str, ...]
    original_ct2l_ranking: Ranking | None = None
    cartographic_description: str | None = None
    human_questions: tuple[str, ...] = ()
    reviewed_text_blocks: Mapping[str, Any] | None = None
    contract_version: str = field(default="refinement_result/v1", init=False)

    @classmethod
    def from_freetext_state(
        cls,
        state: Mapping[str, Any],
        *,
        reserve_top_n: tuple[str, ...],
        original_ct2l_ranking: Ranking | None = None,
        reviewed_text_blocks: Mapping[str, Any] | None = None,
    ) -> RefinementResult:
        """Project a verified terminal DialogueVPR state without reading session files."""
        stage = state.get("final_stage")
        if state.get("status") != "completed" or stage not in STAGES:
            raise ValueError("expected a completed DialogueVPR state with final stage E0–E3")
        stages = state["stages"]
        if tuple(row["stage"] for row in stages) != STAGES[:STAGES.index(stage) + 1]:
            raise ValueError("DialogueVPR checkpoints do not match the final stage")
        answers = tuple(
            turn["answer"]["literal"] for turn in state["turns"] if turn.get("answer") is not None
        )
        if len(answers) != STAGES.index(stage):
            raise ValueError("human answers do not match the final stage")
        final = stages[-1]
        return cls(
            original_description=state["description"]["literal"],
            accumulated_description=final["transcript"],
            human_answers=answers,
            final_stage=stage,
            last_valid_ranking=final["ranking"],
            reserve_top_n=reserve_top_n,
            original_ct2l_ranking=original_ct2l_ranking,
            cartographic_description=final["qwen"]["text"],
            human_questions=tuple(
                turn["question"]["literal"] for turn in state["turns"] if turn.get("answer") is not None
            ),
            reviewed_text_blocks=reviewed_text_blocks,
        )


@dataclass(frozen=True)
class OSMSelector:
    osm_ref: str | None = None
    name: str | None = None
    any_tags: tuple[tuple[str, str], ...] = ()

    def matches(self, item: NormalizedOSMObject) -> bool:
        tags = dict(item.tags)
        name = None if self.name is None else normalize_text(self.name)
        return (
            bool(self.osm_ref or self.name or self.any_tags)
            and (self.osm_ref is None or self.osm_ref == item.osm_ref)
            and (self.name is None or any(
                entry["normalized"] == name for entry in object_names(tags)
            ))
            and (not self.any_tags or any(tags.get(key) == value for key, value in self.any_tags))
        )


@dataclass(frozen=True)
class Claim:
    claim_id: str
    text: str
    source: str
    relation: str
    target: OSMSelector | None = None
    subject: OSMSelector | None = None
    kind: Literal["geometric", "semantic", "visual", "unmapped"] = "geometric"
    distance_range_m: tuple[float, float] | None = None
    context_radius_m: float = 0.0
    negated: bool = False
    reference_frame: str = "none"
    second_target: OSMSelector | None = None
    target_entity: str | None = None
    subject_entity: str | None = None
    second_entity: str | None = None
    tolerance_m: float | None = None
    minimum_streets: int | None = None
    uncertain: bool = False
    source_span: tuple[int, int] | None = None
    expected_tag: tuple[str, str] | None = None
    minimum_surroundings: int | None = None
    maximum_angular_gap_deg: float | None = None
    source_turn: int | None = None


@dataclass(frozen=True)
class OSMReference:
    osm_ref: str
    geometry_role: str
    geometry_status: str
    geometry_reason: str | None
    tags: tuple[tuple[str, str], ...]
    geometry: Mapping[str, Any] | None

    @classmethod
    def from_object(cls, item: NormalizedOSMObject) -> OSMReference:
        return cls(item.osm_ref, item.geometry_role, item.geometry_status, item.geometry_reason,
                   item.tags, mapping(item.geometry) if item.associable and item.geometry is not None else None)


@dataclass(frozen=True)
class Evidence:
    claim: Claim
    status: Status
    reason: str
    scope: str
    limitations: tuple[str, ...]
    subject: OSMReference | None = None
    target: OSMReference | None = None
    minimum_distance_m: float | None = None
    center_distance_m: float | None = None
    center_relation_holds: bool | None = None
    additional_targets: tuple[OSMReference, ...] = ()
    shared_node_ids: tuple[int, ...] = ()
    distance_upper_bound_m: float | None = None
    distance_sample_max_m: float | None = None
    matched_tags: tuple[tuple[str, str, str], ...] = ()
    angular_gap_deg: float | None = None


@dataclass(frozen=True)
class AggregationPolicy:
    """Explicit experimental weights, keyed by claim ID. Missing weights have no effect."""

    weights: Mapping[str, tuple[float, float]]
    propose_order: bool = False

    def __post_init__(self) -> None:
        for support, contradiction in self.weights.values():
            if (not isfinite(support) or support < 0
                    or not isfinite(contradiction) or contradiction > 0):
                raise ValueError("weights must be finite: supported >= 0 and contradicted <= 0")

    def score(self, evidence: tuple[Evidence, ...]) -> float | None:
        contributions = []
        for item in evidence:
            weights = self.weights.get(item.claim.claim_id)
            if weights is not None and item.status != "unverifiable":
                contribution = weights[0 if item.status == "supported" else 1]
                if contribution:
                    contributions.append(contribution)
        return sum(contributions) if contributions else None


@dataclass(frozen=True)
class CandidateVerification:
    candidate_id: str
    ct2l_score: float | None
    osm_score: float | None
    evidence: tuple[Evidence, ...]
    joint: JointCompatibility | None = None


@dataclass(frozen=True)
class VerificationResult:
    refinement_result: RefinementResult
    osm_snapshot_id: str
    candidates: tuple[CandidateVerification, ...]
    proposed_candidate_order: tuple[str, ...]
    catalog_manifest_id: str | None
    geometry_policy: str
    projected_crs: str = CRS
    contract_version: str = field(default="osm_geometry_verification/v1", init=False)


@dataclass(frozen=True)
class VLMInput:
    """Future visual handoff, using candidate IDs across OSM and Mapillary."""

    osm_verification: VerificationResult
    visual_policy_ref: str
    mapillary_evidence_by_candidate: Mapping[str, tuple[Mapping[str, Any], ...]]
    osm_candidate_order: tuple[str, ...] | None = None
    osm_candidate_scores: tuple[CandidateScore, ...] = ()
    osm_scoring_policy: ScoringPolicy | None = None
    osm_fallback_reason: str | None = None
    osm_score_denominator: float | None = None
    cartographic_provenance: Mapping[str, Any] | None = None
    dialogue_provenance: Mapping[str, Any] | None = None
    contract_version: str = field(default="vlm_refinement_input/v1", init=False)

    def project_final_order(
        self, candidate_order: tuple[str, ...] | None = None,
    ) -> tuple[tuple[str, ...], tuple[str, ...]]:
        """Validate a visual rerank, or use exact OSM order on visual fallback."""
        reserve = self.osm_verification.refinement_result.reserve_top_n
        order = self.osm_candidate_order if candidate_order is None else candidate_order
        if order is None or len(order) != len(reserve) or set(order) != set(reserve):
            raise ValueError("visual ranking must preserve the complete reserve")
        return order, order[:10]


def _distance_range(claim: Claim) -> tuple[float, float] | None:
    interval = claim.distance_range_m
    if interval is None:
        return None
    low, high = interval
    if not isfinite(low) or not isfinite(high) or not 0 <= low <= high:
        raise ValueError(f"invalid distance interval for {claim.claim_id}")
    if claim.relation in {"near", "next_to"} and low != 0:
        raise ValueError(f"proximity requires a zero lower bound for {claim.claim_id}")
    return interval


def _observer_predicate(
    cell: BaseGeometry, target: BaseGeometry, relation: str,
    interval: tuple[float, float] | None, center: BaseGeometry,
) -> tuple[bool | None, bool | None]:
    """Evaluate existence of a possible observer position in the candidate cell."""
    if relation == "inside":
        return cell.relate_pattern(target, "T********"), target.contains(center)
    if relation == "outside":
        return not target.covers(cell), not target.covers(center)
    if relation == "intersects":
        return cell.intersects(target), target.intersects(center)

    assert interval is not None
    low, high = interval
    minimum, representative = cell.distance(target), center.distance(target)
    center_holds = low <= representative <= high
    if minimum > high:
        return False, center_holds
    if minimum >= low or center_holds:
        return True, center_holds
    # The cell is connected and distance to a geometry is continuous. If a
    # vertex reaches the lower bound, some point in the cell reaches the band.
    if any(Point(vertex).distance(target) >= low for vertex in cell.exterior.coords):
        return True, center_holds
    return None, center_holds


def _object_predicate(
    subject: BaseGeometry, target: BaseGeometry, relation: str,
    interval: tuple[float, float] | None,
) -> bool:
    if relation == "inside":
        return target.covers(subject)
    if relation == "outside":
        return target.disjoint(subject)
    if relation == "intersects":
        return subject.intersects(target)
    assert interval is not None
    low, high = interval
    return low <= subject.distance(target) <= high


def _ranking_rows(ranking: Ranking) -> dict[str, Mapping[str, Any]]:
    rows = {}
    for row in ranking["results"]:
        candidate_id = row["candidate_id"]
        score = row["cosine_similarity"]
        if not isinstance(candidate_id, str) or not candidate_id or candidate_id in rows:
            raise ValueError("ranking contains an invalid or duplicated candidate ID")
        if isinstance(score, bool) or not isinstance(score, (int, float)) or not isfinite(score):
            raise ValueError(f"invalid CT2L score for {candidate_id}")
        rows[candidate_id] = row
    return rows


def _valid_cell(cell: CandidateCell) -> bool:
    return (
        cell.geometry.geom_type == "Polygon" and not cell.geometry.is_empty
        and cell.geometry.is_valid and isfinite(cell.geometry.area) and cell.geometry.area > 0
        and not cell.center.is_empty and cell.center.geom_type == "Point"
        and all(isfinite(coord) for coord in cell.center.bounds)
        and cell.geometry.covers(cell.center)
    )


STREET_HIGHWAY_VALUES = (
    "motorway", "trunk", "primary", "secondary", "tertiary", "unclassified",
    "residential", "living_street", "pedestrian", "service",
)


def _road(item: NormalizedOSMObject) -> bool:
    return item.associable and item.geometry_role == "line" and bool(dict(item.tags).get("highway"))


def _grade(item: NormalizedOSMObject) -> tuple[str, ...]:
    tags = dict(item.tags)
    return tuple(tags.get(key, default) for key, default in (
        ("layer", "0"), ("level", ""), ("bridge", "no"), ("tunnel", "no"),
    ))


def _between_region(first, second, half_width):
    if first.geom_type != "Point" or second.geom_type != "Point" or first.equals(second):
        return None
    return LineString((first, second)).buffer(half_width, cap_style="flat")


def _cardinal_threshold(target, axis, sign, tolerance):
    return sign * target.bounds[axis + (2 if sign > 0 else 0)] + tolerance


def _cardinal_region(cell, target, relation, tolerance):
    axis, sign = CARDINAL_AXES[relation]
    threshold = _cardinal_threshold(target, axis, sign, tolerance)
    bounds = list(cell.bounds)
    index = axis + (0 if sign > 0 else 2)
    bounds[index] = max(bounds[index], threshold) if sign > 0 else min(bounds[index], -threshold)
    outer = cell.intersection(box(*bounds)) if bounds[0] < bounds[2] and bounds[1] < bounds[3] else Point()

    def accepts(point):
        return sign * (point.x if axis == 0 else point.y) > threshold

    return outer, accepts


class OSMGeometryVerifier:
    def __init__(
        self, inventory: NormalizedGeometryInventory, *,
        osm_snapshot_id: str, projected_crs: str = CRS,
        way_node_refs: Mapping[str, tuple[int, ...]] | None = None,
    ):
        if projected_crs != CRS or not osm_snapshot_id.strip():
            raise ValueError("expected a named OSM snapshot in EPSG:25830")
        self._index = build_osm_spatial_index(inventory)
        self._objects_by_ref = {item.osm_ref: item for item in inventory.objects}
        self._unlocated = tuple(item for item in inventory.objects if not item.associable)
        self._snapshot_id = osm_snapshot_id
        self._geometry_policy = inventory.geometry_policy
        self._park_areas = ()
        self._way_node_refs = dict(way_node_refs or {})

    @classmethod
    def from_f3_inputs(cls, inputs: VerifiedF3Inputs, *, park_export: tuple[Path, str] | None = None) -> OSMGeometryVerifier:
        """Build once from verified F3 inputs, including the original way topology."""
        verifier = cls(
            normalize_osm_geometries(inputs), osm_snapshot_id=inputs.snapshot.osm_snapshot_id,
            way_node_refs={f"way/{way.osm_id}": way.ordered_node_refs for way in inputs.inventory.ways},
        )
        if park_export is not None:
            from .osm_park_areas import verified_park_areas
            export, checksum = park_export
            verifier._park_areas = verified_park_areas(inputs, export, checksum)
            verifier._geometry_policy += "+complete-park-relations-sha256-" + checksum
        return verifier

    def _complete_park_evidence(self, item: Evidence, cell: CandidateCell) -> Evidence:
        claim = item.claim
        if (item.status != "unverifiable" or item.reason not in {"no_matching_osm_target_in_search",
                "target_area_required","other_matching_objects_may_exist"} or item.scope != "possible_observer"
                or claim.kind != "geometric" or claim.relation != "inside" or claim.subject is not None
                or claim.negated or claim.uncertain or claim.reference_frame != "none"
                or claim.target != OSMSelector(any_tags=(("leisure","park"),))):
            return item
        for park in self._park_areas:
            supported = self._check(claim, cell, None, park, None)
            if supported.status == "supported":
                return replace(supported, reason="complete_audited_relation_interior",
                               limitations=(*supported.limitations,"audited_multipolygon_pilot"))
        return item

    def _matching_objects(
        self, selector: OSMSelector, anchor: BaseGeometry, radius: float, *,
        require_local: bool,
    ) -> tuple[NormalizedOSMObject, ...]:
        if selector.osm_ref is not None:
            item = self._objects_by_ref.get(selector.osm_ref)
            if item is None or not selector.matches(item):
                return ()
            if require_local and item.associable and item.geometry.distance(anchor) > radius:
                return ()
            return (item,)
        positions = self._index.tree.query(anchor, predicate="dwithin", distance=radius)
        return tuple(self._index.objects[i] for i in sorted(positions)
                     if selector.matches(self._index.objects[i]))

    def _check(
        self, claim: Claim, cell: CandidateCell, subject: NormalizedOSMObject | None,
        target: NormalizedOSMObject, interval: tuple[float, float] | None,
    ) -> Evidence:
        scope = "objects" if subject else "candidate_cell" if claim.relation == "intersects" else "possible_observer"
        limitations = {
            "objects": ("2d_osm_geometry", "subject_in_candidate_context"),
            "candidate_cell": ("cell_geometry_only",),
            "possible_observer": ("observer_position_unknown", "center_is_representative"),
        }[scope]
        references = {
            "subject": OSMReference.from_object(subject) if subject else None,
            "target": OSMReference.from_object(target),
        }
        if not target.associable or (subject is not None and not subject.associable):
            return Evidence(claim, "unverifiable", "osm_geometry_unavailable", scope, limitations, **references)

        geometry = target.geometry
        if claim.relation == "inside" or (claim.relation == "outside" and subject is None):
            if target.geometry_role != "area":
                return Evidence(claim, "unverifiable", "target_area_required", scope, limitations, **references)
        if subject is None:
            source = cell.geometry
            holds, center_holds = _observer_predicate(source, geometry, claim.relation, interval, cell.center)
            center_distance = cell.center.distance(geometry)
        else:
            source = subject.geometry
            holds = _object_predicate(source, geometry, claim.relation, interval)
            center_holds = center_distance = None

        upper = sample_max = None
        if interval is not None and subject is None:
            vertices = [Point(x, y) for x, y in cell.geometry.exterior.coords]
            sample_max = max(center_distance, *(point.distance(geometry) for point in vertices))
            closest_to_center = nearest_points(cell.center, geometry)[1]
            upper = max(point.distance(closest_to_center) for point in vertices)
            if holds is None and upper < interval[0]:
                holds = False

        if holds is True:
            status, reason = "supported", "geometric_witness"
        elif holds is False and claim.target.osm_ref and (subject is None or claim.subject.osm_ref):
            status, reason = "contradicted", "incompatible_with_bound_geometry"
        elif holds is None:
            status, reason = "unverifiable", "distance_band_indeterminate"
        else:
            status, reason = "unverifiable", "other_matching_objects_may_exist"
        matched = []
        for item, selector in ((target, claim.target), (subject, claim.subject)):
            if item is None:
                continue
            tags = dict(item.tags)
            matched.extend((item.osm_ref, key, value) for key, value in selector.any_tags if tags.get(key) == value)
            if selector.name is not None:
                matched.extend((item.osm_ref, name["key"], name["value"]) for name in object_names(tags)
                               if name["normalized"] == normalize_text(selector.name))
        return Evidence(claim, status, reason, scope, limitations, **references,
                        minimum_distance_m=source.distance(geometry),
                        center_distance_m=center_distance, center_relation_holds=center_holds,
                        distance_upper_bound_m=upper, distance_sample_max_m=sample_max,
                        matched_tags=tuple(matched))

    def _observer_option(
        self, claim: Claim, cell: BaseGeometry, target: NormalizedOSMObject,
        second: NormalizedOSMObject | None = None,
    ) -> ObserverOption | None:
        geometry = target.geometry
        if not target.associable or (second is not None and not second.associable):
            return None
        relation = claim.relation
        if relation in {"inside", "outside"}:
            if target.geometry_role != "area":
                return None
            if relation == "inside":
                region = cell.intersection(geometry)
                accepts = geometry.contains
            else:
                region = cell.difference(geometry)
                accepts = geometry.disjoint
            search = outer = region
        elif relation in DISTANCE_RELATIONS:
            low, high = _distance_range(claim)
            search, outer = distance_regions(cell, geometry, low, high)
            def accepts(point):
                return low <= point.distance(geometry) <= high
        elif relation in CARDINAL_AXES:
            outer, accepts = _cardinal_region(cell, geometry, relation, claim.tolerance_m)
            search = outer
        else:
            region = _between_region(geometry, second.geometry, claim.tolerance_m)
            if region is None:
                return None
            search = outer = cell.intersection(region)
            accepts = region.covers

        refs = (target.osm_ref,) if second is None else (target.osm_ref, second.osm_ref)
        keys = (claim.target_entity, claim.second_entity)
        return ObserverOption(search, outer, accepts, tuple((key, ref) for key, ref in zip(keys, refs) if key), refs)

    def _joint(
        self, claims: tuple[Claim, ...], cell: CandidateCell, max_combinations: int,
    ) -> JointCompatibility | None:
        eligible = tuple(claim for claim in claims if claim.kind == "geometric" and claim.subject is None
                         and claim.relation not in {"intersects", "connected_to", "streets_into", "surrounded"})
        if len(eligible) < 2:
            return None
        options_by_claim = {}
        unresolved = []
        all_bound = True
        # Object claims are assessed separately, so their unresolved coreferences
        # cannot be used to certify a complete observer assignment.
        object_entities = {key for c in claims if c.subject is not None
                           for key in (c.subject_entity, c.target_entity, c.second_entity) if key}
        for claim in eligible:
            interval = _distance_range(claim) if claim.relation in DISTANCE_RELATIONS else None
            if (claim.negated or claim.uncertain or claim.target is None
                    or object_entities.intersection((claim.target_entity, claim.second_entity))
                    or (claim.relation == "outside" and not claim.target.osm_ref)
                    or (claim.relation in DISTANCE_RELATIONS and interval is None)
                    or (claim.relation in CARDINAL_AXES and (
                        claim.reference_frame != "grid" or not claim.target.osm_ref or claim.tolerance_m is None))
                    or (claim.relation == "between" and (
                        not claim.target.osm_ref or claim.second_target is None
                        or not claim.second_target.osm_ref or not claim.tolerance_m))
                    or (claim.relation not in CARDINAL_AXES and claim.reference_frame != "none")
                    or claim.relation not in DISTANCE_RELATIONS | {"inside", "outside", "between", *CARDINAL_AXES}):
                unresolved.append(claim.claim_id)
                continue

            targets = self._matching_objects(
                claim.target, cell.geometry, interval[1] if interval is not None else 0.0, require_local=False,
            )
            seconds = self._matching_objects(claim.second_target, cell.geometry, 0.0, require_local=False) \
                if claim.relation == "between" else (None,)
            if len(targets) * len(seconds) > max_combinations:
                return JointCompatibility("unverifiable", "combination_limit", (), ())
            options = tuple(option for target in targets for second in seconds
                            if (option := self._observer_option(claim, cell.geometry, target, second)) is not None)
            if options:
                options_by_claim[claim.claim_id] = options
                all_bound &= claim.target.osm_ref is not None
            else:
                unresolved.append(claim.claim_id)

        return assess_joint(cell.geometry, options_by_claim, unresolved=tuple(unresolved),
                            all_bound=all_bound, max_combinations=max_combinations)

    def _evaluate_additional(self, claim: Claim, cell: CandidateCell | None) -> Evidence:
        scope = "possible_observer" if claim.subject is None and claim.relation in {"between", *CARDINAL_AXES} else "objects"
        limitations = ("explicit_grid_axes",) if claim.relation in CARDINAL_AXES else ()
        result = Evidence(claim, "unverifiable", "missing_parameters_or_bound_geometry", scope, limitations)
        if cell is None or claim.target is None:
            return result
        relation = claim.relation
        if relation in {"connected_to", "streets_into"}:
            return self._evaluate_network(claim, cell, result)
        if relation == "surrounded":
            return self._evaluate_surroundings(claim, cell, result)
        if not claim.target.osm_ref or claim.tolerance_m is None:
            return result

        target = self._objects_by_ref.get(claim.target.osm_ref)
        if target is None or not target.associable or not claim.target.matches(target):
            return result
        result = replace(result, target=OSMReference.from_object(target))
        second = None
        if relation == "between":
            if claim.second_target is None or not claim.second_target.osm_ref or not claim.tolerance_m:
                return result
            second = self._objects_by_ref.get(claim.second_target.osm_ref)
            if (second is None or not second.associable or not claim.second_target.matches(second)
                    or _between_region(target.geometry, second.geometry, claim.tolerance_m) is None):
                return replace(result, reason="distinct_point_anchors_required")
            result = replace(result, additional_targets=(OSMReference.from_object(second),),
                             limitations=("flat_corridor_between_point_anchors",))
        if claim.subject is None:
            option = self._observer_option(claim, cell.geometry, target, second)
            assert option is not None
            holds = not option.outer.is_empty
            center_holds = option.accepts(cell.center)
            contradicts = not holds
            result = replace(result, center_relation_holds=center_holds)
        else:
            subjects = self._matching_objects(claim.subject, cell.geometry, claim.context_radius_m, require_local=True)
            if len(subjects) != 1 or not subjects[0].associable or not claim.subject.osm_ref:
                return result
            subject = subjects[0]
            if subject.osm_ref == target.osm_ref or (second is not None and subject.osm_ref == second.osm_ref):
                return result
            result = replace(result, subject=OSMReference.from_object(subject))
            if second is not None:
                region = _between_region(target.geometry, second.geometry, claim.tolerance_m)
                holds, contradicts = region.covers(subject.geometry), region.disjoint(subject.geometry)
            else:
                axis, sign = CARDINAL_AXES[relation]
                source_bounds = subject.geometry.bounds
                threshold = _cardinal_threshold(target.geometry, axis, sign, claim.tolerance_m)
                extrema = sorted((sign * source_bounds[axis], sign * source_bounds[axis + 2]))
                holds, contradicts = extrema[0] > threshold, extrema[1] <= threshold
        if holds:
            return replace(result, status="supported", reason="geometric_witness")
        if contradicts:
            return replace(result, status="contradicted", reason="incompatible_with_bound_geometry")
        return replace(result, reason="geometry_crosses_predicate_boundary")

    def _evaluate_surroundings(self, claim: Claim, cell: CandidateCell, result: Evidence) -> Evidence:
        result = replace(result, limitations=("point_anchor_only", "angular_distribution_of_nearest_footprints",
                                              "coverage_and_visibility_unknown"))
        if (claim.subject is None or not claim.subject.osm_ref or not claim.tolerance_m
                or claim.minimum_surroundings is None or claim.minimum_surroundings < 3
                or claim.maximum_angular_gap_deg is None or not 0 < claim.maximum_angular_gap_deg < 180):
            return result
        subjects = self._matching_objects(claim.subject, cell.geometry, claim.context_radius_m, require_local=True)
        if not subjects or not subjects[0].associable or subjects[0].geometry_role != "point":
            return replace(result, reason="explicit_point_anchor_required")
        subject = subjects[0]
        point = subject.geometry
        surrounding = self._matching_objects(claim.target, point, claim.tolerance_m, require_local=True)
        footprints = {}
        for item in surrounding:
            if (not item.associable or item.geometry_role != "area" or item.geometry.covers(point)
                    or item.osm_ref == subject.osm_ref):
                continue
            nearest = nearest_points(point, item.geometry)[1]
            angle = degrees(atan2(nearest.y - point.y, nearest.x - point.x)) % 360
            identity = item.geometry.normalize().wkb
            footprints.setdefault(identity, (angle, item))
        ordered = sorted(footprints.values(), key=lambda entry: entry[0])
        angles = [angle for angle, _ in ordered]
        result = replace(result, subject=OSMReference.from_object(subject),
                         additional_targets=tuple(OSMReference.from_object(item) for _, item in ordered),
                         reason="insufficient_mapped_angular_coverage")
        if len(angles) < claim.minimum_surroundings:
            return result
        largest = max(b - a for a, b in zip(angles, (*angles[1:], angles[0] + 360)))
        if largest <= claim.maximum_angular_gap_deg:
            return replace(result, status="supported", reason="angular_coverage_of_point_anchor",
                           angular_gap_deg=largest)
        return replace(result, angular_gap_deg=largest)

    def _evaluate_network(self, claim: Claim, cell: CandidateCell, result: Evidence) -> Evidence:
        result = replace(result, limitations=("mapped_topology_only", "no_access_or_turn_inference"))
        if claim.relation == "connected_to":
            if claim.subject is None or not claim.subject.osm_ref or not claim.target.osm_ref:
                return result
            subjects = self._matching_objects(claim.subject, cell.geometry, claim.context_radius_m, require_local=True)
            targets = self._matching_objects(claim.target, cell.geometry, 0.0, require_local=False)
            if not subjects or not targets or subjects[0].osm_ref == targets[0].osm_ref:
                return result
            subject, target = subjects[0], targets[0]
            result = replace(result, subject=OSMReference.from_object(subject), target=OSMReference.from_object(target))
            if not (_road(subject) and _road(target)):
                return replace(result, reason="mapped_highway_lines_required")
            left, right = (self._way_node_refs.get(item.osm_ref) for item in (subject, target))
            if not left or not right:
                return replace(result, reason="ordered_way_nodes_unavailable")
            shared = tuple(sorted(set(left).intersection(right)))
            if not shared:
                return replace(result, status="contradicted", reason="mapped_ways_share_no_node")
            if _grade(subject) != _grade(target):
                return replace(result, reason="ambiguous_grade_at_shared_node", shared_node_ids=shared)
            return replace(result, status="supported", reason="shared_way_node", shared_node_ids=shared)

        if claim.subject is not None or not claim.target.osm_ref or not claim.minimum_streets or claim.minimum_streets < 1:
            return result
        squares = self._matching_objects(claim.target, cell.geometry, claim.context_radius_m, require_local=True)
        if not squares or not squares[0].associable or squares[0].geometry_role != "area":
            return result
        square = squares[0]
        result = replace(result, target=OSMReference.from_object(square))
        boundary_nodes = self._way_node_refs.get(square.osm_ref)
        if not boundary_nodes or boundary_nodes[0] != boundary_nodes[-1]:
            return replace(result, reason="square_boundary_nodes_unavailable")
        named = {}
        streets = self._matching_objects(OSMSelector(any_tags=tuple(
            ("highway", value) for value in STREET_HIGHWAY_VALUES)), square.geometry, 0.0, require_local=True)
        for street in streets:
            refs = self._way_node_refs.get(street.osm_ref)
            name = normalize_text(dict(street.tags).get("name", ""))
            if not (_road(street) and refs and name and _grade(street) == _grade(square)):
                continue
            for ref, xy in zip((refs[0], refs[-1]), (street.geometry.coords[0], street.geometry.coords[-1])):
                if (ref in boundary_nodes and square.geometry.boundary.covers(Point(xy))
                        and not square.geometry.covers(street.geometry)):
                    named.setdefault(name, (street, ref))
        items = tuple(named.values())
        result = replace(result, additional_targets=tuple(OSMReference.from_object(item) for item, _ in items),
                         shared_node_ids=tuple(sorted({ref for _, ref in items})))
        if len(items) >= claim.minimum_streets:
            return replace(result, status="supported", reason="distinct_named_streets_end_at_square_boundary")
        return replace(result, reason="insufficient_mapped_street_endpoints")

    def _evaluate_tag(self, claim: Claim, cell: CandidateCell | None) -> Evidence:
        result = Evidence(claim, "unverifiable", "unbound_or_uncertain_attribute", "osm_attribute",
                          ("recorded_tag_only", "missing_or_different_tag_is_neutral"))
        if (cell is None or claim.target is None or claim.expected_tag is None or claim.negated or claim.uncertain):
            return result
        selector = claim.target
        named = not selector.osm_ref
        key, value = claim.expected_tag
        if named:
            if (not selector.name or not selector.any_tags or
                    any(k == key or k not in IDENTITY_TAG_KEYS for k, _ in selector.any_tags)):
                return result
            if any(selector.matches(item) for item in self._unlocated):
                return replace(result, reason="named_attribute_has_unlocated_match")
        targets = self._matching_objects(selector, cell.geometry, 0.0 if named else claim.context_radius_m, require_local=True)
        if named:
            targets = tuple(item for item in targets if item.associable and
                            cell.geometry.relate_pattern(item.geometry, "T********"))
        if len(targets) != 1 or not targets[0].associable:
            return replace(result, reason="named_attribute_not_unique_in_cell") if named else result
        target = targets[0]
        if ((claim.subject_entity and claim.target_entity and claim.subject_entity != claim.target_entity) or
                (claim.subject is not None and not claim.subject.matches(target))):
            return replace(result, reason="attribute_subject_target_mismatch")
        if named and key.startswith("building:") and (target.geometry_role != "area" or
                dict(target.tags).get("building") in {None, "no"}):
            return replace(result, reason="attribute_requires_same_building_geometry")
        result = replace(result, target=OSMReference.from_object(target), reason="expected_tag_not_confirmed")
        if dict(target.tags).get(key) == value:
            return replace(result, status="supported", reason=("unique_named_osm_tag_match" if named else "explicit_osm_tag_match"),
                           matched_tags=((target.osm_ref, key, value),))
        return result

    def _evaluate(self, claim: Claim, cell: CandidateCell | None) -> Evidence:
        scope = "objects" if claim.subject else "candidate_cell" if claim.relation == "intersects" else "possible_observer"
        if claim.kind == "semantic" and claim.relation == "attribute_equals":
            return self._evaluate_tag(claim, cell)
        if claim.kind != "geometric":
            return Evidence(claim, "unverifiable", "non_geometric_evidence", scope, (claim.kind,))
        if claim.uncertain:
            return Evidence(claim, "unverifiable", "uncertain_textual_evidence", scope, ())
        if claim.negated:
            return Evidence(claim, "unverifiable", "negation_requires_explicit_semantics", scope, ())
        if claim.relation in ADDITIONAL_RELATIONS and (
            (claim.relation in CARDINAL_AXES and claim.reference_frame == "grid")
            or (claim.relation not in CARDINAL_AXES and claim.reference_frame == "none")
        ):
            return self._evaluate_additional(claim, cell)
        if claim.reference_frame != "none" or claim.relation not in TOPOLOGICAL_RELATIONS | DISTANCE_RELATIONS:
            return Evidence(claim, "unverifiable", "unsupported_relation_or_reference_frame", scope,
                            ("observer_position_and_orientation_unknown",) if not claim.subject else ())
        if claim.target is None or (claim.relation == "outside" and not claim.target.osm_ref):
            return Evidence(claim, "unverifiable", "missing_or_ambiguous_target", scope, ())
        interval = _distance_range(claim) if claim.relation in DISTANCE_RELATIONS else None
        if claim.relation in DISTANCE_RELATIONS and interval is None:
            return Evidence(claim, "unverifiable", "distance_threshold_not_configured", scope, ())
        if cell is None:
            return Evidence(claim, "unverifiable", "candidate_geometry_unavailable", scope, ())

        subjects = (None,) if claim.subject is None else self._matching_objects(
            claim.subject, cell.geometry, claim.context_radius_m, require_local=True,
        )
        if not subjects:
            return Evidence(claim, "unverifiable", "no_matching_osm_subject_in_context", scope,
                            ("osm_coverage_may_be_incomplete",))
        for subject in subjects:
            if subject is not None and not subject.associable:
                return Evidence(claim, "unverifiable", "osm_geometry_unavailable", scope, (),
                                subject=OSMReference.from_object(subject))
        best = None
        for subject in subjects:
            anchor = cell.geometry if subject is None else subject.geometry
            targets = self._matching_objects(claim.target, anchor, interval[1] if interval else 0.0,
                                             require_local=False)
            for target in targets:
                if subject is not None and subject.osm_ref == target.osm_ref:
                    continue
                evidence = self._check(claim, cell, subject, target, interval)
                if evidence.status == "supported":
                    return evidence
                if best is None:
                    best = evidence
        if best is not None:
            return best
        return Evidence(claim, "unverifiable", "no_matching_osm_target_in_search", scope,
                        ("osm_coverage_may_be_incomplete",))

    @staticmethod
    def _consistent_attributes(evidence):
        owners = {item.claim.target_entity for item in evidence if item.status == "supported"
                  and item.claim.relation == "attribute_equals" and item.claim.target_entity}
        if not owners:
            return evidence
        references = {owner: set() for owner in owners}
        for item in evidence:
            if item.status != "supported":
                continue
            for entity, obj in ((item.claim.target_entity, item.target), (item.claim.subject_entity, item.subject)):
                if entity in references and obj is not None:
                    references[entity].add(obj.osm_ref)
        conflicts = {entity for entity, matches in references.items() if len(matches) > 1}
        return tuple(replace(item, status="unverifiable", reason="conflicting_osm_referent_in_cell", matched_tags=())
                     if item.status == "supported" and item.claim.relation == "attribute_equals"
                     and item.claim.target_entity in conflicts else item for item in evidence)

    def verify(
        self, refinement_result: RefinementResult, claims: tuple[Claim, ...],
        cells: Mapping[str, CandidateCell], *, projected_crs: str = CRS,
        catalog_manifest_id: str | None = None, policy: AggregationPolicy | None = None,
        joint_max_combinations: int = 256,
    ) -> VerificationResult:
        if type(joint_max_combinations) is not int or joint_max_combinations < 1:
            raise ValueError("joint combination limit must be positive")
        reserve = refinement_result.reserve_top_n
        if projected_crs != CRS or refinement_result.final_stage not in STAGES:
            raise ValueError("expected candidate cells in EPSG:25830 and final stage E0–E3")
        if len(reserve) != len(set(reserve)) or any(not isinstance(i, str) or not i for i in reserve):
            raise ValueError("reserve contains an invalid or duplicated candidate ID")
        if len(claims) != len({claim.claim_id for claim in claims}):
            raise ValueError("duplicate claim ID")
        for claim in claims:
            if not isfinite(claim.context_radius_m) or claim.context_radius_m < 0:
                raise ValueError(f"invalid context radius for {claim.claim_id}")
            if claim.tolerance_m is not None and (not isfinite(claim.tolerance_m) or claim.tolerance_m < 0):
                raise ValueError(f"invalid tolerance for {claim.claim_id}")
        rows = _ranking_rows(refinement_result.last_valid_ranking)
        candidates = []
        for candidate_id in reserve:
            cell = cells.get(candidate_id)
            if cell is not None and cell.candidate_id != candidate_id:
                raise ValueError("cell and reserve candidate IDs differ")
            usable_cell = cell if cell is not None and _valid_cell(cell) else None
            evidence = self._consistent_attributes(tuple(self._evaluate(claim, usable_cell) for claim in claims))
            if self._park_areas and usable_cell is not None and len(evidence) == 1:
                evidence = (self._complete_park_evidence(evidence[0], usable_cell),)
            row = rows.get(candidate_id)
            candidates.append(CandidateVerification(
                candidate_id, None if row is None else row["cosine_similarity"],
                policy.score(evidence) if policy is not None else None, evidence,
                self._joint(claims, usable_cell, joint_max_combinations) if usable_cell is not None else None,
            ))

        order = tuple(rows)
        if policy is not None and policy.propose_order:
            scores = {item.candidate_id: item.osm_score for item in candidates if item.osm_score is not None}
            scored = tuple(candidate_id for candidate_id in order if candidate_id in scores)
            updated = iter(sorted(scored, key=scores.__getitem__, reverse=True))
            order = tuple(next(updated) if candidate_id in scores else candidate_id for candidate_id in order)
        return VerificationResult(refinement_result, self._snapshot_id, tuple(candidates), order,
                                  catalog_manifest_id, self._geometry_policy)

    def verify_catalog(
        self, refinement_result: RefinementResult, claims: tuple[Claim, ...],
        catalog: CatalogInput, *, policy: AggregationPolicy | None = None,
        joint_max_combinations: int = 256,
    ) -> VerificationResult:
        if catalog.projected_crs != CRS:
            raise ValueError("expected an F1 catalog in EPSG:25830")
        reserve = set(refinement_result.reserve_top_n)
        cells = {item.candidate_id: build_candidate_cell(item, catalog.cell_size_m)
                 for item in catalog.candidates if item.candidate_id in reserve}
        return self.verify(refinement_result, claims, cells, projected_crs=catalog.projected_crs,
                           catalog_manifest_id=catalog.manifest_id, policy=policy,
                           joint_max_combinations=joint_max_combinations)
