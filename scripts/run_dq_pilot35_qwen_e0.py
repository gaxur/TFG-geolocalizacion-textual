"""Prepara o ejecuta exactamente el segundo intento E0 solicitado por el operador."""
import argparse
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import time

from scripts import run_dq_pilot32_qwen_e0 as base
from scripts.dq_pilot32_e0_contract import canonical, digest, equal, hashes, read, require, write
from scripts import dq_pilot35_e0_recovery as contract
from scripts import dq_pilot37_memory_policy as memory
from scripts import dq_pilot37_e0_lifecycle as lifecycle_b

ROOT = base.ROOT
STATE = contract.STATE
WORKER = 'run_dq_pilot35_qwen_e0_worker.py'


def code_hashes():
    paths = [*ROOT.glob('scripts/*dq_pilot32*py'), *ROOT.glob('scripts/*dq_pilot35*py'),
             ROOT/'scripts/dq_pilot34_memory_telemetry.py', ROOT/'scripts/dq_pilot37_memory_policy.py',
             ROOT/'scripts/dq_pilot37_e0_lifecycle.py', *ROOT.glob('src/**/*.py')]
    return {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in sorted(paths)}


def private(path):
    require(not path.is_symlink(), 'ruta privada indirecta')
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(path.stat().st_uid == base.os.getuid() and path.stat().st_mode & 0o777 == 0o700, 'ruta privada insegura')


def previous_history():
    root = contract.PREVIOUS
    terminal = read(root/'terminal-commit.json')
    require(terminal['status'] == 'FAILED' and terminal['result_sha256'] is None, 'intento anterior no cerrado')
    info = base.info(contract.PREVIOUS_CONTAINER)
    cuda = base.command('nvidia-smi', '--query-compute-apps=pid', '--format=csv,noheader,nounits').decode().strip()
    require(not cuda, 'CUDA ajena o residual')
    history = dict(contract_version=contract.VERSION+'-previous-attempt-v1', session_id=contract.SESSION,
                   previous_output=str(root), status='FAILED', container_name=contract.PREVIOUS_CONTAINER,
                   container_id=base.command('docker', 'inspect', '--format', '{{.Id}}', contract.PREVIOUS_CONTAINER).decode().strip(),
                   container_state=info, cuda_compute_pids=[],
                   files_sha256={str(p.relative_to(root)): digest(p.read_bytes()) for p in sorted(root.rglob('*')) if p.is_file()})
    contract.validate_history(history)
    require(not (root/'worker-started.json').exists() and not (root/'qwen-e0.json').exists(), 'predecessor alcanzó modelo')
    return history


def preflight(samples, count=3):
    for i in range(count):
        if i:
            time.sleep(1)
        point = base.sample(phase='preflight', baseline=samples[0] if samples else None,
                            previous=samples[-1] if samples else None)
        samples.append(point)
        base.gate(point, samples[0])
    available = [point['available_kib'] for point in samples]
    require(max(available)-min(available) <= contract.RESOURCES['max_preflight_spread_kib'], 'memoria inestable')


def registry():
    return STATE/contract.SESSION/'attempt-2.prepared.json'


def registration(package):
    request = read(package/'request.json')
    return dict(contract_version=contract.VERSION+'-preparation-registry-v1',
                session_id=contract.SESSION, attempt_id=request['attempt_id'], attempt_number=2,
                host_package=str(package), **hashes(package),
                pending_authorization_sha256=digest((package/'authorization.pending.json').read_bytes()),
                status='PREPARED_NOT_CONSUMED', gpu_authorized=False)


