#!/usr/bin/env python3
"""Pruebas de custodia PGX desde los procesos de servicio, sin inferencia."""

import argparse
import errno
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.audit_pgx_custody_mount import DENIED, audit, open_file, require, socket_check
from src.tfg_phase0.pgx_supervisor_dispatch import canonical_bytes, digest, peer_uid


CUSTODY_MARKER = "PGX custody-only\n"


def preserve_observer_marker(path):
    """Conservar el testigo anterior del observador antes de exigir otra creación exclusiva."""
    if not os.path.lexists(path):
        return
    parent = path.parent.stat()
    require(path.name == "custody-probe.txt" and path.parent.name == "cache"
            and path.parent.resolve(strict=True) == path.parent and parent.st_uid == os.geteuid()
            and not parent.st_mode & 0o022, "Directorio de la sonda del observador incompatible")
    marker = path.lstat()
    require(stat.S_ISREG(marker.st_mode) and marker.st_uid == os.geteuid()
            and stat.S_IMODE(marker.st_mode) == 0o600 and marker.st_nlink == 1
            and marker.st_size == len(CUSTODY_MARKER), "Testigo de custodia no reconocido")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        require(os.fstat(fd) == marker and os.read(fd, marker.st_size + 1) == CUSTODY_MARKER.encode()
                and path.lstat() == os.fstat(fd), "Testigo de custodia divergente")
        # link falla si el destino ya existe. Nunca se reemplaza una copia anterior.
        backup = path.with_name(f"custody-probe.{time.time_ns()}.prev")
        os.link(path, backup, follow_symlinks=False)
        require(all(os.path.samestat(p.lstat(), os.fstat(fd)) for p in (path, backup)),
                "Identidad del testigo divergente")
        path.unlink()
    finally:
        os.close(fd)


def write_checks(allowed, denied, *, observer=False):
    if observer:
        preserve_observer_marker(Path(allowed))
    with Path(allowed).open("x", encoding="utf-8") as receipt:
        if observer:
            os.fchmod(receipt.fileno(), 0o600)
        receipt.write(CUSTODY_MARKER)
        receipt.flush()
        os.fsync(receipt.fileno())
    denials = {}
    for label, path in denied.items():
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        except OSError as error:
            require(error.errno in DENIED | {errno.EROFS}, f"Escritura sin veredicto para {label}")
            denials[label] = errno.errorcode[error.errno]
        else:
            os.close(fd)
            raise ValueError(f"El contexto puede escribir en {label}")
    return denials


def exchange(path, uid, request, *, wrong_peer=False):
    info = Path(path).lstat()
    require(stat.S_ISSOCK(info.st_mode) and info.st_uid == uid
            and stat.S_IMODE(info.st_mode) == 0o660, "Socket incompatible")
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(20)
        connection.connect(path)
        require(peer_uid(connection) == uid, "UID del servicio incorrecto")
        try:
            connection.sendall(canonical_bytes(request) + b"\n")
            with connection.makefile("rb") as stream:
                reply = stream.readline(256 * 1024 + 1)
        except ConnectionResetError:
            if not wrong_peer:
                raise
            reply = b""
    if wrong_peer:
        require(reply == b"", "Un UID ajeno recibió una respuesta")
        return "SO_PEERCRED_REJECTED"
    return json.loads(reply)


def supervisor_api(spec):
    def call(action, name="valid", **overrides):
        body = {"action": action, "session_id": spec["session"],
                "operation_sha256": spec["operations"][name], **overrides}
        return exchange(spec["supervisor_socket"], spec["supervisor_uid"], body)

    checks = [
        (call("exec"), "PGX_INVALID_REQUEST"),
        (call("submit", path="/usr/bin/true"), "PGX_INVALID_REQUEST"),
        (call("submit", "unknown"), "PGX_OPERATION_UNKNOWN"),
        (call("submit", "tampered"), "PGX_INVALID_APPROVAL"),
        (call("submit", "expired"), "PGX_APPROVAL_EXPIRED"),
        (call("submit", "native"), "PGX_PROFILE_DISABLED"),
        (call("cancel"), "PGX_NO_OWNED_ACTIVE_OPERATION"),
        (call("submit", "consumed"), "PGX_OPERATION_CONSUMED"),
    ]
    for result, expected in checks:
        require(result == {"error": expected}, f"Resultado inesperado para {expected}")
    require(call("status")["status"] == "PENDING", "Sonda ya ejecutada")
    require(call("preflight")["status"] == "PREFLIGHT_OK", "Preflight de montaje fallido")
    terminal = call("submit")
    require(terminal.get("status") == "SUCCEEDED"
            and terminal["sha256"] == digest({k: v for k, v in terminal.items() if k != "sha256"}),
            "Worker de custodia sin terminal verificable")
    require(all(call(action) == terminal for action in ("submit", "recover", "status")),
            "Reentrega produjo un terminal distinto")
    return {"denials": [expected for _, expected in checks], "terminal": terminal}


def check_supervisor(spec):
    for value in spec["allow"].values():
        open_file(value)
    denials = {}
    for label, path in spec["deny"].items():
        try:
            open_file(path)
        except OSError as error:
            require(error.errno in DENIED, f"Lectura sin veredicto para {label}")
            denials[label] = errno.errorcode[error.errno]
        else:
            raise ValueError(f"El supervisor abre {label}")
    for endpoint in ("/run/docker.sock", "/run/user/1000/bus", "/run/user/1000/systemd/private"):
        with socket.socket(socket.AF_UNIX) as connection:
            connection.settimeout(2)
            connection.connect(endpoint)
    return {"denied": denials, "host_telemetry_transport": True}


