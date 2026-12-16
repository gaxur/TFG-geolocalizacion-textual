#!/usr/bin/env python3
"""Bootstrap PGX por operación. Solo usa stdlib hasta cerrar el montaje."""

import argparse
import ctypes
import errno
import fcntl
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
CUDA_PROFILE = "atlas-tfg-cuda-v1"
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


def bind(source, target, *, tree=False, write=False, device=False, log=False, existing=False):
    fd = os.open(source, os.O_PATH | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        mode = os.fstat(fd).st_mode
        require(stat.S_ISDIR(mode) if tree else stat.S_ISCHR(mode) if device else stat.S_ISREG(mode),
                "Tipo de origen distinto del sellado")
        if log:
            info = os.fstat(fd)
            require(info.st_uid == os.geteuid() and info.st_nlink == 1 and not mode & 0o077,
                    "Registro de la operación no privado")
        target.parent.mkdir(parents=True, exist_ok=True)
        if existing:
            require(os.path.samestat(os.fstat(fd), target.lstat()), "Destino de solo lectura divergente")
        elif tree:
            target.mkdir(exist_ok=True)
        else:
            target.touch(exist_ok=False)
        mount(f"/proc/self/fd/{fd}", target, flags=MS_BIND)
        flags = MS_BIND | MS_REMOUNT | MS_NOSUID
        if log or os.fstatvfs(fd).f_flag & os.ST_NOEXEC:
            flags |= MS_NOEXEC
        if not device:
            flags |= MS_NODEV
        if not write:
            flags |= MS_RDONLY
        mount(None, target, flags=flags)
    finally:
        os.close(fd)


def cuda_confinement():
    return Path("/proc/self/attr/apparmor/current").read_text().strip() == CUDA_PROFILE + " (enforce)"


# Metadatos de detección de la GB10 del perfil PGX. No montar árboles de sysfs,
# directorios de otros procesos, herramientas UVM ni dispositivos adicionales.
CUDA_READ_ONLY = (
    "proc/devices", "proc/driver/nvidia/params", "proc/sys/vm/mmap_min_addr",
    "sys/devices/system/memory/block_size_bytes", "sys/devices/system/cpu/online",
    "sys/devices/system/cpu/possible", "sys/devices/system/cpu/present",
    "sys/module/nvidia/initstate", "sys/module/nvidia_uvm/initstate",
    "sys/devices/system/node/node0/cpumap", "sys/devices/system/node/node0/meminfo",
    "sys/bus/pci/devices/000f:01:00.0/numa_node",
    "usr/share/nvidia/nvidia-application-profiles-580.196.07-rc",
)
NVIDIA_METADATA_SHA = "7c16f389dbc8ac73a863b00be49136bd0d85de47e6929d59d02fff72c953476b"


def cuda_metadata(root):
    require(cuda_confinement(), "Falta el perfil obligatorio para la topología CUDA")
    for item in CUDA_READ_ONLY:
        expected = Path("/") / item
        source = expected.resolve(strict=True)
        if item.startswith("sys/bus/pci/"):
            require(source.is_relative_to("/sys/devices") and source.parts[-2:] == expected.parts[-2:],
                    "Topología PCI divergente")
        else:
            require(source == expected, "Metadatos CUDA indirectos")
        if item.startswith("usr/share/nvidia/"):
            require(sha256(source.read_bytes()).hexdigest() == NVIDIA_METADATA_SHA, "Versión NVIDIA divergente")
        bind(source, root / item)


def process_view(root, *, cuda=False):
    pid = os.getpid()
    proc = root / "proc"
    bind(Path(f"/proc/{pid}"), proc / str(pid), tree=True)
    if cuda:
        # Los TID aún no existen al montar. Solo el perfil obligatorio permite
        # abrir comm dentro de task. Nunca hacer este bind con rootlesskit.
        require(cuda_confinement(), "Falta el perfil obligatorio para los hilos CUDA")
        bind(Path(f"/proc/{pid}/task"), proc / str(pid) / "task", tree=True, write=True)
        # task/<PID>/comm también nombra al proceso principal.
        leader = Path(f"/proc/{pid}/task/{pid}/comm")
        bind(leader, root / leader.relative_to("/"), existing=True)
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


def cuda_stdio(plan):
    """Sustituye los ficheros desconectados por unshare, sin admitir rutas del llamador."""
    # Las sondas usan tuberías. En systemd solo se admiten null y el registro
    # privado de esta operación. No se conserva ningún fichero heredado.
    log = path(plan["root"]).parent / "dq56-control/worker.log"
    targets = [os.readlink(f"/proc/self/fd/{fd}") for fd in range(3)]
    pipes = all(re.fullmatch(r"pipe:\[[0-9]+\]", name) for name in targets[1:])
    require(pipes or targets[1:] == [str(log), str(log)], "Destino de registro ajeno a la operación")
    if not pipes:
        require(path(plan["gate"]) == log.with_name("armed") and log.resolve(strict=True) == log,
                "Registro fuera de control")
    redirect_stdio(Path("/dev/null"), None if pipes else log)
    return None if pipes else log


def redirect_stdio(null, log):
    for source, flags, numbers in ((null, os.O_RDONLY, (0,)), (log, os.O_WRONLY | os.O_APPEND, (1, 2))):
        if source is None:
            continue
        fd = os.open(source, flags | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
        try:
            require(fd > 2, "Falta un descriptor estándar")
            info = os.fstat(fd)
            if source == null:
                require(stat.S_ISCHR(info.st_mode) and info.st_rdev == os.makedev(1, 3), "Entrada no nula")
            else:
                require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                        and info.st_nlink == 1 and not info.st_mode & 0o077, "Registro no privado")
            for number in numbers:
                os.dup2(fd, number)
        finally:
            os.close(fd)


def enter(plan, original_mount):
    root, output = path(plan["root"]), path(plan["output"])
    require(os.readlink("/proc/self/ns/mnt") != original_mount, "Montaje idéntico al host")
    require(root.resolve(strict=True) == root and output.resolve(strict=True) == output
            and root.is_dir() and output.is_dir() and not any(root.iterdir()),
            "Raíz de montaje o salida no privada")
    last_cap = int(Path("/proc/sys/kernel/cap_last_cap").read_text())
    confined = bool(plan["devices"]) and cuda_confinement()
    log = cuda_stdio(plan) if confined else None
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
    process_view(root, cuda=confined)
    if confined:
        cuda_metadata(root)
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
    if confined:
        # Solo el diagnóstico, nunca el directorio de control ni el gate.
        local_log = root / "tmp/worker.log" if log else None
        if log:
            bind(log, local_log, write=True, log=True)
        redirect_stdio(root / "dev/null", local_log)
        if log:
            # La ruta queda de solo lectura. El descriptor ya abierto conserva O_APPEND.
            bind(log, local_log, log=True, existing=True)
            require(os.statvfs(local_log).f_flag & os.ST_RDONLY and all(
                os.path.samestat(local_log.stat(), os.fstat(fd))
                and fcntl.fcntl(fd, fcntl.F_GETFL) & os.O_APPEND for fd in (1, 2)),
                "Registro de salida no confinado")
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


def can_open_for_write(path):
    """Comprobar el acceso sin escribir, crear ni truncar el archivo del proceso."""
    require(stat.S_ISREG(path.lstat().st_mode), "Control de proc ausente o de tipo inesperado")
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    except OSError as error:
        if error.errno in {errno.EROFS, errno.EPERM, errno.EACCES}:
            return False
        raise
    os.close(fd)
    return True


def thread_access_probe(*, rename=False):
    """Contrastar el nombre de un hilo propio con controles negativos en la misma vista."""
    from threading import Event, Thread

    done = Event()
    thread = Thread(target=done.wait, name="pgx-probe")
    thread.start()
    try:
        # La biblioteca del driver nombra otro hilo de este mismo proceso.
        proc = Path("/proc/self")
        task = proc / "task" / str(thread.native_id)
        controls = [proc / "comm", proc / "oom_score_adj", task / "oom_score_adj"]
        if rename:
            controls.append(proc / "task" / str(os.getpid()) / "comm")
            controls.extend(task / name for name in ("mem", "clear_refs", "attr/current", "sched"))
        protected = [not can_open_for_write(path) for path in controls]
        available = can_open_for_write(task / "comm")
        if rename:
            require(cuda_confinement() and all(protected) and available, "Vista de hilos no acreditada")
            # Solo el hilo desechable de la sonda. No cambiar el nombre del worker.
            fd = os.open(task / "comm", os.O_WRONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
            try:
                marker = b"atlas-gpu-test"
                require(os.write(fd, marker) == len(marker) and (task / "comm").read_bytes() == marker + b"\n",
                        "Nombre del hilo propio no verificable")
            finally:
                os.close(fd)
        return {"own_thread_name_available": available,
                "proc_write_controls_denied": all(protected)}
    finally:
        done.set()
        thread.join()


def worker_environment(entry):
    runtime = {"PATH": "/usr/bin:/bin", "HOME": "/tmp", "TMPDIR": "/tmp",
               "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
               "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    if Path(entry).name == "qwen_vl_gb10_supervised.py":
        # TorchInductor necesita una caché escribible aunque el UID aislado no figure en passwd.
        runtime["TORCHINDUCTOR_CACHE_DIR"] = "/tmp/atlas-torchinductor"
    return runtime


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
    if plan["devices"] and not args.dq56_device_probe:
        require(cuda_confinement(), "El worker GPU exige el perfil de hilos en modo enforce")
    enter(plan, args.host_mount)
    verify_view(plan)
    if args.probe or args.dq56_probe or args.dq56_device_probe:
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
        if args.dq56_device_probe:
            confined = cuda_confinement()
            receipt.update(thread_access_probe(rename=confined))
            receipt["cuda_thread_profile"] = CUDA_PROFILE if confined else None
        with (Path(plan["output"]) / "mount-probe.json").open("x", encoding="utf-8") as file:
            json.dump(receipt, file, sort_keys=True)
            file.write("\n")
            file.flush()
            os.fsync(file.fileno())
        print(json.dumps(receipt), flush=True)
        return
    isolation.enter(args.host_namespaces)
    if plan["devices"]:
        thread_access_probe(rename=True)
    gate = Path(plan["gate"])
    deadline = time.monotonic() + 12
    while not gate.is_file():
        require(time.monotonic() < deadline, "Gate de la operación no armado")
        time.sleep(0.05)
    identity = json.loads(gate.read_bytes())
    require(identity["pid"] == os.getpid() and identity["operation_sha256"] == plan["operation_sha256"],
            "Identidad del gate fuera de la operación")
    worker = [plan["python"], "-sB", plan["entry"], *plan["arguments"]]
    os.execve(worker[0], worker, worker_environment(plan["entry"]))


if __name__ == "__main__":
    main()
