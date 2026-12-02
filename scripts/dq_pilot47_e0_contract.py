"""Identidad y custodia del paquete E0. Importable sin modelos ni FastAPI."""
from datetime import datetime, timezone
from pathlib import Path
import re
from uuid import UUID

from scripts import dq_pilot37_memory_policy as memory
from scripts.dq_pilot32_e0_contract import (
    DESCRIPTION_HASH, GEN, IMAGE, LIMITS, MODEL, RESOURCES, canonical, digest, equal,
    hashes, read, require, verify_snapshot, SESSION as OLD_SESSION,
)
from src.tfg_phase0.dialogue_freetext_v1 import build_freetext_prompt, render_literal_transcript

VERSION = 'dq-pilot47-qwen-e0-v1'
DESCRIPTION = 'Estoy en una plaza amplia rodeado de edificios'
POLICY_HASH = 'df616dc79d3ddc2e77678d895902518cd0a3dfb68341739e4ef741624463b145'
LIFECYCLE_HASH = '28b32e2b98af0d8abf1a283521d1fa7342fedba4f216463491484603906e3fe5'
GENERATOR_HASH = 'f095e317e418b88475168ac5752a5957be5a20819c475f5d8ef7bd14fc385b06'
PROMPT_HASH = 'b69b0bf40244c69a968df5078b0ce1497ad192cb5f920bea9dc27fc19d0a4583'
TRANSCRIPT_HASH = '92c1b38c346824d70f14a4b2ea032980d684be5a6d3e93830833a9ea9513c9b2'
WORKER = 'scripts.run_dq_pilot47_qwen_e0_worker'
WORKER_FILES = (
    'scripts/dq_pilot32_e0_contract.py', 'scripts/run_dq_pilot32_qwen_e0_worker.py',
    'scripts/dq_pilot37_memory_policy.py', 'scripts/dq_pilot47_e0_contract.py',
    'scripts/run_dq_pilot47_qwen_e0_worker.py',
)
FILES = ('session.json', 'request.json', 'plan.json', 'gallery-binding.json',
         'registration.json', 'operation.json')


def uuid4_string(value):
    return isinstance(value, str) and str(UUID(value)) == value and UUID(value).version == 4


def sha(path):
    return digest(path.read_bytes())


def request_for(session, operation_id):
    sid = session['session_id']
    require(sid.startswith('dq-iterative-') and uuid4_string(sid.removeprefix('dq-iterative-'))
            and sid != OLD_SESSION and uuid4_string(operation_id), 'identidad nueva obligatoria')
    equal(session['session_sha256'], digest(canonical({k: v for k, v in session.items() if k != 'session_sha256'})), 'integridad sesión')
    require(session['description_es'] == DESCRIPTION and session['description_sha256'] == DESCRIPTION_HASH
            and session['status'] == 'waiting_authorization' and session['current_stage'] == 'QWEN_E0'
            and session['controller_root'] is None and 'supervised' not in session
            and all(session[k] is False for k in ('gpu_used', 'search_executed', 'rankings_available')), 'sesión no elegible')
    transcript = render_literal_transcript(DESCRIPTION, [])
    prompt = build_freetext_prompt(transcript)
    equal([digest(transcript.encode()), digest(prompt.encode())], [TRANSCRIPT_HASH, PROMPT_HASH], 'prompt/transcript históricos')
    return dict(contract_version=VERSION+'-request', session_id=sid, attempt_id=operation_id, stage='E0',
                session_sha256=session['session_sha256'], description_sha256=DESCRIPTION_HASH,
                transcript=transcript, transcript_sha256=TRANSCRIPT_HASH, prompt=prompt, prompt_sha256=PROMPT_HASH,
                prompt_version=MODEL['prompt_version'], model=MODEL, generation=GEN, limits=LIMITS)


