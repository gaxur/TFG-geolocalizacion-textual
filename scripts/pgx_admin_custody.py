#!/usr/bin/env python3
"""Verifica, instala y retira el paquete administrativo de custodia PGX."""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
from hashlib import file_digest, sha256
from http.client import HTTPConnection
import grp
import json
import os
from pathlib import Path
import platform
import pwd
import shutil
import stat
import subprocess
import sys
import time
from uuid import uuid4


BASE = Path("/srv/atlas-tfg")
TOOLS = Path("/opt/atlas-tfg")
ETC = TOOLS / "etc"
LIB = TOOLS / "lib"
UNITS = Path("/etc/systemd/system")
PROJECT = Path(__file__).resolve().parents[1]
PACKAGE = "config/pgx_custody_administrative_scope.json"
ACCOUNTS = ("atlas-custody", "atlas-observer", "atlas-runner")
GROUPS = ("atlas-observer-ipc", "atlas-supervisor-ipc")
SERVICES = ("atlas-tfg-observer.service", "atlas-tfg-supervisor.service")
SOCKETS = {role: BASE / f"{role}-ipc/{role}.sock" for role in ("observer", "supervisor")}
INTERPRETER = "/usr/bin/python3"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def execute(*command, check=True, timeout=30):
    return subprocess.run(command, capture_output=True, text=True, check=check, timeout=timeout)


def json_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return sha256(json_bytes(value)).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def file_hash(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def identity(path):
    info = path.lstat()
    return [info.st_dev, info.st_ino, info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)]


def trusted_dir(path):
    for folder in (path, *path.parents):
        state = folder.lstat()
        require(stat.S_ISDIR(state.st_mode) and state.st_uid == 0 and not state.st_mode & 0o022,
                f"Directorio administrativo mutable: {folder}")


def verify(release, approved):
    manifest = release / PACKAGE
    require(len(approved) == 64 and file_hash(manifest) == approved, "Huella administrativa distinta")
    spec = read(manifest)
    require(spec["contract"] == "atlas-pgx-custody-administrative-scope/v3", "Contrato administrativo incorrecto")
    for path, expected in spec["code_sha256"].items():
        file = release / path
        require(file.resolve(strict=True) == file and file.is_file() and file_hash(file) == expected,
                f"Archivo del paquete distinto: {path}")
    return spec


def export(release, destination, spec):
    destination.mkdir(mode=0o700)
    for relative in (*spec["code_sha256"], PACKAGE):
        outfile = destination / relative
        outfile.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(release / relative, outfile)
        outfile.chmod(0o600)
    return {"package": str(destination), "files": len(spec["code_sha256"]) + 1}


def root_operation(release):
    require(os.getuid() == os.geteuid() == 0, "Operación administrativa reservada")
    require(Path(__file__).resolve().is_relative_to(release), "Ejecutar la copia administrativa del paquete")
    trusted_dir(release)
    for base, directories, files in os.walk(release):
        for name in (*directories, *files):
            artifact = Path(base) / name
            info = artifact.lstat()
            require(info.st_uid == 0 and not info.st_mode & 0o022
                    and (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)),
                    "La copia administrativa contiene un alias o un objeto mutable")


def write(path, data, mode=0o644, owner="root", group="root"):
    uid, gid = pwd.getpwnam(owner).pw_uid, grp.getgrnam(group).gr_gid
    with path.open("xb") as file:
        os.fchown(file.fileno(), uid, gid)
        os.fchmod(file.fileno(), mode)
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def document(path, data, **permissions):
    write(path, json_bytes(data) + b"\n", **permissions)


def directory(path, mode, owner="root", group="root"):
    path.mkdir(mode=0o700)
    os.chown(path, pwd.getpwnam(owner).pw_uid, grp.getgrnam(group).gr_gid)
    path.chmod(mode)


