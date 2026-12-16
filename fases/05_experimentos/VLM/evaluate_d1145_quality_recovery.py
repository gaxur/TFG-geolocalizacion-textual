#!/usr/bin/env python3
"""Evalúa las 74 vistas D114.5 después del commit de predicciones."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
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


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    index = (len(ordered) - 1) * q
    low, high = math.floor(index), math.ceil(index)
    return ordered[low] if low == high else ordered[low] * (high - index) + ordered[high] * (index - low)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--human-commit", type=Path, required=True)
    parser.add_argument("--d1142-fixture", type=Path, required=True)
    parser.add_argument("--d1142-run-root", type=Path, required=True)
    parser.add_argument("--d1145-fixture", type=Path, required=True)
    parser.add_argument("--d1145-run-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("evaluación D114.5 ya existe")
    sample = json.loads(args.sample.read_text())
    ledger = json.loads(args.ledger.read_text())
    human_commit = json.loads(args.human_commit.read_text())
    old_fixture = json.loads(args.d1142_fixture.read_text())
    old_run = json.loads((args.d1142_run_root / "run.json").read_text())
    new_fixture = json.loads(args.d1145_fixture.read_text())
    new_run = json.loads((args.d1145_run_root / "run.json").read_text())
    new_commit = json.loads((args.d1145_run_root / "commit.json").read_text())
    if sha(args.d1145_run_root / "run.json") != new_commit["run_sha256"] or new_commit["status"] != "committed_before_human_label_join":
        raise ValueError("run D114.5 no estaba congelado antes de etiquetas")
    if new_run["protocol"]["physical_inferences"] != 62 or new_run["protocol"]["model_loads"] != 1 or new_run["protocol"]["retries"] != 0 or new_run["stop_reason"] != "completed" or len(new_run["records"]) != 62:
        raise ValueError("ejecución D114.5 incompleta")
    label_by_sha = {row["image_sha256"]: row["human_technical_quality"] for row in sample["views"] if row["source_group"] == "D111_FROZEN_HUMAN_LABEL"}
    blind_to_sha = {row["blind_view_id"]: row["image_sha256"] for row in ledger["records"]}
    human_defects_by_sha = {}
    for record in human_commit["annotation"]["records"]:
        image_sha = blind_to_sha[record["blind_view_id"]]
        label_by_sha[image_sha] = record["technical_quality"]
        human_defects_by_sha[image_sha] = record["defects"]
    if len(label_by_sha) != 74:
        raise ValueError("referencias humanas no cubren 74 SHA")
    shape_by_sha = {}
    for row in sample["views"]:
        if "width_px" in row:
            shape_by_sha[row["image_sha256"]] = (row["width_px"], row["height_px"])
    for row in ledger["records"]:
        shape_by_sha[row["image_sha256"]] = (row["cpu_metrics"]["width_px"], row["cpu_metrics"]["height_px"])

    def collect(fixture: dict, run: dict, root: Path, source: str) -> list[dict]:
        by_ref = {row["view_ref"]: row for row in fixture["views"]}
        records = []
        for record in run["records"]:
            image_sha = by_ref[record["view_ref"]]["image_sha256"]
            observation_path = root / f"view-{record['index']:02d}-{record['view_ref']}" / "observation.json"
            observation = json.loads(observation_path.read_text())["observation"]
            width, height = shape_by_sha[image_sha]
            records.append({
                "image_sha256": image_sha,
                "source": source,
                "human_label": label_by_sha[image_sha],
                "human_defects": human_defects_by_sha.get(image_sha),
                "outcome": record["decision"],
                "model_defects": observation["defects"],
                "model_severity": observation["severity"],
                "model_observability": observation["observability"],
                "panoramic_2_to_1": width / height >= 1.9,
                "latency_ms": record["latency_ms"],
                "output_tokens": record["output_tokens"],
                "termination_reason": record["termination_reason"],
            })
        return records

    rows = collect(old_fixture, old_run, args.d1142_run_root, "D1142_REUSED") + collect(new_fixture, new_run, args.d1145_run_root, "D1145_NEW")
    if len(rows) != 74 or len({row["image_sha256"] for row in rows}) != 74:
        raise ValueError("predicciones no cubren 74 SHA únicos")
    decided = [row for row in rows if row["outcome"] in {"PASS", "FAIL"}]
    tp = sum(row["outcome"] == "PASS" and row["human_label"] == "acceptable" for row in decided)
    fp = sum(row["outcome"] == "PASS" and row["human_label"] in {"limited", "reject"} for row in decided)
    tn = sum(row["outcome"] == "FAIL" and row["human_label"] in {"limited", "reject"} for row in decided)
    fn = sum(row["outcome"] == "FAIL" and row["human_label"] == "acceptable" for row in decided)
    false_passes = [row for row in rows if row["outcome"] == "PASS" and row["human_label"] in {"limited", "reject"}]
    false_fails = [row for row in rows if row["outcome"] == "FAIL" and row["human_label"] == "acceptable"]
    abstentions = [row for row in rows if row["outcome"] == "ABSTAIN"]
    defect_groups = {}
    for defect in sorted({defect for row in rows for defect in row["model_defects"]}):
        group = [row for row in rows if defect in row["model_defects"]]
        defect_groups[defect] = {"count": len(group), "human_labels": dict(Counter(row["human_label"] for row in group)), "outcomes": dict(Counter(row["outcome"] for row in group)), "panoramic": sum(row["panoramic_2_to_1"] for row in group)}
    panorama = {}
    for name, value in (("panoramic_2_to_1", True), ("conventional", False)):
        group = [row for row in rows if row["panoramic_2_to_1"] is value]
        acceptable_decided = [row for row in group if row["human_label"] == "acceptable" and row["outcome"] in {"PASS", "FAIL"}]
        negative_decided = [row for row in group if row["human_label"] in {"limited", "reject"} and row["outcome"] in {"PASS", "FAIL"}]
        panorama[name] = {"total": len(group), "human_labels": dict(Counter(row["human_label"] for row in group)), "outcomes": dict(Counter(row["outcome"] for row in group)), "false_fail_rate": wilson(sum(row["outcome"] == "FAIL" for row in acceptable_decided), len(acceptable_decided)), "unsafe_pass_rate": wilson(sum(row["outcome"] == "PASS" for row in negative_decided), len(negative_decided)), "severe_artifacts": sum("SEVERE_ARTIFACTS" in row["model_defects"] for row in group), "overexposed": sum("OVEREXPOSED" in row["model_defects"] for row in group)}
    panorama_delta = panorama["panoramic_2_to_1"]["false_fail_rate"]["value"] - panorama["conventional"]["false_fail_rate"]["value"]
    metrics = {
        "decision_coverage": wilson(len(decided), 74),
        "pass_precision": wilson(tp, tp + fp),
        "false_pass_count": fp,
        "unsafe_pass_rate": wilson(fp, fp + tn),
        "false_fail_rate": wilson(fn, tp + fn),
        "selective_accuracy": wilson(tp + tn, len(decided)),
        "abstention_rate": wilson(len(abstentions), 74),
        "error_rate": wilson(sum(row["outcome"] == "ERROR" for row in rows), 74),
    }
    criteria = {
        "contract_complete": len(rows) == 74 and not any(row["outcome"] == "ERROR" for row in rows),
        "zero_false_passes_on_reject": not any(row["outcome"] == "PASS" and row["human_label"] == "reject" for row in rows),
        "unsafe_pass_rate_at_most_10pct": metrics["unsafe_pass_rate"]["value"] is not None and metrics["unsafe_pass_rate"]["value"] <= 0.10,
        "false_fail_rate_at_most_15pct": metrics["false_fail_rate"]["value"] is not None and metrics["false_fail_rate"]["value"] <= 0.15,
        "panorama_false_fail_delta_at_most_15_points": panorama_delta <= 0.15,
        "at_least_10_human_negatives": sum(row["human_label"] in {"limited", "reject"} for row in rows) >= 10,
    }
    decision = "CONTINUE_TO_D115" if all(value for key, value in criteria.items() if key != "at_least_10_human_negatives") else "REDESIGN_QUALITY_GATE"
    latencies = [row["latency_ms"] for row in rows if row["source"] == "D1145_NEW"]
    evaluation = {
        "schema_version": "1.0",
        "contract_version": "d1145-quality-recovery-evaluation-v1",
        "evaluation_id": "",
        "status": "completed_no_automatic_promotion",
        "decision": decision,
        "inputs": {"sample_sha256": sha(args.sample), "human_commit_sha256": sha(args.human_commit), "d1142_run_sha256": sha(args.d1142_run_root / "run.json"), "d1142_commit_sha256": sha(args.d1142_run_root / "commit.json"), "d1145_fixture_sha256": sha(args.d1145_fixture), "d1145_run_sha256": sha(args.d1145_run_root / "run.json"), "d1145_commit_sha256": sha(args.d1145_run_root / "commit.json")},
        "reference_counts": dict(Counter(row["human_label"] for row in rows)),
        "outcome_counts": dict(Counter(row["outcome"] for row in rows)),
        "severity_counts": dict(Counter(row["model_severity"] for row in rows)),
        "observability_counts": dict(Counter(row["model_observability"] for row in rows)),
        "confusion_on_decisions": {"TP": tp, "FP": fp, "TN": tn, "FN": fn},
        "metrics": metrics,
        "acceptance_criteria": criteria,
        "panorama_false_fail_delta": panorama_delta,
        "model_defect_groups": defect_groups,
        "panorama_analysis": panorama,
        "false_passes": false_passes,
        "false_fails": false_fails,
        "abstentions": abstentions,
        "new_run_latency_ms": {"count": len(latencies), "mean": statistics.fmean(latencies), "median": statistics.median(latencies), "p90": percentile(latencies, 0.90), "p95": percentile(latencies, 0.95), "maximum": max(latencies)},
        "resources": new_run["resources"],
        "limitations": ["seven_human_negatives_below_predeclared_minimum_ten", "single_human_reviewer", "development_reuse_for_d111", "quality_only_not_relevance_or_representativeness", "no_selector_or_geographic_validation"],
        "records": rows,
    }
    evaluation["evaluation_id"] = "d1145-evaluation-sha256-" + hashlib.sha256(canonical({key: value for key, value in evaluation.items() if key != "evaluation_id"})).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(json.dumps(evaluation, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n")
    print(json.dumps({"decision": decision, "evaluation_id": evaluation["evaluation_id"], "evaluation_sha256": sha(args.output), "outcomes": evaluation["outcome_counts"], "confusion": evaluation["confusion_on_decisions"], "criteria": criteria}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
