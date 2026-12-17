from dataclasses import asdict, replace
from hashlib import sha256
from pathlib import Path
import json

import pytest
from shapely import LineString, Point, Polygon, box

from src.tfg_phase0.dialogue_freetext_v1 import render_literal_transcript
from src.tfg_phase0.f3_associations import CandidateCell
from src.tfg_phase0.f3_geometry import (
    GEOMETRY_POLICY,
    NormalizedGeometryInventory,
    NormalizedOSMObject,
    geometry_software_versions,
)
from src.tfg_phase0.f3_inputs import CandidateInput, CatalogInput
from src.tfg_phase0.osm_geometry_verifier import (
    CRS, AggregationPolicy, Claim, OSMGeometryVerifier, OSMSelector, RefinementResult, VLMInput,
)


def osm(osm_ref, geometry, tags, *, status="valid", role="area"):
    osm_type, osm_id = osm_ref.split("/")
    return NormalizedOSMObject(
        osm_type, int(osm_id), osm_ref, tuple(tags.items()),
        "node_bbox" if osm_type == "node" else "way_bbox_intersection",
        role, status, None if status == "valid" else "invalid_test_polygon",
        None, None, None, geometry,
    )


def make_verifier(objects):
    versions = geometry_software_versions()
    return OSMGeometryVerifier(NormalizedGeometryInventory(
        tuple(objects), (), versions["shapely_version"], versions["geos_version"], GEOMETRY_POLICY,
    ), osm_snapshot_id="synthetic-v1")


def test_park_exports_bind_all_boundary_segments_and_member_roles(tmp_path):
    from types import SimpleNamespace
    from src.tfg_phase0.f3_inputs import OSMInventory, OSMMemberInput, OSMNodeInput, OSMRelationInput, OSMWayInput
    from src.tfg_phase0.osm_park_areas import verified_park_areas
    outer = [(-3.7,40.4),(-3.6,40.4),(-3.6,40.5),(-3.7,40.4)]
    inner = [(-3.64,40.41),(-3.63,40.41),(-3.63,40.42),(-3.64,40.41)]
    nodes = tuple(OSMNodeInput(i,lat,lon,(),"context_node") for i,(lon,lat) in enumerate(outer[:3]+inner[:3]))
    ways=(OSMWayInput(5,(0,1,2),()),OSMWayInput(6,(2,0),()),OSMWayInput(7,(3,4,5,3),()))
    tags=(("leisure","park"),("type","multipolygon"))
    members=tuple(OSMMemberInput("way",w.osm_id,"inner" if w.osm_id==7 else "outer",True) for w in ways)
    relation=OSMRelationInput(15,tags,members)
    path=tmp_path/"parks.geojsonseq"
    def project(polygon, *, rel=relation):
        feature={"id":"a31","properties":{"@type":"relation","@id":15,**dict(tags)},
                 "geometry":{"type":"MultiPolygon","coordinates":[polygon]}}
        path.write_text(json.dumps(feature))
        inputs=SimpleNamespace(inventory=OSMInventory(nodes,ways,(rel,)))
        return verified_park_areas(inputs,path,sha256(path.read_bytes()).hexdigest())
    valid,=project([outer,inner])
    assert valid.osm_ref=="relation/15" and len(valid.geometry.geoms[0].interiors)==1
    assert not project([outer]) and not project([outer,outer])
    assert not project([outer,inner],rel=replace(relation,members=(*members[:-1],replace(members[-1],present=False))))
    with pytest.raises(ValueError,match="huella"):
        verified_park_areas(SimpleNamespace(inventory=OSMInventory(nodes,ways,(relation,))),path,"0"*64)


def ranking(*ids):
    return {"gallery_id": "fixture", "results": [
        {"candidate_id": candidate_id, "rank": index + 1, "cosine_similarity": 1 - index / 100}
        for index, candidate_id in enumerate(ids)
    ]}


def refinement(prior=None, reserve=("a",)):
    return RefinementResult("Estoy en una plaza", "Estoy en una plaza", (), "E0",
                            ranking(*reserve) if prior is None else prior, reserve)


def selector(key, value):
    return OSMSelector(any_tags=((key, value),))


def claim(relation, target=None, *, claim_id="r1", **kwargs):
    return Claim(claim_id, "Fragmento literal", "fixture:original", relation, target, **kwargs)


@pytest.fixture
def cell():
    return CandidateCell("a", Point(5, 5), box(0, 0, 10, 10))


@pytest.fixture
def verifier():
    return make_verifier([
        osm("way/1", box(-2, -2, 11, 11), {"leisure": "park", "name": "Parque de Álamos"}),
        osm("way/2", box(11, 4, 30, 30), {"building": "yes"}),
        osm("node/3", Point(12, 5), {"historic": "monument"}, role="point"),
        osm("way/4", box(9, 3, 15, 7), {"place": "square"}),
        osm("way/5", box(9, 8, 10, 9), {"natural": "water"}),
        osm("way/6", LineString([(11, 8), (11, 10)]), {"highway": "path"}, role="line"),
        osm("way/7", Polygon([(0, 0), (4, 4), (4, 0), (0, 4), (0, 0)]),
            {"leisure": "garden"}, status="invalid"),
        osm("way/8", box(10, 0, 20, 10), {"leisure": "garden"}),
    ])


def test_containment_intersection_and_edge_contact(verifier, cell):
    claims = (
        claim("inside", OSMSelector(name="parque de alamos"), claim_id="park"),
        claim("intersects", selector("place", "square"), claim_id="square"),
        claim("inside", OSMSelector(osm_ref="way/8"), claim_id="touching"),
    )
    result = verifier.verify(refinement(), claims, {"a": cell})
    park, square, touching = result.candidates[0].evidence
    assert park.status == "supported" and park.center_relation_holds is True
    assert park.target.osm_ref == "way/1"
    assert park.target.geometry["type"] == "Polygon"
    assert square.status == "supported" and square.scope == "candidate_cell"
    assert square.center_relation_holds is False
    assert touching.status == "contradicted" and touching.minimum_distance_m == 0


def test_proximity_uses_real_geometry_and_distinguishes_center(verifier, cell):
    claims = (
        claim("near", selector("building", "yes"), claim_id="building", distance_range_m=(0, 1)),
        claim("next_to", selector("historic", "monument"), claim_id="monument", distance_range_m=(0, 2)),
        claim("approximate_distance", OSMSelector(osm_ref="node/3"), claim_id="band", distance_range_m=(3, 4)),
        claim("approximate_distance", OSMSelector(osm_ref="node/3"), claim_id="far", distance_range_m=(0, 1)),
    )
    building, monument, band, far = verifier.verify(refinement(), claims, {"a": cell}).candidates[0].evidence
    assert (building.status, building.minimum_distance_m, building.center_distance_m) == ("supported", 1, 6)
    assert (monument.status, monument.minimum_distance_m, monument.center_distance_m) == ("supported", 2, 7)
    assert not building.center_relation_holds and not monument.center_relation_holds
    assert band.status == "supported" and band.center_relation_holds is False
    assert far.status == "contradicted"