def plan_for(package, model, request, code, gallery_sha):
    return dict(contract_version=VERSION+'-plan', package_id=package.parent.name, package=str(package), model_path=str(model),
                session_id=request['session_id'], operation_id=request['attempt_id'], stage='E0',
                request_sha256=digest(canonical(request)+b'\n'), model=MODEL, image=IMAGE, memory_policy=memory.binding(),
                limits=LIMITS, resources=RESOURCES, generation=GEN, code_sha256=code, gallery_binding_sha256=gallery_sha,
                worker=WORKER, generator='scripts.run_dq_pilot32_qwen_e0_worker.generate',
                loader=dict(torch_dtype='auto', device_map='cuda', local_files_only=True, trust_remote_code=False,
                            HF_DEACTIVATE_ASYNC_LOAD='prohibited'),
                ct2l_authorized=False, dialoguevpr_authorized=False)


def pending(package):
    plan = read(package/'plan.json')
    files = {name: sha(package/name) for name in FILES}
    return dict(contract_version=VERSION+'-authorization', package_id=plan['package_id'], session_id=plan['session_id'],
                operation_id=plan['operation_id'], files_sha256=files, package_sha256=digest(canonical(files)),
                **hashes(package), input_sha256=read(package/'operation.json')['input_sha256'],
                operation_sha256=digest(canonical(read(package/'operation.json'))), policy_sha256=POLICY_HASH,
                approved=False, gpu_authorized=False, ct2l_authorized=False, dialoguevpr_authorized=False,
                single_use=True, expires_at_utc=None)


def validate_approval(package, approved, *, now=None):
    expiry = approved.get('expires_at_utc')
    require(isinstance(expiry, str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', expiry), 'caducidad UTC obligatoria')
    require((now or datetime.now(timezone.utc)) < datetime.fromisoformat(expiry.replace('Z', '+00:00')), 'autorización caducada')
    evidence = approved.get('cpu_verification_sha256')
    require(isinstance(evidence, str) and re.fullmatch(r'[0-9a-f]{64}', evidence), 'hash de verificación CPU obligatorio')
    equal(approved, {**pending(package), 'approved': True, 'gpu_authorized': True, 'expires_at_utc': expiry,
                     'cpu_verification_sha256': evidence, 'pending_sha256': sha(package/'authorization.pending.json')}, 'aprobación E0 exacta')


def claim(package, approval):
    return dict(package_sha256=pending(package)['package_sha256'], operation_sha256=pending(package)['operation_sha256'],
                approval_sha256=sha(approval))


def validate(package, model, code_root, *, runtime=False, execute=False, verify_weights=False):
    require(not package.is_symlink() and all((package/name).is_file() and not (package/name).is_symlink()
            for name in (*FILES, 'authorization.pending.json')), 'archivos exclusivos del paquete ausentes o indirectos')
    request, plan = read(package/'request.json'), read(package/'plan.json')
    equal(request, request_for(read(package/'session.json'), request['attempt_id']), 'solicitud del worker')
    code = plan['code_sha256']
    for name in (*WORKER_FILES, *sorted(k for k in code if k.startswith('src/'))):
        equal(code[name], sha(code_root/name), 'código '+name)
    equal(code[WORKER_FILES[1]], GENERATOR_HASH, 'generador DQ38')
    equal(code['scripts/dq_pilot37_e0_lifecycle.py'], LIFECYCLE_HASH, 'ciclo DQ37')
    equal(memory.binding()['module_sha256'], POLICY_HASH, 'B intacta')
    equal(plan, plan_for(Path(plan['package']), Path(plan['model_path']), request, code, sha(package/'gallery-binding.json')), 'plan E0')
    memory.authorize_selection(plan, 'B')
    equal(read(package/'authorization.pending.json'), pending(package), 'autorización pendiente exacta')
    if runtime:
        require((package, model) == (Path('/pilot'), Path('/model')), 'layout del worker')
    else:
        require((str(package), str(model)) == (plan['package'], plan['model_path']), 'layout del host')
    if execute:
        require(runtime, 'ejecución solo aislada')
        approval = package/'authorization.approved.json'
        validate_approval(package, read(approval))
        equal(read(package/'claim.json'), claim(package, approval), 'reserva exacta')
    verify_snapshot(model, full=verify_weights)
    return request
