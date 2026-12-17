"""Prueba la ruta diagnóstica sin invocar systemd, CUDA ni modelos."""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from backend.atlas_api.dq_supervised_sessions import SupervisedSessions
from research.dq_pilot53_supervisor import VisualSupervisor, launch_plan
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_visual_v1 import ContractError, digest, file_digest, native_bytes
from importlib import import_module

diagnostic = import_module("fases.05_experimentos.DialogueVPR.scripts.run_dq_q1_diagnostic")
_dq_pilot53_supervisor_fixtures = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot53_supervisor")
binding = _dq_pilot53_supervisor_fixtures.binding
operation = _dq_pilot53_supervisor_fixtures.operation
snapshot = _dq_pilot53_supervisor_fixtures.snapshot
write_output = _dq_pilot53_supervisor_fixtures.write_output
sample = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_q1_gpu_failure_cpu").sample


PULSE = {'vmstat.pswpout': 1, 'host_memory_pressure.some.total_us': 2933,
         'host_memory_pressure.full.total_us': 2911}


def row(second, changes=None):
    result = sample(second, changes)
    result['host_available_bytes'] += 30 * 1024**3
    return result


@pytest.mark.parametrize(('changes', 'level'), [
    ({}, 'WARNING'),
    ({'vmstat.pswpout': 0}, 'WARNING'),
    ({'vmstat.pswpout': 2}, 'STOP'),
    ({'vmstat.pswpin': 1}, 'STOP'),
    ({'vmstat.pgscan_direct': 1}, 'STOP'),
    ({'vmstat.oom_kill': 1}, 'STOP'),
    ({'host_memory_pressure.some.total_us': 5001}, 'STOP'),
    ({'cgroup_memory.pressure.some.total_us': 1}, 'STOP'),
    ({'cgroup_memory.events.max': 1}, 'STOP'),
    ({'cgroup_memory.events.oom_kill': 1}, 'STOP'),
    ({'memory_psi_avg10': 0.10}, 'STOP'),
    ({'host_available_bytes': 25 * 1024**3}, 'STOP'),
])
def test_diagnostic_global_warning_stays_fail_closed(changes, level):
    guard = diagnostic.DiagnosticGuard(allow_warning=True)
    guard.observe(row(1))
    observed = guard.observe(row(2, {**PULSE, **changes}))
    assert observed['memory_guard'] == level
    if level == 'WARNING':
        assert observed['memory_deltas']['host_psi_us']['some'] == 2933
        assert observed['blocking_vmstat_deltas'].get('pswpout', 0) == changes.get('vmstat.pswpout', 1)


@pytest.mark.parametrize(('second', 'change', 'exited', 'status'), [
    (3, {}, False, 'OK'),
    (3, {'vmstat.pswpout': 2}, False, 'STOP'),
    (3, {'host_memory_pressure.some.total_us': 2934}, False, 'STOP'),
    (6, {}, False, 'STOP'),
    (3, {'cgroup_memory': None}, True, 'STOP'),
])
def test_diagnostic_requires_immediate_clean_confirmation(second, change, exited, status):
    guard = diagnostic.DiagnosticGuard(allow_warning=True)
    guard.observe(row(1))
    assert guard.observe(row(2, PULSE))['memory_guard'] == 'WARNING'
    assert guard.observe(row(second, {**PULSE, **change}), exited=exited)['memory_guard'] == status


@pytest.mark.parametrize('status', ['SUCCEEDED', 'TIMED_OUT', 'FAILED', 'STOPPED_MEMORY'])
def test_diagnostic_timeout_cleanup_exclusion_and_fastapi_receipt(tmp_path, monkeypatch, status):
    _, _, _, expected = operation(tmp_path)
    expected = {**expected, 'mode': 'real'}
    base, args = binding(expected)
    plan = launch_plan(expected, files={**base['files'], 'host_runtime': 'a'*64,
                                       'diagnostic_launcher': file_digest(diagnostic.CODE.read_bytes())}, image_id=None)
    args['authorization']['plan_sha256'] = digest(plan)
    args['approved_sha256'] = file_digest(native_bytes(args['authorization']))
    root = tmp_path/'lease'
    root.mkdir(mode=0o700)
    lease = StageLease(root, host=True)
    port = diagnostic.DiagnosticPort(plan=plan, packet=tmp_path, checkpoint=tmp_path, control=tmp_path,
                                     output=tmp_path/'output', fetch_expected=lambda: expected, lease=lease)
    identity = dict(unit=port.unit, invocation_id='7'*32, pid=300, cgroup_path='/user.slice/'+port.unit,
                    operation_sha256=digest(expected))
    monkeypatch.setattr(diagnostic.host, 'CGROUPS', tmp_path)
    (tmp_path/'cgroup.controllers').touch()
    monkeypatch.setattr(diagnostic.host, '_stable', lambda _: snapshot())
    dead = False

    def unit(_):
        return dict(MainPID='0' if dead else '300', ExecMainPID='300', Description=port.label, InvocationID='7'*32,
                    ControlGroup='' if dead else identity['cgroup_path'], SubState='exited' if dead else 'running',
                    Result='success', ExecMainStatus='0', ExecMainCode='1')

    monkeypatch.setattr(diagnostic.host, '_unit', unit)
    monkeypatch.setattr(diagnostic.host, '_memory_sample', lambda *_, **__: row(1))
    monkeypatch.setattr(diagnostic, '_read_memory_max', lambda _: 'max' if status == 'FAILED' else str(diagnostic.MEMORY_MAX))
    port.preflight = lambda _: {**snapshot(), 'exclusive_pipeline_checked': True,
                                'expected_operation_sha256': digest(expected), 'verified_plan_sha256': digest(plan)}

    def start(_):
        with pytest.raises(ContractError, match='ocupado'):
            lease.claim({**expected, 'operation_id': 'competitor'}, authorization_sha256='b'*64)
        return identity

    def wait(_, *, timeout):
        nonlocal dead
        assert timeout == 300
        if status == 'TIMED_OUT':
            raise TimeoutError
        if status == 'SUCCEEDED':
            write_output(expected, port.output)
            dead = True
        return {'status': status, 'stop_reason': 'host_resource_guard' if status == 'STOPPED_MEMORY' else None,
                'monitor_verified': True}

    def command(*argv):
        nonlocal dead
        if 'kill' in argv:
            assert argv[-1] == identity['unit']
            dead = True
        return ''

    port.start = Mock(side_effect=start)
    port.wait = Mock(side_effect=wait)
    monkeypatch.setattr(diagnostic.host, 'command', Mock(side_effect=command))
    supervisor = VisualSupervisor(state=tmp_path/'state', inbox=tmp_path/'inbox', lease=lease, worker=port)
    terminal = supervisor.run(expected, plan, output=port.output, **args)
    assert (tmp_path/'armed').exists() is (status != 'FAILED')
    assert terminal['status'] == status and dead and not lease.owner.exists()
    assert terminal['result'] is not None if status == 'SUCCEEDED' else terminal['result'] is None
    if status == 'FAILED':
        port.wait.assert_not_called()
    if status == 'SUCCEEDED':
        backend = SimpleNamespace(mode='real', host_lease_receipts=root)
        SupervisedSessions._check_host_release(backend, expected, terminal)
        tampered = deepcopy(terminal)
        tampered['evidence']['postflight_sha256'] = 'd'*64
        with pytest.raises(ContractError, match='divergente'):
            SupervisedSessions._check_host_release(backend, expected, tampered)
    with pytest.raises(ContractError, match='ya consumido|preexistente'):
        supervisor.run(expected, plan, output=port.output, **args)
    assert port.start.call_count == 1
