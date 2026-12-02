from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_IDS = [f"NDEV-SYN-{index:03d}" for index in range(1, 7)]
GT_KEYS = {"gt", "latitude", "longitude", "easting_m", "northing_m", "correct_candidate_id", "distance_to_gt_m", "metrics"}


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def walk_keys(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set(value) | set().union(*(walk_keys(item) for item in value.values()), set())
    if isinstance(value, list):
        return set().union(*(walk_keys(item) for item in value), set())
    return set()


def pairwise_distance_m(left: dict[str, Any], right: dict[str, Any]) -> float:
    a = left["gt"]["epsg25830"]
    b = right["gt"]["epsg25830"]
    return math.hypot(a["easting_m"] - b["easting_m"], a["northing_m"] - b["northing_m"])


def validate(root: Path) -> dict[str, Any]:
    protocol = load(root / "config/ndev_syn_v1_generation_protocol.json")
    inference = load(root / "config/ndev_syn_v1_inference.pending.json")
    evaluation = load(root / "config/ndev_syn_v1_evaluation.private.pending.json")
    ct2l = load(root / "config/ndev_syn_v1_ct2l_authorization.request.json")
    v9b = load(root / "config/ndev_syn_v1_v9b_pilot.request.json")

    query_ids = [row["query_id"] for row in inference["queries"]]
    evaluation_ids = [row["query_id"] for row in evaluation["locations"]]
    assert protocol["target_query_ids"] == EXPECTED_IDS
    assert query_ids == EXPECTED_IDS == evaluation_ids
    assert protocol["scientific_classification"] == "synthetic_development"
    assert not inference["ground_truth_included"]
    assert not (walk_keys(inference) & GT_KEYS), sorted(walk_keys(inference) & GT_KEYS)
    assert all(row["description_es"] is None and row["ranking"] is None for row in inference["queries"])

    locations = evaluation["locations"]
    assert len({row["location_id"] for row in locations}) == 6
    assert len({row["supporting_evidence"]["image_id"] for row in locations}) == 6
    assert len({row["supporting_evidence"]["sequence_id"] for row in locations}) == 6
    assert len({row["catalog_context"]["containing_candidate_id"] for row in locations}) == 6
    for row in locations:
        evidence = row["supporting_evidence"]
        assert evidence["license"] == "CC-BY-SA-4.0"
        assert len(evidence["sha256"]) == 64
        assert evidence["d111"]["final_decision"] == "accept"
        assert evidence["d111"]["relevance"] == "relevant_stable_environment"
        assert evidence["d111"]["representativeness"] == "representative"
        assert row["gt"]["uncertainty"]["reported_accuracy_m"] is None
    distances = [pairwise_distance_m(left, right) for index, left in enumerate(locations) for right in locations[index + 1 :]]
    assert min(distances) >= protocol["predefined_acceptance_criteria"]["minimum_pairwise_observer_distance_m"]

    assert ct2l["approved"] is False and ct2l["gpu_authorized"] is False
    assert ct2l["effective_authorized_budget"] == {"model_loads": 0, "ct2l_calls": 0}
    assert v9b["approved"] is False and v9b["gpu_authorized"] is False
    assert v9b["effective_authorized_budget"] == {"model_loads": 0, "inferences": 0}
    assert protocol["freeze_gate"]["ct2l_permitted"] is False

    return {
        "status": "NDEV_SYN_V1_PREFREEZE_VALID_BLOCKED_DESCRIPTIONS",
        "dataset_id": "NDEV-SYN-V1",
        "selected_locations": 6,
        "frozen_queries": 0,
        "minimum_pairwise_observer_distance_m": round(min(distances), 6),
        "inference_has_gt_fields": False,
        "ct2l_effective_calls": 0,
        "v9b_effective_inferences": 0,
        "artifact_sha256": {
            name: digest(root / path)
            for name, path in {
                "protocol": "config/ndev_syn_v1_generation_protocol.json",
                "inference": "config/ndev_syn_v1_inference.pending.json",
                "evaluation": "config/ndev_syn_v1_evaluation.private.pending.json",
                "ct2l_request": "config/ndev_syn_v1_ct2l_authorization.request.json",
                "v9b_request": "config/ndev_syn_v1_v9b_pilot.request.json",
                "comparison_plan": "config/ndev_syn_v1_comparison_and_evaluation_plan.json",
            }.items()
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = validate(args.root.resolve())
    encoded = json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
