"""Sesiones, cgroups y lease de prueba; no se consulta ni usa GPU."""
from importlib import import_module
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from threading import Barrier
from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.atlas_api.dq_iterative_sessions import DQIterativeConflict, atomic
from research.dq_pilot53_supervisor import POLICY_SHA256, VisualSupervisor, check_authorization, launch_plan, postflight
from research.dq_pilot56_host import COUNTERS
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_visual_v1 import ContractError, digest, file_digest, native_bytes
from scripts import check_dq_pilot53_processor as checkpoint_check, prepare_dq_pilot53_worker as prepare
from scripts import reissue_dq_q1 as admin
base = import_module("fases.04_integracion_ia.Backend.tests.test_dq_pilot46_supervised_sessions")
flow = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot52_supervised_visual")
_dq_pilot53_supervisor_fixtures = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot53_supervisor")
NOW = _dq_pilot53_supervisor_fixtures.NOW
binding = _dq_pilot53_supervisor_fixtures.binding
snapshot = _dq_pilot53_supervisor_fixtures.snapshot


@pytest.fixture
def failed(tmp_path, monkeypatch, request):
    variant = getattr(request, 'param', 'FAILED')
    cpu = variant.startswith('E1_')
    if cpu:
        variant = variant.removeprefix('E1_')
    stopped = variant.startswith('STOPPED_MEMORY')
    reconciled = variant == 'STOPPED_MEMORY'
    app, service = base.fixture_app(tmp_path)
    client = base.client_for(app)
    sid, registration = base.prepare(client, tmp_path, f'dq-iterative-{uuid4()}')
    registration.update(dq_pilot=dict(configuration_sha256=file_digest(prepare.RUNTIME.read_bytes()),
                                      policy_sha256=POLICY_SHA256))
    atomic(tmp_path/'inbox'/'registrations'/f'{sid}.json', registration)
    base.register(client, sid)
    flow.retrieve(client, tmp_path, sid, 'E0')
    flow.receive_panel(client, tmp_path, sid, 'E0')
    flow.panel_review(client, sid)
    if cpu:
        flow.consume(client, tmp_path, sid, flow.visual_terminal(base.expected(client, sid)))
        flow.question_review(client, sid)
        flow.manual(client, sid, 'E0')
        flow.translation_review(client, sid)
        q = flow.get(client, sid)['current_question']
        flow.answer(client, sid, flow.answer_body(q, 'Respuesta humana de prueba.'))
        flow.retrieve(client, tmp_path, sid, 'E1')
        flow.receive_panel(client, tmp_path, sid, 'E1')
        flow.panel_review(client, sid)
    previous = base.expected(client, sid)
    sha, op = digest(previous), previous['operation_id']
    run = tmp_path/'prior'
    files = dict(runtime=previous['configuration_sha256'], host_runtime='a'*64)
    authorization_sha = 'a'*64
    build = launch_plan
    if cpu:
        from scripts import run_dq_cpu_resident as cpu_runner
        policy = dict(variant=cpu_runner.VARIANT, timeout_seconds=14400, memory_max=cpu_runner.MEMORY_MAX,
                      minimum_available=cpu_runner.MIN_AVAILABLE, keep_resident=False)
        atomic(run/'cpu-policy.json', policy)
        files['cpu_configuration'] = file_digest(native_bytes(policy))
        # La fixture de FastAPI solo admite cpu_fixture; no ampliar el lanzador real.
        def build(expected, *, files, image_id):
            return dict(launch_plan(expected, files=files, image_id=image_id),
                        execution_variant=cpu_runner.VARIANT, timeout_seconds=policy['timeout_seconds'])
        monkeypatch.setattr(admin, 'plan_builder', lambda _: build)
        bridge = service.load(sid)['supervised']
        atomic(run/'expected.json', previous)
        atomic(run/'context.json', service.supervisor._visual_context(bridge))
        atomic(run/'panel.json', bridge['visual']['E1']['approved_panel'])
    plan = build(previous, files=files, image_id=None)
    if cpu:
        atomic(run/'packet'/'plan.pending.json', dict(plan=plan, plan_sha256=digest(plan), approved=False, gpu_authorized=False))
        approval = dict(contract_version='atlas-dq53-operator-approval-v1', expires_at='2099-01-01T00:00:00Z',
                        operation_sha256=sha, plan_sha256=digest(plan), mode=plan['mode'], maximum_launches=1, approved=True)
        (run/'approval.operator.json').write_bytes(native_bytes(approval))
        authorization_sha = file_digest(native_bytes(approval))
    unit = f'atlas-dq56-{op}.service'
    group = f'/user.slice/user-1000.slice/user@1000.service/app.slice/{unit}'
    identity = dict(unit=unit, invocation_id='b'*32, pid=300, cgroup_path=group, operation_sha256=sha)
    process = dict(execution_id=identity['invocation_id'], terminated=True, running=False, restarting=False,
                   pid=0, exit_code=2, oom_killed=False)
    def observed(start, psi):
        host = dict(snapshot(), host_available_spread_bytes=0, memory_psi_avg10=psi)
        host['samples'] = [dict(monotonic_ns=start+i, host_available_bytes=host['host_available_bytes'],
                               memory_psi_avg10=psi, cuda=[], ollama=[], vmstat=dict.fromkeys(COUNTERS, 0)) for i in range(5)]
        return dict(identity=identity, process=process, cgroup_state='removed', host_snapshot=host)

    verdict = dict(status='STOPPED_MEMORY', stop_reason='host_resource_guard') if stopped else dict(status='FAILED', stop_reason=None)
    post = postflight(plan, identity, observed(10, .54 if reconciled else 0.0), verdict)
    terminal = VisualSupervisor._terminal(previous, verdict, post, tmp_path/'output')
    decision = run/'state'/sha/'decision.json'
    atomic(decision, dict(terminal=terminal, postflight=post))
    lease = StageLease(tmp_path/'lease', host=True)
    lease.root.mkdir(mode=0o700)
    publease = lease.claim(previous, authorization_sha256=authorization_sha)
    lease.bind_execution(previous, lease=publease, execution_id=identity['invocation_id'], cgroup_path=group)
    if not reconciled:
        lease.release(previous, lease=publease, postflight=post, terminal=terminal)
    flow.consume(client, tmp_path, sid, terminal)
    assert flow.get(client, sid)['controller_state'] == 'FAILED'
    if stopped:
        atomic(decision.parent/'intent.json', dict(plan=plan, lease=publease))
        atomic(decision.parent/'identity.json', identity)
    if reconciled:
        assert lease.owner.exists()
        recovery = VisualSupervisor(state=run/'state', inbox=tmp_path/'inbox', lease=lease,
                                    worker=SimpleNamespace(postflight=lambda _: observed(20, 0.0)))
        recovery.build_plan = build
        assert recovery.reconcile(previous, output=tmp_path/'output') == terminal
    cg = tmp_path/'cgroups'
    cg.mkdir(); (cg/'cgroup.controllers').touch()
    row = dict(MainPID='0', ControlGroup=group if cpu else '', LoadState='loaded', InvocationID=identity['invocation_id'], SubState='failed')
    monkeypatch.setattr(admin, 'CGROUPS', cg)
    monkeypatch.setattr(admin, '_unit', lambda _: row)
    monkeypatch.setattr(admin, '_cuda_pids', lambda: [])
    monkeypatch.setattr(admin, '_other_pipeline_absent', lambda: True)
    monkeypatch.setattr(admin, '_verify_checkpoint', lambda _: None)
    args = dict(session_id=sid, previous_id=op, terminal_sha256=digest(terminal), request_id=str(uuid4()), previous_run=run)
    if cpu:
        args.update(stage='E1')
    return SimpleNamespace(service=service, client=client, sid=sid, previous=previous, lease=lease, cg=cg, row=row, group=group,
                           decision=decision, args=args, tmp=tmp_path)


