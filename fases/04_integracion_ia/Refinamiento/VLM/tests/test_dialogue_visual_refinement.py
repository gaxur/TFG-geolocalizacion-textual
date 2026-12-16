from dataclasses import asdict, replace
from hashlib import sha256

import pytest

from src.tfg_phase0.dialogue_visual_refinement import (
    combine_visual_refinement, prepare_visual_refinement, qualified_views, resolve_visual_task_asset,
    visual_pilot_budget, visual_task_batches,
)
from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy, score_verification
from src.tfg_phase0.osm_geometry_verifier import CandidateVerification, Claim, Evidence, RefinementResult, VerificationResult
from src.tfg_phase0.refinement_pipeline import OptionalStage, RefinementModules, run_refinements
from src.tfg_phase0.visual_reranking import canonical_bytes, compile_atomic_claims, compile_atomic_claims_v2, visual_binding_probe
from src.tfg_phase0.visual_quality_gate import ManifestAssetResolver, VisualQualityError


def test_existing_gates_and_atomic_tasks_preserve_top50_and_exact_fallback(tmp_path):
    ids = tuple(f"c{i}" for i in range(50))
    rows = [{"candidate_id": cid, "rank": i + 1, "latitude": 40.4, "longitude": -3.7,
             "cosine_similarity": 1.0 - i / 500} for i, cid in enumerate(ids)]
    description = "Estoy dentro de una plaza. Veo una fachada de ladrillo."
    ranking = {"results": rows}
    refinement = RefinementResult(description, description, (), "E0", ranking, ids,
                                  original_ct2l_ranking=ranking,
                                  cartographic_description="I am in a square. There is a brick façade.")
    verification = VerificationResult(
        refinement, "snapshot", tuple(CandidateVerification(row["candidate_id"], row["cosine_similarity"],
                                                             None, ()) for row in rows),
        ids, "catalogue", "geometry-policy",
    )
    association = {"query_id": "session", "candidate_id": ids[12], "image_id": "10", "image_sha256": "a" * 64,
                   "latitude": 40.4, "longitude": -3.7, "camera_type": "perspective", "sequence_id": "s1",
                   "classification": "camera_inside_candidate"}
    quality = {"run_id": "quality", "candidates": [{"candidate_id": ids[12], "accepted_image_ids": ["10"],
                                                   "accepted_image_sha256": ["a" * 64]}],
               "attempts": [{**association, "quality_decision": "ACCEPT", "quality_status": "valid",
                             "quality_task_id": "quality-task"}]}
    overlap = {"plan_id": "overlap", "overlap_gate": {
        "kind": "automated_conservative_overlap_gate_v1",
        "decisions": [{"query_id": "session", "image_id": "10", "decision": "retain"}],
    }}
    def qualify(report, digest="a" * 64):
        return qualified_views("session", [association], quality, report, overlap_asset_sha256={"10": digest})

    photos = qualify(overlap)
    assert not qualify(overlap, "b" * 64)
    scored = score_verification(verification, ScoringPolicy("fallback", {}, 0))
    handoff = replace(scored.to_vlm_input("fixture", photos), dialogue_provenance={"session_id": "session"})
    reviewed = [{"source_turn": 0, "review_ref": "fixture",
                 "claim": claim} for claim in compile_atomic_claims(description)["claims"]]
    assert reviewed
    with pytest.raises(ValueError, match="Top-50"):
        incomplete = replace(refinement, reserve_top_n=ids[:-1])
        prepare_visual_refinement(replace(
            handoff, osm_candidate_order=ids[:-1], osm_verification=replace(verification, refinement_result=incomplete),
        ), reviewed)

    def photo(index):
        raw = f"fixture-{index}".encode()
        path = tmp_path / f"{index}.jpg"
        path.write_bytes(raw)
        return {**photos[ids[12]][0], "image_id": str(index), "sha256": sha256(raw).hexdigest(),
                "logical_path": path.name, "sequence_id": f"s{index}", "size_bytes": len(raw)}

    many = tuple(photo(index) for index in range(20, 25))
    multiview = replace(handoff, mapillary_evidence_by_candidate={ids[12]: many})
    for limit in (2, 3, 4):
        batch_plan = prepare_visual_refinement(multiview, reviewed, views_per_candidate=limit)
        budget = visual_pilot_budget(batch_plan)
        assert budget["views"] == budget["unique_photos"] == limit
        assert budget["maximum_new_inferences"] == limit * len(reviewed)
        assert budget["known_photo_bytes"] == 10 * limit
    task = batch_plan["physical"]["tasks"][0]
    resolver = ManifestAssetResolver(batch_plan["assets"], root=tmp_path)
    asset = resolve_visual_task_asset(batch_plan, task, resolver, maximum_bytes=20)
    asset.path.write_bytes(b"different")
    with pytest.raises(VisualQualityError, match="integridad"):
        resolve_visual_task_asset(batch_plan, task, resolver, maximum_bytes=20)

    flat = {"contract_version": "automated-conservative-overlap-gate-report-v1",
            "policy": {"policy_id": "automated-conservative-overlap-gate-v1"},
            "decisions": [{"query_id": "session", "candidate_image_id": "10", "decision": "retain"}]}
    assert qualify(flat)
    flat["decisions"].append({"query_id": "session", "candidate_image_id": "10", "decision": "exclude"})
    assert not qualify(flat)

    osm_claim = Claim("fixture-osm", reviewed[0]["claim"]["evidence"]["text"], "fixture", "inside")
    verified = replace(verification, candidates=tuple(
        replace(candidate, evidence=(Evidence(osm_claim, "supported" if index == 12 else "unverifiable",
                                              "fixture", "possible_observer", ()),))
        for index, candidate in enumerate(verification.candidates)
    ))
    osm_scored = score_verification(verified, ScoringPolicy("positive", {osm_claim.claim_id: EvidenceWeight(1)}, 0.1))
    assert not osm_scored.fallback_reason
    osm_handoff = replace(osm_scored.to_vlm_input("fixture", photos), dialogue_provenance=handoff.dialogue_provenance)
    osm_plan = prepare_visual_refinement(osm_handoff, reviewed)
    assert reviewed[0]["claim"]["claim_id"] in osm_plan["osm_duplicate_claim_ids"]
    assert len(osm_plan["physical"]["tasks"]) == len(reviewed) - 1

    literal = "Estoy dentro de una plaza"
    containing_claim = replace(osm_claim, text=literal, source_turn=0, source_span=(0, len(literal)))
    containing_verification = replace(verified, candidates=tuple(
        replace(candidate, evidence=(replace(candidate.evidence[0], claim=containing_claim),))
        for candidate in verified.candidates
    ))
    containing_scores = score_verification(containing_verification, osm_scored.policy)
    containing_handoff = replace(containing_scores.to_vlm_input("fixture", photos),
                                 dialogue_provenance=handoff.dialogue_provenance)
    reviewed_v2 = [{"source_turn": 0, "review_ref": "fixture", "claim": claim}
                   for claim in compile_atomic_claims_v2(description)["claims"]]
    contains_plan = prepare_visual_refinement(containing_handoff, reviewed_v2)
    plaza, = [item["claim"] for item in reviewed_v2 if item["claim"]["evidence"]["text"] == "plaza"]
    assert contains_plan["osm_duplicate_claim_ids"] == [plaza["claim_id"]]
    assert any(item["kind"] == "attribute" for item in contains_plan["claims"])
    combined_handoff = {"refinement_result": asdict(refinement),
                        "provenance": {"session_id": "session", "dialogue_enabled": False}}
    osm_order, _ = containing_handoff.project_final_order()
    osm_stage = OptionalStage(osm_order, {row.candidate_id: row for row in containing_scores.candidate_scores},
                              {"source": "fixture-osm"})

    def independent_reviews(records, verdict, *, keep_binding=True):
        return {k: {"verdict": verdict, "claim_id": r["atomic_claim_id"], "image_sha256": r["image_id"],
                    "result_sha256": sha256(canonical_bytes(r)).hexdigest(), "element": True,
                    "attribute": True, "attribute_binding": keep_binding,
                    "observation": "Fixture de la fachada y del revestimiento de la misma fachada."}
                for k,r in records.items()} if verdict else {}

    def composed(visual_verdict, review_verdict=None, *, keep_binding=True):
        records = {
            task["task_id"]: {"source": "fixture-cpu", "status": "valid", "verdict": visual_verdict,
                              "physical_task_id": task["task_id"], "image_id": task["image_sha256"],
                              "atomic_claim_id": task["claim"]["claim_id"]}
            for task in contains_plan["physical"]["tasks"]
        }

        def visual_stage(received, previous):
            assert received is combined_handoff and previous is osm_stage
            reviews = independent_reviews(records, review_verdict, keep_binding=keep_binding)
            result = combine_visual_refinement(containing_handoff, contains_plan, records, beta_visual=0.1,
                                               grounding_reviews=reviews)
            return OptionalStage(result["vlm_order"], result["scores"], result, result["fallback"])

        return run_refinements(combined_handoff, RefinementModules(osm=True, vlm=True),
                               osm=lambda _: osm_stage, vlm=visual_stage)

    combined = composed("supported", "supported")
    assert combined["execution_states"] == {"dialogue": "disabled", "osm": "completed", "vlm": "completed"}
    assert set(combined["final_order"]) == set(ids)
    assert combined["refinement_result"]["last_valid_ranking"] == ranking
    scored_photo = combined["vlm"].scores[ids[12]]
    assert scored_photo["cosine_similarity"] == rows[12]["cosine_similarity"]
    assert scored_photo["osm_score"] > 0 and scored_photo["visual_adjustment"] > 0
    assert combined["vlm"].scores[ids[0]]["visual_adjustment"] == 0
    assert composed("unverifiable")["final_order"] == osm_order
    for withheld in (composed("supported"), composed("supported","contradicted"),
                     composed("supported","supported",keep_binding=False)):
        assert withheld["final_order"] == osm_order
        assert withheld["vlm"].scores[ids[12]]["visual_adjustment"] == 0

    plan = prepare_visual_refinement(handoff, reviewed)
    assert len(plan["associations"]) == 1 and len(plan["osm_order"]) == 50
    tasks = [task for batch in visual_task_batches(plan, batch_size=1) for task in batch]
    assert tasks and len(tasks) == len(plan["physical"]["tasks"])
    decisions = {task["task_id"]: {"source": "fixture", "status": "valid", "verdict": "supported",
                                  "physical_task_id": task["task_id"], "image_id": task["image_sha256"],
                                  "atomic_claim_id": task["claim"]["claim_id"]} for task in tasks}
    visual = combine_visual_refinement(handoff, plan, decisions, beta_visual=0.1,
                                       grounding_reviews=independent_reviews(decisions, "supported"))
    assert set(visual["vlm_order"]) == set(ids) and ids[12] in visual["visible"]
    assert visual["scores"][ids[0]]["visual_coverage"] == "no_coverage"
    assert visual["scores"][ids[12]]["cosine_similarity"] == rows[12]["cosine_similarity"]
    assert visual["ct2l_ranking"] == visual["dialogue_ranking"] == ranking
    neutral = {task_id: {**row, "verdict": "unverifiable"} for task_id, row in decisions.items()}
    fallback = combine_visual_refinement(handoff, plan, neutral, beta_visual=0.1)
    assert fallback["vlm_order"] == ids and fallback["fallback"]
    with pytest.raises(ValueError, match="expediente físico"):
        combine_visual_refinement(handoff, plan, {}, beta_visual=0.1)
    with pytest.raises(ValueError, match="literal revisado"):
        prepare_visual_refinement(handoff, [{**reviewed[0], "claim": {**reviewed[0]["claim"],
                                                                     "source_text_sha256": "wrong"}}])

    stale = {task_id: dict(row) for task_id, row in decisions.items()}
    stale[next(iter(stale))]["image_id"] = "another-image"
    with pytest.raises(ValueError, match="Veredicto visual"):
        combine_visual_refinement(handoff, plan, stale, beta_visual=0.1)


