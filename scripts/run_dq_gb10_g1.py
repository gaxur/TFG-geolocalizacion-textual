"""Prepara el paquete G1 y ejecuta su carga solo mediante autorización independiente."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from math import isfinite
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import UUID, uuid4

from research import dq_pilot56_host as host, dq_pilot56_isolation as isolation
from research.dq_pilot53_supervisor import POLICY_SHA256, TIMEOUT, VisualSupervisor, _owned, _snapshot_ok
from research.dq_pilot_generation_transaction_v1 import sha_file
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest
from research.dq_pilot_stage_lease_v1 import LEASE_CODE, StageLease
from research.dq_pilot_supervised_visual_v1 import ContractError
from scripts import dq_gb10_g1_worker as loader
from scripts.dq_gb10_g0_worker import CAPABILITY, CUDA_BUILD, TORCH_VERSION
from scripts.prepare_dq_pilot52_visual import digest, native_bytes, publish, read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME

CODE = Path(__file__).resolve()
WORKER = Path(loader.__file__).resolve()
G0_ID = '47daed8a-b22d-4ffd-b399-88c31b46b317'
G0_PLAN_SHA = '71ea2e4bdc461984000cc50ce9772f76136e9a613841c603ec81d35b6f719559'


def g0_evidence(lease):
    root = lease.root.parent/'dq-gb10-g0-executable-v1'
    terminal_path = root/f'inbox/terminals/{G0_ID}.json'
    terminal = read(terminal_path)
    operation_sha = terminal['operation_sha256']
    saved = read(root/'state'/operation_sha/'decision.json')
    release_path = lease.root/f'{operation_sha}.release.json'
    release = read(release_path)
    receipt_path = root/'execution/receipt.json'
    require(saved['terminal'] == terminal and terminal['status'] == 'SUCCEEDED'
            and terminal['operation_id'] == G0_ID and terminal['release_verified'] is True
            and read(receipt_path)['plan_sha256'] == G0_PLAN_SHA
            and sha_file(receipt_path) == terminal['receipt_sha256']
            and digest(saved['postflight']) == terminal['postflight_sha256'] == release['postflight_sha256']
            and release['terminal_sha256'] == digest(terminal) and release['cgroup_state'] == 'removed',
            'falta cierre acreditado de G0')
    return dict(terminal_sha256=sha_file(terminal_path), release_sha256=sha_file(release_path),
                receipt_sha256=terminal['receipt_sha256'], plan_sha256=G0_PLAN_SHA)


ROOT_NAME = 'dq-gb10-g1-pinned-v3'
PINNED_V2_ID = '3d06b79a-6b69-412b-8e23-fca78c4c9d56'
PINNED_V2_PLAN_SHA = '5b071d3353b412cfb835f00c5943bcc8ee87bb2f528d5c1ed2763e17a7106abf'
FAILED_G1_ID = 'a9a11a6f-6bdf-4175-976b-872e6037938a'
FAILED_G1_PLAN_SHA = 'd89c55f5351e2bd30d4c4dfb015f157a4472ebe2fee9a045dc453965b632516c'


def failed_g1_evidence(lease):
    root = lease.root.parent/'dq-gb10-g1-executable-v1'
    plan = read(root/'packet/plan.json')
    original = root/'source-at-launch'
    terminal_path = root/f'inbox/terminals/{FAILED_G1_ID}.json'
    terminal = read(terminal_path)
    op_sha = plan['plan']['operation_sha256']
    release_path = lease.root/f'{op_sha}.release.json'
    release = read(release_path)
    recovery = read(root/'state'/op_sha/'recovery-release.json')
    summary = read(root/'summary.json')
    require(plan['plan_sha256'] == digest(plan['plan']) == FAILED_G1_PLAN_SHA
            and sha_file(original/'dq_gb10_g1_worker.py') == plan['plan']['files']['worker']
            and sha_file(original/'run_dq_gb10_g1.py') == plan['plan']['files']['launcher']
            and terminal['status'] == 'STOPPED_MEMORY' and terminal['operation_id'] == FAILED_G1_ID
            and terminal['operation_sha256'] == op_sha and release['cgroup_state'] == 'removed'
            and release['terminal_sha256'] == digest(terminal)
            and release['postflight_sha256'] == digest(recovery) and recovery['resource_release_verified']
            and summary['telemetry_sha256'] == sha_file(root/'dq56-control/monitor.jsonl'),
            'evidencia del intento fallido divergente')
    return dict(terminal_sha256=sha_file(terminal_path), release_sha256=sha_file(release_path),
                summary_sha256=sha_file(root/'summary.json'), plan_sha256=FAILED_G1_PLAN_SHA)

def pinned_v2_evidence(lease):
    root = lease.root.parent/'dq-gb10-g1-pinned-v2'
    envelope = read(root/'packet/plan.json')
    prior = envelope['plan']
    path = root/f'inbox/terminals/{PINNED_V2_ID}.json'
    terminal = read(path)
    release_path = lease.root/f"{prior['operation_sha256']}.release.json"
    release = read(release_path)
    summary = read(root/'summary.json')
    require(envelope['plan_sha256'] == digest(prior) == PINNED_V2_PLAN_SHA
            and terminal['operation_id'] == PINNED_V2_ID and terminal['status'] == 'STOPPED_MEMORY'
            and terminal['operation_sha256'] == prior['operation_sha256'] and terminal['release_verified'] is True
            and terminal['postflight_sha256'] == release['postflight_sha256']
            and release['cgroup_state'] == 'removed' and release['terminal_sha256'] == digest(terminal)
            and summary['last_worker_event']['phase'] == 'verify_shard_before'
            and summary['evidence_sha256']['transfer.jsonl'] == sha_file(root/'dq56-control/transfer.jsonl')
            and sha_file(root/'source-at-launch/dq_gb10_g1_worker.py') == prior['files']['worker']
            and sha_file(root/'source-at-launch/run_dq_gb10_g1.py') == prior['files']['launcher'],
            'evidencia pinned v2 divergente')
    return dict(plan_sha256=PINNED_V2_PLAN_SHA, terminal_sha256=sha_file(path),
                release_sha256=sha_file(release_path), summary_sha256=sha_file(root/'summary.json'))


def assets(root):
    return dict(worker=WORKER, launcher=CODE, host=host.HOST_CODE, isolation=isolation.CODE,
                lease=LEASE_CODE, supervisor=host.ROOT/'research/dq_pilot53_supervisor.py',
                runtime=RUNTIME, runtime_receipt=root/'packet/host-runtime.json',
                gate=CODE.with_name('dq_gb10_g0_worker.py'),
                checkpoint_checker=CODE.with_name('check_dq_pilot53_processor.py'),
                shard_lease=CODE.with_name('dq_gb10_verified_shards.py'),
                checkpoint_header_reader=CODE.with_name('prepare_dq_gb10_qualification.py'))


def build(expected, *, files, image_id):
    op = expected['operation_id']
    require(type(op) is str and str(UUID(op,version=4)) == op
            and expected['session_id'] == f'dq-gb10-g1-{op}'
            and expected['mode'] == 'real' and expected['stage'] == loader.STAGE
            and expected['component'] == 'dq_gb10_load_probe' and expected['ground_truth_used'] is False
            and image_id is None, 'operación fuera de G1')
    cp = load_runtime_manifest(RUNTIME)
    return dict(contract='dq-gb10-g1-executable-v1', **{key:expected[key] for key in (
        'operation_id','session_id','stage','mode','g0_evidence','failed_g1_evidence','pinned_v2_evidence','checkpoint_shapes_sha256')},
        operation_sha256=digest(expected), policy_sha256=POLICY_SHA256, image_id=None, files=files,
        checkpoint_root=str(cp.checkpoint_root), checkpoint_manifest_sha256=cp.checkpoint_manifest_sha256,
        rename_map_sha256=loader.RENAME_SHA, timeout_seconds=TIMEOUT, maximum_launches=1, retries=0,
        transfer=loader.TRANSFER, verification=loader.VERIFICATION, budget=dict(loads=1,forwards=0,generations=0,chunk_bytes=loader.CHUNK_BYTES))


class G1Port(host.GB10HostPort):
    def verify_packet(self):
        root = self.packet.parent
        expected = self.fetch_expected()
        current = {k:sha_file(p) for k,p in assets(root).items()}
        require(self.plan == build(expected,files=current,image_id=None)
                and read(self.packet/'plan.json') == dict(plan=self.plan,plan_sha256=digest(self.plan))
                and read(self.packet/'host-runtime.json') == host.runtime_receipt(self.python,RUNTIME)
                and expected['g0_evidence'] == g0_evidence(self.lease)
                and expected['failed_g1_evidence'] == failed_g1_evidence(self.lease)
                and expected['pinned_v2_evidence'] == pinned_v2_evidence(self.lease)
                and self.plan['checkpoint_shapes_sha256'] == loader.check_static(self.checkpoint)
                and self.plan['checkpoint_manifest_sha256'] == sha_file(self.checkpoint/'atlas-checkpoint-manifest.json'),
                'archivos, runtime o plan G1 divergentes')
        return current

    def start(self, plan):
        owner = read(self.lease.owner)
        require(owner['operation_sha256'] == plan['operation_sha256'] and owner['operation_id'] == plan['operation_id'],
                'StageLease G1 sin poseedor válido')
        self.verify_packet()
        require(plan == self.plan and host._unit(self.unit)['LoadState'] == 'not-found'
                and not host.ollama_models() and not host._cuda_pids() and host._other_pipeline_absent(),
                'recursos G1 cambiaron antes del arranque')
        self.control.mkdir(mode=0o700)
        host.command('systemd-run','--user','--quiet','--service-type=exec','--remain-after-exit','--expand-environment=no',
            '--unit='+self.unit,'--description='+self.label,'--working-directory='+str(host.ROOT),
            '--property=KillMode=control-group','--property=TimeoutStopSec=10s','--property=Restart=no',
            '--property=RuntimeMaxSec='+str(plan['timeout_seconds']),'--property=UMask=0077',*isolation.PROPERTIES,
            '--property=StandardInput=null','--property=StandardError=inherit',
            '--property=StandardOutput=append:'+str(self.control/'worker.log'),
            '--property=UnsetEnvironment=PYTHONPATH PYTHONHOME HF_DEACTIVATE_ASYNC_LOAD CUDA_VISIBLE_DEVICES',
            *(f'--setenv={name}={value}' for name,value in host.ENV.items()),'--',
            *isolation.launch(self.python,self.control/'armed',WORKER,'--root',self.packet.parent,
                              '--lease-root',self.lease.root,'--checkpoint',self.checkpoint))
        row = host._unit(self.unit)
        identity = dict(unit=self.unit,invocation_id=row['InvocationID'],pid=int(row['MainPID']),
                        cgroup_path=row['ControlGroup'],operation_sha256=plan['operation_sha256'])
        _owned(plan,identity)
        require(self._ours(identity)['ActiveState'] == 'active'
                and host._cgroup(identity['pid']) == identity['cgroup_path'], 'cgroup G1 no acreditado')
        return identity


def verify_receipt(expected, observed, output):
    proof = observed['dq_post_exit']
    receipt = read(output/'receipt.json')
    root = output.parent
    op_sha = digest(expected)
    identity = dict(unit=proof['unit'],invocation_id=proof['invocation_id'],pid=proof['launch_pid'],
                    cgroup_path=proof['cgroup_path'],operation_sha256=op_sha)
    m = receipt['measurements']
    manifest = read(Path(read(root/'packet/plan.json')['plan']['checkpoint_root'])/'atlas-checkpoint-manifest.json')
    require(receipt['contract']=='dq-gb10-g1-receipt-v1' and receipt['status']=='PASS'
            and receipt['operation_id']==expected['operation_id'] and receipt['operation_sha256']==op_sha
            and receipt['plan_sha256']==read(root/'packet/plan.json')['plan_sha256']
            and receipt['identity']==identity==read(root/'dq56-control/armed')
            and receipt['checkpoint_loads']==1 and receipt['forwards']==receipt['generations']==0
            and m['parameter_tensors']==loader.EXPECTED_TENSORS and m['parameter_values']==loader.EXPECTED_VALUES
            and m['renamed_keys']==loader.EXPECTED_RENAMED and m['rotary_buffers']==loader.EXPECTED_BUFFERS
            and m['weights_bytes']==2*loader.EXPECTED_VALUES
            and m['transfer']==loader.TRANSFER and m['verification']==loader.VERIFICATION
            and m['transfer_trace_sha256']==sha_file(root/'dq56-control/transfer.jsonl')
            and len(m['shards'])==len(manifest['shards'])
            and all((x['name'],x['sha256'],x['tensors'])==(y['filename'],y['sha256'],y['tensor_count'])
                    for x,y in zip(m['shards'],manifest['shards'],strict=True))
            and sum(x['bytes'] for x in m['shards'])==m['weights_bytes']
            and m['torch']==TORCH_VERSION and m['cuda_build']==CUDA_BUILD and m['capability']==list(CAPABILITY)
            and 'GB10' in m['gpu'] and m['transformers']=='5.9.0' and m['dtype']=='bfloat16'
            and m['rotary_dtype']=='float32' and m['attention']=='sdpa' and m['device']=='cuda:0'
            and m['cuda_peak_reserved_bytes']>=m['cuda_peak_allocated_bytes']>=m['weights_bytes']
            and m['cuda_allocated_after_release_bytes']==0
            and all(isfinite(m[k]) and m[k]>=0 for k in ('load_wall_ms','release_ms','meta_construction_ms','rope_ms','cuda_init_ms','staging_setup_ms','preverify_wall_ms')),
            'recibo de carga G1 divergente')
    return sha_file(output/'receipt.json')


class G1Supervisor(VisualSupervisor):
    build_plan = staticmethod(build)

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status, reason = verdict['status'], verdict['stop_reason']
        receipt_sha = None
        if status == 'SUCCEEDED':
            if observed['policy_compliant']:
                try:
                    receipt_sha = verify_receipt(expected,observed,output)
                except (OSError, ValueError, KeyError, TypeError, ContractError):
                    status,reason='FAILED','missing_or_invalid_g1_receipt'
            else:
                status,reason='FAILED','postflight_not_verified'
        return dict(contract='dq-gb10-g1-terminal-v1',operation_id=expected['operation_id'],operation_sha256=digest(expected),
                    status=status,stop_reason=reason,receipt_sha256=receipt_sha,postflight_sha256=digest(observed),
                    release_verified=observed['resource_release_verified'])


def get_worker(root, lease):
    plan = read(root/'packet/plan.json')['plan']
    return G1Port(plan=plan,packet=root/'packet',checkpoint=Path(plan['checkpoint_root']),
                  control=root/'dq56-control',output=root/'execution',
                  fetch_expected=lambda:read(root/'expected.json'),lease=lease)


def preflight(root, lease):
    worker = get_worker(root,lease)
    plan = worker.plan
    with lease._guard(reject_busy=True):
        require(not lease.owner.exists() and not (lease.root/f"{plan['operation_sha256']}.claim.json").exists(),
                'StageLease ocupado o plan G1 consumido')
        snapshot = worker.preflight(plan)
        require(_snapshot_ok(snapshot) and snapshot['exclusive_pipeline_checked']
                and snapshot['expected_operation_sha256']==plan['operation_sha256']
                and snapshot['verified_plan_sha256']==digest(plan),'preflight DQ56 no conforme')
        with TemporaryDirectory(prefix='dq-g1-preflight-') as temp:
            gate = Path(temp)/'validate-only'
            gate.touch()
            text = host.command('systemd-run','--user','--quiet','--wait','--pipe','--collect','--expand-environment=no',
                '--property=RuntimeMaxSec=30',*isolation.PROPERTIES,'--setenv=CUDA_VISIBLE_DEVICES=','--',
                *isolation.launch(host.PYTHON,gate,WORKER,'--root',root,'--lease-root',lease.root,
                                  '--checkpoint',worker.checkpoint,'--validate-only'),timeout=35)
        proof = json.loads(text)
        require(proof==dict(status='PASS_NO_CUDA',operation_id=plan['operation_id'],operation_sha256=plan['operation_sha256'],
                            plan_sha256=digest(plan),checkpoint_loads=0,forwards=0,generations=0,shard_read_leases=4,
                            checkpoint_shapes_sha256=plan['checkpoint_shapes_sha256']),'preflight del worker divergente')
    return dict(status='PASS_OFFLINE',checked_at_utc=datetime.now(timezone.utc).isoformat(),
                snapshot=snapshot,worker_validate_only=proof,plan_sha256=digest(plan))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','preflight','run-authorized','reconcile'))
    parser.add_argument('--authorization',type=Path)
    parser.add_argument('--approved-sha256')
    args = parser.parse_args()
    lease = StageLease.for_host()
    root = lease.root.parent/ROOT_NAME
    require(Path(sys.prefix)==host.PYTHON.parent.parent,'intérprete divergente')
    if args.action == 'prepare':
        evidence = g0_evidence(lease)
        checkpoint = Path(load_runtime_manifest(RUNTIME).checkpoint_root)
        previous = read(lease.root.parent/'dq-gb10-qualification-e1-v1/preflight.json')['meta']
        require(previous['official_rename_map_sha256'] == loader.RENAME_SHA and previous['rotary_cpu_reconstruction']
                and previous['parameter_tensors']==loader.EXPECTED_TENSORS, 'preflight meta divergente')
        op = str(uuid4())
        expected = dict(contract='dq-gb10-g1-operation-v1',operation_id=op, session_id=f'dq-gb10-g1-{op}',
                        stage=loader.STAGE,mode='real',component='dq_gb10_load_probe',ground_truth_used=False,
                        g0_evidence=evidence,failed_g1_evidence=failed_g1_evidence(lease), pinned_v2_evidence=pinned_v2_evidence(lease),
                        checkpoint_shapes_sha256=loader.check_static(checkpoint))
        root.mkdir(mode=0o700)
        publish(root/'expected.json',native_bytes(expected))
        publish(root/'packet/host-runtime.json',native_bytes(host.runtime_receipt(host.PYTHON,RUNTIME)))
        plan = build(expected,files={k:sha_file(p) for k,p in assets(root).items()},image_id=None)
        publish(root/'packet/plan.json',native_bytes(dict(plan=plan,plan_sha256=digest(plan))))
        print(native_bytes(dict(operation_id=op,plan_sha256=digest(plan))).decode(),end='')
        return
    if args.action == 'preflight':
        outcome = preflight(root,lease)
        if not (root/'preflight.json').exists():
            publish(root/'preflight.json',native_bytes(outcome))
        print(native_bytes(outcome).decode(),end='')
        return
    worker = get_worker(root,lease)
    expected = worker.fetch_expected()
    supervisor = G1Supervisor(state=root/'state',inbox=root/'inbox',lease=lease,worker=worker)
    if args.action == 'run-authorized':
        require(args.authorization and args.approved_sha256,'falta autorización expresa G1')
        offline = read(root/'preflight.json')
        require(offline['status']=='PASS_OFFLINE' and offline['plan_sha256']==digest(worker.plan)
                and offline['worker_validate_only']['plan_sha256']==digest(worker.plan),'preflight de otro plan')
        terminal=supervisor.run(expected,worker.plan,authorization=read(args.authorization),
                                approved_sha256=args.approved_sha256,output=worker.output)
    else:
        terminal=supervisor.reconcile(expected,output=worker.output)
    print(native_bytes(terminal).decode(),end='')


if __name__ == '__main__':
    main()
