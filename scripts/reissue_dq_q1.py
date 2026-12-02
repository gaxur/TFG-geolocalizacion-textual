"""Reemisión administrativa local de Q1 o Q2; no ejecuta inferencia."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path, PurePosixPath
import subprocess
from uuid import UUID, uuid4

from backend.atlas_api.dq_iterative_sessions import IterativeDialogueSessionService, utcnow
from backend.atlas_api.dq_supervised_sessions import _read_document
from research.dq_pilot53_supervisor import VisualSupervisor, check_authorization, launch_plan, postflight
from research.dq_pilot_iterative_controller_v1 import accumulated_description, digest_text
from research.dq_pilot56_host import CGROUPS, COUNTERS, _cuda_pids, _delta, _other_pipeline_absent, _unit
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_v1 import project_ct2l, project_qwen, validate_terminal
from research.dq_pilot_supervised_visual_v1 import digest, file_digest, project_question, require, visual_operation
from scripts.check_dq_pilot53_processor import CHECKPOINT_MANIFEST, check_checkpoint_files
from scripts.prepare_dq_pilot53_worker import RUNTIME
from scripts.run_dq_cpu_resident import plan_builder, validate_cpu_context

REISSUABLE = {'FAILED', 'STOPPED_MEMORY'}


def _uuid(value):
    return str(UUID(value)) == value


def _read(root, name):
    return json.loads(_read_document(root, name))


def _closure_inputs(previous, root, claim, *, cpu=False, approval_name="approval.operator.json"):
    intent, identity = _read(root, 'intent.json'), _read(root, 'identity.json')
    plan = intent['plan']
    run = root.parent.parent
    build = plan_builder(run) if cpu else launch_plan
    require(intent['lease'] == claim and plan == build(previous, files=plan['files'], image_id=None),
             'intento de reconciliación ajeno a la operación o política vigente')
    if cpu:
        require(_read(run, 'expected.json') == previous and _read(run/'packet', 'plan.pending.json') ==
                dict(plan=plan, plan_sha256=digest(plan), approved=False, gpu_authorized=False), 'paquete CPU anterior divergente')
        raw = _read_document(run, approval_name)
        require(file_digest(raw) == claim['authorization_sha256'], 'autorización CPU anterior divergente')
        check_authorization(plan, json.loads(raw), claim['authorization_sha256'],
                            now=datetime.fromtimestamp((root/'intent.json').stat().st_mtime, timezone.utc))
    return plan, identity


def _stable_samples(snapshot):
    rows = snapshot['samples']
    stamps = [row['monotonic_ns'] for row in rows]
    require(len(rows) == 5 and all(type(ns) is int and ns > 0 for ns in stamps)
            and all(a < b for a, b in zip(stamps, stamps[1:])), 'muestras de cierre desordenadas')
    require(all(type(row['host_available_bytes']) is int and row['host_available_bytes'] > 0
                and type(row['memory_psi_avg10']) in (int, float) and 0 <= row['memory_psi_avg10'] <= 100
                and row['cuda'] == row['ollama'] == []
                and all(type(row['vmstat'][k]) is int and row['vmstat'][k] >= 0 for k in COUNTERS) for row in rows),
            'muestras de reconciliación no válidas')
    available = [row['host_available_bytes'] for row in rows]
    require(snapshot['host_available_bytes'] == min(available)
            and snapshot['host_available_spread_bytes'] == max(available) - min(available)
            and snapshot['memory_psi_avg10'] == max(row['memory_psi_avg10'] for row in rows)
            and not any(_delta(a, b) for a, b in zip(rows, rows[1:])), 'resumen de cierre incoherente o inestable')


def _memory_stop_close(previous, terminal, original, root, claim, *, cpu=False):
    stop = dict(status='STOPPED_MEMORY', stop_reason='host_resource_guard')
    require(original['stop_reason'] == stop['stop_reason'] and original['timed_out'] is False
            and original['policy_compliant'] is False
            and VisualSupervisor._terminal(previous, stop, original, output=None) == terminal,
            'no consta el STOP original')
    plan, identity = _closure_inputs(previous, root, claim, cpu=cpu)
    if original['resource_release_verified'] is True and original['worker_close_verified'] is True:
        proof, snapshot = original['dq_post_exit'], original['host_snapshot']
        _stable_samples(snapshot)
        observed = dict(identity=identity, process=original['process'], cgroup_state=proof['cgroup_state'], host_snapshot=snapshot)
        require(original == postflight(plan, identity, observed, stop), 'postflight original no corresponde al cierre oficial')
        return original

    require(original['resource_release_verified'] is False and original['worker_close_verified'] is False,
            'cierre original ambiguo')
    recovered = _read(root, 'recovery-release.json')
    proof, snapshot = recovered['dq_post_exit'], recovered['host_snapshot']
    initial = original['host_snapshot']['samples']
    stamps = [row['monotonic_ns'] for row in initial + snapshot['samples']]
    require(len(initial) == 5 and all(type(ns) is int and ns > 0 for ns in stamps)
            and all(a < b for a, b in zip(stamps, stamps[1:])), 'reconciliación posterior no acreditada')
    _stable_samples(snapshot)
    observed = dict(identity=identity, process=recovered['process'], cgroup_state=proof['cgroup_state'], host_snapshot=snapshot)
    require(recovered == postflight(plan, identity, observed, dict(status='FAILED', stop_reason='release_reconciliation')),
            'postflight de reconciliación no corresponde al cierre oficial')
    return recovered


def _closed(previous, receipt, run, lease, *, cpu=False, approval_name="approval.operator.json"):
    op_sha = digest(previous)
    terminal = receipt['terminal']
    validate_terminal(previous, terminal)
    require(terminal['status'] in REISSUABLE and receipt['terminal_sha256'] == digest(terminal), 'terminal anterior divergente')
    root = run/'state'/op_sha
    decision = _read(root, 'decision.json')
    original = decision['postflight']
    process = terminal['process']
    require(decision['terminal'] == terminal and original['contract_version'] == 'atlas-dq-visual-postflight-v1'
            and digest(original) == terminal['evidence']['postflight_sha256'] and original['lease_operation_sha256'] == op_sha
            and original['policy_sha256'] == previous['policy_sha256'] and original['process'] == process
            and original['exclusive_lease_verified'] is True, 'postflight original o terminal divergente')
    release = _read(lease.root, f'{op_sha}.release.json')
    claim = _read(lease.root, f'{op_sha}.claim.json')
    binding = _read(lease.root, f'{op_sha}.execution.json')
    if terminal['status'] == 'STOPPED_MEMORY':
        post = _memory_stop_close(previous, terminal, original, root, claim, cpu=cpu)
    else:
        if cpu:
            _closure_inputs(previous, root, claim, cpu=True, approval_name=approval_name)
        post = original
    post_sha = digest(post)
    proof = post['dq_post_exit']
    unit = f"atlas-dq56-{previous['operation_id']}.service"
    cgroup = PurePosixPath(proof['cgroup_path'])
    require(post['lease_operation_sha256'] == op_sha
            and post['policy_sha256'] == previous['policy_sha256'] and post['process'] == process
            and all(post[k] is True for k in ('exclusive_lease_verified', 'resource_release_verified', 'worker_close_verified'))
            and post['cuda_pids'] == [] and process['terminated'] is True and not process['running'] and not process['restarting']
            and process['pid'] == 0, 'postflight de liberación no acredita cierre')
    require(release == dict(lease=claim, postflight_sha256=post_sha, execution_id=process['execution_id'],
                            cgroup_state='removed', terminal_sha256=receipt['terminal_sha256'])
            and claim['contract_version'] == 'atlas-dq-exclusive-stage-lease-v1'
            and claim['operation_sha256'] == op_sha
            and all(claim[key] == previous[key] for key in ('session_id', 'operation_id', 'component', 'mode'))
            and binding == dict(lease_id=claim['lease_id'], execution_id=process['execution_id'], cgroup_path=str(cgroup))
            and proof['invocation_id'] == process['execution_id'] and proof['cgroup_state'] == 'removed'
            and cgroup.is_relative_to('/user.slice') and '..' not in cgroup.parts and cgroup.name == proof['unit'] == unit,
            'recibo de liberación o identidad de cgroup divergente')
    return proof, post_sha


def _verify_idle(proof, *, cpu=False):
    row = _unit(proof['unit'])
    allowed_group = ('', proof['cgroup_path']) if cpu else ('',)
    require(row['MainPID'] == '0' and row['ControlGroup'] in allowed_group
            and (row['LoadState'] == 'not-found' or (row['InvocationID'] == proof['invocation_id']
                 and row['SubState'] in ('failed', 'dead', 'exited'))), 'unidad anterior todavía activa o sustituida')
    require((CGROUPS/'cgroup.controllers').is_file()
            and not (CGROUPS/proof['cgroup_path'].lstrip('/')).exists()
            and not any(CGROUPS.glob('user.slice/user-*.slice/user@*.service/**/atlas-dq56-*.service'))
            and _other_pipeline_absent() and not _cuda_pids(), 'cgroup, worker o proceso CUDA residual/no verificable')


def _verify_checkpoint(expected):
    require(file_digest(RUNTIME.read_bytes()) == expected['configuration_sha256'], 'configuración oficial divergente')
    spec = load_runtime_manifest(RUNTIME)
    require(spec.checkpoint_manifest_sha256 == CHECKPOINT_MANIFEST, 'manifiesto de checkpoint divergente')
    check_checkpoint_files(Path(spec.checkpoint_root))  # solo hashes; no importa AutoProcessor ni abre pesos.


def _verify_cpu_context(supervisor, bridge, previous, context, visual, run):
    state, receipts, artifacts = bridge['state'], bridge['receipts'], bridge['artifacts']
    validate_cpu_context(previous, context, visual['approved_panel'])
    require(context == _read(run, 'context.json') and visual['approved_panel'] == _read(run, 'panel.json'),
            'contexto CPU distinto del paquete anterior')

    def succeeded(stage, component):
        matches = [r for r in receipts.values() if (r['terminal']['stage'], r['terminal']['component'],
                   r['terminal']['status']) == (stage, component, 'SUCCEEDED')]
        require(len(matches) == 1, f'recibo {stage}/{component} no inequívoco')
        row = matches[0]
        validate_terminal(row['operation'], row['terminal'])
        require(row['terminal_sha256'] == digest(row['terminal']), 'recibo previo divergente')
        supervisor._check_host_release(row['operation'], row['terminal'])
        return row

    original, turns = state['original_description'], state['turns']
    for i, record in enumerate(state['rounds']):
        stage = f'E{i}'
        accumulated = accumulated_description(original, turns[:i])
        prior = dict(state, round_index=i, turns=turns[:i], accumulated_description=accumulated)
        qwen, ct2l = (succeeded(stage, c) for c in ('qwen', 'crosstext2loc'))
        meaning = project_qwen(qwen['operation'], prior, qwen['terminal']['result'])
        ranking = project_ct2l(ct2l['operation'], prior, ct2l['terminal']['result'])
        reserve = artifacts[record['reserve_ref']]
        require(record['round_index'] == record['source_answer_count'] == i and
                record['accumulated_description_sha256'] == digest_text(accumulated) and
                meaning == artifacts[record['interpretation_ref']] and digest(meaning) == record['interpretation_sha256'] and
                ranking == artifacts[record['ranking_ref']] and digest(ranking) == record['ranking_sha256'] and
                digest(reserve) == record['reserve_sha256'] and reserve['source_ranking_sha256'] == record['ranking_sha256'] and
                len(reserve['results']) == 20 and reserve['results'] == ranking['results'][:20], 'linaje E0/E1 divergente')
        if i < len(turns):
            official = succeeded(stage, 'dq_pilot')
            generation = project_question(official['operation'], official['terminal']['result'])
            old_visual, turn = bridge['visual'][stage], turns[i]
            require(generation == old_visual['generation'] and official['terminal_sha256'] == old_visual['dq_terminal_sha256']
                    and turn['question_original'] == generation['question']
                    and digest_text(turn['question_es']) == turn['question_es_sha256'], 'pregunta previa divergente')


def reissue(supervisor, lease, *, session_id, previous_id, terminal_sha256, request_id, previous_run, stage='E0'):
    require(_uuid(previous_id) and _uuid(request_id), 'UUID administrativo inválido')
    require(lease.host and (supervisor.mode != 'real' or supervisor.host_lease_receipts == lease.root), 'StageLease de host no acreditado')
    require(stage in ('E0', 'E1'), 'etapa no autorizada para reemisión')
    index = int(stage[1:])
    cpu = stage != 'E0'
    ledger_key, event_code = f'q{index + 1}_reissues', f'DQ_Q{index + 1}_REISSUED'
    new_id = None

    def apply(meta, bridge):
        nonlocal new_id
        ledger = bridge.get(ledger_key, {})
        recorded = ledger.get(previous_id)
        if recorded is not None:
            require(recorded['request_id'] == request_id and recorded['previous_terminal_sha256'] == terminal_sha256,
                    'fallo anterior ya reemitido con otra solicitud')
            new_id = recorded['new_operation_id']
            return False
        require(all(row['request_id'] != request_id for row in ledger.values()), 'UUID administrativo ya utilizado')
        state, visual = bridge['state'], bridge['visual'].get(stage, {})
        require(meta['status'] == 'failed' and meta['current_stage'] == f'DQ_{stage}' and state['controller_state'] == 'FAILED'
                and state['round_index'] == index and bridge['expected'] is None and len(state['turns']) == index
                and not state.get('pending_question') and not meta.get('current_question')
                and visual and not visual.get('generation') and not visual.get('dq_terminal_sha256'), 'ronda DQ no está en fallo elegible')
        require(not lease.owner.exists(), 'StageLease ocupado')
        receipts = bridge['receipts']
        eligible = {key for key, val in receipts.items() if key not in ledger and val['terminal']['component'] == 'dq_pilot'
                    and val['terminal']['stage'] == stage and val['terminal']['status'] in REISSUABLE}
        require(eligible == {previous_id}, 'fallo DQ anterior no inequívoco')
        receipt, previous = receipts[previous_id], receipts[previous_id]['operation']
        require(receipt['terminal_sha256'] == terminal_sha256 and previous['operation_id'] == previous_id
                 and previous['session_id'] == session_id, 'recibo terminal de otra operación')
        status = receipt['terminal']['status']
        require(meta['stop_reason'] == f'supervised_dq_pilot_{status.lower()}', 'estado FastAPI y terminal divergentes')
        proof, closing_sha = _closed(previous, receipt, previous_run, lease, cpu=cpu)
        context = supervisor._visual_context(bridge)
        require(visual['panel_review']['approved'] is True and
                visual['approved_panel']['panel_review_sha256'] == digest(visual['panel_review'])
                and state['original_description'] == meta['description_es'], 'aprobación o descripción divergente')
        generate = lambda op_id: visual_operation(bridge['registration'], state, 'dq_pilot', op_id, context=context, visual=visual)
        require(generate(previous_id) == previous, 'artefactos oficiales distintos de la operación anterior')
        if cpu:
            _verify_cpu_context(supervisor, bridge, previous, context, visual, previous_run)
        for row in visual['rows']:
            supervisor._read_visual_blob(row)
        _verify_checkpoint(previous)
        _verify_idle(proof, cpu=cpu)

        new_id = str(uuid4())
        require(new_id not in receipts and new_id != request_id
                and all(row['new_operation_id'] != new_id for row in ledger.values()), 'UUID nuevo no exclusivo')
        expected = generate(new_id)
        bridge['expected'] = expected
        bridge[ledger_key] = {**ledger, previous_id: dict(previous_operation_id=previous_id,
            previous_terminal_sha256=terminal_sha256, request_id=request_id, new_operation_id=new_id,
            new_operation_sha256=digest(expected), requested_at_utc=utcnow(),
            **({'recovery_postflight_sha256':closing_sha}
               if status == 'STOPPED_MEMORY' and closing_sha != receipt['terminal']['evidence']['postflight_sha256'] else {}))}
        supervisor._status(meta, state, 'DQ_SUPERVISED_PENDING', 'pending', f'DQ_{stage}')
        supervisor._event(bridge, f'{stage}_dq_pilot', 'pending',
                           f'Reemisión administrativa {new_id}; sucede a {previous_id}.', event_code)
        return True

    # El supervisor comprueba FastAPI bajo el flock de StageLease: mismo orden aquí.
    with lease._guard():
        _, applied = supervisor._change(session_id, apply)
    return dict(operation_id=new_id, applied=applied)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('session-root', 'inbox', 'previous-run'):
        parser.add_argument('--'+key, required=True, type=Path)
    for key in ('session-id', 'previous-id', 'terminal-sha256', 'request-id'):
        parser.add_argument('--'+key, required=True)
    parser.add_argument('--stage', choices=('E0', 'E1'), default='E0')
    args = parser.parse_args()
    try:
        lease = StageLease.for_host()
        service = IterativeDialogueSessionService(session_root=args.session_root.resolve(strict=True), enabled=True,
            supervised_inbox=args.inbox.resolve(strict=True), host_lease_receipts=lease.root)
        result = reissue(service.supervisor, lease, session_id=args.session_id, previous_id=args.previous_id,
            terminal_sha256=args.terminal_sha256, request_id=args.request_id, previous_run=args.previous_run.resolve(strict=True),
            stage=args.stage)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f'Reemisión bloqueada: {exc}\n')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
