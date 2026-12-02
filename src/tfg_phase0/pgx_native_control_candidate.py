"""Canales acotados del supervisor Atlas candidato. Conserva el monitor DQ56."""

from datetime import datetime, timezone
from pathlib import Path
from time import monotonic, sleep

from .pgx_container_inventory import pipeline_absent
from .pgx_native_session import bound_native_session
from .pgx_supervisor_dispatch import bounded_file, decode, digest, expiry, must, valid_session


PIPELINE_WORKERS = (b"run_dq_pilot17_generic_worker.py", b"run_dq_pilot20_resident_worker.py",
                    b"qwen_e0_worker.py", b"exhaustive_ct2l_worker.py")


def historical_pipeline_absent(proc=Path("/proc")):
    for path in proc.glob("[0-9]*/cmdline"):
        try:
            arguments = path.read_bytes().split(b"\0")[1:]
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        if any(argument.endswith(PIPELINE_WORKERS) for argument in arguments):
            return False
    return True


class BrokeredPort:
    """Mixin de los tres puertos. El supervisor carece de comandos de gestor de usuario."""

    def bind_controls(self, *, launcher, inventory_socket, inventory_uid, host):
        self.launcher = launcher
        self.inventory_socket = Path(inventory_socket)
        self.inventory_uid = inventory_uid
        self.host_probes = host

    def pipeline_absent(self):
        return pipeline_absent(self.inventory_socket, telemetry_uid=self.inventory_uid) and historical_pipeline_absent()

    def preflight(self, plan):
        must(plan == self.plan and not self.control.exists() and not self.output.exists(), "PGX_NATIVE_PREEXISTING")
        self.verify_packet()
        self.launcher.preflight()
        host = self.host_probes
        must((host.CGROUPS / "cgroup.controllers").is_file() and not host.ollama_models(),
             "PGX_NATIVE_RESOURCES_BUSY")
        snapshot = host._stable(self.output.parent)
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
        scope, approval = record["scope"], record["approval"]
        must(digest(scope) == key and scope["session_id"] == session
             and approval["operation_sha256"] == key and approval["approved"] is True
             and type(approval["maximum_launches"]) is int and approval["maximum_launches"] == 1
             and datetime.now(timezone.utc) < expiry(approval["expires_at"]), "PGX_LAUNCH_NOT_REGISTERED")
        folder = self.packets / scope["native_operation_sha256"]
        must(folder.is_absolute() and folder.resolve(strict=True) == folder, "PGX_LAUNCH_PACKET_DIVERGENT")
        packet = decode(bounded_file(folder / "pending.json", self.packet_uid, limit=1024**2))
        expected, plan = packet["expected"], packet["plan"]
        bound_native_session(scope["profile"], expected, session)
        native_id = expected["operation_id"]
        must(valid_session(native_id) and digest(expected) == scope["native_operation_sha256"]
             and digest(plan) == scope["plan_sha256"] and plan["operation_sha256"] == digest(expected),
             "PGX_LAUNCH_PACKET_DIVERGENT")
        return native_id, lambda: self.probe(scope, folder, expected, plan)
