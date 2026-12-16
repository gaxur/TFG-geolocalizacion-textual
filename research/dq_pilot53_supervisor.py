"""Ciclo one-shot DQ17 conectado al lease y al buzón DQ52; sin imports de modelo."""
from __future__ import annotations

from dataclasses import asdict
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import PurePosixPath
import re
from typing import Protocol

from pydantic import TypeAdapter

from research.dq_pilot_e1_multivisual import ADAPTIVE, multi_profile, request_image_layout
from research.dq_pilot_gb10_runtime_v1 import RuntimePolicy, evaluate_resource_guard
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_v1 import OperationId, Process
from research.dq_pilot_supervised_visual_v1 import (
    HEX_RE, ContractError, digest, file_digest, from_visual_postflight, native_bytes, require,
)
from scripts.prepare_dq_pilot52_visual import publish

TIMEOUT = 300
POLICY = RuntimePolicy(mode='one_shot')
POLICY_SHA256 = digest(asdict(POLICY))
MODEL_REVISION = 'cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40'
HISTORICAL = 'historical_validation'


class WorkerPort(Protocol):
    """Puerto del operador: host de confianza, no navegador.

    El adaptador captura identidad tras arranque, aplica guardas durante wait,
    y solo detiene esa ejecución. postflight no debe fabricar datos ausentes.
    """

    def preflight(self, plan): ...
    def start(self, plan): ...
    def arm(self, identity): ...  # puerto host: abrir el gate después de persistir identidad
    def wait(self, identity, *, timeout): ...
    def stop(self, identity): ...
    def postflight(self, identity): ...


def launch_plan(expected, *, files, image_id):
    inp = expected['input']
    operation_id = TypeAdapter(OperationId).validate_python(expected['operation_id'])
    historical = expected['mode'] == HISTORICAL
    if historical:
        require(image_id is None and expected['stage'] == 'E0' and expected['session_id'] == f'dq-validation-h27-{operation_id}'
                and inp['request']['query_id'] == 'H27' and inp['source_case'] == 'h27-a0-r0-dq18'
                and inp['request']['session_id'] == inp['source_session_id'], 'identidad histórica DQ divergente')
        cutoff = datetime.fromisoformat(inp['valid_until'].replace('Z', '+00:00'))
        require(cutoff.tzinfo is not None, 'caducidad de plan histórica inválida')
    require(expected['component'] == 'dq_pilot' and expected['stage'] in ('E0', 'E1', 'E2')
            and expected['mode'] in ('real', 'cpu_fixture', HISTORICAL) and expected['ground_truth_used'] is False
            and expected['model_revision'] == MODEL_REVISION and expected['policy_sha256'] == POLICY_SHA256
            and expected['input_sha256'] == digest(inp) and inp['request_sha256'] == file_digest(native_bytes(inp['request']))
            and (historical or inp['request']['session_id'] == expected['session_id'])
            and inp['request']['round_index'] == int(expected['stage'][1:])
            and inp['request']['source_panel_sha256'] == inp['panel_sha256']
            and inp['request']['source_ranking_sha256'] == inp['ranking_sha256'], 'operación oficial DQ divergente')
    request = inp['request']
    profile = multi_profile(expected['session_id'])
    layout = request_image_layout(request)
    if profile:
        stages = ('E0', 'E1', 'E2') if profile == 'DEV' else ('E1',)
        require(image_id is None and expected['stage'] in stages and expected['mode'] == 'real'
                and 'grouped_contract' in files, 'plan de desarrollo visual fuera de alcance')
    require(len(request['images']) == len(layout) and files['runtime'] == expected['configuration_sha256']
            and all(HEX_RE.fullmatch(value) for value in files.values())
            and (image_id is None and 'host_runtime' in files or isinstance(image_id, str)
                 and image_id.startswith('sha256:') and HEX_RE.fullmatch(image_id[7:])), 'identidad de imagen/archivos divergente')
    return dict(contract_version='atlas-dq53-one-shot-plan-v1', operation_sha256=digest(expected),
                **{k:expected[k] for k in ('session_id','operation_id','stage','mode','model_revision','configuration_sha256',
                                           'policy_sha256','input_sha256')},
                **{k:inp[k] for k in ('ranking_sha256','reserve_sha256','panel_sha256','request_sha256')},
                dialogue_history_sha256=inp['request']['history']['sha256'], files=files, image_id=image_id,
                container_name=f'atlas-dq53-{operation_id}', timeout_seconds=TIMEOUT, maximum_launches=1, retries=0,
                **({'experimental_visual_inputs': len(layout)} if profile else {}),
                **({'visual_profile': ADAPTIVE} if request.get('visual_profile') == ADAPTIVE else {}),
                **({'valid_until':inp['valid_until'], 'source_case':inp['source_case']} if historical else {}))