def issue(failed, **kwargs):
    return admin.reissue(failed.service.supervisor, failed.lease, **{**failed.args, **kwargs})


@pytest.mark.parametrize('failed', ['E1_STOPPED_MEMORY'], indirect=True)
def test_e1_reissue_only_changes_pending_state_and_ledger(failed):
    before = failed.service.load(failed.sid)['supervised']
    evidence = {p: p.read_bytes() for p in [*failed.args['previous_run'].rglob('*.json'), *failed.lease.root.glob('*.json')]}
    result = issue(failed)
    after = failed.service.load(failed.sid)['supervised']
    assert base.expected(failed.client, failed.sid) == {**failed.previous, 'operation_id':result['operation_id']}
    assert flow.get(failed.client, failed.sid)['current_stage'] == 'DQ_E1'
    for field in ('artifacts', 'receipts', 'registration', 'visual', 'visual_actions'):
        assert after[field] == before[field]
    assert {**after['state'], 'controller_state':'FAILED'} == before['state']
    assert after['events'][:-1] == before['events'] and after['events'][-1]['error_code'] == 'DQ_Q2_REISSUED'
    assert after['q2_reissues'][failed.previous['operation_id']]['previous_terminal_sha256'] == failed.args['terminal_sha256']
    assert all(p.read_bytes() == blob for p, blob in evidence.items())
    assert issue(failed) == dict(applied=False, operation_id=result['operation_id'])
    with pytest.raises((DQIterativeConflict, ContractError)):
        issue(failed, request_id=str(uuid4()))


