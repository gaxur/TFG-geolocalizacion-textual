"""Canales acotados del supervisor Atlas candidato. Conserva el monitor DQ56."""

from contextlib import ExitStack
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
import stat
from time import monotonic, sleep

from .pgx_container_inventory import pipeline_absent
from .pgx_host_launch_policy import check_refinement_window, mount_document
from .pgx_native_session import bound_native_session
from .pgx_supervisor_dispatch import bounded_file, decode, digest, expiry, must, valid_session


def own_gpu_fds(group, cgroups, worker_pid, *, alive):
    """Comprueba los descriptores de un PID ya acreditado en su unidad Atlas."""
    path = Path(group)
    operation = path.name.removeprefix("atlas-dq56-").removesuffix(".service")
    must(path.is_absolute() and ".." not in path.parts and valid_session(operation)
         and path.name == f"atlas-dq56-{operation}.service", "PGX_NATIVE_CGROUP_DIVERGENT")
    members = cgroups / path.relative_to("/") / "cgroup.procs"
    if not alive() or worker_pid not in {int(pid) for pid in members.read_text().split()}:
        return False
    devices = {os.stat(path).st_rdev for path in ("/dev/nvidia0", "/dev/nvidia-uvm")}
    directory_flags = os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW
    with ExitStack() as opened:
        proc = os.open(f"/proc/{worker_pid}", os.O_PATH | directory_flags)
        opened.callback(os.close, proc)
        if not alive():
            return False
        with os.fdopen(os.open("cgroup", os.O_RDONLY | os.O_CLOEXEC, dir_fd=proc)) as membership:
            if membership.read().splitlines() != [f"0::{group}"]:
                return False
        fds = os.open("fd", os.O_RDONLY | directory_flags, dir_fd=proc)
        opened.callback(os.close, fds)
        observed = set()
        for fd in os.listdir(fds):
            try:
                info = os.stat(fd, dir_fd=fds)
            except FileNotFoundError:
                continue
            if stat.S_ISCHR(info.st_mode):
                observed.add(info.st_rdev)
    return alive() and devices <= observed and worker_pid in {int(pid) for pid in members.read_text().split()}


class BrokeredPort:
    """Mixin de los tres puertos. El supervisor carece de comandos de gestor de usuario."""

    continuous_preflight_snapshot = None

    def bind_controls(self, *, launcher, inventory_socket, inventory_uid, host):
        self.launcher = launcher
        self.inventory_socket = Path(inventory_socket)
        self.inventory_uid = inventory_uid
        self.host_probes = host

    def pipeline_absent(self):
        return pipeline_absent(self.inventory_socket, telemetry_uid=self.inventory_uid)

    def preflight(self, plan):
        must(plan == self.plan and not self.control.exists() and not self.output.exists(), "PGX_NATIVE_PREEXISTING")
        self.verify_packet()
        self.launcher.preflight()
        host = self.host_probes
        must((host.CGROUPS / "cgroup.controllers").is_file() and not host.ollama_models(),
             "PGX_NATIVE_RESOURCES_BUSY")
        collect = self.continuous_preflight_snapshot or host._stable
        snapshot = collect(self.output.parent)
        return {**snapshot, "exclusive_pipeline_checked": self.pipeline_absent(),
                "expected_operation_sha256": digest(self.fetch_expected()), "verified_plan_sha256": digest(plan)}

    def launch_registered(self, plan):
        must(plan == self.plan, "PGX_NATIVE_PLAN_DIVERGENT")
        identity = self.launcher.start()
        row = self._ours(identity)
        must(row["ActiveState"] == "active" and row["MainPID"] == str(identity["pid"])
             and self.host_probes._cgroup(identity["pid"]) == identity["cgroup_path"], "PGX_LAUNCH_UNIT_DIVERGENT")
        return identity

    def _ours(self, identity):
        return self.launcher.status(identity)

    def stop(self, identity):
        self.launcher.stop(identity)
        deadline = monotonic() + 21
        while self._ours(identity)["MainPID"] != "0":
            must(monotonic() < deadline, "PGX_NATIVE_RELEASE_PENDING")
            sleep(1)


class RegisteredPreflight:
    """Valida la identidad y aprobación antes de que el intermediario pruebe el aislamiento."""

    def __init__(self, registry, packets, *, packet_uid, probe):
        self.registry = registry
        self.packets = Path(packets)
        self.packet_uid = packet_uid
        self.probe = probe

    def resolve(self, session, key):
        request = {"action": "preflight", "session_id": session, "operation_sha256": key}
        record = self.registry.get(request)
        folder, expected, plan = registered_packet(record, session, key, self.packets, self.packet_uid)
        return expected["operation_id"], lambda: self.probe(record["scope"], folder, expected, plan)


