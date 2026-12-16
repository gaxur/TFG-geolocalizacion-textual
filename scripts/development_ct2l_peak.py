"""Instrumentación candidata de CT2L E1. No instala, reserva ni lanza operaciones.

El supervisor retiene su portador hasta el ACK. El monitor nativo sigue
siendo la fuente de las muestras y se conserva entero, incluso tras el ACK.
"""
from hashlib import sha256
import json
from pathlib import Path
from time import monotonic_ns

from src.tfg_phase0.development_round_trial import GIB, SECOND, verify_peak
from src.tfg_phase0.dialogue_text_blocks import digest

CGROUPS = Path("/sys/fs/cgroup")
BASE = "46b61d905b5930e46bed6067cafd33189e9f7e4811415306fa6c4c5fc2786349"
LIMIT = 24 * GIB


def check(ok, label):
    if not ok:
        raise ValueError(f"CT2L E1 sin medida verificable de {label}")


def render(source):
    """Genera en memoria el delta acotado del supervisor, previo a su recalificación."""
    check(sha256(source).hexdigest() == BASE, "versión del supervisor")
    anchor = '                publish(self.control / "close-ack.json",'
    hook = '''                cpu_ct2l = self.plan.get("contract_version") == "atlas-pgx-ct2l-cpu-qualification/v1"
                ct2l = self.plan.get("component") == "crosstext2loc"
                stage = self.plan.get("stage")
                if cpu_ct2l and (not ct2l or stage not in ("E0", "E1", "E2", "E3")):
                    return {"status": "STOPPED_MEMORY", "stop_reason": "unverified_ct2l_peak"}
                if ct2l and stage == "E1":
                    try:
                        from scripts.development_ct2l_peak import capture
                        peak = capture(self.plan, identity, self.control, receipt, fingerprint)
                        publish(self.control / "ct2l-peak.json", native_bytes(peak))
                    except (ImportError, OSError, KeyError, TypeError, ValueError):
                        return {"status": "STOPPED_MEMORY", "stop_reason": "unverified_ct2l_peak"}
'''
    body = source.decode()
    check(body.count(anchor) == 1, "punto de cierre")
    result = body.replace(anchor, hook + anchor)
    compile(result, "dq56_host_close.py", "exec")
    return result


def _samples(raw, operation):
    rows = [json.loads(line) for line in raw.splitlines()]
    check(len(rows) >= 2, "cobertura")
    samples = []
    for row in rows:
        local = row["cgroup_memory"]
        check(row["operation_sha256"] == operation and row["memory_guard"] == "OK"
              and local and not row["cuda"] and not row["ollama"], "monitor")
        for group in (row["host_memory_pressure"], local["pressure"]):
            for name in ("some", "full"):
                check(0 <= group[name]["avg10"] <= 100 and group[name]["total_us"] >= 0, "PSI")
        for counts in (row["vmstat"], local["stat"]):
            for key in ("pgscan_direct", "pgsteal_direct", "pswpin", "pswpout"):
                check(type(counts[key]) is int and counts[key] >= 0, "contadores")
        check(row["host_available_bytes"] >= 40 * GIB and row["swap_used_bytes"] >= 0
              and not any(local["events"][k] for k in ("high", "max", "oom", "oom_kill")), "presión")
        stamp = row["monotonic_ns"]
        if samples:
            check(0 < stamp - samples[-1]["monotonic_ns"] <= 3 * SECOND, "cadencia")
        samples.append(dict(operation=operation, monotonic_ns=stamp, current=row["cgroup_memory_current"],
                            device=local["device"], inode=local["inode"]))
    return rows, samples


def read_usage(path, pid, limit):
    """Lectura sin modificar el grupo. El único proceso restante debe ser el portador."""
    before = path.stat()

    def counter(name):
        return int((path / name).read_text().strip())

    check(counter("memory.max") == limit and counter("memory.swap.max") == 0
          and counter("cgroup.procs") == pid, "límites o portador")
    usage = dict(line.split() for line in (path / "cpu.stat").read_text().splitlines())
    swap = counter("memory.swap.current")
    peak = counter("memory.peak")
    at = monotonic_ns()
    after = path.stat()
    check((before.st_dev, before.st_ino) == (after.st_dev, after.st_ino)
          and counter("cgroup.procs") == pid and swap == 0, "identidad y swap")
    return before, peak, at, swap, int(usage["usage_usec"])