@pytest.mark.parametrize('failed', ['E1_STOPPED_MEMORY'], indirect=True)
@pytest.mark.parametrize('obstruction', ['approval', 'live_cgroup', 'context', 'e2'])
def test_e1_reissue_fails_closed(failed, obstruction):
    opts = {}
    if obstruction == 'approval':
        (failed.args['previous_run']/'approval.operator.json').write_text('{}')
    elif obstruction == 'live_cgroup':
        (failed.cg/failed.group.lstrip('/')).mkdir(parents=True)
    elif obstruction == 'context':
        atomic(failed.args['previous_run']/'context.json', {})
    else:
        opts['stage'] = 'E2'
    before = failed.service.load(failed.sid)
    with pytest.raises((DQIterativeConflict, ContractError)):
        issue(failed, **opts)
    assert failed.service.load(failed.sid) == before


@pytest.mark.parametrize('failed', ['FAILED', 'STOPPED_MEMORY', 'STOPPED_MEMORY_ORIGINAL'], indirect=True)
def test_new_identity_contract_and_history_preserved(failed):
    before = failed.service.load(failed.sid)
    evidence = [*failed.decision.parent.glob('*.json'), *failed.lease.root.glob('*.json'), *(failed.tmp/'inbox').rglob('*.*')]
    old_bytes = {p: p.read_bytes() for p in evidence if p.is_file()}
    result = issue(failed)
    pending = base.expected(failed.client, failed.sid)
    after = failed.service.load(failed.sid)
    assert result == dict(applied=True, operation_id=pending['operation_id']) and len(result['operation_id']) == 36
    assert pending['operation_id'] != failed.previous['operation_id'] and digest(pending) != digest(failed.previous)
    assert {**pending, 'operation_id':failed.previous['operation_id']} == failed.previous
    assert flow.get(failed.client, failed.sid)['controller_state'] == 'DQ_SUPERVISED_PENDING'
    assert flow.get(failed.client, failed.sid)['current_question'] is None and not failed.lease.owner.exists()
    b, a = before['supervised'], after['supervised']
    audit = a['q1_reissues'][failed.args['previous_id']]
    assert (audit['previous_operation_id'], audit['previous_terminal_sha256'], audit['new_operation_sha256']) == (
        failed.args['previous_id'], failed.args['terminal_sha256'], digest(pending))
    if (failed.decision.parent/'recovery-release.json').exists():
        post = admin._read(failed.decision.parent, 'recovery-release.json')
        original = admin._read(failed.decision.parent, 'decision.json')['postflight']
        assert audit['recovery_postflight_sha256'] == digest(post) != digest(original)
        assert original['resource_release_verified'] is False and post['resource_release_verified'] is True
    else:
        assert 'recovery_postflight_sha256' not in audit
    assert a['events'][:-1] == b['events'] and a['events'][-1]['error_code'] == 'DQ_Q1_REISSUED'
    for field in ('artifacts', 'receipts', 'registration', 'visual', 'visual_actions'):
        assert a[field] == b[field]
    assert {**a['state'], 'controller_state':'FAILED'} == b['state']
    assert before['description_es'] == after['description_es']
    assert all(p.read_bytes() == value for p, value in old_bytes.items())
    _, old = binding(failed.previous)
    files = {'runtime':pending['configuration_sha256'], 'host_runtime':'a'*64}
    old_plan = launch_plan(failed.previous, files=files, image_id=None)
    old['authorization']['plan_sha256'] = digest(old_plan)
    old_sha = file_digest(native_bytes(old['authorization']))
    check_authorization(old_plan, old['authorization'], old_sha, now=NOW)
    plan = launch_plan(pending, files=files, image_id=None)
    with pytest.raises(ContractError):
        check_authorization(plan, old['authorization'], old_sha, now=NOW)