def test_bound_outside_and_multiple_objects(verifier, cell):
    claims = (
        claim("outside", OSMSelector(osm_ref="way/1"), claim_id="park"),
        claim("outside", OSMSelector(osm_ref="way/4"), claim_id="square"),
        claim("next_to", selector("highway", "path"), subject=selector("natural", "water"),
              claim_id="pond", distance_range_m=(0, 1)),
        claim("next_to", OSMSelector(osm_ref="way/6"), subject=OSMSelector(osm_ref="way/5"),
              claim_id="pond_bound", distance_range_m=(0, 0.9)),
        claim("intersects", OSMSelector(osm_ref="way/5"), subject=OSMSelector(osm_ref="way/5"),
              claim_id="self"),
    )
    park, square, pond, pond_bound, same = verifier.verify(refinement(), claims, {"a": cell}).candidates[0].evidence
    assert park.status == "contradicted"
    assert square.status == "supported"
    assert (pond.status, pond.scope, pond.minimum_distance_m) == ("supported", "objects", 1)
    assert (pond.subject.osm_ref, pond.target.osm_ref, pond.center_distance_m) == ("way/5", "way/6", None)
    assert pond_bound.status == "contradicted"
    assert same.status == "unverifiable"


@pytest.mark.parametrize(("evidence", "reason"), [
    (claim("inside", OSMSelector(osm_ref="way/999")), "no_matching_osm_target_in_search"),
    (claim("inside", OSMSelector(osm_ref="way/7")), "osm_geometry_unavailable"),
    (claim("inside", OSMSelector(osm_ref="node/3")), "target_area_required"),
    (claim("left_of_observer", OSMSelector(osm_ref="node/3")), "unsupported_relation_or_reference_frame"),
    (claim("between"), "missing_parameters_or_bound_geometry"),
    (claim("near", OSMSelector(osm_ref="node/3"), reference_frame="egocentric",
           distance_range_m=(0, 10)), "unsupported_relation_or_reference_frame"),
    (claim("surface_color", kind="visual"), "non_geometric_evidence"),
    (claim("current_works", kind="unmapped"), "non_geometric_evidence"),
    (claim("presence", kind="semantic"), "non_geometric_evidence"),
    (claim("inside", OSMSelector(osm_ref="way/1"), negated=True), "negation_requires_explicit_semantics"),
    (claim("near", selector("historic", "monument")), "distance_threshold_not_configured"),
    (claim("outside", selector("leisure", "park")), "missing_or_ambiguous_target"),
    (claim("near", selector("amenity", "place_of_worship"), distance_range_m=(0, 10)),
     "no_matching_osm_target_in_search"),
])
def test_unverifiable_cases(verifier, cell, evidence, reason):
    observed, = verifier.verify(refinement(), (evidence,), {"a": cell}).candidates[0].evidence
    assert (observed.status, observed.reason) == ("unverifiable", reason)
    if reason == "osm_geometry_unavailable":
        assert observed.target.geometry_status == "invalid"
        assert observed.target.geometry is None


def test_empty_osm_invalid_cell_and_exact_ranking_fallback(cell):
    reserve = tuple(f"reserve-{i}" for i in range(15)) + ("a",)
    prior = ranking("a", *reserve[:12])
    before = json.dumps(prior)
    request = refinement(prior, reserve)
    invalid = replace(cell, geometry=Polygon([(0, 0), (1, 1), (1, 0), (0, 1), (0, 0)]))
    evidence = (claim("inside", OSMSelector(osm_ref="way/1")),)
    verifier = make_verifier([])
    result = verifier.verify(request, evidence, {"a": cell},
                             policy=AggregationPolicy({"r1": (1, -1)}, propose_order=True))
    assert result.refinement_result.last_valid_ranking is prior
    assert json.dumps(prior) == before
    assert result.proposed_candidate_order == ("a", *reserve[:12])
    assert tuple(item.candidate_id for item in result.candidates) == reserve
    assert result.candidates[-1].evidence[0].reason == "no_matching_osm_target_in_search"
    assert result.candidates[-2].ct2l_score is None
    assert all(item.osm_score is None for item in result.candidates)
    bad = verifier.verify(refinement(), evidence, {"a": invalid})
    assert bad.candidates[0].evidence[0].reason == "candidate_geometry_unavailable"


def test_reranking_is_explicit_and_scores_stay_separate(verifier, cell):
    near = claim("inside", OSMSelector(osm_ref="way/1"))
    prior = ranking("far", "unknown", "a")
    far = CandidateCell("far", Point(105, 105), box(100, 100, 110, 110))
    request = refinement(prior, ("far", "unknown", "a"))
    cells = {"a": cell, "far": far}
    weights = {"r1": (2, -1)}
    unchanged = verifier.verify(request, (near,), cells, policy=AggregationPolicy(weights))
    assert unchanged.proposed_candidate_order == ("far", "unknown", "a")
    result = verifier.verify(request, (near,), cells, policy=AggregationPolicy(weights, propose_order=True))
    assert result.proposed_candidate_order == ("a", "unknown", "far")
    assert [row.osm_score for row in result.candidates] == [-1, None, 2]
    assert [row.ct2l_score for row in result.candidates] == [1, .99, .98]
    assert result.refinement_result.last_valid_ranking is prior
    assert verifier.verify(request, (near,), cells).candidates[-1].osm_score is None
    assert verifier.verify(request, (near,), cells, policy=AggregationPolicy(
        {"r1": (0, 0)}, propose_order=True,
    )).proposed_candidate_order == unchanged.proposed_candidate_order


@pytest.mark.parametrize("stage_number", range(4))
def test_dialogue_refinement_and_visual_handoff(verifier, cell, stage_number):
    turns = [
        {"index": i, "question": {"literal": f"¿Pregunta {i}?"}, "answer": {"literal": f"Respuesta {i}"}}
        for i in range(1, stage_number + 1)
    ]
    stages = [
        {"stage": f"E{i}", "transcript": render_literal_transcript("Descripción original", turns[:i]),
         "qwen": {"text": f"Cartographic English E{i}"}, "ranking": ranking("a", "b")}
        for i in range(stage_number + 1)
    ]
    state = {
        "status": "completed", "description": {"literal": "Descripción original"},
        "turns": turns, "stages": stages, "final_stage": f"E{stage_number}",
    }
    original = ranking("b", "a")
    reserve = ("a", *(f"reserve-{i}" for i in range(10)), "b")
    request = RefinementResult.from_freetext_state(state, reserve_top_n=reserve,
                                                   original_ct2l_ranking=original)
    result = verifier.verify(request, (), {"a": cell})
    handoff = VLMInput(result, "atlas_v3", {"b": ({"image_sha256": "fixture"},)})
    assert request.last_valid_ranking is stages[-1]["ranking"]
    assert request.original_ct2l_ranking is original
    assert request.accumulated_description == stages[-1]["transcript"]
    assert request.cartographic_description == stages[-1]["qwen"]["text"]
    assert request.human_answers == tuple(turn["answer"]["literal"] for turn in turns)
    assert handoff.osm_verification.refinement_result.reserve_top_n == reserve
    assert handoff.osm_verification.candidates[11].candidate_id == "b"
    assert json.loads(json.dumps(asdict(handoff)))["mapillary_evidence_by_candidate"]["b"]


