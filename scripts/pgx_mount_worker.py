#!/usr/bin/env python3
"""Bootstrap PGX por operación. Solo usa stdlib hasta cerrar el montaje."""

import argparse
import ctypes
import errno
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import time


CONTRACT = "atlas-pgx-operation-mount/v1"
HEX = re.compile(r"[a-f0-9]{64}")
DEVICES = {"/dev/nvidia0", "/dev/nvidiactl", "/dev/nvidia-uvm"}
BASE = ("/usr", "/proc", "/sys", "/dev", "/tmp", "/bin", "/lib", "/sbin")
PRIVATE = ("/srv/atlas-tfg/atlas-custody", "/srv/atlas-tfg/atlas-observer",
           "/srv/atlas-tfg/observer-grants", "/run", "/root")
MS_RDONLY, MS_NOSUID, MS_NODEV, MS_NOEXEC = 1, 2, 4, 8
MS_REMOUNT, MS_BIND, MS_REC, MS_PRIVATE = 32, 4096, 16384, 1 << 18
LIB = ctypes.CDLL(None, use_errno=True)
LIB.syscall.restype = ctypes.c_long


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def path(value):
    require(isinstance(value, str), "Ruta no literal")
    rel = PurePosixPath(value)
    require(rel.is_absolute() and rel.as_posix() == value and ".." not in rel.parts
            and len(rel.parts) > 1 and not value.startswith("//"), "Ruta no canónica")
    return Path(value)


def under(candidate, stem):
    return candidate.is_relative_to(Path(stem))


def load_plan(location, digest):
    data = location.read_bytes()
    require(HEX.fullmatch(digest) and sha256(data).hexdigest() == digest, "Huella de montaje divergente")
    plan = json.loads(data)
    validate(plan)
    require(sha256(Path(__file__).read_bytes()).hexdigest() == plan["bootstrap_sha256"],
            "Bootstrap por operación divergente")
    return plan


def validate(plan):
    fields = {"contract", "operation_sha256", "root", "bindings", "output", "python",
              "entry", "entry_sha256", "bootstrap_sha256", "arguments", "devices", "gate", "isolation", "isolation_sha256",
              "negative_paths"}
    require(set(plan) == fields and plan["contract"] == CONTRACT and HEX.fullmatch(plan["operation_sha256"]),
            "Contrato del montaje inválido")
    root, output = path(plan["root"]), path(plan["output"])
    require(root.name == "mount-root" and root.parent == output.parent and root != output,
            "Raíz privada y salida deben compartir operación")
    require(isinstance(plan["bindings"], list) and 1 <= len(plan["bindings"]) <= 4096
            and isinstance(plan["devices"], list) and set(plan["devices"]) <= DEVICES
            and len(plan["devices"]) == len(set(plan["devices"])), "Inventario de montaje inválido")
    targets = set()
    for item in plan["bindings"]:
        require(isinstance(item, dict) and set(item) == {"source", "target", "type"},
                "Entrada de inventario inválida")
        source, target = path(item["source"]), path(item["target"])
        require(item["type"] in {"file", "tree"} and target not in targets
                and all(not under(target, area) and not under(Path(area), target) for area in BASE),
                "Destino solapado con el sistema")
        require(all(not under(source, area) and not under(Path(area), source)
                    and not under(target, area) and not under(Path(area), target) for area in PRIVATE),
                "Montaje ajeno a la operación")
        require(not under(root, source) and not under(output, source)
                and not under(target, output) and not under(output, target),
                "Entrada solapada con la raíz o la salida")
        targets.add(target)
    require(not any(parent in targets for target in targets for parent in target.parents),
            "Destinos de entrada solapados")
    require(isinstance(plan["negative_paths"], list), "Inventario de negativos inválido")
    negative = [path(item) for item in plan["negative_paths"]]
    require(negative and all(not under(item, target) for item in negative for target in targets)
            and all(not under(item, path(binding["source"])) for item in negative for binding in plan["bindings"]),
            "Una ruta reservada aparece en el montaje")
    require(all(any(under(path(name), dest) for dest in targets)
                for name in (plan["python"], plan["entry"], plan["gate"])),
            "Faltan intérprete, entrada o gate en la vista")
    require(all(HEX.fullmatch(plan[key]) for key in ("isolation_sha256", "bootstrap_sha256", "entry_sha256"))
            and isinstance(plan["arguments"], list) and len(plan["arguments"]) <= 64
            and all(isinstance(item, str) and len(item) <= 8192 and "\x00" not in item
                    for item in plan["arguments"]), "Argumentos de worker inválidos")
    path(plan["isolation"])