def availability():
    with closing(HTTPConnection("127.0.0.1", 8080, timeout=4)) as http:
        http.request("GET", "/")
        response = http.getresponse()
        require(response.status == 200, "8080 no devuelve HTTP 200")
        body = response.read(2 * 1024**2)
        require(0 < len(body) < 2 * 1024**2, "Respuesta de control 8080 fuera de límite")
        return {"status": response.status, "body_sha256": sha256(body).hexdigest()}


def metadata_controls(controls):
    for label, path in controls.items():
        info = Path(path).lstat()
        require(stat.S_ISREG(info.st_mode), f"Control ausente o indirecto: {label}")


def no_extended_acl(path):
    rows = execute("getfacl", "-cp", str(path)).stdout.splitlines()
    require(not any(row.startswith(("default:", "mask:")) for row in rows),
            f"ACL adicional en un límite de custodia: {path}")


def preflight(release, source, spec, inventory):
    script = release / "scripts/inspect_pgx_custody_host.py"
    module = json.loads(execute(INTERPRETER, "-IB", str(script), "--project", str(source)).stdout)
    require(module["host"] == spec["host"] and platform.machine() == spec["target_architecture"]
            and not module["conflicts"], "Identidades, rutas, unidades o host divergentes")
    properties = module["prerequisites"]
    require(all(properties["system_tools"].values()) and all(properties["cuda_character_devices"].values())
            and properties["cgroup_v2"] and properties["operator_uid"] == 1000
            and properties["lease_private_owned"] and properties["original_e0_sha256_ok"]
            and properties["rootlesskit_profile_present"], "Precondiciones PGX incompletas")
    endpoints = ("/run/docker.sock", "/run/user/1000/bus", "/run/user/1000/systemd/private")
    require(all(stat.S_ISSOCK(Path(path).lstat().st_mode) for path in endpoints), "Sockets de telemetría ausentes")
    for role in ("custody", "runner"):
        unit = "atlas-tfg-custody-check-" + role + ".service"
        outcome = execute("systemctl", "show", unit, "--property=LoadState", "--value").stdout.strip()
        require(outcome == "not-found", f"Unidad transitoria ocupada: {unit}")
    as_operator = ("runuser", "-u", "dataai", "--") if os.geteuid() == 0 else ()
    result = execute(*as_operator, "/usr/bin/env", "XDG_RUNTIME_DIR=/run/user/1000",
                     "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus",
                     "systemctl", "--user", "show", "atlas-tfg-custody-watchdog.service",
                     "--property=LoadState", "--value")
    require(result.stdout.strip() == "not-found", "Nombre del watchdog ocupado")
    metadata_controls(inventory["host_negative_controls"])
    lease = Path(inventory["host"]["stagelease"])
    lock = lease / "lease.lock"
    info = lock.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_uid == 1000 and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600, "Lock histórico de StageLease divergente")
    for path in (lease, lock, Path(inventory["host_negative_controls"]["credencial_operador"]),
                 Path(inventory["host_negative_controls"]["credencial_docker"])):
        no_extended_acl(path)
    for row in inventory["installation_sources"]:
        origin = source / row["source"]
        require(origin.resolve(strict=True) == origin and origin.is_file()
                and file_hash(origin) == row["sha256"], f"Fuente de instalación distinta: {row['source']}")
    python = execute(INTERPRETER, "-IB", "-c", "import PIL;print(PIL.__version__)").stdout.strip()
    require(python == inventory["host"]["pillow_version"], "Pillow del host distinto")
    return {**module, "port_8080": availability(), "pillow": python}


def install_files(release, source, spec, inventory):
    for row in inventory["installation_sources"]:
        relative = row["source"]
        origin = (release if relative in spec["code_sha256"] else source) / relative
        data = origin.read_bytes()
        require(sha256(data).hexdigest() == row["sha256"], "Una fuente cambió durante la entrega")
        destination = Path(row["destination"])
        folder = destination.parent
        if destination.is_relative_to(LIB):
            folder.mkdir(mode=0o755, parents=True, exist_ok=True)
            for parent in (folder, *folder.parents):
                if parent == LIB:
                    break
                parent.chmod(0o755)
        else:
            require(folder.is_dir(), f"Falta el directorio previsto {folder}")
        write(destination, data, mode=int(row["mode"], 8), owner=row["owner"], group=row["group"])
    write(LIB / "src/tfg_phase0/__init__.py", b"")