def check_authorization(plan, authorization, approved_sha256, *, now):
    expires = datetime.fromisoformat(authorization['expires_at'].replace('Z', '+00:00'))
    require(expires.tzinfo is not None and now < expires
            and (plan['mode'] != HISTORICAL or expires <= datetime.fromisoformat(plan['valid_until'].replace('Z', '+00:00')))
            and file_digest(native_bytes(authorization)) == approved_sha256
            and authorization == dict(contract_version='atlas-dq53-operator-approval-v1',
                operation_sha256=plan['operation_sha256'], plan_sha256=digest(plan), expires_at=authorization['expires_at'],
                mode=plan['mode'], maximum_launches=1, approved=True), 'autorización DQ53 ausente, divergente o caducada')


def _owned(plan, identity):
    if plan['image_id'] is None:
        pid, group = identity['pid'], PurePosixPath(identity['cgroup_path'])
        unit = f"atlas-dq56-{plan['operation_id']}.service"
        require(re.fullmatch(r'[0-9a-f]{32}', identity['invocation_id']) and type(pid) is int and pid > 0
                and group.is_absolute() and '..' not in group.parts and group.name == identity['unit'] == unit
                and identity['operation_sha256'] == plan['operation_sha256'], 'unidad/cgroup del host no acreditados')
        return
    container, pid = identity['container_id'], identity['pid']
    cgroup = PurePosixPath(identity['cgroup_path'])
    require(HEX_RE.fullmatch(container) and type(pid) is int and pid > 0 and cgroup.is_absolute()
            and '..' not in cgroup.parts and cgroup.name in (container, f'docker-{container}.scope')
            and identity['container_name'] == plan['container_name'] and identity['image_id'] == plan['image_id']
            and identity['operation_sha256'] == plan['operation_sha256'], 'identidad del contenedor/cgroup no acreditada')


def _snapshot_ok(snapshot):
    return (all(key in snapshot for key in ('host_available_bytes','host_available_spread_bytes','memory_psi_avg10',
            'foreign_cuda_processes','ollama_models','blocking_vmstat_deltas','disk_free_bytes'))
            and len(snapshot.get('samples', [])) == 5 and not evaluate_resource_guard(snapshot, POLICY)
            and snapshot['foreign_cuda_processes'] == [] and snapshot['ollama_models'] == [])


def postflight(plan, identity, observed, verdict):
    _owned(plan, identity)
    process = Process.model_validate(observed['process']).model_dump()
    snapshot = observed['host_snapshot']
    execution = ({'invocation_id':identity['invocation_id'], 'unit':identity['unit']} if plan['image_id'] is None
                 else {'container_id':identity['container_id']})
    host = plan['image_id'] is None
    cgroup_state = observed['cgroup_state']
    closed = cgroup_state == 'removed' if host else cgroup_state in ('empty', 'removed')
    independent = (observed['identity'] == identity and process['execution_id'] == next(iter(execution.values()))
                   and process['terminated'] is True and process['running'] is False and process['restarting'] is False
                   and process['pid'] == 0 and type(process['exit_code']) is int and type(process['oom_killed']) is bool
                   and closed and _snapshot_ok(snapshot))
    proof = dict(**execution, launch_pid=identity['pid'], cgroup_path=identity['cgroup_path'],
                 cgroup_state=observed['cgroup_state'], host_snapshot_sha256=digest(snapshot))
    return dict(contract_version='atlas-dq-visual-postflight-v1', policy_sha256=plan['policy_sha256'], process=process,
                host_snapshot=snapshot, exclusive_lease_verified=True, lease_operation_sha256=plan['operation_sha256'],
                cuda_pids=snapshot.get('foreign_cuda_processes'), resource_release_verified=independent,
                worker_close_verified=independent, timed_out=verdict['status'] == 'TIMED_OUT', stop_reason=verdict['stop_reason'],
                policy_compliant=independent and verdict['status'] == 'SUCCEEDED' and verdict.get('monitor_verified') is True
                    and verdict['stop_reason'] is None and process['exit_code'] == 0 and process['oom_killed'] is False,
                **({'dq_post_exit':proof} if independent else {}),
                **(dict(release_blocker='host_cgroup_not_removed', observed_cgroup_state=cgroup_state)
                   if host and not closed else {}))


def _read(root, name):
    return json.loads((root/name).read_bytes())


