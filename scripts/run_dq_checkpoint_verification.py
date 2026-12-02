"""Preparar, autorizar y supervisar una única verificación de checkpoint sin modelo."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import platform
import signal
import sys
from tempfile import TemporaryFile
from uuid import UUID, uuid4

PROJECT = Path(__file__).resolve().parents[1]
NATIVE = PROJECT/'.runtime/mvp-general-development/native'
sys.path.insert(0, str(NATIVE))
sys.path.insert(1, str(PROJECT))

from research import dq_pilot56_host as host
from research.dq_pilot53_supervisor import POLICY_SHA256, VisualSupervisor, _snapshot_ok
from research.dq_pilot_stage_lease_v1 import LEASE_CODE, StageLease
from scripts.check_dq_pilot53_processor import AUXILIARY, CHECKPOINT_MANIFEST, REVISION, check_checkpoint_files
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from scripts.run_dq_cpu_resident import MEMORY_MAX, MIN_AVAILABLE, assets
from scripts.run_dq_cpu_worker import BLOCK_BYTES, RWF_DONTCACHE
from scripts.run_dq_e1_multivisual import GroupedPort

PURPOSE = 'checkpoint_sha256_only'
SESSION_ID = 'e5bbb00a-4823-4e6e-9ae8-8815488ea881'
PREDECESSOR = '876700fa-84a5-438b-8b9c-087a59afb1b3'
OPERATIONS = NATIVE.parent/'checkpoint-verification'
CHECKPOINT = Path(read(NATIVE.parent/'operations'/PREDECESSOR/'packet/host-target.json')['checkpoint'])
MANIFEST = 'atlas-checkpoint-manifest.json'
SUPPLEMENTARY = ('added_tokens.json', 'merges.txt', 'special_tokens_map.json',
                 'video_preprocessor_config.json', 'vocab.json')
CODE = Path(__file__).resolve()


def inventory():
    auxiliary = check_checkpoint_files(CHECKPOINT)
    manifest = read(CHECKPOINT/MANIFEST)
    shards = {r['filename']: dict(sha256=r['sha256'], size_bytes=r['size_bytes']) for r in manifest['shards']}
    small = {MANIFEST: CHECKPOINT_MANIFEST, **auxiliary}
    supplementary = {name: file_digest((CHECKPOINT/name).read_bytes()) for name in SUPPLEMENTARY}
    files = {**shards, **{name: dict(sha256=value, size_bytes=(CHECKPOINT/name).stat().st_size)
                        for name, value in {**small, **supplementary}.items()}}
    require(len(shards) == 4 and sum(r['size_bytes'] for r in shards.values()) == manifest['download_object_bytes']
            and {p.name for p in CHECKPOINT.iterdir() if p.name != '.cache'} == files.keys()
            and all(not (CHECKPOINT/name).is_symlink() and (CHECKPOINT/name).is_file()
                    and (CHECKPOINT/name).stat().st_size == row['size_bytes'] for name, row in files.items()),
            'inventario físico del checkpoint divergente')
    return files, supplementary


def operation(operation_id, files, supplementary):
    return dict(contract_version='atlas-dq-checkpoint-operation-v1', operation_id=operation_id,
                session_id=SESSION_ID, prior_q1_operation_id=PREDECESSOR, mode='real', component='dq_pilot',
                purpose=PURPOSE, checkpoint=str(CHECKPOINT), model_revision=REVISION,
                manifest_sha256=CHECKPOINT_MANIFEST, policy_sha256=POLICY_SHA256,
                files=files, supplementary=supplementary, ground_truth_used=False)


def asset_paths():
    cpu = {k: v for k, v in assets(OPERATIONS).items() if k != 'cpu_configuration'}
    return dict(**cpu, python_binary=host.PYTHON, verification_launcher=CODE, host_adapter=host.HOST_CODE, stage_lease=LEASE_CODE,
                supervisor=NATIVE/'research/dq_pilot53_supervisor.py',
                cpu_postflight=NATIVE/'scripts/run_dq_e1_multivisual.py',
                checkpoint_integrity=NATIVE/'scripts/check_dq_pilot53_processor.py',
                runtime_implementation=NATIVE/'research/dq_pilot_gb10_runtime_v1.py')


def build_plan(expected, *, files, image_id):
    require(image_id is None, 'esta operación usa únicamente cgroup de host')
    return dict(contract_version='atlas-dq-checkpoint-plan-v1', operation_sha256=digest(expected),
                **{k: expected[k] for k in ('operation_id', 'session_id', 'mode', 'purpose', 'policy_sha256')},
                files=files, image_id=image_id, checkpoint=expected['checkpoint'],
                checkpoint_manifest_sha256=CHECKPOINT_MANIFEST, block_bytes=BLOCK_BYTES,
                read_strategy='RWF_DONTCACHE', memory_max=MEMORY_MAX,
                minimum_host_available=MIN_AVAILABLE, timeout_seconds=600,
                maximum_launches=1, retries=0, maximum_model_loads=0, maximum_generate_calls=0)


class VerificationPort(GroupedPort):
    def verify_packet(self):
        doc = read(self.packet/'plan.pending.json')
        expected = self.fetch_expected()
        paths = asset_paths()
        files, supplementary = inventory()
        require(expected == operation(self.plan['operation_id'], files, supplementary)
                and doc == dict(expected=expected, plan=self.plan, plan_sha256=digest(self.plan))
                and self.plan == build_plan(expected, files={k: file_digest(v.read_bytes()) for k, v in paths.items()},
                                           image_id=None),
                'operación, checkpoint o código divergente')
        return paths

    def preflight(self, plan):
        proof = super().preflight(plan)
        # A zero-length read can succeed even on an unsupported filesystem.
        # Exercise the flag with a disposable byte on the checkpoint device.
        with TemporaryFile(dir=self.output.parent) as probe:
            require(os.fstat(probe.fileno()).st_dev == self.checkpoint.stat().st_dev,
                    'el sondeo de lectura no comparte el dispositivo del checkpoint')
            probe.write(b'x')
            probe.flush()
            sample = bytearray(1)
            require(os.preadv(probe.fileno(), [sample], 0, RWF_DONTCACHE) == 1 and sample == b'x',
                    'sondeo RWF_DONTCACHE inválido')
        return dict(proof, block_bytes=BLOCK_BYTES, shard_probe_bytes_read=0,
                    model_loads=0, generate_calls=0, read_strategy='RWF_DONTCACHE',
                    kernel_release=platform.release())

    def start(self, plan):
        paths = self.verify_packet()
        owner = read(self.lease.owner)
        require(plan == self.plan and owner['operation_sha256'] == plan['operation_sha256']
                and owner['operation_id'] == plan['operation_id']
                and host._unit(self.unit)['LoadState'] == 'not-found'
                and host._other_pipeline_absent() and not host.ollama_models() and not host._cuda_pids(),
                'permiso, exclusividad o unidad de verificación divergente')
        self.control.mkdir(mode=0o700)
        publish(self.control/'authorization.json', native_bytes(dict(
            operation_sha256=plan['operation_sha256'], plan_sha256=digest(plan), purpose=PURPOSE)))
        return self.launch_worker(plan, paths['cpu_worker'], '--control', self.control,
                                  '--checkpoint', self.checkpoint,
                                  '--verification-plan', self.packet/'plan.pending.json')


def valid_receipt(receipt, expected):
    files = receipt['files']
    return (receipt['operation_sha256'] == digest(expected)
            and receipt['model_loads'] == receipt['generate_calls'] == 0
            and receipt['block_bytes'] == BLOCK_BYTES
            and receipt['bytes_verified'] == sum(row['size_bytes'] for row in expected['files'].values())
            and receipt['shard_count'] == 4 and set(files) == set(expected['files'])
            and all(row['sha256'] == expected['files'][name]['sha256']
                    and row['bytes_read'] == expected['files'][name]['size_bytes']
                    and row['strategy'] == 'RWF_DONTCACHE' for name, row in files.items()))


class VerificationSupervisor(VisualSupervisor):
    modes = ('real',)
    build_plan = staticmethod(build_plan)

    def _publish(self, plan, terminal):
        publish(self.inbox/'terminal.json', native_bytes(terminal))

    def _terminal(self, expected, verdict, observed, output):
        status = verdict['status']
        reason = verdict['stop_reason']
        receipt_sha = None
        if status == 'SUCCEEDED':
            try:
                path = self.worker.control/'checkpoint-verification.json'
                raw = path.read_bytes()
                receipt = read(path)
                require(raw == native_bytes(receipt) and observed['policy_compliant'] and valid_receipt(receipt, expected),
                        'verificación o liberación sin acreditar')
                receipt_sha = file_digest(raw)
            except (OSError, ValueError, KeyError, TypeError):
                status, reason = 'FAILED', 'verification_receipt_or_postflight_invalid'
        return dict(contract_version='atlas-dq-checkpoint-terminal-v1', status=status, stop_reason=reason,
                    operation_id=expected['operation_id'], operation_sha256=digest(expected),
                    purpose=PURPOSE, postflight_sha256=digest(observed), receipt_sha256=receipt_sha)


def prepare():
    operation_id = str(uuid4())
    root = OPERATIONS/operation_id
    files, supplementary = inventory()
    root.mkdir(parents=True, mode=0o700)
    expected = operation(operation_id, files, supplementary)
    plan = build_plan(expected, files={k: file_digest(v.read_bytes()) for k, v in asset_paths().items()},
                      image_id=None)
    publish(root/'packet/plan.pending.json', native_bytes(dict(expected=expected, plan=plan, plan_sha256=digest(plan))))
    return root


def preflight(root, worker, expected, plan):
    require(not (root/'preflight.json').exists(), 'el preflight sellado ya existe. Se repetirá en vivo al autorizar')
    with worker.lease._guard(reject_busy=True):
        require(not worker.lease.owner.exists()
                and not (worker.lease.root/f'{digest(expected)}.claim.json').exists(), 'lease ocupado o consumido')
        proof = worker.preflight(plan)
        require(_snapshot_ok(proof) and proof['exclusive_pipeline_checked'] is True, 'preflight no conforme')
    report = dict(status='PASS_NO_INFERENCE', proof=proof, checked_at_utc=datetime.now(timezone.utc).isoformat(),
                  worker_starts=0, model_loads=0, generate_calls=0)
    publish(root/'preflight.json', native_bytes(report))
    request = dict(contract_version='atlas-dq-checkpoint-authorization-request-v1', purpose=PURPOSE,
                   operation_id=expected['operation_id'], operation_sha256=digest(expected), plan_sha256=digest(plan),
                   preflight_sha256=file_digest((root/'preflight.json').read_bytes()), maximum_launches=1, approved=False)
    publish(root/'authorization.request.json', native_bytes(request))
    return request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'preflight', 'run-authorized', 'reconcile'))
    parser.add_argument('--operation')
    parser.add_argument('--authorization', type=Path)
    parser.add_argument('--approved-sha256')
    args = parser.parse_args()
    if args.action == 'prepare':
        print(prepare())
        return
    operation_id = str(UUID(args.operation))
    root = OPERATIONS/operation_id
    packet = root/'packet'
    doc = read(packet/'plan.pending.json')
    expected, plan = doc['expected'], doc['plan']
    require(expected['operation_id'] == operation_id and root.resolve() == root, 'identidad de expediente divergente')
    lease = StageLease.for_host()
    worker = VerificationPort(plan=plan, packet=packet, checkpoint=CHECKPOINT, control=root/'dq56-control',
                              output=root/'execution', fetch_expected=lambda: read(packet/'plan.pending.json')['expected'],
                              lease=lease)
    supervisor = VerificationSupervisor(state=root/'state', inbox=root, lease=lease, worker=worker)
    if args.action == 'preflight':
        result = preflight(root, worker, expected, plan)
    elif args.action == 'run-authorized':
        require(args.authorization is not None and args.approved_sha256, 'se requiere autorización expresa')
        proof = read(root/'preflight.json')['proof']
        request = read(root/'authorization.request.json')
        require(proof['expected_operation_sha256'] == request['operation_sha256'] == digest(expected)
                and proof['verified_plan_sha256'] == request['plan_sha256'] == digest(plan)
                and request['preflight_sha256'] == file_digest((root/'preflight.json').read_bytes()),
                'preflight de otra operación')
        def cancel(_signal, _frame):
            if worker.control.is_dir():
                (worker.control/'cancel.requested').touch()
        signal.signal(signal.SIGINT, cancel)
        signal.signal(signal.SIGTERM, cancel)
        result = supervisor.run(expected, plan, authorization=read(args.authorization),
                                approved_sha256=args.approved_sha256, output=worker.output)
    else:
        result = supervisor.reconcile(expected, output=worker.output)
    print(native_bytes(result).decode(), end='')


if __name__ == '__main__':
    main()
