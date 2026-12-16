#!/usr/bin/env python3
"""Cruza revisión D114.7 y simula política D114.8 sin modificar artefactos."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from research.conservative_quality_policy_d1148 import apply_conservative_quality_policy


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--evaluation", type=Path, required=True)
    parser.add_argument("--diagnostic-review", type=Path, required=True)
    parser.add_argument("--sample", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("análisis D114.8 ya existe")
    evaluation = json.loads(args.evaluation.read_text())
    review = json.loads(args.diagnostic_review.read_text())
    sample = json.loads(args.sample.read_text())
    ledger = json.loads(args.ledger.read_text())
    policy = json.loads(args.policy.read_text())
    diagnostics = {row["image_sha256"]: row for row in review["records"]}
    if len(diagnostics) != 26:
        raise ValueError("diagnóstico D114.7 no contiene 26 SHA")
    shape = {row["image_sha256"]: (row["width_px"], row["height_px"]) for row in sample["views"] if "width_px" in row}
    shape.update({row["image_sha256"]: (row["cpu_metrics"]["width_px"], row["cpu_metrics"]["height_px"]) for row in ledger["records"]})
    simulated = []
    for row in evaluation["records"]:
        width, height = shape[row["image_sha256"]]
        decision = apply_conservative_quality_policy(baseline_outcome=row["outcome"], defects=row["model_defects"], width_px=width, height_px=height)
        simulated.append({**row, "d1148_outcome": decision.outcome, "d1148_reason": decision.reason, "diagnostic": diagnostics.get(row["image_sha256"])})
    decided = [row for row in simulated if row["d1148_outcome"] in {"PASS", "FAIL"}]
    tp = sum(row["d1148_outcome"] == "PASS" and row["human_label"] == "acceptable" for row in decided)
    fp = sum(row["d1148_outcome"] == "PASS" and row["human_label"] in {"limited", "reject"} for row in decided)
    tn = sum(row["d1148_outcome"] == "FAIL" and row["human_label"] in {"limited", "reject"} for row in decided)
    fn = sum(row["d1148_outcome"] == "FAIL" and row["human_label"] == "acceptable" for row in decided)
    diagnostic_groups = defaultdict(Counter)
    for row in simulated:
        if row["diagnostic"]:
            diagnostic_groups[row["outcome"]][row["diagnostic"]["diagnostic_conclusion"]] += 1
    changed = [row for row in simulated if row["d1148_outcome"] != row["outcome"]]
    severe_diagnostics = [row for row in simulated if row["diagnostic"] and row["diagnostic"]["diagnostic_conclusion"] == "real_defect_severe"]
    result = {
        "schema_version": "1.0",
        "contract_version": "d1148-final-diagnosis-and-policy-simulation-v1",
        "status": "retrospective_ai_assisted_diagnostic_not_independent_validation",
        "inputs": {"evaluation_sha256": sha(args.evaluation), "diagnostic_review_sha256": sha(args.diagnostic_review), "sample_sha256": sha(args.sample), "ledger_sha256": sha(args.ledger), "policy_sha256": sha(args.policy)},
        "review_provenance": {"human_reviewer": True, "ai_assistance_in_image_interpretation": True, "fully_independent_human_annotation": False, "original_quality_labels_modified": False},
        "diagnostic_counts": {
            "conclusions": dict(Counter(row["diagnostic_conclusion"] for row in review["records"])),
            "normal_panorama_distortion": dict(Counter(row["normal_panorama_distortion"] for row in review["records"])),
            "stitching_error": dict(Counter(row["stitching_error"] for row in review["records"])),
            "local_overexposure": dict(Counter(row["local_overexposure"] for row in review["records"])),
            "global_overexposure": dict(Counter(row["global_overexposure"] for row in review["records"])),
            "blur": dict(Counter(row["blur"] for row in review["records"])),
            "occlusion": dict(Counter(row["occlusion"] for row in review["records"])),
            "interpretability": dict(Counter(row["scene_interpretability"] for row in review["records"])),
            "by_baseline_outcome": {key: dict(value) for key, value in diagnostic_groups.items()},
        },
        "policy_simulation": {
            "outcomes": dict(Counter(row["d1148_outcome"] for row in simulated)),
            "confusion": {"TP": tp, "FP": fp, "TN": tn, "FN": fn},
            "decision_coverage": {"numerator": len(decided), "denominator": 74, "value": len(decided) / 74},
            "false_fail_rate": {"numerator": fn, "denominator": tp + fn, "value": fn / (tp + fn)},
            "unsafe_pass_rate": {"numerator": fp, "denominator": fp + tn, "value": fp / (fp + tn) if fp + tn else None},
            "changed_count": len(changed),
            "changed": [{"image_sha256": row["image_sha256"], "from": row["outcome"], "to": row["d1148_outcome"], "reason": row["d1148_reason"], "human_label": row["human_label"], "diagnostic_conclusion": row["diagnostic"]["diagnostic_conclusion"] if row["diagnostic"] else None} for row in changed],
            "fail_to_pass_count": sum(row["outcome"] == "FAIL" and row["d1148_outcome"] == "PASS" for row in simulated),
            "human_negatives_remaining_fail": sum(row["human_label"] in {"limited", "reject"} and row["d1148_outcome"] == "FAIL" for row in simulated),
            "severe_diagnostic_cases": [{"image_sha256": row["image_sha256"], "baseline": row["outcome"], "d1148": row["d1148_outcome"], "model_defects": row["model_defects"]} for row in severe_diagnostics],
        },
        "limitations": policy["limitations"],
        "records": simulated,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"diagnostic": result["diagnostic_counts"], "simulation": result["policy_simulation"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
