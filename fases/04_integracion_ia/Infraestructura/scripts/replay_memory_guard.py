#!/usr/bin/env python3
"""Read archived DQ56 controls and compare the pinned reference and offline candidate."""

from importlib import import_module
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
memory_guard_candidate = import_module("fases.04_integracion_ia.Infraestructura.memory_guard_candidate")
RecoveryPolicy = memory_guard_candidate.RecoveryPolicy
RecoveredMicroPSIGuard = memory_guard_candidate.RecoveredMicroPSIGuard
VERSION = memory_guard_candidate.VERSION

V4 = "atlas-dq56-memory-monitor-v4"
CPU = "atlas-dq56-cpu-micro-psi-v1"
REPLAYABLE = {V4, V4 + "-close-v1", V4 + "-close-v1+ct2l-history", CPU}
SEALED = re.compile(r"(?:^|[^a-z0-9])h(?:3[89]|[45][0-9]|6[01])(?=[^0-9]|$)", re.I)
DESIGN_OPERATION = "e45d5f58984a7698df2fb8e2f730f5d7419ea1b8c3f01b5c9c7fc1a96132cd7e"
KINDS = ("some", "full")
METRICS = ("pswpin", "pswpout", "oom_kill", "pgscan_direct", "pgsteal_direct", "pgmajfault")


def load(path):
    try:
        return json.loads(path.read_bytes())
    except FileNotFoundError:
        return {}


def delta(old, new, keys):
    return {key: new[key] - old[key] for key in keys if key in old and key in new}


def psi(row):
    return {kind: values["total_us"] for kind, values in row.items()}


def elapsed_seconds(start, end):
    return round((end - start) / 1e9, 6)


def classify(reason, global_vmstat, host_psi, local_psi, local_events, adjacent_warning, prior_psi, warning_span):
    if any(global_vmstat.get(key, 0) > 0 for key in ("oom_kill", "pswpin", "pswpout")):
        return "crítica acreditada por el criterio de protección"
    if reason == "host_available_below_threshold" or any(
        local_events.get(key, 0) > 0 for key in ("oom", "oom_kill", "oom_group_kill", "max")
    ):
        return "crítica acreditada por el criterio de protección"
    pulse = max(host_psi.values(), default=0)
    if reason == "host_psi_stall_repeated" and adjacent_warning and min(prior_psi, pulse) > 100:
        return "presión sostenida en intervalos consecutivos"
    if not any(local_psi.values()) and not any(global_vmstat.get(key, 0) for key in METRICS[:-1]):
        if 0 < pulse <= 100 and (
            reason == "host_psi_stall" or reason == "host_psi_stall_repeated"
            and 0 < prior_psi <= 100 and warning_span > 10
        ):
            return "posible veto conservador"
    return "evidencia insuficiente"


def phase_at(operation, row, key):
    timestamp = row.get("monotonic_ns", 0)
    matched = []
    for path in (operation / "execution" / "phases").glob("*.json"):
        event = load(path)
        if event.get("operation_sha256") == key and 0 < event.get("monotonic_ns", 0) <= timestamp:
            matched.append(event)
    return max(matched, key=lambda event: event["monotonic_ns"]) if matched else {}


def selective_metrics(receipt):
    selected = {
        key: value for key, value in receipt.items()
        if key in {"peak_rss_bytes", "cuda_peak_allocated", "cuda_peak_reserved",
                   "cuda_allocated_in_process_after_unmap", "cuda_weight_allocator_delta"}
        and type(value) is int
    }
    for key, value in receipt.get("cuda_allocator_peaks", {}).items():
        if key in {"allocated_bytes", "reserved_bytes"} and type(value) is int:
            selected["cuda_peak_" + key] = value
    return selected


