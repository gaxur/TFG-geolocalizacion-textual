"""Pruebas CPU; los terminales sintéticos viven en tmp_path y se marcan cpu_fixture."""
from importlib import import_module
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from backend.atlas_api.dq_iterative_sessions import IterativeDialogueSessionService, atomic
from scripts import dq_pilot47_e0_contract as contract
from scripts import run_dq_pilot38_qwen_e0_worker as historical_worker
from scripts import run_dq_pilot47_qwen_e0 as launcher, run_dq_pilot47_qwen_e0_worker as worker
from scripts.dq_pilot32_e0_contract import GEN, canonical, digest, read, write
from tests.test_dq_pilot23_iterative_integration import QwenPort
_fixture_dq_pilot45_session_flow = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot45_session_flow")
build_app = _fixture_dq_pilot45_session_flow.build_app
_fixture_dq_pilot46_supervised_sessions = import_module("fases.04_integracion_ia.Backend.tests.test_dq_pilot46_supervised_sessions")
PRIVATE = _fixture_dq_pilot46_supervised_sessions.PRIVATE
client_for = _fixture_dq_pilot46_supervised_sessions.client_for


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    model = tmp_path/'model'
    model.mkdir()
    write(model/'config.json', {'max_position_embeddings': GEN['context_tokens']})
    write(model/'generation_config.json', {key: GEN[key] for key in ('eos_token_id', 'pad_token_id')})
    monkeypatch.setattr(launcher, 'gallery_binding', lambda _: dict(candidate_set_sha256='a'*64,
        visual_dataset_id='fixture-visual', embedding_dataset_id='fixture-embeddings', runtime_config_sha256='b'*64,
        publication_gate=launcher.CT2L_GATE))
    return launcher.prepare(tmp_path/'new-package', model, tmp_path)


def synthetic_approval(package, **changes):
    return {**contract.pending(package), 'approved': True, 'gpu_authorized': True, 'expires_at_utc': '2099-11-22T19:00:00Z',
            'cpu_verification_sha256': 'c'*64, 'pending_sha256': contract.sha(package/'authorization.pending.json'), **changes}


def test_new_frozen_package_matches_fastapi_and_historical_worker(prepared):
    request = launcher.validate(prepared)
    plan = read(prepared/'plan.json')
    op = read(prepared/'operation.json')
    pending = contract.pending(prepared)
    assert worker.generate is historical_worker.generate and worker.tokenize is historical_worker.tokenize
    assert request['generation'] == GEN and plan['limits']['timeout_seconds'] == 360
    assert plan['memory_policy']['module_sha256'] == contract.POLICY_HASH
    assert plan['loader']['HF_DEACTIVATE_ASYNC_LOAD'] == 'prohibited'
    assert plan['limits']['next_stage'] is None and not pending['ct2l_authorized'] and not pending['gpu_authorized']
    assert request['attempt_id'] == op['operation_id'] and op['configuration_sha256'] == pending['plan_sha256']
    assert op['input']['prompt_sha256'] == request['prompt_sha256'] == contract.PROMPT_HASH
    service = launcher.session_service(prepared)
    with client_for(build_app(service)) as client:
        session = client.get(f"/api/v1/dialogue-freetext/sessions/{op['session_id']}").json()
        assert session['status'] == 'waiting_authorization' and session['description_es'] == contract.DESCRIPTION
        assert session['session_sha256'] == request['session_sha256'] and session['stage_snapshots'] == []
        assert client.post(f"{PRIVATE}/{op['session_id']}/register-e0").status_code == 503
    assert not (prepared.parent/'execution').exists()
    with pytest.raises(FileExistsError):
        launcher.prepare(prepared.parent, Path(plan['model_path']), prepared.parent)


