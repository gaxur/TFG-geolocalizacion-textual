"""Preparación CPU, ejecución futura autorizada y entrega durable del único Qwen E0."""
import argparse
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import time
from uuid import uuid4

from backend.atlas_api.dq_iterative_sessions import IterativeDialogueSessionService
from research.dq_pilot_supervised_v1 import REGISTRATION, from_qwen_postflight, operation, project_qwen, validate_terminal
from scripts import dq_pilot37_e0_lifecycle as lifecycle, dq_pilot37_memory_policy as memory
from scripts import dq_pilot47_e0_contract as contract, run_dq_pilot32_qwen_e0 as base
from scripts.dq_pilot32_e0_contract import IMAGE, canonical, digest, equal, read, require, write
from scripts.dq_pilot34_memory_telemetry import DeadlineExpired, collect, complete
from scripts.run_dq_pilot35_qwen_e0 import preflight, private

ROOT = base.ROOT
CONFIG = 'config/madrid_f46_retriever.json'
GALLERY_HASHES = {
    'catalog_manifest': 'ad35d5cb3b602a9ce313e06e10f913f169430d62a948c0f5e77b396bc810f2aa',
    'visual_bundle': 'a31724ab8a5f8f9beb30f81fe50a36489214f898ec25ac8ad93f839871b90996',
    'embedding_bundle': '836fe1b23ce3a4809114a885b2e6e89cd58918af5012c23e47cde1afd6587a35',
}
CT2L_GATE = {'scope': 'future_supervised_publication_only', 'authorization_in_this_package': False,
             'independent_operator_authorization_required': True, 'release_evidence_required': True}


def code_hashes():
    names = {*contract.WORKER_FILES, CONFIG, 'scripts/run_dq_pilot47_qwen_e0.py', 'scripts/run_dq_pilot32_qwen_e0.py',
             'scripts/run_dq_pilot35_qwen_e0.py', 'scripts/dq_pilot35_e0_recovery.py',
             'scripts/dq_pilot37_e0_lifecycle.py', 'scripts/dq_pilot34_memory_telemetry.py'}
    for folder in ('src', 'backend', 'research'):
        names.update(str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob('*.py'))
    return {name: contract.sha(ROOT/name) for name in sorted(names)}


def gallery_binding(assets_root):
    config = read(ROOT/CONFIG)['galleries']['madrid-50m']
    paths = {key: assets_root/config[key] for key in GALLERY_HASHES}
    for key in ('embedding_bundle', 'visual_bundle'):
        paths[key] /= 'manifest.json'
    for key, path in paths.items():
        equal(contract.sha(path), GALLERY_HASHES[key], key)
    ids = sorted(row['candidate_id'] for row in read(paths['catalog_manifest'])['candidates'])
    require(len(ids) == len(set(ids)) == 253, 'catálogo independiente de 253 candidatos')
    return dict(catalog_id='madrid-50m', candidate_set_sha256=digest(canonical(ids)), manifests_sha256=GALLERY_HASHES,
                visual_dataset_id=read(paths['visual_bundle'])['visual_dataset_id'],
                embedding_dataset_id=read(paths['embedding_bundle'])['embedding_dataset_id'],
                runtime_config_sha256=contract.sha(ROOT/CONFIG), publication_gate=CT2L_GATE)


def session_service(package):
    return IterativeDialogueSessionService(session_root=package.parent/'sessions', enabled=True,
        supervised_inbox=package.parent/'inbox')


def registration_for(package, request, gallery):
    return dict(contract_version=REGISTRATION, session_id=request['session_id'], session_sha256=request['session_sha256'],
        description_sha256=request['description_sha256'], operation_id=request['attempt_id'], mode='real',
        qwen=dict(configuration_sha256=contract.sha(package/'plan.json'), policy_sha256=contract.POLICY_HASH),
        crosstext2loc=dict(configuration_sha256=gallery['runtime_config_sha256'], policy_sha256=digest(canonical(CT2L_GATE))),
        **{key: gallery[key] for key in ('candidate_set_sha256', 'visual_dataset_id', 'embedding_dataset_id')})