def record(path, rows, key):
    operation = path.parent.parent
    state = operation / "state" / key
    plan = load(state / "intent.json").get("plan", {})
    decision = load(state / "decision.json")
    postflight = decision.get("postflight") or {}
    terminal = decision.get("terminal") or {}
    reconciled = load(operation / "ordinary-reconciliation.json")
    receipt = load(operation / "execution" / "receipt.json")
    preflight = load(operation / "ordinary-live-preflight.json")
    historic_ct2l = load(path.with_name("ct2l-memory-stop.json"))
    end = rows[-1]
    measured_end = historic_ct2l or end
    last = rows[-2] if len(rows) > 1 else {}
    first_ns, last_ns = rows[0].get("monotonic_ns"), end.get("monotonic_ns")
    local, old_local = (r.get("cgroup_memory") or {} for r in (measured_end, last))
    host_psi = delta(psi(last.get("host_memory_pressure", {})), psi(measured_end.get("host_memory_pressure", {})), KINDS)
    local_psi = delta(psi(old_local.get("pressure", {})), psi(local.get("pressure", {})), KINDS)
    global_vmstat = delta(last.get("vmstat", {}), measured_end.get("vmstat", {}), METRICS)
    local_stat = delta(old_local.get("stat", {}), local.get("stat", {}), METRICS)
    local_events = delta(old_local.get("events", {}), local.get("events", {}), local.get("events", {}))
    reason = end.get("memory_guard_reason")
    phase = phase_at(operation, end, key)
    warnings = [r for r in rows if r.get("memory_guard") == "WARNING"]
    warning_span = elapsed_seconds(warnings[0]["monotonic_ns"], last_ns) if warnings else None
    prior_psi = max(warnings[-1].get("memory_deltas", {}).get("host_psi_us", {}).values(), default=0) if warnings else 0
    historical_stop = end.get("memory_guard") == "STOP" or terminal.get("status") == "STOPPED_MEMORY"
    post = postflight.get("host_snapshot") or {}
    release = postflight.get("resource_release_verified")
    if reconciled.get("release_sha256"):
        release = True
    pressures = {}
    for scope, fields in (("host", measured_end.get("host_memory_pressure", {})), ("cgroup", local.get("pressure", {}))):
        pressures[scope] = {kind: entry.get("avg10") for kind, entry in fields.items()}
    release_path = ROOT / ".runtime" / "stagelease" / f"{key}.release.json"
    if release_path.is_file():
        release_evidence = str(release_path.relative_to(ROOT))
    else:
        release_evidence = None
    return {
        "component": plan.get("component") or terminal.get("component"),
        "stage": plan.get("stage") or terminal.get("stage"),
        "mode": plan.get("mode"),
        "last_recorded_phase": phase.get("phase") or end.get("stage"),
        "seconds_from_last_phase_marker": elapsed_seconds(phase["monotonic_ns"], last_ns) if phase else None,
        "samples": len(rows),
        "seconds_observed": elapsed_seconds(first_ns, last_ns) if first_ns is not None and last_ns is not None else None,
        "seconds_first_warning_to_end": warning_span,
        "seconds_veto_interval": elapsed_seconds(last["monotonic_ns"], last_ns) if last.get("monotonic_ns") and last_ns else None,
        "historical_level": end.get("memory_guard"),
        "historical_reason": reason,
        "historical_warnings": len(warnings),
        "historical_version": end.get("memory_monitor_version"),
        "historical_ct2l_triggers": historic_ct2l.get("historical_ct2l_guard", {}).get("triggers"),
        "historical_ct2l_stop_evidence": bool(historic_ct2l),
        "class": classify(reason, global_vmstat, host_psi, local_psi, local_events,
                          last.get("memory_guard") == "WARNING", prior_psi, warning_span or 0)
        if historical_stop else None,
        "host_available_min_bytes": min((r["host_available_bytes"] for r in rows if "host_available_bytes" in r), default=None),
        "host_available_final_bytes": measured_end.get("host_available_bytes"),
        "cgroup_current_peak_bytes": max((r["cgroup_memory_current"] for r in rows if r.get("cgroup_memory_current") is not None), default=None),
        "cgroup_limit_bytes": plan.get("cgroup_memory_max"),
        "swap_occupied_final_bytes": measured_end.get("swap_used_bytes"),
        "last_avg10_pct": pressures,
        "last_host_psi_delta_us": host_psi,
        "last_cgroup_psi_delta_us": local_psi,
        "last_host_vmstat_delta_pages_or_events": global_vmstat,
        "last_cgroup_stat_delta_pages_or_events": local_stat,
        "last_cgroup_events_delta": local_events,
        "sample_external_cuda_or_ollama_observed": any(r.get("cuda") or r.get("ollama") for r in rows),
        "worker_diagnostics": selective_metrics(receipt),
        "worker_terminal": terminal.get("status"),
        "worker_exit": (postflight.get("process") or {}).get("exit_code"),
        "worker_oom_killed": (postflight.get("process") or {}).get("oom_killed"),
        "release_verified": release,
        "release_evidence": release_evidence,
        "preflight_available_min_bytes": preflight.get("host_available_bytes"),
        "postflight_available_min_bytes": post.get("host_available_bytes"),
        "postflight_psi_avg10_pct": post.get("memory_psi_avg10"),
        "postflight_blocking_deltas": post.get("blocking_vmstat_deltas"),
    }


