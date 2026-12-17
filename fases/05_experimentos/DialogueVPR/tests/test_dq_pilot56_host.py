"""Contrato host en CPU: ningún test invoca NVIDIA, arranca DQ17 ni reserva hardware."""
from importlib import import_module
import errno
import json
from pathlib import Path
import socket
import subprocess
from unittest.mock import Mock

import pytest

from research import dq_pilot56_host as host
from research import dq_pilot56_isolation as isolation
from research.dq_pilot53_supervisor import VisualSupervisor, launch_plan
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_visual_v1 import ContractError, digest, file_digest, native_bytes
from scripts import prepare_dq_pilot53_worker as packetizer
_dq_pilot53_supervisor_fixtures = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot53_supervisor")
binding = _dq_pilot53_supervisor_fixtures.binding
operation = _dq_pilot53_supervisor_fixtures.operation
snapshot = _dq_pilot53_supervisor_fixtures.snapshot
write_output = _dq_pilot53_supervisor_fixtures.write_output


def test_preparation_host_does_not_create_auth_or_start(tmp_path, monkeypatch):
    client, service, session, expected = operation(tmp_path)
    panel = service.load(session)['supervised']['visual']['E0']['approved_panel']
    context = service.supervisor.visual_context(session)
    expected.update(mode='real', configuration_sha256=file_digest(packetizer.RUNTIME.read_bytes()))
    context['mode'] = 'real'  # solo fixture de forma; no se escribe a una sesión real
    monkeypatch.setattr(packetizer, 'processor_check', lambda *_, **__: {'cpu_fixture':True})
    packet, output = tmp_path/'packet', tmp_path/'result'
    checkpoint = Path(json.loads(packetizer.RUNTIME.read_bytes())['model']['checkpoint_root'])
    manifest = packetizer.prepare(expected, context, panel, media=tmp_path/'inbox'/'visual-media', checkpoint=checkpoint,
                                  packet=packet, image_id=None, host_runtime={'fixture':True}, host_output=output)
    assert manifest['plan']['operation_sha256'] == digest(expected) and manifest['plan']['image_id'] is None
    assert manifest['gpu_authorized'] is False and not output.exists()
    assert manifest['plan']['files']['host_isolation'] == file_digest(isolation.CODE.read_bytes())
    assert not (packet/'authorization.json').exists() and not (packet/'launch-envelope.json').exists()
    assert (packet/'request.json').is_file() and len(list((packet/'media').glob('*.jpg'))) == 4


@pytest.mark.parametrize(('status','data','ok'), [(200,b'{"models":[]}',True), (200,b'{"models":[{"name":"demo"}]}',True),
                                                  (503,b'{"models":[]}',False),(200,b'{}',False),(200,b'{"models":null}',False)])
def test_ollama_only_accepts_explicit_valid_response(monkeypatch, status, data, ok):
    conn = Mock()
    conn.getresponse.return_value.status = status
    conn.getresponse.return_value.headers.get_content_type.return_value = 'application/json'
    conn.getresponse.return_value.read.return_value = data
    monkeypatch.setattr(host, 'HTTPConnection', lambda *_a, **_k: conn)
    if ok:
        assert host.ollama_models() == (['demo'] if b'demo' in data else [])
    else:
        with pytest.raises((ContractError, KeyError)):
            host.ollama_models()
    conn.request.assert_called_once_with('GET','/api/ps')
    conn.close.assert_called_once()