def call(name, *args):
    if getattr(LIB, name)(*args) < 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), name)


def mount(source, target, filesystem=None, flags=0, options=None):
    call("mount", os.fsencode(source) if source is not None else None, os.fsencode(target),
         os.fsencode(filesystem) if filesystem else None, ctypes.c_ulong(flags),
         os.fsencode(options) if options else None)


def bind(source, target, *, tree=False, write=False, device=False):
    fd = os.open(source, os.O_PATH | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        mode = os.fstat(fd).st_mode
        require(stat.S_ISDIR(mode) if tree else stat.S_ISCHR(mode) if device else stat.S_ISREG(mode),
                "Tipo de origen distinto del sellado")
        target.parent.mkdir(parents=True, exist_ok=True)
        if tree:
            target.mkdir(exist_ok=True)
        else:
            target.touch(exist_ok=False)
        mount(f"/proc/self/fd/{fd}", target, flags=MS_BIND)
        flags = MS_BIND | MS_REMOUNT | MS_NOSUID
        if os.fstatvfs(fd).f_flag & os.ST_NOEXEC:
            flags |= MS_NOEXEC
        if not device:
            flags |= MS_NODEV
        if not write:
            flags |= MS_RDONLY
        mount(None, target, flags=flags)
    finally:
        os.close(fd)


def process_view(root):
    pid = os.getpid()
    proc = root / "proc"
    bind(Path(f"/proc/{pid}"), proc / str(pid), tree=True)
    (proc / "self").symlink_to(str(pid))
    (proc / "net").symlink_to("self/net")
    for item in ("meminfo", "cpuinfo", "stat", "uptime", "vmstat", "pressure/memory", "driver/nvidia/version"):
        source = Path("/proc") / item
        if source.is_file():
            bind(source, proc / item)


def inspect_standard_fds():
    active = []
    for item in Path("/proc/self/fd").iterdir():
        fd = int(item.name)
        try:
            kind = os.fstat(fd).st_mode
        except OSError as error:
            if error.errno == errno.EBADF:
                continue
            raise
        require(fd <= 2 and not stat.S_ISSOCK(kind) and not stat.S_ISDIR(kind),
                "Descriptor heredado fuera del contrato")
        active.append(fd)
    return sorted(active)


def enter(plan, original_mount):
    root, output = path(plan["root"]), path(plan["output"])
    require(os.readlink("/proc/self/ns/mnt") != original_mount, "Montaje idéntico al host")
    require(root.resolve(strict=True) == root and output.resolve(strict=True) == output
            and root.is_dir() and output.is_dir() and not any(root.iterdir()),
            "Raíz de montaje o salida no privada")
    last_cap = int(Path("/proc/sys/kernel/cap_last_cap").read_text())
    inspect_standard_fds()
    mount(None, "/", flags=MS_REC | MS_PRIVATE)
    mount("tmpfs", root, "tmpfs", MS_NOSUID | MS_NODEV, "size=32m,mode=0755")
    for name in ("usr/bin", "usr/lib", "usr/libexec"):
        if (Path("/") / name).is_dir():
            bind(Path("/") / name, root / name, tree=True)
    for name in ("bin", "sbin", "lib"):
        (root / name).symlink_to("usr/" + name)
    for name in ("etc/ld.so.cache",):
        if (Path("/") / name).is_file():
            bind(Path("/") / name, root / name)
    process_view(root)
    cgroup = Path("/proc/self/cgroup").read_text().strip()
    require(cgroup.startswith("0::/") and "\n" not in cgroup, "cgroup v2 no verificable")
    relative = PurePosixPath(cgroup.removeprefix("0::/"))
    require(relative.parts and ".." not in relative.parts, "Raíz cgroup demasiado amplia")
    cgroup_root = Path("/sys/fs/cgroup") / relative
    bind(cgroup_root, root / cgroup_root.relative_to("/"), tree=True)
    for name in ("/dev/null", "/dev/zero", "/dev/random", "/dev/urandom", *plan["devices"]):
        bind(Path(name), root / name[1:], write=True, device=True)
    for name in ("tmp", "dev/shm"):
        target = root / name
        target.mkdir()
        mount("tmpfs", target, "tmpfs", MS_NOSUID | MS_NODEV | MS_NOEXEC, "size=64m,mode=1777")
    for item in plan["bindings"]:
        source = path(item["source"])
        require(source.resolve(strict=True) == source, "Origen resuelto fuera del inventario")
        bind(source, root / item["target"][1:], tree=item["type"] == "tree")
    bind(output, root / str(output)[1:], tree=True, write=True)
    old = root / ".previous"
    old.mkdir()
    # pivot_root conserva el PID y corta las rutas absolutas y los dirfd del host.
    numbers = {"aarch64": 41, "x86_64": 155}
    call("syscall", numbers[os.uname().machine], os.fsencode(root), os.fsencode(old))
    os.chdir("/")
    call("umount2", b"/.previous", 2)
    Path("/.previous").rmdir()
    mount(None, "/", "tmpfs", MS_REMOUNT | MS_NOSUID | MS_NODEV | MS_RDONLY)
    drop_capabilities(last_cap)
    inspect_standard_fds()


def drop_capabilities(last_cap):
    call("prctl", 38, 1, 0, 0, 0)  # PR_SET_NO_NEW_PRIVS
    call("prctl", 28, 3, 0, 0, 0)  # NOROOT y bloqueo de NOROOT
    call("prctl", 47, 4, 0, 0, 0)  # Vaciar capacidades ambientales.
    for capability in range(last_cap + 1):
        call("prctl", 24, capability, 0, 0, 0)
    header = (ctypes.c_uint32 * 2)(0x20080522, 0)
    capability_sets = (ctypes.c_uint32 * 6)()
    call("capset", ctypes.byref(header), ctypes.byref(capability_sets))


def verify_view(plan):
    denied = ["/run/docker.sock", "/run/user/1000/bus", "/.previous", *plan["negative_paths"]]
    for item in denied:
        try:
            fd = os.open(item, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
        except OSError as error:
            require(error.errno in {errno.ENOENT, errno.EACCES, errno.EPERM, errno.ENOTDIR}, "Denegación no acreditada")
        else:
            os.close(fd)
            raise ValueError("Archivo reservado visible desde el worker")
    for item in plan["bindings"]:
        target = Path(item["target"])
        fd = os.open(target, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
        os.close(fd)
        require(os.statvfs(target).f_flag & os.ST_RDONLY, "Entrada de la operación escribible")
    entry = Path(plan["entry"])
    require(Path(plan["python"]).is_file() and entry.is_file()
            and sha256(entry.read_bytes()).hexdigest() == plan["entry_sha256"]
            and not os.statvfs(plan["output"]).f_flag & os.ST_RDONLY,
            "Python, worker o salida fuera de la vista")
    status = Path("/proc/self/status").read_text().splitlines()
    require(all(int(line.split()[1], 16) == 0 for line in status if line.startswith("Cap"))
            and "NoNewPrivs:\t1" in status, "Capacidades activas en el worker")


def load_isolation(plan):
    filename = path(plan["isolation"])
    require(sha256(filename.read_bytes()).hexdigest() == plan["isolation_sha256"], "Bootstrap DQ56 original divergente")
    spec = importlib.util.spec_from_file_location("atlas_pgx_dq56_isolation", filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module



def install_probe_base_filter(isolation):
    """En la sonda sin systemd añade la misma lista de denegaciones base."""
    seccomp = ctypes.CDLL("libseccomp.so.2")
    seccomp.seccomp_init.argtypes = [ctypes.c_uint32]
    seccomp.seccomp_init.restype = ctypes.c_void_p
    seccomp.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    seccomp.seccomp_rule_add_array.argtypes = [
        ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint, ctypes.c_void_p,
    ]
    seccomp.seccomp_load.argtypes = [ctypes.c_void_p]
    seccomp.seccomp_release.argtypes = [ctypes.c_void_p]
    rule = seccomp.seccomp_init(0x7fff0000)
    require(bool(rule), "Filtro DQ56 de sonda no disponible")
    try:
        for name in isolation.DENY.split():
            syscall = seccomp.seccomp_syscall_resolve_name(name.encode())
            if syscall >= 0:
                require(seccomp.seccomp_rule_add_array(rule, 0x50000 | errno.EPERM, syscall, 0, None) == 0,
                        "Regla DQ56 no aplicada en la sonda")
        require(seccomp.seccomp_load(rule) == 0, "Filtro DQ56 no aplicado en la sonda")
    finally:
        seccomp.seccomp_release(rule)


def wait_for_armed_gate(plan):
    """Espera la publicación durable antes de montar el archivo de solo lectura."""
    target = path(plan["gate"])
    matches = [item for item in plan["bindings"] if item["target"] == str(target) and item["type"] == "file"]
    require(len(matches) == 1, "El gate requiere un montaje de archivo propio")
    source = path(matches[0]["source"])
    require(source.parent.resolve(strict=True) == source.parent, "Origen del gate fuera de la operación")
    deadline = time.monotonic() + 12
    while True:
        try:
            fd = os.open(source, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
        except FileNotFoundError:
            require(time.monotonic() < deadline, "Gate de la operación no armado")
            time.sleep(0.05)
            continue
        with os.fdopen(fd, "rb") as file:
            info = os.fstat(file.fileno())
            require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                    and not info.st_mode & 0o077 and 0 < info.st_size <= 4096, "Gate no verificable")
            payload = file.read(4097)
        require(len(payload) <= 4096, "Gate no verificable")
        identity = json.loads(payload)
        require(identity["pid"] == os.getpid() and identity["operation_sha256"] == plan["operation_sha256"],
                "Identidad del gate fuera de la operación")
        return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("sha256")
    parser.add_argument("host_mount")
    parser.add_argument("host_namespaces", nargs=3)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--probe", action="store_true")
    mode.add_argument("--dq56-probe", action="store_true")
    mode.add_argument("--dq56-device-probe", action="store_true")
    args = parser.parse_args()
    plan = load_plan(args.plan, args.sha256)
    mapping = [tuple(map(int, row.split())) for row in Path("/proc/self/uid_map").read_text().splitlines()]
    require(os.getuid() == 0 and os.geteuid() == 0 and len(mapping) == 1
            and mapping[0][0] == 0 and mapping[0][1] > 0 and mapping[0][2] == 1,
            "Namespace de usuario obligatorio")
    isolation = load_isolation(plan)
    probe = args.probe or args.dq56_probe or args.dq56_device_probe
    armed = None if probe else wait_for_armed_gate(plan)
    enter(plan, args.host_mount)
    verify_view(plan)
    if probe:
        devices = set(plan["devices"])
        require(devices == (DEVICES if args.dq56_device_probe else set()),
                "Inventario de dispositivos fuera de la sonda")
        guards = args.dq56_probe or args.dq56_device_probe
        if guards:
            install_probe_base_filter(isolation)
            isolation.enter(args.host_namespaces)
        # stat y O_PATH verifican los nodos sin crear un contexto CUDA.
        require(all(stat.S_ISCHR(Path(name).stat().st_mode) for name in devices), "Nodo CUDA no verificable")
        receipt = {"pid": os.getpid(), "mount_ns": os.readlink("/proc/self/ns/mnt"), "uid_map": mapping,
                   "capabilities": 0, "mount_sha256": args.sha256, "dq56_socket_guards": guards,
                   "mode": "probe_only", "cuda_nodes": sorted(devices)}
        with (Path(plan["output"]) / "mount-probe.json").open("x", encoding="utf-8") as file:
            json.dump(receipt, file, sort_keys=True)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        print(json.dumps(receipt), flush=True)
        return
    isolation.enter(args.host_namespaces)
    with Path(plan["gate"]).open("rb") as gate:
        require(gate.read(4097) == armed, "Gate divergente dentro del montaje")
    runtime = {"PATH": "/usr/bin:/bin", "HOME": "/tmp", "TMPDIR": "/tmp",
               "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
               "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    worker = [plan["python"], "-sB", plan["entry"], *plan["arguments"]]
    os.execve(worker[0], worker, runtime)


if __name__ == "__main__":
    main()