def evaluate(rows, guard):
    warnings = 0
    for index, row in enumerate(rows):
        if "memory_telemetry_error" in row:
            result = {"memory_guard": "STOP", "memory_guard_reason": "memory_telemetry_unavailable"}
        else:
            # Older records omit MainPID. Infer exit only on the final accepted
            # sample with a retired cgroup, or where the close adapter logged proof.
            exited = row.get("cgroup_exit_confirmed_after_sampling") is True or (
                index == len(rows) - 1 and row.get("cgroup_memory", {}) is None
                and row.get("memory_guard") == "OK"
            )
            try:
                result = guard.observe(row, exited=exited)
            except (KeyError, ValueError, OSError):
                result = {"memory_guard": "STOP", "memory_guard_reason": "memory_telemetry_unavailable"}
        level, reason = result["memory_guard"], result["memory_guard_reason"]
        warnings += level == "WARNING"
        if level == "STOP":
            return {"stop_sample": index + 1, "reason": reason, "warnings": warnings}
        if row.get("cuda") or row.get("ollama"):
            return {"stop_sample": None, "foreign_activity_sample": index + 1, "warnings": warnings}
    return {"stop_sample": None, "warnings": warnings}


def compare(host, rows, metadata, policy):
    version = metadata["historical_version"]
    if version not in REPLAYABLE or metadata["mode"] == "fixture":
        return {"coverage": "historic_or_fixture_reference_only"}
    guard_type = host.CPUMemoryGuard if version == CPU else host.MemoryGuard
    reference = evaluate(rows, guard_type(allow_warning=True))
    candidate_guard = guard_type(allow_warning=True)
    if version != CPU:
        candidate_guard = RecoveredMicroPSIGuard(
            candidate_guard, policy, confirmation_ns=host.CONFIRMATION_NS,
            micro_budget_us=host.LEGACY_ISOLATED_PSI_US, ns_per_us=host.ISOLATED_PSI_NS_PER_US,
        )
    candidate = evaluate(rows, candidate_guard)
    recorded = metadata["historical_level"] == "STOP"
    matches = (
        reference["stop_sample"] == (len(rows) if recorded else None)
        and (not recorded or reference["reason"] == metadata["historical_reason"])
        and reference["warnings"] == metadata["historical_warnings"]
    )
    return {"coverage": "matched" if matches else "reference_diverged",
            "reference": reference, "candidate": candidate}


def historical_overlay(path, document, overlay):
    rows = document["samples"]
    last = rows[-1]
    guard = overlay.CT2LMemoryGuard()
    guard.page_bytes = 4096  # Page size on the archived PGX.
    replayed, replayed_warnings = [], 0
    for row in rows:
        result, warning = guard.inspect(row, cgroup_removed=row.get("local_pressure") is None)
        replayed_warnings += warning is not None
        if result:
            replayed = result
            break
    recorded = document["triggers"]
    criterion = {trigger["metric"] for trigger in recorded}
    local_phase = last.get("worker_phase")
    if isinstance(local_phase, dict):
        local_phase = local_phase.get("phase") or local_phase.get("stage")
    if not isinstance(local_phase, str):
        local_phase = None
    return {
        "source": str(path), "samples": len(rows),
        "sample_window_seconds": round(last["elapsed_seconds"] - rows[0]["elapsed_seconds"], 6)
        if "elapsed_seconds" in last and "elapsed_seconds" in rows[0] else None,
        "historical_triggers": recorded,
        "historical_warnings": len(document.get("warnings", [])),
        "reference_current_overlay_triggers": replayed,
        "reference_current_overlay_warnings": replayed_warnings,
        "stop_criteria_matched": criterion == {trigger["metric"] for trigger in replayed},
        "classification": (
            "crítica acreditada por el criterio de protección" if criterion & {
                "oom_kill", "container_oom_killed", "pswpin", "pswpout", "host_available_bytes", "memory.swap.current",
                "memory.events.oom", "memory.events.oom_kill", "memory.events.oom_group_kill", "memory.events.max",
            } else "presión sostenida en intervalos consecutivos" if "reclaim_consecutive" in criterion else
            "evidencia insuficiente" if criterion else None
        ),
        "cgroup_current_peak_bytes": max((row.get("memory_current") or 0 for row in rows), default=0),
        "host_available_min_bytes": min(
            (row["host"]["host_available_bytes"] for row in rows if "host_available_bytes" in row.get("host", {})),
            default=None,
        ),
        "last_global_psi": last.get("global_pressure"),
        "last_local_psi": last.get("local_pressure"),
        "last_cgroup_events": last.get("memory_events"),
        "last_cgroup_swap_bytes": last.get("memory_swap_current"),
        "last_recorded_phase": local_phase,
    }