def capture(plan, identity, control, exited, fingerprint):
    """Solo en el cierre supervisado. No escribe ni reinicia contadores del kernel."""
    op = plan["operation_sha256"]
    check(plan["component"] == "crosstext2loc" and plan["stage"] == "E1"
          and plan["mode"] == "real" and plan["ground_truth_used"] is False
          and plan["contract_version"] == "atlas-pgx-ct2l-cpu-qualification/v1"
          and plan["cgroup_memory_max"] == LIMIT and plan["memory_swap_max_bytes"] == 0
          and plan["maximum_launches"] == 1 and plan["retries"] == 0 and plan["timeout_seconds"] == 240,
          "plan")
    raw = (control / "monitor.jsonl").read_bytes()
    rows, samples = _samples(raw, op)
    exit_bytes = (control / "worker-exited.json").read_bytes()
    check(not (control / "close-ack.json").exists() and json.loads(exit_bytes) == exited
          and fingerprint == sha256(exit_bytes).hexdigest() == rows[-1]["worker_exited_sha256"]
          and op == identity["operation_sha256"] == exited["operation_sha256"]
          and exited["pid"] == identity["pid"] and exited["exit_code"] == 0
          and rows[0]["monotonic_ns"] <= exited["monotonic_ns"] <= rows[-1]["monotonic_ns"], "salida")
    path = CGROUPS / identity["cgroup_path"].lstrip("/")
    check(path.name == identity["unit"] == "atlas-dq56-" + plan["operation_id"] + ".service"
          and path.resolve(strict=True) == path and path.is_relative_to(CGROUPS), "unidad")
    before, peak, at, swap, cpu = read_usage(path, identity["pid"], LIMIT)
    check(0 < at - rows[-1]["monotonic_ns"] <= 3 * SECOND, "plazo del cierre")
    check(all((s["device"], s["inode"]) == (before.st_dev, before.st_ino)
              and 0 <= s["current"] <= peak for s in samples) and 0 < peak <= LIMIT, "pico")
    return dict(source="memory.peak", after_exit=True, before_removal=True, operation=op,
                monitor=digest(samples), device=before.st_dev, inode=before.st_ino, peak=peak, at_ns=at,
                monitor_prefix_sha256=sha256(raw).hexdigest(), worker_exited_sha256=fingerprint,
                cpu_usage_us=cpu, swap_current=swap, invocation=identity["invocation_id"],
                plan_sha256=digest(plan))


def reconcile(plan, control, terminal, release, *, monitor_sha256, receipt_sha256, release_sha256):
    """Enlaza los sellos independientes con el monitor íntegro y el cierre de StageLease."""
    raw = (control / "monitor.jsonl").read_bytes()
    receipt = json.loads((control / "ct2l-peak.json").read_bytes())
    ack = json.loads((control / "close-ack.json").read_bytes())
    worker = (control / "worker-exited.json").read_bytes()
    op = plan["operation_sha256"]
    check(sha256(raw).hexdigest() == monitor_sha256 and digest(release) == release_sha256
          and digest(receipt) == receipt_sha256 and digest(plan) == receipt["plan_sha256"], "sellos")
    lines = raw.splitlines(keepends=True)
    prefix = b"".join(lines[:-1])
    rows, samples = _samples(prefix, op)
    last = json.loads(lines[-1])
    check(sha256(prefix).hexdigest() == receipt["monitor_prefix_sha256"]
          and sha256(lines[-2]).hexdigest() == ack["sample_sha256"]
          and ack["monotonic_ns"] == rows[-1]["monotonic_ns"]
          and sha256(worker).hexdigest() == ack["worker_exited_sha256"]
          == rows[-1]["worker_exited_sha256"] == receipt["worker_exited_sha256"]
          and last["cgroup_memory"] is None and last["operation_sha256"] == op
          and last["memory_guard"] == "OK" and not last["cuda"] and not last["ollama"]
          and 0 < last["monotonic_ns"] - receipt["at_ns"] <= 3 * SECOND, "acuse y retirada")
    check(terminal["status"] == "SUCCEEDED" and terminal["release_verified"] is True
          and terminal["operation_sha256"] == release["lease"]["operation_sha256"] == op
          and terminal["operation_id"] == release["lease"]["operation_id"] == plan["operation_id"]
          and release["lease"]["session_id"] == plan["session_id"]
          and release["execution_id"] == receipt["invocation"] and release["cgroup_state"] == "removed"
          and digest(terminal) == release["terminal_sha256"]
          and terminal["postflight_sha256"] == release["postflight_sha256"], "liberación")
    child = dict(operation=op, monitor=digest(samples), peak=receipt["peak"], step=dict(memory_max=LIMIT),
                 begin_ns=rows[0]["monotonic_ns"], release_ns=last["monotonic_ns"])
    verify_peak(samples, child, receipt, receipt_sha256=receipt_sha256)
    return dict(samples=samples, peak_receipt=receipt, peak_sha256=receipt_sha256,
                monitor_sha256=monitor_sha256, monitored_ns=child["release_ns"]-child["begin_ns"],
                minimum_available=min(row["host_available_bytes"] for row in rows),
                dispatch_allowed=False, certifies_composition=False)
