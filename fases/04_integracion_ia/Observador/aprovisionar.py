#!/usr/bin/env python3
"""Prepara el egreso exclusivo del observador, sin alterar la red del anfitrión."""

import argparse
from contextlib import ExitStack
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from ipaddress import IPv4Address, IPv4Network
import json
import os
from pathlib import Path
import pwd
import socket
import ssl
import stat
import subprocess
import sys
import tempfile
import time


RUN = Path("/run/atlas-tfg")
SOURCE = Path("/run/netns/atlas-tfg-observer")
NS = RUN / "observer-netns"
ETC = Path("/opt/atlas-tfg/etc")
DNS = ETC / "observer-resolv.conf"
CONFIG = ETC / "observer-egress.json"
RELAY = RUN / "egreso_aislado.py"
RELAY_SHA = "9188a0a3cf5952867fee26310a21d6ae7b25517069dcbcce4907d929adfdaef7"
UNIT = "atlas-tfg-egreso.service"
PROBE = RUN / "cuda-driver-probe.json"
HOSTS = ["auth.openai.com", "chatgpt.com"]
CHECK = Path("/opt/atlas-tfg/releases/operational-control/scripts/pgx_verify_observer_egress.py")
CHECK_SHA = "69396093b1f9cb37b6d4dcfb08fb6d69493ae6ea239888f4f2e939c493a354e6"
PRIVATE = tuple(map(IPv4Network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n"


def manifest(resolver, lan, outside):
    dns, local, public = map(IPv4Address, (resolver, lan, outside))
    require(any(local in block for block in PRIVATE) and public.is_global and not public.is_multicast
            and any(dns in block for block in PRIVATE) and not (dns.is_unspecified or dns.is_multicast or dns.is_loopback or dns.is_link_local
                     or dns.is_reserved) and dns not in (local, public), "Direcciones de PGX incompatibles")
    return dict(observer_uid=995, host_namespace_inode=Path("/proc/self/ns/net").stat().st_ino,
                network_namespace=str(NS), resolver=str(dns), allow_https=HOSTS,
                deny_probes={kind: dict(address=str(ip), port=8080 if kind == "lan" else 443)
                             for kind, ip in (("lan", local), ("outside_allowlist", public))})


def probe_permission(raw, expected):
    require(len(raw) <= 16384 and sha256(raw).hexdigest() == expected, "Sello de sonda divergente")
    scope = json.loads(raw)
    require(scope["launch_authority"] is False and scope["cuda_initializations"] == 1
            and scope["model_loads"] == scope["tokens"] == scope["downloads"] == 0
            and scope["expected"]["component"] == "cuda_driver_probe"
            and scope["gpu_policy"]["development_only"] is True
            and scope["gpu_policy"]["baseline"]["memory_mib"] == [170],
            "Alcance de sonda incompatible")
    now = datetime.now(timezone.utc)
    return dict(policy=scope["gpu_policy"], scope_sha256=expected, purpose="cuda_driver_probe",
                starts_at=now.isoformat(), expires_at=(now + timedelta(minutes=20)).isoformat())


def trusted(path, directory=False):
    meta = path.lstat()
    require(path.resolve(strict=True) == path and meta.st_uid == 0 and not meta.st_mode & 0o022
            and (stat.S_ISDIR(meta.st_mode) if directory else stat.S_ISREG(meta.st_mode)),
            f"Objeto administrativo no fiable en {path}")


def run(*args, timeout=100):
    subprocess.run(args, check=True, timeout=timeout, stdin=subprocess.DEVNULL,
                   env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"})


def install(path, data, rollback):
    if os.path.lexists(path):
        trusted(path)
        require(path.stat().st_nlink == 1 and path.read_bytes() == data, f"Conflicto en {path}")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(data)
        tmp.flush()
        os.fsync(tmp.fileno())
        os.fchmod(tmp.fileno(), 0o644)
        os.link(tmp.name, path)
        rollback.callback(path.unlink)


def controls(resolver, lan):
    """Reserva una IP de los propios destinos de Codex fuera de los sockets locales."""
    require(any(IPv4Address(resolver) in block for block in PRIVATE), "DNS ajeno a PGX")
    addresses = {}
    for host in HOSTS:
        result = subprocess.run(
            ["/usr/bin/dig", "+short", "+tcp", "+time=2", "+tries=1", "@" + resolver, host, "A"],
            capture_output=True, check=True, text=True, timeout=4, env={"PATH": "/usr/bin:/bin", "HOME": "/"},
        )
        ips = {IPv4Address(row) for row in result.stdout.splitlines() if row and not row.endswith(".")}
        require(ips and all(ip.is_global and not ip.is_multicast for ip in ips), "DNS no público")
        addresses[host] = sorted(ips)
    for host in HOSTS:
        for control in addresses[host]:
            if all(set(ips) - {control} for ips in addresses.values()):
                names = {name: str(next(ip for ip in ips if ip != control)) for name, ips in addresses.items()}
                return manifest(resolver, lan, str(control)), names, host
    raise ValueError("No hay una dirección de control separable de las escuchas TLS")


def live_controls(config, host):
    lan = config["deny_probes"]["lan"]
    with socket.create_connection((lan["address"], lan["port"]), timeout=3):
        pass
    control = config["deny_probes"]["outside_allowlist"]
    with socket.create_connection((control["address"], 443), timeout=5) as channel:
        with ssl.create_default_context().wrap_socket(channel, server_hostname=host):
            pass


def credential_directory():
    # Crear como el titular del directorio. No abrir credenciales desde el administrador.
    user = pwd.getpwnam("atlas-observer")
    home = Path("/srv/atlas-tfg/atlas-observer")
    code = """
import os, stat, sys
from pathlib import Path
home = Path(sys.argv[1])
folder = home / ".codex"
os.umask(0o077)
for path in (home, folder):
    if path == folder:
        folder.mkdir(mode=0o700, exist_ok=True)
    info = path.lstat()
    if not (path.resolve(strict=True) == path and stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.geteuid() == 995 and stat.S_IMODE(info.st_mode) == 0o700):
        sys.exit("Directorio de cuenta divergente")
"""
    subprocess.run(["/usr/bin/python3", "-IB", "-c", code, str(home)], cwd="/", env={},
                   stdin=subprocess.DEVNULL, user=user.pw_uid, group=user.pw_gid, extra_groups=[],
                   check=True, timeout=5)


def start_network(config, undo, relay, names):
    """Crea solo los recursos ausentes. Nunca cambia rutas ni interfaces del host."""
    require(not any(os.path.lexists(path) for path in (SOURCE, NS, RELAY, Path("/run/atlas-tfg-egreso"))),
            "Intervención previa incompleta o en uso")
    require(sha256(relay).hexdigest() == RELAY_SHA, "Egreso local divergente")
    install(RELAY, relay, undo)
    resolver = config["resolver"]
    require(config["deny_probes"]["outside_allowlist"]["address"] not in names.values(),
            "La dirección de control no se puede montar")
    run("/usr/bin/systemd-run", "--quiet", "--collect", "--unit=" + UNIT, "--service-type=exec",
        "--property=DynamicUser=yes", "--property=RuntimeDirectory=atlas-tfg-egreso",
        "--property=RuntimeDirectoryMode=0700", "--property=NoNewPrivileges=yes",
        "--property=CapabilityBoundingSet=", "--property=PrivateTmp=yes", "--property=ProtectHome=yes",
        "--property=ProtectProc=invisible", "--property=PrivateDevices=yes", "--property=ProtectSystem=strict",
        "--property=TemporaryFileSystem=/srv:ro", "--property=InaccessiblePaths=-/run/docker.sock -/run/systemd/private",
        "--property=RestrictAddressFamilies=AF_UNIX AF_INET AF_NETLINK", "--property=TasksMax=48",
        "--property=MemoryMax=128M", "--property=MemorySwapMax=0", "--property=CPUQuota=50%",
        "--property=UMask=0077", "--property=LimitCORE=0", "--property=Restart=no",
        "/usr/bin/python3", "-IB", str(RELAY), "--servir", resolver)
    undo.callback(run, "/usr/bin/systemctl", "stop", UNIT)
    for _ in range(50):
        if Path("/run/atlas-tfg-egreso/entrada").exists():
            break
        time.sleep(0.1)
    else:
        raise ValueError("El egreso no ha abierto su canal privado")
    SOURCE.touch(mode=0o444, exist_ok=False)
    undo.callback(SOURCE.unlink)
    try:
        run("/usr/bin/unshare", "--net=" + str(SOURCE), "--", "/usr/bin/python3", "-IB", str(RELAY),
            "--entregar", resolver, json.dumps(names), str(config["host_namespace_inode"]), timeout=25)
    finally:
        if os.path.ismount(SOURCE) or SOURCE.stat().st_dev != SOURCE.parent.stat().st_dev:
            undo.callback(run, "/usr/bin/umount", str(SOURCE))


def activate(config, undo, relay, names, host):
    trusted(SOURCE.parent, True)
    trusted(ETC, True)
    trusted(CHECK)
    require(sha256(CHECK.read_bytes()).hexdigest() == CHECK_SHA, "Sonda de egreso modificada")
    require(pwd.getpwnam("atlas-observer").pw_uid == 995 and os.path.samefile("/proc/self/ns/net", "/proc/1/ns/net"),
            "Namespace o UID incorrecto")
    live_controls(config, host)
    if not os.path.lexists(SOURCE):
        start_network(config, undo, relay, names)
    trusted(RELAY)
    require(sha256(RELAY.read_bytes()).hexdigest() == RELAY_SHA, "Egreso instalado divergente")
    run("/usr/bin/systemctl", "is-active", "--quiet", UNIT)
    trusted(SOURCE)
    require(not os.path.samefile(SOURCE, "/proc/self/ns/net"), "Namespace del host")
    run("/usr/bin/nsenter", "--net=" + str(SOURCE), "--", "/usr/bin/true")
    if not os.path.lexists(NS):
        NS.touch(mode=0o444, exist_ok=False)
        undo.callback(NS.unlink)
        run("/usr/bin/mount", "--bind", str(SOURCE), str(NS))
        undo.callback(run, "/usr/bin/umount", str(NS))
    trusted(NS)
    require(NS.samefile(SOURCE), "Ya existe otro namespace de Atlas")
    install(DNS, f"nameserver {config['resolver']}\noptions timeout:2 attempts:2\n".encode(), undo)
    install(CONFIG, encode(config), undo)
    run("/usr/bin/python3", "-IB", str(CHECK), str(CONFIG), "--check-config")
    run("/usr/bin/systemd-run", "--quiet", "--wait", "--collect", "--pipe", "--uid=atlas-observer",
        "--property=NetworkNamespacePath=" + str(NS), "--property=TemporaryFileSystem=/run:ro /srv:ro",
        "--property=BindReadOnlyPaths=" + str(NS) + " " + str(RELAY) + " " + str(DNS) + ":" + str(Path("/etc/resolv.conf").resolve()),
        "--property=NoNewPrivileges=yes", "--property=CapabilityBoundingSet=", "--property=PrivateTmp=yes",
        "--property=ProtectProc=invisible", "--property=ProtectHome=yes", "--property=PrivateDevices=yes",
        "--property=ProtectSystem=strict", "--property=RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6",
        "--property=RuntimeMaxSec=85", "/usr/bin/bash", "-ec",
        '/usr/bin/python3 -IB "$1" --verificar "$2" && /usr/bin/python3 -IB "$3" "$2"',
        "atlas-egreso", str(RELAY), str(CONFIG), str(CHECK))
    live_controls(config, host)
    credential_directory()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--red", nargs=2, metavar=("DNS", "CONTROL_LAN"))
    parser.add_argument("--sonda-sha256", help="Leer de stdin el alcance sin pesos revisado por administración")
    parser.add_argument("--aplicar", action="store_true", help="PGX autoriza el namespace filtrado y sus controles")
    args = parser.parse_args()
    if not (args.red or args.sonda_sha256):
        parser.error("Se requiere --red o --sonda-sha256")
    config = None
    if args.red:
        config, names, host = controls(*args.red)
    require(not args.aplicar or not args.sonda_sha256, "Sonda ya consumida. Utilizar solo la red")
    raw = sys.stdin.buffer.read(16385) if args.sonda_sha256 else None
    if raw is not None:
        probe_permission(raw, args.sonda_sha256)
    if not args.aplicar:
        print(json.dumps(dict(preview=True, egress=config, scope_sha256=args.sonda_sha256,
                              installed=False, model_calls=0)))
        return
    require(os.getuid() == os.geteuid() == 0 and sys.flags.isolated, "Requiere administrador y python3 -I")
    os.umask(0o022)
    if config:
        with ExitStack() as undo:
            if not os.path.lexists(RUN):
                RUN.mkdir(mode=0o755)
                undo.callback(RUN.rmdir)
            trusted(RUN, True)
            relay = sys.stdin.buffer.read(32769)
            require(len(relay) <= 32768 and sha256(relay).hexdigest() == RELAY_SHA, "Código de egreso divergente")
            activate(config, undo, relay, names, host)
            undo.pop_all()
        print("Egreso y dos denegaciones comprobados. Observador en custodia.")


if __name__ == "__main__":
    main()
