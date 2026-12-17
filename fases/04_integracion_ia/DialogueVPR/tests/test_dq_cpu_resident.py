"""Dobles de proceso y sesión; la sonda de operadores se ejecuta aparte."""
from importlib import import_module
import asyncio
import json
from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.atlas_api.dq_cpu_progress import cpu_progress
from backend.atlas_api.routes import freetext
from research.dq_pilot_cpu_resident import VARIANT, cpu_runtime
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntimeError
from research.dq_pilot_iterative_controller_v1 import accumulated_description, dialogue_history, digest_text
from research.dq_pilot_real_adapters_v1 import native_round_request
from research.dq_pilot_supervised_v1 import ContractError
from research.dq_pilot_supervised_visual_v1 import digest
from scripts.run_dq_cpu_resident import CPUPort, package_name, validate_cpu_context
fixture = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot19_resident_runtime")


@pytest.mark.parametrize('index', [0, 1, 2])
def test_one_shot_cpu_context_keeps_the_exact_human_history(index):
    session, op = f'dq-iterative-{uuid4()}', str(uuid4())
    original = 'Veo una plaza.'
    turns = [dict(index=i, question_original=f'¿Detalle {i}?', question_es=f'¿Detalle {i}?', answer=dict(
        literal=f'Respuesta exacta {i}.', sha256=digest_text(f'Respuesta exacta {i}.'), human_attested=True))
             for i in range(1, index + 1)]
    context = dict(original_description=original, turns=turns)
    panel = dict(source_ranking_sha256='a'*64)
    stage = f'E{index}'
    request = native_round_request(session_id=session, query_id=f'{session}-{stage}', round_index=index,
        panel=panel, blind_images=[], original_description=original, dialogue_history=dialogue_history(turns), expectation={})
    expected = dict(session_id=session, operation_id=op, stage=stage, input=dict(request=request,
        description_sha256=digest_text(original), accumulated_description_sha256=digest_text(accumulated_description(original, turns))))
    assert package_name(expected) == f'dialoguevpr-q{index+1}-{op}'
    validate_cpu_context(expected, context, panel)
    with pytest.raises(ContractError):
        validate_cpu_context(expected, dict(context, original_description='Otra descripción.'), panel)
    if turns:
        turns[-1]['answer']['literal'] += ' Cambiada.'
        with pytest.raises(ContractError):
            validate_cpu_context(expected, context, panel)


@pytest.mark.parametrize('resident, rounds', [(True, 3), (False, 1)])
def test_cpu_lifecycle(tmp_path, resident, rounds):
    backend = fixture.Backend()
    runtime = cpu_runtime(backend=backend, probe=fixture.Probe(), outcome_schema=fixture.SCHEMA, keep_resident=resident)
    for n in range(rounds):
        path, doc = fixture.request(tmp_path/f'r{n}', session_id='cpu-synthetic', round_index=n, prefix=f'R{n}')
        output = tmp_path/f'out{n}'
        auth = dict(fixture.authorization(path, doc, output), mode=runtime.policy.mode, execution_variant=VARIANT,
                    gpu_authorized=False)
        result = runtime.execute(request_path=path, authorization=auth, identities=auth, operation_root=output)
        assert 'private-' not in result['question'] and json.loads((output/'telemetry.json').read_bytes())['model_loads_total'] == 1
    assert backend.loads == 1 and backend.generates == rounds and backend.releases == (0 if resident else 1)
    runtime.close()
    assert backend.releases == 1 and runtime.state == 'CLOSED'


def test_gpu_approval_does_not_unlock_cpu(tmp_path):
    backend = fixture.Backend()
    runtime = cpu_runtime(backend=backend, probe=fixture.Probe(), outcome_schema=fixture.SCHEMA)
    path, doc = fixture.request(tmp_path/'r0', session_id='cpu-synthetic', round_index=0, prefix='R0')
    output = tmp_path/'out'
    auth = dict(fixture.authorization(path, doc, output), execution_variant=VARIANT)
    with pytest.raises(DQPilotRuntimeError, match='dispositivo'):
        runtime.execute(request_path=path, authorization=auth, identities=auth, operation_root=output)
    assert backend.loads == backend.generates == 0