def operation_for(registration):
    return operation(registration, dict(original_description=contract.DESCRIPTION, accumulated_description=contract.DESCRIPTION,
                     turns=[], round_index=0), 'qwen', registration['operation_id'])


def validate(package, *, verify_weights=False, waiting=True):
    paths = (package, package.parent, package.parent/'sessions')
    require(all(p.is_dir() and not p.is_symlink() and p.stat().st_uid == os.getuid()
                and p.stat().st_mode & 0o777 == 0o700 for p in paths), 'rutas privadas inseguras')
    plan = read(package/'plan.json')
    equal(plan['code_sha256'], code_hashes(), 'fuentes congeladas del host')
    request = contract.validate(package, Path(plan['model_path']), ROOT, verify_weights=verify_weights)
    registration = registration_for(package, request, read(package/'gallery-binding.json'))
    equal(read(package/'registration.json'), registration, 'registro FastAPI')
    equal(read(package/'operation.json'), operation_for(registration), 'operación FastAPI')
    if waiting:
        service = session_service(package)
        equal(service._metadata(request['session_id']).read_bytes().hex(), (package/'session.json').read_bytes().hex(), 'sesión durable sin cambios')
        equal(service.public(service.load(request['session_id']))['status'], 'waiting_authorization', 'FastAPI espera autorización')
    return request


def prepare(root, model, assets_root):
    gallery = gallery_binding(assets_root)  # Solo metadatos de catálogo; no carga CT2L.
    root.mkdir(mode=0o700)  # Nunca sobrescribir ni reutilizar un paquete.
    package = root/'package'
    for path in (package, root/'sessions'):
        path.mkdir(mode=0o700)
    service = session_service(package)
    operation_id = str(uuid4())
    session, created = service.prepare_waiting_authorization(contract.DESCRIPTION, operation_id, operation_id)
    require(created, 'se requiere una sesión nueva')
    write(package/'session.json', session)
    request = contract.request_for(session, operation_id)
    write(package/'request.json', request)
    write(package/'gallery-binding.json', gallery)
    write(package/'plan.json', contract.plan_for(package, model, request, code_hashes(), contract.sha(package/'gallery-binding.json')))
    registration = registration_for(package, request, gallery)
    write(package/'registration.json', registration)
    write(package/'operation.json', operation_for(registration))
    write(package/'authorization.pending.json', contract.pending(package))
    validate(package)
    return package


def image_check():
    equal(base.command('docker', 'image', 'inspect', IMAGE, '--format', '{{.Id}} {{.Architecture}}').decode().strip(),
          IMAGE+' arm64', 'imagen local exacta')


def docker_create(name, package, output, model, *, cpu):
    args = base.docker_create(name, package, output)
    args[args.index(f'type=bind,src={base.MODEL_PATH},dst=/model,readonly')] = f'type=bind,src={model},dst=/model,readonly'
    args[-1] = contract.WORKER
    ptr = args.index('--workdir=/code')
    mounted = set(contract.WORKER_FILES[:2])
    args[ptr:ptr] = [arg for file in contract.WORKER_FILES if file not in mounted
                    for arg in ('--mount', f'type=bind,src={ROOT/file},dst=/code/{file},readonly')]
    if cpu:
        ptr = args.index('--gpus')
        args[ptr:ptr+2] = ['--runtime=runc', '-e', 'NVIDIA_VISIBLE_DEVICES=void', '-e', 'CUDA_VISIBLE_DEVICES=']
        args.append('--validate-only')
    return args


def container_id(payload):
    ident = payload.decode().strip()
    require(len(ident) == 64 and all(c in '0123456789abcdef' for c in ident), 'ID Docker inválido')
    return ident