@pytest.mark.parametrize('obstruction', ['state', 'stage', 'pending', 'question', 'native_question', 'receipt', 'postflight',
                                         'release', 'occupied', 'worker', 'cgroup', 'other_group', 'cuda', 'media',
                                         'description', 'ranking'])
def test_rejection_is_read_only(failed, monkeypatch, obstruction):
    meta = failed.service.load(failed.sid)
    bridge = meta['supervised']
    if obstruction == 'state': meta['status'] = 'pending'
    if obstruction == 'stage': meta['current_stage'] = 'DQ_E1'
    if obstruction == 'pending': bridge['expected'] = failed.previous
    if obstruction == 'question': bridge['state']['pending_question'] = {'question_es':'No emitir'}
    if obstruction == 'native_question': bridge['visual']['E0']['generation'] = {'question':'Do not issue'}
    if obstruction == 'receipt': bridge['receipts'][failed.args['previous_id']]['terminal_sha256'] = 'c'*64
    if obstruction == 'postflight':
        decision = admin._read(failed.decision.parent, 'decision.json')
        decision['postflight']['worker_close_verified'] = False
        atomic(failed.decision, decision)
    if obstruction == 'release': next(failed.lease.root.glob('*.release.json')).unlink()
    if obstruction == 'occupied': failed.lease.owner.touch()
    if obstruction == 'worker': failed.row['MainPID'] = '300'
    if obstruction == 'cgroup': (failed.cg/failed.group.lstrip('/')).mkdir(parents=True)
    if obstruction == 'other_group':
        (failed.cg/failed.group.lstrip('/')).with_name(f'atlas-dq56-{uuid4()}.service').mkdir(parents=True)
    if obstruction == 'cuda': monkeypatch.setattr(admin, '_cuda_pids', lambda: [300])
    if obstruction == 'media': next((failed.tmp/'inbox'/'visual-media').glob('*.jpg')).write_bytes(b'divergente')
    if obstruction == 'description': bridge['state']['accumulated_description'] += ' cambiado'
    if obstruction == 'ranking': bridge['artifacts'][bridge['state']['rounds'][0]['ranking_ref']]['results'].pop()
    failed.service._persist_meta(meta)
    path = failed.service._metadata(failed.sid)
    before = path.read_bytes()
    with pytest.raises((DQIterativeConflict, OSError)):
        issue(failed)
    assert path.read_bytes() == before