def container_observation(plan, identity, *, inspect, cgroup_root, host_snapshot):
    """Proyecta docker inspect y cgroup.events observados por el operador del host."""
    _owned(plan, identity)
    state = inspect['State']
    require(inspect['Id'] == identity['container_id'] and inspect['Name'] == f"/{plan['container_name']}"
            and inspect['Image'] == plan['image_id'] and inspect['Config']['Labels']['atlas.dq.operation-sha256'] == plan['operation_sha256'],
            'docker inspect de otra operación')
    terminated = state['Status'] == 'exited' and state['Running'] is False and state['Restarting'] is False and state['Pid'] == 0
    cgroup = cgroup_root/identity['cgroup_path'].lstrip('/')
    try:
        events = dict(row.split() for row in (cgroup/'cgroup.events').read_text().splitlines())
    except FileNotFoundError:
        cgroup_state = 'removed' if terminated and not cgroup.exists() and (cgroup_root/'cgroup.controllers').is_file() else 'unverified'
    else:
        cgroup_state = 'empty' if events.get('populated') == '0' else 'populated'
    process = dict(execution_id=inspect['Id'], terminated=terminated, running=state['Running'], restarting=state['Restarting'],
                   pid=state['Pid'], exit_code=state['ExitCode'], oom_killed=state['OOMKilled'])
    return dict(identity=identity, process=process, cgroup_state=cgroup_state, host_snapshot=host_snapshot)


