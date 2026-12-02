"""Contrato versionado de recuperación manual; no modifica la inferencia DQ32."""
from datetime import datetime, timezone
from pathlib import Path
import re
import uuid

from scripts.dq_pilot32_e0_contract import (
    DESCRIPTION_HASH, GEN, IMAGE, LIMITS, MODEL, RESOURCES, SESSION, STOP,
    adapt, canonical, digest, equal, hashes, read, require, verify_snapshot,
)

VERSION = 'dq-pilot35-qwen-e0'
STATE = Path('/tmp/opencode/dq-pilot35-state')
PREVIOUS = Path('/tmp/opencode/dq-pilot32-state') / SESSION
PREVIOUS_CONTAINER = 'dq-pilot32-qwen-e0-9f2dc0aa4b97'
PREVIOUS_CONTAINER_ID = 'c0df354329f41f32ca4979efd5a3629f400f6f17dd6d7b97cffa6452eebae133'
PREVIOUS_HASHES = {
    'terminal-commit.json': '15b14705bce13904180de7fb88a06c8bbd8606e2c7f211b8cd19397867fa11a1',
    'release.json': '9d747c19f28b3df82ccefd840190aed7ff25d4fe7ac03cd8ae7ec29b22c50726',
    'runtime-telemetry.json': '25ef10390a684541634f735970b0039737fb3248f754bfff0bc9f970fc2dbcc6',
    'bound-inputs/request.json': '5db784f0f99e1a8ec8080d01967e5e7a660e959251803046d035d6bee3690206',
    'bound-inputs/plan.json': 'd8663366fcb54253659cf4df21d62b50393b15d9e92d9537d0b75e9f8e232e4a',
    'bound-inputs/authorization.approved.json': '4f2001d6c6d9a34b5e8fa186311f1e008b0606165041d62c1063bee9652e8c05',
}
OUTPUTS = ['qwen-e0.json', 'attempt-result-binding.json', 'runtime-telemetry.json',
           'postflight.json', 'release.json', 'terminal-commit.json']


def attempt_id():
    return 'qwen-e0-attempt-2-' + str(uuid.uuid4())


def validate_history(history):
    require(history['contract_version'] == VERSION+'-previous-attempt-v1', 'contrato predecessor')
    equal(history['session_id'], SESSION, 'sesión predecessor')
    equal(history['previous_output'], str(PREVIOUS), 'ruta predecessor')
    equal(history['container_name'], PREVIOUS_CONTAINER, 'contenedor predecessor')
    equal(history['container_id'], PREVIOUS_CONTAINER_ID, 'ID predecessor')
    equal(history['status'], 'FAILED', 'estado predecessor')
    for name, value in PREVIOUS_HASHES.items():
        equal(history['files_sha256'][name], value, 'hash predecessor '+name)
    state = history['container_state']
    require(state['Running'] is False and state['Restarting'] is False and state['Pid'] == 0,
            'predecessor no detenido')
    equal(history['cuda_compute_pids'], [], 'CUDA predecessor')


def identity(attempt, history):
    validate_history(history)
    ident = attempt['attempt_id']
    require(isinstance(ident, str) and re.fullmatch(r'qwen-e0-attempt-2-[0-9a-f-]{36}', ident),
            'identidad de intento inválida')
    equal(str(uuid.UUID(ident.removeprefix('qwen-e0-attempt-2-'))), ident.removeprefix('qwen-e0-attempt-2-'), 'UUID')
    equal(attempt, dict(contract_version=VERSION+'-attempt-v1', attempt_id=ident,
          attempt_number=2, session_id=SESSION, stage='QWEN_E0', description_sha256=DESCRIPTION_HASH,
          kind='MANUAL_OPERATOR_REQUESTED_SECOND_ATTEMPT', automatic_retry=False,
          gpu_authorized=False, status='PREPARED_WAITING_OPERATOR_AUTHORIZATION',
          created_at_utc=attempt['created_at_utc'], previous_attempt_sha256=digest(canonical(history))),
          'identidad completa del intento')
    require(datetime.fromisoformat(attempt['created_at_utc']).utcoffset().total_seconds() == 0,
            'timestamp de intento no UTC')
    return ident


