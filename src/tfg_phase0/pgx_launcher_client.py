"""Supervisor-side client for the operation-bound Atlas launcher."""

import os
from pathlib import Path
import re
import socket
import stat

from .append_jsonl_checkpoint import canonical_bytes
from .pgx_host_launch_policy import launcher_request, verified_unit
from .pgx_supervisor_dispatch import LIMIT, decode, must, peer_uid, valid_session, valid_sha

IDENTITY_FIELDS = {"unit", "pid", "invocation_id", "cgroup_path", "operation_sha256"}
UNIT_FIELDS = {"MainPID", "ActiveState", "SubState", "Result", "ExecMainStatus",
               "ExecMainCode", "ExecMainPID", "InvocationID", "ControlGroup", "Description"}


class LauncherClient:
    """Bind the protected dispatch to a single native worker identity."""

    def __init__(self, endpoint, *, launcher_uid, session_id, operation_sha256,
                 native_id, native_sha256, timeout_seconds=10):
        self.endpoint = Path(endpoint)
        must(self.endpoint.is_absolute() and type(launcher_uid) is int and launcher_uid >= 0
             and launcher_uid != os.geteuid() and type(timeout_seconds) is int and 1 <= timeout_seconds <= 30
             and valid_session(native_id) and valid_sha(native_sha256), "PGX_INVALID_LAUNCHER_CLIENT")
        self.launcher_uid = launcher_uid
        self.timeout_seconds = timeout_seconds
        self.body = launcher_request({"action": "status", "session_id": session_id,
                                      "operation_sha256": operation_sha256})
        self.native_id = native_id
        self.native_sha256 = native_sha256

    def _exchange(self, action):
        body = launcher_request({**self.body, "action": action})
        info = self.endpoint.lstat()
        must(self.endpoint.parent.resolve(strict=True) == self.endpoint.parent
             and stat.S_ISSOCK(info.st_mode) and info.st_uid == self.launcher_uid
             and stat.S_IMODE(info.st_mode) == 0o660, "PGX_UNTRUSTED_LAUNCHER_SOCKET")
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(self.timeout_seconds)
            connection.connect(str(self.endpoint))
            must(peer_uid(connection) == self.launcher_uid, "PGX_LAUNCHER_PEER_MISMATCH")
            connection.sendall(canonical_bytes(body) + b"\n")
            with connection.makefile("rb") as stream:
                frame = stream.readline(LIMIT + 1)
        must(0 < len(frame) <= LIMIT and frame.endswith(b"\n"), "PGX_LAUNCHER_FRAME_INVALID")
        result = decode(frame)
        must(isinstance(result, dict), "PGX_LAUNCHER_FRAME_INVALID")
        if result.keys() == {"error"}:
            must(isinstance(result["error"], str) and result["error"].startswith("PGX_"),
                 "PGX_LAUNCHER_FRAME_INVALID")
            must(False, result["error"])
        return result

    def _identity(self, identity):
        unit = f"atlas-dq56-{self.native_id}.service"
        must(isinstance(identity, dict) and identity.keys() == IDENTITY_FIELDS
             and identity["unit"] == unit and identity["operation_sha256"] == self.native_sha256
             and type(identity["pid"]) is int and identity["pid"] > 1
             and isinstance(identity["invocation_id"], str)
             and re.fullmatch(r"[a-f0-9]{32}", identity["invocation_id"])
             and isinstance(identity["cgroup_path"], str)
             and identity["cgroup_path"].startswith("/") and identity["cgroup_path"].endswith("/" + unit)
             and ".." not in Path(identity["cgroup_path"]).parts, "PGX_LAUNCHER_IDENTITY_DIVERGENT")
        return identity

    def preflight(self):
        result = self._exchange("preflight")
        must(result == {"status": "PREFLIGHT_OK", "operation_sha256": self.body["operation_sha256"]},
             "PGX_LAUNCHER_RESPONSE_DIVERGENT")
        return result

    def start(self):
        result = self._exchange("launch")
        must(result.keys() == {"identity", "status"} and result["status"] == "STARTED",
             "PGX_LAUNCHER_RESPONSE_DIVERGENT")
        return self._identity(result["identity"])

    def _unit(self, result, identity):
        must(result.keys() == {"identity", "status", "unit"} and result["identity"] == identity
             and isinstance(result["unit"], dict) and result["unit"].keys() == UNIT_FIELDS
             and all(isinstance(value, str) for value in result["unit"].values()),
             "PGX_LAUNCHER_RESPONSE_DIVERGENT")
        row = result["unit"]
        verified_unit(self.native_id, self.native_sha256, identity, row)
        must((result["status"], row["MainPID"]) in {("EXITED", "0"), ("RUNNING", str(identity["pid"]))},
             "PGX_LAUNCHER_RESPONSE_DIVERGENT")
        return row

    def status(self, identity):
        identity = self._identity(identity)
        return self._unit(self._exchange("status"), identity)

    def stop(self, identity):
        if self.status(identity)["MainPID"] == "0":
            return
        result = self._exchange("stop")
        if result.get("status") == "STOP_REQUESTED":
            must(result == {"identity": identity, "status": "STOP_REQUESTED"}, "PGX_LAUNCHER_RESPONSE_DIVERGENT")
        else:
            must(self._unit(result, identity)["MainPID"] == "0", "PGX_LAUNCHER_RESPONSE_DIVERGENT")
