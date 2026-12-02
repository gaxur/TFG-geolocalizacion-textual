#!/usr/bin/env python3
"""Evalúa D114.3 tras freeze; conserva ERROR y NOT_EXECUTED en el denominador."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def wilson(numerator: int, denominator: int) -> dict[str, object]:
    if not denominator:
        return {"numerator": numerator, "denominator": denominator, "value": None, "wilson_95": None}
    p, z = numerator / denominator, 1.959963984540054
    center = (p + z * z / (2 * denominator)) / (1 + z * z / denominator)
    half = z * math.sqrt(p * (1 - p) / denominator + z * z / (4 * denominator * denominator)) / (1 + z * z / denominator)
    return {"numerator": numerator, "denominator": denominator, "value": p, "wilson_95": [max(0.0, center - half), min(1.0, center + half)]}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--phase1", type=Path, required=True)
    parser.add_argument("--human-commit", type=Path, required=True)
    parser.add_argument("--d1142-fixture", type=Path, required=True)
    parser.add_argument("--d1142-run-root", type=Path, required=True)
    parser.add_argument("--d1143-fixture", type=Path, required=True)
    parser.add_argument("--d1143-run-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("evaluación D114.3 ya existe")
    sample = json.loads(args.sample.read_text())
    ledger = json.loads(args.ledger.read_text())
    phase1 = json.loads(args.phase1.read_text())
    human_commit = json.loads(args.human_commit.read_text())
    old_fixture = json.loads(args.d1142_fixture.read_text())
    old_run = json.loads((args.d1142_run_root / "run.json").read_text())
    new_fixture = json.loads(args.d1143_fixture.read_text())
    new_run = json.loads((args.d1143_run_root / "run.json").read_text())
    d111_labels = {}
    for candidate in phase1["records"]:
        for view in candidate["views"]:
            d111_labels[(candidate["candidate_ref"], view["view_ref"])] = view["technical_quality"]
    label_by_sha = {}
    for row in sample["views"]:
        if row["source_group"] == "D111_FROZEN_HUMAN_LABEL":
            label_by_sha[row["image_sha256"]] = row["human_technical_quality"]
    blind_to_sha = {row["blind_view_id"]: row["image_sha256"] for row in ledger["records"]}
    for record in human_commit["annotation"]["records"]:
        label_by_sha[blind_to_sha[record["blind_view_id"]]] = record["technical_quality"]
    if len(label_by_sha) != 74:
        raise ValueError("referencias humanas no cubren 74 SHA")
    shape_by_sha = {}
    for row in sample["views"]:
        if "width_px" in row:
            shape_by_sha[row["image_sha256"]] = (row["width_px"], row["height_px"])
    for row in ledger["records"]:
        shape_by_sha[row["image_sha256"]] = (row["cpu_metrics"]["width_px"], row["cpu_metrics"]["height_px"])
    old_fixture_by_ref = {row["view_ref"]: row for row in old_fixture["views"]}
    rows = []
    for record in old_run["records"]:
        image_sha = old_fixture_by_ref[record["view_ref"]]["image_sha256"]
        observation_path = args.d1142_run_root / f"view-{record['index']:02d}-{record['view_ref']}" / "observation.json"
        observation = json.loads(observation_path.read_text())["observation"] if observation_path.exists() else None
        rows.append({"image_sha256": image_sha, "source": "D1142_REUSED", "human_label": label_by_sha[image_sha], "outcome": record["decision"], "defects": observation["defects"] if observation else [], "severity": observation["severity"] if observation else None, "observability": observation["observability"] if observation else None, "panoramic_2_to_1": shape_by_sha[image_sha][0] / shape_by_sha[image_sha][1] >= 1.9})
    new_fixture_by_ref = {row["view_ref"]: row for row in new_fixture["views"]}
    executed_sha = set()
    for record in new_run["records"]:
        image_sha = new_fixture_by_ref[record["view_ref"]]["image_sha256"]
        executed_sha.add(image_sha)
        rows.append({"image_sha256": image_sha, "source": "D1143_NEW", "human_label": label_by_sha[image_sha], "outcome": record["decision"], "defects": [], "severity": None, "observability": None, "panoramic_2_to_1": shape_by_sha[image_sha][0] / shape_by_sha[image_sha][1] >= 1.9})
    old_sha = {row["image_sha256"] for row in rows if row["source"] == "D1142_REUSED"}
    for image_sha in sorted(set(label_by_sha) - old_sha - executed_sha):
        rows.append({"image_sha256": image_sha, "source": "D1143_NEW", "human_label": label_by_sha[image_sha], "outcome": "NOT_EXECUTED", "defects": [], "severity": None, "observability": None, "panoramic_2_to_1": shape_by_sha[image_sha][0] / shape_by_sha[image_sha][1] >= 1.9})
    if len(rows) != 74 or len({row["image_sha256"] for row in rows}) != 74:
        raise ValueError("evaluación no cubre 74 vistas únicas")
    decided = [row for row in rows if row["outcome"] in {"PASS", "FAIL"}]
    tp = sum(row["outcome"] == "PASS" and row["human_label"] == "acceptable" for row in decided)
    fp = sum(row["outcome"] == "PASS" and row["human_label"] in {"limited", "reject"} for row in decided)
    tn = sum(row["outcome"] == "FAIL" and row["human_label"] in {"limited", "reject"} for row in decided)
    fn = sum(row["outcome"] == "FAIL" and row["human_label"] == "acceptable" for row in decided)
    defects = Counter(defect for row in rows for defect in row["defects"])
    panorama = {}
    for name, value in (("panoramic_2_to_1", True), ("conventional", False)):
        group = [row for row in rows if row["panoramic_2_to_1"] is value]
        acceptable_decided = [row for row in group if row["human_label"] == "acceptable" and row["outcome"] in {"PASS", "FAIL"}]
        panorama[name] = {"total": len(group), "outcomes": dict(Counter(row["outcome"] for row in group)), "acceptable_decided": len(acceptable_decided), "false_fails": sum(row["outcome"] == "FAIL" for row in acceptable_decided), "false_fail_rate": wilson(sum(row["outcome"] == "FAIL" for row in acceptable_decided), len(acceptable_decided))}
    decision = "REDESIGN_QUALITY_GATE"
    evaluation = {
        "schema_version": "1.0",
        "contract_version": "d1143-quality-validation-evaluation-v1",
        "evaluation_id": "",
        "status": "completed_incomplete_campaign_no_promotion",
        "decision": decision,
        "inputs": {"sample_sha256": sha(args.sample), "human_commit_sha256": sha(args.human_commit), "d1142_run_sha256": sha(args.d1142_run_root / "run.json"), "d1142_commit_sha256": sha(args.d1142_run_root / "commit.json"), "d1143_fixture_sha256": sha(args.d1143_fixture), "d1143_run_sha256": sha(args.d1143_run_root / "run.json"), "d1143_commit_sha256": sha(args.d1143_run_root / "commit.json")},
        "reference_counts": dict(Counter(row["human_label"] for row in rows)),
        "outcome_counts": dict(Counter(row["outcome"] for row in rows)),
        "contractual": {"reused_valid": 12, "new_valid": 0, "new_error": 3, "new_not_executed": 59, "new_physical_inferences": 3, "new_model_loads": 1, "retries": 0, "stop_reason": new_run["stop_reason"]},
        "confusion_on_decisions": {"TP": tp, "FP": fp, "TN": tn, "FN": fn},
        "metrics": {"decision_coverage": wilson(len(decided), 74), "pass_precision": wilson(tp, tp + fp), "false_pass_count": fp, "unsafe_pass_rate": wilson(fp, fp + tn), "false_fail_rate": wilson(fn, tp + fn), "selective_accuracy": wilson(tp + tn, len(decided)), "conservative_total_accuracy": wilson(tp + tn, 74)},
        "model_defect_counts_on_valid_outputs": dict(defects),
        "panorama_analysis": panorama,
        "new_execution_failure": {"type": "OSError", "message": "read-only root prevented creation of /root/.triton", "visual_evidence_produced": False, "raw_outputs_produced": 0, "output_tokens": 0},
        "individual_disagreements": [row for row in rows if row["outcome"] == "FAIL" and row["human_label"] == "acceptable"],
        "limitations": ["59_of_62_new_views_not_executed_after_predeclared_stop", "3_new_errors_are_infrastructure_not_visual_predictions", "only_12_reused_decisions_support_confusion_metrics", "7_human_negatives_below_predeclared_minimum_10", "development_reuse", "single_human_reviewer", "panorama_result_unchanged_from_d1142"],
        "records": rows,
    }
    evaluation["evaluation_id"] = "d1143-evaluation-sha256-" + hashlib.sha256(canonical({key: value for key, value in evaluation.items() if key != "evaluation_id"})).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(json.dumps(evaluation, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n")
    print(json.dumps({"decision": decision, "evaluation_id": evaluation["evaluation_id"], "outcome_counts": evaluation["outcome_counts"], "confusion": evaluation["confusion_on_decisions"], "evaluation_sha256": sha(args.output)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