def prepare(package):
    require(not (STATE/contract.SESSION/'attempt-2.prepared.json').exists(), 'segundo intento ya preparado')
    history = previous_history()
    session_raw = base.durable()
    legacy = read(base.OLD)
    base.adapt(legacy, json.loads(session_raw))  # Solo la sesión original es elegible.
    package.mkdir(mode=0o700)
    (package/'session.json').write_bytes(session_raw)
    write(package/'legacy-request.json', legacy)
    write(package/'previous-attempt.json', history)
    attempt = dict(contract_version=contract.VERSION+'-attempt-v1', attempt_id=contract.attempt_id(),
                   attempt_number=2, session_id=contract.SESSION, stage='QWEN_E0', description_sha256=contract.DESCRIPTION_HASH,
                   kind='MANUAL_OPERATOR_REQUESTED_SECOND_ATTEMPT', automatic_retry=False, gpu_authorized=False,
                   status='PREPARED_WAITING_OPERATOR_AUTHORIZATION', created_at_utc=datetime.now(timezone.utc).isoformat(),
                   previous_attempt_sha256=digest(canonical(history)))
    write(package/'attempt.json', attempt)
    write(package/'request.json', contract.request_for(legacy, read(package/'session.json'), attempt, history))
    write(package/'plan.json', contract.plan_for(package, base.MODEL_PATH, code_hashes(),
          hashes_request(package), attempt, history, STATE))
    contract.validate(package, base.MODEL_PATH)
    samples = []
    try:
        preflight(samples, count=10)
    finally:
        write(package.parent/'preparation-preflight.json', {'samples': samples, 'authorization_created': False})
    equal(base.durable().hex(), session_raw.hex(), 'sesión durable cambió')
    equal(previous_history(), history, 'predecessor cambió')
    write(package/'authorization.pending.json', contract.pending(package))
    private(STATE)
    private(STATE/contract.SESSION)
    write(registry(), registration(package))  # No es reserva de ejecución ni aprobación GPU.
    return attempt


def hashes_request(package):
    return digest((package/'request.json').read_bytes())


def validate_package(package):
    request = contract.validate(package, base.MODEL_PATH)
    equal(read(package/'plan.json')['code_sha256'], code_hashes(), 'código instrumentado')
    equal(read(package/'authorization.pending.json'), contract.pending(package), 'autorización pendiente')
    equal(read(registry()), registration(package), 'registro preparado')
    equal(base.durable().hex(), (package/'session.json').read_bytes().hex(), 'sesión durable')
    equal(previous_history(), read(package/'previous-attempt.json'), 'evidencia anterior')
    return request


def docker_create(name, inputs, output, *, memory_policy=memory.DEFAULT_POLICY):
    args = base.docker_create(name, inputs, output)
    args[-1] = 'scripts.run_dq_pilot35_qwen_e0_worker'
    mounts = []
    for filename in ('dq_pilot35_e0_recovery.py', WORKER):
        mounts.extend(['--mount', f'type=bind,src={ROOT/"scripts"/filename},dst=/code/scripts/{filename},readonly'])
    if memory_policy == 'B':
        filename = 'dq_pilot37_memory_policy.py'
        mounts.extend(['--mount',f'type=bind,src={ROOT/"scripts"/filename},dst=/code/scripts/{filename},readonly'])
    index = args.index('--workdir=/code')
    args[index:index] = mounts
    return args


