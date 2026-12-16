#!/usr/bin/env python3
"""Lee recibos sintéticos sellados y comprueba la admisión textual sin inferencia."""

import argparse
import json
import os
from pathlib import Path
from statistics import median, quantiles
import sys
from time import perf_counter_ns

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import prepare_f53_selector_qualification as local
from src.tfg_phase0 import pgx_trajectory_scope as trajectory
from src.tfg_phase0 import qwen_cartographic_normalization as normalize

HISTORICAL = local.BASE / "qwen-constrained-e0-worker-verified-20261202"
CONTEXTUAL = local.BASE / "qwen-lexical-e0-final-20261202"
SCOPE_SEALS = {
    HISTORICAL: "cd1563d6193db8129bd33d755b263079ff461fe395b388b79382c1a2a1a76713",
    CONTEXTUAL: "02de0cbca4d4e3d8ca9347dec14425e3c69d3a1d49e2185cb815cecd0077e26f",
}
REPLAYS = (
    (HISTORICAL, "tower-wall", "9a89f9f2767c3cfc08d816baef719cc06cfce8ecad8d3b74e375160e63087028"),
    (HISTORICAL, "door-bench", "8aed670d2d76e4514ce91c24ac03b24de8e13004a4236fc26167381aaf287671"),
    (CONTEXTUAL, "square-seating-and-crossing", "1abb72528c65958ecec03b2fc190d97e7a5bd8c833acc951b86172c0ed582384"),
)


def verified(path, seal):
    item = local.binding(path)
    local.require(item["sha256"] == seal, f"Activo divergente: {path.name}")
    return item, local.read(path)


def replay(scope_dir, case_id, outcome_sha):
    scope_asset, scope = verified(scope_dir / "scope.json", SCOPE_SEALS[scope_dir])
    case = next(row for row in scope["cases"] if row["id"] == case_id)
    packet, data = verified(Path(case["packet"]["path"]), case["packet"]["sha256"])
    outcome, result = verified(scope_dir / case_id / "functional-outcome.json", outcome_sha)
    inp, raw = data["expected"]["input"], result["raw_output"]
    adjudication = normalize.assess(inp, raw)
    durations = []
    for _ in range(300):
        started = perf_counter_ns()
        normalize.assess(inp, raw)
        durations.append((perf_counter_ns() - started) / 1e6)
    return {"case": case_id, "scope": scope_asset, "packet": packet, "historical_outcome": outcome,
            "historical_semantic_decision": result["semantic"]["decision"], "offline_adjudication": adjudication,
            "ct2l_text_used": None, "ct2l_projection_unexecuted": adjudication["admitted_units"],
            "cpu_ms": {"runs": len(durations), "median": median(durations), "p95": quantiles(durations, n=20)[18]}}


def psi_readback():
    operation = CONTEXTUAL / "garden-water-and-road"
    path = operation / "dq56-control/monitor.jsonl"
    asset = local.binding(path)
    local.require(asset["sha256"] == "c1651ddf2158a1ad36e544dae872665146dd2339c5b7a7ec11df658daeb78ae1",
                  "Telemetría histórica divergente")
    samples = [json.loads(line) for line in path.read_bytes().splitlines()]
    previous, stop = samples[-2:]
    delta_ns = stop["monotonic_ns"] - previous["monotonic_ns"]
    previous_warning = next(row for row in reversed(samples[:-1]) if row["memory_guard"] == "WARNING")
    terminal = local.read(operation / "functional-outcome.json")
    local.require(terminal["computational"]["status"] == "STOPPED_MEMORY" and terminal["raw_output"] is None
                  and stop["memory_guard_reason"] == "host_psi_stall_above_isolated_limit", "Veto histórico divergente")
    phase = local.read(operation / "execution/phases/12-first_token.json")
    return {"monitor": asset, "outcome": local.binding(operation / "functional-outcome.json"),
            "seconds_after_first_token": (stop["monotonic_ns"] - phase["monotonic_ns"]) / 1e9,
            "observed_interval_seconds": delta_ns / 1e9, "effective_isolated_limit_us": min(2000, delta_ns // 500_000),
            "previous_warning_host_psi_us": previous_warning["memory_deltas"]["host_psi_us"],
            "stop_deltas": stop["memory_deltas"], "blocking_vmstat_deltas": stop["blocking_vmstat_deltas"],
            "host_avg10": stop["memory_psi_avg10"], "available_bytes": stop["host_available_bytes"],
            "cgroup_current_bytes": stop["cgroup_memory_current"], "origin_attributed": False,
            "computational_decision": "STOPPED_MEMORY", "semantic_decision": "NOT_EVALUATED"}


def ordinary_candidate():
    pending_asset, previous = verified(CONTEXTUAL / "dialoguevpr-compatibility-effective-preview.json",
                                       "47249477c683fef4246a098076d2ab88623ecbceb2a67f55ca238e4f7f7c2bb8")
    e0_asset, e0 = verified(CONTEXTUAL / "dialoguevpr-e0-458/scope.json",
                            "e61d1f9cee86da6e32544fa4ae1ae6feb966c6cc3c924bedb1bae79789bc43a9")
    packet, data = verified(Path(e0["packet"]["path"]), e0["packet"]["sha256"])
    inp = data["expected"]["input"]
    plausible = json.dumps([{"turn": 0, "units": [{"text": text, "replaces": []} for text in (
        "I am in a paved area.", "In front of me there is a stone cross on a pedestal.",
    )]}])
    probe = normalize.assess(inp, plausible)
    plan = previous["coordinator_plan"]
    plan.update(contract=trajectory.ORDINARY_CONDITIONAL_CONTRACT, status="OFFLINE_BLOCKED_MATERIALIZERS_AND_E0_COVERAGE",
                fixed_inputs={"native_scope": e0_asset["sha256"], "e0_native_plan": e0["native_plan_sha256"],
                              "e0_input": data["expected"]["input_sha256"],
                              "normalization_policy": local.checksum(Path(normalize.__file__))})
    plan["stage_order"][0]["requires"] = trajectory.CONDITIONAL_E0_PARENTS
    trajectory.validate_budget(plan)
    return {"predecessor": pending_asset, "original_proposal_sha256": previous["proposal_sha256"],
            "e0_scope": e0_asset, "e0_packet": packet, "e0_reference_input_tokens": e0["budget"]["input_tokens"],
            "verified_view_inventory_count": previous["local_views"], "coordinator": plan,
            "e0_coverage_probe": probe, "e0_coverage_probe_origin": "offline_validation_fixture_not_model",
            "launch_authority": False, "authorization": None,
            "pending": ["determine_e0_admission_with_coverage_or_authorized_literal_review",
                        "wire_native_materializers_and_terminal_verifiers_for_ordinary_session",
                        "wire_flexible_runtime_grammar_and_shared_e0_to_e3_admission",
                        "verify_effective_custody_and_seal_executable_scope"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    result = {"contract": "atlas-qwen-cartographic-normalization-offline/v1", "model_calls": 0, "downloads": 0,
              "historical_cases": [replay(*case) for case in REPLAYS], "memoryguard": psi_readback(),
              "conditional_trajectory": ordinary_candidate(), "normalization": local.binding(Path(normalize.__file__))}
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2, sort_keys=True)
        file.write("\n")
    print(local.checksum(args.output))