def registered_packet(record, session, key, packets, packet_uid):
    scope, approval = record["scope"], record["approval"]
    must(digest(scope) == key and scope["session_id"] == session
         and approval["operation_sha256"] == key and approval["approved"] is True
         and type(approval["maximum_launches"]) is int and approval["maximum_launches"] == 1
         and datetime.now(timezone.utc) < expiry(approval["expires_at"]), "PGX_LAUNCH_NOT_REGISTERED")
    folder = packets / scope["native_operation_sha256"]
    must(folder.is_absolute() and folder.resolve(strict=True) == folder, "PGX_LAUNCH_PACKET_DIVERGENT")
    packet = decode(bounded_file(folder / "pending.json", packet_uid, limit=1024**2))
    expected, plan = packet["expected"], packet["plan"]
    bound_native_session(scope["profile"], expected, session)
    native_sha = digest(expected)
    must(valid_session(expected["operation_id"]) and native_sha == scope["native_operation_sha256"]
         and digest(plan) == scope["plan_sha256"] and plan["operation_sha256"] == native_sha,
         "PGX_LAUNCH_PACKET_DIVERGENT")
    return folder, expected, plan


def active_stagelease(root, native_sha, uid):
    """Exige el enlace vivo de StageLease con la reclamación de la propia operación."""
    info = root.lstat()
    must(root.is_absolute() and root.resolve(strict=True) == root and stat.S_ISDIR(info.st_mode)
         and info.st_uid == uid and stat.S_IMODE(info.st_mode) == 0o700, "PGX_LAUNCH_LEASE_DIVERGENT")
    owner = root / "owner.json"
    must(owner.is_file(), "PGX_LAUNCH_LEASE_DIVERGENT")
    fd = os.open(owner, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        claim = (root / f"{native_sha}.claim.json").lstat()
        must(stat.S_ISREG(info.st_mode) and info.st_uid == uid and stat.S_IMODE(info.st_mode) == 0o600
             and info.st_nlink == 2 and info.st_size <= 4096 and os.path.samestat(info, claim),
             "PGX_LAUNCH_LEASE_DIVERGENT")
        raw = stream.read(4097)
        must(len(raw) <= 4096 and os.path.samestat(info, owner.lstat()), "PGX_LAUNCH_LEASE_DIVERGENT")
    lease = decode(raw)
    must(isinstance(lease, dict) and lease.get("contract_version") == "atlas-dq-exclusive-stage-lease-v1"
         and valid_session(lease.get("lease_id")) and lease.get("operation_sha256") == native_sha,
         "PGX_LAUNCH_LEASE_DIVERGENT")
    return lease


class RegisteredLaunch:
    """Vincula el intermediario a la reserva, al montaje protegido y al único StageLease."""

    def __init__(self, registry, *, packets, packet_uid, lease_root, bootstrap, bootstrap_sha256,
                 caller_namespaces, probe):
        self.registry = registry
        self.packets = Path(packets)
        self.packet_uid = packet_uid
        self.lease_root = Path(lease_root)
        self.bootstrap = Path(bootstrap)
        self.bootstrap_sha256 = bootstrap_sha256
        self.caller_namespaces = caller_namespaces
        self.probe = probe

    def _resolve(self, action, session, key):
        request = {"action": action, "session_id": session, "operation_sha256": key}
        issued, reservation, mount = self.registry.reserved_launch(request)
        check_refinement_window(issued, reservation)
        record = issued["dispatch"]
        folder, expected, plan = registered_packet(record, session, key, self.packets, self.packet_uid)
        authorization = bounded_file(folder / "authorization.operator.json", self.packet_uid)
        must(sha256(authorization).hexdigest() == record["scope"]["native_approval_sha256"],
             "PGX_LAUNCH_NOT_REGISTERED")
        mount_document(issued, folder, mount, packet_uid=self.packet_uid)
        return issued, reservation, mount, folder, expected, plan

    def preflight(self, session, key):
        issued, _, mount, folder, expected, plan = self._resolve("preflight", session, key)
        scope = issued["dispatch"]["scope"]
        return expected["operation_id"], lambda: self.probe(scope, folder, expected, plan, mount)

    def launch(self, session, key):
        issued, reservation, mount, folder, expected, _ = self._resolve("submit", session, key)
        lease = active_stagelease(self.lease_root, digest(expected), self.packet_uid)
        recorded = decode(bounded_file(folder / "dq56-control" / "lease-claim.json", self.packet_uid, limit=4096))
        must(recorded == lease and lease.get("component") == expected.get("component")
             and lease.get("mode") == expected.get("mode") == "real", "PGX_LAUNCH_LEASE_DIVERGENT")
        context = {"packet": folder, "permitted_mount": mount, "packet_uid": self.packet_uid,
                   "bootstrap": self.bootstrap, "bootstrap_sha256": self.bootstrap_sha256,
                   "caller_namespaces": self.caller_namespaces, "native_expected": expected, "lease_claim": lease}
        return issued, reservation, context
