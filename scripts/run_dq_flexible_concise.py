"""Prepara y supervisa exclusivamente las tres operaciones aisladas FLEX-CPU-CONCISE-01."""
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import signal
import sys
from uuid import uuid4

from research import dq_pilot56_host as host
from research.dq_pilot53_supervisor import VisualSupervisor, _snapshot_ok
from research.dq_pilot_flexible_v1 import CONCISE_EXPERIMENT, build_concise_messages
from research.dq_pilot_stage_lease_v1 import StageLease
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME, prepare
from scripts.run_dq_cpu_resident import (
    CPUPort, MEMORY_MAX, PROPERTIES, assets, plan_builder, sandbox, validate_cpu_context,
)

CODE = Path(__file__).resolve()
CASES = {
    'E0': '24102f5d-20d6-4ed7-b5d7-a7a821d0c847',
    'E1': '12c0bd04-9eb7-41b8-8b87-73b0b674d955',
    'E2': 'bdef5167-0e28-432f-9a70-6f716ba3701a',
}
PILOT_SESSION = 'dq-iterative-235b3b55-4fe4-4b64-8fe6-cdcdfde4ed51'
AUDIT_SHA = '1d333022da9f1edffe781b680fcede5c736250c1c06b18e75e4eca193b529100'


def bound_assets(root):
    return {
        **assets(root), 'flexible_launch': CODE,
        'flexible_contract': host.ROOT/'research/dq_pilot_flexible_v1.py',
        'flexible_projection': host.ROOT/'research/dq_pilot_supervised_visual_v1.py',
        'flexible_processor': host.ROOT/'scripts/check_dq_pilot53_processor.py',
        'flexible_source': root/'experiment.json',
    }


def seal_expected(expected):
    """Vincula la solicitud DQ y su entrada con el formato nativo."""
    inputs = expected["input"]
    request = inputs["request"]
    request.pop("request_id", None)
    request["request_id"] = "dq-pilot13-round-request-sha256-" + digest(request)
    inputs["request_sha256"] = file_digest(native_bytes(request))
    expected["input_sha256"] = digest(inputs)
    return expected


def make_expected(source, pair, operation_id):
    expected = deepcopy(source)
    require(expected['session_id'] == PILOT_SESSION and source['operation_id'] == pair['source_operation_id'],
            'expediente fuera de los paneles de desarrollo del piloto')
    expected['operation_id'] = operation_id
    expected['session_id'] = f'dq-flex-cpu-{operation_id}'
    inp = expected['input']
    request = inp['request']
    require(file_digest(native_bytes(request)) == inp['request_sha256'] == pair['source_request_sha256']
            and request['session_id'] == PILOT_SESSION and expected['ground_truth_used'] is False,
            'solicitud histórica divergente')
    native = build_concise_messages(image_refs=[row['image_ref'] for row in request['images']],
                                    dialogue_history=request['history']['native_text'])
    messages = native.pop('messages')
    require(messages[1:] == request['native_messages'][1:]
            and digest(messages) == pair['concise_messages_sha256'], 'panel o contexto de prompt divergente')
    request.update(session_id=expected['session_id'], native_messages=messages, native_prompt_identity=native)
    request['processor_expectation']['input_tokens'] = pair['concise_input_tokens']
    return seal_expected(expected)


def prepare_case(stage, *, host_root, campaign, pair):
    baseline = host_root/'dq-integrated-e0'/f'dialoguevpr-q{int(stage[1:])+1}-{CASES[stage]}'
    source, context, panel = (read(baseline/f'{name}.json') for name in ('expected', 'context', 'panel'))
    validate_cpu_context(source, context, panel)
    expected = make_expected(source, pair, str(uuid4()))
    root = campaign/stage
    root.mkdir(mode=0o700)
    publish(root/'expected.json', native_bytes(expected))
    policy = (baseline/'cpu-policy.json').read_bytes()
    require(file_digest(policy) == pair['cpu_policy_sha256'], 'política archivada divergente')
    publish(root/'cpu-policy.json', policy)
    publish(root/'experiment.json', native_bytes(dict(experiment=CONCISE_EXPERIMENT, case=pair['case'],
            cohort='piloto de desarrollo Madrid E0–E2', baseline_operation_id=source['operation_id'],
            baseline_operation_sha256=digest(source), baseline_request_sha256=pair['source_request_sha256'],
            baseline_raw_commit_sha256=pair['raw_commit_sha256'], baseline_audit_sha256=AUDIT_SHA,
            baseline_input_tokens=pair['metrics']['input_tokens'], ground_truth_used=False)))
    runtime = host.runtime_receipt(host.PYTHON, RUNTIME)
    require(runtime == read(baseline/'packet/host-runtime.json'), 'runtime histórico no coincide (incluidos binario y paquetes)')
    checkpoint = Path(read(baseline/'packet/host-target.json')['checkpoint'])
    return prepare(expected, {**context, 'session_id':expected['session_id']}, panel,
                   media=host_root/'dq-integrated-e0'/'inbox'/'visual-media', checkpoint=checkpoint,
                   packet=root/'packet', image_id=None, host_runtime=runtime, host_output=root/'execution',
                   extra_assets=bound_assets(root), plan_builder=plan_builder(root))


class ConcisePort(CPUPort):
    def extra_assets(self):
        return bound_assets(self.packet.parent)


