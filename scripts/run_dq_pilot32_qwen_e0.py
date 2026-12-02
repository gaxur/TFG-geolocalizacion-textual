"""Preparación CPU y lanzador exclusivo Qwen E0 para la sesión autorizada."""
import argparse
import fcntl
import os
import signal
import subprocess
import time
import urllib.request
from pathlib import Path

from scripts.dq_pilot32_e0_contract import (
    IMAGE, LIMITS, RESOURCES, SESSION, adapt, digest, equal, hashes, pending,
    plan_for, read, require, validate_authorization, write,
)
from scripts.run_dq_pilot32_qwen_e0_worker import validate
from scripts.dq_pilot34_memory_telemetry import DeadlineExpired, collect, complete

ROOT = Path(__file__).resolve().parents[1]
STATE = Path('/tmp/opencode/dq-pilot32-state')
MODEL_PATH = Path('/home/dataai/models/hf/Qwen3-8B-b968826d9c46')
OLD = Path('/tmp/opencode/dq-pilot30-qwen-e0.QdocKO/pending/request.json')
WORKER = 'run_dq_pilot32_qwen_e0_worker.py'
COUNTERS = ('pswpin', 'pswpout', 'pgscan_direct', 'pgsteal_direct', 'oom_kill')


def command(*args, timeout=5):
    return subprocess.run(args, check=True, capture_output=True, timeout=timeout).stdout


def durable():
    return command('docker', 'exec', 'atlas-mvp-api', 'cat', f'/dq-state/sessions/{SESSION}/session.json')


def code_hashes():
    paths = [*ROOT.glob('scripts/*dq_pilot32*py'), ROOT / 'scripts/dq_pilot34_memory_telemetry.py',
             *ROOT.glob('src/**/*.py')]
    return {str(p.relative_to(ROOT)): digest(p.read_bytes()) for p in sorted(paths)}


def prepare(package):
    session_raw = durable()
    legacy = read(OLD)
    package.mkdir(mode=0o700)
    (package / 'session.json').write_bytes(session_raw)
    write(package / 'legacy-request.json', legacy)
    write(package / 'request.json', adapt(legacy, read(package / 'session.json')))
    write(package / 'plan.json', plan_for(MODEL_PATH, code_hashes(), digest((package / 'request.json').read_bytes())))
    validate(package, MODEL_PATH)
    equal(durable().hex(), session_raw.hex(), 'sesión cambió durante preparación')
    write(package / 'authorization.pending.json', pending(package))


def sample(pid=None, *, phase='unspecified', container_id=None, baseline=None, previous=None):
    record = collect(pid, phase=phase, container_id=container_id)
    try:
        record['cuda_pids'] = sorted(int(p.strip()) for p in command('nvidia-smi', '--query-compute-apps=pid',
                                    '--format=csv,noheader,nounits').splitlines() if p.strip())
    except DeadlineExpired:
        raise
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        record['errors'].append(f'cuda_status: {error}')
    # Consulta de estado exclusivamente local en el host; el worker no tiene red.
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            raise ValueError('redirección Ollama')

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    try:
        with opener.open('http://127.0.0.1:11434/api/ps', timeout=2) as response:
            import json
            require(response.geturl() == 'http://127.0.0.1:11434/api/ps', 'redirección Ollama')
            record['ollama'] = bool(json.load(response)['models'])
    except DeadlineExpired:
        raise
    except (OSError, ValueError, KeyError) as error:
        record['errors'].append(f'ollama_status: {error}')
    return complete(record, baseline=baseline, previous=previous)


def gate(current, baseline, pid=None):
    require(not current.get('errors') and not baseline.get('errors'), 'telemetría obligatoria ausente')
    require(current['available_kib'] >= RESOURCES['min_available_kib'], 'memoria disponible insuficiente')
    require(current['psi'] < RESOURCES['max_psi_avg10'], 'PSI excedido')
    require(current['worker_rss_kib'] <= RESOURCES['max_worker_rss_kib'], 'RSS excedido')
    require(not current['ollama'], 'Ollama residente')
    require(set(current['cuda_pids']) <= ({pid} if pid else set()), 'CUDA ajena o sin liberar')
    equal(current['counters'], baseline['counters'], 'swap, reclaim directo u OOM')


def info(name):
    import json
    return json.loads(command('docker', 'inspect', '--type=container', '--format', '{{json .State}}', name))


