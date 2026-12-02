"""Observación adicional de DQ-Pilot para el piloto iniciado desde Q1."""
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic_ns

from .dialogue_sessions import atomic
from .dialogue_workers import StageStopped

CADENCE_NS = 2_000_000_000
DURATION_NS = 60_000_000_000
DEADLINE_NS = 63_000_000_000


def passive_verdict(rows, host):
    if len(rows) != DURATION_NS // CADENCE_NS + 1:
        return "incomplete_schedule"
    times = [row["monotonic_ns"] for row in rows]
    if not DURATION_NS <= times[-1] - times[0] <= DEADLINE_NS:
        return "window_duration"
    available = [row["available_bytes"] for row in rows]
    if min(available) < host.POLICY.minimum_host_available_bytes:
        return "available_floor"
    if max(available) - min(available) > host.POLICY.maximum_available_spread_bytes:
        return "available_spread"
    for row in rows:
        if row["stagelease_owner"] or row["cuda_processes"] or row["previous_cgroups"] or row["ollama"]:
            return "resource_busy"
        if any(not 0 <= pressure["avg10"] < host.POLICY.maximum_psi_avg10
               for pressure in row["host_psi"].values()):
            return "psi_avg10"
        if any(type(row["vmstat"][key]) is not int or row["vmstat"][key] < 0 for key in host.COUNTERS):
            return "invalid_vmstat"
        if any(type(row["host_psi"][key]["total_us"]) is not int or row["host_psi"][key]["total_us"] < 0
               for key in ("some", "full")):
            return "invalid_psi"

    pulse_seen = False
    pending = False
    for previous, current in zip(rows, rows[1:]):
        elapsed = current["monotonic_ns"] - previous["monotonic_ns"]
        if not 0 < elapsed <= host.CONFIRMATION_NS:
            return "sample_gap"
        if any(current["vmstat"][key] != previous["vmstat"][key] for key in host.COUNTERS):
            return "reclaim_swap_oom_or_discontinuity"
        some, full = (current["host_psi"][key]["total_us"] - previous["host_psi"][key]["total_us"]
                      for key in ("some", "full"))
        if some < 0 or full < 0:
            return "counter_discontinuity"
        if full:
            return "full_psi"
        if some:
            if pulse_seen:
                return "repeated_some"
            if some > min(100, host.LEGACY_ISOLATED_PSI_US, elapsed // host.ISOLATED_PSI_NS_PER_US):
                return "some_above_cap"
            pulse_seen = pending = True
        else:
            pending = False
    if pending:
        return "unconfirmed_some"
    return "pass_confirmed_some" if pulse_seen else "pass_clean"


def observe_question_window(host, lease, directory, session, input_sha256, cancelled):
    """Escribe un recibo por ronda y veta antes del preflight si falla la observación."""
    name = f"q{session['round'] + 1}-passive-window"
    intent = directory / f"{name}.intent"
    receipt = directory / f"{name}.json"
    with intent.open("x", encoding="utf-8") as output:
        output.write(datetime.now(timezone.utc).isoformat() + "\n")
    group_paths = sorted({
        path for row in session["workers"]
        if (path := ((row.get("terminal", {}).get("telemetry", {}).get("postflight") or {})
                     .get("dq_post_exit", {}).get("cgroup_path")))
    })
    provider = host.ProcSampleProvider()
    started = monotonic_ns()
    rows = []
    error = None
    try:
        for index in range(DURATION_NS // CADENCE_NS + 1):
            due = (rows[0]["monotonic_ns"] if rows else started) + index * CADENCE_NS
            if cancelled.wait(max(0, due - monotonic_ns()) / 1e9):
                raise InterruptedError("Observación cancelada")
            memory = provider.sample(target_pid=None, stage=None)
            instant = monotonic_ns()
            pressure = host._pressure(Path("/proc/pressure/memory"))
            previous_cgroups = {}
            for relative in group_paths:
                group = (host.CGROUPS / relative.lstrip("/")).resolve()
                if not group.is_relative_to(host.CGROUPS):
                    raise ValueError("Ruta de cgroup inválida")
                if group.exists():
                    previous_cgroups[relative] = host._pressure(group / "memory.pressure")
            rows.append({
                "monotonic_ns": instant, "available_bytes": memory["host_available_bytes"],
                "swap_used_bytes": memory["swap_used_bytes"], "host_psi": pressure,
                "vmstat": {key: memory["vmstat"][key] for key in host.COUNTERS},
                "stagelease_owner": lease.owner.exists(), "cuda_processes": host._cuda_pids(),
                "previous_cgroups": previous_cgroups, "ollama": host.ollama_models(),
            })
            if monotonic_ns() - started > DEADLINE_NS:
                raise TimeoutError("Se excedieron 63 segundos")
        verdict = passive_verdict(rows, host)
    except InterruptedError as failure:
        verdict, error = "cancelled", str(failure)
    except Exception as failure:
        verdict, error = "incomplete_sample", f"{type(failure).__name__}: {failure}"
    allowed = verdict in {"pass_clean", "pass_confirmed_some"}
    atomic(receipt, {
        "status": "PASS" if allowed else "VETO", "verdict": verdict, "error": error,
        "session_id": session["id"], "round": session["round"], "input_sha256": input_sha256,
        "duration_seconds": (monotonic_ns() - started) / 1e9,
        "previous_cgroups_checked": group_paths, "samples": rows,
    })
    if not allowed:
        raise StageStopped("CANCELLED" if verdict == "cancelled" else "PASSIVE_WINDOW_VETO", verdict)