def make_operations(release_sha, deny):
    registry = ETC / "registry"
    packets = BASE / "operator/packets"
    state = BASE / "operator/dispatch"
    session = str(uuid4())
    native_key = digest({"custody_session": session, "profile": "mount-probe"})
    folder = packets / native_key
    for path, owner in ((registry, "root"), (packets, "dataai"), (state, "dataai"), (folder, "dataai"),
                        (folder / "mount-root", "dataai"), (folder / "execution", "dataai")):
        directory(path, 0o755 if owner == "root" else 0o700, owner, owner)
    entry = LIB / "scripts/pgx_accept_custody.py"
    isolation = LIB / "research/dq_pilot56_isolation.py"
    gate = folder / "gate"
    write(gate, b"custody-only\n")
    paths = (("probe_entry", entry), ("gate", gate), ("python_alias", Path(INTERPRETER).resolve()))
    # /usr contiene el intérprete en el bootstrap. La entrada explícita
    # usa un destino adicional para satisfacer el contrato del montaje.
    targets = {"python_alias": Path("/atlas-probe/python")}
    plan = {
        "contract": "atlas-pgx-operation-mount/v1", "operation_sha256": native_key,
        "root": str(folder / "mount-root"), "output": str(folder / "execution"),
        "bindings": [{"source": str(value), "target": str(targets.get(key, value)), "type": "file"}
                     for key, value in paths],
        "python": str(targets["python_alias"]), "entry": str(entry), "entry_sha256": file_hash(entry),
        "bootstrap_sha256": file_hash(LIB / "scripts/pgx_mount_worker.py"),
        "arguments": [], "devices": [], "gate": str(gate),
        "isolation": str(isolation), "isolation_sha256": file_hash(isolation),
        "negative_paths": list(deny.values()),
    }
    document(folder / "mount.json", plan)
    records, keys = {}, {}
    now = datetime.now(timezone.utc)
    for position, name in enumerate(("valid", "tampered", "expired", "native", "consumed"), start=1):
        is_native = name == "native"
        operation = {
            "contract": "atlas-pgx-dispatch-operation/v1", "session_id": session,
            "profile": "qwen-text" if is_native else "custody-probe", "plan_sha256": digest(plan),
            "native_operation_sha256": native_key, "native_approval_sha256": release_sha if is_native else None,
            "mount_sha256": file_hash(folder / "mount.json"), "timeout_seconds": 18 + position,
            "custody_sha256": release_sha,
        }
        key = keys[name] = digest(operation)
        permission = {"operation_sha256": key, "authority_sha256": release_sha,
                      "expires_at": (now + timedelta(minutes=-1 if name == "expired" else 30)).isoformat(),
                      "maximum_launches": 2 if name == "tampered" else 1, "approved": True}
        item = registry / (key + ".json")
        document(item, {"scope": operation, "approval": permission})
        records[key] = file_hash(item)
        if name == "consumed":
            reservation = {"operation_sha256": key, "approval_sha256": digest(permission), "reserved_at": now.isoformat()}
            document(state / (key + ".reserved.json"), {**reservation, "sha256": digest(reservation)},
                     mode=0o600, owner="dataai", group="dataai")
    keys["unknown"] = "0" * 64
    document(registry / "registry.json", {"contract": "atlas-pgx-dispatch-registry/v1", "operations": records})
    return session, keys, folder