def once(package, approval, *, memory_policy=memory.DEFAULT_POLICY):
    memory.authorize_selection(read(package/'plan.json'), memory_policy)
    request = validate_package(package)
    contract.validate_authorization(package, read(approval))
    plan = read(package/'plan.json')
    equal(plan['paths']['state_root'], str(STATE), 'ruta de estado autorizado')
    output = STATE/contract.SESSION/'attempts'/request['attempt_id']
    require(not output.exists(), 'intento reservado o consumido; retry prohibido')
    equal(base.command('docker', 'image', 'inspect', contract.IMAGE, '--format', '{{.Id}} {{.Architecture}}').decode().strip(),
          contract.IMAGE+' arm64', 'imagen runtime')
    samples = []
    preflight(samples)
    contract.validate_authorization(package, read(approval))
    equal(base.durable().hex(), (package/'session.json').read_bytes().hex(), 'sesión durable')
    private(output.parent)
    output.mkdir(mode=0o700)  # Reserva exclusiva de ESTE intento; la reserva anterior no se toca.
    inputs = output/'bound-inputs'
    inputs.mkdir(mode=0o700)
    for filename in ('session.json', 'legacy-request.json', 'attempt.json', 'previous-attempt.json',
                     'request.json', 'plan.json', 'authorization.pending.json'):
        (inputs/filename).write_bytes((package/filename).read_bytes())
    (inputs/'authorization.approved.json').write_bytes(approval.read_bytes())
    contract.validate_authorization(inputs, read(inputs/'authorization.approved.json'))
    write(inputs/'claim.json', dict(session_id=contract.SESSION, attempt_id=request['attempt_id'], attempt_number=2,
          **hashes(inputs), authorization_sha256=digest((inputs/'authorization.approved.json').read_bytes())))
    name = 'dq-pilot35-qwen-e0-' + request['attempt_id'].removeprefix('qwen-e0-attempt-2-')
    failure, created, release, during = None, None, {'verified': False}, []
    policy = None
    try:
        command = docker_create(name, inputs, output) if memory_policy == 'A' else docker_create(name, inputs, output, memory_policy='B')
        created = base.command(*command, timeout=15).decode().strip()
        require(len(created) == 64 and all(c in '0123456789abcdef' for c in created), 'ID Docker inválido')
        if memory_policy == 'A':
            base.start_and_watch(created, samples[0], during)
        else:
            policy = memory.PolicyB(samples[0], start_ns=time.monotonic_ns(), container_id=created)
            lifecycle_b.start_with_policy(created, samples[0], during, policy)
    except BaseException as error:
        failure = type(error).__name__+': '+str(error)
    finally:
        try:
            require(created is not None, 'contenedor no confirmado')
            if memory_policy == 'A':
                release = base.finish(created, samples[0], output, failure, during[-1] if during else None)
            else:
                # También detener/persistir si no llegó a construirse el estado B.
                release = lifecycle_b.finish(created, samples[0], output, failure, policy, during[-1] if during else None)
        except BaseException as error:
            failure = (failure or '')+' | postflight: '+str(error)
            if (output/'postflight.json').is_file():
                release = read(output/'postflight.json')
            release['verified'] = False
        write(output/'release.json', release)
        telemetry = dict(instrumentation_version='dq-pilot34-v1',
              session_id=contract.SESSION, attempt_id=request['attempt_id'], attempt_number=2,
              preflight=samples, during=during, postflight=release,
              worker=read(output/'worker-telemetry.json') if (output/'worker-telemetry.json').exists() else None)
        if memory_policy == 'B':
            telemetry['memory_policy'] = policy.report() if policy else None
        write(output/'runtime-telemetry.json',telemetry)
        if not failure:
            try:
                equal(read(output/'attempt-result-binding.json'), dict(contract_version=contract.VERSION+'-result-binding-v1',
                      session_id=contract.SESSION, attempt_id=request['attempt_id'], attempt_number=2,
                      **hashes(inputs), result_sha256=digest((output/'qwen-e0.json').read_bytes())), 'resultado del intento')
            except Exception as error:
                failure = str(error)
        write(output/'terminal-commit.json', dict(session_id=contract.SESSION, attempt_id=request['attempt_id'],
              attempt_number=2, kind='MANUAL_SECOND_ATTEMPT', **hashes(inputs),
              status='FAILED' if failure else release.get('status','COMPLETED'), failure=failure,
              result_sha256=None if failure else digest((output/'qwen-e0.json').read_bytes())))
    require(failure is None, failure)


def execute(package, approval, *, memory_policy=memory.DEFAULT_POLICY):
    private(STATE)
    # Comparte la exclusión del lanzador previo, no una segunda exclusión GPU paralela.
    require(not base.STATE.is_symlink() and base.STATE.stat().st_uid == base.os.getuid()
            and base.STATE.stat().st_mode & 0o777 == 0o700, 'directorio del lock compartido inseguro')
    with (base.STATE/'execution.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if memory_policy == 'A':
            once(package, approval)
        else:
            once(package, approval, memory_policy=memory_policy)


def main():
    base.os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'validate', 'execute'))
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--approval', type=Path)
    parser.add_argument('--memory-policy', choices=('A','B'), default=memory.DEFAULT_POLICY)
    args = parser.parse_args()
    package = args.package.resolve()
    if args.action == 'prepare':
        require(args.memory_policy == 'A', 'preparación B no habilitada en este incremento')
        prepare(package)
    elif args.action == 'validate':
        memory.authorize_selection(read(package/'plan.json'), args.memory_policy)
        validate_package(package)
    else:
        require(args.approval is not None, 'aprobación explícita requerida')
        execute(package, args.approval, memory_policy=args.memory_policy)


if __name__ == '__main__':
    main()
