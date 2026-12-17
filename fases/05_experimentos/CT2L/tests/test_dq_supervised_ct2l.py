"""Doble explícito de Docker/cgroup/GPU; StageLease, diario y FastAPI reales en CPU."""
from importlib import import_module
import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from research import dq_pilot_stage_lease_v1 as lease_module
from research import dq_supervised_ct2l as ct
from research.dq_pilot_supervised_v1 import ContractError
from scripts import dq_supervised_ct2l_worker as worker
api = import_module("fases.04_integracion_ia.Backend.tests.test_dq_pilot46_supervised_sessions")
_dq_pilot53_supervisor_fixtures = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot53_supervisor")
NOW = _dq_pilot53_supervisor_fixtures.NOW
snapshot = _dq_pilot53_supervisor_fixtures.snapshot


@pytest.fixture
def wired(tmp_path, monkeypatch):
    lease_root = tmp_path/'lease'
    lease_root.mkdir(mode=0o700)
    monkeypatch.setattr(lease_module, 'HOST_GPU_LEASE', lease_root)
    lease = lease_module.StageLease.for_host()
    app, service = api.fixture_app(tmp_path, cpu=False, host_lease_receipts=lease_root)
    with api.client_for(app) as client:
        sid, reg = api.prepare(client, tmp_path, 'ct2l-host-cpu-test')
        api.sessions.atomic(tmp_path/'inbox'/'registrations'/f'{sid}.json', {**reg, 'mode': 'real',
            'crosstext2loc': dict(configuration_sha256=ct.sha(ct.CONFIG), policy_sha256=ct.POLICY_SHA256)})
        qwen = api.register(client, sid)
        terminal = api.qwen_terminal(qwen)
        text = 'Beyond the low iron railing there is a narrow passage under a striped awning.'
        terminal['result'].update(text=text, raw_output=text, text_sha256=ct.digest_text(text))
        terminal['output_sha256'] = ct.digest(terminal['result'])
        qwen_hash = ct.digest(qwen)
        receipt_path = lease_root/f'{qwen_hash}.release.json'
        api.sessions.atomic(receipt_path, dict(lease=dict(contract_version='atlas-dq-exclusive-stage-lease-v1',
            operation_sha256=qwen_hash, **{k: qwen[k] for k in ('mode','session_id','operation_id','component')}),
            cgroup_state='empty', execution_id=terminal['process']['execution_id'],
            postflight_sha256=terminal['evidence']['postflight_sha256'], terminal_sha256=ct.digest(terminal)))
        api.publish(tmp_path, terminal)
        assert api.consume(client, sid, terminal).json()['applied']
        expected = api.expected(client, sid)
        assert expected['input']['text'] == text and expected['input']['qwen_terminal_sha256'] == ct.digest(terminal)
        clip = tmp_path/'clip-placeholder'
        clip.touch()
        output = tmp_path/'output'
        target = dict(resource_root=str(tmp_path), clip=str(clip), output=str(output))
        files = dict(runtime=ct.sha(ct.CONFIG), utils='a'*64, targets=ct.digest(target))
        plan = ct.launch_plan(expected, files=files, image_id=ct.IMAGE_ID)
        auth = dict(contract_version='atlas-dq53-operator-approval-v1', operation_sha256=ct.digest(expected),
                    plan_sha256=ct.digest(plan), expires_at='2026-11-23T00:00:00Z', mode='real', maximum_launches=1, approved=True)
        args = dict(authorization=auth, approved_sha256=ct.file_digest(ct.native_bytes(auth)), now=NOW)
        port = ct.DockerCT2LPort(expected, plan, target, lease=lease, fetch_expected=lambda: api.expected(client, sid))
        cgroups = tmp_path/'cg'
        cid = 'd'*64
        cgroup = f'/system.slice/docker-{cid}.scope'
        cg_path = cgroups/cgroup.lstrip('/')
        cg_path.mkdir(parents=True)
        (cgroups/'cgroup.controllers').touch()
        events = cg_path/'cgroup.events'
        events.write_text('populated 1\n')
        for name, contents in {
            'memory.current': '4096',
            'memory.swap.current': '0',
            'memory.events': ''.join(f'{key} 0\n' for key in ct.LIMIT_EVENTS),
            'memory.stat': 'pgscan_direct 0\npgsteal_direct 0\n',
            'memory.pressure': 'some avg10=0.00 total=0\nfull avg10=0.00 total=0\n',
        }.items():
            (cg_path/name).write_text(contents)
        monkeypatch.setattr(ct.host, '_pressure', lambda _: {
            kind: {'avg10': 0.0, 'total_us': 0} for kind in ('some','full')})
        monkeypatch.setattr(ct.host, 'CGROUPS', cgroups)
        monkeypatch.setattr(ct.host, '_cgroup', lambda _: cgroup)
        monkeypatch.setattr(ct.host, '_stable', lambda _: snapshot())
        monkeypatch.setattr(ct.host, '_other_pipeline_absent', lambda: True)
        monkeypatch.setattr(ct.host, 'ollama_models', lambda: [])
        monkeypatch.setattr(ct.host, '_cuda_pids', lambda: [])
        monkeypatch.setattr(ct, 'asset_hashes', lambda *_: files)
        docker_state = dict(Status='created', Running=False, Restarting=False, Pid=0, ExitCode=0, OOMKilled=False)
        inspected = dict(Id=cid, Name=f"/{plan['container_name']}", Image=ct.IMAGE_ID, State=docker_state,
                         Config=dict(Labels={'atlas.dq.operation-sha256': ct.digest(expected)}))
        commands = []

        def docker(*cmd, **_):
            commands.append(cmd)
            if cmd[1:3] == ('image', 'inspect'):
                return f'{ct.IMAGE_ID} arm64'
            if cmd[1] == 'create':
                assert '--rm' not in cmd and cmd[cmd.index('--network')+1] == 'none' and lease.owner.exists()
                return cid
            if cmd[1] == 'inspect':
                return json.dumps([inspected])
            if cmd[1] == 'start':
                assert cmd[-1] == cid and lease.owner.exists() and not (output/'armed').exists()
                docker_state.update(Status='running', Running=True, Pid=123)
                return cid
            if cmd[1] == 'stop':
                assert cmd[-1] == cid
                close(143)
                return cid
            raise AssertionError(cmd)

        def close(code=0, *, empty=True):
            if empty:
                events.write_text('populated 0\n')
            docker_state.update(Status='exited', Running=False, Pid=0, ExitCode=code)

        def supervisor():
            return ct.CT2LSupervisor(state=tmp_path/'state', inbox=tmp_path/'inbox', lease=lease, worker=port)

        monkeypatch.setattr(ct.host, 'command', docker)
        yield expected, plan, args, supervisor, port, client, service, commands, close, receipt_path