def test_memory_pressure_releases_without_reloading(tmp_path):
    backend = fixture.Backend()
    runtime = cpu_runtime(backend=backend, probe=fixture.Probe(), outcome_schema=fixture.SCHEMA)
    for n in range(2):
        path, doc = fixture.request(tmp_path/f'r{n}', session_id='cpu-synthetic', round_index=n, prefix=f'R{n}')
        output = tmp_path/f'out{n}'
        auth = dict(fixture.authorization(path, doc, output), gpu_authorized=False, execution_variant=VARIANT)
        execute = lambda: runtime.execute(request_path=path, authorization=auth, identities=auth, operation_root=output)
        if n == 0:
            execute()
            assert runtime.reap_if_needed(memory_pressure=True)
        else:
            with pytest.raises(DQPilotRuntimeError, match='no permite recarga'):
                execute()
    assert (backend.loads, backend.generates, backend.releases) == (1, 1, 1)


def test_cancel_is_not_success(tmp_path):
    worker = CPUPort(plan={'operation_id':'fixture','operation_sha256':'test'}, packet=None, checkpoint=None,
                    control=tmp_path, output=None, fetch_expected=None, lease=None)
    (tmp_path/'cancel.requested').touch()
    worker.arm_failure = None
    worker._ours = lambda _: {'MainPID':'10'}
    assert worker.wait({}, timeout=60) == {'status':'FAILED', 'stop_reason':'operator_cancelled'}


def test_progress_sse_is_scoped_and_keeps_public_session(monkeypatch, tmp_path):
    sid, op = f'dq-iterative-{uuid4()}', str(uuid4())
    operation = dict(component='dq_pilot', mode='real', session_id=sid, operation_id=op)
    meta = dict(status='pending', session_id=sid, supervised={'expected': operation}, rankings_available=True)
    control = tmp_path/f'dialoguevpr-q1-{op}'/'dq56-control'
    control.mkdir(parents=True)
    status = control/'progress.json'
    service = SimpleNamespace(supervisor=SimpleNamespace(inbox=tmp_path/'inbox'), load=lambda _: meta, events=lambda *_: [])
    status.write_text(json.dumps(dict(operation_sha256='a'*64, stage='GENERATING')))
    assert cpu_progress(service, meta) is None
    status.write_text(json.dumps(dict(operation_sha256=digest(operation), stage='GENERATING')))
    monkeypatch.setattr(freetext, 'iterative', lambda _: service)
    monkeypatch.setattr(freetext, 'require_loopback', lambda _: None)

    async def consume():
        async def connected():
            return False
        response = await freetext.event_stream(sid, SimpleNamespace(is_disconnected=connected), follow=True, last_event_id=None)
        try:
            return await anext(response.body_iterator)
        finally:
            await response.body_iterator.aclose()

    assert asyncio.run(consume()) == 'event: dq-progress\ndata: {"variant": "cpu_resident", "stage": "GENERATING"}\n\n'
    assert meta['supervised']['expected'] == operation and meta['status'] == 'pending' and meta['rankings_available']
    assert cpu_progress(service, dict(meta, status='failed')) is None
    status.write_text(json.dumps(dict(operation_sha256='a'*64, stage='GENERATING')))
    assert asyncio.run(consume()) == ': keep-alive\n\n'
    status.write_text(json.dumps(dict(operation_sha256=digest(operation), stage='GENERATING')))
    service.load = lambda _: dict(meta, session_id='dq-iterative-' + str(uuid4()))
    assert asyncio.run(consume()) == ': keep-alive\n\n'
