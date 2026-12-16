"""Comandos cerrados para el intermediario Atlas, separados del socket del supervisor."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import os
from pathlib import Path
import re
import stat

from .append_jsonl_checkpoint import canonical_bytes
from .pgx_derived_ledger import PROFILES, REFINEMENT_PROFILES
from .pgx_native_session import bound_native_session
from .pgx_supervisor_dispatch import (
    REFINEMENT_DISPATCH_PROFILES, bounded_file, decode, digest, expiry, must, valid_session, valid_sha,
)
from .pgx_trajectory_scope import REFINEMENT_WINDOW_SECONDS


NATIVE = {profile: (seconds, memory)
          for profile, seconds, memory in (PROFILES | REFINEMENT_PROFILES).values() if memory is not None}
NAMESPACES = ("mnt", "user", "net", "ipc")
CUDA_PROFILE = "atlas-tfg-cuda-v1"
DENY = ("accept accept4 connect getpeername getsockname getsockopt recv recvfrom recvmmsg "
        "recvmmsg_time64 recvmsg send sendmmsg sendmsg sendto shutdown socketcall socketpair "
        "io_uring_setup io_uring_enter io_uring_register")


def worker_namespace(profile):
    """DQ56 distingue la identidad del lanzador y el PID 1 que genera la pregunta."""
    return ("--pid", "--kill-child=SIGKILL", "--mount-proc") if profile == "dq-question" else ()


def launcher_request(value):
    """El IPC ofrece identidades, sin argumentos, rutas ni propiedades de systemd."""
    must(isinstance(value, dict) and value.keys() == {"action", "session_id", "operation_sha256"}
         and value["action"] in ("preflight", "launch", "status", "stop")
         and valid_session(value["session_id"]) and valid_sha(value["operation_sha256"]),
         "PGX_LAUNCH_REQUEST_INVALID")
    return value


def mount_document(issued, packet, permitted, *, packet_uid):
    """Contrasta la vista íntegra con la reconstrucción de confianza de la operación."""
    scope = issued["dispatch"]["scope"]
    path = packet / "mount.json"
    must(packet.is_absolute() and packet.resolve(strict=True) == packet
         and packet.name == scope["native_operation_sha256"], "PGX_LAUNCH_PACKET_DIVERGENT")
    raw = bounded_file(path, packet_uid, limit=4 * 1024**2)
    mount = decode(raw)
    must(sha256(raw).hexdigest() == scope["mount_sha256"] and canonical_bytes(mount) == canonical_bytes(permitted)
         and mount["operation_sha256"] == scope["native_operation_sha256"], "PGX_LAUNCH_MOUNT_DIVERGENT")
    return path


def trusted_bootstrap(path, fingerprint):
    if not path.is_absolute() or path.resolve(strict=True) != path:
        return False
    for parent in path.parents:
        info = parent.lstat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            return False
    return sha256(bounded_file(path, 0)).hexdigest() == fingerprint


def check_refinement_window(issued, reservation, *, now=None):
    scope = issued["dispatch"]["scope"]
    if scope["profile"] in REFINEMENT_DISPATCH_PROFILES:
        reserved_at = expiry(reservation["reserved_at"])
        latest_end = min(expiry(issued["dispatch"]["approval"]["expires_at"]),
                         reserved_at + timedelta(seconds=REFINEMENT_WINDOW_SECONDS))
        now = now or datetime.now(timezone.utc)
        must(reserved_at <= now and now + timedelta(seconds=scope["timeout_seconds"]) <= latest_end,
             "PGX_TRAJECTORY_WINDOW_EXPIRED")


def launch_argv(issued, reservation, *, packet, permitted_mount, packet_uid,
                bootstrap, bootstrap_sha256, caller_namespaces, native_expected, lease_claim, now=None):
    """Compila el único lanzamiento permitido. El intermediario fija todos estos parámetros."""
    dispatch = issued["dispatch"]
    scope = dispatch["scope"]
    op = issued["operation"]
    native_id = native_expected["operation_id"]
    approval = dispatch["approval"]
    now = now or datetime.now(timezone.utc)
    must(dispatch["approval"]["operation_sha256"] == digest(scope)
         and approval["authority_sha256"] == op["authorization_sha256"]
         and approval["approved"] is True and type(approval["maximum_launches"]) is int
         and approval["maximum_launches"] == 1 and now < expiry(approval["expires_at"])
         and issued["sha256"] == digest({key: value for key, value in issued.items() if key != "sha256"})
         and reservation["sha256"] == digest({key: value for key, value in reservation.items() if key != "sha256"})
         and reservation["issued_sha256"] == issued["sha256"]
         and scope["profile"] in NATIVE and valid_session(native_id), "PGX_LAUNCH_NOT_REGISTERED")
    seconds, memory = NATIVE[scope["profile"]]
    must(scope["timeout_seconds"] == seconds == op["budget"]["timeout_s"]
         and memory == op["budget"]["memory_bytes"] and scope["session_id"] == op["session_id"],
         "PGX_LAUNCH_BUDGET_DIVERGENT")
    check_refinement_window(issued, reservation, now=now)
    packet = Path(packet)
    mount = mount_document(issued, packet, permitted_mount, packet_uid=packet_uid)
    native_approval = bounded_file(packet / "authorization.operator.json", packet_uid)
    must(sha256(native_approval).hexdigest() == scope["native_approval_sha256"], "PGX_LAUNCH_NOT_REGISTERED")
    native_authority = decode(native_approval)["approved_sha256"]
    native_session = bound_native_session(scope["profile"], native_expected, scope["session_id"])
    must(digest(native_expected) == scope["native_operation_sha256"]
         and lease_claim["operation_sha256"] == scope["native_operation_sha256"]
         and lease_claim["session_id"] == native_session and lease_claim["operation_id"] == native_id
         and valid_sha(native_authority) and lease_claim["authorization_sha256"] == native_authority,
         "PGX_LAUNCH_LEASE_DIVERGENT")
    must(len(caller_namespaces) == len(NAMESPACES)
         and all(re.fullmatch(rf"{kind}:\[[1-9][0-9]*\]", name) for kind, name in zip(NAMESPACES, caller_namespaces)),
         "PGX_LAUNCH_NAMESPACES_INVALID")
    bootstrap = Path(bootstrap)
    must(trusted_bootstrap(bootstrap, bootstrap_sha256)
         and permitted_mount["bootstrap_sha256"] == bootstrap_sha256, "PGX_LAUNCH_BOOTSTRAP_DIVERGENT")
    control = packet / "dq56-control"
    must(control.resolve(strict=True) == control and control.is_dir() and control.stat().st_uid == packet_uid
         and stat.S_IMODE(control.stat().st_mode) == 0o700,
         "PGX_LAUNCH_CONTROL_DIVERGENT")
    log = control / "worker.log"
    if os.path.lexists(log):
        info = log.lstat()
        must(stat.S_ISREG(info.st_mode) and info.st_uid == packet_uid and info.st_nlink == 1
             and not info.st_mode & 0o077, "PGX_LAUNCH_CONTROL_DIVERGENT")
    unit = f"atlas-dq56-{native_id}.service"
    return (
        "/usr/bin/systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
        "--expand-environment=no", "--unit=" + unit, "--description=Atlas DQ56 " + scope["native_operation_sha256"],
        "--working-directory=/", "--property=KillMode=control-group", "--property=TimeoutStopSec=10s",
        "--property=Restart=no", "--property=UMask=0077", "--property=StandardInput=null",
        "--property=StandardError=inherit", "--property=StandardOutput=append:" + str(log),
        f"--property=RuntimeMaxSec={seconds}", f"--property=MemoryMax={memory}",
        *(("--property=MemorySwapMax=0",) if scope["profile"] == "ct2l-text" else ()),
        "--property=NoNewPrivileges=yes", "--property=SystemCallArchitectures=native",
        "--property=SystemCallErrorNumber=EPERM", "--property=SystemCallFilter=~" + DENY,
        "--", "/usr/bin/env", "-i", "PATH=/usr/bin:/bin", "/usr/bin/aa-exec", "-p",
        CUDA_PROFILE if permitted_mount["devices"] else "rootlesskit", "--",
        "/usr/bin/unshare", "--user", "--map-root-user", "--mount", "--net", "--ipc",
        *worker_namespace(scope["profile"]), "/usr/bin/python3",
        "-IB", str(bootstrap), str(mount), scope["mount_sha256"], *caller_namespaces,
    )


def verified_unit(native_id, operation_sha256, owned, current):
    """Restringe consultas y retirada a la identidad persistida de la propia unidad."""
    must(valid_session(native_id) and valid_sha(operation_sha256), "PGX_LAUNCH_REQUEST_INVALID")
    unit = f"atlas-dq56-{native_id}.service"
    cgroup = owned["cgroup_path"]
    must(owned["unit"] == unit and owned["operation_sha256"] == operation_sha256
         and re.fullmatch(r"[a-f0-9]{32}", owned["invocation_id"])
         and type(owned["pid"]) is int and owned["pid"] > 1
         and cgroup.startswith("/") and cgroup.endswith("/" + unit) and ".." not in Path(cgroup).parts
         and current["Description"] == "Atlas DQ56 " + operation_sha256
         and current["InvocationID"] == owned["invocation_id"]
         and current["ExecMainPID"] == str(owned["pid"]) and current["ControlGroup"] in ("", cgroup),
         "PGX_LAUNCH_UNIT_DIVERGENT")
    return unit
