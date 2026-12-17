"""Dobles explícitos de Docker y de los modelos; lease, B y buzón reales en CPU."""
from importlib import import_module
import argparse
from contextlib import nullcontext
from copy import deepcopy
from datetime import datetime, timezone
import json
import sys
from types import SimpleNamespace as NS
from unittest.mock import Mock
from uuid import uuid4

import pytest

from research import dq_pilot_stage_lease_v1 as leases, dq_supervised_qwen_cpu as cpu
from research.dq_pilot_supervised_visual_v1 import file_digest, visual_operation
from scripts import run_dq_qwen_cpu_worker as worker
from scripts.dq_pilot37_memory_policy import COUNTERS
api = import_module("fases.04_integracion_ia.Backend.tests.test_dq_pilot46_supervised_sessions")
_dq_pilot53_supervisor_fixtures = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot53_supervisor")
NOW = _dq_pilot53_supervisor_fixtures.NOW
snapshot = _dq_pilot53_supervisor_fixtures.snapshot


def translation(reg):
    context = dict(stage='E1', **{k: 'a'*64 for k in ('ranking_sha256', 'reserve_sha256', 'ct2l_terminal_sha256',
                                                     'accumulated_description_sha256')})
    visual = dict(generation={'question': 'Is there a brick tower?'}, dq_terminal_sha256='b'*64,
                  approved_panel={}, question_review={})
    return visual_operation(reg, {'round_index': 1}, 'qwen_translation', str(uuid4()), context=context, visual=visual)


