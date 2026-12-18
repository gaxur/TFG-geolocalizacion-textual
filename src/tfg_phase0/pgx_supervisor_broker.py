"""Acopla los perfiles nativos del supervisor al intermediario registrado."""

from contextlib import contextmanager
import os
from pathlib import Path
from select import poll
from time import monotonic, monotonic_ns, sleep

from . import pgx_purpose as purpose
from .dq56_ordinary_gate import bind_worker, cgroup_path
from .pgx_container_inventory import pipeline_absent
from .pgx_launcher_client import LauncherClient
from .pgx_native_control_candidate import BrokeredPort as RestrictedHostPort, own_gpu_fds
from .pgx_native_session import bound_native_session
from .pgx_supervisor_dispatch import digest, must


class ScopedHostTelemetry:
    """Adapta los predicados DQ56 a conteos y al único worker registrado."""

    def __init__(self, host, inventory_socket, inventory_uid, occupancy, *, shared=None):
        self.host = host
        self.inventory_socket = Path(inventory_socket)
        self.inventory_uid = inventory_uid
        self.occupancy = occupancy
        self.shared = shared
        self.probe_models = None
        self.worker = None

    def unleased_atlas(self):
        if self.probe_models is not None:
            return self.probe_models()
        return [] if pipeline_absent(self.inventory_socket, telemetry_uid=self.inventory_uid) else ["atlas_unleased"]

    def clear(self):
        return self.unleased_atlas() == []

    def cuda_veto(self):
        if self.shared is not None:
            return [] if self.shared.idle(self.occupancy) else ["background_changed"]
        return ["aggregate_occupancy"] if self.occupancy.count() else []

    def register(self, identity, *, worker_pid=None):
        must(self.worker is None, "PGX_NATIVE_CGROUP_DIVERGENT")
        pid = identity["pid"] if worker_pid is None else worker_pid
        must(type(pid) is int and pid > 1, "PGX_NATIVE_CGROUP_DIVERGENT")
        fd = os.pidfd_open(pid)
        watcher = poll()
        try:
            watcher.register(fd)
            must(not watcher.poll(0), "PGX_NATIVE_CGROUP_DIVERGENT")
        except BaseException:
            os.close(fd)
            raise
        self.worker = (identity.copy(), fd, watcher, pid)

    def unregister(self, identity):
        if self.worker and self.worker[0] == identity:
            os.close(self.worker[1])
            self.worker = None

    def sample(self, group=None):
        row = dict(self.host.ProcSampleProvider().sample(target_pid=None, stage=None))
        must(set(self.host.COUNTERS) <= row["vmstat"].keys() and row["memory_psi_avg10"] >= 0,
             "PGX_HOST_MEMORY_TELEMETRY_INVALID")
        if self.shared is not None:
            from scripts.personal_shared_gpu import admitted
            observation = self.shared.read(self.occupancy)
            count = observation["contexts"]
            row.update(gpu_observation=observation, permitted_cuda_contexts=1,
                       gpu_permission_sha256=self.shared.seal)
        else:
            count = self.occupancy.count()
        own = False
        if self.worker and count == 1 + int(self.shared is not None):
            identity, _, watcher, pid = self.worker
            if group == identity["cgroup_path"] and not watcher.poll(0):
                try:
                    own = own_gpu_fds(group, self.host.CGROUPS, pid, alive=lambda: not watcher.poll(0))
                except (FileNotFoundError, ProcessLookupError):
                    pass
                if not own and self.shared is None:
                    count = self.occupancy.count()
        if self.shared is not None:
            if group is not None and self.worker is not None and self.worker[0]["cgroup_path"] == group:
                self.shared.check_time()
            ok = admitted(observation, self.shared.baseline, row["host_available_bytes"], worker=own)
            veto = [] if ok else ["background_changed"]
        else:
            veto = ["aggregate_occupancy"] if count > int(own) else []
        return {**row, "monotonic_ns": monotonic_ns(), "compute_context_count": count,
                "own_device_descriptors": own, "cuda": veto,
                "ollama": self.unleased_atlas()}

    @contextmanager
    def monitor(self, *, probe=False):
        # _stable y _memory_sample del puerto sellado conservan los mismos predicados.
        replacements = {"_sample": self.sample, "_cuda_pids": self.cuda_veto, "ollama_models": self.unleased_atlas,
                        "_other_pipeline_absent": self.clear}
        if probe:
            # La sonda local conserva las comprobaciones del operador de Ollama y pipelines.
            self.probe_models = self.host.ollama_models
            for key in ("ollama_models", "_other_pipeline_absent"):
                del replacements[key]
        if self.shared is not None:
            must(not hasattr(self.host, "personal_device"), "PGX_GPU_PERMISSION_DIVERGENT")
            # Interfaz de lectura de la ventana pasiva. No instala el adaptador personal.
            self.host.personal_device = self.shared
        originals = {name: getattr(self.host, name) for name in replacements}
        for name, value in replacements.items():
            setattr(self.host, name, value)
        try:
            yield
        finally:
            if self.shared is not None:
                del self.host.personal_device
            if probe:
                self.probe_models = None
            if self.worker:
                self.unregister(self.worker[0])
            for name, value in originals.items():
                setattr(self.host, name, value)