def historical_resident(path):
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    summary = load(path.with_name("summary.json"))
    return {"source": str(path), "samples": len(rows), "historical_status": summary.get("status"),
            "historical_reason": summary.get("failure_reason"),
            "last_stage": rows[-1].get("stage"), "max_rss_bytes": max(row["process_rss_bytes"] for row in rows),
            "min_host_available_bytes": min(row["host_available_bytes"] for row in rows),
            "max_host_psi_avg10_pct": max(row["memory_psi_avg10"] for row in rows),
            "host_vmstat_deltas": delta(rows[0]["vmstat"], rows[-1]["vmstat"], METRICS)}


def historical_policy_b(path, verdict):
    policy = verdict["memory_policy"]
    stop = policy.get("stopped") or {}
    sample = stop.get("sample") or {}
    metrics = (sample.get("cgroup") or {}).get("metrics") or {}
    decision = load(path.with_name("decision.json"))
    postflight = decision.get("postflight") or {}
    plan = load(path.with_name("intent.json")).get("plan") or {}
    phases = path.parents[2]
    phase = phase_at(phases, {"monotonic_ns": (sample.get("timestamp") or {}).get("monotonic_ns", 0)}, path.parent.name)
    reason = stop.get("reason")
    return {
        "source": str(path), "operation_sha256": path.parent.name, "version": policy["version"],
        "stage": plan.get("stage"), "component": plan.get("component"), "worker_terminal": verdict.get("status"),
        "last_recorded_phase": phase.get("phase") or sample.get("phase"),
        "stop_reason": reason, "decisions": len(policy["decisions"]), "reclaim_episodes": len(policy["episodes"]),
        "phase_seconds_from_marker": elapsed_seconds(phase["monotonic_ns"], sample["timestamp"]["monotonic_ns"])
        if phase else None,
        "available_kib_at_stop": sample.get("available_kib"),
        "rss_kib_at_stop": sample.get("worker_rss_kib"),
        "host_psi_at_stop": sample.get("psi"),
        "cgroup_psi_at_stop": metrics.get("memory.pressure"),
        "cgroup_events_at_stop": metrics.get("memory.events"),
        "cgroup_swap_at_stop": metrics.get("memory.swap.current"),
        "cgroup_current_at_stop": metrics.get("memory.current"),
        "host_deltas_at_stop": sample.get("delta_from_previous"),
        "release_verified": postflight.get("resource_release_verified"),
        "class": ("crítica acreditada por el criterio de protección" if reason in {
            "OOM Docker", "OOM global", "OOM cgroup", "swap global", "memoria disponible insuficiente",
        } else "evidencia insuficiente") if verdict.get("status") == "STOPPED_MEMORY" else None,
    }