def test_f1_catalog_entry_point(verifier):
    candidate = CandidateInput("a", 40., -3., 5., 5., 0, 0, ())
    catalog = CatalogInput(Path("manifest.json"), 0, "fixture", "fixture-manifest", "madrid", "v1",
                           10, 10, "EPSG:4326", CRS, "grid", {}, {}, (candidate,))
    evidence = (claim("intersects", selector("place", "square")),)
    result = verifier.verify_catalog(refinement(), evidence, catalog)
    assert result.catalog_manifest_id == "fixture-manifest"
    assert result.projected_crs == CRS and result.osm_snapshot_id == "synthetic-v1"
    assert result.candidates[0].evidence[0].status == "supported"
    with pytest.raises(ValueError, match="EPSG:25830"):
        verifier.verify_catalog(refinement(), evidence, replace(catalog, projected_crs="EPSG:3857"))


def test_joint_detects_disjoint_regions_and_returns_a_checked_witness(cell):
    engine = make_verifier([
        osm("way/1", box(0, 0, 4, 10), {"leisure": "park"}),
        osm("way/2", box(6, 0, 10, 10), {"place": "square"}),
        osm("way/3", box(2, 2, 8, 8), {"place": "square"}),
        osm("node/4", Point(1, 5), {"historic": "monument"}, role="point"),
    ])
    park = claim("inside", OSMSelector(osm_ref="way/1"))
    plaza = claim("inside", OSMSelector(osm_ref="way/2"), claim_id="r2")
    contradictory, = engine.verify(refinement(), (park, plaza), {"a": cell}).candidates
    assert [e.status for e in contradictory.evidence] == ["supported", "supported"]
    assert contradictory.joint.status == "contradicted"
    assert contradictory.joint.search_area_fraction == 0
    compatible, = engine.verify(
        refinement(), (park, replace(plaza, target=OSMSelector(osm_ref="way/3"))), {"a": cell},
    ).candidates
    assert compatible.joint.status == "supported"
    assert compatible.joint.search_area_fraction == pytest.approx(.12)
    x, y = compatible.joint.witness
    assert 2 < x < 4 and 2 < y < 8
    band = claim("approximate_distance", OSMSelector(osm_ref="node/4"), claim_id="r3",
                 distance_range_m=(1, 2.5))
    compatible, = engine.verify(refinement(), (park, band), {"a": cell}).candidates
    assert compatible.joint.status == "supported"
    assert 1 <= Point(compatible.joint.witness).distance(Point(1, 5)) <= 2.5


def test_joint_keeps_coreferences_consistent_and_missing_data_neutral(cell):
    engine = make_verifier([
        osm("way/1", box(0, 0, 4, 10), {"leisure": "park"}),
        osm("way/2", box(6, 0, 10, 10), {"leisure": "park"}),
        osm("way/3", Polygon([(0, 0), (4, 4), (4, 0), (0, 4), (0, 0)]), {"leisure": "park"},
            status="invalid"),
    ])
    claims = (
        claim("inside", selector("leisure", "park"), target_entity="park"),
        claim("outside", OSMSelector(osm_ref="way/1"), claim_id="r2", target_entity="park"),
    )
    same, = engine.verify(refinement(), claims, {"a": cell}).candidates
    assert [e.status for e in same.evidence] == ["supported", "supported"]
    assert same.joint.status == "unverifiable"
    assert same.joint.witness is None
    independent, = engine.verify(refinement(), (claims[0], replace(claims[1], target_entity="other")),
                                 {"a": cell}).candidates
    assert independent.joint.status == "supported"
    assert independent.joint.witness_osm_refs == (("way/2",), ("way/1",))
    for ref in ("way/3", "way/99"):
        unknown, = engine.verify(refinement(), (
            claims[0], replace(claims[1], target=OSMSelector(osm_ref=ref)),
        ), {"a": cell}).candidates
        assert unknown.joint.status == "unverifiable"
        assert unknown.joint.unresolved_claim_ids == ("r2",)
    limited, = engine.verify(refinement(), claims, {"a": cell}, joint_max_combinations=1).candidates
    assert limited.joint.reason == "combination_limit"


def test_joint_excludes_object_relations_but_flags_shared_unresolved_bindings(verifier, cell):
    observer = (
        claim("inside", OSMSelector(osm_ref="way/1"), target_entity="park"),
        claim("near", OSMSelector(osm_ref="node/3"), claim_id="r2", distance_range_m=(0, 4)),
    )
    object_claim = claim("next_to", selector("highway", "path"), subject=selector("natural", "water"),
                         claim_id="r3", distance_range_m=(0, 1))
    separate, = verifier.verify(refinement(), (*observer, object_claim), {"a": cell}).candidates
    assert separate.joint.status == "supported"
    assert separate.joint.claim_ids == ("r1", "r2")
    dependent, = verifier.verify(refinement(), (*observer, replace(object_claim, subject_entity="park")),
                                 {"a": cell}).candidates
    assert dependent.joint.status == "unverifiable"


def test_cardinal_between_and_tag_claims(cell):
    engine = make_verifier([
        osm("node/1", Point(-5, 5), {"historic": "monument"}, role="point"),
        osm("node/2", Point(15, 5), {"historic": "monument"}, role="point"),
        osm("way/1", box(3, 4, 6, 6), {"building": "yes", "building:material": "brick"}),
    ])
    first, second = (OSMSelector(osm_ref=f"node/{i}") for i in (1, 2))
    builder = OSMSelector(osm_ref="way/1")
    claims = (
        claim("between", first, second_target=second, tolerance_m=2),
        claim("west_of", second, claim_id="r2", reference_frame="grid", tolerance_m=1),
        claim("east_of", second, claim_id="r3", reference_frame="grid", tolerance_m=1),
        claim("east_of", first, claim_id="r4", reference_frame="cardinal", tolerance_m=1),
        claim("between", first, second_target=second, subject=builder, tolerance_m=2, claim_id="r5"),
        claim("attribute_equals", builder, kind="semantic", expected_tag=("building:material", "brick"),
              claim_id="r6"),
        claim("attribute_equals", builder, kind="semantic", expected_tag=("building:colour", "red"),
              claim_id="r7"),
    )
    result, = engine.verify(refinement(), claims, {"a": cell}).candidates
    assert [e.status for e in result.evidence] == [
        "supported", "supported", "contradicted", "unverifiable", "supported", "supported", "unverifiable",
    ]
    assert result.evidence[0].additional_targets[0].osm_ref == "node/2"
    assert result.evidence[5].matched_tags == (("way/1", "building:material", "brick"),)