@pytest.mark.parametrize('failed', ['STOPPED_MEMORY'], indirect=True)
@pytest.mark.parametrize('obstruction', [
    'missing_recovery', 'missing_release', 'wrong_release', 'wrong_terminal', 'other_operation', 'original_altered',
    'recovery_altered', 'non_posterior', 'psi', 'hidden_reclaim', 'populated', 'different_worker', 'occupied',
])
def test_memory_stop_requires_intact_official_recovery(failed, obstruction):
    root = failed.decision.parent
    recovery = root/'recovery-release.json'
    release = failed.lease.root/f'{root.name}.release.json'
    recovered = admin._read(root, recovery.name)
    receipt = admin._read(release.parent, release.name)
    original = admin._read(root, 'decision.json')
    if obstruction == 'missing_recovery': recovery.unlink()
    if obstruction == 'missing_release': release.unlink()
    if obstruction == 'wrong_release': atomic(release, dict(receipt, postflight_sha256=digest(original['postflight'])))
    if obstruction == 'wrong_terminal': atomic(release, dict(receipt, terminal_sha256='e'*64))
    if obstruction == 'original_altered':
        original['postflight']['host_snapshot']['memory_psi_avg10'] = 0.0
        atomic(failed.decision, original)
    if obstruction == 'recovery_altered': atomic(recovery, dict(recovered, stop_reason=None))
    if obstruction == 'occupied': atomic(failed.lease.owner, receipt['lease'])

    if obstruction in {'other_operation', 'non_posterior', 'psi', 'hidden_reclaim', 'populated', 'different_worker'}:
        proof, snap = recovered['dq_post_exit'], recovered['host_snapshot']
        if obstruction == 'other_operation': recovered['lease_operation_sha256'] = 'f'*64
        if obstruction == 'non_posterior':
            for row in snap['samples']:
                row['monotonic_ns'] -= 15
        if obstruction == 'psi':
            for row in snap['samples']:
                row['memory_psi_avg10'] = .54
            snap['memory_psi_avg10'] = .54
        if obstruction == 'hidden_reclaim': snap['samples'][1]['vmstat']['pgscan_direct'] = 1
        if obstruction == 'populated': proof['cgroup_state'] = 'populated'
        if obstruction == 'different_worker': recovered['process']['execution_id'] = 'e'*32
        proof['host_snapshot_sha256'] = digest(snap)
        atomic(recovery, recovered)
        atomic(release, dict(receipt, postflight_sha256=digest(recovered)))

    session = failed.service._metadata(failed.sid)
    before = {p: p.read_bytes() for p in (session, failed.decision, recovery, release) if p.exists()}
    with pytest.raises((DQIterativeConflict, FileNotFoundError)):
        issue(failed)
    assert all(p.read_bytes() == value for p, value in before.items())
    assert flow.get(failed.client, failed.sid)['controller_state'] == 'FAILED'


@pytest.mark.parametrize('failed', ['FAILED', 'STOPPED_MEMORY'], indirect=True)
def test_concurrent_duplicate_and_distinct_request(failed):
    barrier = Barrier(3)
    def worker(key):
        barrier.wait(timeout=5)
        try:
            return key, issue(failed, request_id=key)
        except DQIterativeConflict:
            return key, None

    key_a, key_b = failed.args['request_id'], str(uuid4())
    with ThreadPoolExecutor(max_workers=3) as executor:
        outcomes = list(executor.map(worker, (key_a, key_a, key_b)))
    new = [result for _, result in outcomes if result and result['applied']]
    assert len(new) == 1
    winner = next(key for key, result in outcomes if result and result['applied'])
    assert all(result and result['operation_id'] == new[0]['operation_id'] if key == winner else result is None
               for key, result in outcomes)
    assert issue(failed, request_id=winner) == {**new[0], 'applied':False}
    with pytest.raises(DQIterativeConflict):
        issue(failed, request_id=winner, terminal_sha256='7'*64)


