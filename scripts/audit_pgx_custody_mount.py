#!/usr/bin/env python3
"""Sondas de custodia para el proceso y la identidad que ejecutan el rol."""

import argparse
import errno
import grp
import json
import os
from pathlib import Path
import pwd
import socket
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tfg_phase0.factorial_observer import canonical_bytes, peer_uid, read_frame


DENIED = {errno.EACCES, errno.EPERM, errno.ENOENT, errno.ENOTDIR}
CAPABILITIES = ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def paths(spec):
    require(set(spec) == {"role", "account", "groups", "host_mount_ns", "allow", "deny"},
            "Campos del manifiesto de sonda incompatibles")
    require(spec["role"] in {"custody", "observer", "runner", "worker"}
            and isinstance(spec["groups"], list) and spec["host_mount_ns"],
            "Identidad de sonda no definida")
    allowed, denied = spec["allow"], spec["deny"]
    require(isinstance(allowed, dict) and isinstance(denied, dict)
            and allowed and denied and not allowed.keys() & denied.keys(), "Controles insuficientes")
    for value in [*allowed.values(), *denied.values()]:
        path = Path(value)
        require(path.is_absolute() and ".." not in path.parts, "Ruta de sonda incompatible")
    require(not set(allowed.values()) & set(denied.values()), "Control positivo y negativo en la misma ruta")
    return allowed, denied


def inventory(spec):
    allowed, denied = paths(spec)
    require(os.geteuid() == 0, "El inventario de existencia lo constata el operador administrativo")
    require(os.readlink("/proc/self/ns/mnt") == spec["host_mount_ns"], "Inventario fuera del montaje base")
    for name, value in (allowed | denied).items():
        require(stat.S_ISREG(Path(value).stat().st_mode), f"El control {name} requiere un archivo real")
    return {"role": spec["role"], "existence_checked": sorted(allowed | denied)}


def open_file(value):
    fd = os.open(value, os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        require(stat.S_ISREG(os.fstat(fd).st_mode), "El control no es un archivo regular")
    finally:
        os.close(fd)


def audit(spec):
    allowed, denied = paths(spec)
    account = pwd.getpwnam(spec["account"])
    uid = os.geteuid()
    group_ids = {os.getegid(), *os.getgroups()}
    permitted = {account.pw_gid, *(grp.getgrnam(group).gr_gid for group in spec["groups"])}
    mapping = None
    if spec["role"] == "worker":
        mapping = [tuple(map(int, row.split())) for row in Path("/proc/self/uid_map").read_text().splitlines()]
        gid_mapping = [tuple(map(int, row.split())) for row in Path("/proc/self/gid_map").read_text().splitlines()]
        require(uid == os.getuid() == 0 and account.pw_uid != 0
                and mapping == [(0, account.pw_uid, 1)] and gid_mapping == [(0, account.pw_gid, 1)]
                and group_ids <= {0, 65534}, "Identidades de host adicionales mapeadas al worker")
    else:
        require(uid == os.getuid() == account.pw_uid != 0
                and group_ids <= permitted and os.getegid() == account.pw_gid,
                "UID o grupos efectivos ajenos al rol")
        require(not group_ids & {row.gr_gid for row in grp.getgrall()
                                if row.gr_name in {"docker", "sudo", "adm", "lxd", "incus"}},
                "Grupos con acceso administrativo")
    status = dict(line.split(":\t", 1) for line in Path("/proc/self/status").read_text().splitlines()
                  if ":\t" in line)
    require(all(int(status[field], 16) == 0 for field in CAPABILITIES)
            and status["NoNewPrivs"] == "1", "Capacidades o escalado activos en el rol")
    mount_ns = os.readlink("/proc/self/ns/mnt")
    require(mount_ns != spec["host_mount_ns"], "El proceso conserva el montaje del host")
    for name, value in allowed.items():
        try:
            open_file(value)
        except OSError as error:
            raise ValueError(f"El rol no abre su control positivo {name}") from error
    denials = {}
    for name, value in denied.items():
        try:
            open_file(value)
        except OSError as error:
            require(error.errno in DENIED, f"El control {name} tuvo un error ajeno a la custodia")
            denials[name] = errno.errorcode[error.errno]
        else:
            raise ValueError(f"El rol puede abrir el control reservado {name}")
    for endpoint in ("/run/docker.sock", "/run/user/1000/bus"):
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
                connection.settimeout(2)
                connection.connect(endpoint)
        except OSError as error:
            require(error.errno in DENIED, "No se acreditó la denegación del socket administrativo")
        else:
            raise ValueError("El rol puede conectar con un socket administrativo")
    return {"role": spec["role"], "uid": uid, "uid_mapping": mapping, "groups": sorted(group_ids),
            "mount_ns": mount_ns, "allowed": sorted(allowed), "denied": denials}


def socket_check(path, expected_uid, observer_sha, mode):
    info = path.lstat()
    require(stat.S_ISSOCK(info.st_mode) and info.st_uid == expected_uid
            and stat.S_IMODE(info.st_mode) == 0o660, "Propietario o modo del socket inválido")

    def exchange(value):
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(10)
            connection.connect(str(path))
            require(peer_uid(connection) == expected_uid, "El servicio usa otro UID")
            connection.sendall(canonical_bytes(value) + b"\n")
            with connection.makefile("rb") as stream:
                if mode == "wrong-peer":
                    try:
                        require(stream.read(1) == b"", "El socket atendió un UID prohibido")
                    except ConnectionResetError:
                        pass
                    return None
                return read_frame(stream)

    ready = exchange({"action": "preflight"})
    if mode == "wrong-peer":
        return {"observer_uid": expected_uid, "wrong_peer_rejected": ready is None}

    expected = {"status": "ready", "observer_sha256": observer_sha}
    require(ready == expected, "Preflight de transporte o presupuesto divergente")
    malformed = (
        {"action": "list"},
        {"action": "read", "path": "/etc/passwd"},
        {"action": "exec", "command": "/usr/bin/true"},
        {"action": "answer", "request": {"query_id": "probe", "ranking": []}},
    )
    for request in malformed:
        require(exchange(request) == {"error": "OBSERVER_INPUT_OR_ARCHIVE_ERROR"},
                "El servicio aceptó datos o acciones ajenos al contrato")
    invented = {
        "session_id": "00000000-0000-4000-8000-000000000001",
        "authorization_sha256": "0" * 64, "question_terminal_sha256": "0" * 64,
        "request": {"query_id": "custody-test", "description": "Control del protocolo.",
                    "question": {"round": 1, "question": "¿Se ven bancos?", "clarifications": []},
                    "prior_turns": []},
    }
    require(exchange({"action": "answer", "request": invented}) == {
        "error": "OBSERVER_SESSION_NOT_AUTHORIZED",
    }, "El servicio no rechazó la sesión sin recibo")
    return {"observer_uid": expected_uid, "ready": True, "protocol_denials": len(malformed) + 1}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("inventory", "audit"):
        commands.add_parser(action).add_argument("manifest", type=Path)
    peer = commands.add_parser("socket")
    peer.add_argument("socket", type=Path)
    peer.add_argument("observer_uid", type=int)
    peer.add_argument("observer_sha256")
    peer.add_argument("mode", choices=("runner", "wrong-peer"))
    args = parser.parse_args()
    if args.action == "socket":
        result = socket_check(args.socket, args.observer_uid, args.observer_sha256, args.mode)
    else:
        spec = json.loads(args.manifest.read_bytes())
        result = inventory(spec) if args.action == "inventory" else audit(spec)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