def get_case(root, stage, *, lease):
    expected = read(root/'expected.json')
    manifest = read(root/'packet/plan.pending.json')
    plan = manifest['plan']
    build = plan_builder(root)
    require(expected['stage'] == stage and expected['session_id'] == f"dq-flex-cpu-{expected['operation_id']}"
            and read(root/'experiment.json')['baseline_operation_id'] == CASES[stage]
            and plan == build(expected, files=plan['files'], image_id=None), 'operación experimental divergente')
    worker = ConcisePort(plan=plan, packet=root/'packet', checkpoint=Path(read(root/'packet/host-target.json')['checkpoint']),
                         control=root/'dq56-control', output=root/'execution', fetch_expected=lambda: read(root/'expected.json'),
                         lease=lease)
    return expected, manifest, build, worker


def preflight(root, stage, *, lease, save=True, case_loader=get_case):
    expected, manifest, _, worker = case_loader(root, stage, lease=lease)
    plan = manifest['plan']
    with lease._guard(reject_busy=True):
        require(not lease.owner.exists() and not (lease.root/f'{digest(expected)}.claim.json').exists(),
                'StageLease ocupado u operación consumida')
        snap = worker.preflight(plan)
        require(_snapshot_ok(snap) and snap['exclusive_pipeline_checked']
                and snap['expected_operation_sha256'] == digest(expected), 'preflight del host no conforme')
        proof = host.command('systemd-run', '--user', '--quiet', '--wait', '--pipe', '--collect',
            '--property=RuntimeMaxSec=30s', f'--property=MemoryMax={MEMORY_MAX}', *PROPERTIES,
            '--', *sandbox(host.PYTHON, '-Bs', assets(root)['cpu_worker'], '--packet', worker.packet,
                          '--control', worker.control, '--checkpoint', worker.checkpoint, '--output', worker.output,
                          '--validate-only'), timeout=35)
        receipt = json.loads(proof)
        require(receipt['status'] == 'PASS_NO_INFERENCE' and receipt['operation_sha256'] == digest(expected)
                and receipt['plan_sha256'] == manifest['plan_sha256'] and receipt['generate_calls'] == 0,
                'worker validate-only divergente')
    result = dict(snap, worker_validate_only=receipt, status='PASS_NO_INFERENCE',
                  checked_at_utc=datetime.now(timezone.utc).isoformat())
    if save:
        publish(root/'preflight.cpu.json', native_bytes(result))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'preflight', 'run-authorized', 'reconcile'))
    parser.add_argument('--stage', choices=tuple(CASES))
    parser.add_argument('--authorization', type=Path)
    parser.add_argument('--approved-sha256')
    args = parser.parse_args()
    lease = StageLease.for_host()
    require(Path(sys.prefix) == host.PYTHON.parent.parent, 'intérprete fuera del runtime fijado')
    campaign = lease.root.parent/'dq-flexible-concise-01'
    if args.action == 'prepare':
        require(args.stage is None, 'la preparación sella las tres parejas')
        audit_path = lease.root.parent.parent/'config/dq_flexible_concise_audit_v1.json'
        require(file_digest(audit_path.read_bytes()) == AUDIT_SHA, 'auditoría de origen divergente')
        audit = read(audit_path)
        campaign.mkdir(mode=0o700)
        for stage, pair in zip(CASES, audit['pairs'], strict=True):
            require(pair['case'] == f'FLEX-CPU-{stage}', 'caso fuera de orden')
            prepared = prepare_case(stage, host_root=lease.root.parent, campaign=campaign, pair=pair)
            print(native_bytes(dict(stage=stage, plan_sha256=prepared['plan_sha256'],
                                    operation_id=prepared['plan']['operation_id'])).decode(), end='', flush=True)
        return
    require(args.stage is not None, 'se requiere una etapa aislada')
    root = campaign/args.stage
    if args.action == 'preflight':
        print(native_bytes(preflight(root, args.stage, lease=lease, save=not (root/'preflight.cpu.json').exists())).decode(), end='')
        return
    expected, manifest, build, worker = get_case(root, args.stage, lease=lease)
    supervisor = VisualSupervisor(state=root/'state', inbox=root/'inbox', lease=lease, worker=worker)
    supervisor.build_plan = build
    if args.action == 'run-authorized':
        require(args.authorization and args.approved_sha256, 'aprobación explícita por operación requerida')
        saved = read(root/'preflight.cpu.json')['worker_validate_only']
        require(saved['plan_sha256'] == manifest['plan_sha256'] and saved['generate_calls'] == 0,
                'preflight guardado fuera de alcance')
        # La autorización aún se comprobará bajo StageLease en el supervisor.
        def cancel(_signum, _frame):
            if worker.control.is_dir():
                (worker.control/'cancel.requested').touch()
        signal.signal(signal.SIGINT, cancel)
        signal.signal(signal.SIGTERM, cancel)
        result = supervisor.run(expected, manifest['plan'], output=worker.output,
                                authorization=read(args.authorization), approved_sha256=args.approved_sha256)
    else:
        result = supervisor.reconcile(expected, output=worker.output)
    print(native_bytes({k:result[k] for k in ('operation_id', 'status', 'output_sha256')}).decode(), end='')


if __name__ == '__main__':
    main()
