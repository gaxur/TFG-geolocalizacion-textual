"""PSI del controlador personal de desarrollo. No se instala en el supervisor PGX."""
from collections import deque
from hashlib import sha256
import json
import os
from time import monotonic_ns, sleep

VERSION = "personal-psi-v14"
PAGE = os.sysconf("SC_PAGE_SIZE")
# El último tramo se reserva íntegro para el preflight nativo (4 huecos de 3 s).
FINAL_CLEAN_NS = 12_000_000_000
SECOND = 1_000_000_000
READ_10S = 64 * 1024
READ_60S = 256 * 1024
KINDS = ("some", "full")
# Cotas por separado. El tiempo full puede formar parte del tiempo some.
# (horizonte, some µs, full µs, número de intervalos con actividad)
LIMITS = ((10, 4_000, 2_000, 4), (60, 12_000, 6_000, 12))


def pressure(path):
    result = {}
    for line in path.read_text().splitlines():
        name, *fields = line.split()
        values = dict(field.split("=", 1) for field in fields)
        averages = {key: float(values[key]) for key in ("avg10", "avg60", "avg300")}
        total = int(values["total"])
        if (len(values) != len(fields) or name in result or total < 0
                or any(not 0 <= value <= 100 for value in averages.values())):
            raise ValueError("Lectura PSI inválida")
        result[name] = dict(**averages, total_us=total)
    if set(result) != set(KINDS):
        raise ValueError("Lectura PSI incompleta")
    return result