def stop(name):
    if info(name)['Running']:
        try:
            command('docker', 'stop', '--time', '2', name)
        except (subprocess.SubprocessError, OSError):
            pass
    if info(name)['Running']:
        command('docker', 'kill', name)
    state = info(name)
    require(not state['Running'] and not state['Restarting'] and state['Pid'] == 0,
            'contenedor no liberado')
    return state


def docker_create(name, inputs, output):
    def bind(src, dst, ro=True):
        return ['--mount', f'type=bind,src={src},dst={dst}'+(',readonly' if ro else '')]
    return ['docker', 'create', '--pull=never', '--name', name, '--gpus', 'device=0',
            '--network=none', '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
            '--pids-limit=128', '--user', f'{os.getuid()}:{os.getgid()}',
            '--tmpfs', '/tmp:rw,noexec,nosuid,nodev,size=1g',
            '-e', 'PYTHONPATH=/code', '-e', 'PYTHONDONTWRITEBYTECODE=1', '-e', 'HOME=/tmp',
            '-e', 'HF_HOME=/tmp/hf', '-e', 'HF_HUB_OFFLINE=1', '-e', 'TRANSFORMERS_OFFLINE=1',
            *bind(inputs, '/pilot'), *bind(output, '/output', False), *bind(MODEL_PATH, '/model'),
            *bind(ROOT / 'src', '/code/src'),
            *bind(ROOT / 'scripts/dq_pilot32_e0_contract.py', '/code/scripts/dq_pilot32_e0_contract.py'),
            *bind(ROOT / 'scripts' / WORKER, '/code/scripts/' + WORKER),
            '--workdir=/code', '--entrypoint=python', IMAGE, '-m', 'scripts.run_dq_pilot32_qwen_e0_worker']


def watch(name, baseline, samples, deadline):
    while time.monotonic() < deadline:
        state = info(name)
        if not state['Running']:
            require(time.monotonic() < deadline, 'timeout E0')
            require(state['ExitCode'] == 0 and not state['OOMKilled'], 'fallo del worker u OOM')
            return
        require(state['Pid'] > 0, 'PID Docker inválido')
        current = sample(state['Pid'], phase='container_running', container_id=name,
                         baseline=baseline, previous=samples[-1] if samples else baseline)
        samples.append(current)
        gate(current, baseline, state['Pid'])
        time.sleep(min(0.5, max(0, deadline - time.monotonic())))
    raise TimeoutError('timeout E0')


def finish(name, baseline, output, failure, last_sample=None):
    report = {'contract_version': 'dq-pilot34-postflight-v1', 'verified': False,
              'container_id': name, 'state': None, 'host': None, 'errors': [],
              'container_termination_verified': False, 'cuda_release_observed': False}
    previous = last_sample
    report['last_sample_before_stop'] = previous
    # No añadir lecturas ni consultas que retrasen stop al dispararse un gate.
    try:
        report['state'] = stop(name)
        report['container_termination_verified'] = True
    except Exception as error:
        report['errors'].append(f'stop: {error}')
        try:
            report['state'] = info(name)
        except Exception as inspection_error:
            report['errors'].append(f'inspect: {inspection_error}')
    try:
        state = report['state'] or {}
        final = sample(state.get('Pid') or None, phase='postflight', container_id=name,
                       baseline=baseline, previous=previous)
        report['host'] = final
        report['cuda_release_observed'] = 'cuda_pids' in final and not final['cuda_pids']
        gate(final, baseline)
        if failure is None:
            require(not state.get('OOMKilled'), 'OOM del contenedor')
            equal(read(output / 'worker-release.json'), {'allocated_bytes': 0, 'reserved_bytes': 0}, 'liberación del worker')
            require((output / 'qwen-e0.json').is_file(), 'resultado E0 ausente')
    except Exception as error:
        report['errors'].append(f'postflight: {error}')
    report['verified'] = not report['errors']
    write(output / 'postflight.json', report)  # Persistir incluso con divergencia, timeout o fallo de stop.
    require(report['verified'], ' | '.join(report['errors']))
    return report


def start_and_watch(container, baseline, samples):
    timeout = LIMITS['timeout_seconds']

    def expired(*_):
        raise DeadlineExpired('timeout E0')

    handler = signal.signal(signal.SIGALRM, expired)
    try:
        deadline = time.monotonic() + timeout
        signal.setitimer(signal.ITIMER_REAL, timeout)
        samples.append(sample(phase='container_pre_start', container_id=container, baseline=baseline,
                              previous=samples[-1] if samples else baseline))
        gate(samples[-1], baseline)
        command('docker', 'start', container)
        watch(container, baseline, samples, deadline)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, handler)


