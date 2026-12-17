#!/usr/bin/env python3
"""Compone dos verificadores sobre E0 real y audita sus recibos sin inferencia."""

from importlib import import_module
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path

from src.tfg_phase0.camera_candidate_spatial import classify_camera_candidate
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.dialogue_visual_refinement import combine_visual_refinement, prepare_visual_refinement
from src.tfg_phase0.f3_inputs import load_verified_f3_inputs
from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy

manual_evidence = import_module("fases.05_experimentos.Verificador_OSM.osm_development_pilot").manual_evidence
from src.tfg_phase0.osm_refinement_adapter import OSMRefinementAdapter, load_cartographic_provenance
from src.tfg_phase0.refinement_pipeline import OptionalStage, RefinementModules, run_refinements
from src.tfg_phase0.visual_reranking import canonical_bytes, compile_atomic_claims_v2, parse_verdict_only


def read(path):
    return json.loads(path.read_bytes())


def file_hash(path):
    return sha256(path.read_bytes()).hexdigest()


def digest(value):
    return sha256(canonical_bytes(value)).hexdigest()


def released(packet, stagelease):
    pending = read(packet / "pending.json")
    expected = pending["expected"]
    operation_hash = digest(expected)
    terminal_path = packet / "inbox/terminals" / f"{expected['operation_id']}.json"
    terminal = read(terminal_path)
    receipt_path = stagelease / f"{operation_hash}.release.json"
    receipt = read(receipt_path)
    for path, expected_hash in expected.get("comparison_seals", {}).items():
        if file_hash(Path(path)) != expected_hash:
            raise ValueError(f"Sello visual divergente: {path}")
    if (terminal["status"] != "SUCCEEDED" or terminal["operation_id"] != expected["operation_id"]
            or pending["plan"]["operation_sha256"] != operation_hash
            or receipt["lease"]["operation_sha256"] != operation_hash
            or receipt["terminal_sha256"] != digest(terminal) or receipt["cgroup_state"] != "removed"
            or receipt["postflight_sha256"] != terminal["postflight_sha256"]):
        raise ValueError("Falta un postflight verificable de inferencia")
    return terminal["result"], {"operation_sha256": operation_hash, "terminal_sha256": file_hash(terminal_path),
                                "stagelease_receipt_sha256": file_hash(receipt_path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("packet", "source-root", "source-session", "stagelease", "inventory", "region", "snapshot",
                "rules", "selection", "output"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    args = parser.parse_args()
    root = args.packet
    handoff_path = root / "handoff.json"
    handoff = read(handoff_path)
    provenance = handoff["provenance"]
    document = handoff["refinement_result"]
    photo = read(root / "photo.json")
    source_session = read(args.source_session)
    panel, = [row for row in source_session["panels"] if row["round"] == 0]
    panel_row, = [row for row in panel["images"] if row["image_id"] == photo["asset"]["image_id"]]
    camera, = [row for row in read(args.inventory)["images"] if str(row["image_id"]) == panel_row["image_id"]]
    quality, quality_receipt = released(root / "quality", args.stagelease)
    record = quality["record"]
    candidate_id = panel_row["candidate_id"]
    candidate = next(row for row in document["last_valid_ranking"]["results"] if row["candidate_id"] == candidate_id)
    x, y = wgs84_to_epsg25830(candidate["latitude"], candidate["longitude"])
    geometry = classify_camera_candidate(camera, {"center_easting_m": x, "center_northing_m": y})
    jpeg = args.source_root / photo["asset"]["logical_path"]
    if (file_hash(args.source_session) != provenance["source_session_file_sha256"]
            or digest(panel) != photo["source_panel_sha256"] or file_hash(jpeg) != panel_row["sha256"]
            or file_hash(jpeg) != record["image_sha256"] or candidate_id != record["candidate_id"]
            or geometry["base_category"] != panel_row["association"]
            or not geometry["within_round"] or camera["sequence_id"] != panel_row["sequence_id"]
            or record["quality_decision"] != "ACCEPT" or record["reason_codes"] != ["USABLE_SCENE"]
            or len({row["sha256"] for row in panel["images"]}) != len(panel["images"])
            or len({row["source_sha256"] for row in panel["images"]}) != len(panel["images"])):
        raise ValueError("El panel, la proyección geométrica y el gate deben referenciar los mismos bytes")

    paths = {key: args.source_root / path for key, path in read(root / "manifest-paths.json").items()}
    inputs = load_verified_f3_inputs(manifest_path=paths["catalog"], snapshot_dir=args.snapshot,
                                     config_path=args.region, rules_path=args.rules)
    cartography = load_cartographic_provenance(inputs, gallery_id=provenance["gallery_id"],
                                             selection_path=args.selection, visual_manifest_path=paths["visual"],
                                             embedding_manifest_path=paths["embedding"])
    adapter = OSMRefinementAdapter(inputs, cartography)
    evidence = manual_evidence(adapter.prepare_dialogue_handoff(handoff), read(root / "annotation.json"))
    weights = {row.claim_id: EvidenceWeight(1) for row in evidence.decisions if row.status == "eligible"}
    policy = ScoringPolicy("osm-positive", weights, 0.1, minimum_coverage=0.5, mode="positive")
    osm = adapter.refine_dialogue_handoff(handoff, policy, evidence=evidence)
    approved = {**camera, **photo["asset"], "quality_decision": "ACCEPT", "overlap_decision": "retain",
                "classification": geometry["base_category"], "orientation_comparable": False}
    visual_input = osm.to_vlm_input("shared-e0-provisional", {candidate_id: (approved,)})
    osm_order, _ = visual_input.project_final_order()
    if list(osm_order) != read(root / "osm.json")["arms"]["osm-positive"]["order"]:
        raise ValueError("La composición recibió un orden OSM distinto del auditado")

    reviewed, claims, receipts = [], {}, {"quality": quality_receipt}
    resource_summary = {"quality": quality["resources"]}
    for name, plan_name in (("claim", "claim-plan-v4.json"), ("presence", "presence-plan.json")):
        plan_path = root / plan_name
        claim, = read(plan_path)["claims"]["claims"]
        verdict, receipts[name] = released(root / name, args.stagelease)
        native, = verdict["records"]
        seals = read(root / name / "pending.json")["expected"]["comparison_seals"]
        if (seals[str(plan_path.resolve())] != file_hash(plan_path)
                or seals[str(handoff_path.resolve())] != file_hash(handoff_path)
                or native["image_sha256"] != record["image_sha256"] or native["candidate_id"] != candidate_id
                or native["claim_id"] != claim["claim_id"] or native["status"] != "valid"
                or native["verdict"] != parse_verdict_only(native["raw_output"])):
            raise ValueError("El veredicto visual no corresponde al claim ni al E0 sellados")
        claims[claim["claim_id"]] = native
        reviewed.append({"claim": claim, "source_turn": 0, "review_ref": file_hash(plan_path)})
        resource_summary[name] = verdict["resources"]
    clause = evidence.decisions[0].claim.source_span
    square, = [claim for claim in compile_atomic_claims_v2(document["original_description"])["claims"]
               if claim["kind"] == "object_presence" and claim["value"]["object_type"] == "square"
               and clause[0] <= claim["evidence"]["span"]["start"] < clause[1]]
    reviewed.append({"claim": square, "source_turn": 0, "review_ref": file_hash(root / "annotation.json")})
    plan = prepare_visual_refinement(visual_input, reviewed)
    tasks = plan["physical"]["tasks"]
    if (plan["osm_duplicate_claim_ids"] != [square["claim_id"]]
            or len(tasks) != len(claims) or {row["claim"]["claim_id"] for row in tasks} != claims.keys()):
        raise ValueError("Se esperaba una omisión por duplicidad OSM y una tarea única por claim visual")
    physical = {row["task_id"]: {**claims[row["claim"]["claim_id"]], "source": "supervised_cpu_bf16",
                                  "physical_task_id": row["task_id"],
                                  "atomic_claim_id": row["claim"]["claim_id"], "image_id": row["image_sha256"]}
                for row in tasks}
    visual = combine_visual_refinement(visual_input, plan, physical, beta_visual=0.1)
    neutral = {key: {**row, "verdict": "unverifiable"} for key, row in physical.items()}
    fallback = combine_visual_refinement(visual_input, plan, neutral, beta_visual=0.1)
    if fallback["vlm_order"] != osm_order or not fallback["fallback"]:
        raise ValueError("El VLM neutral debe conservar exactamente el ranking OSM")
    scores = {row.candidate_id: row for row in osm.scored.candidate_scores}
    result = run_refinements(handoff, RefinementModules(osm=True, vlm=True),
        osm=lambda _: OptionalStage(osm_order, scores, {"claims": evidence.decisions, "cartography": cartography}, osm.scored.fallback_reason),
        vlm=lambda *_: OptionalStage(visual["vlm_order"], visual["scores"], visual, visual["fallback"]))
    if any(result["vlm"].scores[cid]["cosine_similarity"] != scores[cid].dialogue_score for cid in osm_order):
        raise ValueError("La composición modificó algún coseno")
    result.update(fallback_exact=True, stage_release_receipts=receipts, resources=resource_summary,
                  policy_status="provisional", new_inferences=0, camera_inventory_sha256=file_hash(args.inventory))
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, default=asdict, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