def render_specs(inventory, release_sha):
    role_uids = {role: pwd.getpwnam("atlas-" + role).pw_uid for role in ("custody", "observer", "runner")}
    observer_root = BASE / "atlas-observer/development"
    dossier = observer_root / "dossiers/dev-7c9f.json"
    document(observer_root / "index.json", {"dev-7c9f": file_hash(dossier)},
             mode=0o640, group="atlas-observer")
    document(observer_root / "config.json",
             {"partition": "development_fixture", "runner_uid": role_uids["runner"],
              "model": "custody-only", "cli_version": "disabled", "cli_sha256": "0" * 64,
              "timeout_seconds": 120, "max_calls": 3, "max_image_bytes": 4 * 1024**2, "max_images": 1},
             mode=0o640, group="atlas-observer")
    controls = inventory["effective_controls"]
    for row in controls.values():
        metadata_controls(row["allow"] | row["deny"])
    host_mnt = os.readlink("/proc/self/ns/mnt")
    session, keys, folder = make_operations(release_sha, controls["worker"]["deny"])
    endpoints = {"observer_uid": role_uids["observer"], "observer_socket": str(SOCKETS["observer"]),
                 "supervisor_uid": 1000, "supervisor_socket": str(SOCKETS["supervisor"])}
    for role in ("custody", "observer", "runner", "supervisor"):
        account = "dataai" if role == "supervisor" else "atlas-" + role
        check = {"role": role, "account": account, "host_mount_ns": host_mnt,
                 "groups": list(GROUPS) if role == "runner" else [], **controls[role]}
        document(ETC / f"{role}-accept.json", {
            "audit": check, "write": inventory["writes"][role], "observer": endpoints,
            "supervisor": {**endpoints, "session": session, "operations": keys},
        }, mode=0o640, group=account)
        if role == "observer":
            document(ETC / "observer-probe.json", check, mode=0o640, group=account)
    document(ETC / "peer-accept.json", endpoints, mode=0o600)
    document(ETC / "supervisor.json", {
        "runner_uid": role_uids["runner"], "socket": str(SOCKETS["supervisor"]),
        "registry": str(ETC / "registry"), "registry_sha256": file_hash(ETC / "registry/registry.json"),
        "state": str(BASE / "operator/dispatch"), "native_state": str(BASE / "operator/native"),
        "packets": str(BASE / "operator/packets"), "native_root": str(LIB),
        "lease_root": inventory["host"]["stagelease"], "outbox": str(BASE / "operational-outbox"),
        "custody_receipt": str(BASE / "audit/effective-custody.json"),
    }, mode=0o640, group="dataai")
    return role_uids, folder


def wait_sockets():
    deadline = time.monotonic() + 15
    while not all(path.is_socket() for path in SOCKETS.values()):
        require(time.monotonic() < deadline, "Sockets de aceptación ausentes")
        time.sleep(0.1)


def effective_test(role, writable, inaccessible):
    script = LIB / "scripts/pgx_accept_custody.py"
    run = execute("systemd-run", "--quiet", "--wait", "--pipe", "--collect",
                  "--unit=atlas-tfg-custody-check-" + role,
                  "--property=User=atlas-" + role, "--property=Group=atlas-" + role,
                  "--property=ProtectSystem=strict", "--property=ProtectHome=yes", "--property=PrivateTmp=yes",
                  "--property=PrivateDevices=yes", "--property=PrivateNetwork=yes", "--property=ProtectProc=invisible",
                  "--property=NoNewPrivileges=yes", "--property=CapabilityBoundingSet=",
                  "--property=RestrictAddressFamilies=AF_UNIX", "--property=UMask=0077",
                  "--property=ReadWritePaths=" + writable, "--property=InaccessiblePaths=" + inaccessible,
                  INTERPRETER, "-IB", str(script), role, str(ETC / f"{role}-accept.json"), timeout=60)
    return json.loads(run.stdout)


def check_units(release, inventory, log):
    units = [release / f"config/pgx_custody/{name}" for name in SERVICES]
    for unit in units:
        text = unit.read_text()
        unit = UNITS / unit.name
        outcome = execute("systemctl", "show", unit.name, "--property=LoadState", "--value").stdout.strip()
        require(outcome == "not-found", f"Unidad creada después del preflight: {unit.name}")
        write(unit, text.replace("@STAGELEASE@", inventory["host"]["stagelease"]).encode())
        append_event(log, {"path": str(unit), "identity": identity(unit), "sha256": file_hash(unit)})
    execute("systemd-analyze", "verify", *map(str, (UNITS / name for name in SERVICES)))