def test_attributes_require_one_owner_in_the_candidate_cell(cell):
    a = osm("way/1", box(1,1,3,3), {"name":"Mirador", "tourism":"hotel", "building":"hotel", "building:material":"brick"})
    b = osm("way/2", box(4,1,6,3), {"name":"Faro", "tourism":"hotel", "building":"hotel", "building:colour":"blue"})
    first, second = OSMSelector(osm_ref="way/1"), OSMSelector(osm_ref="way/2")
    named = OSMSelector(name="Mirador", any_tags=(("tourism","hotel"),))
    material = claim("attribute_equals", named, kind="semantic", expected_tag=("building:material","brick"),
                     claim_id="material", target_entity="fachada")
    colour = replace(material, target=second, claim_id="colour", expected_tag=("building:colour","blue"))
    def evidence(objects, *claims):
        return make_verifier(objects).verify(refinement(),claims,{"a":cell}).candidates[0].evidence
    valid, = evidence([a,b],material)
    assert valid.status=="supported" and valid.matched_tags == (("way/1","building:material","brick"),)
    wrong, = evidence([a,b],replace(material,target=first,subject=second))
    assert wrong.status=="unverifiable" and wrong.reason=="attribute_subject_target_mismatch"
    split = evidence([a,b],material,colour)
    assert all(r.reason=="conflicting_osm_referent_in_cell" and not r.matched_tags for r in split)
    independent = evidence([a,b],material,replace(colour,target_entity="otro_hotel"))
    assert [r.status for r in independent]==["supported","supported"]
    for extra in (osm("way/3",box(6,5,7,6),dict(a.tags)), osm("way/4",None,dict(a.tags),status="invalid")):
        ambiguous, = evidence([a,b,extra],material)
        assert ambiguous.status=="unverifiable"
    border = osm("way/3",box(10,1,12,3),dict(a.tags))
    assert evidence([border],material)[0].status=="unverifiable"
    for sel in (OSMSelector(name="Mirador"), OSMSelector(any_tags=(("tourism","hotel"),)),
                OSMSelector(name="Mirador",any_tags=(("building:material","brick"),))):
        assert evidence([a],replace(material,target=sel))[0].status=="unverifiable"
    poi = osm("node/1",Point(2,2),dict(a.tags),role="point")
    assert evidence([poi],material)[0].reason=="attribute_requires_same_building_geometry"


def test_topology_requires_nodes_and_counts_distinct_named_street_ends(cell):
    versions = geometry_software_versions()
    refs = {"way/1": (1, 2, 3, 4, 1), "way/2": (5, 1), "way/3": (6, 2), "way/4": (7, 8),
            "way/5": (9, 1), "way/6": (10, 11)}
    objects = (
        osm("way/1", box(0, 0, 5, 5), {"place": "square"}),
        osm("way/2", LineString([(-5, 0), (0, 0)]), {"highway": "residential", "name": "Calle A"}, role="line"),
        osm("way/3", LineString([(10, 0), (5, 0)]), {"highway": "residential", "name": "Calle B"}, role="line"),
        osm("way/4", LineString([(-2, -2), (-2, 2)]), {"highway": "residential", "name": "Calle C"}, role="line"),
        osm("way/5", LineString([(0, -6), (0, 0)]), {"highway": "residential", "name": "Calle A"}, role="line"),
        osm("way/6", LineString([(0, -5), (0, 0)]), {"highway": "residential", "name": "Calle D"}, role="line"),
    )
    engine = OSMGeometryVerifier(NormalizedGeometryInventory(
        objects, (), versions["shapely_version"], versions["geos_version"], GEOMETRY_POLICY,
    ), osm_snapshot_id="fixture-topology", way_node_refs=refs)
    bind = lambda n: OSMSelector(osm_ref=f"way/{n}")
    pair = claim("connected_to", bind(5), subject=bind(2), context_radius_m=10)
    claims = (
        pair, replace(pair, target=bind(4), claim_id="r2"),
        claim("streets_into", bind(1), minimum_streets=2, claim_id="r3"),
        claim("streets_into", bind(1), minimum_streets=3, claim_id="r4"),
    )
    record, = engine.verify(refinement(), claims, {"a": cell}).candidates
    connected, crossing, into, insufficient = record.evidence
    assert connected.status == "supported" and connected.shared_node_ids == (1,)
    assert crossing.status == "contradicted" and crossing.reason == "mapped_ways_share_no_node"
    assert into.status == "supported" and {r.osm_ref for r in into.additional_targets} == {"way/2", "way/3"}
    assert insufficient.status == "unverifiable"
    absent, = make_verifier(objects).verify(refinement(), (pair,), {"a": cell}).candidates
    assert absent.evidence[0].reason == "ordered_way_nodes_unavailable"


def test_surroundings_are_angular_and_do_not_infer_missing_buildings(cell):
    objects = [osm("node/1", Point(5, 5), {"place": "square"}, role="point")]
    for index, (x, y) in enumerate([(10, 5), (5, 10), (0, 5), (5, 0)], 1):
        objects.append(osm(f"way/{index}", box(x-.5, y-.5, x+.5, y+.5), {"building": "yes"}))
    request = claim("surrounded", selector("building", "yes"), subject=OSMSelector(osm_ref="node/1"),
                    tolerance_m=6, minimum_surroundings=4, maximum_angular_gap_deg=100)
    a, = make_verifier(objects).verify(refinement(), (request,), {"a": cell}).candidates
    b, = make_verifier(objects[:-1]).verify(refinement(), (request,), {"a": cell}).candidates
    assert (a.evidence[0].status, a.evidence[0].angular_gap_deg) == ("supported", 90)
    assert b.evidence[0].status == "unverifiable"


def synthetic_scoring_example():
    from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy, score_verification

    ids = tuple(f"c{i:02}" for i in range(1, 13))
    prior = ranking(*ids)
    cells = {key: CandidateCell(key, Point(i * 100 + 5, 5), box(i * 100, 0, i * 100 + 10, 10))
             for i, key in enumerate(ids, 1) if key != "c06"}
    objects = [
        osm("way/1", box(99, -1, 111, 11), {"barrier": "fence"}),
        osm("way/2", box(199, -1, 204, 11), {"leisure": "park"}),
        osm("way/3", box(1199, -1, 1211, 11), {"leisure": "park"}),
        osm("node/1", Point(1208, 5), {"historic": "monument", "name": "Monumento de prueba"}, role="point"),
    ]
    for i in (2, 3, 4, 5, 7, 8):
        objects.append(osm(f"way/{100+i}", box(i*100+9, 4, i*100+11, 6), {"building": "yes"}))
    outside = claim("outside", OSMSelector(osm_ref="way/1"), claim_id="exterior")
    park = claim("inside", selector("leisure", "park"), claim_id="parque")
    generic = claim("near", selector("building", "yes"), claim_id="edificio", distance_range_m=(0, 3))
    monument = claim("near", OSMSelector(name="Monumento de prueba", any_tags=(("historic", "monument"),)),
                     claim_id="monumento", distance_range_m=(0, 5))
    claims = (outside, park, generic, replace(generic, claim_id="edificio_repetido"), monument)
    rules = {
        "exterior": EvidenceWeight(.4, contradiction_strength=1),
        "parque": EvidenceWeight(.6),
        "edificio": EvidenceWeight(.15),
        "edificio_repetido": EvidenceWeight(.15),
        "monumento": EvidenceWeight(1),
    }
    request = replace(refinement(prior, ids), original_ct2l_ranking=prior)
    result = make_verifier(objects).verify(request, claims, cells)
    return score_verification(result, ScoringPolicy("synthetic-v1", rules, beta_osm=.35))


