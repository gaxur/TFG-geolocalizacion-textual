"""Observación adicional de DQ-Pilot para el piloto iniciado desde Q1."""
from datetime import datetime, timezone
from collections import Counter, deque
from contextlib import contextmanager
from itertools import combinations, pairwise
import json
from pathlib import Path
from shutil import disk_usage
from threading import Condition, Event, Lock, Thread
from time import CLOCK_BOOTTIME, clock_gettime_ns, monotonic_ns

from .dialogue_sessions import atomic
from .dialogue_workers import StageStopped

CADENCE_NS = 2_000_000_000
DURATION_NS = 60_000_000_000
DEADLINE_NS = 63_000_000_000
MAX_SAMPLE_GAP_NS = 3_000_000_000
NATIVE_HISTORY_SAMPLES = 4
NATIVE_REPHASE_STEP_NS = 250_000_000
NATIVE_REPHASE_BUDGET_NS = 1_250_000_000


def native_history_schedule(history, fresh_ns):
    """Escoge una serie completa de la ventana madura, con la sonda nativa al final."""
    horizon = NATIVE_HISTORY_SAMPLES * MAX_SAMPLE_GAP_NS
    minimum_gap = CADENCE_NS // 2
    targets = tuple(fresh_ns - CADENCE_NS * offset for offset in range(NATIVE_HISTORY_SAMPLES, 0, -1))
    recent = tuple(row["monotonic_ns"] for row in history
                   if minimum_gap <= fresh_ns - row["monotonic_ns"] <= horizon)
    schedules = (series for series in combinations(recent, NATIVE_HISTORY_SAMPLES)
                 if series[0] <= targets[0] and all(minimum_gap <= end - start <= MAX_SAMPLE_GAP_NS
                                                   for start, end in pairwise((*series, fresh_ns))))
    return min(schedules, key=lambda row: sum(abs(actual - target)
                                              for actual, target in zip(row, targets, strict=True)), default=())


class StabilityVeto(ValueError):
    """La ventana requerida caducó o se invalidó antes del claim."""

    def __init__(self, message, *, window_invalidated=False, window_wait_elapsed=False):
        super().__init__(message)
        self.window_invalidated = window_invalidated
        self.window_wait_elapsed = window_wait_elapsed