def append_event(log, item):
    with log.open("ab") as file:
        file.write(json_bytes(item) + b"\n")
        file.flush()
        os.fsync(file.fileno())


def journal_evidence(unit, key):
    fields = ("MainPID", "InvocationID", "ControlGroup", "User", "Group", "NoNewPrivileges")
    output = execute("systemctl", "show", unit, "--property=" + ",".join(fields)).stdout
    status = dict(line.split("=", 1) for line in output.splitlines())
    require(int(status["MainPID"]) > 1 and status["ControlGroup"] and status["NoNewPrivileges"] == "yes",
            "Unidad sin proceso efectivo")
    log = execute("journalctl", "--no-pager", "-o", "cat",
                  "_SYSTEMD_INVOCATION_ID=" + status["InvocationID"]).stdout
    rows = [json.loads(line) for line in log.splitlines() if line.startswith("{")]
    proof = [row for row in rows if key in row]
    require(len(proof) == 1, f"Falta evidencia en el proceso de {unit}")
    return {"systemd": status, "proof": proof[0]}


def install(release, source, spec, inventory, release_sha):
    initial = preflight(release, source, spec, inventory)
    require(not initial["lease_has_owner_record"], "Una operación conserva StageLease")
    os.umask(0o077)
    # El directorio privado del paquete conserva el diario aunque se retire la intervención.
    log = release / "intervention.jsonl"
    write(log, b"", mode=0o600)
    append_event(log, {"port_8080": initial["port_8080"], "administrative_sha256": release_sha})
    for group in GROUPS:
        execute("groupadd", "--system", group)
        append_event(log, {"group": group, "gid": grp.getgrnam(group).gr_gid})
    for account in ACCOUNTS:
        execute("useradd", "--system", "--user-group", "--no-create-home", "--shell", "/usr/sbin/nologin",
                "--home-dir", str(BASE / account), account)
        user = pwd.getpwnam(account)
        append_event(log, {"user": account, "uid": user.pw_uid, "gid": user.pw_gid})
    execute("usermod", "--append", "--groups", ",".join(GROUPS), "atlas-runner")
    for row in inventory["directories"]:
        path = Path(row["path"])
        directory(path, int(row["mode"], 8), row["owner"], row["group"])
        if path in {BASE, TOOLS}:
            append_event(log, {"path": str(path), "identity": identity(path)})
    install_files(release, source, spec, inventory)
    role_uids, folder = render_specs(inventory, release_sha)
    check_units(release, inventory, log)
    execute("systemctl", "daemon-reload")
    execute("systemctl", "start", *SERVICES)
    wait_sockets()
    role_results = {role: effective_test(role, inventory["writable"][role], inventory["inaccessible"][role])
                    for role in ("custody", "runner")}
    role_results["observer"] = journal_evidence(SERVICES[0], "observer_sha256")
    role_results["observer_write"] = journal_evidence(SERVICES[0], "write_denials")
    role_results["supervisor"] = journal_evidence(SERVICES[1], "registry_sha256")
    role_results["supervisor_guards"] = journal_evidence(SERVICES[1], "resources")
    script = LIB / "scripts/pgx_accept_custody.py"
    role_results["wrong_peer"] = json.loads(execute(INTERPRETER, "-IB", str(script), "wrong-peer",
                                                   str(ETC / "peer-accept.json")).stdout)
    worker = read(folder / "execution/mount-probe.json")
    release_proof = read(folder / "probe-release.json")
    terminal_proof = read(folder / "probe-terminal.json")
    terminal = role_results["runner"]["supervisor"]["terminal"]
    require(worker["uid_map"] == [[0, 1000, 1]] and not worker["cuda_nodes"]
            and terminal_proof["proof"] == worker and terminal["terminal_sha256"] == digest(terminal_proof)
            and terminal["release_sha256"] == digest(release_proof)
            and release_proof["pid_reaped"] is True and release_proof["model_calls"] == 0,
            "Identidad o cierre del worker no acreditados")
    require(availability() == initial["port_8080"], "Readback 8080 divergente")
    result = {"status": "EFFECTIVE_CUSTODY_VERIFIED", "administrative_sha256": release_sha,
              "runner_uid": role_uids["runner"], "lease_root": inventory["host"]["stagelease"],
              "role_checks": ["custody", "observer", "runner", "worker"],
              "checks": role_results, "worker": worker, "worker_release": release_proof, "model_inferences": 0}
    document(BASE / "audit/effective-custody.json", result, mode=0o640, group="dataai")
    return result