def test_ct2l_cannot_start_while_another_stage_holds_lease(wired):
    expected, plan, args, supervisor, port, _, _, commands, _, _ = wired
    competing = dict(expected, operation_id=str(uuid4()), component='dq_pilot')
    port.lease.claim(competing, authorization_sha256='f'*64)
    with pytest.raises(ContractError, match='ocupado'):
        supervisor().run(expected, plan, output=port.output, **args)
    with pytest.raises(ContractError, match='sin lease'):
        port.start(plan)
    assert not commands


def test_ct2l_lease_before_start_and_install_supervised_ranking(wired, monkeypatch):
    expected, plan, args, supervisor, port, client, service, commands, close, _ = wired
    inp = expected['input']

    old = api.ct2l_terminal(expected)
    api.publish(port.output.parent, old)
    assert api.consume(client, expected['session_id'], old).status_code == 409
    (port.output.parent/'inbox'/'terminals'/f"{expected['operation_id']}.json").unlink()

    ranking = api.CT2LPort().retrieve(stage=expected['stage'], query_id=inp['query_id'], text=inp['text'])

    timestamps = iter((1, 10**9))
    def sample(_):
        if not (port.output/'result.json').exists():
            assert (port.output/'armed').exists() and port.lease.owner.exists()
            ct.publish(port.output/'result.json', ct.native_bytes(dict(operation_sha256=ct.digest(expected), ranking=ranking)))
            close()
        return dict(
            host_available_bytes=85*1024**3, memory_psi_avg10=0, monotonic_ns=next(timestamps), cuda=[], ollama=[], vmstat={k: 0 for k in ct.host.COUNTERS})
    monkeypatch.setattr(ct.host, '_sample', sample)
    monkeypatch.setattr(ct.time, 'sleep', lambda _: None)
    result = supervisor().run(expected, plan, output=port.output, **args)
    assert result['status'] == 'SUCCEEDED' and not port.lease.owner.exists()
    assert supervisor().reconcile(expected, output=port.output) == result
    assert sum(cmd[1] == 'start' for cmd in commands) == 1
    sid = expected['session_id']
    assert api.consume(client, sid, result).json()['applied']
    assert not api.consume(client, sid, result).json()['applied']
    full = ranking['retrievals'][0]['results']
    state = service.load(sid)['supervised']
    assert state['artifacts']['rounds/round-0/ct2l-ranking.json']['results'] == full
    assert state['artifacts']['rounds/round-0/top-n-reserve.json']['results'] == full[:20]
    assert client.get(f'{api.PUBLIC}/sessions/{sid}').json()['stage_snapshots'][0]['results'] == full[:10]