class RollingStability:
    """Evalúa la ventana estricta durante la preparación.

    Cada muestra debe incluir la identidad de arranque, la revisión de StageLease
    y el estado de recursos en la misma observación. El controlador debe llamar
    a invalidate al lanzar, cargar, liberar o vetar una etapa observada.
    """

    def __init__(self, host):
        self.host = host
        self.samples = deque()
        # Solo contadores de categorías fijas. Nunca se usan para decidir.
        self.breaks = Counter()
        # Solo el controlador ordinario sellado instala un presupuesto.
        factory = getattr(host, "ordinary_budget", None)
        self.budget = factory(host) if factory else None
        self.pressure_events = deque(maxlen=64)
        self.admission_events = deque(maxlen=64)

    def invalidate(self):
        self.samples.clear()
        if self.budget:
            self.budget.reset()

    def _diagnostic(self, sample, issues):
        if self.budget:
            # La identidad de otros procesos y modelos no pertenece al recibo.
            row = {k: sample.get(k) for k in ("monotonic_ns", "available_bytes", "swap_used_bytes",
                                              "host_psi", "vmstat", "compute_contexts", "stagelease_owner")}
            row.update(previous_groups=len(sample["previous_cgroups"] or {}),
                       ollama_count=len(sample["ollama"] or []))
            if getattr(self.host, "personal_device", None) is not None:
                row["gpu_observation"] = sample.get("gpu_observation")
            previous = self.samples[-1] if self.samples else None
            self.admission_events.append(dict(observed=row, previous=previous, issues=issues))

    def observe(self, sample):
        policy = self.host.POLICY
        shared = getattr(self.host, "personal_device", None)
        contexts = sample["compute_contexts"]
        gpu_ok = type(contexts) is int and contexts == 0
        if shared is not None:
            gpu_ok = shared.accepts(sample)
        errors = {
            "stagelease_owner": sample["stagelease_owner"] is not False,
            "compute_contexts": not gpu_ok,
            "previous_cgroups": sample["previous_cgroups"] != {},
            "ollama": sample["ollama"] != [],
            "available_bytes": type(sample["available_bytes"]) is not int
                               or sample["available_bytes"] < policy.minimum_host_available_bytes,
            "swap_used_bytes": type(sample["swap_used_bytes"]) is not int or sample["swap_used_bytes"] < 0,
            "identity": not sample["boot_id"] or not sample["lease_revision"],
            "host_psi": set(sample["host_psi"]) != {"some", "full"}
                        or any(not 0 <= psi["avg10"] < policy.maximum_psi_avg10
                               or type(psi["total_us"]) is not int or psi["total_us"] < 0
                               for psi in sample["host_psi"].values()),
            "vmstat": set(sample["vmstat"]) != set(self.host.COUNTERS)
                      or any(type(value) is not int or value < 0 for value in sample["vmstat"].values()),
        }
        if any(errors.values()):
            self._diagnostic(sample, [key for key, invalid in errors.items() if invalid])
            self.invalidate()
            self.breaks["invalid_sample"] += 1
            return
        if self.samples:
            last = self.samples[-1]
            elapsed = sample["monotonic_ns"] - last["monotonic_ns"]
            changed = any(last["host_psi"][k]["total_us"] != sample["host_psi"][k]["total_us"]
                          for k in ("some", "full"))
            reject = changed
            if self.budget:
                interval = self.budget.observe(last, sample, "host_psi")
                reject = interval["veto"] is not None
                if changed or reject:
                    self.pressure_events.append(dict(previous=last, observed=sample, interval=interval))
            changes = [key for key in ("boot_id", "lease_revision", "vmstat", "swap_used_bytes")
                       if last[key] != sample[key]]
            if (self.budget and changes and not reject
                    and set(changes) <= {"vmstat", "swap_used_bytes"}
                    and hasattr(self.budget, "isolated_read")
                    and self.budget.isolated_read(last, sample, pressure="host_psi", available="available_bytes")):
                self._diagnostic(sample, ["isolated_host_pagein" if "vmstat" in changes else "swap_released"])
                changes = []
            if not 0 < elapsed <= MAX_SAMPLE_GAP_NS:
                changes.append("sampling_gap")
            if abs(last.get("clock_offset_ns", 0) - sample.get("clock_offset_ns", 0)) > 10_000_000:
                changes.append("clock_offset")
            if changes or reject:
                if changes:
                    self._diagnostic(sample, changes)
                self.invalidate()
                self.breaks.update(changes)
                for name in ("some", "full"):
                    if last["host_psi"][name]["total_us"] != sample["host_psi"][name]["total_us"]:
                        self.breaks["psi_" + name] += 1
        self.samples.append(sample)
        edge = sample["monotonic_ns"] - DURATION_NS
        while len(self.samples) > 1 and self.samples[1]["monotonic_ns"] <= edge:
            self.samples.popleft()

    def evidence(self, *, now_ns, boot_id, lease_revision):
        if len(self.samples) < DURATION_NS // CADENCE_NS + 1:
            return None
        first, last = self.samples[0], self.samples[-1]
        if (not DURATION_NS <= last["monotonic_ns"] - first["monotonic_ns"] <= DEADLINE_NS
                or not 0 <= now_ns - last["monotonic_ns"] <= CADENCE_NS
                or (boot_id, lease_revision) != (last["boot_id"], last["lease_revision"])):
            return None
        if self.budget and not self.budget.recovered(last["monotonic_ns"]):
            return None
        available = [row["available_bytes"] for row in self.samples]
        if max(available) - min(available) > self.host.POLICY.maximum_available_spread_bytes:
            return None
        return tuple(self.samples)