def cpu_tokenizer(package, model):
    output = package.parent/'cpu-validation'
    output.mkdir(mode=0o700)
    ident = container_id(base.command(*docker_create(f'dq-pilot47-cpu-{uuid4()}', package, output, model, cpu=True), timeout=15))
    config = json.loads(base.command('docker', 'inspect', '--format', '{{json .HostConfig}}', ident))
    require(config['Runtime'] == 'runc' and config['NetworkMode'] == 'none' and config['ReadonlyRootfs'] is True
            and not any(config.get(key) for key in ('DeviceRequests', 'Devices', 'Privileged')), 'contenedor CPU no aislado')
    report = json.loads(base.command('docker', 'start', '-a', ident, timeout=90))
    state = base.info(ident)
    require(state['Running'] is False and state['Pid'] == 0 and state['ExitCode'] == 0, 'CPU no terminó correctamente')
    return dict(container_id=ident, state=state, report=report, runtime=config['Runtime'], device_requests=[])


def passive_inventory():
    previous = collect(phase='preparation_cpu_passive')
    time.sleep(1)
    current = complete(collect(phase='preparation_cpu_passive'), baseline=previous, previous=previous)
    containers = base.command('docker', 'ps', '--format', '{{.ID}} {{.Names}}').decode().splitlines()
    processes = base.command('ps', '-eo', 'pid,ppid,comm,rss', '--sort=-rss').decode().splitlines()[:11]
    return dict(samples=[previous, current], containers=containers, processes_by_rss=processes, cuda_status='deferred', ollama_status='deferred',
                workers_cgroup_status='no_live_worker', live_preflight_pass=False, live_preflight_required=True)


def verify_cpu(package):
    before = passive_inventory()
    request = validate(package, verify_weights=True)  # Solo lee archivos para SHA; no deserializa pesos.
    image_check()
    checks = cpu_tokenizer(package, Path(read(package/'plan.json')['model_path']))
    report = checks['report']
    require((report['session_id'], report['operation_id'], report['input_tokens'], report['prompt_sha256']) ==
            (request['session_id'], request['attempt_id'], 203, contract.PROMPT_HASH) and report['accepted'] is True
            and report['model_loaded'] is False and report['gpu_used'] is False
            and report['template_no_thinking_verified'] is True, 'tokenizer DQ38')
    result = dict(status='CPU_VERIFIED_ONLY', package_sha256=contract.pending(package)['package_sha256'], tokenizer=checks,
                  snapshot_manifest_sha256=request['model']['artifact_manifest_sha256'], image=IMAGE,
                  before=before, after=passive_inventory(), gpu_authorized=False, ct2l_authorized=False)
    write(package.parent/'cpu-verification.json', result)
    return result


@contextmanager
def exclusive_gpu():
    require(base.STATE.is_dir() and not base.STATE.is_symlink() and base.STATE.stat().st_uid == os.getuid()
            and base.STATE.stat().st_mode & 0o777 == 0o700, 'lock histórico inseguro')
    fd = os.open(base.STATE/'execution.lock', os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'ab') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def publish_terminal(package, output, service):
    terminal_path = output/'supervised-terminal.json'
    terminal = read(terminal_path)
    inputs = output/'bound-inputs'
    equal(read(inputs/'claim.json'), contract.claim(inputs, inputs/'authorization.approved.json'), 'reserva de la entrega')
    equal(terminal['operation_sha256'], contract.pending(package)['operation_sha256'], 'operación de la entrega')
    equal(terminal['evidence']['supervisor_commit_sha256'], digest(canonical(read(output/'terminal-commit.json'))), 'custodia de la entrega')
    directory = package.parent/'inbox/terminals'
    private(directory)
    destination = directory/f"{terminal['operation_id']}.json"
    if destination.exists():
        equal(contract.sha(destination), contract.sha(terminal_path), 'terminal publicado')
    else:
        write(destination, terminal)
    meta, applied = service.supervisor.consume(terminal['session_id'], terminal['operation_id'])
    return dict(applied=applied, session=service.public(meta))


