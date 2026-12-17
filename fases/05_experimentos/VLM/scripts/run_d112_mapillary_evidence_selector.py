#!/usr/bin/env python3
"""Ejecuta SelectorV2 offline sobre el fixture humano D111 validado."""

from __future__ import annotations

from importlib import import_module
import argparse
import hashlib
import json
import time
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[4]

mapillary_evidence_review_d111 = import_module("fases.03_catalogo.Mapillary.mapillary_evidence_review_d111")
canonical_bytes = mapillary_evidence_review_d111.canonical_bytes
validate_phase1_review = mapillary_evidence_review_d111.validate_phase1_review
validate_phase2_review = mapillary_evidence_review_d111.validate_phase2_review
mapillary_evidence_selector_v2 = import_module("fases.03_catalogo.Mapillary.mapillary_evidence_selector_v2")
digest = mapillary_evidence_selector_v2.digest
select_mapillary_evidence_v2 = mapillary_evidence_selector_v2.select_mapillary_evidence_v2
validate_policy = mapillary_evidence_selector_v2.validate_policy


def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument("--policy",type=Path,required=True);p.add_argument("--package-root",type=Path,required=True);p.add_argument("--phase1",type=Path,required=True);p.add_argument("--phase2",type=Path,required=True);p.add_argument("--d109-package",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--comparison",type=Path,required=True);a=p.parse_args()
    if a.output.exists() or a.comparison.exists():raise ValueError("salida D112 ya existe")
    policy=load(a.policy);validate_policy(policy);package=load(a.package_root/"package.json");phase1=load(a.phase1);phase2=load(a.phase2);d109=load(a.d109_package)
    phase1_fixture=load(a.package_root/"phase-1-blind/fixture.json");phase2_fixture=load(a.package_root/"phase-2-geometry/fixture.json");validate_phase1_review(phase1,phase1_fixture);validate_phase2_review(phase2,phase2_fixture,phase1)
    package_candidates={row["candidate_ref"]:row for row in package["candidates"]};phase1_by={(row["candidate_ref"],view["view_ref"]):view for row in phase1["records"] for view in row["views"]};phase2_by={(row["candidate_ref"],view["view_ref"]):view for row in phase2["records"] for view in row["views"]}
    candidates=[{"candidate_id":row["candidate_id"]} for row in package["candidates"]];opportunities=[];annotations=[];source_sha=sha(a.phase2)
    for candidate in package["candidates"]:
        for view in candidate["views"]:
            key=(candidate["candidate_ref"],view["view_ref"]);h1=phase1_by[key];h2=phase2_by[key];screen=view["technical_screen"]
            opportunities.append({"candidate_id":candidate["candidate_id"],"image_id":view["image_id"],"image_sha256":view["sha256"],"inside_interior":view["strict_interior"],"on_boundary":False,"position_relation":"interior" if view["strict_interior"] else "outside","classification":view["classification"],"ambiguity_status":view["ambiguity_status"],"surface_distance_m":view["surface_distance_m"],"center_distance_m":view["center_distance_m"],"fov_basis":view["fov_basis"],"circular_difference_degrees":view["circular_difference_degrees"],"automatic_warnings":screen["automatic_warnings"],"quality_score":view["quality_score"],"source_pixels":screen["width_px"]*screen["height_px"],"sequence_id":view["sequence_id"]})
            annotations.append({"candidate_id":candidate["candidate_id"],"image_id":view["image_id"],"image_sha256":view["sha256"],"technical_quality":h1["technical_quality"],"relevance":h1["relevance"],"representativeness":h1["representativeness"],"geometry_compatibility":h2["geometry_compatibility"],"final_decision":h2["final_decision"],"signal_source":"d111_human_phase1_phase2_validated","source_sha256":source_sha})
    input_hashes={"candidate_scope_sha256":digest(sorted(row["candidate_id"] for row in candidates)),"opportunities_sha256":digest(opportunities),"annotations_sha256":digest(annotations),"policy_sha256":sha(a.policy)}
    started=time.perf_counter();result=select_mapillary_evidence_v2(candidates=candidates,opportunities=opportunities,annotations=annotations,policy=policy,input_hashes=input_hashes);elapsed_ms=(time.perf_counter()-started)*1000
    no_signal_hashes={**input_hashes,"annotations_sha256":digest([])}
    no_signal_result=select_mapillary_evidence_v2(candidates=candidates,opportunities=opportunities,annotations=[],policy=policy,input_hashes=no_signal_hashes)
    expected_id=result["selector_run_id"];assert expected_id=="mapillary-selector-v2-sha256-"+digest({key:value for key,value in result.items() if key!="selector_run_id"})
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(canonical_bytes(result)+b"\n")
    selected={row["candidate_id"]:row["primary"]["image_id"] for row in result["records"] if row["status"]=="selected"};original={}
    slot_rows=[]
    for panel in d109["panels"]:
        refs={row["candidate_ref"]:row["candidate_id"] for row in panel["candidates"]}
        for image in panel["images"]:original.setdefault(refs[image["candidate_ref"]],image["image_id"])
        slot_rows.append({"query_id":panel["query_id"],"selected_slots":sum(refs[row["candidate_ref"]] in selected for row in panel["candidates"]),"total_slots":len(panel["candidates"])})
    accepted_original={candidate["candidate_id"]:next((view["image_id"] for view in candidate["views"] if view["role"]=="d109_original" and phase2_by[(candidate["candidate_ref"],view["view_ref"])]["final_decision"]=="accept"),None) for candidate in package["candidates"]}
    same=sum(selected.get(cid)==iid for cid,iid in accepted_original.items() if iid);replaced=sum(cid in selected and selected[cid]!=iid for cid,iid in accepted_original.items() if iid);suppressed=sum(iid is None and cid not in selected for cid,iid in accepted_original.items())
    selected_records=[row for row in result["records"] if row["status"]=="selected"]
    selected_annotations=[]
    annotation_by={(row["candidate_id"],row["image_id"]):row for row in annotations}
    for row in selected_records:selected_annotations.append(annotation_by[(row["candidate_id"],row["primary"]["image_id"])])
    comparison={"schema_version":"1.0","contract_version":"d112-d109-paired-selector-comparison-v1","comparison_id":"","status":"completed_development_human_annotations_not_automatic_capability","inputs":{"d109_sha256":sha(a.d109_package),"d111_package_sha256":sha(a.package_root/"package.json"),"phase1_sha256":sha(a.phase1),"phase2_sha256":sha(a.phase2),"selector_result_sha256":sha(a.output)},"protocol":{"same_18_candidates":True,"same_50_images":True,"ground_truth_used":False,"rankings_modified":False,"human_annotations_used_for_development_evaluation":True,"questioner_inference_used":False},"historical":{"raw_presence":len(original),"human_accepted_originals":sum(value is not None for value in accepted_original.values())},"selector_v2":{**result["summary"],"selected_slots":sum(row["selected_slots"] for row in slot_rows),"total_slots":sum(row["total_slots"] for row in slot_rows),"per_panel":slot_rows,"all_selected_technical_quality_acceptable":all(row["technical_quality"]=="acceptable" for row in selected_annotations),"all_selected_representative":all(row["representativeness"]=="representative" for row in selected_annotations),"all_selected_final_accept":all(row["final_decision"]=="accept" for row in selected_annotations),"geometry_compatibility":{"supported":sum(row["geometry_compatibility"]=="supported" for row in selected_annotations),"limited":sum(row["geometry_compatibility"]=="limited" for row in selected_annotations)}},"automatic_capability_without_external_signals":{"selected":no_signal_result["summary"]["selected"],"insufficient":no_signal_result["summary"]["insufficient"],"interpretation":"selector_fails_closed_without_quality_relevance_representativeness_annotations"},"paired":{"same_accepted_original":same,"replaced_accepted_original":replaced,"insufficient_where_original_not_accepted":suppressed,"quality_aligned_coverage_delta":result["summary"]["selected"]-sum(value is not None for value in accepted_original.values())},"limitations":["single_human_reviewer","development_annotations_drive_eligibility","not_automatic_quality_or_representativeness_capability","15m_guard_retrospective","no_questioner_or_geographic_evaluation"]};comparison["comparison_id"]="d112-comparison-sha256-"+digest({key:value for key,value in comparison.items() if key!="comparison_id"});a.comparison.write_bytes(canonical_bytes(comparison)+b"\n")
    schema=load(ROOT/"schemas/mapillary_evidence_selector_v2.schema.json");Draft202012Validator(schema).validate(policy);Draft202012Validator(schema).validate(result)
    print(json.dumps({"selector_run_id":result["selector_run_id"],"summary":result["summary"],"comparison_id":comparison["comparison_id"],"cpu_elapsed_ms":elapsed_ms},sort_keys=True));return 0


if __name__=="__main__":raise SystemExit(main())