class ContinuousStability:
    """Recoge evidencia local y la entrega al precheck de StageLease."""

    reuse_native_preflight = False

    def __init__(self, host, lease, occupancy, *, previous_cgroups=None):
        self.host = host
        self.lease = lease
        self.occupancy = occupancy
        self.previous_cgroups = previous_cgroups
        self.tracked = set()
        self.ollama = host.ollama_models
        self.provider = host.ProcSampleProvider()
        self.window = RollingStability(host)
        self.lock = Lock()
        self.sample_ready = Condition(self.lock)
        self.stop = Event()
        self.thread = Thread(target=self._monitor, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *_):
        self.stop.set()
        self.thread.join()

    def track_operation(self, operation):
        with self.lock:
            self.tracked.add(operation)

    def _active_previous_cgroups(self):
        groups = dict(self.previous_cgroups()) if self.previous_cgroups is not None else {}
        for operation in tuple(self.tracked):
            execution = self.lease.root / f"{operation}.execution.json"
            try:
                relative = json.loads(execution.read_bytes())["cgroup_path"]
            except FileNotFoundError:
                # La reclamación se publica antes de existir un cgroup.
                if (self.lease.root / f"{operation}.claim.json").exists():
                    groups[operation] = True
                continue
            group = (self.host.CGROUPS / relative.lstrip("/")).resolve()
            if not group.is_relative_to(self.host.CGROUPS) or group == self.host.CGROUPS:
                raise ValueError("Identidad de cgroup inválida")
            if group.exists() or not (self.lease.root / f"{operation}.release.json").is_file():
                groups[relative] = True
            else:
                self.tracked.discard(operation)
        return groups

    def _identity(self):
        directory = self.lease.root.stat()
        lock = (self.lease.root / "lease.lock").stat()
        return (Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
                (directory.st_dev, directory.st_ino, directory.st_mtime_ns, directory.st_ctime_ns,
                 lock.st_dev, lock.st_ino, lock.st_ctime_ns),
                self.lease.owner.exists())

    def _collect(self):
        """Descarta observaciones que coincidan con un cambio de custodia."""
        try:
            started = monotonic_ns()
            boot, revision, owner = self._identity()
            if owner:
                self.window.invalidate()
                self.window.breaks["lease_owned"] += 1
                return
            memory = self.provider.sample(target_pid=None, stage=None)
            pressure = self.host._pressure(Path("/proc/pressure/memory"))
            groups = self._active_previous_cgroups()
            ollama = self.ollama()
            shared = getattr(self.host, "personal_device", None)
            observation = shared.read(self.occupancy) if shared is not None else None
            contexts = observation["contexts"] if shared is not None else self.occupancy.count()
            final = self._identity()
            instant = monotonic_ns()
            if final != (boot, revision, owner) or instant - started > CADENCE_NS:
                self.window.invalidate()
                if final != (boot, revision, owner):
                    self.window.breaks["custody_changed"] += 1
                if instant - started > CADENCE_NS:
                    self.window.breaks["slow_collection"] += 1
                return
            self.window.observe({"monotonic_ns": instant,
                                 "clock_offset_ns": clock_gettime_ns(CLOCK_BOOTTIME) - instant,
                                 "boot_id": boot, "lease_revision": revision, "stagelease_owner": owner,
                                 **({"gpu_observation": observation} if shared is not None else {}),
                                 "compute_contexts": contexts, "previous_cgroups": groups, "ollama": ollama,
                                 "available_bytes": memory["host_available_bytes"],
                                 "native_psi_avg10": memory["memory_psi_avg10"],
                                 "swap_used_bytes": memory["swap_used_bytes"], "host_psi": pressure,
                                 "vmstat": {key: memory["vmstat"][key] for key in self.host.COUNTERS}})
        except Exception:
            self.window.invalidate()
            self.window.breaks["sample_unavailable"] += 1

    def _monitor(self):
        due = monotonic_ns()
        while not self.stop.wait(max(0, due - monotonic_ns()) / 1e9):
            with self.lock:
                self._collect()
                self.sample_ready.notify_all()
            due += CADENCE_NS

    def _evidence(self):
        boot, revision, owner = self._identity()
        if owner:
            return None
        return self.window.evidence(now_ns=monotonic_ns(), boot_id=boot, lease_revision=revision)

    def _checked_native_sample(self, *, collect):
        with self.lock:
            if collect:
                self._collect()
            ready = self._evidence()
            if ready is None:
                raise StabilityVeto("Cambió la estabilidad durante el preflight nativo", window_invalidated=True)
            fresh = self.host._sample()
            last = ready[-1]
            if (not 0 <= fresh["monotonic_ns"] - last["monotonic_ns"] <= CADENCE_NS
                    or fresh["swap_used_bytes"] != last["swap_used_bytes"]
                    or any(fresh["vmstat"][key] != last["vmstat"][key] for key in self.host.COUNTERS)
                    or fresh["cuda"] or fresh["ollama"] or self._identity() != (
                        last["boot_id"], last["lease_revision"], False)):
                self.window.invalidate()
                raise StabilityVeto("La sonda vigente diverge de la ventana", window_invalidated=True)
            return ready, fresh

    def native_preflight_snapshot(self, path, *, on_sample=None):
        """Entrega cuatro observaciones pasivas y una sonda nativa nueva al mismo preflight."""
        ready, fresh = self._checked_native_sample(collect=True)
        instant = fresh["monotonic_ns"]
        schedule = native_history_schedule(ready, instant)
        if not schedule:
            now = monotonic_ns()
            targets = range(instant + NATIVE_REPHASE_STEP_NS, instant + NATIVE_REPHASE_BUDGET_NS + 1,
                            NATIVE_REPHASE_STEP_NS)
            target = next((point for point in targets if point > now and native_history_schedule(ready, point)),
                          None)
            if target is not None:
                # La hora prevista solo orienta la espera. La sonda real decide el preflight.
                self.stop.wait(max(0, target - monotonic_ns()) / 1e9)
                ready, fresh = self._checked_native_sample(collect=False)
                schedule = native_history_schedule(ready, fresh["monotonic_ns"])
        if not schedule:
            return {**self.host._stable(path, on_sample=on_sample), "snapshot_source": "native_fallback_cadence"}
        history = {row["monotonic_ns"]: row for row in ready}
        samples = []
        for instant in schedule:
            row = history[instant]
            samples.append({"monotonic_ns": instant, "vmstat": row["vmstat"],
                            "host_available_bytes": row["available_bytes"],
                            "memory_psi_avg10": row["native_psi_avg10"], "cuda": [], "ollama": [],
                            **({"gpu_observation": row["gpu_observation"],
                               "compute_context_count": row["compute_contexts"],
                               "permitted_cuda_contexts": self.host.personal_device.baseline["contexts"]}
                               if "gpu_observation" in row else {})})
        samples.append(fresh)
        if on_sample is not None:
            for sample in samples:
                on_sample(sample)
        memory = [sample["host_available_bytes"] for sample in samples]
        return {"samples": samples, "host_available_bytes": min(memory),
                "host_available_spread_bytes": max(memory) - min(memory),
                "memory_psi_avg10": max(sample["memory_psi_avg10"] for sample in samples),
                "foreign_cuda_processes": [], "ollama_models": [], "blocking_vmstat_deltas": {},
                "disk_free_bytes": disk_usage(path).free, "snapshot_source": "continuous_and_native"}

    def preflight(self, check, *, cancelled, expires, save):
        """Ejecutar exclusivamente desde el precheck que precede al claim."""
        started = monotonic_ns()
        deadline = started + DEADLINE_NS

        def diagnostics(record, end=None):
            for name in ("pressure_events", "admission_events"):
                events = [row for row in getattr(self.window, name, ())
                          if started - DEADLINE_NS <= row["observed"]["monotonic_ns"]
                          and (end is None or row["observed"]["monotonic_ns"] <= end)]
                if events:
                    record[name] = events

        def blocked(record):
            # Se conserva el motivo del veto. Un cambio observado mientras se
            # esperaba no demuestra por sí solo la causa de ese veto.
            with self.lock:
                observed = getattr(self.window, "breaks", Counter()) - baseline
                diagnostics(record)
            if observed:
                record["observed_breaks"] = dict(observed)
            save(record)

        with self.lock:
            baseline = getattr(self.window, "breaks", Counter()).copy()
            ready = self._evidence()
            reused = ready is not None
            while (ready is None and not cancelled.is_set() and datetime.now(timezone.utc) < expires
                   and monotonic_ns() < deadline):
                # La espera corta conserva el tiempo de respuesta a cancelación.
                # Solo una muestra nueva puede completar la ventana pendiente.
                if self.sample_ready.wait(0.1):
                    ready = self._evidence()
        finished = monotonic_ns()
        waited = (finished - started) / 1e9
        if ready is None:
            blocked({"verdict": "blocked", "reason": "no_fresh_stability_window", "wait_seconds": waited})
            elapsed = finished >= deadline and not cancelled.is_set() and datetime.now(timezone.utc) < expires
            raise StabilityVeto("Sin ventana vigente de estabilidad antes del claim", window_wait_elapsed=elapsed)
        if cancelled.is_set() or datetime.now(timezone.utc) >= expires:
            blocked({"verdict": "blocked", "reason": "cancelled_or_expired_before_native_preflight",
                  "wait_seconds": waited})
            raise StabilityVeto("Preflight de estabilidad cancelado o caducado")
        native_started = monotonic_ns()
        try:
            proof = check()
        except StabilityVeto:
            blocked({"verdict": "blocked", "reason": "window_invalidated_during_preflight", "wait_seconds": waited,
                  "native_preflight_seconds": (monotonic_ns() - native_started) / 1e9})
            raise
        native_seconds = (monotonic_ns() - native_started) / 1e9
        with self.lock:
            self._collect()
            rows = self._evidence()
            observed = monotonic_ns()
            self.window.invalidate()
        if (rows is None or rows[-1]["lease_revision"] != ready[-1]["lease_revision"]
                or rows[0]["monotonic_ns"] > ready[-1]["monotonic_ns"]
                or cancelled.is_set() or datetime.now(timezone.utc) >= expires):
            blocked({"verdict": "blocked", "reason": "window_invalidated_during_preflight", "wait_seconds": waited,
                  "native_preflight_seconds": native_seconds})
            raise StabilityVeto("La ventana de estabilidad cambió durante el preflight", window_invalidated=True)
        record = {"verdict": "pass_clean", "reused": reused, "wait_seconds": waited,
                  "native_preflight_seconds": native_seconds,
                  "handoff_ns": observed, "samples": rows}
        with self.lock:
            diagnostics(record, observed)
        if isinstance(proof, dict) and "snapshot_source" in proof:
            record["native_snapshot_source"] = proof["snapshot_source"]
        save(record)
        boot, revision, owner = self._identity()
        if (owner or (boot, revision) != (rows[-1]["boot_id"], rows[-1]["lease_revision"])
                or monotonic_ns() - rows[-1]["monotonic_ns"] > CADENCE_NS
                or cancelled.is_set() or datetime.now(timezone.utc) >= expires):
            blocked({"verdict": "blocked", "reason": "window_invalidated_after_receipt",
                  "wait_seconds": waited, "native_preflight_seconds": native_seconds,
                  "invalidated_handoff_ns": observed})
            raise StabilityVeto("La ventana caducó al persistir el recibo de preflight", window_invalidated=True)
        return proof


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


