#!/usr/bin/env python3
"""Instala y verifica inventario, intermediario y directorios de publicación Atlas."""

import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import socket
import stat
import subprocess
from time import monotonic, sleep, time_ns


ROOT = Path(__file__).resolve().parents[1]
INDEX = (ROOT / ".runtime/mvp-general-development/atlas-operational-cuda-candidate-20261202"
         / "assets.candidate.json")
INDEX_SHA256 = "e5e5827b01ddd27ef28b89650eeb008eee32d15d0468972c5013e56c0d447b3e"
RELEASE = Path("/opt/atlas-tfg/releases/operational-v2")
CONFIG = Path("/opt/atlas-tfg/etc/launcher-operational.json")
REGISTRY = Path("/opt/atlas-tfg/etc/operational-v2")
JOURNAL = Path("/var/lib/atlas-tfg-operational-v2-install.json")
PROBES = Path("/var/lib/atlas-tfg-launcher-probes")
SERVICE_DIR = Path("/etc/systemd/system")
UNITS = ("atlas-tfg-container-inventory.service", "atlas-tfg-launcher.service")
SOCKETS = (Path("/run/atlas-tfg-container-inventory/veto.sock"), Path("/run/atlas-tfg-launcher/launch.sock"))
SUPERVISOR_UID = 1000
WORKER_GID = 1000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def encode(data):
    return json.dumps(data, sort_keys=True, indent=2).encode() + b"\n"


def file_hash(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def run(*command):
    return subprocess.run(command, stdin=subprocess.DEVNULL, check=True, text=True,
                          capture_output=True, timeout=30).stdout


def identity(path):
    info = path.lstat()
    return [info.st_dev, info.st_ino, info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)]


def trusted(path):
    require(path.resolve(strict=True) == path and all(
        stat.S_ISDIR(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022
        for info in (folder.lstat() for folder in (path, *path.parents))
    ), f"Directorio no protegido: {path}")


def load_assets():
    require(file_hash(INDEX) == INDEX_SHA256, "Índice de entrega Atlas divergente")
    index = json.loads(INDEX.read_bytes())
    rows = index["objects"]
    require(len(rows) == len({row["destination"] for row in rows}) == 49
            and index["centre_e0_claim_present"] is False, "Inventario operativo divergente")
    for row in rows:
        source, destination = Path(row["source"]), Path(row["destination"])
        require(source.resolve(strict=True) == source and source.is_file() and file_hash(source) == row["sha256"]
                and (destination.is_relative_to(RELEASE) or destination in {SERVICE_DIR / name for name in UNITS})
                and (row["uid"], row["gid"]) == (0, 0), f"Activo divergente: {destination}")
    return rows


def verify_live():
    for name in UNITS:
        require(run("/usr/bin/systemctl", "is-active", name).strip() == "active", f"Unidad inactiva: {name}")
        fields = {}
        for line in run("/usr/bin/systemctl", "show", name,
                        "--property=User,Group,MainPID,ControlGroup,FragmentPath", "--no-pager").splitlines():
            field, value = line.split("=", 1)
            fields[field] = value
        require(fields["User"] == "root" and fields["Group"] == "dataai" and int(fields["MainPID"]) > 1
                and fields["ControlGroup"] == f"/system.slice/{name}"
                and fields["FragmentPath"] == str(SERVICE_DIR / name), f"Identidad divergente: {name}")
    deadline = monotonic() + 8
    while not all(path.is_socket() for path in SOCKETS) and monotonic() < deadline:
        sleep(.1)
    for path in SOCKETS:
        info = path.lstat()
        require(stat.S_ISSOCK(info.st_mode) and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode))
                == (0, WORKER_GID, 0o660), f"Socket divergente: {path}")
    print("Inventario e intermediario activos. Registro de operaciones independiente de Centro.")