class Budget:
    """Cobra el intervalo entero por su extremo derecho, incluso en los bordes."""

    def __init__(self, host):
        self.host = host
        self.reset()

    def reset(self):
        self.pulses = deque()
        self.pageins = deque()
        self.read_start = None
        self.read_intervals = 0
        self.consecutive = 0

    def observe(self, previous, current, field):
        now = current["monotonic_ns"]
        elapsed = now - previous["monotonic_ns"]
        delta = {k: current[field][k]["total_us"] - previous[field][k]["total_us"] for k in KINDS}
        info = dict(version=VERSION, elapsed_ns=elapsed, delta_us=delta)
        if not 0 < elapsed <= self.host.CONFIRMATION_NS or min(delta.values()) < 0:
            return dict(info, veto="counter_or_clock")
        peak = max(delta.values())
        self.consecutive = self.consecutive + 1 if peak else 0
        while self.pulses and self.pulses[0][0] <= now - 60 * SECOND:
            self.pulses.popleft()
        if peak:
            self.pulses.append((now, delta))
        limit = min(self.host.MAX_ISOLATED_PSI_US, elapsed // self.host.ISOLATED_PSI_NS_PER_US)
        info.update(rate_pct={k: v * 100_000 / elapsed for k, v in delta.items()},
                    limit_us=limit, consecutive=self.consecutive, rolling={}, veto=None)
        for seconds, some, full, count in LIMITS:
            recent = [row for t, row in self.pulses if t > now - seconds * SECOND]
            totals = {k: sum(row[k] for row in recent) for k in KINDS}
            info["rolling"][str(seconds)] = dict(**totals, intervals=len(recent))
            # El perfil CPU ya distingue 100 µs por 10 s. Contar
            # intervalos sin magnitud vetaba tres pulsos de 1, 25 y 14 µs.
            micro = max(totals.values()) <= self.host.LEGACY_ISOLATED_PSI_US * (seconds // 10)
            if totals["some"] > some or totals["full"] > full or (len(recent) > count and not micro):
                info["veto"] = f"budget_{seconds}s"
            if seconds == 10 and self.consecutive >= 3 and not micro:
                info["veto"] = "persistent"
        if peak > limit:
            info["veto"] = "magnitude"
        return info

    def isolated_read(self, previous, current, *, pressure, available, single=False):
        """Lecturas pequeñas del host sin escritura, presión ni recuperación directa."""
        now = current["monotonic_ns"]
        elapsed = now - previous["monotonic_ns"]
        if not 0 < elapsed <= self.host.CONFIRMATION_NS:
            return False
        for row in (previous, current):
            if (row[available] < 72 * 2**30 or any(row[pressure][k]["avg10"] != 0 for k in KINDS)
                    or not {"pswpin","pswpout","oom_kill","pgscan_direct","pgsteal_direct"} <= row["vmstat"].keys()):
                return False
        delta = current["vmstat"]["pswpin"] - previous["vmstat"]["pswpin"]
        released = previous["swap_used_bytes"] - current["swap_used_bytes"]
        size = max(delta * PAGE, released)
        if (not 0 < size <= min(READ_60S, READ_60S * elapsed // SECOND)
                or any(current["vmstat"][k] != previous["vmstat"][k] for k in self.host.COUNTERS if k != "pswpin")
                or delta < 0 or released < 0
                or any(current[pressure][k]["total_us"] != previous[pressure][k]["total_us"] for k in KINDS)):
            return False
        while self.pageins and self.pageins[0][0] <= now - 60 * SECOND:
            self.pageins.popleft()
        if size > min(READ_10S, READ_10S * elapsed // SECOND):
            # El primer intervalo puede consumir la cuota del minuto de una vez,
            # únicamente en ejecución supervisada y tras un tramo limpio.
            if not single or self.pageins or size <= READ_10S or released or delta <= 0:
                return False
            self.pageins.append((now, size))
            return True
        self.pageins.append((now, size))
        return all(sum(v for t, v in self.pageins if t > now - seconds * SECOND) <= limit
                   for seconds, limit in ((10, READ_10S), (60, READ_60S)))

    def live_read(self, previous, current, *, pending, pressure, clean_since=None):
        """Una ráfaga de hasta dos intervalos comparte presupuesto y plazo de confirmación."""
        now = current["monotonic_ns"]
        if pending and (self.read_start is None or self.read_intervals != 1
                        or not 0 < now - self.read_start < self.host.CONFIRMATION_NS):
            return False
        single = (not pending and clean_since is not None
                  and previous["monotonic_ns"] - clean_since >= 10 * SECOND
                  and all(0 < row.get("memory_peak_bytes", 0) < row.get("memory_max_bytes", 0) <= 32 * 2**30
                          and 0 <= row["cgroup_memory_current"] <= row["memory_peak_bytes"]
                          and not row["memory_swap_current"] and not any(row["cgroup_memory"]["events"].values())
                          and all(p["avg10"] == 0 for p in row["cgroup_memory"]["pressure"].values())
                          for row in (previous, current)))
        if not self.isolated_read(previous, current, pressure=pressure, available="host_available_bytes",
                                  single=single):
            return False
        if not pending:
            self.read_start = now
            self.read_intervals = 0
        self.read_intervals += 1
        return True

    def within_read_deadline(self, now):
        return self.read_start is not None and 0 < now - self.read_start <= self.host.CONFIRMATION_NS

    def recovered(self, now):
        return ((not self.pulses or now - self.pulses[-1][0] >= 2 * SECOND)
                and (not self.pageins or now - self.pageins[-1][0] >= FINAL_CLEAN_NS))


def guard_type(host):
    """El punto micro_psi de v4 solo se alcanza tras los vetos locales y globales."""

    class OrdinaryGuard(host.MemoryGuard):
        def __init__(self, *, allow_warning):
            super().__init__(allow_warning=allow_warning)
            self.budget = Budget(host)
            self.read_pending = False
            self.confirmation = None
            self.clean_since = None

        def micro_psi(self, *, sample, elapsed_ns, psi_us, evidence):
            if self.warning_signal == "global_direct_reclaim":
                return None
            if psi_us <= host.LEGACY_ISOLATED_PSI_US:
                return "OK", "host_micro_psi_observed"
            return None  # El aviso mayor exige una confirmación limpia de v4.

        def observe(self, sample, *, exited=False):
            prior = self.previous
            now = sample["monotonic_ns"]
            info = self.budget.observe(prior, sample, "host_memory_pressure") if prior else None
            local = sample["cgroup_memory"]
            reason = None
            if local:
                maximum = sample.get("memory_max_bytes")
                if maximum is not None and max(sample["cgroup_memory_current"],
                                               sample.get("memory_peak_bytes", 0)) >= maximum:
                    reason = "cgroup_memory_limit"
                if sample.get("memory_swap_current", 0) or any(local["events"].values()):
                    reason = "cgroup_memory_pressure"
            if prior and sample["swap_used_bytes"] > prior["swap_used_bytes"]:
                reason = "host_swap_growth"
            if (info and not info["veto"] and self.clean_since is not None
                    and prior["monotonic_ns"] - self.clean_since >= 10 * SECOND
                    and not self.pending and self.warning_signal == "host_psi_stall"
                    and max(info["delta_us"].values()) and not host._delta(prior, sample)):
                self.warning_at = self.warning_signal = None
                info["rearmed"] = True
            result = super().observe(sample, exited=exited)
            if (result["memory_guard_reason"] == "host_swap_or_oom" and not reason and self.allow_warning
                  and not self.pending and self.warning_at is None and not exited and local and prior["cgroup_memory"]
                  and not sample["cuda"] and not sample["ollama"]
                  and sample.get("memory_swap_current") == prior.get("memory_swap_current") == 0
                  and set(result["blocking_vmstat_deltas"]) == {"pswpin"}
                  and all(not any(values.values()) for values in result["memory_deltas"].values())
                  and self.budget.live_read(prior, sample, pending=self.read_pending, pressure="host_memory_pressure",
                                            clean_since=self.clean_since)):
                self.read_pending = True
                result.update(memory_guard="WARNING", memory_guard_reason="host_pagein_pending",
                              read_start_ns=self.budget.read_start, read_intervals=self.budget.read_intervals,
                              isolated_minute_read=self.budget.pageins[-1][1] > READ_10S,
                              observed_vmstat_deltas=result["blocking_vmstat_deltas"], blocking_vmstat_deltas={})
            elif self.read_pending:
                self.read_pending = False
                if (result["memory_guard_reason"] != "stable" or not info or info["veto"]
                        or sample["cuda"] or sample["ollama"] or exited or not local
                        or sample["host_available_bytes"] < 72 * 2**30
                        or any(sample["host_memory_pressure"][k]["avg10"] != 0 for k in KINDS)
                        or not self.budget.within_read_deadline(now)):
                    reason = reason or "host_pagein_unconfirmed"
                elif not reason:
                    result.update(memory_guard_reason="host_pagein_confirmed",
                                  read_elapsed_ns=now-self.budget.read_start)
            if info and info["veto"]:
                reason = reason or "host_psi_" + info["veto"]
            # Una salida ya acotada por el acuse del cgroup se valida con
            # su comprobación adicional del host y el postflight obligatorio.
            if (not reason and exited and self.allow_warning and not self.pending
                    and result["memory_guard_reason"] == "host_psi_stall_unconfirmed"
                    and local is None and prior["cgroup_memory"] is not None
                    and not result["blocking_vmstat_deltas"] and not sample["cuda"] and not sample["ollama"]
                    and info and max(info["delta_us"].values()) <= host.LEGACY_ISOLATED_PSI_US
                    and sample.get("confirmed_close") and self.confirmation == sample["confirmed_close"]):
                result.update(memory_guard="OK", memory_guard_reason="host_micro_psi_after_verified_exit")
            if (not reason and exited and self.allow_warning and not self.pending and not self.read_pending
                    and self.warning_at is None and local is None and prior and prior["cgroup_memory"] is not None
                    and result["memory_guard_reason"] == "host_swap_or_oom" and not sample["cuda"] and not sample["ollama"]
                    and set(result["blocking_vmstat_deltas"]) == {"pswpin"} and sample.get("confirmed_close")
                    and self.confirmation == sample["confirmed_close"] and self.confirmation.get("kind") == "pagein"
                    and self.budget.isolated_read(prior, sample, pressure="host_memory_pressure",
                                                  available="host_available_bytes")):
                result.update(memory_guard="OK", memory_guard_reason="host_pagein_after_verified_exit",
                              observed_vmstat_deltas=result["blocking_vmstat_deltas"], blocking_vmstat_deltas={})
            self.confirmation = None
            if reason and result["memory_guard"] != "STOP":
                result.update(memory_guard="STOP", memory_guard_reason=reason)
            if result["memory_guard_reason"] in ("stable", "isolated_host_psi_stall_confirmed"):
                if self.clean_since is None:
                    self.clean_since = now
            else:
                self.clean_since = None
            return dict(result, ordinary_policy=VERSION, host_psi_interval=info)

    return OrdinaryGuard


class ReviewGuard:
    """Conservar el monitor Docker y confirmar en vivo las lecturas aisladas del host."""

    def __init__(self, guard, host, confirm=None):
        self.confirm = confirm
        self.guard = guard
        self.budget = Budget(host)
        self.pending = False

    def quiet(self, old, sample):
        if not old or sample["container_status"] != "running" or old["container_status"] != "running":
            return False
        for row in (old, sample):
            live = row["host"]
            if (live["cuda"] or live["ollama"] or live["host_available_bytes"] < 72 * 2**30
                    or live["memory_psi_avg10"] != 0 or row["container_oom_killed"] or row["memory_swap_current"]
                    or row["memory_current"] >= 4 * 2**30 or any(row["memory_events"].values())):
                return False
        return (0 < sample["host"]["monotonic_ns"] - old["host"]["monotonic_ns"] <= self.budget.host.CONFIRMATION_NS
                and sample["local_reclaim"] == old["local_reclaim"]
                and all(sample[k][p]["total_us"] == old[k][p]["total_us"]
                        and sample[k][p]["avg10"] == old[k][p]["avg10"] == 0
                        for k in ("global_pressure", "local_pressure") for p in KINDS))

    def inspect(self, sample, *, cgroup_removed=False):
        old = self.guard.previous
        triggers, warning = self.guard.inspect(sample, cgroup_removed=cgroup_removed)
        def snapshot(row):
            return dict(row["host"], pressure=row["global_pressure"])

        if (len(triggers) == 1 and triggers[0]["metric"] == "pswpin" and not warning and not self.guard.warned
                and not cgroup_removed and self.quiet(old, sample)
                and self.budget.live_read(snapshot(old), snapshot(sample), pending=self.pending, pressure="pressure")):
            self.pending = True
            return [], dict(event="host_pagein_pending", original=triggers, read_start_ns=self.budget.read_start,
                            read_intervals=self.budget.read_intervals)
        if self.pending:
            self.pending = False
            if (triggers or warning or cgroup_removed or not self.quiet(old, sample)
                    or not self.budget.within_read_deadline(sample["host"]["monotonic_ns"])
                    or self.budget.host._delta(old["host"], sample["host"])
                    or sample["host"]["swap_used_bytes"] > old["host"]["swap_used_bytes"]):
                return triggers or [dict(metric="host_pagein_unconfirmed", observed=True,
                                         threshold=False, comparison="!=")], warning
            return [], dict(event="host_pagein_confirmed")
        if (cgroup_removed and self.confirm is not None and not self.guard.warned and not warning
                and len(triggers) == 1 and triggers[0]["metric"] == "pswpin" and old
                and old["container_status"] == "running" and sample["container_status"] == "exited"
                and old["container_started_at"] == sample["container_started_at"] and sample["container_started_at"]
                and not old["container_oom_killed"] and sample["container_oom_killed"] is False
                and old["memory_swap_current"] == 0 and not any(old["memory_events"].values())
                and 0 <= old["memory_current"] < 4 * 2**30
                and all(old["local_pressure"][k]["avg10"] == 0 for k in KINDS)
                and all(back_to_baseline(r["host"], self.budget.host.personal_device)
                        and r["host"]["memory_psi_avg10"] == 0 for r in (old, sample))
                and self.budget.isolated_read(dict(old["host"], pressure=old["global_pressure"]),
                    dict(sample["host"], pressure=sample["global_pressure"]),
                    pressure="pressure", available="host_available_bytes")):
            proof = self.confirm(sample)
            if proof:
                return [], dict(event="host_pagein_after_verified_exit", original=triggers, confirmation=proof)
        return triggers, warning


def review_exit(env, port, identity, sample):
    """Usar los mismos inspect y comprobantes del supervisor para confirmar la salida de Docker."""
    from pathlib import Path

    host = env["host"]
    if (json.loads((port.output / "armed").read_bytes()) != identity or not (port.output / "result.json").is_file()
            or json.loads(port.lease.owner.read_bytes())["operation_sha256"] != identity["operation_sha256"]):
        return None

    def exited():
        detail = port._inspect(identity["container_id"])
        actual = env["container_observation"](port.plan, identity, inspect=detail,
                                              cgroup_root=host.CGROUPS, host_snapshot={})
        process = actual["process"]
        return (process["terminated"] and process["exit_code"] == 0 and process["oom_killed"] is False
                and detail["State"]["StartedAt"] == sample["container_started_at"]
                and actual["cgroup_state"] == "removed")

    if not exited():
        return None
    sleep(1)
    port._live()
    fresh = host._sample(identity["cgroup_path"])
    psi = host._pressure(Path("/proc/pressure/memory"))
    if (not exited() or not back_to_baseline(fresh, host.personal_device)
            or not 0 < fresh["monotonic_ns"] - sample["host"]["monotonic_ns"] <= host.CONFIRMATION_NS
            or fresh["host_available_bytes"] < 72 * 2**30 or fresh["memory_psi_avg10"] != 0
            or host._delta(sample["host"], fresh) or fresh["swap_used_bytes"] != sample["host"]["swap_used_bytes"]
            or any(psi[k]["avg10"] != 0 or psi[k]["total_us"] != sample["global_pressure"][k]["total_us"]
                   for k in KINDS)):
        return None
    return dict(identity=identity, cgroup_state="removed", clean_host=fresh, pressure=psi)


def review_wait(original, port, identity, timeout):
    """Limitar el cambio al puerto del revisor personal sin modificar la clase de PGX."""
    from types import FunctionType

    env = original.__globals__
    guard, host = env["CT2LMemoryGuard"], env["host"]
    if (getattr(host, "personal_review_wait", None) is not review_wait
            or port.plan["component"] != "personal_question_review" or port.plan["mode"] != "real"
            or identity["operation_sha256"] != port.plan["operation_sha256"]):
        raise ValueError("Monitor de revisión ajeno a la operación personal")
    def personal_guard():
        return ReviewGuard(guard(), host, lambda sample: review_exit(env, port, identity, sample))
    scoped = FunctionType(original.__code__, {**env, "CT2LMemoryGuard": personal_guard})
    return scoped(port, identity, timeout=timeout)


class PairedRetrievalGuard:
    """Conservar el diagnóstico de CT2L y exigir confirmación por el monitor del mismo puerto."""

    def __init__(self, original, live):
        self.original = original
        self.live = live

    def inspect(self, sample, *, cgroup_removed=False):
        from copy import deepcopy

        warned = self.original.warned or self.original.pending
        triggers, warning = self.original.inspect(sample, cgroup_removed=cgroup_removed)
        if (len(triggers) != 1 or triggers[0]["metric"] != "pswpin" or warning or warned
                or not self.live.allow_warning or self.live.pending
                or sample["container_oom_killed"] or (not cgroup_removed and sample.get("memory_swap_current") != 0)):
            return triggers, warning
        # La copia solo predice la decisión. El supervisor sigue obligado a observar
        # la misma muestra con el monitor real y a confirmar antes del acuse de salida.
        trial = deepcopy(self.live, {id(self.live.budget.host): self.live.budget.host})
        predicted = trial.observe(sample["host"], exited=cgroup_removed)
        if cgroup_removed:
            if (predicted["memory_guard"] == "OK"
                    and predicted["memory_guard_reason"] == "host_pagein_after_verified_exit"
                    and predicted["observed_vmstat_deltas"] == {"pswpin": triggers[0]["observed"]}):
                return [], dict(event="host_pagein_after_verified_exit", original=triggers)
            return triggers, warning
        if (predicted["memory_guard"] != "WARNING" or predicted["memory_guard_reason"] != "host_pagein_pending"
                or predicted["observed_vmstat_deltas"] != {"pswpin": triggers[0]["observed"]}):
            return triggers, warning
        return [], dict(event="host_pagein_requires_confirmation", original=triggers)


def extended_sample(host, original, relative, *, exited):
    sample = original(relative, exited=exited)
    local = sample["cgroup_memory"]
    if local is not None:
        group = host.CGROUPS / relative.lstrip("/")
        maximum = (group / "memory.max").read_text().strip()
        peak = int((group / "memory.peak").read_text())
        swap = int((group / "memory.swap.current").read_text())
        after = group.stat()
        if min(peak, swap) < 0 or (after.st_dev, after.st_ino) != (local["device"], local["inode"]):
            raise ValueError("Identidad o memoria de cgroup inválida")
        sample.update(memory_max_bytes=None if maximum == "max" else int(maximum),
                      memory_peak_bytes=peak, memory_swap_current=swap)
    return sample


def spread_only(observed, policy, *, read_only=False):
    snap = observed["host_snapshot"]
    proc = observed["process"]
    return (observed["cgroup_state"] == "removed" and proc["terminated"] is True
            and proc["pid"] == 0 and not proc["running"] and not proc["restarting"]
            and not proc["oom_killed"] and proc["exit_code"] == 0
            and len(snap["samples"]) == 5 and not snap["foreign_cuda_processes"]
            and not snap["ollama_models"] and (read_only or not snap["blocking_vmstat_deltas"])
            and snap["host_available_bytes"] >= policy.minimum_host_available_bytes
            and snap["disk_free_bytes"] >= policy.minimum_disk_free_bytes
            and 0 <= snap["memory_psi_avg10"] < policy.maximum_psi_avg10
            and (read_only or snap["host_available_spread_bytes"] > policy.maximum_available_spread_bytes))


def back_to_baseline(row, device):
    if row["cuda"] or row["ollama"]:
        return False
    if device is None:
        return row["compute_context_count"] == 0
    return (row.get("gpu_observation") == device.baseline
            and row.get("permitted_cuda_contexts") == row["compute_context_count"]
            and row.get("own_device_descriptors") is False
            and device.accepts(dict(gpu_observation=row["gpu_observation"],
                                    compute_contexts=row["compute_context_count"],
                                    available_bytes=row["host_available_bytes"])))


def verified_ack(ack, receipt, raw, previous, identity, version, *, device=None):
    """Comprobar el último registro con cgroup vivo antes del acuse."""
    record = json.loads(raw)
    worker = json.loads(receipt)
    fingerprint = sha256(receipt).hexdigest()
    return (ack == dict(contract=version, monotonic_ns=previous["monotonic_ns"],
                        worker_exited_sha256=fingerprint, sample_sha256=sha256(raw).hexdigest())
            and worker["contract"] == version and worker["exit_code"] == 0
            and worker["operation_sha256"] == identity["operation_sha256"] == record["operation_sha256"]
            and worker["pid"] == identity["pid"] and 0 < worker["monotonic_ns"] <= previous["monotonic_ns"]
            and record["memory_guard"] == "OK" and record["worker_exited_sha256"] == fingerprint
            and record["monotonic_ns"] == previous["monotonic_ns"]
            and record["cgroup_memory"] == previous["cgroup_memory"] and previous["cgroup_memory"] is not None
            and record["host_memory_pressure"] == previous["host_memory_pressure"]
            and all(record[k] == previous[k] for k in ("vmstat", "swap_used_bytes", "host_available_bytes"))
            and back_to_baseline(previous, device) and back_to_baseline(record, device))


def exit_receipt(port, identity):
    # DQ escribe en /execution con el PID interior. El puerto valida el gate,
    # la operación y la correspondencia del PID antes de usar ese recibo.
    if "dq_supervised_close" not in getattr(port, "plan", {}).get("files", {}):
        return identity, (port.control / "worker-exited.json").read_bytes()
    from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file
    from src.tfg_phase0.dq56_ordinary_gate import CONTRACT

    finished = port._exited_worker(identity)
    receipt = bounded_file(port.output / "worker-exited.json", os.geteuid(), limit=4096)
    armed = json.loads(bounded_file(port.control / "armed", os.geteuid(), limit=4096))
    pid = armed.get("host_worker_pid")
    if (not finished or finished != (json.loads(receipt), sha256(receipt).hexdigest())
            or port.plan["operation_sha256"] != identity["operation_sha256"]
            or not (armed == identity or (
                type(pid) is int and pid > 1 and pid != identity["pid"]
                and armed == dict(identity, contract=CONTRACT, pid=1, host_unit_pid=identity["pid"],
                                  host_worker_pid=pid)))):
        raise ValueError("Identidad de salida de DQ divergente")
    return armed, receipt


def recheck_device_exit(close, original, port, identity, row):
    """Una lectura nueva al salir el modelo durante la sonda. Sin acuse ni reutilización de permisos."""
    from copy import deepcopy

    guard, host = port.memory_guard, close.host
    device = getattr(host, "personal_device", None)
    previous = guard.previous
    if (device is None or not port.supervised_close or not previous or not guard.allow_warning
            or guard.pending or guard.read_pending or guard.warning_at is not None
            or row["cuda"] != ["cuda_outside_personal_policy"] or row["ollama"]
            or row.get("initial_compute_context_count") != device.baseline["contexts"] + 1
            or previous.get("compute_context_count") != row["initial_compute_context_count"]
            or previous.get("own_device_descriptors") is not True or previous.get("own_worker_alive") is not True
            or previous["cuda"] or previous["ollama"] or row.get("own_device_descriptors") is not False
            or row.get("own_worker_alive") is not True
            or row.get("gpu_observation") != dict(device.baseline, gpu_pct=1)
            or row.get("permitted_cuda_contexts") != device.baseline["contexts"]
            or row.get("compute_context_count") != device.baseline["contexts"]
            or not row["cgroup_memory"] or row["host_available_bytes"] < 72 * 2**30
            or row.get("memory_swap_current") != 0
            or port.plan["operation_sha256"] != identity["operation_sha256"]
            or json.loads(port.lease.owner.read_bytes())["operation_sha256"] != identity["operation_sha256"]
            or not port._exited_worker(identity)):
        return row
    worker, raw = exit_receipt(port, identity)
    receipt = json.loads(raw)
    if (receipt["contract"] != close.CLOSE_VERSION or receipt["exit_code"] != 0
            or receipt["operation_sha256"] != identity["operation_sha256"] or receipt["pid"] != worker["pid"]
            or not previous["monotonic_ns"] < receipt["monotonic_ns"] <= row["monotonic_ns"]):
        return row
    # Evaluar ambas lecturas y el intervalo completo. Solo el bucle principal
    # puede publicar el acuse, después de registrar las dos observaciones.
    trial = deepcopy(guard, {id(guard.budget.host): guard.budget.host})
    if trial.observe(row)["memory_guard_reason"] != "stable":
        return row
    sleep(0.5)
    fresh, final = original(port, identity, exited=False)
    if (final is not None or not fresh["cgroup_memory"] or not back_to_baseline(fresh, device)
            or fresh.get("initial_compute_context_count") != device.baseline["contexts"]
            or fresh.get("own_worker_alive") is not True or fresh.get("memory_swap_current") != 0
            or fresh["host_available_bytes"] < 72 * 2**30
            or not 0 < fresh["monotonic_ns"] - previous["monotonic_ns"] <= host.CONFIRMATION_NS
            or trial.observe(fresh)["memory_guard_reason"] != "stable"
            or exit_receipt(port, identity) != (worker, raw)
            or json.loads(port.lease.owner.read_bytes())["operation_sha256"] != identity["operation_sha256"]):
        return dict(row, gpu_recheck_rejected=fresh)
    return dict(fresh, gpu_exit_observation=row, gpu_exit_receipt_sha256=sha256(raw).hexdigest())


def confirm_exit(close, port, identity, sample):
    host = close.host
    guard = port.memory_guard
    previous = guard.previous
    device = getattr(host, "personal_device", None)
    if (not port.supervised_close or not previous or not previous.get("worker_exited_sha256")
            or guard.pending or guard.warning_at is not None or not port.clean_exit(port._ours(identity))
            or guard.read_pending or sample["cgroup_memory"] is not None or not back_to_baseline(sample, device)
            or sample["host_available_bytes"] < host.POLICY.minimum_host_available_bytes
            or sample["memory_psi_avg10"] >= host.POLICY.maximum_psi_avg10
            or sample["swap_used_bytes"] != previous["swap_used_bytes"]):
        return None
    elapsed = sample["monotonic_ns"] - previous["monotonic_ns"]
    deltas = [sample["host_memory_pressure"][k]["total_us"] -
              previous["host_memory_pressure"][k]["total_us"] for k in KINDS]
    changes = host._delta(previous, sample)
    if not 0 < elapsed <= host.CONFIRMATION_NS or min(deltas) < 0:
        return None
    if changes:
        if (set(changes) != {"pswpin"} or previous.get("memory_swap_current") != 0
                or not Budget(host).isolated_read(previous, sample, pressure="host_memory_pressure",
                                                  available="host_available_bytes")):
            return None
    elif not 0 < max(deltas) <= min(host.LEGACY_ISOLATED_PSI_US, elapsed // host.ISOLATED_PSI_NS_PER_US):
        return None
    ack = json.loads((port.control / "close-ack.json").read_bytes())
    worker, receipt = exit_receipt(port, identity)
    with (port.control / "monitor.jsonl").open("rb") as stream:
        stream.seek(max(0, stream.seek(0, 2) - 65536))
        raw = stream.read().splitlines(keepends=True)[-1]
    if not verified_ack(ack, receipt, raw, previous, worker, close.CLOSE_VERSION, device=device):
        return None
    sleep(1)
    fresh = host._memory_sample(identity["cgroup_path"], exited=True)
    if (fresh["cgroup_memory"] is not None or not port.clean_exit(port._ours(identity))
            or not back_to_baseline(fresh, device)
            or (changes and (fresh["host_available_bytes"] < 72 * 2**30
                             or any(fresh["host_memory_pressure"][k]["avg10"] != 0 for k in KINDS)))
            or not 0 < fresh["monotonic_ns"] - sample["monotonic_ns"] <= host.CONFIRMATION_NS
            or fresh["host_available_bytes"] < host.POLICY.minimum_host_available_bytes
            or fresh["memory_psi_avg10"] >= host.POLICY.maximum_psi_avg10
            or fresh["swap_used_bytes"] != sample["swap_used_bytes"] or host._delta(sample, fresh)
            or any(fresh["host_memory_pressure"][k]["total_us"] !=
                   sample["host_memory_pressure"][k]["total_us"] for k in KINDS)):
        return None
    return dict(ack=ack, clean_host=fresh, kind="pagein" if changes else "micro_psi")


def install(close, case, scope):
    """Solo en el proceso privado del expediente ordinario, antes de crear los puertos."""
    host = close.host
    if (scope.get("ordinary_profile") != "exterior-interactivo-nativo-v9"
            or scope.get("campaign_authorized") is not False or scope.get("ground_truth_used") is not False
            or case.parent.name != "consulta-personal-8080-" + scope["slots"][0]["id"] or hasattr(host, "ordinary_budget")):
        raise ValueError("El perfil de memoria solo pertenece al 8080 ordinario")
    original_sample = host._memory_sample
    original_close = close.ClosingHostPort.postflight
    original_closing_sample = close.ClosingHostPort.closing_sample

    def closing_sample(port, identity, *, exited):
        row, final = original_closing_sample(port, identity, exited=exited)
        if (not exited and final is None and row.get("cuda") and isinstance(port.memory_guard, ordinary_guard)):
            row = recheck_device_exit(close, original_closing_sample, port, identity, row)
        if ((exited or final is not None) and row["cgroup_memory"] is None
                and isinstance(port.memory_guard, ordinary_guard)):
            confirmation = confirm_exit(close, port, identity, row)
            if confirmation:
                port.memory_guard.confirmation = row["confirmed_close"] = confirmation
        return row, final

    def sample(relative, *, exited=False):
        return extended_sample(host, original_sample, relative, exited=exited)

    def observe_exit(original, port, identity, directory):
        # Antes de publicar el terminal. Jamás volver a ejecutar el trabajador.
        observed = original(port, identity)
        remaining = READ_60S
        for _ in range(2):
            snap = observed["host_snapshot"]
            read_only = (hasattr(host, "personal_pagein_observation")
                         and host.personal_pagein_observation(snap, host.COUNTERS, remaining=remaining))
            if not spread_only(observed, host.POLICY, read_only=read_only):
                break
            if read_only:
                remaining -= snap["blocking_vmstat_deltas"]["pswpin"] * PAGE
            kind = "pagein" if read_only else "spread"
            with (directory / f"postflight-{kind}-{monotonic_ns()}.json").open("xb") as file:
                file.write(close.native_bytes(observed))
            last = observed["host_snapshot"]["samples"][-1]
            candidate = original(port, identity)
            first = candidate["host_snapshot"]["samples"][0]
            if hasattr(host, "personal_device") and (
                    not 0 < first["monotonic_ns"] - last["monotonic_ns"] <= host.CONFIRMATION_NS
                    or first["swap_used_bytes"] > last["swap_used_bytes"]):
                return observed
            observed = candidate
            bridge = host._delta(last, first)
            if bridge:
                observed["host_snapshot"]["blocking_vmstat_deltas"].update(bridge)
                break
        return observed

    def postflight(port, identity):
        return observe_exit(original_close, port, identity, port.control)

    def review_postflight(original, port, identity):
        if (port.plan["component"] != "personal_question_review" or port.plan["mode"] != "real"
                or port.plan["operation_sha256"] != identity["operation_sha256"]
                or json.loads(port.lease.owner.read_bytes())["operation_sha256"] != identity["operation_sha256"]):
            raise ValueError("La revisión de salida exige su propia reserva vigente")
        return observe_exit(original, port, identity, port.output.parent)

    host.personal_review_postflight = review_postflight
    host.personal_retrieval_guard = PairedRetrievalGuard
    host.personal_review_wait = review_wait
    host.ordinary_budget = Budget
    host._pressure = pressure
    host._memory_sample = sample
    ordinary_guard = guard_type(host)
    close.ClosingHostPort.memory_guard_class = ordinary_guard
    close.ClosingHostPort.closing_sample = closing_sample
    close.ClosingHostPort.postflight = postflight
