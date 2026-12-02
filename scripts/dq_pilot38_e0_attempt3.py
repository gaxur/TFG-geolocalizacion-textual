"""Adaptador E0 del intento 3: B explícita, identidad y código sin defaults de inferencia."""
from datetime import datetime, timezone
from pathlib import Path
import re
import uuid

from scripts import dq_pilot35_e0_recovery as previous
from scripts import dq_pilot37_memory_policy as memory
from scripts.dq_pilot32_e0_contract import (
    DESCRIPTION_HASH, GEN, IMAGE, LIMITS, MODEL, RESOURCES, SESSION,
    adapt, canonical, digest, equal, hashes, read, require, verify_snapshot,
)

VERSION = 'dq-pilot38-qwen-e0'
STATE = Path('/tmp/opencode/dq-pilot38-state')
SECOND_ID = 'qwen-e0-attempt-2-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01'
SECOND_ROOT = previous.STATE / SESSION / 'attempts' / SECOND_ID
SECOND_CONTAINER = 'dq-pilot35-qwen-e0-84d3a9c8-efdc-4c90-8dfc-f8425f56dd01'
SECOND_CONTAINER_ID = '0ddbdbde070d6a71d7e264e87ce3679d669cc818745f978ac68bb6f6e9b01d4c'
SECOND_HASHES = {
    'terminal-commit.json': 'b70ccfe282ad79a1c9d4450cea8bdf694092ad7bd90a5033d1495a607bbeefef',
    'release.json': '2222bf9acb122633bc3519b2d961478801b11bcbc964df75a38314899e16dc1a',
    'runtime-telemetry.json': 'df74ed299f8a39593eb64262c4a101503c0b07fa3b5788bd14e2aeb5234d2e09',
    'bound-inputs/request.json': 'd1b617458df6aa738da26d95c5f25cd26d81af6313467f7985c9a7b47f09d400',
    'bound-inputs/plan.json': '602ffff45587e887e56b3ff4341a3b3433549bf8bc09ee6f5e50915a9b5646c9',
    'bound-inputs/authorization.pending.json': '48105ef1e30dfab1900a99b47dc3d6e66817180a69b5dec3db3e9b5be9197a84',
}
PREDECESSORS = (
    (previous.PREVIOUS, previous.PREVIOUS_CONTAINER, previous.PREVIOUS_CONTAINER_ID, previous.PREVIOUS_HASHES),
    (SECOND_ROOT, SECOND_CONTAINER, SECOND_CONTAINER_ID, SECOND_HASHES),
)
OUTPUTS = previous.OUTPUTS
STOP = ['timeout', 'memory_or_psi_gate', 'swap_io', 'second_global_direct_reclaim_within_10s',
        'cgroup_reclaim_swap_oom', 'global_oom', 'foreign_cuda', 'ollama_resident',
        'missing_telemetry', 'first_runtime_failure', 'identity_or_hash_mismatch', 'release_failure']


def code_hashes(root):
    paths = [*root.glob('scripts/*dq_pilot32*.py'), *root.glob('scripts/*dq_pilot35*.py'),
             *root.glob('scripts/*dq_pilot38*.py'), root/'scripts/dq_pilot34_memory_telemetry.py',
             root/'scripts/dq_pilot37_memory_policy.py', root/'scripts/dq_pilot37_e0_lifecycle.py',
             *root.glob('src/**/*.py')]
    return {str(p.relative_to(root)): digest(p.read_bytes()) for p in sorted(paths)}


def validate_history(history):
    equal(history['contract_version'], VERSION+'-previous-attempts-v1', 'historial versionado')
    equal(history['session_id'], SESSION, 'sesión del historial')
    equal(len(history['attempts']), 2, 'dos intentos conservados')
    for number, (entry, (root, name, ident, expected)) in enumerate(zip(history['attempts'], PREDECESSORS), 1):
        equal(entry['attempt_number'], number, 'número predecessor')
        equal(entry['previous_output'], str(root), 'ruta predecessor')
        equal(entry['container_name'], name, 'nombre predecessor')
        equal(entry['container_id'], ident, 'ID predecessor')
        equal(entry['status'], 'FAILED', 'estado predecessor')
        for filename, sha in expected.items():
            equal(entry['files_sha256'][filename], sha, 'predecessor '+filename)
        state = entry['container_state']
        require(state['Running'] is False and state['Restarting'] is False and state['Pid'] == 0,
                'predecessor no detenido')
        equal(entry['cuda_compute_pids'], [], 'CUDA predecessor')
        equal(entry['authorization_reusable'], False, 'autorización predecessor')
        equal(entry['execution_reserved'], True, 'reserva predecessor')


def attempt_id():
    return 'qwen-e0-attempt-3-' + str(uuid.uuid4())