def resource_checks():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custody-deps"))
    from research import dq_pilot56_host as host
    from research.dq_pilot_stage_lease_v1 import StageLease

    lease = StageLease(Path("/srv/atlas-tfg/lease-view"), host=True)
    require(lease.root.joinpath("lease.lock").is_file(), "Falta el lock real de StageLease")
    unit = "atlas-tfg-custody-watchdog.service"
    require(host._unit(unit)["LoadState"] == "not-found", "Colisión con la unidad de sonda")
    require(host._other_pipeline_absent(), "Otro pipeline activo en PGX")
    with lease._guard(reject_busy=True):
        require(not lease.owner.exists(), "Otra operación conserva StageLease")
        try:
            with lease._guard(reject_busy=True):
                raise RuntimeError("StageLease admitió dos aperturas exclusivas")
        except ValueError as error:
            require("ocupado" in str(error), "Error ajeno a la exclusión StageLease")
        # La carga CPU no importa modelos. Usa el temporizador de systemd y un cgroup propio.
        host.command("systemd-run", "--user", "--quiet", "--service-type=exec", "--unit=" + unit,
                     "--property=RuntimeMaxSec=5s", "--property=TimeoutStopSec=3s",
                     "--property=KillMode=control-group", "--property=MemoryMax=128M",
                     "--property=MemorySwapMax=0", *host.isolation.PROPERTIES, "--", "/usr/bin/sleep", "60")
        first = host._unit(unit)
        invocation, group, pid = first["InvocationID"], first["ControlGroup"], int(first["MainPID"])
        require(bool(invocation and group and pid > 1) and host._cgroup(pid) == group,
                "Identidad del watchdog divergente")
        try:
            guard = host.MemoryGuard(allow_warning=True)
            samples = []
            for position in range(2):
                if position:
                    time.sleep(0.25)
                sample = host._memory_sample(group)
                require(not sample["cuda"] and not sample["ollama"], "Recursos ajenos activos")
                samples.append(guard.observe(sample)["memory_guard"])
            require(samples[-1] == "OK" and "STOP" not in samples and not guard.pending,
                    "MemoryGuard impidió acreditar la ventana")
            # El mismo guard debe vetar un límite cruzado, sin generar presión en el host.
            threshold_control = {**sample, "host_available_bytes": 0}
            verdict = host.MemoryGuard(allow_warning=True).observe(threshold_control)
            require(verdict["memory_guard"] == "STOP"
                    and verdict["memory_guard_reason"] == "host_available_below_threshold",
                    "MemoryGuard admitió una muestra fuera de política")
            deadline = time.monotonic() + 10
            while True:
                status = host._unit(unit)
                require(status["InvocationID"] == invocation, "Invocación del watchdog reemplazada")
                if status["MainPID"] == "0":
                    break
                require(time.monotonic() < deadline, "Watchdog no detuvo su carga")
                time.sleep(0.1)
            require(status["Result"] == "timeout", "Salida ajena al watchdog")
        finally:
            if host._unit(unit)["InvocationID"] == invocation:
                subprocess.run(("systemctl", "--user", "stop", unit), check=True, timeout=10)
        group_path = Path("/sys/fs/cgroup") / group.lstrip("/")
        deadline = time.monotonic() + 5
        while group_path.exists() or Path(f"/proc/{pid}").exists():
            require(time.monotonic() < deadline, "Recursos de la sonda aún presentes")
            time.sleep(0.1)
        require(not lease.owner.exists(), "El control de StageLease alteró el titular")
    return {"shared_lease_exclusive": True, "owner_unmodified": True, "memoryguard_real_samples": samples,
            "memoryguard_threshold_control": verdict["memory_guard_reason"],
            "watchdog": "timeout", "watchdog_invocation": invocation, "cgroup_removed": True, "pid_reaped": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("custody", "runner", "observer", "supervisor", "wrong-peer"))
    parser.add_argument("spec", type=Path)
    args = parser.parse_args()
    spec = json.loads(args.spec.read_bytes())
    if args.mode == "wrong-peer":
        results = {role: exchange(spec[f"{role}_socket"], spec[f"{role}_uid"],
                                  {"action": "preflight"}, wrong_peer=True)
                   for role in ("observer", "supervisor")}
    else:
        checks = spec["audit"]
        results = check_supervisor(checks) if args.mode == "supervisor" else audit(checks)
        results["write_denials"] = write_checks(spec["write"], checks["allow"] | checks["deny"],
                                               observer=args.mode == "observer")
        if args.mode == "supervisor":
            results["resources"] = resource_checks()
        if args.mode == "runner":
            observer = spec["observer"]
            deadline = time.monotonic() + 10
            while not Path(observer["observer_socket"]).is_socket():
                require(time.monotonic() < deadline, "Socket del observador ausente")
                time.sleep(0.1)
            ready = exchange(observer["observer_socket"], observer["observer_uid"], {"action": "preflight"})
            results["observer"] = socket_check(Path(observer["observer_socket"]), observer["observer_uid"],
                                               ready["observer_sha256"], "runner")
            results["supervisor"] = supervisor_api(spec["supervisor"])
    print(json.dumps(results, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
