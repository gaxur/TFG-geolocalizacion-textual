"""Bootstrap cerrado del worker GB10; solo stdlib y bibliotecas del sistema."""
import ctypes as C
import errno
import os
from pathlib import Path
import socket
import stat
import sys
import tempfile
import time


CODE = Path(__file__).resolve()
NAMESPACES = ('user', 'net', 'ipc')
# @network-io de systemd 255 salvo las cuatro llamadas de UVM, más io_uring.
DENY = ('accept accept4 connect getpeername getsockname getsockopt recv recvfrom recvmmsg '
        'recvmmsg_time64 recvmsg send sendmmsg sendmsg sendto shutdown socketcall socketpair '
        'io_uring_setup io_uring_enter io_uring_register')
PROPERTIES = ('--property=NoNewPrivileges=yes', '--property=SystemCallArchitectures=native',
              '--property=SystemCallErrorNumber=EPERM', '--property=SystemCallFilter=~'+DENY)


def namespaces():
    return tuple(os.readlink('/proc/self/ns/'+name) for name in NAMESPACES)


def launch(python, *argv):
    return ('/usr/bin/aa-exec', '-p', 'rootlesskit', '--', '/usr/bin/unshare',
            '--user', '--map-root-user', '--net', '--ipc', '/usr/bin/setpriv',
            '--bounding-set=-all', '--inh-caps=-all', '--ambient-caps=-all', '--no-new-privs',
            str(python), '-IB', str(CODE), *namespaces(), *map(str, argv))


def require(value, detail):
    if not value:
        raise RuntimeError('aislamiento GB10: '+detail)


def verify_context(host):
    require(len(host) == len(NAMESPACES) and all(a != b for a, b in zip(host, namespaces())),
            'namespaces privados no acreditados')
    status = dict(line.split(':\t', 1) for line in Path('/proc/self/status').read_text().splitlines() if ':\t' in line)
    require(all(int(status['Cap'+key], 16) == 0 for key in ('Inh','Prm','Eff','Bnd','Amb'))
            and status['NoNewPrivs'] == '1' and status['Seccomp'] == '2', 'privilegios o filtro base divergentes')
    require([row.split(':')[0].strip() for row in Path('/proc/net/dev').read_text().splitlines()[2:]] == ['lo'],
            'interfaces inesperadas')
    for path in Path('/proc/self/fd').iterdir():
        try:
            mode = os.fstat(int(path.name)).st_mode
        except OSError as error:
            if error.errno != errno.EBADF:
                raise
        else:
            require(not stat.S_ISSOCK(mode), 'socket heredado')


class Landlock(C.Structure):
    _fields_ = [('handled_access_fs', C.c_uint64), ('handled_access_net', C.c_uint64), ('scoped', C.c_uint64)]


def install_landlock(libc):
    require(os.uname().machine == 'aarch64', 'arquitectura no soportada')
    # ARM64: landlock_create_ruleset=444, landlock_restrict_self=446 (ABI 6: scoped).
    require(libc.syscall(444, 0, 0, 1) >= 6, 'ABI Landlock insuficiente')
    attr = Landlock(1 << 9, 0, 0)  # MAKE_SOCK, sin excepciones por directorio.
    fd = libc.syscall(444, C.byref(attr), C.sizeof(attr), 0)
    require(fd >= 0, 'regla Landlock no creada')
    try:
        require(libc.syscall(446, fd, 0) == 0, 'Landlock no aplicado')
    finally:
        os.close(fd)


class Arg(C.Structure):
    _fields_ = [('arg', C.c_uint), ('op', C.c_int), ('a', C.c_uint64), ('b', C.c_uint64)]