def seal_terminal(package, output, expected, postflight, error):
    worker = output/'worker'
    try:
        worker_release = read(worker/'worker-release.json') if (worker/'worker-release.json').is_file() else None
    except (ValueError, OSError) as exc:
        worker_release, error = None, error or exc
    output_bytes = None
    if error is None:
        try:
            output_bytes = (worker/'qwen-e0.json').read_bytes()
            equal(read(worker/'attempt-result-binding.json'), dict(session_id=expected['session_id'], operation_id=expected['operation_id'],
                operation_sha256=digest(canonical(expected)), result_sha256=digest(output_bytes)), 'custodia del worker')
            state = dict(round_index=0, original_description=contract.DESCRIPTION, accumulated_description=contract.DESCRIPTION, turns=[])
            project_qwen(expected, state, json.loads(output_bytes))
        except Exception as exc:
            error, output_bytes = exc, None
    commit = dict(session_id=expected['session_id'], attempt_id=expected['operation_id'], plan_sha256=contract.sha(package/'plan.json'),
        operation_sha256=digest(canonical(expected)), postflight_sha256=digest(canonical(postflight)),
        worker_release_sha256=digest(canonical(worker_release)) if worker_release is not None else None,
        status=postflight['status'] if error is None else 'FAILED', failure=None if error is None else str(error),
        result_sha256=digest(output_bytes) if output_bytes is not None else None)
    status = ('STOPPED_MEMORY' if isinstance(error, memory.PolicyStop) else 'TIMED_OUT'
              if isinstance(error, DeadlineExpired) or (postflight.get('state') or {}).get('ExitCode') == 124 else 'FAILED')
    if error is None:
        try:
            terminal = from_qwen_postflight(expected, commit=commit, postflight=postflight, worker_release=worker_release,
                                            output_bytes=output_bytes)
            validate_terminal(expected, terminal)
        except ValueError as exc:
            return seal_terminal(package, output, expected, postflight, exc)
    else:
        terminal = from_qwen_postflight(expected, commit=commit, postflight=postflight, worker_release=worker_release,
                                        failure_status=status)
    write(output/'terminal-commit.json', commit)
    write(output/'supervised-terminal.json', terminal)
    return terminal


E0_BLOCK_REASON = 'DQ47 archivado: E0 bloqueada tras DQ48/DQ50; no admite nuevos lanzamientos'