def verify_same_uid_denials():
    require(os.getuid() == os.geteuid() == SUPERVISOR_UID,
            "Ejecuta esta comprobación como dataai, fuera de la unidad del supervisor")
    probe = encode({"action": "status", "session_id": "00000000-0000-4000-8000-000000000001",
                    "operation_sha256": "0" * 64}).replace(b"\n", b"").strip() + b"\n"
    for endpoint, message in zip(SOCKETS, (b"check-container-veto\n", probe), strict=True):
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(4)
            connection.connect(str(endpoint))
            try:
                connection.sendall(message)
                require(connection.recv(32) == b"", f"Canal accesible desde un cgroup ajeno: {endpoint}")
            except (BrokenPipeError, ConnectionResetError):
                pass
    print("Los dos servicios denegaron el cliente con UID compartido y cgroup ajeno.")


def apply(rows):
    require(os.getuid() == os.geteuid() == 0 and not os.path.lexists(JOURNAL), "Intervención raíz nueva requerida")
    for parent in (Path("/var/lib"), RELEASE.parent.parent, CONFIG.parent, SERVICE_DIR):
        trusted(parent)
    for path in (RELEASE, CONFIG, REGISTRY, PROBES, Path("/var/lib/atlas-tfg-launcher"),
                 *(SERVICE_DIR / name for name in UNITS)):
        require(not os.path.lexists(path), f"Destino ya existente: {path}")
    require(run("/usr/bin/id", "-u", "dataai").strip() == str(SUPERVISOR_UID)
            and run("/usr/bin/id", "-g", "dataai").strip() == str(WORKER_GID)
            and Path(f"/run/user/{SUPERVISOR_UID}/bus").is_socket(), "Gestor efectivo de dataai no disponible")
    baseline = {}
    for unit in ("atlas-tfg-supervisor.service", "atlas-tfg-observer.service"):
        path = SERVICE_DIR / unit
        baseline[str(path)] = [file_hash(path), identity(path)]
        require(run("/usr/bin/systemctl", "is-active", unit).strip() == "active", f"Custodia inactiva: {unit}")
    lease_root = ROOT / ".runtime/stagelease"
    lock = lease_root / "lease.lock"
    require(lease_root.resolve(strict=True) == lease_root and identity(lease_root)[2:] == [SUPERVISOR_UID, WORKER_GID, 0o700]
            and lock.is_file() and not os.path.lexists(lease_root / "owner.json"), "StageLease ocupado o divergente")

    static = REGISTRY / "registry.json"
    registry_bytes = encode({"contract": "atlas-pgx-dispatch-registry/v1", "operations": {}})
    # This authority names the isolated installation acceptance. It is not a campaign authority.
    authority = encode({"contract": "atlas-base-installation/v1", "index_sha256": INDEX_SHA256,
                        "operations": [], "centre_e0": False})
    bootstrap = RELEASE / "scripts/pgx_mount_worker.py"
    configs = {static: (registry_bytes, 0o640, WORKER_GID),
               REGISTRY / "acceptance.json": (authority, 0o640, WORKER_GID),
               CONFIG: (encode({
                   "supervisor_uid": SUPERVISOR_UID, "worker_gid": WORKER_GID,
                   "socket": str(SOCKETS[1]), "state": "/var/lib/atlas-tfg-launcher",
                   "probe_parent": str(PROBES), "packets": "/srv/atlas-tfg/operator/packets",
                   "lease_root": str(lease_root), "registry": str(REGISTRY),
                   "registry_sha256": sha256(registry_bytes).hexdigest(),
                   "derived_operations": str(REGISTRY / "operations"),
                   "derivation_authority_sha256": sha256(authority).hexdigest(), "bootstrap": str(bootstrap),
                   "bootstrap_sha256": next(row["sha256"] for row in rows if row["destination"] == str(bootstrap)),
               }), 0o600, 0)}
    with JOURNAL.open("x", encoding="utf-8") as journal:
        def entry(kind, **fields):
            journal.write(json.dumps({"kind": kind, **fields}, sort_keys=True) + "\n")
            journal.flush()
            os.fsync(journal.fileno())

        def directory(path, mode=0o755, gid=0):
            if path.exists():
                trusted(path)
                return
            directory(path.parent)
            path.mkdir(mode=0o700)
            os.chown(path, 0, gid)
            path.chmod(mode)
            entry("directory", path=str(path), identity=identity(path))

        def install(path, data, mode, gid):
            directory(path.parent)
            with path.open("xb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.chown(path, 0, gid)
            path.chmod(mode)
            entry("file", path=str(path), identity=identity(path), sha256=sha256(data).hexdigest())

        entry("baseline", files=baseline, stagelease_inode=identity(lock)[:2], index_sha256=INDEX_SHA256)
        directory(PROBES, 0o2750, WORKER_GID)
        directory(REGISTRY, 0o2750, WORKER_GID)
        directory(REGISTRY / "operations", 0o2750, WORKER_GID)
        directory(REGISTRY / "bindings", 0o2750, WORKER_GID)
        directory(Path("/var/lib/atlas-tfg-launcher"), 0o700, WORKER_GID)
        for path, (data, mode, gid) in configs.items():
            install(path, data, mode, gid)
        for row in rows:
            data = Path(row["source"]).read_bytes()
            require(sha256(data).hexdigest() == row["sha256"], f"Origen cambiado: {row['destination']}")
            install(Path(row["destination"]), data, int(row["mode"], 8), row["gid"])
        run("/usr/bin/systemd-analyze", "verify", *(str(SERVICE_DIR / name) for name in UNITS))
        run("/usr/bin/python3", "-IB", str(RELEASE / "scripts/pgx_launcher_service.py"),
            "--config", str(CONFIG), "--check-config")
        run("/usr/bin/systemctl", "daemon-reload")
        entry("start_units", units=list(UNITS))
        run("/usr/bin/systemctl", "start", *UNITS)
        verify_live()


def rollback():
    require(os.getuid() == os.geteuid() == 0 and JOURNAL.is_file() and not JOURNAL.is_symlink()
            and identity(JOURNAL)[2:] == [0, 0, 0o600], "Diario raíz requerido")
    entries = [json.loads(line) for line in JOURNAL.read_text().splitlines()]
    baseline, *changes = entries
    require(baseline["kind"] == "baseline" and baseline["index_sha256"] == INDEX_SHA256,
            "Diario de otra intervención")
    require(identity(ROOT / ".runtime/stagelease/lease.lock")[:2] == baseline["stagelease_inode"]
            and not os.path.lexists(ROOT / ".runtime/stagelease/owner.json"), "StageLease ocupado o sustituido")
    for filename, (fingerprint, state) in baseline["files"].items():
        path = Path(filename)
        require(identity(path) == state and file_hash(path) == fingerprint, f"Custodia modificada: {filename}")
    recorded = {Path(row["path"]) for row in changes if row["kind"] in {"file", "directory"}}
    for row in changes:
        if row["kind"] == "start_units":
            require(row["units"] == list(UNITS), "Unidades de reversión divergentes")
            continue
        path = Path(row["path"])
        require(identity(path) == row["identity"], f"Objeto modificado: {path}")
        if row["kind"] == "file":
            require(file_hash(path) == row["sha256"], f"Contenido modificado: {path}")
        else:
            require(row["kind"] == "directory" and all(child in recorded for child in path.iterdir()),
                    f"Directorio con nuevos objetos: {path}")
    if any(row["kind"] == "start_units" for row in changes):
        run("/usr/bin/systemctl", "stop", *reversed(UNITS))
    for row in reversed(changes):
        if row["kind"] == "file":
            Path(row["path"]).unlink()
        if row["kind"] == "directory":
            Path(row["path"]).rmdir()
    run("/usr/bin/systemctl", "daemon-reload")
    archive = JOURNAL.with_name(f"{JOURNAL.stem}-{time_ns()}.rolled-back.json")
    JOURNAL.rename(archive)
    print(f"Altas retiradas y custodia previa cotejada. Diario {archive}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "install", "verify", "rollback"))
    parser.add_argument("--approved-sha256")
    args = parser.parse_args()
    os.umask(0o077)
    if args.action == "check":
        print(f"Activos verificados: {len(load_assets())}. SHA-256 {INDEX_SHA256}")
    elif args.action == "verify":
        verify_live()
        verify_same_uid_denials()
    else:
        require(args.approved_sha256 == INDEX_SHA256, "Debe indicarse el SHA-256 revisado")
        if args.action == "install":
            apply(load_assets())
        else:
            rollback()


if __name__ == "__main__":
    main()