class BrokeredPort(RestrictedHostPort):
    scoped_telemetry = None
    native_profile = None

    def preflight(self, plan):
        self.verify_view(plan)
        if self.native_profile == "dq-question":
            must(self.supervised_close and not self.close_wrapper and "dq_supervised_close" in plan["files"],
                 "PGX_MOUNT_QUESTION_CLOSE_DIVERGENT")
        if self.scoped_telemetry and self.scoped_telemetry.shared is not None:
            self.scoped_telemetry.shared.check_time(plan["timeout_seconds"])
            must(0 < plan["cgroup_memory_max"] <= 32 * 2**30, "PGX_GPU_BUDGET_DIVERGENT")
        snapshot = super().preflight(plan)
        if check := getattr(self, "verify_memory_margin", None):
            check(snapshot)
        return snapshot

    def stop(self, identity):
        self.launcher.stop(identity)
        deadline = monotonic() + 21
        while self._stopping_processes(identity):
            must(monotonic() < deadline, "PGX_NATIVE_RELEASE_PENDING")
            sleep(1)

    def arm(self, identity):
        if self.scoped_telemetry.shared is not None:
            must(self.scoped_telemetry.shared.idle(self.scoped_telemetry.occupancy), "PGX_GPU_WINDOW_CLOSED")
        row = self._ours(identity)
        must(row["MainPID"] == str(identity["pid"]), "PGX_LAUNCH_UNIT_DIVERGENT")
        if self.native_profile == "dq-question":
            return self._arm_question(identity)
        self.scoped_telemetry.register(identity)
        return super().arm(identity)

    def _arm_question(self, identity):
        # La identidad exterior sigue siendo la de la unidad para parar y liberar.
        # Solo el hijo atestiguado puede justificar un contexto CUDA propio.
        host = self.host_probes
        telemetry = self.scoped_telemetry
        must(self.supervised_close and not self.close_wrapper
             and self.plan["operation_sha256"] == identity["operation_sha256"], "PGX_LAUNCH_UNIT_DIVERGENT")
        if telemetry.shared is not None:
            telemetry.shared.check_time(self.plan["timeout_seconds"])
        members = host.CGROUPS / cgroup_path(identity).relative_to("/") / "cgroup.procs"
        end = monotonic() + 2
        while len(members.read_text().split()) < 2 and monotonic() < end:
            sleep(.05)

        def verified_unit(name):
            must(name == identity["unit"], "PGX_LAUNCH_UNIT_DIVERGENT")
            return self._ours(identity)

        gate = bind_worker(identity, verified_unit, cgroups=host.CGROUPS)
        sample, verdict = self._monitor_memory(identity)
        if verdict["memory_guard"] != "OK":
            return
        must(not sample["cuda"] and not sample["ollama"] and
             (telemetry.shared is None or telemetry.shared.idle(telemetry.occupancy)), "PGX_GPU_WINDOW_CLOSED")
        telemetry.register(identity, worker_pid=gate["host_worker_pid"])
        try:
            must(bind_worker(identity, verified_unit, cgroups=host.CGROUPS) == gate
                 and not telemetry.worker[2].poll(0), "PGX_LAUNCH_UNIT_DIVERGENT")
            host.publish(self.control / "armed", host.native_bytes(gate))
        except BaseException:
            telemetry.unregister(identity)
            raise
        self.arm_failure = None

    def postflight(self, identity):
        try:
            return super().postflight(identity)
        finally:
            self.scoped_telemetry.unregister(identity)


def brokered_port_factory(configuration, host, scoped_telemetry, *, registry=None):
    keys = {"launcher_socket", "inventory_socket", "launcher_uid", "inventory_uid"}
    must(isinstance(configuration, dict) and configuration.keys() == keys,
         "PGX_INVALID_BROKER_CONFIG")
    sockets = {key: Path(configuration[key]) for key in ("launcher_socket", "inventory_socket")}
    must(all(value.is_absolute() for value in sockets.values())
         and all(type(configuration[key]) is int and configuration[key] >= 0
                 and configuration[key] != os.geteuid() for key in ("launcher_uid", "inventory_uid")),
         "PGX_INVALID_BROKER_CONFIG")

    def create(port_type, key, record, native_expected, *args, **kwargs):
        class ProtectedPort(BrokeredPort, port_type):
            pass

        scope = record["scope"]
        window = scoped_telemetry.shared
        if purpose.CAMPAIGN:
            must(window is not None and registry is not None and registry.authority_sha256 == window.scope_sha256,
                 "PGX_GPU_PERMISSION_DIVERGENT")
            expected = registry.authority_for(scope["session_id"], visual=scope["profile"] == "vlm-batch")
            must(record["approval"]["authority_sha256"] == expected, "PGX_GPU_PERMISSION_DIVERGENT")
        elif window is not None:
            must(record["approval"]["authority_sha256"] == window.scope_sha256, "PGX_GPU_PERMISSION_DIVERGENT")
        native = digest(native_expected)
        bound_native_session(scope["profile"], native_expected, scope["session_id"])
        must(key == digest(scope) and native == scope["native_operation_sha256"], "PGX_LAUNCH_PACKET_DIVERGENT")
        client = LauncherClient(sockets["launcher_socket"], launcher_uid=configuration["launcher_uid"],
                                session_id=scope["session_id"], operation_sha256=key,
                                native_id=native_expected["operation_id"], native_sha256=native)
        port = ProtectedPort(*args, **kwargs)
        port.bind_controls(launcher=client, inventory_socket=sockets["inventory_socket"],
                           inventory_uid=configuration["inventory_uid"], host=host)
        port.native_profile = scope["profile"]
        port.scoped_telemetry = scoped_telemetry
        return port

    return create
