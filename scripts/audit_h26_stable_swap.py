#!/usr/bin/env python3
"""Auditoría de memoria de solo lectura limitada a agregados y operaciones Atlas."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import fcntl
import http.client
import json
from math import isfinite
import os
from pathlib import Path
import re
import stat
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.run_dialogue_v3_visual_worker_smoke import (
    MAXIMUM_PSI_AVG10, MAXIMUM_RAM_DROP_BYTES, MINIMUM_RAM_BYTES,
    evaluate_memory_gate, memory_pressure, vmstat_counters,
)
from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy
from scripts.run_qwen3_vl_8b_memory_smoke import atomic_write_json, system_memory
from src.tfg_phase0.pgx_container_inventory import DockerInventory
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, valid_session, valid_sha

LEASE = ROOT / ".runtime" / "stagelease"
CGROUPS = Path("/sys/fs/cgroup")
EXTRA = ("pgscan_kswapd", "pgsteal_kswapd")
BLOCKING_VMSTAT = ("pswpin", "pswpout", "pgscan_direct", "pgsteal_direct", "oom_kill")
DIAGNOSTIC_VMSTAT = ("pgmajfault",)


def check_lease_root(lease):
    info = lease.lstat()
    if (lease.resolve() != lease or not stat.S_ISDIR(info.st_mode)
            or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700):
        raise ValueError("StageLease no verificable")


def owned_cgroups(operations, lease, cgroups):
    """Resuelve únicamente los recibos de operación nombrados por el operador."""
    check_lease_root(lease)
    user_slice = Path(f"/user.slice/user-{os.getuid()}.slice")
    paths = {}
    for operation in operations:
        if not valid_sha(operation):
            raise ValueError("Huella de operación Atlas inválida")
        claim = decode(bounded_file(lease / f"{operation}.claim.json", os.getuid(), limit=4096))
        execution = decode(bounded_file(lease / f"{operation}.execution.json", os.getuid(), limit=4096))
        operation_id = claim["operation_id"]
        invocation_id = execution["execution_id"]
        group = Path(execution["cgroup_path"])
        if (claim["contract_version"] != "atlas-dq-exclusive-stage-lease-v1"
                or claim["operation_sha256"] != operation or claim["lease_id"] != execution["lease_id"]
                or not valid_session(operation_id) or not isinstance(invocation_id, str)
                or not re.fullmatch(r"[a-f0-9]{32}", invocation_id)
                or not group.is_relative_to(user_slice) or ".." in group.parts
                or group.name != f"atlas-dq56-{operation_id}.service"):
            raise ValueError("El cgroup solicitado no corresponde a una operación propia")
        absolute = cgroups / group.relative_to("/")
        if absolute.resolve() != absolute:
            raise ValueError("El cgroup solicitado tiene una ruta divergente")
        paths[operation] = absolute
    return paths


def populated(group):
    try:
        fields = dict(line.split() for line in (group / "cgroup.events").read_text().splitlines())
    except FileNotFoundError:
        if group.exists():
            raise
        return False
    if fields["populated"] not in {"0", "1"}:
        raise ValueError("Estado del cgroup Atlas no verificable")
    return fields["populated"] == "1"


def observe_pipeline(lease, cgroups):
    proof = {"lease_free": False, "registered_cgroups": {},
             "atlas_unleased_containers_clear": None, "verified": False}
    try:
        check_lease_root(lease)
        fd = os.open(lease / "lease.lock", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
        with os.fdopen(fd, "rb") as lock:
            info = os.fstat(lock.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o600:
                raise ValueError("Identidad del bloqueo StageLease divergente")
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            proof["lease_free"] = not os.path.lexists(lease / "owner.json")
            proof["registered_cgroups"] = {key: populated(path) for key, path in cgroups.items()}
        proof["atlas_unleased_containers_clear"] = DockerInventory().pipeline_absent()
        proof["verified"] = True
    except (OSError, KeyError, ValueError, http.client.HTTPException) as error:
        proof["error"] = str(error)
    return proof


def compute_clear(row):
    if "compute_context_count" in row:
        value = row["compute_context_count"]
        return type(value) is int and value == 0
    return isinstance(row.get("compute_processes"), list) and not row["compute_processes"]


def container_clear(row):
    if proof := row.get("pipeline"):
        if "atlas_unleased_containers_clear" in proof:
            return proof["atlas_unleased_containers_clear"] is True
    return row.get("ollama_status") == "no_model_resident"


def pipeline_clear(proof):
    if not proof.get("verified") or not proof.get("lease_free"):
        return False
    if "registered_cgroups" in proof:
        return not any(proof["registered_cgroups"].values())
    return (not proof["running_pipeline_containers"] and not proof["worker_pids"]
            and all(worker["populated"] == 0 for worker in proof["workers"].values()))


def evaluate_extended_window(rows):
    required = BLOCKING_VMSTAT + DIAGNOSTIC_VMSTAT
    reasons = []
    if len(rows) != 31:
        reasons.append("extended_sample_count_invalid")
    if not rows:
        return {"status": "MEMORY_WINDOW_UNSTABLE", "passed": False, "blocking_reasons": reasons, "sample_count": 0}
    if any(not set(required) <= row["vmstat"].keys() or not set(EXTRA) <= row["extra_vmstat"].keys() for row in rows):
        reasons.append("memory_metrics_missing")
    first, last = rows[0], rows[-1]
    deltas = {key: last["vmstat"].get(key, 0) - first["vmstat"].get(key, 0) for key in required}
    extra_deltas = {key: last["extra_vmstat"].get(key, 0) - first["extra_vmstat"].get(key, 0) for key in EXTRA}
    if any(deltas[key] != 0 for key in BLOCKING_VMSTAT):
        reasons.append("mandatory_counter_activity")
    if any(extra_deltas.values()):
        reasons.append("kswapd_reclaim_activity")
    psi_verified = all(row["memory_pressure"].get("status") == "VERIFIED" for row in rows)
    psi_max = {kind: max((row["memory_pressure"].get(kind) or {}).get("avg10", float("inf")) for row in rows)
               for kind in ("some", "full")}
    if not psi_verified or any(value >= MAXIMUM_PSI_AVG10 for value in psi_max.values()):
        reasons.append("memory_pressure_not_safe_or_unverified")
    ram = [row["system"]["ram_available_bytes"] for row in rows]
    if min(ram) < MINIMUM_RAM_BYTES or max(ram) - min(ram) > MAXIMUM_RAM_DROP_BYTES:
        reasons.append("ram_stability_failed")
    gpu_safe = all(map(compute_clear, rows))
    scoped = "compute_context_count" in first
    if not gpu_safe:
        reasons.append("compute_contexts_present_or_unverified" if scoped else "foreign_compute_process_present")
    if any("pipeline" in row for row in rows) and not all(pipeline_clear(row.get("pipeline", {})) for row in rows):
        reasons.append("stagelease_or_residual_worker_not_clear")
    containers_safe = all(map(container_clear, rows))
    if not containers_safe:
        reasons.append("atlas_container_veto_or_unverified" if scoped else "ollama_status_not_safe_or_unverified")
    return {
        "status": "MEMORY_WINDOW_STABLE" if not reasons else "MEMORY_WINDOW_UNSTABLE",
        "passed": not reasons, "blocking_reasons": reasons, "sample_count": len(rows),
        "expected_sample_count": 31, "interval_seconds": 2, "nominal_duration_seconds": 60,
        "mandatory_deltas": {key: deltas[key] for key in BLOCKING_VMSTAT},
        "diagnostic_major_fault_delta": deltas["pgmajfault"], "kswapd_deltas": extra_deltas,
        "active_counters": sorted(key for key, value in {**deltas, **extra_deltas}.items() if value != 0),
        "psi_avg10_max": {key: value if value != float("inf") else None for key, value in psi_max.items()},
        "ram_available_min_bytes": min(ram), "ram_available_max_bytes": max(ram),
        "ram_span_bytes": max(ram) - min(ram), "gpu_safe_all_samples": gpu_safe,
        ("atlas_containers_clear_all_samples" if scoped else "ollama_safe_all_samples"): containers_safe,
        "swap_occupancy_is_not_automatic_failure": True,
    }


def first_five_gate(rows, extended):
    samples = [{**row, "compute_processes": [] if compute_clear(row) else ["aggregate_context"]}
               for row in rows[:5]]
    result = evaluate_memory_gate(policy="stable-swap-v2" if extended else "stable-swap",
                                  host_compute_process_count=rows[0]["compute_context_count"],
                                  host_ollama_status="no_model_resident" if all(map(container_clear, samples)) else "NOT_VERIFIED",
                                  samples=samples)
    reasons = result["blocking_reasons"]
    if "foreign_compute_process_present" in reasons:
        reasons[reasons.index("foreign_compute_process_present")] = "compute_contexts_present_or_unverified"
    if "ollama_status_not_safe_or_unverified" in reasons:
        reasons[reasons.index("ollama_status_not_safe_or_unverified")] = "atlas_container_veto_or_unverified"
    if not all(pipeline_clear(row["pipeline"]) for row in samples):
        reasons.append("stagelease_or_residual_worker_not_clear")
        result["passed"] = False
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=10)
    parser.add_argument("--interval-seconds", type=float, default=2)
    parser.add_argument("--extended-60s", action="store_true")
    parser.add_argument("--own-operation", action="append", default=[], metavar="SHA256")
    args = parser.parse_args()
    if args.samples < 1 or not isfinite(args.interval_seconds) or args.interval_seconds < 0:
        parser.error("Se requiere una ventana con muestras y un intervalo válido")
    if args.extended_60s and (args.samples != 31 or args.interval_seconds != 2):
        parser.error("La ventana extendida exige 31 muestras cada 2 segundos")
    if args.output.exists() or args.output.is_symlink():
        parser.error("El recibo debe escribirse en una ruta nueva")
    os.umask(0o077)
    groups = owned_cgroups(args.own_operation, LEASE, CGROUPS)
    rows = []
    start = time.monotonic()
    with ComputeOccupancy() as occupancy:
        for index in range(args.samples):
            time.sleep(max(0, start + index * args.interval_seconds - time.monotonic()))
            rows.append({
                "index": index + 1, "elapsed_seconds": time.monotonic() - start,
                "recorded_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "system": system_memory(), "memory_pressure": memory_pressure(), "vmstat": vmstat_counters(),
                "extra_vmstat": {key: int(value) for key, value in
                                 (line.split() for line in Path("/proc/vmstat").read_text().splitlines()) if key in EXTRA},
                "compute_context_count": occupancy.count(), "pipeline": observe_pipeline(LEASE, groups),
            })
    first, last = rows[0], rows[-1]
    deltas = {key: last["vmstat"][key] - value for key, value in first["vmstat"].items()}
    extra_deltas = {key: last["extra_vmstat"][key] - value for key, value in first["extra_vmstat"].items()}
    extended = evaluate_extended_window(rows) if args.extended_60s else None
    status = extended["status"] if extended else "READ_ONLY_AUDIT_COMPLETE"
    document = {
        "schema_version": "2.0", "contract_version": "atlas-scoped-memory-window-v2", "status": status,
        "samples": rows, "interval_seconds": args.interval_seconds,
        "observed_span_seconds": last["elapsed_seconds"] - first["elapsed_seconds"],
        "full_window_deltas": deltas, "full_window_extra_deltas": extra_deltas,
        "stable_swap_first_five_gate": first_five_gate(rows, args.extended_60s) if len(rows) >= 5 else None,
        "extended_evaluation": extended,
        "swap_occupancy": {key: last["system"][key] for key in ("swap_total_bytes", "swap_free_bytes", "swap_used_bytes")},
        "oom_events": {"vmstat_delta": deltas.get("oom_kill")},
        "interpretation": {
            "swap_occupancy_is_not_itself_gate_failure": True,
            "direct_reclaim_is_gate_failure": bool(deltas.get("pgscan_direct") or deltas.get("pgsteal_direct")),
            "swap_io_is_gate_failure": bool(deltas.get("pswpin") or deltas.get("pswpout")),
            "major_fault_is_gate_failure": not args.extended_60s and bool(deltas.get("pgmajfault")),
            "oom_is_gate_failure": bool(deltas.get("oom_kill")),
            "kswapd_activity_is_extended_window_failure": bool(args.extended_60s and any(extra_deltas.values())),
        },
        "host_modified": False, "models_executed": False, "cuda_initialized": False,
        "authorizations_created": False, "attempt_002_prepared": False, "h38_h61_opened": False,
    }
    atomic_write_json(args.output, document)
    print(json.dumps({"status": status, "deltas": deltas, "extra_deltas": extra_deltas, "output": str(args.output)},
                     sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
