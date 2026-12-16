"""Per-operation file and process confinement for the historical DQ56 launcher."""

import ctypes
import errno
import os
from pathlib import Path
import stat


CREATE_RULESET, ADD_RULE, RESTRICT_SELF = 444, 445, 446
CREATE_RULESET_VERSION = RULE_PATH_BENEATH = 1
PR_GET_NO_NEW_PRIVS = 39
FS_EXECUTE = 1 << 0
FS_WRITE_FILE = 1 << 1
FS_READ_FILE = 1 << 2
FS_READ_DIR = 1 << 3
FS_REMOVE_DIR = 1 << 4
FS_REMOVE_FILE = 1 << 5
FS_MAKE_DIR = 1 << 7
FS_MAKE_REG = 1 << 8
FS_TRUNCATE = 1 << 14
FS_IOCTL_DEV = 1 << 15
READ_TREE = FS_READ_DIR | FS_READ_FILE
WRITE_TREE = (READ_TREE | FS_WRITE_FILE | FS_REMOVE_DIR | FS_REMOVE_FILE
              | FS_MAKE_DIR | FS_MAKE_REG | FS_TRUNCATE)
HANDLED = (1 << 16) - 1
SCOPE_SIGNAL = 1 << 1


class Ruleset(ctypes.Structure):
    _fields_ = [("fs", ctypes.c_uint64), ("net", ctypes.c_uint64), ("scope", ctypes.c_uint64)]


class PathBeneath(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("access", ctypes.c_uint64), ("parent_fd", ctypes.c_int32)]


def private_pid_argv(historical_argv):
    """Keep the DQ56 command and add a PID namespace with its own procfs."""
    expected = ("/usr/bin/aa-exec", "-p", "rootlesskit", "--", "/usr/bin/unshare",
                "--user", "--map-root-user", "--net", "--ipc", "/usr/bin/setpriv")
    if tuple(historical_argv[:len(expected)]) != expected:
        raise ValueError("El arranque histórico de DQ56 cambió")
    split = len(expected) - 1
    return (*historical_argv[:split], "--pid", "--kill-child=SIGKILL", "--mount-proc", *historical_argv[split:])


def _check_process(host_pid_namespace):
    proc = Path("/proc/self")
    if (os.getpid() != 1 or os.readlink(proc) != "1" or os.readlink(proc / "ns/pid") == host_pid_namespace
            or len(list((proc / "task").iterdir())) != 1):
        raise ValueError("El worker debe ser PID 1 en su propio procfs y tener un solo hilo")
    descriptor_dir = os.open(proc / "fd", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for descriptor in map(int, os.listdir(descriptor_dir)):
            if descriptor == descriptor_dir:
                continue
            try:
                mode = os.fstat(descriptor).st_mode
            except OSError as error:
                if error.errno == errno.EBADF:  # Descriptor temporal de listdir.
                    continue
                raise
            if descriptor > 2 or stat.S_ISDIR(mode) or stat.S_ISSOCK(mode):
                raise ValueError("Descriptor heredado fuera del contrato DQ56")
    finally:
        os.close(descriptor_dir)


def restrict_operation(host_pid_namespace, *, files, trees, executable_trees, writable, devices=(), listings=(),
                       own_thread_names=False):
    """Apply an additional allowlist before executing the payload in the same process.

    The supervisor supplies trusted paths from the operation inventory. Tree
    grants apply recursively, so the inventory must account for their contents.
    """
    _check_process(host_pid_namespace)
    if os.uname().machine != "aarch64":
        raise ValueError("Esta política DQ56 está limitada a GB10 ARM64")
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long

    def syscall(number, *args):
        value = libc.syscall(number, *args)
        if value < 0:
            code = ctypes.get_errno()
            raise OSError(code, os.strerror(code), f"Landlock {number}")
        return value

    abi = syscall(CREATE_RULESET, 0, 0, CREATE_RULESET_VERSION)
    if abi < 6:
        raise ValueError("Landlock ABI 6 es necesario para confinar las señales")
    if libc.prctl(PR_GET_NO_NEW_PRIVS, 0, 0, 0, 0) != 1:
        raise ValueError("NoNewPrivs de DQ56 ausente")
    ruleset = syscall(CREATE_RULESET, ctypes.byref(Ruleset(HANDLED, 0, SCOPE_SIGNAL)),
                      ctypes.sizeof(Ruleset), 0)
    permissions = (
        (files, stat.S_ISREG, FS_READ_FILE),
        (listings, stat.S_ISDIR, FS_READ_DIR),
        ((*trees, Path("/proc/1")), stat.S_ISDIR, READ_TREE),
        (executable_trees, stat.S_ISDIR, READ_TREE | FS_EXECUTE),
        (writable, stat.S_ISDIR, WRITE_TREE),
        (devices, stat.S_ISCHR, FS_READ_FILE | FS_WRITE_FILE | FS_IOCTL_DEV),
        # pthread_setname_np abre el comm del hilo una vez que su TID existe.
        ((Path("/proc/1/task"),) if own_thread_names else (), stat.S_ISDIR, FS_WRITE_FILE | FS_TRUNCATE),
    )
    try:
        for paths, file_type, access in permissions:
            for path in paths:
                if not path.is_absolute() or path.resolve(strict=True) != path:
                    raise ValueError("La ruta autorizada debe ser canónica")
                parent = os.open(path, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC)
                try:
                    if not file_type(os.fstat(parent).st_mode):
                        raise ValueError("Tipo de ruta autorizado incorrecto")
                    rule = PathBeneath(access, parent)
                    syscall(ADD_RULE, ruleset, RULE_PATH_BENEATH, ctypes.byref(rule), 0)
                finally:
                    os.close(parent)
        syscall(RESTRICT_SELF, ruleset, 0)
    finally:
        os.close(ruleset)
    return abi