def request_for(legacy, session, attempt, history):
    ident = identity(attempt, history)
    return {**adapt(legacy, session), 'contract_version': VERSION+'-worker-request-v1',
            'attempt_id': ident, 'attempt_number': 2, 'attempt_sha256': digest(canonical(attempt)),
            'previous_attempt_sha256': digest(canonical(history)), 'outputs': OUTPUTS}


def plan_for(package, model, code, request_hash, attempt, history, state_root=STATE, memory_policy=None):
    ident = identity(attempt, history)
    plan = dict(contract_version=VERSION+'-plan-v1', session_id=SESSION, attempt_id=ident,
                attempt_number=2, request_sha256=request_hash, model=MODEL, image=IMAGE,
                code_sha256=code, inference_contract_sha256=code['scripts/dq_pilot32_e0_contract.py'],
                recovery_contract_sha256=code['scripts/dq_pilot35_e0_recovery.py'],
                attempt_sha256=digest(canonical(attempt)), previous_attempt_sha256=digest(canonical(history)),
                paths=dict(host_package=str(package), model=str(model), state_root=str(state_root),
                           host_output=str(state_root / SESSION / 'attempts' / ident),
                           package='/pilot', worker_model='/model', output='/output',
                           session='/pilot/session.json'), limits=LIMITS, resources=RESOURCES,
                 outputs=OUTPUTS, stop_conditions=STOP, launch_kind='MANUAL_SECOND_ATTEMPT_NO_AUTOMATIC_RETRY')
    if memory_policy is not None:
        from scripts.dq_pilot37_memory_policy import binding
        equal(memory_policy, binding(), 'política B del plan')
        plan['memory_policy'] = memory_policy
    return plan


def pending(package):
    request = read(package / 'request.json')
    return dict(contract_version=VERSION+'-authorization-v1', session_id=SESSION,
                attempt_id=request['attempt_id'], attempt_number=2, **hashes(package),
                approved=False, gpu_authorized=False, authorization_consumed=False,
                single_use=True, status='PENDING_OPERATOR_AUTHORIZATION', expires_at_utc=None)


def validate_authorization(package, authorization, now=None):
    expiry = authorization.get('expires_at_utc')
    require(isinstance(expiry, str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', expiry),
            'caducidad obligatoria UTC')
    require((now or datetime.now(timezone.utc)) < datetime.fromisoformat(expiry.replace('Z', '+00:00')),
            'autorización caducada')
    equal(authorization, {**pending(package), 'status': 'OPERATOR_AUTHORIZED', 'approved': True,
                          'gpu_authorized': True, 'expires_at_utc': expiry}, 'autorización de intento')


def validate(package, model, *, execute=False, runtime_layout=False, verify_weights=True):
    attempt, history = read(package / 'attempt.json'), read(package / 'previous-attempt.json')
    request = read(package / 'request.json')
    equal(request, request_for(read(package / 'legacy-request.json'), read(package / 'session.json'),
                              attempt, history), 'request recuperación')
    plan = read(package / 'plan.json')
    paths = plan['paths']
    for name in ('host_package', 'model', 'state_root'):
        require(Path(paths[name]).is_absolute(), 'ruta host no absoluta: '+name)
    require(Path(paths['state_root']).resolve() != PREVIOUS.parent.resolve(), 'reutilización del estado anterior')
    equal(plan, plan_for(Path(paths['host_package']), Path(paths['model']), plan['code_sha256'],
                        hashes(package)['request_sha256'], attempt, history, Path(paths['state_root']),
                        memory_policy=plan.get('memory_policy')), 'plan recuperación')
    if runtime_layout or execute:
        require(package == Path('/pilot') and model == Path('/model'), 'rutas runtime no autorizadas')
    else:
        require(package == Path(paths['host_package']) and model == Path(paths['model']), 'rutas host no autorizadas')
    if execute:
        approval = read(package / 'authorization.approved.json')
        validate_authorization(package, approval)
        equal(read(package / 'claim.json'), dict(session_id=SESSION, attempt_id=attempt['attempt_id'],
              attempt_number=2, **hashes(package), authorization_sha256=digest((package/'authorization.approved.json').read_bytes())),
              'reserva de intento')
    verify_snapshot(model, full=verify_weights)
    return request
