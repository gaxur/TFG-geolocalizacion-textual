#!/usr/bin/env python3
"""Compare archived per-sample DQ56 verdicts without opening live probes."""

from importlib import import_module
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
memory_guard_candidate = import_module("fases.04_integracion_ia.Infraestructura.memory_guard_candidate")
RecoveryPolicy = memory_guard_candidate.RecoveryPolicy
RecoveredMicroPSIGuard = memory_guard_candidate.RecoveredMicroPSIGuard
VERSION = memory_guard_candidate.VERSION

FIELDS = ("memory_guard", "memory_guard_reason")
VMSTAT_KEYS = ("pswpin", "pswpout", "oom_kill", "pgscan_direct", "pgsteal_direct", "pgmajfault")


def delta(current, previous, keys):
    if previous is None:
        return None
    return {key: current[key] - previous[key] for key in keys if key in current and key in previous}


def psi(point):
    return {key: row["total_us"] for key, row in point.items()}


def phases_at(directory, key):
    rows = [json.loads(path.read_bytes()) for path in directory.glob("*.json")]
    if any(row["operation_sha256"] != key for row in rows):
        raise ValueError("Identidad de fase divergente")
    return sorted(rows, key=lambda row: row["monotonic_ns"])


def observed_verdict(guard, row, exited):
    if "memory_telemetry_error" in row:
        return dict(memory_guard="STOP", memory_guard_reason="memory_telemetry_unavailable")
    return guard.observe(row, exited=exited)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", type=Path)
    parser.add_argument("output", type=Path)
    opts = parser.parse_args()
    from research import dq_pilot56_host as host

    config = json.loads((ROOT / "config/memory_guard_candidate_v1.json").read_bytes())
    version_hash = sha256(Path(host.__file__).read_bytes()).hexdigest()
    if config["enabled"] is not False or version_hash != config["reference_dq56_host_sha256"]:
        parser.error("Referencia o configuración offline divergente")
    source = (opts.operation / "dq56-control/monitor.jsonl").read_bytes()
    archived = [json.loads(line) for line in source.splitlines()]
    key = archived[0]["operation_sha256"]
    phases = phases_at(opts.operation / "execution/phases", key)
    ref = host.MemoryGuard(allow_warning=True)
    candidate = RecoveredMicroPSIGuard(
        host.MemoryGuard(allow_warning=True), RecoveryPolicy(config["recovery_seconds"]),
        confirmation_ns=host.CONFIRMATION_NS, micro_budget_us=host.LEGACY_ISOLATED_PSI_US,
        ns_per_us=host.ISOLATED_PSI_NS_PER_US,
    )
    results = []
    for index, row in enumerate(archived):
        if row["operation_sha256"] != key or row["memory_monitor_version"] not in {
            host.MEMORY_MONITOR, host.MEMORY_MONITOR + "-close-v1",
        }:
            parser.error("Operación o monitor ajenos a la referencia DQ56")
        now = row["monotonic_ns"]
        phase = next((p for p in reversed(phases) if p["monotonic_ns"] <= now), {})
        stat = phase.get("resources", {})
        group = row.get("cgroup_memory") or {}
        before = archived[index - 1] if index else None
        before_group = (before.get("cgroup_memory") or {}) if before else {}
        mask = row.get("cgroup_exit_confirmed_after_sampling", False)
        exited = mask or (index == len(archived) - 1 and not group and row["memory_guard"] == "OK")
        original = {k: row[k] for k in FIELDS}
        reference = observed_verdict(ref, row, exited)
        if original != {k: reference[k] for k in FIELDS}:
            parser.error("Replay de referencia divergente")
        proposal = observed_verdict(candidate, row, exited)
        results.append({
            "monotonic_ns": now, "phase": phase.get("phase"), "phase_monotonic_ns": phase.get("monotonic_ns"),
            "operational": original, "candidate": {k: proposal[k] for k in FIELDS},
            "candidate_state": proposal.get("candidate_state", "CRÍTICO"),
            "last_worker_rss": stat.get("status", {}).get("VmRSS"),
            "last_worker_pss": stat.get("smaps_rollup", {}).get("Pss"),
            "host_available_bytes": row.get("host_available_bytes"),
            "cgroup_current_bytes": row.get("cgroup_memory_current"),
            "host_pressure": row.get("host_memory_pressure"), "cgroup_pressure": group.get("pressure"),
            "host_psi_delta_us": delta(psi(row.get("host_memory_pressure", {})),
                                      psi(before.get("host_memory_pressure", {})) if before else None, ("some", "full")),
            "local_psi_delta_us": delta(psi(group.get("pressure", {})),
                                       psi(before_group["pressure"]) if before_group else None, ("some", "full")),
            "host_vmstat_interval_deltas": delta(row.get("vmstat", {}), before.get("vmstat", {}) if before else None,
                                                VMSTAT_KEYS),
            "local_direct_interval_deltas": delta(group.get("stat", {}),
                                                  before_group.get("stat") if before_group else None, host.DIRECT),
            "local_events": group.get("events"), "host_swap_occupied_bytes": row.get("swap_used_bytes"),
            "last_phase_local_swap_bytes": stat.get("cgroup", {}).get("memory.swap.current"),
        })
    proof_path = opts.operation / "execution/worker-cuda.json"
    proof = json.loads(proof_path.read_bytes()) if proof_path.is_file() else {}
    output = {
        "contract": "atlas-dq56-shadow-functional-replay/v1", "operation_sha256": key,
        "monitor_sha256": sha256(source).hexdigest(), "reference_sha256": version_hash,
        "candidate_version": VERSION, "candidate_operational": False, "sample_count": len(results),
        "counts": {name: dict(Counter(r[name]["memory_guard"] for r in results))
                   for name in ("operational", "candidate")},
        "differences": [r["monotonic_ns"] for r in results if r["operational"] != r["candidate"]],
        "cuda_allocator_peak_allocated_bytes": proof.get("cuda_peak_allocated"),
        "cuda_allocator_peak_reserved_bytes": proof.get("cuda_peak_reserved"),
        "cuda_weight_allocator_delta_bytes": next((p["cuda_weight_allocator_delta"] for p in phases
                                                   if "cuda_weight_allocator_delta" in p), None),
        "decisive_phase_elapsed_s": ((results[-1]["monotonic_ns"] - results[-1]["phase_monotonic_ns"]) / 1e9
                                     if results[-1]["phase_monotonic_ns"] else None),
        "samples": results,
    }
    with opts.output.open("x", encoding="utf-8") as file:
        json.dump(output, file, ensure_ascii=False, indent=2, sort_keys=True)
        file.write("\n")
    print(json.dumps({key: value for key, value in output.items() if key != "samples"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
