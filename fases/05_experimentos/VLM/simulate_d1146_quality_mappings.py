#!/usr/bin/env python3
"""Simulaciones D114.6 post hoc; no valida ni promueve políticas."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wilson(n: int, d: int) -> dict[str, object]:
    if not d:
        return {"numerator": n, "denominator": d, "value": None, "wilson_95": None}
    p, z = n / d, 1.959963984540054
    center = (p + z * z / (2 * d)) / (1 + z * z / d)
    half = z * math.sqrt(p * (1 - p) / d + z * z / (4 * d * d)) / (1 + z * z / d)
    return {"numerator": n, "denominator": d, "value": p, "wilson_95": [max(0.0, center - half), min(1.0, center + half)]}


def evaluate(rows: list[dict], mapper) -> dict[str, object]:
    mapped = [{**row, "simulated_outcome": mapper(row)} for row in rows]
    decided = [row for row in mapped if row["simulated_outcome"] in {"PASS", "FAIL"}]
    tp = sum(row["simulated_outcome"] == "PASS" and row["human_label"] == "acceptable" for row in decided)
    fp = sum(row["simulated_outcome"] == "PASS" and row["human_label"] in {"limited", "reject"} for row in decided)
    tn = sum(row["simulated_outcome"] == "FAIL" and row["human_label"] in {"limited", "reject"} for row in decided)
    fn = sum(row["simulated_outcome"] == "FAIL" and row["human_label"] == "acceptable" for row in decided)
    return {
        "outcomes": {state: sum(row["simulated_outcome"] == state for row in mapped) for state in ("PASS", "FAIL", "ABSTAIN", "ERROR")},
        "confusion": {"TP": tp, "FP": fp, "TN": tn, "FN": fn},
        "decision_coverage": wilson(len(decided), len(mapped)),
        "pass_precision": wilson(tp, tp + fp),
        "unsafe_pass_rate": wilson(fp, fp + tn),
        "false_fail_rate": wilson(fn, tp + fn),
        "selective_accuracy": wilson(tp + tn, len(decided)),
        "changed_sha256": [row["image_sha256"] for row in mapped if row["simulated_outcome"] != row["outcome"]],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evaluation", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("simulación D114.6 ya existe")
    evaluation = json.loads(args.evaluation.read_text())
    rows = evaluation["records"]
    original = lambda row: row["outcome"]
    panorama_sa = lambda row: "ABSTAIN" if row["outcome"] == "FAIL" and row["panoramic_2_to_1"] and "SEVERE_ARTIFACTS" in row["model_defects"] else row["outcome"]
    severe_oe = lambda row: "ABSTAIN" if row["outcome"] == "FAIL" and "OVEREXPOSED" in row["model_defects"] else row["outcome"]
    blur = lambda row: "ABSTAIN" if row["outcome"] == "FAIL" and "BLUR" in row["model_defects"] else row["outcome"]
    corroborating = {"BLUR", "UNDEREXPOSED", "OBSTRUCTED_LENS"}
    conservative = lambda row: "ABSTAIN" if row["outcome"] == "FAIL" and ((row["panoramic_2_to_1"] and "SEVERE_ARTIFACTS" in row["model_defects"]) or ("OVEREXPOSED" in row["model_defects"] and not corroborating.intersection(row["model_defects"]))) else row["outcome"]
    result = {
        "schema_version": "1.0",
        "contract_version": "d1146-retrospective-mapping-simulation-v1",
        "status": "development_only_post_hoc_not_validation",
        "input_evaluation_sha256": sha(args.evaluation),
        "warnings": ["human_labels_were_used_to_design_and_compare_these_mappings", "not_independent", "not_for_promotion", "no_original_prediction_modified"],
        "simulations": {
            "original_d114": evaluate(rows, original),
            "panoramic_severe_artifacts_to_abstain": evaluate(rows, panorama_sa),
            "all_overexposed_fail_to_abstain": evaluate(rows, severe_oe),
            "all_blur_fail_to_abstain": evaluate(rows, blur),
            "candidate_conservative_panorama_and_uncorroborated_overexposure": evaluate(rows, conservative),
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    print(json.dumps({key: value["outcomes"] for key, value in result["simulations"].items()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