@pytest.mark.parametrize('case', ['timeout', 'crash', 'wrong-result'])
def test_failure_postflight_restart_and_no_retry(wired, monkeypatch, case):
    expected, plan, args, supervisor, port, _, _, commands, close, _ = wired

    def wait(*_, **__):
        assert (port.output/'armed').is_file()
        if case == 'timeout':
            raise TimeoutError
        if case == 'crash':
            raise KeyboardInterrupt
        ct.publish(port.output/'result.json', ct.native_bytes(dict(operation_sha256='0'*64)))
        close()
        return dict(status='SUCCEEDED', stop_reason=None, monitor_verified=True)

    monkeypatch.setattr(port, 'wait', wait)
    if case == 'crash':
        with pytest.raises(KeyboardInterrupt):
            supervisor().run(expected, plan, output=port.output, **args)
        result = supervisor().reconcile(expected, output=port.output)
        assert port.lease.owner.exists()
        close(143, empty=False)
        assert supervisor().reconcile(expected, output=port.output) == result and port.lease.owner.exists()
        close(143)
    else:
        result = supervisor().run(expected, plan, output=port.output, **args)
    assert result['status'] == ('TIMED_OUT' if case == 'timeout' else 'FAILED') and result['result'] is None
    assert supervisor().reconcile(expected, output=port.output) == result and not port.lease.owner.exists()
    with pytest.raises(ContractError):
        supervisor().run(expected, plan, output=port.output, **args)
    assert sum(cmd[1] == 'start' for cmd in commands) == 1
    assert sum(cmd[1] == 'stop' for cmd in commands) == int(case == 'timeout')


def test_rejects_fixture_history_and_missing_previous_release(wired):
    expected, plan, args, supervisor, port, client, _, commands, _, receipt = wired
    for fake in ({**expected, 'mode': 'cpu_fixture'}, {**expected, 'session_id': 'historical-H27'}):
        with pytest.raises(ContractError):
            ct.launch_plan(fake, files=plan['files'], image_id=plan['image_id'])
    receipt.unlink()
    sid = expected['session_id']
    endpoint = f'{api.PRIVATE}/{sid}/expected'
    assert client.get(endpoint).status_code == 409
    port.fetch_expected = lambda: client.get(endpoint).json()
    with pytest.raises(ContractError, match='vigente'):
        supervisor().run(expected, plan, output=port.output, **args)
    assert not commands and not port.lease.owner.exists()


def test_worker_passes_current_arbitrary_english_to_existing_port(wired, monkeypatch):
    expected, plan, _, _, port, _, _, _, _, _ = wired
    inp, op_hash = expected['input'], ct.digest(expected)
    runtime = Mock()
    runtime.retrieve_many.return_value = {'explicit_cpu_fixture': True}
    load = Mock(return_value=runtime)
    config = Mock(return_value=(object(), [SimpleNamespace(gallery_id='madrid-50m')]))
    monkeypatch.setitem(sys.modules, 'src.tfg_phase0.crosstext2loc_runtime',
                        SimpleNamespace(CrossText2LocRetriever=SimpleNamespace(load=load), load_runtime_config=config))
    ct.publish(port.output/'expected.json', ct.native_bytes(expected))
    ct.publish(port.output/'armed', ct.native_bytes(dict(operation_sha256=op_hash)))
    with pytest.raises(ContractError, match='no armado'):
        worker.run(port.output, plan['files']['utils'], '0'*64)
    load.assert_not_called()
    worker.run(port.output, plan['files']['utils'], op_hash)
    runtime.retrieve_many.assert_called_once_with(gallery_ids=('madrid-50m',), query_id=inp['query_id'],
                                                 text=inp['text'], language='en', k=253)
    runtime.close.assert_called_once()
    assert ct.read(port.output/'result.json') == dict(operation_sha256=op_hash, ranking={'explicit_cpu_fixture': True})