@pytest.mark.parametrize(("sequences", "primary", "checks", "state"), [
    (("s1", "s2"), ("supported", "supported"), ("supported", "supported"), "supported"),
    (("s1", "s1"), ("supported", "supported"), ("supported", "supported"), "unverifiable"),
    (("s1", "s2"), ("supported", "unverifiable"), ("supported", "unverifiable"), "unverifiable"),
    (("s1", "s2"), ("supported", "supported"), ("supported", "unverifiable"), "unverifiable"),
    (("s1", "s2"), ("supported", "contradicted"), ("supported", "contradicted"), "conflict"),
    (("s1", "s2"), ("contradicted", "contradicted"), ("contradicted", "contradicted"), "contradicted"),
])
def test_automatic_visual_binding_requires_agreeing_views(sequences, primary, checks, state):
    import json

    ids = tuple(f"cell-{i}" for i in range(50))
    rows = [{"candidate_id": cid, "rank": i + 1, "latitude": 40.4, "longitude": -3.7,
             "cosine_similarity": 1.0 - i / 500} for i, cid in enumerate(ids)]
    description = "Veo una fachada de ladrillo."
    ranking = {"results": rows}
    refinement = RefinementResult(description, description, (), "E0", ranking, ids, original_ct2l_ranking=ranking)
    verified = VerificationResult(
        refinement, "snapshot", tuple(CandidateVerification(row["candidate_id"], row["cosine_similarity"], None, ())
                                       for row in rows), ids, "catalogue", "geometry-policy",
    )
    photos = tuple({"latitude": 40.4, "longitude": -3.7, "camera_type": "perspective",
                    "image_id": str(i), "sha256": str(i) * 64, "sequence_id": seq,
                    "classification": "camera_inside_candidate", "quality_decision": "ACCEPT",
                    "overlap_decision": "retain"} for i, seq in enumerate(sequences, 1))
    handoff = replace(score_verification(verified, ScoringPolicy("neutral", {}, 0)).to_vlm_input(
        "fixture", {ids[12]: photos}), dialogue_provenance={"session_id": "session"})
    claim, = [claim for claim in compile_atomic_claims_v2(description)["claims"] if claim["kind"] == "attribute"]
    plan = prepare_visual_refinement(handoff, [{"claim": claim, "source_turn": 0, "review_ref": "fixture"}],
                                     views_per_candidate=2, ground_compound_claims=True)
    results, bindings = {}, {}
    for task in plan["physical"]["tasks"]:
        task_id = task["task_id"]
        i = int(task["image_id"]) - 1
        receipt = {"candidate_id": ids[12], "sequence_id": sequences[i], "status": "valid"}
        results[task_id] = {**receipt, "physical_task_id": task_id, "image_id": task["image_sha256"],
                            "atomic_claim_id": claim["claim_id"], "verdict": primary[i], "source": "fixture"}
        bindings[task_id] = {**receipt, "claim_id": visual_binding_probe(claim)["claim_id"],
                             "image_sha256": task["image_sha256"], "verdict": checks[i],
                             "raw_output": json.dumps({"verdict": checks[i]})}
    outcome = combine_visual_refinement(handoff, plan, results, beta_visual=0.1, binding_results=bindings,
                                        require_distinctive_evidence=True)
    assert outcome["aggregate"]["candidates"][12]["claims"][0]["state"] == state
    assert set(outcome["vlm_order"]) == set(ids)
    if state == "supported":
        assert outcome["scores"][ids[12]]["visual_adjustment"] == pytest.approx(0.1)
    else:
        assert outcome["vlm_order"] == ids
    key = next(iter(bindings))
    with pytest.raises(ValueError, match="otra afirmación o vista"):
        combine_visual_refinement(handoff, plan, results, beta_visual=0.1,
                                  binding_results={**bindings, key: {**bindings[key], "image_sha256": "0"*64}})