class VisualSupervisor:
    """Un único arranque. Tras interrupción, solo reconciliar; jamás relanzar."""

    def __init__(self, *, state, inbox, lease: StageLease, worker: WorkerPort):
        self.state, self.inbox, self.lease, self.worker = state, inbox, lease, worker

    build_plan = staticmethod(launch_plan)

    @staticmethod
    def needs_arm(plan):
        return plan['image_id'] is None

    @contextmanager
    def _serialize(self, root):
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        with os.fdopen(os.open(root/'supervisor.lock', os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600), 'rb') as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield

    def run(self, expected, plan, *, authorization, approved_sha256, output, now=None):
        with self._serialize(self.state/digest(expected)):
            return self._run(expected, plan, authorization=authorization, approved_sha256=approved_sha256, output=output, now=now)

    def _run(self, expected, plan, *, authorization, approved_sha256, output, now=None):
        require(expected['mode'] in self.modes, 'modo fuera del destino de publicación')
        require(expected['mode'] == 'cpu_fixture' or self.lease.host, 'lease de host obligatorio')
        require(plan == self.build_plan(expected, files=plan['files'], image_id=plan['image_id']), 'plan divergente')
        clock = lambda: now or datetime.now(timezone.utc)
        check_authorization(plan, authorization, approved_sha256, now=clock())
        require(not output.exists(), 'salida del worker preexistente')
        root = self.state/digest(expected)
        def precheck():
            nonlocal preflight
            preflight = self.worker.preflight(plan)
            require(_snapshot_ok(preflight) and preflight.get('exclusive_pipeline_checked') is True
                    and preflight.get('expected_operation_sha256') == plan['operation_sha256']
                    and preflight.get('verified_plan_sha256') == digest(plan), 'preflight no superado')
            check_authorization(plan, authorization, approved_sha256, now=clock())
        preflight = None
        lease = self.lease.claim(expected, authorization_sha256=approved_sha256, precheck=precheck)
        publish(root/'intent.json', native_bytes(dict(plan=plan, lease=lease, preflight=preflight)))
        identity = self.worker.start(plan)
        _owned(plan, identity)
        publish(root/'identity.json', native_bytes(identity))
        self._bind_execution(expected, lease, identity)
        try:
            if self.needs_arm(plan):
                check_authorization(plan, authorization, approved_sha256, now=clock())
                self.worker.arm(identity)  # No cargar antes de persistir la identidad.
            verdict = self.worker.wait(identity, timeout=plan['timeout_seconds'])
            require(verdict['status'] in ('SUCCEEDED','FAILED','STOPPED_MEMORY','TIMED_OUT'), 'veredicto inválido')
        except TimeoutError:
            verdict = dict(status='TIMED_OUT', stop_reason='supervisor_deadline')
        except Exception as error:
            verdict = dict(status='FAILED', stop_reason=f'monitor_error:{type(error).__name__}')
        publish(root/'verdict.json', native_bytes(verdict))
        if verdict['status'] != 'SUCCEEDED':
            try:
                self.worker.stop(identity)
            except Exception as error:
                publish(root/'stop-error.json', native_bytes({'error_type':type(error).__name__}))
        return self._reconcile(expected, output=output)

    def reconcile(self, expected, *, output):
        with self._serialize(self.state/digest(expected)):
            return self._reconcile(expected, output=output)

    def _reconcile(self, expected, *, output):
        require(expected['mode'] in self.modes, 'modo fuera del destino de publicación')
        require(expected['mode'] == 'cpu_fixture' or self.lease.host, 'lease de host obligatorio')
        root = self.state/digest(expected)
        intent = _read(root, 'intent.json')
        plan, lease = intent['plan'], intent['lease']
        require(plan == self.build_plan(expected, files=plan['files'], image_id=plan['image_id']), 'intento divergente')
        identity = _read(root, 'identity.json')  # Si no se registró, no se puede acreditar ni liberar.
        _owned(plan, identity)
        self._bind_execution(expected, lease, identity)
        previous = (root/'decision.json').is_file()
        if previous:
            decision = _read(root, 'decision.json')
        else:
            verdict = (_read(root, 'verdict.json') if (root/'verdict.json').is_file()
                       else dict(status='FAILED', stop_reason='supervisor_interrupted'))
            observed = self._observe(plan, identity, verdict)
            decision = dict(postflight=observed, terminal=self._terminal(expected, verdict, observed, output))
            publish(root/'decision.json', native_bytes(decision))
        observed = decision['postflight']
        if not observed['resource_release_verified'] and (root/'recovery-release.json').exists():
            observed = _read(root, 'recovery-release.json')
        elif previous and not observed['resource_release_verified']:
            # Un terminal fallido previo nunca se sustituye por un éxito tardío.
            observed = self._observe(plan, identity, dict(status='FAILED', stop_reason='release_reconciliation'))
            if observed['resource_release_verified']:
                publish(root/'recovery-release.json', native_bytes(observed))
        terminal = decision['terminal']
        if observed['resource_release_verified'] and (plan['image_id'] is not None
                or observed.get('dq_post_exit', {}).get('cgroup_state') == 'removed'):
            self.lease.release(expected, lease=lease, postflight=observed, terminal=terminal)
        self._publish(plan, terminal)
        return terminal

    modes = ('real', 'cpu_fixture')

    def _bind_execution(self, expected, lease, identity):
        if self.lease.host:
            self.lease.bind_execution(expected, lease=lease,
                execution_id=identity.get('container_id', identity.get('invocation_id')),
                cgroup_path=identity['cgroup_path'])

    def _publish(self, plan, terminal):
        publish(self.inbox/'terminals'/f"{plan['operation_id']}.json", native_bytes(terminal))

    def _observe(self, plan, identity, verdict):
        try:
            return postflight(plan, identity, self.worker.postflight(identity), verdict)
        except Exception as error:
            return dict(contract_version='atlas-dq-visual-postflight-v1', policy_sha256=plan['policy_sha256'],
                process=dict(execution_id=identity.get('container_id', identity.get('invocation_id')), terminated=False, running=None, restarting=None,
                             pid=None, exit_code=None, oom_killed=None), observation_error=type(error).__name__,
                cuda_pids=None, resource_release_verified=False, worker_close_verified=False, policy_compliant=False,
                exclusive_lease_verified=True, lease_operation_sha256=plan['operation_sha256'],
                timed_out=verdict['status'] == 'TIMED_OUT', stop_reason=verdict['stop_reason'])

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status = verdict['status']
        commit = dict(**{k:expected[k] for k in ('session_id','operation_id','configuration_sha256')},
                      operation_sha256=digest(expected), postflight_sha256=digest(observed), result_sha256=None)
        if status == 'SUCCEEDED' and observed['policy_compliant']:
            try:
                output_bytes, native_commit, release = ((output/name).read_bytes() for name in (
                    'generation-projection.json','terminal-commit.json','release.json'))
                result = json.loads(output_bytes)
                linked = {}
                for key, name in (('host_decision_sha256','host-decision.json'), ('telemetry_sha256','telemetry.json'),
                                  ('raw_commit_sha256','private/raw-commit.json')):
                    blob = (output/name).read_bytes()
                    require(file_digest(blob) == result[key], f'{name} divergente')
                    linked[key] = json.loads(blob)
                decision, telemetry, raw = (linked[key] for key in ('host_decision_sha256','telemetry_sha256','raw_commit_sha256'))
                require(all(doc['request_sha256'] == expected['input']['request_sha256'] for doc in (decision, telemetry, raw))
                        and decision['decision'] == 'ACCEPT' and decision['public_question'] == result['question']
                        and decision['raw_commit_sha256'] == result['raw_commit_sha256'] and decision['publishable'] is True
                        and telemetry['mode'] == 'one_shot' and telemetry['generate_calls_total'] == telemetry['model_loads_total'] == 1
                        and raw['native_output_file_sha256'] == result['private_output_sha256']
                        and raw['raw_output_sha256'] == result['raw_output_sha256'], 'evidencia de otra pregunta/generación')
                return from_visual_postflight(expected, commit={**commit, 'status':status,
                    'result_sha256':file_digest(output_bytes), 'native_commit_sha256':file_digest(native_commit),
                    'worker_release_sha256':file_digest(release)}, postflight=observed, output_bytes=output_bytes,
                    native_commit_bytes=native_commit, worker_release_bytes=release)
            except (OSError, ValueError, ContractError, KeyError, TypeError):
                pass
        return from_visual_postflight(expected, commit={**commit, 'status':'FAILED' if status == 'SUCCEEDED' else status}, postflight=observed)