@pytest.fixture
def wired(tmp_path, monkeypatch):
    root = tmp_path/'lease'
    root.mkdir(mode=0o700)
    monkeypatch.setattr(leases, 'HOST_GPU_LEASE', root)
    lease = leases.StageLease.for_host()
    app, service = api.fixture_app(tmp_path, cpu=False, host_lease_receipts=root)
    with api.client_for(app) as client:
        sid, reg = api.prepare(client, tmp_path, 'qwen-cpu-supervised')
        profile = dict(configuration_sha256=cpu.QWEN_CPU_CONFIG_SHA256, policy_sha256=cpu.POLICY_B_SHA256)
        reg = dict(reg, mode='real', qwen=profile, qwen_translation=profile)
        api.sessions.atomic(tmp_path/'inbox'/'registrations'/f'{sid}.json', reg)
        expected = api.register(client, sid)
        output = tmp_path/'worker'
        target = dict(model=str(tmp_path/'unused'), output=str(output))
        plan = cpu.launch_plan(expected, files=cpu.asset_hashes(target), image_id=cpu.IMAGE)
        auth = dict(contract_version='atlas-dq53-operator-approval-v1', operation_sha256=cpu.digest(expected),
                    plan_sha256=cpu.digest(plan), expires_at='2026-11-23T00:00:00Z', mode='real', maximum_launches=1, approved=True)
        args = dict(authorization=auth, approved_sha256=file_digest(cpu.native_bytes(auth)), now=NOW, output=output)
        port = cpu.QwenCPUPort(expected, plan, target, lease=lease, fetch_expected=lambda: api.expected(client, sid))
        cgroot, cid = tmp_path/'cgroups', 'd'*64
        scope = f'/system.slice/docker-{cid}.scope'
        cgpath = cgroot/scope.lstrip('/')
        cgpath.mkdir(parents=True)
        (cgroot/'cgroup.controllers').touch()
        events = cgpath/'cgroup.events'
        events.write_text('populated 1\n')
        state = dict(Status='created', Running=False, Restarting=False, Pid=0, ExitCode=0, OOMKilled=False)
        doc = dict(Id=cid, Name=f"/{plan['container_name']}", Image=cpu.IMAGE, State=state,
            HostConfig=dict(Runtime='runc', Privileged=False, Devices=[], DeviceRequests=None, NetworkMode='none'),
            Config=dict(Labels={'atlas.dq.operation-sha256': cpu.digest(expected)}))
        commands = []
        control = NS(mode='ok', hold=False)

        def close(code, *, empty=True):
            assert lease.owner.exists()
            state.update(Status='exited', Running=False, Pid=0, ExitCode=code)
            if empty and not control.hold:
                events.write_text('populated 0\n')
            return state

        def docker(*cmd, **_):
            commands.append(cmd)
            if cmd[1] == 'image':
                return f'{cpu.IMAGE} arm64'
            if cmd[1] == 'create':
                assert '--gpus' not in cmd and '--device' not in cmd and lease.owner.exists()
                assert all(f'{k}={v}' in cmd for k, v in worker.CPU_ENV.items())
                return cid
            if cmd[1] == 'inspect':
                return json.dumps([doc])
            if cmd[1] == 'start':
                assert lease.owner.exists() and not (output/'armed').exists()
                state.update(Status='running', Running=True, Pid=120)
                return cid
            raise AssertionError(cmd)

        def sample(pid=None, *, phase, container_id=None, **_):
            psi = 0.1 if control.mode == 'psi' and phase == 'container_running' else 0.0
            stamp = dict(utc=datetime.now(timezone.utc).isoformat(), monotonic_ns=cpu.time.monotonic_ns())
            pressure = {kind: dict(avg10=psi, avg60=0., avg300=0., total=0) for kind in ('some', 'full')}
            group = dict(available=bool(pid), path=str(cgpath) if pid else None, errors=[], metrics={
                'memory.swap.current': 0, 'memory.stat': dict.fromkeys(COUNTERS, 0),
                'memory.events': {'oom': 0, 'oom_kill': 0}, 'memory.pressure': pressure})
            if pid:
                assert pid == 121 and lease.owner.exists() and (output/'armed').exists()
                if control.mode in ('ok', 'bad_hash'):
                    result = api.qwen_terminal(expected)['result']
                    cpu.publish(output/'result.json', cpu.native_bytes(dict(operation_sha256=cpu.digest(expected), result=result)))
                    proof = dict(operation_sha256=cpu.digest(expected), device='cpu', dtype='bfloat16', model_loads=1, inferences=1,
                                 load_ms=1., inference_ms=1., input_tokens=10,
                                 result_sha256=cpu.digest(result) if control.mode == 'ok' else 'f'*64)
                    cpu.publish(output/'worker-cpu.json', cpu.native_bytes(proof))
                    close(0)
                if control.mode == 'timeout':
                    close(124)
                if control.mode == 'crash':
                    raise KeyboardInterrupt
            return dict(timestamp=stamp, timestamp_end=stamp, errors=[], available_kib=60*1024**2,
                        counters=dict.fromkeys(COUNTERS, 0), psi=psi, host={'psi': pressure}, worker_rss_kib=10 if pid else 0,
                        phase=phase, container_id=container_id, worker_pid=pid, cgroup=group, cuda_pids=[], ollama=False)

        monkeypatch.setattr(cpu.host, 'CGROUPS', cgroot)
        monkeypatch.setattr(cpu.host, '_cgroup', lambda _: scope)
        monkeypatch.setattr(cpu.host, '_stable', lambda _: snapshot())
        monkeypatch.setattr(cpu.host, '_other_pipeline_absent', lambda: True)
        monkeypatch.setattr(cpu.host, 'command', docker)
        monkeypatch.setattr(cpu, 'worker_pid', lambda _: 121)
        monkeypatch.setattr(cpu, 'verify_qwen_snapshot', Mock(return_value={'verified': True}))
        monkeypatch.setattr(cpu.base, 'sample', sample)
        monkeypatch.setattr(cpu.base, 'stop', lambda key: close(143) if key == cid else pytest.fail('contenedor ajeno'))
        monkeypatch.setattr(cpu.time, 'sleep', lambda _: None)

        def supervisor(p=port):
            return cpu.QwenCPUSupervisor(state=tmp_path/'state', inbox=tmp_path/'inbox', lease=lease, worker=p)

        yield NS(**locals())


def test_explicit_profile_and_lease(wired):
    w = wired
    parser = argparse.ArgumentParser()
    cpu.cli_parser(parser)
    assert parser.parse_args('reconcile --packet p --inbox i --state s'.split()).cpu_action == 'reconcile'
    with pytest.raises(ValueError, match='no registrada'):
        cpu.check_expected(dict(w.expected, configuration_sha256='a'*64))
    competitor = dict(w.expected, component='crosstext2loc', operation_id=str(uuid4()))
    w.lease.claim(competitor, authorization_sha256='a'*64)
    with pytest.raises(ValueError, match='ocupado'):
        w.supervisor().run(w.expected, w.plan, **w.args)
    with pytest.raises(ValueError, match='sin lease'):
        w.port.start(w.plan)
    assert not w.commands