def test_signed_scoring_traces_topn_promotion_deduplication_and_fallback():
    from src.tfg_phase0.osm_candidate_scoring import ScoringPolicy, score_verification

    result = synthetic_scoring_example()
    rows = {item.candidate_id: item for item in result.candidate_scores}
    assert rows["c01"].osm_contradiction_score < 0 and rows["c01"].rank_delta < 0
    assert rows["c12"].dialogue_rank == 12 and rows["c12"].reranked_position <= 10
    assert rows["c12"].osm_support_score > rows["c02"].osm_support_score
    assert rows["c06"].osm_score == rows["c06"].osm_evidence_coverage == rows["c06"].rank_delta == 0
    assert rows["c01"].ct2l_normalized == 1 and rows["c12"].ct2l_normalized == 0
    assert rows["c12"].ct2l_original_score == rows["c12"].dialogue_score == .89
    assert result.denominator == pytest.approx(2.15)
    assert next(c for c in rows["c02"].contributions if c.claim_id == "edificio_repetido").normalized_value == 0
    assert sorted(result.candidate_order) == sorted(result.verification.refinement_result.reserve_top_n)
    handoff = result.to_vlm_input("atlas_v3", {})
    assert handoff.osm_candidate_order == result.candidate_order
    assert len(json.loads(json.dumps(asdict(handoff)))["osm_candidate_scores"]) == 12
    fallback = score_verification(result.verification, ScoringPolicy("fallback", {}, 2))
    assert fallback.candidate_order == result.verification.proposed_candidate_order
    assert fallback.fallback_reason == "no_effective_osm_signal"
    gated = score_verification(result.verification, replace(result.policy, minimum_coverage=1))
    assert gated.candidate_order == fallback.candidate_order
    positive = score_verification(result.verification, replace(result.policy, mode="positive"))
    assert positive.candidate_scores[0].osm_contradiction_score == 0


def test_fixed_denominator_and_continuous_distance_do_not_reward_missing_information(cell):
    from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy, score_verification

    distances = (25, 30, 40, 80, 150)
    ids = tuple(str(d) for d in distances)
    request = refinement(ranking(*ids), ids)
    cells = {}
    objects = [osm("node/1", Point(0, 0), {"historic": "monument"}, role="point")]
    for distance in distances:
        key = str(distance)
        cells[key] = CandidateCell(key, Point(distance + 1, 0), box(distance, -1, distance + 2, 1))
    evidence = claim("approximate_distance", OSMSelector(osm_ref="node/1"), distance_range_m=(20, 50))
    missing = claim("near", selector("amenity", "place_of_worship"), claim_id="r2", distance_range_m=(0, 1))
    result = make_verifier(objects).verify(request, (evidence, missing), cells)
    policy = ScoringPolicy("distance", {
        "r1": EvidenceWeight(1, preferred_distance_m=30, decay_scale_m=20, contradiction_strength=.5),
        "r2": EvidenceWeight(1),
    }, 1)
    scores = score_verification(result, policy).candidate_scores
    assert scores[1].osm_score == .5
    assert 0 < scores[2].osm_score < scores[0].osm_score < scores[1].osm_score
    assert [row.osm_score for row in scores[3:]] == [-.25, -.25]
    assert all(row.osm_evidence_coverage == .5 for row in scores)
    assert result.candidates[0].evidence[0].distance_upper_bound_m >= 27


def test_combined_ranking_ties_and_incomplete_reserve(cell):
    from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy, score_verification

    prior = ranking("a", "b")
    probed = refinement(prior, ("a", "b"))
    for row in prior["results"]:
        row["cosine_similarity"] = .5
    engine = make_verifier([osm("way/1", box(-1, -1, 20, 20), {"leisure": "park"})])
    evidence = claim("inside", OSMSelector(osm_ref="way/1"))
    policy = ScoringPolicy("ties", {"r1": EvidenceWeight(1)}, 1)
    result = engine.verify(probed, (evidence,), {"a": cell, "b": replace(cell, candidate_id="b")})
    tie = score_verification(result, policy)
    assert tie.candidate_order == ("a", "b") and tie.fallback_reason == "uniform_osm_signal"
    assert all(row.ct2l_normalized == .5 for row in tie.candidate_scores)
    incomplete = score_verification(engine.verify(replace(probed, reserve_top_n=("a", "b", "c")), (evidence,),
                                                     {"a": cell}), policy)
    assert incomplete.candidate_order == ("a", "b")
    assert incomplete.fallback_reason == "reserve_scores_missing_from_dialogue_ranking"
    assert len(incomplete.candidate_scores) == 3


def test_f53_adapter_validates_literal_spans_negation_and_dialogue_review():
    from src.tfg_phase0.osm_f53_adapter import adapt_f53, observations_text

    request = replace(refinement(), original_description="Hay un parque.", human_answers=("No estoy dentro.",),
                      final_stage="E1")
    text = observations_text(request)
    def span(fragment):
        start = text.index(fragment)
        return {"text": fragment, "span": {"start": start, "end": start + len(fragment)}, "support": "explicit"}
    extraction = {
        "schema_version": "1.0",
        "entities": [{"entity_id": "e1", "type": "park", "name": None, "negated": False, "attributes": [],
                      "evidence": span("parque")}],
        "relations": [{"relation_id": "r1", "subject": "observer", "predicate": "inside",
                       "object_ids": ["e1"], "negated": True, "reference_frame": "none",
                       "evidence": span("No estoy dentro")}],
        "negations": [{"negation_id": "n1", "target_id": "r1", "target_kind": "relation",
                       "evidence": span("No")}],
        "ambiguities": [],
        "observer_orientation": {"status": "unknown", "cardinal": None, "bearing_degrees": None,
                                 "reference_frame": "unknown", "evidence": None},
    }
    options = {"language": "es", "extraction": extraction, "source": "fixture:f53",
               "selectors": {"e1": selector("leisure", "park")}}
    unresolved = adapt_f53(request, text=text, **options)
    assert unresolved.review_required == ("r1",)
    reviewed, = adapt_f53(request, text=text, approved_dialogue_relations=frozenset({"r1"}), **options).claims
    assert reviewed.negated and not reviewed.uncertain
    assert reviewed.text == text[slice(*reviewed.source_span)]
    assert reviewed.target_entity == "e1"
    with pytest.raises(ValueError, match="authorized human observations"):
        adapt_f53(request, text="¿Hay un parque?", **options)
    extraction["relations"][0]["evidence"]["span"]["end"] -= 1
    with pytest.raises(ValueError, match="evidence_span_mismatch"):
        adapt_f53(request, text=text, **options)