def execute(package, approval, selection):
    # Se conserva la secuencia DQ48 como referencia, no como lanzador operativo.
    raise ValueError(E0_BLOCK_REASON)
    require(selection == 'B', 'selección B explícita obligatoria')
    contract.validate_approval(package, read(approval))  # No tocar hardware antes de una segunda aprobación.
    report = package.parent/'cpu-verification.json'
    equal(contract.sha(report), read(approval)['cpu_verification_sha256'], 'evidencia CPU aprobada')
    equal(read(report)['package_sha256'], contract.pending(package)['package_sha256'], 'evidencia CPU del paquete')
    require(read(report)['status'] == 'CPU_VERIFIED_ONLY', 'falta verificación CPU')
    with exclusive_gpu():
        output = package.parent/'execution'
        require(not output.exists(), 'operación ya reservada; no reintentar')
        request = validate(package, verify_weights=True)
        image_check()
        approved = read(approval)
        contract.validate_approval(package, approved)
        equal(contract.sha(report), approved['cpu_verification_sha256'], 'evidencia CPU aprobada')
        output.mkdir(mode=0o700)
        inputs = output/'bound-inputs'
        worker = output/'worker'
        inputs.mkdir(mode=0o700)
        worker.mkdir(mode=0o700)
        for file in (*contract.FILES, 'authorization.pending.json'):
            write(inputs/file, read(package/file))
        write(inputs/'authorization.approved.json', approved)
        contract.validate_approval(inputs, approved)
        write(inputs/'claim.json', contract.claim(inputs, inputs/'authorization.approved.json'))
        service = session_service(package)
        sid, op = request['session_id'], request['attempt_id']
        registrations = package.parent/'inbox/registrations'
        private(registrations)
        write(registrations/f'{sid}.json', read(inputs/'registration.json'))
        service.supervisor.register_e0(sid)
        expected = service.supervisor.expected(sid)
        equal(expected, read(inputs/'operation.json'), 'operación vigente')
        samples, during, ident, policy, error = [], [], None, None, None
        try:
            preflight(samples)  # Preflight histórico incluidas consultas CUDA/Ollama, exclusivamente tras aprobación.
            contract.validate_approval(inputs, approved)
            ident = container_id(base.command(*docker_create(f'dq-pilot47-qwen-e0-{op}', inputs, worker,
                                       Path(read(inputs/'plan.json')['model_path']), cpu=False), timeout=15))
            policy = memory.PolicyB(samples[0], start_ns=time.monotonic_ns(), container_id=ident)
            lifecycle.start_with_policy(ident, samples[0], during, policy)
        except BaseException as exc:
            error = exc
        finally:
            try:
                if ident is not None:
                    lifecycle.finish(ident, samples[0], worker, str(error) if error else None, policy, during[-1] if during else None)
            except BaseException as exc:
                error = error or exc
            postflight_path = worker/'postflight.json'
            if not postflight_path.is_file():
                write(postflight_path, dict(contract_version='dq-pilot37-postflight-b-v1', memory_policy_version=memory.VERSION,
                    container_id=ident, verified=False, status='FAILED', errors=[str(error or 'sin postflight')]))
                error = error or ValueError('sin postflight')
            postflight = read(postflight_path)
            write(output/'postflight.json', postflight)
            write(output/'runtime-telemetry.json', dict(preflight=samples, during=during, postflight=postflight))
            terminal = seal_terminal(inputs, output, expected, postflight, error)
        result = publish_terminal(package, output, service)
        print(json.dumps(result, ensure_ascii=False))
        require(terminal['status'] == 'SUCCEEDED', f"E0 terminó: {terminal['status']}")


def main():
    from research.dq_supervised_qwen_cpu import cli as cpu_cli, cli_parser as cpu_parser

    os.umask(0o077)
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest='action', required=True)
    cmd = sub.add_parser('prepare')
    cmd.add_argument('--root', type=Path, required=True)
    cmd.add_argument('--model', type=Path, required=True)
    cmd.add_argument('--assets-root', type=Path, required=True)
    for action in ('verify-cpu', 'execute', 'deliver'):
        cmd = sub.add_parser(action)
        cmd.add_argument('--package', type=Path, required=True)
        if action == 'execute':
            cmd.add_argument('--approval', type=Path, required=True)
            cmd.add_argument('--memory-policy', default=memory.DEFAULT_POLICY, choices=('A', 'B'))
    cpu_parser(sub.add_parser('qwen_cpu'))
    args = parser.parse_args()
    if args.action == 'prepare':
        print(prepare(args.root.absolute(), args.model.resolve(strict=True), args.assets_root.resolve(strict=True)))
    elif args.action == 'verify-cpu':
        print(json.dumps(verify_cpu(args.package.absolute())['tokenizer'], ensure_ascii=False))
    elif args.action == 'execute':
        parser.error(E0_BLOCK_REASON)
    elif args.action == 'qwen_cpu':
        cpu_cli(args)
    else:
        package = args.package.absolute()
        validate(package, waiting=False)
        print(json.dumps(publish_terminal(package, package.parent/'execution', session_service(package)), ensure_ascii=False))


if __name__ == '__main__':
    main()