def monitors(roots, errors):
    for root in sorted(set(roots)):
        for directory, subdirs, files in os.walk(root, onerror=lambda e: errors.append(str(e))):
            subdirs[:] = sorted(d for d in subdirs if not SEALED.search(d) and d not in {
                ".git", ".venv", "__pycache__", "data", "node_modules", "checkpoints", "venvs",
            })
            for filename in ("monitor.jsonl", "monitor.json", "resource-samples.jsonl", "verdict.json"):
                if filename in files:
                    yield Path(directory) / filename


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, action="append", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--policy", type=Path, default=ROOT / "config" / "memory_guard_candidate_v1.json")
    args = parser.parse_args()
    from research import dq_pilot56_host as host, dq_supervised_ct2l as overlay

    config = load(args.policy)
    reference_hash = hashlib.sha256(Path(host.__file__).read_bytes()).hexdigest()
    if (config["version"] != VERSION or config["enabled"] is not False
            or reference_hash != config["reference_dq56_host_sha256"]):
        parser.error("Configuración offline o referencia DQ56 divergente")
    policy = RecoveryPolicy(config["recovery_seconds"])
    attempts, errors, seen = [], [], set()
    duplicates = 0
    container_archives, resident_archives, seen_containers = [], [], set()
    archives_b, seen_b = [], set()
    for path in monitors(args.archive, errors):
        try:
            raw = path.read_bytes()
            checksum = hashlib.sha256(raw).hexdigest()
            if path.name == "verdict.json":
                verdict = json.loads(raw)
                memory = verdict.get("memory_policy")
                if (isinstance(memory, dict) and memory.get("version") == "dq-pilot37-qwen-e0-memory-policy-b-v1"
                        and (path.parent.name, checksum) not in seen_b):
                    seen_b.add((path.parent.name, checksum))
                    archives_b.append({**historical_policy_b(path, verdict), "sha256": checksum})
                continue
            if path.name == "resource-samples.jsonl":
                resident_archives.append({**historical_resident(path), "sha256": checksum})
                continue
            if path.name == "monitor.json":
                if checksum not in seen_containers:
                    seen_containers.add(checksum)
                    container_archives.append({**historical_overlay(path, json.loads(raw), overlay), "sha256": checksum})
                continue
            rows = [json.loads(line) for line in raw.splitlines()]
            if not rows:
                raise ValueError("traza vacía")
            key = rows[-1].get("operation_sha256", "")
            if not re.fullmatch(r"[a-f0-9]{64}", key) or any(row.get("operation_sha256") != key for row in rows):
                raise ValueError("identidad de traza no uniforme")
            if (key, checksum) in seen:
                duplicates += 1
                continue
            seen.add((key, checksum))
            metadata = record(path, rows, key)
            split = "design" if key == DESIGN_OPERATION else "retrospective"
            attempts.append({"operation_sha256": key, "trace_sha256": checksum, "source": str(path),
                             "split": split, **metadata, **compare(host, rows, metadata, policy)})
        except (OSError, ValueError, TypeError, KeyError) as error:
            errors.append(f"{path}: {error}")
    matched = [a for a in attempts if a["coverage"] == "matched"]
    summary = {
        "archive_unique_traces": len(attempts), "duplicates": duplicates, "errors": len(errors),
        "historical_container_traces": len(container_archives),
        "historical_container_stops": sum(bool(a["historical_triggers"]) for a in container_archives),
        "historical_container_stops_matching_current_guard": sum(
            bool(a["historical_triggers"]) and a["stop_criteria_matched"] for a in container_archives
        ),
        "historical_resident_traces": len(resident_archives),
        "historical_policy_b_verdicts": len(archives_b),
        "historical_policy_b_stops": sum(a["worker_terminal"] == "STOPPED_MEMORY" for a in archives_b),
        "historical_guard_stops": sum(a["historical_level"] == "STOP" for a in attempts),
        "historical_worker_memory_stops": sum(a["worker_terminal"] == "STOPPED_MEMORY" for a in attempts),
        "historical_worker_successes": sum(a["worker_terminal"] == "SUCCEEDED" for a in attempts),
        "historical_incident_classes": dict(Counter(a["class"] for a in attempts if a["class"])),
        "matched_by_monitor": dict(Counter(a["historical_version"] for a in matched)),
        "matched_reference_stops_by_component": dict(Counter(
            a["component"] or "unidentified" for a in matched if a["reference"]["stop_sample"]
        )),
        "coverage": dict(Counter(a["coverage"] for a in attempts)),
        "matched_samples": sum(a["samples"] for a in matched),
        "matched": {
            name: {"stops": sum(a[name]["stop_sample"] is not None for a in matched),
                   "warnings": sum(a[name]["warnings"] for a in matched)}
            for name in ("reference", "candidate")
        },
        "differences": [a["operation_sha256"] for a in matched if a["reference"] != a["candidate"]],
    }
    document = {"version": VERSION, "reference_dq56_host_sha256": reference_hash,
                "policy": config, "summary": summary, "read_errors": errors, "attempts": attempts,
                "historical_container_controls": container_archives,
                "historical_resident_controls": resident_archives, "historical_policy_b_verdicts": archives_b}
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(document, file, ensure_ascii=False, indent=2, sort_keys=True)
        file.write("\n")
    print(json.dumps(summary, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