def install_seccomp():
    sc = C.CDLL('libseccomp.so.2')
    sc.seccomp_init.restype = C.c_void_p
    sc.seccomp_init.argtypes = [C.c_uint32]
    sc.seccomp_attr_set.argtypes = [C.c_void_p, C.c_uint, C.c_uint32]
    sc.seccomp_rule_add_array.argtypes = [C.c_void_p, C.c_uint32, C.c_int, C.c_uint, C.POINTER(Arg)]
    sc.seccomp_syscall_resolve_name.argtypes = [C.c_char_p]
    sc.seccomp_load.argtypes = [C.c_void_p]
    sc.seccomp_release.argtypes = [C.c_void_p]
    sc.seccomp_release.restype = None
    ctx = sc.seccomp_init(0x7fff0000)  # SCMP_ACT_ALLOW; el filtro systemd sigue activo.
    require(ctx, 'filtro seccomp no creado')

    def number(name):
        value = sc.seccomp_syscall_resolve_name(name.encode())
        require(value >= 0, 'syscall desconocida: '+name)
        return value

    def deny(name, pos=None, value=None):
        cmp = None if pos is None else C.pointer(Arg(pos, 1, value, 0))  # SCMP_CMP_NE
        require(sc.seccomp_rule_add_array(ctx, 0x00050000 | errno.EPERM, number(name), int(cmp is not None), cmp) == 0,
                'regla seccomp fallida: '+name)

    try:
        require(sc.seccomp_attr_set(ctx, 4, 1) == 0, 'seccomp TSYNC no disponible')
        deny('socket', 0, socket.AF_UNIX)
        deny('socket', 1, socket.SOCK_SEQPACKET | socket.SOCK_CLOEXEC)
        deny('socket', 2, 0)
        deny('setsockopt', 1, socket.SOL_SOCKET)
        deny('setsockopt', 2, socket.SO_PASSCRED)
        for name in ('ptrace','process_vm_readv','process_vm_writev','pidfd_getfd','setns','unshare'):
            deny(name)
        require(sc.seccomp_load(ctx) == 0, 'filtro seccomp no aplicado')
    finally:
        sc.seccomp_release(ctx)
    return number


def denied(call, *args, error=errno.EPERM):
    try:
        value = call(*args)
    except OSError as exc:
        require(exc.errno == error, f'denegación inesperada: {exc.errno}, no {error}')
    else:
        if isinstance(value, socket.SocketType):
            value.close()
        raise RuntimeError('aislamiento GB10: operación no denegada')


def probe(libc, number):
    for family in (socket.AF_INET, socket.AF_INET6, socket.AF_UNIX):
        for kind in (socket.SOCK_STREAM, socket.SOCK_DGRAM):
            denied(socket.socket, family, kind)
    denied(socket.socketpair, socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with tempfile.TemporaryDirectory(prefix='dq56-isolation-') as directory, socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as sock:
        pathname = str(Path(directory)/'test.sock')
        abstract = f'\0dq56-isolation-{os.getpid()}'
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
        denied(sock.setsockopt, socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        denied(sock.bind, pathname, error=errno.EACCES)
        for address in (pathname, abstract):
            denied(sock.connect, address)
            denied(sock.sendto, b'', address)
            denied(sock.sendmsg, [b''], [], 0, address)
        sock.bind(abstract)
        sock.listen(1)
        denied(sock.accept)
        denied(sock.recvmsg, 1)
    for name in ('io_uring_setup','io_uring_enter','io_uring_register','pidfd_getfd','setns','unshare'):
        require(libc.syscall(number(name), 0, 0, 0, 0, 0, 0) == -1 and C.get_errno() == errno.EPERM,
                'syscall no denegada: '+name)


def enter(host):
    verify_context(host)
    libc = C.CDLL(None, use_errno=True)
    libc.syscall.restype = C.c_long
    install_landlock(libc)
    probe(libc, install_seccomp())


def main(args):
    host, argv = args[:len(NAMESPACES)], args[len(NAMESPACES):]
    enter(host)  # Sin fallback; ningún código del worker se ejecuta antes de este punto.
    if argv:
        gate, worker, *worker_args = argv
        deadline = time.monotonic()+12
        while not Path(gate).is_file():
            require(time.monotonic() < deadline, 'gate del supervisor no armado')
            time.sleep(.05)
        os.execv(sys.executable, [sys.executable, '-sB', worker, *worker_args])


if __name__ == '__main__':
    main(sys.argv[1:])
