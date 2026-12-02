"""Contrato E0 aislado. Validación sin importar Torch ni Transformers."""
import hashlib
import json
import os
import re
import tempfile
from datetime import datetime, timezone

from src.tfg_phase0.dialogue_freetext_v1 import build_freetext_prompt, render_literal_transcript
from src.tfg_phase0.f5_text_transform import hash_tree_manifest

SESSION = 'dq-iterative-a925b2a8-9b06-42ec-bc96-9f2dc0aa4b97'
DESCRIPTION_HASH = '09b0c8ab0d08093de96fe1c5fa657afac0b6c915b18f6fb439edca04d21c879b'
MODEL = dict(model_id='Qwen/Qwen3-8B', revision='b968826d9c46dd6066d109eabc6255188de91218',
             artifact_manifest_sha256='d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570',
             prompt_version='dialogue-vpr-freetext-qwen-v1')
IMAGE = 'sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72'
VERSION = 'dq-pilot32-qwen-e0'
GEN = dict(do_sample=False, max_new_tokens=256, seed=0, config_temperature=0.0,
           temperature=None, top_k=None, top_p=None, eos_token_id=[151645, 151643],
           pad_token_id=151643, context_tokens=40960, truncation=False, enable_thinking=False)
LIMITS = dict(maximum_model_loads=1, maximum_inferences=1, timeout_seconds=360,
              automatic_retries=0, fallbacks=0, network_permitted=False,
              downloads_permitted=False, ground_truth_permitted=False, next_stage=None)
OUTPUTS = ['qwen-e0.json', 'runtime-telemetry.json', 'release.json', 'terminal-commit.json']
RESOURCES = dict(min_available_kib=40 * 1024**2, max_preflight_spread_kib=1024**2,
                 max_psi_avg10=0.10, max_cuda_allocated_bytes=32 * 1024**3,
                 max_worker_rss_kib=32 * 1024**2)
STOP = ['timeout', 'memory_or_psi_gate', 'swap_io', 'direct_reclaim', 'oom',
        'foreign_cuda', 'ollama_resident', 'missing_telemetry', 'first_runtime_failure',
        'identity_or_hash_mismatch', 'release_failure']


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False,
                      allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(value).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    fd, temporary = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(canonical(obj) + b'\n')
            out.flush()
            os.fsync(out.fileno())
        os.link(temporary, path)  # No sobreescribir salidas ni marcas de consumo.
        directory = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        os.unlink(temporary)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def equal(actual, expected, label):
    require(canonical(actual) == canonical(expected), f'{label}: divergencia')


def adapt(legacy, session):
    description = session['description_es']
    sha = digest(description.encode())
    body = {k: v for k, v in session.items() if k != 'session_sha256'}
    require(session.get('session_sha256') == digest(canonical(body)), 'hash de sesión incorrecto')
    require(session.get('session_id') == SESSION and sha == DESCRIPTION_HASH
            and sha == session.get('description_sha256'), 'sesión o descripción incorrecta')
    require(session.get('status') == 'waiting_authorization' and session.get('current_stage') == 'QWEN_E0'
            and session.get('gpu_used') is False and session.get('search_executed') is False
            and session.get('controller_root') is None, 'sesión no elegible')
    transcript = render_literal_transcript(description, [])
    prompt = build_freetext_prompt(transcript)
    expected = dict(schema_version='1.0', contract_version='dq-pilot28-qwen-e0-request-v1',
                    session_id=SESSION, stage='E0', description_sha256=sha,
                    transcript=transcript, transcript_sha256=digest(transcript.encode()),
                    prompt=prompt, prompt_sha256=digest(prompt.encode()),
                    model=MODEL, prompt_version=MODEL['prompt_version'],
                    generation=dict(do_sample=False, temperature=None, max_new_tokens=256, enable_thinking=False),
                    constraints=dict(ground_truth_used=False, network_permitted=False,
                                     downloads_permitted=False, training_permitted=False,
                                     automatic_retries=0, fallbacks=0))
    equal(legacy, expected, 'solicitud original')
    return {**expected, 'contract_version': VERSION+'-worker-request-v1',
            'session_sha256': session['session_sha256'], 'generation': GEN,
            'limits': LIMITS, 'outputs': OUTPUTS}


def verify_snapshot(path, full):
    require(path.is_dir() and not path.is_symlink(), 'snapshot ausente o indirecto')
    require(not any(p.is_symlink() for p in path.rglob('*')), 'snapshot contiene enlaces simbólicos')
    config, gen = (read(path / f) for f in ('config.json', 'generation_config.json'))
    equal(config['max_position_embeddings'], GEN['context_tokens'], 'contexto')
    for key in ('pad_token_id', 'eos_token_id'):
        equal(gen[key], GEN[key], key)
    if full:
        equal(hash_tree_manifest(path), MODEL['artifact_manifest_sha256'], 'manifiesto del checkpoint')


def hashes(package):
    return {f'{key}_sha256': digest((package / f'{key}.json').read_bytes()) for key in ('request', 'plan')}


def pending(package):
    return dict(contract_version=VERSION+'-authorization-v1', session_id=SESSION, **hashes(package),
                status='PENDING_OPERATOR_AUTHORIZATION', approved=False, gpu_authorized=False,
                single_use=True, authorization_consumed=False, expires_at_utc=None)


def validate_authorization(package, authorization, now=None):
    expiry = authorization.get('expires_at_utc')
    require(isinstance(expiry, str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', expiry),
            'caducidad obligatoria UTC')
    end = datetime.fromisoformat(expiry.replace('Z', '+00:00'))
    require((now or datetime.now(timezone.utc)) < end, 'autorización caducada')
    equal(authorization, {**pending(package), 'status': 'OPERATOR_AUTHORIZED', 'approved': True,
                          'gpu_authorized': True, 'expires_at_utc': expiry}, 'autorización')


def plan_for(model, code, request_hash):
    return dict(contract_version=VERSION+'-plan-v1', session_id=SESSION, request_sha256=request_hash,
                model=MODEL, paths=dict(model=str(model), worker_model='/model', package='/pilot',
                                        output='/output', session='/pilot/session.json'),
                image=IMAGE, code_sha256=code, limits=LIMITS, resources=RESOURCES, outputs=OUTPUTS,
                stop_conditions=STOP)
