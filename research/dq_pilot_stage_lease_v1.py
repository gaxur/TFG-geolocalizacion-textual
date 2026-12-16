"""Reserva durable de una GPU para supervisores cooperantes; no toca hardware."""
from __future__ import annotations

from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path, PurePosixPath
import stat
import subprocess
from uuid import uuid4

from research.dq_pilot_iterative_controller_v1 import digest, canonical
from research.dq_pilot_supervised_visual_v1 import HEX_RE, require
from research.dq_pilot_generation_transaction_v1 import DurableJsonWriter

HOST_GPU_LEASE = None  # Solo inyección en tests; no hay override de entorno.
LEASE_CODE = Path(__file__).resolve()


def host_lease_root():
    """Resuelve la raíz del checkout principal, común a sus worktrees."""
    checkout = LEASE_CODE.parents[1]
    common = Path(subprocess.check_output(
        ['git', '-C', str(checkout), 'rev-parse', '--path-format=absolute', '--git-common-dir'],
        env={k: v for k, v in os.environ.items() if not k.startswith('GIT_')},
        text=True, timeout=5,
    ).strip()).resolve(strict=True)
    require(common.is_dir() and common.name == '.git' and common.parent != common.parent.parent,
            'no se pudo identificar el checkout principal del TFG')
    root = common.parent/'.runtime'/'stagelease'
    require(root.resolve() == root, 'la raíz de StageLease no debe atravesar enlaces simbólicos')
    return root


class StageLease:
    """No confundir el lease con autorización, preflight ni release observada.

    La raíz es privada y común para todos los supervisores de un host. Un crash
    conserva el titular hasta poder acreditar su liberación. Sin TTL ni force.
    """

    def __init__(self, root: Path, *, host=False):
        self.root = root
        self.owner = root/'owner.json'
        self.host = host

    @classmethod
    def for_host(cls, root=None):
        canonical_root = HOST_GPU_LEASE if HOST_GPU_LEASE is not None else host_lease_root()
        require(root is None or root == canonical_root, 'usar la única raíz GPU provisionada en el host')
        return cls(canonical_root, host=True)

    @classmethod
    def for_provisioned_host(cls, root):
        """Use the already verified custody mount outside any checkout."""
        root = Path(root)
        folder, lock = root.lstat(), (root / 'lease.lock').lstat()
        require(root.is_absolute() and root.resolve(strict=True) == root
                and stat.S_ISDIR(folder.st_mode) and folder.st_uid == os.getuid()
                and stat.S_IMODE(folder.st_mode) == 0o700 and stat.S_ISREG(lock.st_mode)
                and lock.st_uid == os.getuid() and stat.S_IMODE(lock.st_mode) == 0o600
                and lock.st_nlink == 1, 'raíz de StageLease provisionada divergente')
        return cls(root, host=True)

    @contextmanager
    def _guard(self, *, reject_busy=False):
        if not self.host:
            self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = self.root.lstat()
        require(self.root.resolve() == self.root.absolute() and stat.S_ISDIR(info.st_mode)
                and info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700,
                'raíz de lease no es privada o no pertenece al supervisor')
        with os.fdopen(os.open(self.root/'lease.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), 'r+b') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | (fcntl.LOCK_NB if reject_busy else 0))
            except BlockingIOError:
                require(False, 'permiso de GPU ocupado por otra transacción')
            yield

    def _sync(self):
        directory = os.open(self.root, os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)

    def claim(self, expected, *, authorization_sha256, precheck=None):
        require(HEX_RE.fullmatch(authorization_sha256), 'hash de la autorización inspeccionada inválido')
        operation_sha = digest(expected)
        with self._guard(reject_busy=True):
            require(not self.owner.exists(), 'permiso de GPU ocupado o liberación no acreditada')
            # La operación no vuelve a obtener permiso bajo otra autorización en esta raíz.
            claim_path = self.root/f'{operation_sha}.claim.json'
            require(not claim_path.exists(), 'permiso ya consumido para esta operación')
            if precheck is not None:
                precheck()
            record = dict(contract_version='atlas-dq-exclusive-stage-lease-v1', lease_id=str(uuid4()),
                operation_sha256=operation_sha, session_id=expected['session_id'], operation_id=expected['operation_id'],
                authorization_sha256=authorization_sha256)
            if self.host:
                record.update(component=expected['component'], mode=expected['mode'])
            with claim_path.open('xb') as stream:
                os.fchmod(stream.fileno(), 0o600)
                stream.write(canonical(record)+b'\n')
                stream.flush()
                os.fsync(stream.fileno())
            os.link(claim_path, self.owner)
            self._sync()
            return record

    def bind_execution(self, expected, *, lease, execution_id, cgroup_path):
        """Registrar la identidad observada antes de armar el worker."""
        operation_sha = digest(expected)
        group = PurePosixPath(cgroup_path)
        require(bool(execution_id) and group.is_absolute() and '..' not in group.parts and group.name,
                'identidad de proceso/cgroup inválida')
        with self._guard():
            path = self.root/f'{operation_sha}.execution.json'
            binding = dict(lease_id=lease['lease_id'], execution_id=execution_id, cgroup_path=cgroup_path)
            if path.is_file():
                require(json.loads(path.read_bytes()) == binding, 'identidad de ejecución divergente')
                return
            require(lease['operation_sha256'] == operation_sha and self.owner.is_file()
                    and json.loads(self.owner.read_bytes()) == lease, 'la ejecución no posee el permiso')
            DurableJsonWriter().write_once(path, binding, mode=0o600, stage='stage-execution')

    def release(self, expected, *, lease, postflight, terminal=None):
        """Solo después de observaciones independientes; no libera al morir el supervisor."""
        operation_sha = digest(expected)
        with self._guard():
            current = json.loads(self.owner.read_bytes()) if self.owner.is_file() else None
            require(lease['operation_sha256'] == operation_sha
                    and postflight.get('lease_operation_sha256') == operation_sha
                    and postflight.get('exclusive_lease_verified') is True, 'lease o evidencia de otra operación')
            p = postflight['process']
            require(bool(p.get('execution_id')) and p.get('terminated') is True and p.get('running') is False
                    and p.get('restarting') is False and type(p.get('pid')) is int and p['pid'] == 0
                    and postflight.get('cuda_pids') == [] and postflight.get('resource_release_verified') is True
                    and postflight.get('worker_close_verified') is True, 'liberación física no acreditada; permiso retenido')
            receipt = self.root/f'{operation_sha}.release.json'
            record = dict(lease=lease, postflight_sha256=digest(postflight))
            if self.host:
                proof = postflight.get('dq_post_exit') or postflight.get('post_exit') or {}
                require(proof.get('cgroup_state') in ('empty', 'removed'), 'cgroup no acreditado')
                binding = json.loads((self.root/f'{operation_sha}.execution.json').read_bytes())
                require(binding == dict(lease_id=lease['lease_id'], execution_id=p['execution_id'],
                                        cgroup_path=proof.get('cgroup_path')), 'postflight de otra ejecución/cgroup')
                record.update(execution_id=p['execution_id'], cgroup_state=proof['cgroup_state'],
                              terminal_sha256=digest(terminal) if terminal is not None else None)
            if current != lease:
                require(receipt.is_file() and json.loads(receipt.read_bytes()) == record,
                        'permiso de otra operación o sin recibo durable')
                return
            DurableJsonWriter().write_once(receipt, record, mode=0o600, stage='stage-release')
            self.owner.unlink()
            self._sync()
