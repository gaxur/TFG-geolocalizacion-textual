#!/usr/bin/env python3
"""Materializa estado D115 CPU sobre D111; relevance/representativeness fail-closed."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.conservative_quality_policy_d1148 import apply_conservative_quality_policy
from research.mapillary_evidence_selector_v2 import digest
from research.mapillary_visual_signals_d115 import association_representativeness_prediction, metadata_relevance_prediction, run_s2a_offline


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--d111-package-root", type=Path, required=True)
    parser.add_argument("--d1145-evaluation", type=Path, required=True)
    parser.add_argument("--d112-policy", type=Path, required=True)
    parser.add_argument("--d115-policy", type=Path, required=True)
    parser.add_argument("--d1148-policy", type=Path, required=True)
    parser.add_argument("--phase1", type=Path, required=True)
    parser.add_argument("--phase2", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise ValueError("output D115 ya existe")
    package_path = args.d111_package_root / "package.json"
    package = json.loads(package_path.read_text())
    phase1 = json.loads(args.phase1.read_text());phase2 = json.loads(args.phase2.read_text())
    phase1_by={(row["candidate_ref"],view["view_ref"]):view for row in phase1["records"] for view in row["views"]};phase2_by={(row["candidate_ref"],view["view_ref"]):view for row in phase2["records"] for view in row["views"]}
    evaluation = json.loads(args.d1145_evaluation.read_text())
    d112_policy = json.loads(args.d112_policy.read_text())
    d115_policy = json.loads(args.d115_policy.read_text())
    quality_by_sha = {row["image_sha256"]: row for row in evaluation["records"]}
    candidates, opportunities, quality, relevance, representativeness = [], [], [], [], []
    geometry_source_sha = sha(package_path)
    d115_policy_sha = sha(args.d115_policy)
    human_relevance=[];human_representativeness=[]
    for candidate in package["candidates"]:
        candidates.append({"candidate_id": candidate["candidate_id"]})
        for view in candidate["views"]:
            screen = view["technical_screen"]
            opportunity = {"candidate_id": candidate["candidate_id"], "image_id": view["image_id"], "image_sha256": view["sha256"], "inside_interior": view["strict_interior"], "on_boundary": False, "position_relation": "interior" if view["strict_interior"] else "outside", "classification": view["classification"], "ambiguity_status": view["ambiguity_status"], "surface_distance_m": view["surface_distance_m"], "center_distance_m": view["center_distance_m"], "fov_basis": view["fov_basis"], "circular_difference_degrees": view["circular_difference_degrees"], "automatic_warnings": screen["automatic_warnings"], "quality_score": view["quality_score"], "source_pixels": screen["width_px"] * screen["height_px"], "sequence_id": view["sequence_id"], "perceptual_hash": screen["perceptual_hash"], "geometry_compatibility": "supported" if view["strict_interior"] else "limited"}
            opportunities.append(opportunity)
            frozen = quality_by_sha[view["sha256"]]
            overlay = apply_conservative_quality_policy(baseline_outcome=frozen["outcome"], defects=frozen["model_defects"], width_px=screen["width_px"], height_px=screen["height_px"])
            label = "acceptable" if overlay.outcome == "PASS" else "reject" if overlay.outcome == "FAIL" else None
            quality.append({"candidate_id": candidate["candidate_id"], "image_id": view["image_id"], "image_sha256": view["sha256"], "dimension": "technical_quality", "decision": overlay.outcome, "predicted_label": label, "abstention_reason": overlay.reason if overlay.outcome == "ABSTAIN" else None, "error_code": None, "prediction_id": "d115-quality-overlay-sha256-" + digest({"image_sha256": view["sha256"], "baseline": frozen["outcome"], "overlay": overlay.outcome, "reason": overlay.reason})})
            relevance.append(metadata_relevance_prediction(candidate_id=candidate["candidate_id"], image_id=view["image_id"], image_sha256=view["sha256"], policy_sha256=d115_policy_sha))
            representativeness.append(association_representativeness_prediction(candidate_id=candidate["candidate_id"], image_id=view["image_id"], image_sha256=view["sha256"], geometry_source_sha256=geometry_source_sha, policy_sha256=d115_policy_sha))
            h1=phase1_by[(candidate["candidate_ref"],view["view_ref"])]
            human_relevance.append({"candidate_id":candidate["candidate_id"],"image_id":view["image_id"],"image_sha256":view["sha256"],"dimension":"stable_urban_relevance","decision":"PASS" if h1["relevance"] in {"relevant_stable_environment","generic_but_usable"} else "FAIL" if h1["relevance"]=="irrelevant" else "ABSTAIN","predicted_label":h1["relevance"] if h1["relevance"]!="unverifiable" else None,"abstention_reason":"human_unverifiable" if h1["relevance"]=="unverifiable" else None,"error_code":None,"prediction_id":"d115-human-ceiling"})
            human_representativeness.append({"candidate_id":candidate["candidate_id"],"image_id":view["image_id"],"image_sha256":view["sha256"],"dimension":"cell_representativeness","decision":"PASS" if h1["representativeness"]=="representative" else "FAIL" if h1["representativeness"] in {"partially_representative","not_representative"} else "ABSTAIN","predicted_label":h1["representativeness"] if h1["representativeness"]!="unverifiable" else None,"abstention_reason":"human_unverifiable" if h1["representativeness"]=="unverifiable" else None,"error_code":None,"prediction_id":"d115-human-ceiling"})
    sort_rows = lambda values: sorted(values, key=lambda row: (row["candidate_id"], row.get("image_id", "")))
    candidates = sorted(candidates, key=lambda row: row["candidate_id"])
    input_hashes = {"candidate_scope_sha256": digest(candidates), "opportunities_sha256": digest(sort_rows(opportunities)), "quality_predictions_sha256": digest(sort_rows(quality)), "relevance_predictions_sha256": digest(sort_rows(relevance)), "representativeness_predictions_sha256": digest(sort_rows(representativeness)), "d112_policy_sha256": sha(args.d112_policy), "d115_policy_sha256": d115_policy_sha}
    result = run_s2a_offline(candidates=candidates, opportunities=opportunities, quality_predictions=quality, relevance_predictions=relevance, representativeness_predictions=representativeness, d112_policy=d112_policy, d115_policy=d115_policy, input_hashes=input_hashes, projection_enabled=False)
    ceiling_quality=[]
    for candidate in package["candidates"]:
        for view in candidate["views"]:
            h1=phase1_by[(candidate["candidate_ref"],view["view_ref"])]
            ceiling_quality.append({"candidate_id":candidate["candidate_id"],"image_id":view["image_id"],"image_sha256":view["sha256"],"dimension":"technical_quality","decision":"PASS" if h1["technical_quality"]=="acceptable" else "FAIL" if h1["technical_quality"] in {"limited","reject"} else "ABSTAIN","predicted_label":h1["technical_quality"] if h1["technical_quality"]!="uncertain" else None,"abstention_reason":"human_uncertain" if h1["technical_quality"]=="uncertain" else None,"error_code":None,"prediction_id":"d115-human-ceiling"})
    ceiling_hashes={"candidate_scope_sha256":input_hashes["candidate_scope_sha256"],"opportunities_sha256":input_hashes["opportunities_sha256"],"quality_predictions_sha256":digest(sort_rows(ceiling_quality)),"relevance_predictions_sha256":digest(sort_rows(human_relevance)),"representativeness_predictions_sha256":digest(sort_rows(human_representativeness)),"d112_policy_sha256":input_hashes["d112_policy_sha256"],"d115_policy_sha256":input_hashes["d115_policy_sha256"]}
    ceiling=run_s2a_offline(candidates=candidates,opportunities=opportunities,quality_predictions=ceiling_quality,relevance_predictions=human_relevance,representativeness_predictions=human_representativeness,d112_policy=d112_policy,d115_policy=d115_policy,input_hashes=ceiling_hashes,projection_enabled=True)
    args.output_root.mkdir(parents=True)
    artifacts = {"result.json": result, "human-ceiling-result.json":ceiling,"quality-predictions.json": {"records": sort_rows(quality)}, "relevance-predictions.json": {"records": sort_rows(relevance)}, "representativeness-predictions.json": {"records": sort_rows(representativeness)}}
    for name, document in artifacts.items():
        (args.output_root / name).write_text(json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    manifest = {"schema_version": "1.0", "contract_version": "d115-cpu-development-manifest-v1", "inputs": {"d111_package_sha256": sha(package_path),"phase1_sha256":sha(args.phase1),"phase2_sha256":sha(args.phase2), "d1145_evaluation_sha256": sha(args.d1145_evaluation), "d112_policy_sha256": sha(args.d112_policy), "d115_policy_sha256": d115_policy_sha, "d1148_policy_sha256": sha(args.d1148_policy)}, "artifacts": {name: sha(args.output_root / name) for name in artifacts}, "summary": result["summary"],"human_ceiling_summary":ceiling["summary"],"limitations":["human_ceiling_uses_d111_labels_not_automatic_capability","single_reviewer_development"]}
    (args.output_root / "manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"run_id": result["run_id"], "summary": result["summary"], "manifest_sha256": sha(args.output_root / "manifest.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