def _small_verified_f3_inputs(tmp_path, manifest=None):
    from datetime import datetime, timezone

    from src.tfg_phase0.catalog import build_catalog, write_manifest
    from src.tfg_phase0.config import load_region_config
    from src.tfg_phase0.f3_inputs import load_verified_f3_inputs
    from src.tfg_phase0.osm_snapshot import (
        build_overpass_query, build_snapshot_provenance, publish_snapshot, validate_osm_xml,
    )

    root = Path(__file__).resolve().parents[5]
    config_path = root / "config" / "madrid.yaml"
    config = load_region_config(config_path)
    bbox = config["region"]["bbox"]
    raw = (root / "fases/03_catalogo/Asociaciones/tests/fixtures/f3" / "inputs" / "source.osm").read_bytes()
    counts = validate_osm_xml(raw, len(raw), bbox)
    provenance = build_snapshot_provenance(
        config=config, query=build_overpass_query(bbox, 60), raw=raw, counts=counts,
        acquired_at=datetime(2026, 10, 7, tzinfo=timezone.utc), attempts=1,
        http_status=200, content_type="application/xml",
    )
    part = tmp_path / "source.osm.part"
    part.write_bytes(raw)
    snapshot, _ = publish_snapshot(raw_part=part, snapshots_root=tmp_path / "snapshots", provenance=provenance)
    if manifest is None:
        manifest = tmp_path / "manifest.json"
        write_manifest(build_catalog(config, spacing_m=50), manifest)
    return load_verified_f3_inputs(
        manifest_path=manifest, snapshot_dir=snapshot, config_path=config_path,
        rules_path=root / "third_party" / "osm-polygon-features" / "v0.9.2" / "polygon-features.json",
    )


def test_verifier_builds_from_f3_fixture_and_queries_without_reopening_xml(tmp_path, monkeypatch):
    from src.tfg_phase0.crs import wgs84_to_epsg25830

    inputs = _small_verified_f3_inputs(tmp_path)
    engine = OSMGeometryVerifier.from_f3_inputs(inputs)
    x, y = wgs84_to_epsg25830(40.4168, -3.7038)
    cell = CandidateCell("a", Point(x, y), box(x-5, y-5, x+5, y+5))
    original_open = Path.open
    def no_query_xml(path, *args, **kwargs):
        assert path.name != "source.osm"
        return original_open(path, *args, **kwargs)
    monkeypatch.setattr(Path, "open", no_query_xml)
    result = engine.verify(refinement(), (claim("intersects", OSMSelector(osm_ref="way/10")),), {"a": cell})
    assert result.osm_snapshot_id == inputs.snapshot.osm_snapshot_id
    assert result.candidates[0].evidence[0].matched_tags == ()
    assert result.candidates[0].evidence[0].status == "supported"


def _dialogue_extraction(text, relations, *, name=None, ambiguities=()):
    def span(fragment, start=0):
        offset = text.index(fragment, start)
        return {"text": fragment, "span": {"start": offset, "end": offset + len(fragment)}, "support": "explicit"}

    return {
        "schema_version": "1.0",
        "entities": [{"entity_id": "e1", "type": "park", "name": name, "negated": False,
                      "attributes": [], "evidence": span("parque")}],
        "relations": [
            {"relation_id": f"r{i}", "subject": "observer", "object_ids": ["e1"], "predicate": predicate,
             "reference_frame": frame, "negated": False, "evidence": span(fragment, start)}
            for i, (predicate, fragment, start, frame) in enumerate(relations, 1)
        ],
        "negations": [], "ambiguities": list(ambiguities),
        "observer_orientation": {"status": "unknown", "cardinal": None, "bearing_degrees": None,
                                 "reference_frame": "unknown", "evidence": None},
    }


def _prepare_reviewed(request, extraction, *, accepted=("r1",), replaces=(), **options):
    from src.tfg_phase0.osm_f53_adapter import (
        F53Review, observations_text, prepare_reviewed_f53, review_payload_sha256,
    )

    text = observations_text(request)
    selectors = {"e1": selector("leisure", "park")}
    digest = review_payload_sha256(request, text, "es", extraction, selectors, **options)
    review = F53Review("fixture-reviewer", digest, accepted, replaces)
    return prepare_reviewed_f53(request, text=text, language="es", extraction=extraction, selectors=selectors,
                                source="fixture:f53", review=review, **options)


def test_f53_reviewed_literal_grounds_predicate_and_entity():
    request = replace(refinement(), original_description="Estoy dentro de un parque.")
    valid = _dialogue_extraction(request.original_description, (("inside", "dentro de un parque", 0, "unknown"),))
    assert _prepare_reviewed(request, valid).claims[0].reference_frame == "none"

    fabricated = _dialogue_extraction(request.original_description, (("inside", "dentro de un parque", 0, "none"),),
                                     name="El Retiro")
    rejected = _prepare_reviewed(request, fabricated)
    assert not rejected.claims and rejected.decisions[0].reason == "ungrounded_literal_or_reference"
    wrong_relation = _dialogue_extraction(request.original_description, (("near", "dentro de un parque", 0, "none"),))
    assert _prepare_reviewed(request, wrong_relation).decisions[0].reason == "relation_not_grounded_in_literal"
    valid["relations"][0]["evidence"]["span"]["end"] += 2
    invalid = _prepare_reviewed(request, valid)
    assert not invalid.claims and "evidence_span_mismatch" in invalid.issues[0]


@pytest.mark.parametrize(("text", "predicate", "fragment", "frame", "reason"), [
    ("Creo que estoy dentro de un parque.", "inside", "dentro de un parque", "none",
     "uncertainty_or_ambiguous_reference"),
    ("No puedo confirmar si estoy dentro de un parque.", "inside", "dentro de un parque", "none",
     "uncertainty_or_ambiguous_reference"),
    ("Un parque a mi derecha.", "right_of_observer", "a mi derecha", "egocentric",
     "predicate_or_reference_frame_not_available"),
    ("El parque tiene césped muy verde.", "unknown", "césped muy verde", "unknown",
     "predicate_or_reference_frame_not_available"),
])
def test_f53_admission_abstains_from_uncertainty_visual_and_egocentric_claims(text, predicate, fragment, frame, reason):
    request = replace(refinement(), original_description=text)
    result = _prepare_reviewed(request, _dialogue_extraction(text, ((predicate, fragment, 0, frame),)))
    decision, = result.decisions
    assert decision.status == "unverifiable" and decision.reason == reason
    assert result.claims[0].uncertain


def test_f53_admission_resolves_reviewed_corrections_and_deduplicates_repetition():
    from src.tfg_phase0.osm_f53_adapter import observations_text

    request = replace(refinement(), original_description="Estoy dentro de un parque.",
                      human_questions=("¿Quieres corregir algo?", "¿Lo confirmas?"),
                      human_answers=("Me corrijo. Estoy cerca de un parque.", "Estoy cerca de un parque."),
                      final_stage="E2")
    text = observations_text(request)
    relations = (
        ("inside", "dentro de un parque", 0, "none"),
        ("near", "cerca de un parque", text.index("\n"), "none"),
        ("near", "cerca de un parque", text.rindex("\n"), "none"),
    )
    extraction = _dialogue_extraction(text, relations)
    args = {"accepted": ("r1", "r2", "r3"), "distance_ranges_m": {"r2": (0, 30), "r3": (0, 30)}}
    unhandled = _prepare_reviewed(request, extraction, **args)
    assert all(claim.uncertain for claim in unhandled.claims)
    reviewed = _prepare_reviewed(request, extraction, replaces=(("r2", "r1"),), **args)
    assert tuple((row.turn, row.status) for row in reviewed.decisions) == (
        (0, "superseded"), (1, "eligible"), (2, "duplicate"),
    )
    assert [claim.claim_id for claim in reviewed.claims] == ["r2"]