def rollback(release):
    log = release / "intervention.jsonl"
    entries = [json.loads(line) for line in log.read_bytes().splitlines()]
    paths = {Path(row["path"]): row for row in entries if "path" in row}
    for path, row in paths.items():
        require(os.path.lexists(path) and identity(path) == row["identity"]
                and ("sha256" not in row or file_hash(path) == row["sha256"]),
                f"Objeto administrativo reemplazado: {path}")
    for unit in SERVICES:
        if UNITS / unit in paths:
            execute("systemctl", "stop", unit)
    for user in (entry for entry in entries if "user" in entry):
        name = user["user"]
        info = pwd.getpwnam(name)
        require((info.pw_uid, info.pw_gid, info.pw_dir) == (user["uid"], user["gid"], str(BASE / name))
                and execute("pgrep", "-u", str(info.pw_uid), check=False).returncode == 1,
                f"Cuenta modificada o activa: {name}")
    for group in (entry for entry in entries if "group" in entry):
        current = grp.getgrnam(group["group"])
        require(current.gr_gid == group["gid"] and set(current.gr_mem) <= {"atlas-runner"},
                f"Grupo modificado: {group['group']}")
    suffix = "atlas-tfg-retired-" + uuid4().hex
    retired = {}
    for path in reversed(paths):
        parent = path.parent
        target = retired.get(parent)
        if target is None:
            target = retired[parent] = parent / suffix
            directory(target, 0o700)
        path.rename(target / path.name)
    execute("systemctl", "daemon-reload")
    for entry in reversed(entries):
        if "user" in entry:
            execute("userdel", entry["user"])
        elif "group" in entry:
            execute("groupdel", entry["group"])
    readback = {"archives": [str(path) for path in retired.values()], "port_8080": availability()}
    append_event(log, {"rollback": readback})
    require(readback["port_8080"] == entries[0]["port_8080"], "Readback 8080 divergente tras retirar")
    return readback


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "preflight", "export", "install", "rollback"))
    parser.add_argument("--release", type=Path, default=PROJECT)
    parser.add_argument("--source", type=Path, default=PROJECT)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--destination", type=Path)
    args = parser.parse_args()
    release, source = args.release.resolve(strict=True), args.source.resolve(strict=True)
    os.environ["PATH"] = "/usr/sbin:/usr/bin:/sbin:/bin"
    if args.action in {"install", "rollback"}:
        root_operation(release)
    spec = verify(release, args.sha256)
    inventory = read(release / spec["inventory"])
    if args.action == "verify":
        result = {"verified": args.sha256, "status": spec["status"]}
    elif args.action == "preflight":
        result = preflight(release, source, spec, inventory)
    elif args.action == "export":
        require(args.destination is not None, "Falta el destino del paquete")
        result = export(release, args.destination, spec)
    elif args.action == "install":
        require(spec["status"] == "READY_FOR_ADMINISTRATIVE_APPROVAL", "Paquete administrativo aún pendiente")
        result = install(release, source, spec, inventory, args.sha256)
    else:
        result = rollback(release)
    print(json.dumps(result, sort_keys=True, ensure_ascii=False))


if __name__ == "__main__":
    main()