@contextmanager
def watch_host_stability(host, lease):
    """Conserva una sola observación viva por controlador y raíz StageLease."""
    from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy

    with ComputeOccupancy() as occupancy, ContinuousStability(host, lease, occupancy) as monitor:
        yield monitor


@contextmanager
def handoff_preflight(monitor, supervisor, plan, approval, cancelled, directory, *,
                      window_attempts=2, wait_until=None):
    """El supervisor sigue adquiriendo el lock y ejecutando su preflight nativo."""
    if monitor is None:
        yield
        return
    if monitor.lease.root != supervisor.lease.root:
        raise ValueError("La ventana pertenece a otro StageLease")
    if window_attempts is not None and window_attempts < 1:
        raise ValueError("El preflight requiere al menos una ventana")
    key = plan["operation_sha256"]
    original = supervisor.worker.preflight
    require_window = getattr(supervisor.worker, "requires_continuous_stability", True) is not False
    use_snapshot = (require_window and getattr(monitor, "reuse_native_preflight", False)
                    and hasattr(supervisor.worker, "continuous_preflight_snapshot"))
    if use_snapshot:
        previous_snapshot = supervisor.worker.continuous_preflight_snapshot
        supervisor.worker.continuous_preflight_snapshot = monitor.native_preflight_snapshot
    expires = datetime.fromisoformat(approval["expires_at"])
    if wait_until is not None:
        expires = min(expires, wait_until)
    from src.tfg_phase0.dialogue_text_blocks import digest

    def record(data):
        atomic(directory / f"stability-{monotonic_ns()}.json",
               {**data, "operation_sha256": key, "plan_sha256": digest(plan)})

    def preflight(requested):
        if requested != plan:
            raise ValueError("Preflight de otra operación")
        if not require_window:
            if cancelled.is_set() or datetime.now(timezone.utc) >= expires:
                raise StabilityVeto("Preflight nativo cancelado o caducado")
            proof = original(requested)
            if cancelled.is_set() or datetime.now(timezone.utc) >= expires:
                raise StabilityVeto("Preflight nativo cancelado o caducado")
            return proof
        options = {"cancelled": cancelled, "expires": expires, "save": record}
        attempt = 0
        while True:
            attempt += 1
            try:
                return monitor.preflight(lambda: original(requested), **options)
            except StabilityVeto as error:
                if (attempt == window_attempts
                        or not (error.window_invalidated or error.window_wait_elapsed) or cancelled.is_set()
                        or datetime.now(timezone.utc) >= expires or monitor.lease.owner.exists()
                        or any((monitor.lease.root / f"{key}.{state}.json").exists()
                               for state in ("claim", "execution", "release"))):
                    raise

    supervisor.worker.preflight = preflight
    try:
        yield
    finally:
        supervisor.worker.preflight = original
        if use_snapshot:
            supervisor.worker.continuous_preflight_snapshot = previous_snapshot
        if (monitor.lease.root / f"{key}.claim.json").is_file():
            monitor.track_operation(key)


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
