"""Ciclo de vida B exclusivo E0. A sigue delegada al lanzador original intacto."""
import signal
import time

from scripts import run_dq_pilot32_qwen_e0 as base
from scripts.dq_pilot32_e0_contract import LIMITS, RESOURCES, equal, read, require, write
from scripts.dq_pilot34_memory_telemetry import DeadlineExpired
from scripts.dq_pilot37_memory_policy import VERSION, numeric


def start_with_policy(container, baseline, samples, policy):
    """Recibe el estado creado ANTES de arrancar, para conservarlo si falla."""
    def expired(*_):
        raise DeadlineExpired('timeout E0')
    handler = signal.signal(signal.SIGALRM, expired)
    deadline = time.monotonic()+LIMITS['timeout_seconds']
    try:
        signal.setitimer(signal.ITIMER_REAL, LIMITS['timeout_seconds'])
        point = base.sample(phase='container_pre_start', container_id=container,
                            baseline=baseline, previous=baseline)
        samples.append(point)
        base.gate(point, baseline)  # SIEMPRE A antes de arrancar.
        base.command('docker', 'start', container)
        while time.monotonic() < deadline:
            state = base.info(container)
            require(not state['OOMKilled'], 'OOM Docker')
            if not state['Running']:
                require(time.monotonic() < deadline and state['ExitCode'] == 0, 'fallo del worker/timeout')
                return
            require(state['Pid'] > 0, 'PID Docker inválido')
            point = base.sample(state['Pid'], phase='container_running', container_id=container,
                                baseline=baseline, previous=samples[-1])
            samples.append(point)  # Conservar muestra que falla.
            policy.evaluate(point)
            time.sleep(min(0.5,max(0,deadline-time.monotonic())))
        raise DeadlineExpired('timeout E0')
    except BaseException as error:
        policy.abort(error,samples[-1] if samples else None)
        raise
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        signal.signal(signal.SIGALRM,handler)


def finish(container, baseline, output, failure, policy, last_sample=None):
    if failure and policy is not None:
        policy.abort(failure,last_sample)
    report = dict(contract_version='dq-pilot37-postflight-b-v1', memory_policy_version=VERSION,
        container_id=container, verified=False, state=None, host=None, errors=[],
        container_termination_verified=False, cuda_release_observed=False,
        worker_release_verified=False, resource_release_verified=False,
        policy_compliant=False, operation_succeeded=False, last_sample_before_stop=last_sample)
    # La parada no espera lecturas adicionales, ni siquiera tras un fallo de gate.
    try:
        state = base.stop(container)
        require(not state['Running'] and not state['Restarting'] and state['Pid'] == 0,
                'contenedor no terminado')
        report['state'] = state
        report['container_termination_verified'] = True
    except Exception as error:
        report['errors'].append('stop: '+str(error))
        try:
            report['state'] = base.info(container)
        except Exception as inspection_error:
            report['errors'].append('inspect: '+str(inspection_error))
    try:
        state = report['state'] or {}
        final = base.sample(state.get('Pid') or None, phase='postflight', container_id=container,
                            baseline=baseline, previous=last_sample or baseline)
        report['host'] = final
        report['cuda_release_observed'] = ('cuda_pids' in final and final['cuda_pids'] == []
            and not any('cuda_status' in error for error in final.get('errors',[])))
        require(policy is not None, 'estado de política B ausente')
        policy.evaluate(final, postflight=True)
        report['policy_compliant'] = True
    except Exception as error:
        report['errors'].append('policy: '+str(error))
    try:
        require(report['container_termination_verified'] and report['cuda_release_observed'],
                'terminación/CUDA sin evidencia suficiente')
        equal(read(output/'worker-release.json'), dict(allocated_bytes=0,reserved_bytes=0), 'liberación Torch')
        report['worker_release_verified'] = True
        report['resource_release_verified'] = True
    except Exception as error:
        report['errors'].append('release: '+str(error))
    if failure:
        report['errors'].append('operation: '+str(failure))
    else:
        try:
            state = report['state'] or {}
            require(state['ExitCode'] == 0 and not state['OOMKilled'], 'fallo del worker/OOM')
            telemetry = read(output/'worker-telemetry.json')
            equal({k:telemetry[k] for k in ('model_loads','inferences')},dict(model_loads=1,inferences=1), 'número de cargas/inferencias')
            require(numeric(telemetry['peak_cuda_allocated_bytes'],integer=True) <= RESOURCES['max_cuda_allocated_bytes'], 'pico Torch excedido')
            numeric(telemetry['load_ms'])
            numeric(telemetry['inference_ms'])
            require((output/'qwen-e0.json').is_file(), 'salida E0 ausente')
            report['operation_succeeded'] = True
        except Exception as error:
            report['errors'].append('operation: '+str(error))
    report['memory_policy'] = policy.report() if policy is not None else None
    report['verified'] = not report['errors'] and report['resource_release_verified'] and report['policy_compliant']
    report['status'] = ('FAILED' if not report['verified'] else
                        'COMPLETED_WITH_MEMORY_WARNING' if policy.episodes else 'COMPLETED')
    write(output/'postflight.json',report)  # También tras timeout/fallo/stop incompleto.
    require(report['verified'], ' | '.join(report['errors']))
    return report