def test_stop_diagnostics_preserve_guard_conditions(wired, monkeypatch):
    expected, plan, args, supervisor, port, _, _, _, _, _ = wired
    baseline = dict(host_available_bytes=90*1024**3, memory_psi_avg10=0, monotonic_ns=1,
                    cuda=[], ollama=[], vmstat=dict.fromkeys(ct.host.COUNTERS, 0))
    after = dict(baseline, memory_psi_avg10=ct.POLICY.maximum_psi_avg10, monotonic_ns=10**9,
                 vmstat=dict(baseline['vmstat'], pgscan_direct=2))
    samples = iter((baseline, after))
    monkeypatch.setattr(ct.host, '_sample', lambda _: next(samples))
    monkeypatch.setattr(ct.time, 'sleep', lambda _: None)
    result = supervisor().run(expected, plan, output=port.output, **args)
    verdict = ct.read(supervisor().state/ct.digest(expected)/'verdict.json')
    trace = ct.read(port.output/'monitor.json')
    assert result['status'] == 'STOPPED_MEMORY'
    assert len(trace['samples']) == 2
    assert verdict['triggering_sample']['host'] == after
    assert {x['metric']: (x['observed'], x['threshold']) for x in trace['triggers']} == {
        'memory_psi_avg10': (ct.POLICY.maximum_psi_avg10, ct.POLICY.maximum_psi_avg10),
    }


def memory_sample(t, *, global_pages=0, local_pages=0):
    pressure = {kind: {'avg10': 0.0, 'total_us': 0} for kind in ('some', 'full')}
    return dict(
        host=dict(host_available_bytes=90*2**30, memory_psi_avg10=0, monotonic_ns=t*10**9,
                  vmstat={key: global_pages if key in ct.DIRECT else 0 for key in ct.host.COUNTERS}),
        global_pressure=pressure, local_pressure={k:dict(v) for k,v in pressure.items()},
        local_reclaim=dict.fromkeys(ct.DIRECT, local_pages),
        memory_events=dict.fromkeys(ct.LIMIT_EVENTS, 0), memory_swap_current=0,
        memory_current=3*2**30, container_oom_killed=False,
    )


def test_ct2l_isolated_reclaim_needs_clean_confirmation():
    guard = ct.CT2LMemoryGuard()
    assert guard.inspect(memory_sample(1)) == ([], None)
    stops, warning = guard.inspect(memory_sample(2, global_pages=1069, local_pages=194))
    assert not stops and warning['global_pages'] == 1069 and warning['local_pages'] == 194
    assert guard.pending
    assert guard.inspect(memory_sample(3, global_pages=1069, local_pages=194)) == ([], None)
    assert not guard.pending and guard.warned
    assert guard.inspect(memory_sample(4, global_pages=1070, local_pages=194))[0][0]['metric'] == 'reclaim_without_budget'


