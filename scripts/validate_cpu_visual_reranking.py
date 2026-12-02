#!/usr/bin/env python3
"""Audita la campaña CPU y aplica la política de referencia a la fixture Top-50."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.tfg_phase0.visual_reranking import aggregate_candidate_evidence, parse_verdict_only, verdict_only_prompt
from src.tfg_phase0.symmetric_visual_reranking import apply_symmetric_reranking, freeze_symmetric_policy, restore_baseline
from src.tfg_phase0.f5_geographic_extraction import canonical_bytes


def read(path):
    return json.loads(path.read_bytes())


def digest(value):
    return sha256(canonical_bytes(value)).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("campaign", "stage-lease", "output"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    args = parser.parse_args()
    path = args.campaign / "campaign-plan.json"
    declaration = read(path)
    root = args.campaign / "cpu"
    pending = read(root / "pending.json")
    operation = pending["expected"]
    operation_sha256 = digest(operation)
    release_path = args.stage_lease / f"{operation_sha256}.release.json"
    terminal = read(root / "inbox" / "terminals" / f"{operation['operation_id']}.json")
    release = read(release_path)
    seals = operation["comparison_seals"]
    quality_terminal_path, = (Path(name) for name in seals if "/inbox/terminals/" in name)
    gate = read(quality_terminal_path)["result"]["record"]
    if (declaration["contract_version"] != "independent-vlm-cpu-campaign/v1"
            or declaration["devices"] != ["cpu"] or pending["plan"]["operation_sha256"] != operation_sha256
            or seals.get(str(path.resolve())) != sha256(path.read_bytes()).hexdigest()
            or any(sha256(Path(name).read_bytes()).hexdigest() != expected for name, expected in seals.items())
            or release["terminal_sha256"] != digest(terminal) or release["cgroup_state"] != "removed"
            or release["lease"]["operation_sha256"] != operation_sha256
            or gate["quality_decision"] != "ACCEPT" or gate["reason_codes"] != ["USABLE_SCENE"]
            or gate["quality_status"] != "valid" or gate["image_sha256"] != declaration["image_sha256"]):
        raise ValueError("Operación, gate o postflight divergentes")

    report = {"operation_sha256": operation_sha256, "status": terminal["status"], "scope": declaration["scope"],
              "release_sha256": sha256(release_path.read_bytes()).hexdigest(), "gate": gate,
              "ranking_kind": "synthetic_scoring_fixture", "ground_truth_used": False}
    if terminal["status"] == "SUCCEEDED":
        outcome = terminal["result"]
        profile = outcome["resources"]["execution_profile"]
        if (profile["device"], profile["dtype"], profile["attention"]) != ("cpu", "bfloat16", "sdpa"):
            raise ValueError("Perfil de inferencia divergente")
        fixture = read(root / "inputs" / "fixture.json")
        association, = fixture["associations"]
        claims = fixture["claims"]["claims"]
        tasks = {row["claim_id"]: row for row in declaration["tasks"]}
        records = outcome["records"]
        if (len(records) != 2 or {row["claim_id"] for row in records} != tasks.keys()
                or any(row["status"] != "valid" or parse_verdict_only(row["raw_output"]) != row["verdict"]
                       or row["image_sha256"] != gate["image_sha256"] or row["candidate_id"] != association["candidate_id"]
                       for row in records)
                or any(sha256(verdict_only_prompt(claim).encode()).hexdigest() != tasks[claim["claim_id"]]["prompt_sha256"]
                       for claim in claims)):
            raise ValueError("Veredictos o claims ajenos al plan")
        photo_rank = declaration["rank_fixture"]["image_candidate_rank"]
        baseline = [{"candidate_id": association["candidate_id"] if rank == photo_rank else f"fixture-{rank:02d}",
                     "rank": rank, "cosine_similarity": 1 - (rank - 1) * .002} for rank in range(1, 51)]
        ids = [row["candidate_id"] for row in baseline]
        aggregate = aggregate_candidate_evidence(claims, [association], records, candidate_ids=ids)
        policy = freeze_symmetric_policy(positive_weight=.1)
        if declaration["rank_fixture"] != {"size": 50, "scoring": "original_beta_0.1", "beta": .1, "lambda_": 0,
                                           "image_candidate_rank": photo_rank,
                                           "cosine_formula": "1 - (rank - 1) * 0.002"}:
            raise ValueError("Política visual predeclarada divergente")
        ranked = apply_symmetric_reranking(baseline, aggregate, policy)
        neutral = apply_symmetric_reranking(baseline, {"candidates": []}, policy)
        if (restore_baseline(ranked) != baseline or neutral["full_experimental_order"] != ids
                or any(row["visual_modifier"] != 0 for row in ranked["candidate_decisions"]
                       if row["candidate_id"] != association["candidate_id"])):
            raise ValueError("El reranking alteró el baseline, el fallback o la neutralidad")
        covered, = [row for row in ranked["candidate_decisions"] if row["candidate_id"] == association["candidate_id"]]
        report.update(records=records, resources=outcome["resources"], aggregate=aggregate, ranking=ranked,
                      missing_photographs_neutral=True, exact_no_evidence_fallback=True,
                      tested_candidate={"id": covered["candidate_id"], "original_rank": covered["baseline_rank"],
                                        "final_rank": covered["final_rank"], "visual_modifier": covered["visual_modifier"]})
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