def execute(package, approval):
    STATE.mkdir(mode=0o700, exist_ok=True)
    require(STATE.stat().st_uid == os.getuid() and STATE.stat().st_mode & 0o777 == 0o700 and not STATE.is_symlink(), 'directorio de estado inseguro')
    with (STATE / 'execution.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return once(package, approval)


def once(package, approval):
    output = STATE / SESSION
    require(not output.exists(), 'operación ya reservada o consumida; no se permite reintento')
    validate_authorization(package, read(approval))
    equal(read(package / 'plan.json')['code_sha256'], code_hashes(), 'código')
    equal(read(package / 'plan.json')['paths']['model'], str(MODEL_PATH), 'ruta del modelo')
    validate(package, MODEL_PATH, verify_weights=False)  # El worker verifica todos los pesos antes de cargar.
    equal(durable().hex(), (package / 'session.json').read_bytes().hex(), 'sesión durable')
    equal(command('docker', 'image', 'inspect', IMAGE, '--format', '{{.Id}} {{.Architecture}}').decode().strip(), IMAGE+' arm64', 'imagen')
    baseline = sample(phase='preflight')
    pre = [baseline]
    for _ in range(2):
        time.sleep(1)
        pre.append(sample(phase='preflight', baseline=baseline, previous=pre[-1]))
    for point in pre:
        gate(point, baseline)
    available = [point['available_kib'] for point in pre]
    require(max(available)-min(available) <= RESOURCES['max_preflight_spread_kib'], 'memoria inestable')
    validate_authorization(package, read(approval))
    equal(durable().hex(), (package / 'session.json').read_bytes().hex(), 'sesión durable')
    output.mkdir(mode=0o700)  # Marca durable, incluso si el proceso cae antes de Docker.
    inputs = output / 'bound-inputs'
    inputs.mkdir(mode=0o700)
    for file in ('session.json', 'legacy-request.json', 'request.json', 'plan.json'):
        (inputs / file).write_bytes((package / file).read_bytes())
    approved = inputs / 'authorization.approved.json'
    approved.write_bytes(approval.read_bytes())
    validate_authorization(inputs, read(approved))
    write(inputs / 'claim.json', {'session_id': SESSION, **hashes(inputs), 'authorization_sha256': digest(approved.read_bytes())})
    name = 'dq-pilot32-qwen-e0-' + SESSION.rsplit('-', 1)[-1]
    failure = None
    release = {'verified': False}
    samples = []
    created = None
    try:
        created = command(*docker_create(name, inputs, output), timeout=15).decode().strip()
        require(len(created) == 64 and all(c in '0123456789abcdef' for c in created), 'ID Docker inválido')
        start_and_watch(created, baseline, samples)
    except BaseException as error:
        failure = type(error).__name__ + ': ' + str(error)
    finally:
        try:
            require(created is not None, 'no hay ID de contenedor confirmado')
            release = finish(created, baseline, output, failure, samples[-1] if samples else None)
        except BaseException as error:
            failure = (failure or '') + f' | postflight: {error}'
            if (output / 'postflight.json').is_file():
                release = read(output / 'postflight.json')
            release['verified'] = False
        write(output / 'release.json', release)
        telemetry = output / 'worker-telemetry.json'
        write(output / 'runtime-telemetry.json', {'instrumentation_version': 'dq-pilot34-v1',
              'preflight': pre, 'during': samples, 'postflight': release,
              'worker': read(telemetry) if telemetry.exists() else None})
        write(output / 'terminal-commit.json', {'session_id': SESSION, **hashes(inputs),
              'status': 'FAILED' if failure else 'COMPLETED', 'failure': failure,
              'result_sha256': None if failure else digest((output / 'qwen-e0.json').read_bytes())})
    require(failure is None, failure)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('prepare', 'validate', 'execute'))
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--approval', type=Path)
    options = parser.parse_args()
    package = options.package.resolve()
    if options.action == 'prepare':
        prepare(package)
    elif options.action == 'validate':
        validate(package, MODEL_PATH)
        equal(read(package / 'authorization.pending.json'), pending(package), 'autorización pendiente')
        equal(durable().hex(), (package / 'session.json').read_bytes().hex(), 'sesión durable')
    else:
        require(options.approval is not None, 'se requiere autorización explícita')
        execute(package, options.approval)


if __name__ == '__main__':
    main()
