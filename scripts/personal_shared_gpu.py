"""Coexistencia acotada al desarrollo interactivo. No importa ni inicia CUDA."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from time import monotonic_ns

VERSION = "gb10-personal-compartida-v1"
GIB = 1024**3
MAX_BUDGET = 32 * GIB
MIN_AVAILABLE = MAX_BUDGET + 40 * GIB
MAX_BACKGROUND_MIB = 1024
DRIVER = "580.196.07"
METADATA = Path("/usr/share/nvidia") / f"nvidia-application-profiles-{DRIVER}-rc"
METADATA_SHA = "7c16f389dbc8ac73a863b00be49136bd0d85de47e6929d59d02fff72c953476b"
SOURCE_SHA = "1dd5e0d4d5d8fb293472405dc9f729b286df7dbbe5d8ea826a6225a7d31a307b"


def require(ok, text):
    if not ok:
        raise ValueError(text)


def driver_metadata():
    require(Path("/sys/module/nvidia/version").read_text().strip() == DRIVER
            and METADATA.resolve(strict=True) == METADATA and METADATA.stat().st_uid == 0
            and not METADATA.stat().st_mode & 0o022 and sha256(METADATA.read_bytes()).hexdigest() == METADATA_SHA,
            "Se necesita verificar el perfil del controlador GB10")
    return dict(driver=DRIVER, path=str(METADATA), sha256=METADATA_SHA)


def query(fields):
    # No pedir nombres, rutas, usuarios ni identificadores de procesos.
    return subprocess.check_output(
        ["/usr/bin/nvidia-smi", "--query-" + fields, "--format=csv,noheader,nounits"],
        text=True, timeout=1, stderr=subprocess.DEVNULL,
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"}).strip()


def measure(occupancy):
    start = monotonic_ns()
    before = occupancy.count()
    version, mode, gpu, bus = query("gpu=driver_version,compute_mode,utilization.gpu,utilization.memory").split(", ")
    values = sorted(int(value) for value in query("compute-apps=used_gpu_memory").splitlines())
    after = occupancy.count()
    gpu, bus = int(gpu), int(bus)
    require(before == after == len(values) and type(after) is int and min(values, default=0) >= 0
            and version == DRIVER and mode == "Default" and 0 <= gpu <= 100 and 0 <= bus <= 100
            and 0 <= monotonic_ns() - start <= 1_000_000_000, "Ocupación de GB10 no acreditada")
    return dict(version=VERSION, driver=version, mode=mode, contexts=after, memory_mib=values,
                gpu_pct=gpu, memory_pct=bus)


def background(reading):
    sizes = reading["memory_mib"]
    return (reading["version"] == VERSION and reading["driver"] == DRIVER and reading["mode"] == "Default"
            and type(reading["contexts"]) is int and reading["contexts"] == len(sizes)
            and (not sizes or (len(sizes) == 1 and type(sizes[0]) is int and 0 < sizes[0] <= MAX_BACKGROUND_MIB))
            and reading["gpu_pct"] == reading["memory_pct"] == 0)


def empty(occupancy):
    return occupancy.count() == 0


def admitted(reading, baseline, available, *, worker=False):
    """Verificar el fondo autorizado y, solo con evidencia propia, una asignación adicional."""
    if not background(baseline) or type(available) is not int:
        return False
    if (reading["version"], reading["driver"], reading["mode"]) != (VERSION, DRIVER, "Default"):
        return False
    allocations = list(reading["memory_mib"])
    if (type(reading["contexts"]) is not int or len(allocations) != reading["contexts"]
            or not all(type(v) is int and v >= 0 for v in allocations)
            or not all(type(reading[k]) is int and 0 <= reading[k] <= 100 for k in ("gpu_pct", "memory_pct"))):
        return False
    for size in baseline["memory_mib"]:
        if size not in allocations:
            return False
        allocations.remove(size)
    if worker and len(allocations) == 1:
        return allocations[0] <= MAX_BUDGET // 2**20 and available >= 40 * GIB
    return (not allocations and background(reading)
            and available >= (40 * GIB if worker or not baseline["contexts"] else MIN_AVAILABLE))


def available_bytes():
    return int(next(row.split()[1] for row in Path("/proc/meminfo").read_text().splitlines()
                    if row.startswith("MemAvailable:"))) * 1024


def probe():
    from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy
    try:
        driver_metadata()
        with ComputeOccupancy() as occupancy:
            row = measure(occupancy)
        if background(row) and admitted(row, row, available_bytes()):
            return row, None
        return None, ("La GPU está en uso o su ocupación supera el margen previsto."
                      if not background(row) else "Falta margen para compartir la memoria con la GPU.")
    except (ValueError, StopIteration, OSError, subprocess.SubprocessError, AttributeError):
        return None, "Aún no se ha podido comprobar el estado de la GPU."


def bootstrap(data):
    require(sha256(data).hexdigest() == SOURCE_SHA, "Montaje personal de origen divergente")
    old = b"usr/share/nvidia/nvidia-application-profiles-580.173.02-rc"
    require(data.count(old) == 1, "Metadatos NVIDIA ambiguos")
    out = data.replace(old, driver_metadata()["path"].lstrip("/").encode())
    compile(out, "pgx_mount_worker.py", "exec")
    return out


def configure(archive, header, case):
    """Derivar el montaje antes de materializar cualquier permiso de operación."""
    from types import FunctionType, SimpleNamespace
    permit = json.loads((case.parent / "permiso-personal.json").read_bytes())
    policy = header["gpu_policy"]
    require(header["ordinary_profile"] == permit["ordinary_profile"] == "exterior-interactivo-nativo-v9"
            and header["campaign_authorized"] is permit["campaign_authorized"] is False
            and header["ground_truth_used"] is permit["ground_truth_used"] is False
            and case.parent.name == "consulta-personal-8080-" + permit["start"]["id"]
            and header["slots"][0]["id"] == permit["start"]["id"] and permit["start"]["mode"] == "normal"
            and policy == permit["gpu_policy"] and policy["version"] == VERSION and background(policy["baseline"])
            and policy["metadata"] == driver_metadata() and sha256(Path(__file__).read_bytes()).hexdigest()
            == policy["implementation"]["sha256"], "Política fuera del ámbito personal")
    original = archive["configure"]
    old_wire = original.__globals__["recovered"].wire
    successor = header["personal_bootstrap"]

    def wire(scope):
        parent = scope["successor"]["bootstrap"]
        require(parent["sha256"] == SOURCE_SHA and Path(successor["path"]) == case / "pgx_mount_worker.py"
                and bootstrap(Path(parent["path"]).read_bytes()) == Path(successor["path"]).read_bytes(),
                "El montaje no corresponde al controlador verificado")
        scope["successor"]["bootstrap"] = successor
        old_wire(scope)

    adapted = FunctionType(original.__code__, {**original.__globals__, "recovered": SimpleNamespace(wire=wire)})
    scope = adapted()
    context = archive["qwen_e0"].__globals__
    packet = context["plan_packet"]

    def prepare(directory, expected, plan, mounts, profile, deadline, **options):
        require(mounts["bootstrap_sha256"] == SOURCE_SHA and profile in ("ct2l-text", "qwen-text")
                and 0 < plan["cgroup_memory_max"] <= MAX_BUDGET, "Presupuesto o montaje divergente")
        return packet(directory, expected, plan, {**mounts, "bootstrap_sha256": successor["sha256"]},
                      profile, deadline, **options)
    context["plan_packet"] = prepare
    return scope


def quiet_pageins(snap, counters, *, remaining=65536):
    """Solo permiten repetir la observación. Nunca convierten el preflight en conforme."""
    rows = snap["samples"]
    if (len(rows) != 5 or set(snap["blocking_vmstat_deltas"]) != {"pswpin"}
            or snap["host_available_bytes"] < MIN_AVAILABLE or snap["memory_psi_avg10"] != 0
            or snap["foreign_cuda_processes"] or snap["ollama_models"]):
        return False
    total = 0
    for a, b in zip(rows, rows[1:]):
        if not 0 < b["monotonic_ns"] - a["monotonic_ns"] <= 3_000_000_000:
            return False
        if any(b["vmstat"][k] != a["vmstat"][k] for k in counters if k != "pswpin"):
            return False
        pages = b["vmstat"]["pswpin"] - a["vmstat"]["pswpin"]
        if pages < 0 or b["swap_used_bytes"] > a["swap_used_bytes"]:
            return False
        total += pages * os.sysconf("SC_PAGE_SIZE")
    return (0 < total <= remaining
            and snap["blocking_vmstat_deltas"]["pswpin"] * os.sysconf("SC_PAGE_SIZE") == total)


def native_check(original, port, plan, end, host):
    """Reobservar antes de StageLease sin volver a llamar a run ni a start."""
    started = monotonic_ns()
    key = plan["operation_sha256"]
    result = original(port, plan)
    for attempt in range(1, 4):
        if not (result.get("exclusive_pipeline_checked") is True
                and result.get("expected_operation_sha256") == key
                and result.get("verified_plan_sha256") == host.digest(plan)
                and result["disk_free_bytes"] >= host.POLICY.minimum_disk_free_bytes
                and quiet_pageins(result, host.COUNTERS)):
            return result
        record = dict(operation_sha256=key, attempt=attempt, observation=result, policy=VERSION)
        path = port.packet.parent.parent / f"espera-preflight-{key}-{monotonic_ns()}.json"
        with path.open("xb") as file:
            file.write(host.native_bytes(record))
        cancel = getattr(port, "cancelled", None)
        root = port.lease.root
        if (os.path.lexists(port.lease.owner) or any(os.path.lexists(root / f"{key}.{kind}.json")
                for kind in ("claim", "execution", "release")) or port.control.exists() or port.output.exists()
                or monotonic_ns() - started > 45_000_000_000
                or (end - datetime.now(timezone.utc)).total_seconds() < 12
                or (cancel is not None and (cancel.is_set() if hasattr(cancel, "is_set") else cancel()))):
            return result
        prior = result["samples"][-1]
        result = original(port, plan)
        first = result["samples"][0]
        if (host._delta(prior, first) or first["swap_used_bytes"] > prior["swap_used_bytes"]
                or not 0 < first["monotonic_ns"] - prior["monotonic_ns"] <= 3_000_000_000):
            return record["observation"]
    return result


class SharedDevice:
    """Usa contadores agregados del host y descriptores del único trabajador propio."""

    def __init__(self, host, baseline):
        require(background(baseline), "Fondo GPU inválido")
        self.host = host
        self.baseline = baseline
        self.ollama = host.ollama_models

    def idle(self, occupancy):
        return admitted(measure(occupancy), self.baseline, available_bytes())

    def ready(self):
        from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy
        with ComputeOccupancy() as occupancy:
            return self.idle(occupancy)

    def cuda_veto(self):
        return [] if self.ready() else ["cuda_outside_personal_policy"]

    def sample(self, group=None, *, occupancy=None, targets=None):
        from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy
        from src.tfg_phase0.pgx_native_control_candidate import own_gpu_fds

        if occupancy is None:
            with ComputeOccupancy() as handle:
                return self.sample(group, occupancy=handle)
        host = self.host
        row = dict(host.ProcSampleProvider().sample(target_pid=None, stage=None))
        require(all(key in row["vmstat"] for key in host.COUNTERS), "Telemetría global incompleta")
        target = (targets or {}).get(group)
        initial = occupancy.count()
        for attempt in range(2):
            try:
                reading = measure(occupancy)
            except ValueError:
                if attempt:
                    raise
                continue
            own = False
            alive = None
            if target:
                pid, _, watcher = target
                alive = not watcher.poll(0)
                if alive and reading["contexts"] == self.baseline["contexts"] + 1:
                    try:
                        own = own_gpu_fds(group, host.CGROUPS, pid, alive=lambda: not watcher.poll(0))
                    except (FileNotFoundError, ProcessLookupError):
                        pass
                alive = not watcher.poll(0)
                if not own and reading["contexts"] > self.baseline["contexts"] and attempt == 0:
                    continue
            break
        ok = admitted(reading, self.baseline, row["host_available_bytes"], worker=bool(own and alive))
        row.update(monotonic_ns=monotonic_ns(), compute_context_count=reading["contexts"],
                   own_device_descriptors=bool(own), own_worker_alive=alive,
                   initial_compute_context_count=initial, gpu_observation=reading,
                   permitted_cuda_contexts=self.baseline["contexts"],
                   cuda=[] if ok else ["cuda_outside_personal_policy"], ollama=self.ollama())
        return row

    def read(self, occupancy):
        return measure(occupancy)

    def accepts(self, sample):
        value = sample.get("gpu_observation")
        return (isinstance(value, dict) and type(sample["compute_contexts"]) is int
                and value.get("contexts") == sample["compute_contexts"]
                and admitted(value, self.baseline, sample["available_bytes"]))

    def install(self):
        host = self.host
        require(hasattr(host, "ordinary_budget") and not hasattr(host, "personal_device"),
                "No se puede compartir la GPU en este proceso")
        host.personal_device = self
        host.personal_pagein_observation = quiet_pageins
        # También se comprueba la GPU antes y después de la revisión CPU.
        host._sample = self.sample
        host._cuda_pids = self.cuda_veto
        host._other_pipeline_absent = self.project_idle

    def project_idle(self):
        flag = subprocess.check_output(
            ["/usr/bin/docker", "ps", "-q", "--filter", "label=org.atlas-tfg.accelerator=unleased"],
            stderr=subprocess.DEVNULL, timeout=3)
        return not flag.strip() and self.ready()

    @contextmanager
    def controlled_host(self, occupancy, end, *, mounted_worker=True, cpu=False):
        """Mantener la barrera de arranque, el namespace y el pidfd de la operación propia."""
        from select import poll
        from time import monotonic, sleep
        from scripts import pgx_native_qwen as qwen
        from src.tfg_phase0.dq56_ordinary_gate import bind_worker

        host = self.host
        argv = qwen.mounted_argv
        original = host._sample, host._cuda_pids, host._other_pipeline_absent, host.GB10HostPort.arm
        workers = {}

        def idle():
            return datetime.now(timezone.utc) < end and self.idle(occupancy)

        def sample(group=None):
            return self.sample(group, occupancy=occupancy, targets={} if cpu else workers)

        def private_argv(document, fingerprint):
            command = argv(document, fingerprint)
            position = command.index("--ipc") + 1
            return [*command[:position], "--pid", "--kill-child=SIGKILL", "--mount-proc", *command[position:]]

        def track(identity, pid):
            fd = os.pidfd_open(pid)
            watcher = poll()
            watcher.register(fd)
            workers[identity["cgroup_path"]] = pid, fd, watcher
            require(not watcher.poll(0), "El PID propio terminó antes de abrir el gate")

        def arm(port, identity):
            port._ours(identity)
            require(0 < port.plan["cgroup_memory_max"] <= MAX_BUDGET and idle(),
                    "Presupuesto o disponibilidad de GB10 divergente")
            members = host.CGROUPS / identity["cgroup_path"].lstrip("/") / "cgroup.procs"
            if not mounted_worker:
                pid = identity["pid"]
                require({int(row) for row in members.read_text().split()} == {pid}
                        and host._cgroup(pid) == identity["cgroup_path"], "Unidad de refinamiento divergente")
                track(identity, pid)
                return original[-1](port, identity)
            wrapped = port.close_wrapper
            deadline = monotonic() + 2
            while len(members.read_text().split()) < (3 if wrapped else 2) and monotonic() < deadline:
                sleep(.05)
            gate = bind_worker(identity, host._unit, wrapped=wrapped)
            snapshot, guard = port._monitor_memory(identity)
            if guard["memory_guard"] == "OK":
                require(not snapshot["cuda"] and not snapshot["ollama"] and idle(),
                        "Cambió la disponibilidad antes de abrir el gate")
                track(identity, gate["host_worker_pid"])
                host.publish(port.control / "armed", host.native_bytes(gate))
                port.arm_failure = None

        native = host.GB10HostPort.preflight
        host.GB10HostPort.preflight = lambda port, plan: native_check(native, port, plan, end, host)
        host._sample = sample
        host._cuda_pids = lambda: [] if idle() else ["cuda_outside_personal_policy"]
        host._other_pipeline_absent = lambda: datetime.now(timezone.utc) < end and self.project_idle()
        host.GB10HostPort.arm = arm
        if mounted_worker:
            qwen.mounted_argv = private_argv
        try:
            yield
        finally:
            host._sample, host._cuda_pids, host._other_pipeline_absent, host.GB10HostPort.arm = original
            host.GB10HostPort.preflight = native
            qwen.mounted_argv = argv
            for _, fd, _ in workers.values():
                os.close(fd)


def install(host, scope, case):
    permit = json.loads((case.parent / "permiso-personal.json").read_bytes())
    policy = scope["gpu_policy"]
    require(scope["ordinary_profile"] == permit["ordinary_profile"] == "exterior-interactivo-nativo-v9"
            and scope["campaign_authorized"] is permit["campaign_authorized"] is False
            and scope["ground_truth_used"] is permit["ground_truth_used"] is False
            and case.parent.name == "consulta-personal-8080-" + scope["slots"][0]["id"]
            and policy == permit["gpu_policy"] and policy["version"] == VERSION
            and policy["metadata"] == driver_metadata()
            and sha256(Path(__file__).read_bytes()).hexdigest() == policy["implementation"]["sha256"],
            "El gestor de la GPU requiere un expediente personal nuevo")
    device = SharedDevice(host, policy["baseline"])
    device.install()
    return device
