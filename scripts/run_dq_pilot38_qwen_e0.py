"""Preparación/ejecución manual del intento 3: exclusivamente E0 y política B vinculada."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import time

from scripts import run_dq_pilot32_qwen_e0 as base
from scripts import run_dq_pilot35_qwen_e0 as recovery
from scripts import dq_pilot37_memory_policy as memory
from scripts import dq_pilot37_e0_lifecycle as lifecycle
from scripts import dq_pilot38_e0_attempt3 as contract
from scripts.dq_pilot32_e0_contract import canonical, digest, equal, hashes, read, require, write

ROOT, STATE = base.ROOT, contract.STATE
private, preflight = recovery.private, recovery.preflight
FILES = ('session.json', 'legacy-request.json', 'attempt.json', 'previous-attempts.json',
         'request.json', 'plan.json', 'authorization.pending.json')


def previous_history():
    cuda = base.command('nvidia-smi', '--query-compute-apps=pid', '--format=csv,noheader,nounits').decode().strip()
    require(not cuda, 'CUDA ajena o residual')
    entries = []
    for number, (root, name, ident, expected) in enumerate(contract.PREDECESSORS, 1):
        terminal = read(root/'terminal-commit.json')
        require(terminal['status'] == 'FAILED' and terminal['result_sha256'] is None, 'predecessor no cerrado')
        require((root/'bound-inputs/claim.json').is_file() and not (root/'qwen-e0.json').exists(), 'reserva o resultado predecessor')
        approval = read(root/'bound-inputs/authorization.approved.json')
        require(datetime.now(timezone.utc) > datetime.fromisoformat(approval['expires_at_utc'].replace('Z', '+00:00')),
                'autorización predecessor aún no caducada')
        entry = dict(attempt_number=number, previous_output=str(root), container_name=name,
            container_id=base.command('docker', 'inspect', '--format', '{{.Id}}', name).decode().strip(),
            container_state=base.info(name), status='FAILED', cuda_compute_pids=[], authorization_reusable=False,
            execution_reserved=True,
            files_sha256={str(p.relative_to(root)): digest(p.read_bytes()) for p in sorted(root.rglob('*')) if p.is_file()})
        entries.append(entry)
    history = dict(contract_version=contract.VERSION+'-previous-attempts-v1', session_id=contract.SESSION, attempts=entries)
    contract.validate_history(history)
    return history


def registry():
    return STATE/contract.SESSION/'attempt-3.prepared.json'


def registration(package):
    request = read(package/'request.json')
    return dict(contract_version=contract.VERSION+'-preparation-registry-v1', session_id=contract.SESSION,
        attempt_id=request['attempt_id'], attempt_number=3, host_package=str(package), **hashes(package),
        pending_authorization_sha256=digest((package/'authorization.pending.json').read_bytes()),
        memory_policy=memory.binding(), status='PREPARED_NOT_CONSUMED', gpu_authorized=False)


@contextmanager
def exclusive():
    private(STATE)
    require(not base.STATE.is_symlink() and base.STATE.stat().st_uid == base.os.getuid()
            and base.STATE.stat().st_mode & 0o777 == 0o700, 'directorio lock compartido inseguro')
    with (base.STATE/'execution.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def prepare(package, *, memory_policy=memory.DEFAULT_POLICY):
    require(memory_policy == 'B', 'intento 3 exige selección B explícita; A permanece por defecto')
    with exclusive():
        require(not registry().exists(), 'tercer intento ya preparado')
        history, session_raw = previous_history(), base.durable()
        legacy = read(base.OLD)
        base.adapt(legacy, json.loads(session_raw))
        equal(base.command('docker', 'image', 'inspect', contract.IMAGE, '--format', '{{.Id}} {{.Architecture}}').decode().strip(),
              contract.IMAGE+' arm64', 'imagen runtime')
        samples, failure = [], None
        try:
            preflight(samples, count=10)
        except BaseException as error:
            failure = type(error).__name__+': '+str(error)
            raise
        finally:
            write(package.parent/'preparation-preflight.json', dict(samples=samples, failure=failure,
                  authorization_created=False, gpu_executed=False))
        package.mkdir(mode=0o700)
        (package/'session.json').write_bytes(session_raw)
        write(package/'legacy-request.json', legacy)
        write(package/'previous-attempts.json', history)
        attempt = dict(contract_version=contract.VERSION+'-attempt-v1', attempt_id=contract.attempt_id(),
            attempt_number=3, session_id=contract.SESSION, stage='QWEN_E0', description_sha256=contract.DESCRIPTION_HASH,
            kind='MANUAL_OPERATOR_REQUESTED_THIRD_ATTEMPT', automatic_retry=False, gpu_authorized=False,
            status='PREPARED_WAITING_OPERATOR_AUTHORIZATION', created_at_utc=datetime.now(timezone.utc).isoformat(),
            previous_attempts_sha256=digest(canonical(history)), memory_policy=memory.binding())
        code = contract.code_hashes(ROOT)
        write(package/'attempt.json', attempt)
        write(package/'request.json', contract.request_for(legacy, read(package/'session.json'), attempt, history, code))
        write(package/'plan.json', contract.plan_for(package, base.MODEL_PATH, code,
              digest((package/'request.json').read_bytes()), attempt, history))
        write(package/'authorization.pending.json', contract.pending(package))
        contract.validate(package, base.MODEL_PATH)
        equal(base.durable().hex(), session_raw.hex(), 'sesión durable cambió')
        equal(previous_history(), history, 'predecessores cambiaron')
        private(STATE/contract.SESSION)
        write(registry(), registration(package))  # Preparación, NO reserva ni aprobación de ejecución.
        return attempt


def validate_package(package, *, memory_policy=memory.DEFAULT_POLICY):
    memory.authorize_selection(read(package/'plan.json'), memory_policy)
    request = contract.validate(package, base.MODEL_PATH)
    equal(read(registry()), registration(package), 'registro preparado')
    equal(base.durable().hex(), (package/'session.json').read_bytes().hex(), 'sesión durable')
    equal(previous_history(), read(package/'previous-attempts.json'), 'predecessores intactos')
    return request


def docker_create(name, inputs, output):
    args = base.docker_create(name, inputs, output)
    args[-1] = 'scripts.run_dq_pilot38_qwen_e0_worker'
    # Código completo vinculado para que el worker pueda comprobarlo antes de cargar pesos.
    mounted = {'scripts/dq_pilot32_e0_contract.py', 'scripts/run_dq_pilot32_qwen_e0_worker.py'}
    mounts = []
    for filename in contract.code_hashes(ROOT):
        if filename.startswith('scripts/') and filename not in mounted:
            mounts.extend(['--mount', f'type=bind,src={ROOT/filename},dst=/code/{filename},readonly'])
    index = args.index('--workdir=/code')
    args[index:index] = mounts
    return args


def once(package, approval, *, memory_policy=memory.DEFAULT_POLICY):
    request = validate_package(package, memory_policy=memory_policy)
    contract.validate_authorization(package, read(approval))
    require(not (package.parent/'execution-preflight-failed.json').exists(), 'preflight anterior fallido; autorización no reutilizable')
    output = STATE/contract.SESSION/'attempts'/request['attempt_id']
    require(not output.exists(), 'intento reservado o consumido; retry prohibido')
    equal(base.command('docker', 'image', 'inspect', contract.IMAGE, '--format', '{{.Id}} {{.Architecture}}').decode().strip(),
          contract.IMAGE+' arm64', 'imagen runtime')
    samples = []
    try:
        preflight(samples)
    except BaseException as error:
        write(package.parent/'execution-preflight-failed.json', dict(samples=samples, gpu_executed=False, failure=str(error)))
        raise
    contract.validate_authorization(package, read(approval))
    equal(base.durable().hex(), (package/'session.json').read_bytes().hex(), 'sesión durable')
    private(output.parent)
    output.mkdir(mode=0o700)
    inputs = output/'bound-inputs'
    inputs.mkdir(mode=0o700)
    for filename in FILES:
        (inputs/filename).write_bytes((package/filename).read_bytes())
    (inputs/'authorization.approved.json').write_bytes(approval.read_bytes())
    contract.validate_authorization(inputs, read(inputs/'authorization.approved.json'))
    write(inputs/'claim.json', dict(session_id=contract.SESSION, attempt_id=request['attempt_id'], attempt_number=3,
          **hashes(inputs), authorization_sha256=digest((inputs/'authorization.approved.json').read_bytes())))
    name = 'dq-pilot38-qwen-e0-' + request['attempt_id'].removeprefix('qwen-e0-attempt-3-')
    failure, created, release, during, policy = None, None, {'verified': False}, [], None
    try:
        created = base.command(*docker_create(name, inputs, output), timeout=15).decode().strip()
        require(len(created) == 64 and all(c in '0123456789abcdef' for c in created), 'ID Docker inválido')
        policy = memory.PolicyB(samples[0], start_ns=time.monotonic_ns(), container_id=created)
        lifecycle.start_with_policy(created, samples[0], during, policy)
    except BaseException as error:
        failure = type(error).__name__+': '+str(error)
    finally:
        try:
            require(created is not None, 'contenedor no confirmado')
            release = lifecycle.finish(created, samples[0], output, failure, policy, during[-1] if during else None)
        except BaseException as error:
            failure = (failure or '')+' | postflight: '+str(error)
            if (output/'postflight.json').is_file():
                release = read(output/'postflight.json')
            else:
                write(output/'postflight.json', dict(verified=False, container_id=created,
                      container_termination_verified=False, cuda_release_observed=False, errors=[str(error)]))
            release['verified'] = False
        write(output/'release.json', release)
        write(output/'runtime-telemetry.json', dict(instrumentation_version='dq-pilot34-v1',
            session_id=contract.SESSION, attempt_id=request['attempt_id'], attempt_number=3,
            preflight=samples, during=during, postflight=release, memory_policy=policy.report() if policy else None,
            worker=read(output/'worker-telemetry.json') if (output/'worker-telemetry.json').exists() else None))
        if not failure:
            try:
                equal(read(output/'attempt-result-binding.json'), dict(contract_version=contract.VERSION+'-result-binding-v1',
                      session_id=contract.SESSION, attempt_id=request['attempt_id'], attempt_number=3,
                      **hashes(inputs), result_sha256=digest((output/'qwen-e0.json').read_bytes())), 'resultado intento 3')
            except Exception as error:
                failure = str(error)
        write(output/'terminal-commit.json', dict(session_id=contract.SESSION, attempt_id=request['attempt_id'],
            attempt_number=3, kind='MANUAL_THIRD_ATTEMPT', **hashes(inputs),
            status='FAILED' if failure else release.get('status', 'COMPLETED'), failure=failure,
            result_sha256=None if failure else digest((output/'qwen-e0.json').read_bytes())))
    require(failure is None, failure)


def execute(package, approval, *, memory_policy=memory.DEFAULT_POLICY):
    with exclusive():
        once(package, approval, memory_policy=memory_policy)


def main():
    base.os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'validate', 'execute'))
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--approval', type=Path)
    parser.add_argument('--memory-policy', choices=('A', 'B'), default=memory.DEFAULT_POLICY)
    args = parser.parse_args()
    package = args.package.resolve()
    if args.action == 'prepare':
        prepare(package, memory_policy=args.memory_policy)
    elif args.action == 'validate':
        validate_package(package, memory_policy=args.memory_policy)
    else:
        require(args.approval is not None, 'aprobación explícita requerida')
        execute(package, args.approval, memory_policy=args.memory_policy)


if __name__ == '__main__':
    main()
