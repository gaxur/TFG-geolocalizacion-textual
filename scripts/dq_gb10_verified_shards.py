"""Descriptores safetensors bloqueados en lectura durante la verificación y el uso."""
from contextlib import ExitStack, contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
from time import perf_counter

from scripts.prepare_dq_pilot52_visual import require


def identity(info):
    require(stat.S_ISREG(info.st_mode), 'el shard no es un archivo regular')
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def verify_shard(handle, shard):
    info = os.fstat(handle.fileno())
    require(info.st_size == shard['size_bytes']
            and hashlib.file_digest(handle, 'sha256').hexdigest() == shard['sha256'],
            f"sha256 o tamaño de shard divergente: {shard.get('filename', 'fixture')}")
    return info


class VerifiedShard:
    def __init__(self, path, stream, info, check_break):
        self.path, self.stream, self.info, self.check_break = path, stream, info, check_break
        self.verify_ms = None

    @property
    def fd_path(self):
        return f'/proc/self/fd/{self.stream.fileno()}'

    def check_lease(self):
        self.check_break()
        require(fcntl.fcntl(self.stream.fileno(), fcntl.F_GETLEASE) == fcntl.F_RDLCK, 'permiso de lectura de shard roto')

    def check(self):
        self.check_lease()
        require(identity(os.fstat(self.stream.fileno())) == self.info
                and identity(self.path.stat(follow_symlinks=False)) == self.info,
                f'identidad de shard divergente: {self.path.name}')

    def header(self):
        require(self.verify_ms is not None, 'cabecera sin SHA verificado')
        self.check()
        self.stream.seek(0)
        length = int.from_bytes(self.stream.read(8), 'little')
        require(0 < length < 1024**2, 'cabecera de shard divergente')
        return json.loads(self.stream.read(length))

    def close(self):
        self.stream.close()  # Linux libera automáticamente el read lease del descriptor.


@contextmanager
def verified_shards(checkpoint, manifest, *, trace=None, probe_only=False):
    """Abre todos los archivos y obtiene los read leases antes de leer payloads."""
    interrupted = False

    def mark_break(_signum, _frame):
        nonlocal interrupted
        interrupted = True

    def check_break():
        require(not interrupted, 'SIGIO: intento de ruptura del read lease de un shard')

    previous = signal.signal(signal.SIGIO, mark_break)
    try:
        with ExitStack() as stack:
            opened = {}
            for shard in manifest['shards']:
                name = shard['filename']
                require(Path(name).name == name and name not in opened and name.endswith('.safetensors'),
                        'ruta o entrada de shard inválida')
                path = checkpoint/name
                fp = stack.enter_context(open_shard(path))
                info = identity(os.fstat(fp.fileno()))
                fcntl.fcntl(fp.fileno(), fcntl.F_SETOWN, os.getpid())
                fcntl.fcntl(fp.fileno(), fcntl.F_SETLEASE, fcntl.F_RDLCK)
                record = VerifiedShard(path, fp, info, check_break)
                record.check()
                require(info[2] == shard['size_bytes'], 'longitud de shard divergente')
                opened[name] = record
            require(len(opened) == len(manifest['shards']) > 0, 'manifiesto de shards vacío')
            if not probe_only:
                for shard in manifest['shards']:
                    name = shard['filename']
                    record = opened[name]
                    record.check()
                    if trace:
                        trace.write('verify_shard_before', shard=name)
                    start = perf_counter()
                    verify_shard(record.stream, shard)
                    record.verify_ms = (perf_counter()-start)*1000
                    record.check()
                    if trace:
                        trace.write('verify_shard_after', shard=name, verify_ms=record.verify_ms)
            for record in opened.values():
                record.check()
            yield opened
            check_break()
    finally:
        signal.signal(signal.SIGIO, previous)


def open_shard(path):
    return open(path, 'rb', opener=_open_readonly)


def _open_readonly(path, flags):
    return os.open(path, flags | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
