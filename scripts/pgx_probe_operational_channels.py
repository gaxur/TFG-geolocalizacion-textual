#!/usr/bin/env python3
"""Prueba las denegaciones de los canales de control desde el contexto efectivo."""

import argparse
import errno
import json
import os
from pathlib import Path
import socket


ATLAS_USER_UID = 1000
CONTROL_CHANNELS = (
    "/run/docker.sock", "/var/run/docker.sock", "/run/user/1000/docker.sock",
    "/run/user/1000/bus", "/run/user/1000/systemd/private",
    "/run/systemd/private", "/run/dbus/system_bus_socket",
)
DENIED = {errno.EACCES, errno.ENOENT, errno.EPERM, errno.ENOTDIR}
CAPABILITIES = ("CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb")


def reject_socket_channel(path):
    try:
        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    except OSError as error:
        if error.errno in {errno.EACCES, errno.EPERM}:
            return f"socket:{errno.errorcode[error.errno]}"
        raise
    with connection:
        connection.settimeout(1)
        try:
            connection.connect(path)
        except OSError as error:
            if error.errno in DENIED:
                return errno.errorcode[error.errno]
            raise ValueError(f"Denegación inconcluyente para {path}") from error
    raise ValueError(f"Canal de control alcanzable: {path}")


def evidence(uid):
    process = Path("/proc/self/status")
    status = dict(line.split(":\t", 1) for line in process.read_text().splitlines() if ":\t" in line)
    caps = {name: int(status[name], 16) for name in CAPABILITIES}
    if os.getuid() != uid or os.geteuid() != uid or any(caps.values()) or status["NoNewPrivs"] != "1":
        raise ValueError("Identidad o privilegios fuera del contexto Atlas")
    if any(os.environ.get(name) for name in ("DOCKER_HOST", "DOCKER_CONTEXT", "CONTAINER_HOST")):
        raise ValueError("El contexto Atlas declara un endpoint alternativo del daemon")
    results = {path: reject_socket_channel(path) for path in CONTROL_CHANNELS}
    return {"uid": uid, "groups": sorted(os.getgroups()), "capabilities": caps, "no_new_privileges": True,
            "seccomp_mode": int(status["Seccomp"]), "denied_control_channels": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--uid", type=int, default=ATLAS_USER_UID)
    args = parser.parse_args()
    print(json.dumps(evidence(args.uid), sort_keys=True))