@pytest.mark.parametrize('committed', [False, True])
@pytest.mark.parametrize('failed', ['FAILED', 'STOPPED_MEMORY'], indirect=True)
def test_restart_during_atomic_write_and_retry_seal(failed, monkeypatch, committed):
    persist = failed.service._persist_meta
    def interrupt(document):
        if committed:
            persist(document)
        raise OSError('interrupción simulada')
    with monkeypatch.context() as patch:
        patch.setattr(failed.service, '_persist_meta', interrupt)
        with pytest.raises(OSError):
            issue(failed)
    pending = issue(failed)
    assert pending['applied'] is not committed
    assert base.expected(failed.client, failed.sid)['operation_id'] == pending['operation_id']

    if (failed.decision.parent/'recovery-release.json').exists():
        # Solo interesa la transición administrativa, no volver a probar sellado.
        assert issue(failed) == {**pending, 'applied':False}
        return

    def seal(name):
        expected = {**base.expected(failed.client, failed.sid), 'mode':'real'}  # forma host, solo en tmp
        context = {**failed.service.supervisor.visual_context(failed.sid), 'mode':'real'}
        visual = failed.service.load(failed.sid)['supervised']['visual']['E0']
        checkpoint = Path(admin.load_runtime_manifest(prepare.RUNTIME).checkpoint_root)
        return prepare.prepare(expected, context, visual['approved_panel'], media=failed.tmp/'inbox'/'visual-media',
            checkpoint=checkpoint, packet=failed.tmp/name, image_id=None, host_runtime={'fixture':True}, host_output=failed.tmp/'output')

    with monkeypatch.context() as patch:
        def interrupted(*args, **kw):
            raise OSError('sellado interrumpido')
        patch.setattr(prepare, 'processor_check', interrupted)
        with pytest.raises(OSError):
            seal('incomplete')
    monkeypatch.setattr(prepare, 'processor_check', lambda *a, **kw: {'fixture':True})
    assert issue(failed) == {**pending, 'applied':False}
    manifest = seal('sealed')
    assert manifest['plan']['operation_id'] == pending['operation_id'] and manifest['approved'] is manifest['gpu_authorized'] is False
    assert not (failed.tmp/'sealed'/'authorization.json').exists()


def test_static_checkpoint_validation(tmp_path, monkeypatch):
    runtime = tmp_path/'runtime.json'
    runtime.write_bytes(b'fixture only')
    manifest = tmp_path/'atlas-checkpoint-manifest.json'
    manifest.write_bytes(native_bytes(dict(model_id=checkpoint_check.MODEL, revision=checkpoint_check.REVISION)))
    sha = file_digest(manifest.read_bytes())
    aux = tmp_path/'config.json'; aux.write_bytes(b'config fixture')
    monkeypatch.setattr(admin, 'RUNTIME', runtime)
    monkeypatch.setattr(admin, 'CHECKPOINT_MANIFEST', sha)
    monkeypatch.setattr(admin, 'load_runtime_manifest', lambda _:SimpleNamespace(checkpoint_manifest_sha256=sha, checkpoint_root=tmp_path))
    monkeypatch.setattr(checkpoint_check, 'CHECKPOINT_MANIFEST', sha)
    monkeypatch.setattr(checkpoint_check, 'AUXILIARY', {aux.name:file_digest(aux.read_bytes())})
    expected = dict(configuration_sha256=file_digest(runtime.read_bytes()))
    admin._verify_checkpoint(expected)
    aux.write_bytes(b'divergente')
    with pytest.raises(ContractError):
        admin._verify_checkpoint(expected)


@pytest.mark.parametrize('failed', ['FAILED', 'STOPPED_MEMORY'], indirect=True)
def test_local_command(failed, monkeypatch, capsys):
    monkeypatch.setattr(admin.StageLease, 'for_host', lambda:failed.lease)
    monkeypatch.setattr(admin, 'IterativeDialogueSessionService', lambda **_:failed.service)
    argv = ['reissue_dq_q1', '--session-root', str(failed.service.session_root), '--inbox', str(failed.tmp/'inbox')]
    for key, value in failed.args.items():
        argv.extend(('--'+key.replace('_', '-'), str(value)))
    monkeypatch.setattr(sys, 'argv', argv)
    admin.main()
    first = json.loads(capsys.readouterr().out)
    admin.main()
    assert json.loads(capsys.readouterr().out) == {**first, 'applied':False}
    assert first['applied'] is True and base.expected(failed.client, failed.sid)['operation_id'] == first['operation_id']