def test_preflight_ollama_unreachable_and_lease_busy_prevent_start(tmp_path, monkeypatch):
    _, _, _, expected = operation(tmp_path)
    base, args = binding(expected)
    plan = launch_plan(expected, files={**base['files'],'host_runtime':'a'*64}, image_id=None)
    args['authorization']['plan_sha256'] = digest(plan)
    args['approved_sha256'] = file_digest(native_bytes(args['authorization']))
    lease = StageLease(tmp_path/'lease')
    port = host.GB10HostPort(plan=plan, packet=tmp_path, checkpoint=tmp_path, control=tmp_path/'control',
        output=tmp_path/'result', fetch_expected=lambda:expected, lease=lease)
    monkeypatch.setattr(port, 'verify_packet', lambda:None)
    monkeypatch.setattr(host.shutil, 'which', lambda *_a, **_k:'/mock/bin')
    monkeypatch.setattr(host, '_unit', lambda _: {'LoadState':'not-found'})
    monkeypatch.setattr(host, 'CGROUPS', tmp_path)
    (tmp_path/'cgroup.controllers').touch()
    monkeypatch.setattr(host, 'ollama_models', Mock(side_effect=TimeoutError))
    monkeypatch.setattr(host, '_stable', Mock(side_effect=AssertionError('sin sondear CUDA')))
    port.start = Mock(side_effect=AssertionError('sin arrancar'))
    supervisor = VisualSupervisor(state=tmp_path/'state', inbox=tmp_path/'inbox', lease=lease, worker=port)
    with pytest.raises(TimeoutError):
        supervisor.run(expected, plan, output=port.output, **args)
    assert not lease.owner.exists()
    lease.claim({**expected, 'session_id':'otra'}, authorization_sha256='b'*64)
    with pytest.raises(ContractError, match='ocupado'):
        supervisor.run(expected, plan, output=port.output, **args)
    port.start.assert_not_called()


def test_network_gate_requires_kernel_denial(monkeypatch):
    allowed = Mock(return_value=Mock(spec=socket.SocketType))
    monkeypatch.setattr(socket, 'socket', allowed)
    with pytest.raises(RuntimeError, match='operación no denegada'):
        isolation.probe(Mock(), Mock())
    allowed.return_value.close.assert_called_once()
    isolation.denied(Mock(side_effect=PermissionError(errno.EPERM, 'EPERM')))
    with pytest.raises(RuntimeError, match='denegación inesperada'):
        isolation.denied(Mock(side_effect=FileNotFoundError(errno.ENOENT, 'ENOENT')))


@pytest.mark.parametrize('broken', ['verify_context', 'install_landlock', 'install_seccomp', 'probe'])
def test_sandbox_failure_never_executes_armed_worker(tmp_path, monkeypatch, broken):
    gate = tmp_path/'armed'
    gate.touch()
    execv = Mock()
    monkeypatch.setattr(isolation.os, 'execv', execv)
    for control in ('verify_context', 'install_landlock', 'install_seccomp', 'probe'):
        monkeypatch.setattr(isolation, control, Mock(side_effect=RuntimeError(broken) if control == broken else None))
    with pytest.raises(RuntimeError, match=broken):
        isolation.main(['user','net','ipc', str(gate), 'must-not-run.py'])
    execv.assert_not_called()


def test_host_namespace_is_rejected():
    with pytest.raises(RuntimeError, match='namespaces privados'):
        isolation.verify_context(isolation.namespaces())


def test_failed_network_probe_blocks_preflight_before_cuda(tmp_path, monkeypatch):
    port = host.GB10HostPort(plan={'operation_id':'probe','operation_sha256':'a'*64}, packet=tmp_path,
        checkpoint=tmp_path, control=tmp_path/'control', output=tmp_path/'result', fetch_expected=Mock(), lease=Mock())
    monkeypatch.setattr(port, 'verify_packet', Mock())
    monkeypatch.setattr(host.shutil, 'which', lambda *_a, **_kw:'/mock/bin')
    monkeypatch.setattr(host, '_unit', lambda _: {'LoadState':'not-found'})
    monkeypatch.setattr(host, 'CGROUPS', tmp_path)
    (tmp_path/'cgroup.controllers').touch()
    monkeypatch.setattr(host, 'ollama_models', lambda: [])
    monkeypatch.setattr(host, '_stable', Mock(side_effect=AssertionError('sin sondear CUDA')))
    command = Mock(side_effect=subprocess.CalledProcessError(1, 'systemd-run'))
    monkeypatch.setattr(host, 'command', command)
    with pytest.raises(subprocess.CalledProcessError):
        port.preflight(port.plan)
    assert all(prop in command.call_args.args for prop in isolation.PROPERTIES)
    assert str(isolation.CODE) in command.call_args.args