def test_f53_review_binding_ambiguity_and_literal_distance():
    from src.tfg_phase0.osm_f53_adapter import F53Review, prepare_reviewed_f53, review_payload_sha256

    text = "Estoy a unos 30 metros de un parque."
    request = replace(refinement(), original_description=text)
    fields = (("near", "a unos 30 metros de un parque", 0, "none"),)
    extraction = _dialogue_extraction(text, fields)
    eligible = _prepare_reviewed(request, extraction, distance_ranges_m={"r1": (20, 45)})
    assert eligible.claims[0].relation == "approximate_distance"
    assert eligible.claims[0].distance_range_m == (20, 45)
    assert not _prepare_reviewed(request, extraction, distance_ranges_m={"r1": (5, 15)}).claims

    selectors = {"e1": selector("leisure", "park")}
    digest = review_payload_sha256(request, text, "es", extraction, selectors, distance_ranges_m={"r1": (20, 45)})
    review = F53Review("fixture", digest, ("r1",))
    stale = prepare_reviewed_f53(request, text=text, language="es", extraction=extraction, source="fixture",
                                 selectors={"e1": OSMSelector(osm_ref="way/999")}, review=review,
                                 distance_ranges_m={"r1": (20, 45)})
    assert stale.issues == ("review_payload_mismatch",) and not stale.claims
    ambiguous = _dialogue_extraction(text, fields, ambiguities=[{
        "ambiguity_id": "a1", "kind": "ambiguous_reference", "description": "No identifica el parque",
        "entity_ids": ["e1"], "relation_ids": [], "evidence": None,
    }])
    result = _prepare_reviewed(request, ambiguous, distance_ranges_m={"r1": (20, 45)})
    assert result.decisions[0].reason == "uncertainty_or_ambiguous_reference"


def test_literal_e0_rule_is_deliberately_narrow_and_ignores_cartographic_inventions():
    from src.tfg_phase0.osm_f53_adapter import prepare_literal_evidence

    req = replace(refinement(), original_description="Estoy dentro de un parque.")
    assert prepare_literal_evidence(req).claims[0].relation == "inside"
    for text in ("No estoy dentro de un parque.", "Creo que estoy dentro de un parque.", "¿Estoy dentro de un parque?"):
        assert not prepare_literal_evidence(replace(req, original_description=text)).claims
    changed = replace(req, final_stage="E1", human_answers=("No lo sé.",),
                      cartographic_description="I am inside the park.")
    assert not prepare_literal_evidence(changed).claims


@pytest.fixture(scope="module")
def local_cartographic_manifests():
    root = Path(__file__).resolve().parents[5]
    config = json.loads((root / "config/madrid_f46_retriever.json").read_text())
    current = config["galleries"]["madrid-50m"]
    paths = {
        "f1": root / current["catalog_manifest"], "selection_path": root / current["selection"],
        "visual_manifest_path": root / current["visual_bundle"] / "manifest.json",
        "embedding_manifest_path": root / current["embedding_bundle"] / "manifest.json",
        "pmtiles_provenance_path": root / "data/processed/map-assets/madrid-context.pmtiles.provenance.json",
    }
    if any(not path.is_file() for path in paths.values()):
        pytest.skip("local F1/F4 manifests and PMTiles sidecar are not materialized")
    return paths


def test_refinement_adapter_preserves_e0_e3_reserve_rankings_and_manifest_lineage(tmp_path, local_cartographic_manifests):
    from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy
    from src.tfg_phase0.osm_f53_adapter import prepare_literal_evidence
    from src.tfg_phase0.osm_refinement_adapter import OSMRefinementAdapter, load_cartographic_provenance

    paths = dict(local_cartographic_manifests)
    inputs = _small_verified_f3_inputs(tmp_path, paths.pop("f1"))
    art = load_cartographic_provenance(inputs, gallery_id="madrid-50m", **paths)
    assert art.f2_raw_sha256 != art.f4_source_sha256 and art.pmtiles_sha256
    adapter = OSMRefinementAdapter(inputs, art)
    ids = tuple(item.candidate_id for item in inputs.catalog.candidates[:12])
    prior = {**ranking(*ids), "gallery_id": "madrid-50m"}
    original = {**ranking(*reversed(ids)), "gallery_id": "madrid-50m"}
    desc = "Estoy a la derecha de un parque."
    turns = [
        {"index": i, "question": {"literal": f"pregunta {i}"}, "answer": {"literal": f"respuesta {i}"}}
        for i in range(1, 4)
    ]
    for stage in range(4):
        checkpoints = [
            {"stage": f"E{i}", "transcript": render_literal_transcript(desc, turns[:i]),
             "qwen": {"text": f"cartographic {i}"}, "ranking": prior}
            for i in range(stage+1)
        ]
        request = RefinementResult.from_freetext_state(
            {"status": "completed", "description": {"literal": desc}, "turns": turns[:stage],
             "stages": checkpoints, "final_stage": f"E{stage}"},
            reserve_top_n=ids, original_ct2l_ranking=original,
            reviewed_text_blocks={"active_unit_ids": ["0.1"]},
        )
        assert request.human_questions == tuple(f"pregunta {i}" for i in range(1, stage+1))
        prepared = prepare_literal_evidence(request)
        policy = ScoringPolicy("fixture", {"literal-r1": EvidenceWeight(1)}, 1)
        result = adapter.refine(request, prepared, policy)
        assert result.scored.candidate_order == ids
        assert result.scored.fallback_reason == "no_effective_osm_signal"
        assert result.scored.verification.refinement_result.last_valid_ranking is prior
        assert result.scored.verification.refinement_result.original_ct2l_ranking is original
        assert tuple(item.candidate_id for item in result.scored.candidate_scores) == ids
        handoff = result.to_vlm_input("atlas_v3", {ids[-1]: ({"image_sha256": "fixture"},)})
        assert handoff.cartographic_provenance["f2_snapshot_id"] == inputs.snapshot.osm_snapshot_id
        assert handoff.osm_verification.refinement_result.reviewed_text_blocks == {"active_unit_ids": ["0.1"]}
        assert handoff.osm_candidate_order == ids and ids[-1] in handoff.mapillary_evidence_by_candidate

    with pytest.raises(ValueError, match="different dialogue context"):
        adapter.refine(replace(request, original_description="Otro texto"), prepared, policy)
    with pytest.raises(ValueError, match="gallery"):
        adapter.refine(replace(request, last_valid_ranking={**prior, "gallery_id": "madrid-25m"}), prepared, policy)

    visual = tmp_path / "manifest-f4.json"
    visual.write_bytes(paths["visual_manifest_path"].read_bytes() + b"\n")
    with pytest.raises(ValueError, match="different visual manifest hash"):
        load_cartographic_provenance(inputs, gallery_id="madrid-50m", **{**paths, "visual_manifest_path": visual})
    sidecar = tmp_path / "pmtiles.provenance.json"
    altered = json.loads(paths["pmtiles_provenance_path"].read_text())
    altered["source"]["source_pbf_sha256"] = "0" * 64
    sidecar.write_text(json.dumps(altered))
    with pytest.raises(ValueError, match="different F4 sources"):
        load_cartographic_provenance(inputs, gallery_id="madrid-50m", **{**paths, "pmtiles_provenance_path": sidecar})