@pytest.mark.parametrize('kind,expected', [
    ('persistent', 'reclaim_consecutive'), ('large_global', 'global_reclaim_bytes'),
    ('large_local', 'local_reclaim_bytes'), ('local_stall', 'local_psi_full_stall_us'),
    ('local_psi', 'local_psi_full_avg10'), ('ram', 'host_available_bytes'),
    ('margin', 'reclaim_available_bytes'), ('psi', 'memory_psi_avg10'), ('swap', 'pswpout'),
    ('oom', 'oom_kill'), ('limit', 'memory.events.max'),
    ('incomplete', 'telemetry_incomplete'), ('late', 'telemetry_invalid_or_late'),
    ('removed_pending', 'missing_live_confirmation'),
])
def test_ct2l_guard_stops_on_risk(kind, expected):
    guard = ct.CT2LMemoryGuard()
    guard.inspect(memory_sample(1))
    row = memory_sample(2)
    removed = False
    if kind in ('persistent', 'removed_pending'):
        assert guard.inspect(memory_sample(2, global_pages=1))[1]
        row = memory_sample(3, global_pages=2 if kind == 'persistent' else 1)
        removed = kind == 'removed_pending'
    elif kind == 'large_global':
        row = memory_sample(2, global_pages=ct.RECLAIM_LIMITS['global_bytes']//guard.page_bytes+1)
    elif kind == 'large_local':
        row = memory_sample(2, local_pages=ct.RECLAIM_LIMITS['local_bytes']//guard.page_bytes+1)
    elif kind == 'local_stall':
        row['local_pressure']['full']['total_us'] = ct.RECLAIM_LIMITS['local_stall_us']+1
    elif kind == 'local_psi':
        row['local_pressure']['full']['avg10'] = ct.POLICY.maximum_psi_avg10
    elif kind == 'ram':
        row['host']['host_available_bytes'] = ct.POLICY.minimum_host_available_bytes-1
    elif kind == 'margin':
        row = memory_sample(2, global_pages=1)
        row['host']['host_available_bytes'] = ct.RECLAIM_LIMITS['min_available']-1
    elif kind == 'psi':
        row['host']['memory_psi_avg10'] = ct.POLICY.maximum_psi_avg10
    elif kind in ('swap', 'oom'):
        row['host']['vmstat']['pswpout' if kind == 'swap' else 'oom_kill'] = 1
    elif kind == 'limit':
        row['memory_events']['max'] = 1
    elif kind == 'incomplete':
        row['local_pressure'] = None
    elif kind == 'late':
        row['host']['monotonic_ns'] = 4*10**9
    stops, warning = guard.inspect(row, cgroup_removed=removed)
    assert expected in {x['metric'] for x in stops}
    assert warning is None


@pytest.mark.parametrize("event", ["late_removal", "removed", "swap_missing", "swap", "swap_on_exit",
                                   "replaced", "oom", "warning", "unconfirmed", "live", "cancelled"])
def test_swap_de_ct2l_vinculada_al_grupo_de_la_muestra(monkeypatch, tmp_path, event):
    """El grupo de CT2L puede retirarse al acabar la lectura compartida con DQ56."""
    from scripts import pgx_native_ct2l as pgx
    from threading import Event

    monkeypatch.setattr(pgx.host, "CGROUPS", tmp_path)
    port = object.__new__(pgx.Port)
    port.cancelled = Event()
    port.control = tmp_path
    port.ct2l_guard = ct.CT2LMemoryGuard()
    assert port.ct2l_guard.inspect(memory_sample(1)) == ([], None)
    if event == "warning":
        port.ct2l_guard.pending = True
    if event == "cancelled":
        port.cancelled.set()
    clean = dict(MainPID="0", SubState="exited", Result="success", ExecMainStatus="0")
    unit = {**clean, "Result":"oom-kill"} if event == "oom" else clean
    port._ours = lambda _:unit
    group = tmp_path/"owned"
    group.mkdir()
    inode = group.stat()
    swap = group/"memory.swap.current"
    if event != "swap_missing":
        swap.write_text("4" if event in ("swap","swap_on_exit") else "0")
    if event == "removed":
        swap.unlink()
        group.rmdir()

    def sample(self, identity, *, exited):
        entry = memory_sample(2)
        local = dict(pressure=entry["local_pressure"], stat=entry["local_reclaim"], events=entry["memory_events"],
                     device=inode.st_dev, inode=inode.st_ino + int(event=="replaced"))
        if event in ("late_removal","swap_on_exit","oom","warning","unconfirmed"):
            swap.unlink()
            group.rmdir()
        removed = event in ("removed","swap_on_exit","oom","warning","unconfirmed")
        row = dict(entry["host"], host_memory_pressure=entry["global_pressure"],
                   cgroup_memory=None if removed else local, cgroup_memory_current=None if removed else entry["memory_current"])
        return row, unit if removed and event!="unconfirmed" else None

    monkeypatch.setattr(pgx.ClosingHostPort, "closing_sample", sample)
    def close():
        return port.closing_sample({"cgroup_path":"/owned"},exited=False)

    if event in ("late_removal","removed","live"):
        measured, _ = close()
        assert measured["ct2l_swap_bytes"] == (None if event=="removed" else 0)
        assert not measured["historical_ct2l_guard"]["triggers"]
    elif event in ("swap","swap_on_exit","warning"):
        with pytest.raises(pgx.MemoryGuardVeto):
            close()
        reasons = json.loads((tmp_path/"ct2l-memory-stop.json").read_bytes())["historical_ct2l_guard"]["triggers"]
        assert reasons[0]["metric"] == ("missing_live_confirmation" if event=="warning" else "memory.swap.current")
    else:
        with pytest.raises({"cancelled":InterruptedError,"swap_missing":FileNotFoundError}.get(event,ValueError)):
            close()
