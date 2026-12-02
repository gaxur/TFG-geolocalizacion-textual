"""Intermediario con reserva durable para el lanzador Atlas."""

import os
from pathlib import Path
import re
import select
import socket
import stat
import struct

from .append_jsonl_checkpoint import checkpoint_writer_lock, finalize_json_atomic
from .pgx_host_launch_policy import launch_argv, launcher_request, verified_unit
from .pgx_supervisor_dispatch import bounded_file, decode, digest, must, serve, valid_session


SO_PEERPIDFD = getattr(socket, "SO_PEERPIDFD", 77)
SUPERVISOR_CGROUP = "/system.slice/atlas-tfg-supervisor.service"


def supervisor_peer(connection, expected_cgroup):
    """Requiere que el interlocutor vivo pertenezca a la unidad de sistema esperada."""
    try:
        pid, _, _ = struct.unpack("3i", connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        pidfd, = struct.unpack("i", connection.getsockopt(socket.SOL_SOCKET, SO_PEERPIDFD, 4))
    except OSError:
        return False
    try:
        poll = select.poll()
        poll.register(pidfd, select.POLLIN)
        if pid < 2 or poll.poll(0):
            return False
        members = Path(f"/proc/{pid}/cgroup").read_text().splitlines()
        return members == [f"0::{expected_cgroup}"] and not poll.poll(0)
    except OSError:
        return False
    finally:
        os.close(pidfd)


def serve_launcher(path, supervisor_uid, launcher):
    def authorize(connection):
        return supervisor_peer(connection, SUPERVISOR_CGROUP)

    serve(path, supervisor_uid, launcher, authorize_peer=authorize)


class RestrictedLauncher:
    """Ejecuta la política de lanzamiento contra un registro y un gestor de confianza."""

    def __init__(self, state, *, resolve_launch, launch, inspect, signal, resolve_preflight=None):
        self.state = Path(state)
        info = self.state.lstat()
        must(self.state.is_absolute() and self.state.resolve(strict=True) == self.state
             and stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
             and stat.S_IMODE(info.st_mode) == 0o700, "PGX_UNTRUSTED_LAUNCH_STATE")
        self.resolve_launch, self.launch, self.inspect, self.signal = resolve_launch, launch, inspect, signal
        self.resolve_preflight = resolve_preflight

    @staticmethod
    def _read(path):
        return decode(bounded_file(path, os.geteuid())) if os.path.lexists(path) else None

    def handle(self, value):
        request = launcher_request(value)
        key, session, action = (request[field] for field in ("operation_sha256", "session_id", "action"))
        intent_path = self.state / f"{key}.launch.json"
        identity_path = self.state / f"{key}.identity.json"
        with checkpoint_writer_lock(intent_path):
            intent, identity = self._read(intent_path), self._read(identity_path)
            if intent is not None:
                must(intent["session_id"] == session and intent["dispatch_sha256"] == key,
                     "PGX_LAUNCH_SESSION_DIVERGENT")
            if action == "preflight":
                must(intent is None and identity is None and self.resolve_preflight is not None,
                     "PGX_LAUNCH_PREFLIGHT_UNAVAILABLE")
                native_id, probe = self.resolve_preflight(session, key)
                must(valid_session(native_id), "PGX_NATIVE_SESSION_DIVERGENT")
                unit = f"atlas-dq56-{native_id}.service"
                must(self.inspect(unit)["LoadState"] == "not-found", "PGX_LAUNCH_UNIT_PREEXISTS")
                must(probe() is True, "PGX_LAUNCH_ISOLATION_UNVERIFIED")
                return {"status": "PREFLIGHT_OK", "operation_sha256": key}
            if action != "launch":
                must(intent is not None and identity is not None, "PGX_LAUNCH_OUTCOME_UNKNOWN")
                return self._owned(action, intent, identity)
            must(intent is None and identity is None, "PGX_LAUNCH_CONSUMED")
            issued, reservation, context = self.resolve_launch(session, key)
            scope = issued["dispatch"]["scope"]
            must(digest(scope) == key and scope["session_id"] == session,
                 "PGX_LAUNCH_SESSION_DIVERGENT")
            command = launch_argv(issued, reservation, **context)
            native_id = context["native_expected"]["operation_id"]
            unit = f"atlas-dq56-{native_id}.service"
            must(self.inspect(unit)["LoadState"] == "not-found", "PGX_LAUNCH_UNIT_PREEXISTS")
            intent = {
                "session_id": session,
                "dispatch_sha256": key,
                "native_sha256": scope["native_operation_sha256"],
                "native_id": native_id,
                "unit": unit,
                "issued_sha256": issued["sha256"],
                "reservation_sha256": reservation["sha256"],
            }
            # Un fallo entre el arranque y el recibo deja la operación consumida.
            finalize_json_atomic(output_path=intent_path, document=intent)
            self.launch(command)
            row = self.inspect(unit)
            pid = row["MainPID"]
            must(type(pid) is str and re.fullmatch(r"[1-9][0-9]*", pid),
                 "PGX_LAUNCH_OUTCOME_UNKNOWN")
            identity = {
                "unit": unit,
                "pid": int(pid),
                "invocation_id": row["InvocationID"],
                "cgroup_path": row["ControlGroup"],
                "operation_sha256": intent["native_sha256"],
            }
            verified_unit(native_id, intent["native_sha256"], identity, row)
            must(row["ActiveState"] == "active" and row["ControlGroup"], "PGX_LAUNCH_OUTCOME_UNKNOWN")
            finalize_json_atomic(output_path=identity_path, document=identity)
            return {"identity": identity, "status": "STARTED"}

    def _owned(self, action, intent, identity):
        row = self.inspect(intent["unit"])
        unit = verified_unit(intent["native_id"], intent["native_sha256"], identity, row)
        must(row["MainPID"] in ("0", str(identity["pid"])), "PGX_LAUNCH_UNIT_DIVERGENT")
        if action == "stop" and row["MainPID"] != "0":
            self.signal(unit, identity)
            return {"identity": identity, "status": "STOP_REQUESTED"}
        state = "EXITED" if row["MainPID"] == "0" else "RUNNING"
        return {
            "identity": identity,
            "status": state,
            "unit": {name: row[name] for name in (
                "MainPID", "ActiveState", "SubState", "Result", "ExecMainStatus",
                "ExecMainCode", "ExecMainPID", "InvocationID", "ControlGroup", "Description",
            )},
        }