def test_refinement_adapter_passes_reviewed_claim_to_geometry_and_visual(tmp_path, local_cartographic_manifests):
    from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy
    from src.tfg_phase0.osm_f53_adapter import F53Review, prepare_reviewed_f53, review_payload_sha256
    from src.tfg_phase0.osm_refinement_adapter import OSMRefinementAdapter, load_cartographic_provenance

    params = dict(local_cartographic_manifests)
    inputs = _small_verified_f3_inputs(tmp_path, params.pop("f1"))
    cartography = load_cartographic_provenance(inputs, gallery_id="madrid-50m", **params)
    adapter = OSMRefinementAdapter(inputs, cartography)
    ids = tuple(candidate.candidate_id for candidate in inputs.catalog.candidates)
    prior = {**ranking(*ids), "gallery_id": "madrid-50m"}
    text = "Estoy cerca de Fixture."
    request = replace(refinement(prior, ids), original_description=text, accumulated_description=text)
    extraction = {
        "schema_version": "1.0",
        "entities": [{"entity_id": "e1", "type": "other", "name": "Fixture", "attributes": [],
                      "negated": False, "evidence": {"text": "Fixture", "span": {"start": 15, "end": 22},
                                                     "support": "explicit"}}],
        "relations": [{"relation_id": "r1", "subject": "observer", "predicate": "near", "object_ids": ["e1"],
                       "negated": False, "reference_frame": "none",
                       "evidence": {"text": "cerca de Fixture", "span": {"start": 6, "end": 22},
                                    "support": "explicit"}}],
        "negations": [], "ambiguities": [],
        "observer_orientation": {"status": "unknown", "cardinal": None, "bearing_degrees": None,
                                 "reference_frame": "unknown", "evidence": None},
    }
    selectors = {"e1": OSMSelector(osm_ref="node/1", name="Fixture")}
    distances = {"r1": (0, 35)}
    digest = review_payload_sha256(request, text, "es", extraction, selectors, distance_ranges_m=distances)
    prepared = prepare_reviewed_f53(
        request, text=text, language="es", extraction=extraction, source="fixture:f53",
        selectors=selectors, review=F53Review("fixture-reviewer", digest, ("r1",)),
        distance_ranges_m=distances,
    )
    assert prepared.decisions[0].status == "eligible"
    scored = adapter.refine(request, prepared, ScoringPolicy("test", {"r1": EvidenceWeight(1)}, 2))
    assert any(row.osm_score == 1 for row in scored.scored.candidate_scores)
    handoff = scored.to_vlm_input("atlas_v3", {})
    checked = next(row.evidence[0] for row in handoff.osm_verification.candidates
                   if row.evidence[0].status == "supported")
    assert checked.claim.source_turn == 0 and checked.claim.source == "fixture:f53"
    assert checked.target.osm_ref == "node/1"
    assert len(handoff.osm_candidate_order) == len(ids)


def test_f53_later_literal_denial_cannot_leave_prior_affirmation_active():
    from src.tfg_phase0.osm_f53_adapter import observations_text

    request = replace(refinement(), original_description="Estoy dentro de un parque.",
                      human_answers=("No estoy dentro del parque.",), final_stage="E1")
    text = observations_text(request)
    denial = "No estoy dentro del parque"
    start = text.index(denial)
    extraction = _dialogue_extraction(text, (
        ("inside", "dentro de un parque", 0, "none"),
        ("inside", denial, start, "none"),
    ))
    extraction["relations"][1]["negated"] = True
    extraction["negations"] = [{
        "negation_id": "n1", "target_kind": "relation", "target_id": "r2",
        "evidence": {"text": "No", "span": {"start": start, "end": start + 2}, "support": "explicit"},
    }]
    unresolved = _prepare_reviewed(request, extraction, accepted=("r1", "r2"))
    assert [decision.status for decision in unresolved.decisions] == ["unverifiable", "unverifiable"]
    reviewed = _prepare_reviewed(request, extraction, accepted=("r1", "r2"), replaces=(("r2", "r1"),))
    assert reviewed.decisions[0].status == "superseded"
    assert all(claim.uncertain for claim in reviewed.claims)


def test_dialogue_top50_reaches_visual_with_fallback_and_partial_photos(tmp_path, local_cartographic_manifests):
    from src.tfg_phase0.osm_candidate_scoring import ScoringPolicy
    from src.tfg_phase0.osm_refinement_adapter import OSMRefinementAdapter, load_cartographic_provenance

    paths = dict(local_cartographic_manifests)
    inputs = _small_verified_f3_inputs(tmp_path, paths.pop("f1"))
    cartography = load_cartographic_provenance(inputs, gallery_id="madrid-50m", **paths)
    adapter = OSMRefinementAdapter(inputs, cartography)
    ids = tuple(row.candidate_id for row in inputs.catalog.candidates)
    ranking_data = {**ranking(*ids), "gallery_id": cartography.gallery_id,
                    "visual_dataset_id": cartography.f4_visual_manifest_id,
                    "embedding_dataset_id": cartography.f4_embedding_manifest_id}
    request = refinement(ranking_data, ids[:50])
    handoff = json.loads(json.dumps({"refinement_result": asdict(replace(request, original_ct2l_ranking=ranking_data)),
                                     "provenance": {
        "session_id": "mvp-fixture", "gallery_id": cartography.gallery_id,
        "catalog_size": len(ids), "reserve_size": 50, "catalog_manifest_id": cartography.f1_manifest_id,
        "catalog_sha256": cartography.f1_manifest_sha256, "visual_dataset_id": cartography.f4_visual_manifest_id,
        "visual_sha256": cartography.f4_visual_manifest_sha256,
        "embedding_dataset_id": cartography.f4_embedding_manifest_id,
        "embedding_sha256": cartography.f4_embedding_manifest_sha256,
    }}))
    policy = ScoringPolicy("fixture", {}, 1)
    scored = adapter.refine_dialogue_handoff(handoff, policy)
    assert scored.scored.fallback_reason == "no_effective_osm_signal"
    assert len(scored.scored.candidate_scores) == 50
    visual = scored.to_vlm_input("visual-fixture", {ids[20]: ({"image_sha256": "fixture"},)})
    assert visual.dialogue_provenance["session_id"] == "mvp-fixture"
    assert visual.osm_verification.refinement_result.last_valid_ranking == ranking_data
    assert visual.project_final_order() == (ids[:50], ids[:10])
    promoted_order = ids[:9] + ids[20:21] + ids[9:20] + ids[21:50]
    internal, visible = visual.project_final_order(promoted_order)
    assert set(internal) == set(ids[:50]) and visible[-1] == ids[20]
    assert len(visual.mapillary_evidence_by_candidate) == 1
    with pytest.raises(ValueError, match="complete reserve"):
        visual.project_final_order(promoted_order[:-1])
    handoff["refinement_result"]["reserve_top_n"].reverse()
    with pytest.raises(ValueError, match="final CT2L Top-50"):
        adapter.refine_dialogue_handoff(handoff, policy)