def test_isolated_worker_uses_only_fresh_ollama_observation(tmp_path, monkeypatch):
    from research.dq_pilot_gb10_runtime_v1 import LinuxGB10ResourceProbe

    path = tmp_path/'monitor.jsonl'
    op = 'a'*64
    now = 10_000_000_000
    monkeypatch.setattr(host.time, 'monotonic_ns', lambda: now)
    observer = lambda: host.monitored_ollama(path, op)
    assert observer() == ['NOT_VERIFIED']
    for row, expected in (({'ollama': []}, []), ({'ollama': ['resident']}, ['resident']),
                          ({'operation_sha256':'b'*64}, ['NOT_VERIFIED']),
                          ({'monotonic_ns':now-5_000_000_001}, ['NOT_VERIFIED']),
                          ({'ollama':None}, ['NOT_VERIFIED'])):
        path.write_bytes(native_bytes({'operation_sha256':op,'monotonic_ns':now,'ollama':[],**row}))
        assert observer() == expected

    path.write_bytes(native_bytes(dict(operation_sha256=op,monotonic_ns=now,ollama=[])))
    sample = dict(available=1,swap_used=0,vmstat={},psi=0,gpu=[])
    monkeypatch.setattr(LinuxGB10ResourceProbe, '_sample', staticmethod(lambda:sample))
    monkeypatch.setattr(subprocess, 'run', Mock(side_effect=AssertionError('sin consulta Ollama en red')))
    probe = LinuxGB10ResourceProbe(disk_path=tmp_path, samples=1, ollama_observer=observer)
    assert probe.snapshot()['ollama_models'] == []


@pytest.mark.parametrize(('group','status','published'), [('removed','SUCCEEDED',True), ('empty','SUCCEEDED',False),
    ('populated','SUCCEEDED',False), ('removed','STOPPED_MEMORY',False), ('removed','TIMED_OUT',False)])
def test_host_proof_arm_order_and_no_partial_publication(tmp_path, monkeypatch, group, status, published):
    _, _, _, expected = operation(tmp_path)
    base, args = binding(expected)
    plan = launch_plan(expected, files={**base['files'],'host_runtime':'a'*64}, image_id=None)
    args['authorization']['plan_sha256'] = digest(plan)
    args['approved_sha256'] = file_digest(native_bytes(args['authorization']))
    lease = StageLease(tmp_path/'lease')
    port = host.GB10HostPort(plan=plan, packet=tmp_path, checkpoint=tmp_path, control=tmp_path/'control',
        output=tmp_path/'result', fetch_expected=lambda:expected, lease=lease)
    identity = dict(unit=port.unit, invocation_id='7'*32, pid=300, cgroup_path='/user.slice/'+port.unit,
                    operation_sha256=digest(expected))
    monkeypatch.setattr(host, 'CGROUPS', tmp_path)
    (tmp_path/'cgroup.controllers').touch()
    cg = tmp_path/identity['cgroup_path'].lstrip('/')
    if group != 'removed':
        cg.mkdir(parents=True)
        (cg/'cgroup.events').write_text('populated '+('0' if group == 'empty' else '1'))
    monkeypatch.setattr(host, '_stable', lambda _:snapshot())
    monkeypatch.setattr(host, '_unit', lambda _:dict(ExecMainPID='300', MainPID='0', Description=port.label, InvocationID='7'*32,
        ControlGroup='', SubState='exited', Result='success', ExecMainStatus='0', ExecMainCode='1'))
    port.preflight = lambda p:{**snapshot(), 'exclusive_pipeline_checked':True,
        'expected_operation_sha256':digest(expected), 'verified_plan_sha256':digest(plan)}
    port.start = lambda _:identity
    def arm(_):
        assert lease.owner.exists() and (tmp_path/'state'/digest(expected)/'identity.json').exists()
        write_output(expected, port.output)  # incluso si el worker produjo artefactos antes de STOP
    port.arm = arm
    port.wait = lambda *_, **_kw:dict(status=status, stop_reason='cpu_fixture' if status == 'STOPPED_MEMORY' else None, monitor_verified=True)
    supervisor = VisualSupervisor(state=tmp_path/'state', inbox=tmp_path/'inbox', lease=lease, worker=port)
    terminal = supervisor.run(expected, plan, output=port.output, **args)
    assert bool(terminal['result']) is published
    assert lease.owner.exists() is (group != 'removed')
    if group != 'removed':
        postflight = json.loads((tmp_path/'state'/digest(expected)/'decision.json').read_bytes())['postflight']
        assert postflight['resource_release_verified'] is False
        assert postflight['release_blocker'] == 'host_cgroup_not_removed'
        assert postflight['observed_cgroup_state'] == group
    if published:
        assert terminal['visual_safety']['dq_post_exit']['invocation_id'] == '7'*32
        assert terminal['visual_safety']['dq_post_exit']['cgroup_state'] == 'removed'