def test_tampering_approval_and_cpu_isolation(prepared, monkeypatch):
    @contextmanager
    def not_allowed():
        pytest.fail('no debe acceder al lock ni al hardware')
        yield
    monkeypatch.setattr(launcher, 'exclusive_gpu', not_allowed)
    pending = prepared/'authorization.pending.json'
    with pytest.raises(ValueError, match='DQ48/DQ50'):
        launcher.execute(prepared, pending, 'B')
    with pytest.raises(ValueError):
        launcher.execute(prepared, pending, 'A')
    for changes in ({'ct2l_authorized': True}, {'operation_id': str(uuid4())}, {'expires_at_utc': '2020-11-22T19:00:00Z'}):
        with pytest.raises(ValueError):
            contract.validate_approval(prepared, synthetic_approval(prepared, **changes), now=datetime(2026, 11, 22, tzinfo=timezone.utc))
    contract.validate_approval(prepared, synthetic_approval(prepared), now=datetime(2026, 11, 22, tzinfo=timezone.utc))
    plan = read(prepared/'plan.json')
    args = launcher.docker_create('fixture', prepared, prepared.parent, Path(plan['model_path']), cpu=True)
    assert '--gpus' not in args and '--runtime=runc' in args and '--validate-only' in args and '--network=none' in args
    tampered = read(prepared/'operation.json')
    tampered['operation_id'] = str(uuid4())
    atomic(prepared/'operation.json', tampered)
    with pytest.raises(ValueError):
        launcher.validate(prepared)


@pytest.mark.parametrize('stop', [False, True])
def test_seal_to_fastapi_fixture_only(prepared, stop):
    registration = {**read(prepared/'registration.json'), 'mode': 'cpu_fixture'}
    sid = registration['session_id']
    service = IterativeDialogueSessionService(session_root=prepared.parent/'sessions', enabled=True, fixture_mode=True,
                                               supervised_inbox=prepared.parent/'test-inbox')
    inbox = prepared.parent/'test-inbox'
    atomic(inbox/'registrations'/f'{sid}.json', registration)
    output = prepared.parent/'fixture-output'
    raw = output/'worker'
    raw.mkdir(parents=True)
    with client_for(build_app(service)) as client:
        assert client.post(f'{PRIVATE}/{sid}/register-e0').status_code == 200
        expected = client.get(f'{PRIVATE}/{sid}/expected').json()
        op_id = expected['operation_id']
        post = dict(contract_version='dq-pilot37-postflight-b-v1', memory_policy_version=launcher.memory.VERSION,
                    container_id='test-not-a-container', status='FAILED' if stop else 'COMPLETED',
                    errors=['PSI fixture'] if stop else [], memory_policy=dict(version=launcher.memory.VERSION,
                        stopped={'reason': 'PSI fixture'} if stop else None, has_memory_warning=False), host=dict(cuda_pids=[]),
                    state=dict(Running=False, Restarting=False, Pid=0, ExitCode=137 if stop else 0, OOMKilled=False),
                    container_termination_verified=True, cuda_release_observed=True, resource_release_verified=not stop,
                    policy_compliant=not stop, worker_release_verified=not stop, operation_succeeded=not stop, verified=not stop)
        req = read(prepared/'request.json')
        native = QwenPort().transform(stage='E0', transcript=req['transcript'], prompt=req['prompt'])
        native.update(model=req['model'], **{k: req[k] for k in ('session_id', 'session_sha256', 'description_sha256')})
        write(raw/'qwen-e0.json', native)  # Incluso si existe una salida parcial, STOP no la incorpora.
        if not stop:
            write(raw/'worker-release.json', dict(allocated_bytes=0, reserved_bytes=0))
            write(raw/'attempt-result-binding.json', dict(session_id=sid, operation_id=op_id,
                operation_sha256=digest(canonical(expected)), result_sha256=contract.sha(raw/'qwen-e0.json')))
        terminal = launcher.seal_terminal(prepared, output, expected, post, launcher.memory.PolicyStop('PSI fixture') if stop else None)
        assert terminal['mode'] == 'cpu_fixture' and terminal['status'] == ('STOPPED_MEMORY' if stop else 'SUCCEEDED')
        wrong = {**terminal, 'operation_id': str(uuid4())}
        destination = inbox/'terminals'/f'{op_id}.json'
        atomic(destination, wrong)
        consume = f'{PRIVATE}/{sid}/terminals/{op_id}'
        assert client.post(consume).status_code == 409
        atomic(destination, terminal)
        assert client.post(consume).json()['applied'] is True
        assert client.post(consume).json()['applied'] is False
        next_op = client.get(f'{PRIVATE}/{sid}/expected')
        if stop:
            assert terminal['result'] is None and next_op.status_code == 409
        else:
            assert next_op.json()['component'] == 'crosstext2loc'
            assert contract.pending(prepared)['ct2l_authorized'] is False