def test_cpu_terminal_is_consumed_once_without_marking_gpu(wired):
    w = wired
    terminal = w.supervisor().run(w.expected, w.plan, **w.args)
    assert terminal['status'] == 'SUCCEEDED' and not w.lease.owner.exists()
    assert terminal['release']['worker_device'] == 'cpu' and terminal['release']['torch_allocated_bytes'] is None
    assert terminal == w.supervisor().reconcile(w.expected, output=w.output)
    assert api.consume(w.client, w.sid, terminal).json()['applied'] is True
    assert api.consume(w.client, w.sid, terminal).json()['applied'] is False
    assert w.service.load(w.sid)['gpu_used'] is False
    assert api.expected(w.client, w.sid)['input']['qwen_terminal_sha256'] == cpu.digest(terminal)
    altered = deepcopy(terminal)
    altered['release']['torch_allocated_bytes'] = 0
    with pytest.raises(ValueError, match='CPU no acreditada'):
        cpu.validate_terminal(w.expected, altered)


@pytest.mark.parametrize('mode,status', [('psi', 'STOPPED_MEMORY'), ('timeout', 'TIMED_OUT'), ('bad_hash', 'FAILED')])
def test_failure_no_output_and_no_automatic_retry(wired, mode, status):
    w = wired
    w.control.mode = mode
    terminal = w.supervisor().run(w.expected, w.plan, **w.args)
    assert terminal['status'] == status and terminal['result'] is None and not w.lease.owner.exists()
    assert w.supervisor().reconcile(w.expected, output=w.output) == terminal
    assert sum(cmd[1] == 'start' for cmd in w.commands) == 1


def test_crash_reconciles_owned_container_and_retains_lease_until_cgroup_empty(wired):
    w = wired
    w.control.mode, w.control.hold = 'crash', True
    with pytest.raises(KeyboardInterrupt):
        w.supervisor().run(w.expected, w.plan, **w.args)
    fresh = cpu.QwenCPUPort(w.expected, w.plan, w.target, lease=w.lease, fetch_expected=None)
    terminal = w.supervisor(fresh).reconcile(w.expected, output=w.output)
    assert terminal['status'] == 'FAILED' and w.lease.owner.exists()
    w.events.write_text('populated 0\n')
    assert w.supervisor(fresh).reconcile(w.expected, output=w.output) == terminal
    assert not w.lease.owner.exists() and sum(cmd[1] == 'start' for cmd in w.commands) == 1


@pytest.mark.parametrize('translate', [False, True])
def test_worker_uses_cpu_only_and_native_outputs(wired, monkeypatch, translate):
    w = wired
    expected = translation(w.reg) if translate else w.expected
    cpu.check_expected(expected)
    text = '¿Hay una torre de ladrillo?' if translate else 'A wide square and a brick tower.'
    device, bf16 = NS(type='cpu'), object()
    tensor = NS(device=device, shape=[1, 12], dtype=bf16, is_floating_point=lambda: True)
    tokens = Mock(device=device)
    tokens.__getitem__ = Mock(return_value=NS(tolist=lambda: [19]))
    model = NS(device=device, buffers=lambda: [], parameters=lambda: [tensor], eval=Mock(), generate=Mock(return_value=tokens))
    tokenizer = Mock(return_value={'input_ids': tensor})
    tokenizer.apply_chat_template.return_value = '<think>\n\n</think>'
    tokenizer.convert_tokens_to_ids.return_value = 20
    tokenizer.decode.return_value = text
    cuda = Mock(side_effect=AssertionError('CUDA no debe inicializarse'))
    monkeypatch.setitem(sys.modules, 'torch', NS(cuda=NS(_lazy_init=cuda, is_available=cuda), bfloat16=bf16,
        random=NS(default_generator=NS(manual_seed=Mock())), inference_mode=nullcontext))
    load = Mock(return_value=model)
    monkeypatch.setitem(sys.modules, 'transformers', NS(AutoModelForCausalLM=NS(from_pretrained=load),
                                                     AutoTokenizer=NS(from_pretrained=Mock(return_value=tokenizer))))
    for k, v in worker.CPU_ENV.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(worker, 'guard_cpu', lambda real=worker.guard_cpu: real(w.tmp_path))
    result, proof = worker.generate(expected, '/snapshot-simulado')
    assert result['translated_question' if translate else 'text'] == text and proof['result_sha256'] == cpu.digest(result)
    assert load.call_args.kwargs == dict(device_map='cpu', dtype=bf16, local_files_only=True, trust_remote_code=False)
    assert model.generate.call_args.kwargs['max_new_tokens'] == (128 if translate else 256)
    cuda.assert_not_called()
    monkeypatch.setenv('CUDA_VISIBLE_DEVICES', '0')
    with pytest.raises(ValueError, match='aislamiento CPU'):
        worker.generate(expected, '/snapshot-simulado')
    assert load.call_count == 1
