#!/usr/bin/env python3
"""One new ordinary trajectory with a recorded idle window before its E0."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import os
from pathlib import Path
from statistics import median
import sys
from time import monotonic, monotonic_ns, sleep


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import run_dialoguevpr_cuda_recovered as recovered
from scripts.dq56_ordinary_driver_probe import write_once
from scripts.prepare_ordinary_dq56_candidates import binding
from scripts.run_ordinary_dialoguevpr import bound
from src.tfg_phase0 import dialogue_fidelity_equivalence as fidelity
from src.tfg_phase0 import dialogue_observer_surface_aliases as surface
from src.tfg_phase0.dq56_ordinary_gate import require
from src.tfg_phase0.pgx_supervisor_dispatch import decode


WINDOW = {"samples": 31, "interval_seconds": 2, "maximum_seconds": 63}


def seal(path, failed):
    scope = recovered.verify(path, binding(path)["sha256"])
    terminal = decode(failed.read_bytes())
    require(terminal["terminal"]["status"] == "STOPPED_MEMORY"
            and terminal["postflight"]["resource_release_verified"], "Bloqueo previo sin liberar")
    scope["stable_memory_start"] = {**WINDOW, "previous_failure": binding(failed)}
    scope["code"].extend(binding(asset) for asset in (Path(__file__).resolve(), Path(surface.__file__).resolve()))
    next_path = path.with_name("scope-quiet.json")
    write_once(next_path, scope)
    fingerprint = binding(next_path)["sha256"]
    recovered.verify(next_path, fingerprint)
    print(fingerprint, flush=True)


def sample_window(occupancy, host, lease, end, destination, fingerprint):
    rows = []
    reason = None
    with lease._guard(reject_busy=True):
        require(not lease.owner.exists(), "StageLease ocupado antes de la ventana pasiva")
        start = monotonic()
        for index in range(WINDOW["samples"]):
            sleep(max(0, start + index * WINDOW["interval_seconds"] - monotonic()))
            observation = dict(host.ProcSampleProvider().sample(target_pid=None, stage=None))
            pressure = host._pressure(Path("/proc/pressure/memory"))
            row = {"monotonic_ns": monotonic_ns(), "compute_contexts": occupancy.count(), "pressure": pressure,
                   "available_bytes": observation["host_available_bytes"], "swap_used_bytes": observation["swap_used_bytes"],
                   "vmstat": {key: observation["vmstat"][key] for key in host.COUNTERS}}
            rows.append(row)
            baseline = rows[0]
            if datetime.now(timezone.utc) >= end or monotonic() - start > WINDOW["maximum_seconds"]:
                reason = "window_expired"
            elif row["compute_contexts"] or lease.owner.exists():
                reason = "gpu_occupied"
            elif min(sample["available_bytes"] for sample in rows) < host.POLICY.minimum_host_available_bytes:
                reason = "host_available_below_threshold"
            elif (max(sample["available_bytes"] for sample in rows) - min(sample["available_bytes"] for sample in rows)
                  > host.POLICY.maximum_available_spread_bytes):
                reason = "host_memory_unstable"
            elif any(value["avg10"] >= host.POLICY.maximum_psi_avg10 for value in pressure.values()):
                reason = "host_psi_high"
            elif row["vmstat"] != baseline["vmstat"] or row["swap_used_bytes"] != baseline["swap_used_bytes"]:
                reason = "global_reclaim_swap_or_oom_activity"
            elif any(pressure[name]["total_us"] != baseline["pressure"][name]["total_us"] for name in pressure):
                reason = "global_psi_activity"
            if reason:
                break
    result = {"verdict": "pass_clean" if reason is None else "blocked", "reason": reason, "scope_sha256": fingerprint,
              "wall_seconds": monotonic() - start, "available_median_bytes": median(row["available_bytes"] for row in rows),
              "samples": rows}
    write_once(destination, result)
    return result


def execute(path, fingerprint, instruction, check):
    scope = recovered.verify(path, fingerprint)
    policy = scope["stable_memory_start"]
    require(all(policy[key] == value for key, value in WINDOW.items()), "Ventana pasiva divergente")
    bound(policy["previous_failure"])
    original_control = recovered.controlled_host

    @contextmanager
    def control(occupancy, end):
        from backend.atlas_api.dialogue_ordinary import OrdinarySessions
        from research.dq_pilot_stage_lease_v1 import StageLease
        from scripts.dq56_host_close import host

        with original_control(occupancy, end):
            window = path.parent / "quiet-window.json"
            if not (path.parent / "started.json").exists():
                require(not window.exists(), "La ventana anterior ya terminó; requiere un nuevo alcance")
                print("Ventana de estabilidad de GB10 en curso.", flush=True)
                result = sample_window(occupancy, host, StageLease.for_host(), end, window, fingerprint)
                require(result["verdict"] == "pass_clean", f"GB10 bloqueada durante ventana pasiva: {result['reason']}")
                print(f"Ventana conforme: {result['wall_seconds']:.2f} s. Arranca E0.", flush=True)
            else:
                result = decode(window.read_bytes())
                require(result["scope_sha256"] == fingerprint and result["verdict"] == "pass_clean", "Falta recibo de E0")
            evaluate = OrdinarySessions.contextual_text
            inherited = "contextual_text" not in OrdinarySessions.__dict__

            def evaluate_published_result(store, session, payload, output):
                previous = fidelity.observer
                fidelity.observer = surface
                try:
                    return evaluate(store, session, payload, output)
                finally:
                    fidelity.observer = previous

            OrdinarySessions.contextual_text = evaluate_published_result
            try:
                yield
            finally:
                if inherited:
                    del OrdinarySessions.contextual_text
                else:
                    OrdinarySessions.contextual_text = evaluate

    recovered.controlled_host = control
    try:
        return recovered.execute(path, fingerprint, instruction, check)
    finally:
        recovered.controlled_host = original_control


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=lambda path: Path(path).resolve(strict=True))
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--seal", type=lambda path: Path(path).resolve(strict=True), metavar="FAILED_DECISION")
    mode.add_argument("--authority", type=lambda path: Path(path).resolve(strict=True))
    mode.add_argument("--check", action="store_true")
    parser.add_argument("--sha256")
    args = parser.parse_args()
    os.umask(0o077)
    if args.seal:
        seal(args.scope, args.seal)
    else:
        require(args.sha256 is not None, "Falta SHA-256 del alcance")
        raise SystemExit(execute(args.scope, args.sha256, args.authority, args.check))
