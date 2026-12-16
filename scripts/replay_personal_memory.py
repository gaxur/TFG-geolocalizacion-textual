"""Reproducir sin modelos ni permisos las muestras de expedientes personales."""
import argparse
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path
from zoneinfo import ZoneInfo
from types import SimpleNamespace

from scripts.personal_shared_gpu import SharedDevice, VERSION as GPU_VERSION

from research import dq_pilot56_host as host
from backend.atlas_api.dialogue_passive_window import RollingStability
from scripts.personal_memory_policy import Budget, VERSION, guard_type

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".runtime/mvp-general-development"
LEASE = ROOT / ".runtime/stagelease"
TZ = ZoneInfo("Europe/Madrid")


def read(path):
    return json.loads(path.read_bytes())


def metrics(row):
    fields = ("monotonic_ns", "host_available_bytes", "host_memory_pressure", "memory_psi_avg10",
              "swap_used_bytes", "vmstat", "compute_context_count", "cgroup_memory_current",
              "memory_peak_bytes", "memory_max_bytes", "memory_swap_current", "gpu_observation", "permitted_cuda_contexts")
    local = row.get("cgroup_memory")
    return {**{k: row.get(k) for k in fields},
            "local": None if not local else {k: local[k] for k in ("pressure", "events", "inode", "device")},
            "direct": {k: local["stat"][k] for k in host.DIRECT} if local else None}


def operation(log):
    raw = log.read_bytes()
    rows = [json.loads(line) for line in raw.splitlines()]
    key = rows[0]["operation_sha256"]
    claim = read(LEASE / f"{key}.claim.json")
    if any(row["operation_sha256"] != key for row in rows) or claim["operation_sha256"] != key:
        raise ValueError("Identidad del monitor divergente")
    release = LEASE / f"{key}.release.json"
    released = release.exists() and read(release)["lease"] == claim and read(release)["cgroup_state"] == "removed"
    old = host.MemoryGuard(allow_warning=True)
    new = guard_type(host)(allow_warning=True)
    events = []
    before = after = recorded = None
    prior = None
    mismatches = 0
    for i, row in enumerate(rows):
        if "cgroup_memory" not in row:
            return dict(key=key, state="missing", released=released)
        exited = row["cgroup_memory"] is None
        a, b = [guard.observe(row, exited=exited) for guard in (old, new)]
        if (row["memory_guard"], row["memory_guard_reason"]) != (a["memory_guard"], a["memory_guard_reason"]):
            mismatches += 1
        if row["memory_guard"] == "STOP" and recorded is None:
            recorded = i
        if a["memory_guard"] == "STOP" and before is None:
            before = i
        if b["memory_guard"] == "STOP" and after is None:
            after = i
        if row["memory_guard"] != "OK" or a["memory_guard"] != "OK" or b["memory_guard"] != "OK" or (
                b["host_psi_interval"] and any(b["host_psi_interval"]["delta_us"].values())):
            events.append(dict(previous=metrics(prior) if prior else None, observed=metrics(row),
                               elapsed_s=(row["monotonic_ns"]-prior["monotonic_ns"])/1e9 if prior else None,
                               original=a, candidate=b, recorded_reason=row["memory_guard_reason"]))
        prior = row
    state = ("veto_preserved" if after is not None else "veto_avoided") if before is not None else (
        "new_veto" if after is not None else "uninterrupted")
    packet = log.parent.parent
    plan = read(packet / "pending.json").get("plan", {}) if (packet / "pending.json").exists() else {}
    return dict(key=key, state=state, samples=len(rows), version=rows[0]["memory_monitor_version"],
                recorded_policy=rows[0].get("ordinary_policy", "v4"), recorded_stop=recorded,
                stage=plan.get("stage"), budget=plan.get("cgroup_memory_max"), component=claim["component"],
                released=released, events=events, mismatches=mismatches, first_stop_old=before, first_stop_new=after,
                minimum_available=min(r["host_available_bytes"] for r in rows),
                max_sampled_current=max(r["cgroup_memory_current"] or 0 for r in rows),
                real_peak=max((r.get("memory_peak_bytes", 0) for r in rows), default=0) or None,
                duration_s=(rows[-1]["monotonic_ns"]-rows[0]["monotonic_ns"])/1e9,
                sha256=hashlib.sha256(raw).hexdigest())


def window(file, profile=None):
    receipt = read(file)
    out = {k: receipt.get(k) for k in ("verdict", "reason", "wait_seconds", "native_preflight_seconds",
                                      "observed_breaks", "operation_sha256", "pressure_events", "admission_events")}
    samples = receipt.get("samples")
    if not samples:
        return dict(out, state="no_raw_window")
    candidate = host
    if profile is not None:
        if profile["version"] != GPU_VERSION:
            raise ValueError("Versión de coexistencia no reconocida")
        candidate = SimpleNamespace(POLICY=host.POLICY, COUNTERS=host.COUNTERS,
                                    personal_device=SharedDevice(host, profile["baseline"]))
    old, new = RollingStability(host), RollingStability(candidate)
    new.budget = Budget(host)
    for row in samples:
        old.observe(row)
        new.observe(row)
    last = samples[-1]
    def check(w):
        return bool(w.evidence(now_ns=receipt["handoff_ns"], boot_id=last["boot_id"],
                               lease_revision=last["lease_revision"]))
    return dict(out, state="replayed", reference=check(old), candidate=check(new), count=len(samples))


def replay(dates):
    operations, windows, releases = [], [], []
    for case in sorted(BASE.glob("consulta-personal-8080-*/personal-referentes")):
        permit = read(case.parent / "permiso-personal.json")
        date = datetime.fromisoformat(permit["registered_at"]).astimezone(TZ).date().isoformat()
        if date not in dates or permit["start"]["mode"] != "normal":
            continue
        if permit["campaign_authorized"] is not False or permit["ground_truth_used"] is not False:
            raise ValueError("Expediente ajeno al perfil ordinario")
        def source(file):
            return dict(session=permit["start"]["id"], variant=permit["variant"],
                        date=date, path=str(file.relative_to(case)))
        for file in case.glob("**/dq56-control/monitor.jsonl"):
            operations.append({**source(file), **operation(file)})
        for file in case.glob("**/stability-*.json"):
            windows.append({**source(file), **window(file, permit.get("gpu_policy"))})
        for file in case.glob("**/decision.json"):
            decision = read(file)
            post = decision.get("postflight") or {}
            if post.get("resource_release_verified") is False:
                releases.append(dict(**source(file), original=post, terminal=decision["terminal"]["status"],
                                     reconciled=(file.parent / "recovery-release.json").is_file()))
    summary = dict(operations=Counter(r["state"] for r in operations),
                   reference_differences_by_policy={version:sum(r["mismatches"] for r in operations
                                                              if r.get("recorded_policy")==version)
                                                    for version in sorted({r["recorded_policy"] for r in operations
                                                                           if "recorded_policy" in r})},
                   prior_stops=sum(r.get("recorded_stop") is not None for r in operations),
                   samples=sum(r.get("samples", 0) for r in operations),
                   released=sum(r["released"] for r in operations),
                   windows=Counter(r["state"] for r in windows),
                   old_admitted=sum(bool(r.get("reference")) for r in windows),
                   new_admitted=sum(bool(r.get("candidate")) for r in windows),
                   late_closures=len(releases))
    return dict(policy=VERSION, summary=summary, operations=operations, windows=windows, releases=releases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dates", nargs="+")
    report = replay(parser.parse_args().dates)
    print(json.dumps(report, ensure_ascii=False, indent=2))