def identity(attempt, history):
    validate_history(history)
    ident = attempt['attempt_id']
    require(isinstance(ident, str) and ident.startswith('qwen-e0-attempt-3-'), 'identidad intento 3')
    suffix = ident.removeprefix('qwen-e0-attempt-3-')
    equal(str(uuid.UUID(suffix)), suffix, 'UUID intento 3')
    equal(attempt, dict(contract_version=VERSION+'-attempt-v1', attempt_id=ident,
          attempt_number=3, session_id=SESSION, stage='QWEN_E0', description_sha256=DESCRIPTION_HASH,
          kind='MANUAL_OPERATOR_REQUESTED_THIRD_ATTEMPT', automatic_retry=False,
          gpu_authorized=False, status='PREPARED_WAITING_OPERATOR_AUTHORIZATION',
          created_at_utc=attempt['created_at_utc'], previous_attempts_sha256=digest(canonical(history)),
          memory_policy=memory.binding()), 'identidad completa intento 3')
    require(datetime.fromisoformat(attempt['created_at_utc']).utcoffset().total_seconds() == 0,
            'timestamp de intento no UTC')
    return ident


def request_for(legacy, session, attempt, history, code):
    ident = identity(attempt, history)
    return {**adapt(legacy, session), 'contract_version': VERSION+'-worker-request-v1',
            'attempt_id': ident, 'attempt_number': 3, 'attempt_sha256': digest(canonical(attempt)),
            'previous_attempts_sha256': digest(canonical(history)), 'memory_policy': memory.binding(),
            'execution_code_sha256': code, 'resources': RESOURCES, 'outputs': OUTPUTS}


def plan_for(package, model, code, request_hash, attempt, history, state_root=None):
    ident = identity(attempt, history)
    state_root = STATE if state_root is None else state_root
    return dict(contract_version=VERSION+'-plan-v1', session_id=SESSION, attempt_id=ident,
        attempt_number=3, request_sha256=request_hash, model=MODEL, image=IMAGE,
        code_sha256=code, inference_contract_sha256=code['scripts/dq_pilot32_e0_contract.py'],
        attempt_contract_sha256=code['scripts/dq_pilot38_e0_attempt3.py'],
        memory_policy=memory.binding(), lifecycle_sha256=code['scripts/dq_pilot37_e0_lifecycle.py'],
        attempt_sha256=digest(canonical(attempt)), previous_attempts_sha256=digest(canonical(history)),
        paths=dict(host_package=str(package), model=str(model), state_root=str(state_root),
            host_output=str(state_root/SESSION/'attempts'/ident), package='/pilot', worker_model='/model',
            output='/output', session='/pilot/session.json'), limits=LIMITS, resources=RESOURCES,
        outputs=OUTPUTS, stop_conditions=STOP, launch_kind='MANUAL_THIRD_ATTEMPT_NO_AUTOMATIC_RETRY')


def pending(package):
    request = read(package/'request.json')
    return dict(contract_version=VERSION+'-authorization-v1', session_id=SESSION,
        attempt_id=request['attempt_id'], attempt_number=3, **hashes(package),
        memory_policy=memory.binding(), approved=False, gpu_authorized=False,
        authorization_consumed=False, single_use=True, status='PENDING_OPERATOR_AUTHORIZATION', expires_at_utc=None)


def validate_authorization(package, authorization, now=None):
    expiry = authorization.get('expires_at_utc')
    require(isinstance(expiry, str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', expiry),
            'caducidad obligatoria UTC')
    require((now or datetime.now(timezone.utc)) < datetime.fromisoformat(expiry.replace('Z', '+00:00')),
            'autorización caducada')
    equal(authorization, {**pending(package), 'status': 'OPERATOR_AUTHORIZED', 'approved': True,
          'gpu_authorized': True, 'expires_at_utc': expiry}, 'autorización exclusiva intento 3')


def validate(package, model, *, execute=False, runtime_layout=False, verify_weights=True, code_root=None):
    attempt, history = read(package/'attempt.json'), read(package/'previous-attempts.json')
    request, plan = read(package/'request.json'), read(package/'plan.json')
    code = request['execution_code_sha256']
    equal(code, code_hashes(code_root or Path(__file__).resolve().parents[1]), 'código ejecutable')
    equal(request, request_for(read(package/'legacy-request.json'), read(package/'session.json'),
          attempt, history, code), 'request intento 3')
    paths = plan['paths']
    for name in ('host_package', 'model', 'state_root'):
        require(Path(paths[name]).is_absolute(), 'ruta host no absoluta: '+name)
    equal(paths['state_root'], str(STATE), 'estado exclusivo intento 3')
    equal(plan, plan_for(Path(paths['host_package']), Path(paths['model']), code,
          hashes(package)['request_sha256'], attempt, history, Path(paths['state_root'])), 'plan intento 3')
    memory.authorize_selection(plan, 'B')
    if runtime_layout or execute:
        require(package == Path('/pilot') and model == Path('/model'), 'rutas runtime no autorizadas')
    else:
        require(package == Path(paths['host_package']) and model == Path(paths['model']), 'rutas host no autorizadas')
    equal(read(package/'authorization.pending.json'), pending(package), 'autorización pendiente')
    if execute:
        approved = package/'authorization.approved.json'
        validate_authorization(package, read(approved))
        equal(read(package/'claim.json'), dict(session_id=SESSION, attempt_id=attempt['attempt_id'],
              attempt_number=3, **hashes(package), authorization_sha256=digest(approved.read_bytes())), 'reserva intento 3')
    verify_snapshot(model, full=verify_weights)
    return request
