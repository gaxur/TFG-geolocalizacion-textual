"""Preparación y lanzamiento autorizado de la única sonda GPU G0."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from math import isfinite
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from research import dq_pilot56_host as host, dq_pilot56_isolation as isolation
from research.dq_pilot53_supervisor import POLICY_SHA256, VisualSupervisor, _owned, _snapshot_ok
from research.dq_pilot_generation_transaction_v1 import sha_file
from research.dq_pilot_stage_lease_v1 import LEASE_CODE, StageLease
from research.dq_pilot_supervised_visual_v1 import ContractError
from scripts.dq_gb10_g0_worker import CAPABILITY, CUDA_BUILD, SCRATCH_LIMIT, SHAPE, TORCH_VERSION
from scripts.prepare_dq_pilot52_visual import digest, native_bytes, publish, read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME

CODE = Path(__file__).resolve()
WORKER = host.ROOT / 'scripts/dq_gb10_g0_worker.py'
REFERENCE = '5f7e67faffe789266822439598da1feb2fbb7850bf23ef8181f1dfc9130608d6'
IDENTIFIER = '47daed8a-b22d-4ffd-b399-88c31b46b317'
STAGE = 'G0_SYNTHETIC_SM121_BF16_SDPA'


def assets(root):
    return dict(worker=WORKER, launcher=CODE, host=host.HOST_CODE, isolation=isolation.CODE,
                lease=LEASE_CODE, supervisor=host.ROOT/'research/dq_pilot53_supervisor.py',
                runtime=RUNTIME, runtime_receipt=root/'packet/host-runtime.json')


def expected_operation():
    return dict(contract='dq-gb10-g0-operation-v1', operation_id=IDENTIFIER,
                session_id=f'dq-gb10-g0-{IDENTIFIER}', stage=STAGE, mode='real', component='dq_gb10_probe',
                ground_truth_used=False, reference_plan_sha256=REFERENCE)


def build(expected, *, files, image_id):
    require(expected == expected_operation() and image_id is None, 'operación fuera de G0')
    return dict(contract='dq-gb10-g0-executable-v1', **{k:expected[k] for k in (
        'operation_id','session_id','stage','mode','reference_plan_sha256')},
        operation_sha256=digest(expected), policy_sha256=POLICY_SHA256, image_id=None, files=files,
        budget=dict(scratch_bytes=SCRATCH_LIMIT, official_loads=0, visual_forwards=0, generations=0),
        timeout_seconds=30, maximum_launches=1, retries=0)


class G0Port(host.GB10HostPort):
    def verify_packet(self):
        root = self.packet.parent
        current = {k:sha_file(p) for k,p in assets(root).items()}
        require(self.plan == build(self.fetch_expected(), files=current, image_id=None)
                and read(self.packet/'plan.json') == dict(plan=self.plan, plan_sha256=digest(self.plan))
                and read(self.packet/'host-runtime.json') == host.runtime_receipt(self.python, RUNTIME)
                and sha_file(self.lease.root.parent/'dq-gb10-qualification-e1-v1/plan.pending.json') == REFERENCE,
                'archivos, runtime o plan G0 divergentes')
        return current

    def start(self, plan):
        owner = read(self.lease.owner)
        require(owner['operation_sha256'] == plan['operation_sha256'] and owner['operation_id'] == IDENTIFIER,
                'StageLease G0 sin poseedor válido')
        self.verify_packet()
        require(plan == self.plan and host._unit(self.unit)['LoadState'] == 'not-found'
                and not host.ollama_models() and not host._cuda_pids() and host._other_pipeline_absent(),
                'recursos G0 cambiaron antes de arrancar')
        self.control.mkdir(mode=0o700)
        host.command('systemd-run','--user','--quiet','--service-type=exec','--remain-after-exit','--expand-environment=no',
            '--unit='+self.unit, '--description='+self.label, '--working-directory='+str(host.ROOT),
            '--property=KillMode=control-group','--property=TimeoutStopSec=10s','--property=Restart=no',
            '--property=RuntimeMaxSec=30','--property=UMask=0077', *isolation.PROPERTIES,
            '--property=StandardInput=null','--property=StandardError=inherit',
            '--property=StandardOutput=append:'+str(self.control/'worker.log'),
            '--property=UnsetEnvironment=PYTHONPATH PYTHONHOME HF_DEACTIVATE_ASYNC_LOAD CUDA_VISIBLE_DEVICES',
            *(f'--setenv={name}={value}' for name,value in host.ENV.items()), '--',
            *isolation.launch(self.python,self.control/'armed',WORKER,'--root',self.packet.parent,'--lease-root',self.lease.root))
        row = host._unit(self.unit)
        identity = dict(unit=self.unit, invocation_id=row['InvocationID'], pid=int(row['MainPID']),
                        cgroup_path=row['ControlGroup'], operation_sha256=plan['operation_sha256'])
        _owned(plan, identity)
        require(self._ours(identity)['ActiveState'] == 'active'
                and host._cgroup(identity['pid']) == identity['cgroup_path'], 'cgroup G0 no acreditado')
        return identity


def verify_receipt(expected, observed, output):
    receipt = read(output/'receipt.json')
    proof = observed['dq_post_exit']
    root = output.parent
    operation_sha = digest(expected)
    identity = read(root/'dq56-control/armed')
    measurements = receipt['measurements']
    require(receipt['contract'] == 'dq-gb10-g0-receipt-v1' and receipt['status'] == 'PASS'
            and receipt['operation_id'] == expected['operation_id'] and receipt['operation_sha256'] == operation_sha
            and receipt['plan_sha256'] == read(root/'packet/plan.json')['plan_sha256']
            and receipt['checkpoint_loads'] == receipt['forwards'] == receipt['generations'] == 0
            and receipt['identity'] == identity
            and identity == dict(unit=proof['unit'], invocation_id=proof['invocation_id'], pid=proof['launch_pid'],
                                 cgroup_path=proof['cgroup_path'], operation_sha256=operation_sha)
            and measurements['correct'] is True and measurements['torch'] == TORCH_VERSION
            and measurements['cuda_build'] == CUDA_BUILD and measurements['capability'] == list(CAPABILITY)
            and 'GB10' in measurements['gpu'] and measurements['dtype'] == 'bfloat16'
            and measurements['operation'] == 'scaled_dot_product_attention' and measurements['shape'] == list(SHAPE)
            and 0 < measurements['cuda_peak_allocated_bytes'] <= SCRATCH_LIMIT
            and measurements['cuda_peak_reserved_bytes'] >= measurements['cuda_peak_allocated_bytes']
            and measurements['cuda_allocated_after_release_bytes'] == 0
            and all(isfinite(measurements[k]) and measurements[k]>=0 for k in ('sdpa_cuda_ms','runtime_setup_ms','wall_ms')),
            'recibo técnico CUDA divergente')
    return sha_file(output/'receipt.json')


class G0Supervisor(VisualSupervisor):
    build_plan = staticmethod(build)

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status, reason = verdict['status'], verdict['stop_reason']
        receipt_sha = None
        if status == 'SUCCEEDED':
            if observed['policy_compliant']:
                try:
                    receipt_sha = verify_receipt(expected, observed, output)
                except (OSError, ValueError, KeyError, TypeError, ContractError):
                    status, reason = 'FAILED', 'missing_or_invalid_g0_receipt'
            else:
                status, reason = 'FAILED', 'postflight_not_verified'
        return dict(contract='dq-gb10-g0-terminal-v1', operation_id=expected['operation_id'], operation_sha256=digest(expected),
                    status=status, stop_reason=reason, receipt_sha256=receipt_sha,
                    postflight_sha256=digest(observed), release_verified=observed['resource_release_verified'])


def get_worker(root, lease):
    expected = read(root/'expected.json')
    plan = read(root/'packet/plan.json')['plan']
    return G0Port(plan=plan, packet=root/'packet', checkpoint=None, control=root/'dq56-control',
                  output=root/'execution', fetch_expected=lambda:read(root/'expected.json'), lease=lease)


def preflight(root, lease):
    worker = get_worker(root, lease)
    plan = worker.plan
    with lease._guard(reject_busy=True):
        require(not lease.owner.exists() and not (lease.root/f"{plan['operation_sha256']}.claim.json").exists(),
                'StageLease ocupado o plan G0 consumido')
        snapshot = worker.preflight(plan)
        require(_snapshot_ok(snapshot) and snapshot['exclusive_pipeline_checked']
                and snapshot['expected_operation_sha256'] == plan['operation_sha256']
                and snapshot['verified_plan_sha256'] == digest(plan), 'preflight DQ56 no conforme')
        with TemporaryDirectory(prefix='dq-g0-preflight-') as temp:
            gate = Path(temp)/'validate-only'
            gate.touch()
            text = host.command('systemd-run','--user','--quiet','--wait','--pipe','--collect','--expand-environment=no',
                   '--property=RuntimeMaxSec=30', *isolation.PROPERTIES, '--setenv=CUDA_VISIBLE_DEVICES=',
                   '--', *isolation.launch(host.PYTHON,gate,WORKER,'--root',root,'--lease-root',lease.root,'--validate-only'),
                   timeout=35)
        proof = json.loads(text)
        require(proof == dict(status='PASS_NO_CUDA', operation_id=IDENTIFIER, operation_sha256=plan['operation_sha256'],
                              plan_sha256=digest(plan), checkpoint_loads=0, forwards=0, generations=0),
                'prueba del worker dedicado divergente')
    return dict(status='PASS_OFFLINE', checked_at_utc=datetime.now(timezone.utc).isoformat(),
                snapshot=snapshot, worker_validate_only=proof, plan_sha256=digest(plan))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare','preflight','run-authorized','reconcile'))
    parser.add_argument('--authorization', type=Path)
    parser.add_argument('--approved-sha256')
    args = parser.parse_args()
    lease = StageLease.for_host()
    root = lease.root.parent/'dq-gb10-g0-executable-v1'
    require(Path(sys.prefix) == host.PYTHON.parent.parent, 'intérprete divergente')
    if args.action == 'prepare':
        expected = expected_operation()
        require(sha_file(lease.root.parent/'dq-gb10-qualification-e1-v1/plan.pending.json') == REFERENCE,
                'plan de referencia divergente')
        root.mkdir(mode=0o700)
        publish(root/'expected.json', native_bytes(expected))
        publish(root/'packet/host-runtime.json', native_bytes(host.runtime_receipt(host.PYTHON,RUNTIME)))
        plan = build(expected, files={k:sha_file(p) for k,p in assets(root).items()}, image_id=None)
        publish(root/'packet/plan.json', native_bytes(dict(plan=plan, plan_sha256=digest(plan))))
        print(digest(plan))
        return
    if args.action == 'preflight':
        receipt = preflight(root,lease)
        if not (root/'preflight.json').exists():
            publish(root/'preflight.json', native_bytes(receipt))
        print(native_bytes(receipt).decode(), end='')
        return
    worker = get_worker(root,lease)
    expected = worker.fetch_expected()
    supervisor = G0Supervisor(state=root/'state', inbox=root/'inbox', lease=lease, worker=worker)
    if args.action == 'run-authorized':
        require(args.authorization and args.approved_sha256, 'falta autorización expresa G0')
        offline = read(root/'preflight.json')
        require(offline['status'] == 'PASS_OFFLINE' and offline['plan_sha256'] == digest(worker.plan)
                and offline['worker_validate_only']['plan_sha256'] == digest(worker.plan), 'preflight offline de otro plan')
        terminal = supervisor.run(expected,worker.plan,authorization=read(args.authorization),
                                  approved_sha256=args.approved_sha256,output=worker.output)
    else:
        terminal = supervisor.reconcile(expected,output=worker.output)
    print(native_bytes(terminal).decode(), end='')


if __name__ == '__main__':
    main()
