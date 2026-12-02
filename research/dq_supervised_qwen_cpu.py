"""Perfil opcional Qwen CPU en el ciclo de vida DQ53 y el StageLease del host."""
import json
import os
from pathlib import Path
import re
import time

from pydantic import TypeAdapter

from research import dq_pilot56_host as host
from research.dq_pilot53_supervisor import VisualSupervisor, _owned, container_observation
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_v1 import (
    OPERATION, OperationId, POLICY_B_SHA256, POLICY_B_VERSION, QWEN_CPU_CONFIG_SHA256, QWEN_CPU_PROFILE, QWEN_IDENTITY,
    build_freetext_prompt, digest, digest_text, make_terminal, validate_terminal,
)
from research.dq_pilot_supervised_visual_v1 import TRANSLATION_MANIFEST_SHA, TRANSLATION_PROMPT, project_translation
from scripts import run_dq_pilot32_qwen_e0 as base
from scripts.dq_pilot32_e0_contract import IMAGE, LIMITS, read, require, verify_snapshot
from scripts.dq_pilot37_memory_policy import PolicyB, PolicyStop, numeric
from scripts.prepare_dq_pilot52_visual import native_bytes, publish
from scripts.run_dq_pilot35_qwen_e0 import preflight
from scripts.run_dq_qwen_cpu_worker import CPU_ENV

WORKER = 'scripts/run_dq_qwen_cpu_worker.py'
GATE = """import os, pathlib, sys, time
limit = time.monotonic() + 20
while not pathlib.Path('/run-output/armed').is_file():
    if time.monotonic() >= limit: raise SystemExit(124)
    time.sleep(.05)
os.execv(sys.executable, [sys.executable, '-IB', *sys.argv[1:]])
"""


def worker_pid(init):
    # PID de Python, no del watchdog timeout: B debe medir el RSS del modelo.
    children = Path(f'/proc/{init}/task/{init}/children').read_text().split()
    require(len(children) == 1 and children[0].isdigit(), 'worker Python no identificable')
    return int(children[0])


def check_expected(expected):
    inp, component = expected['input'], expected['component']
    operation_id = TypeAdapter(OperationId).validate_python(expected['operation_id'])
    require(expected['mode'] == 'real' and expected['contract_version'] == OPERATION
            and expected['ground_truth_used'] is False and expected['configuration_sha256'] == QWEN_CPU_CONFIG_SHA256
            and expected['policy_sha256'] == POLICY_B_SHA256 and expected['model_revision'] == QWEN_IDENTITY['revision']
            and re.fullmatch(r'dq-iterative-[0-9a-f-]{36}', expected['session_id'])
            and expected['input_sha256'] == digest(inp) and inp['prompt_sha256'] == digest_text(inp['prompt']),
            'operación no registrada para el perfil Qwen CPU')
    if component == 'qwen':
        require(expected['stage'] in ('E0', 'E1', 'E2', 'E3') and expected['model'] == QWEN_IDENTITY
                and inp['transcript_sha256'] == digest_text(inp['transcript'])
                and inp['prompt'] == build_freetext_prompt(inp['transcript']), 'interpretación Qwen CPU divergente')
    elif component == 'qwen_translation':
        question = inp['source_question']
        model = dict(model_id=QWEN_IDENTITY['model_id'], revision=QWEN_IDENTITY['revision'], task='en-es-question-pending-human-review')
        require(expected['stage'] in ('E0', 'E1', 'E2') and expected['model'] == model
                and inp['source_question_sha256'] == digest_text(question)
                and inp['prompt'] == f'{TRANSLATION_PROMPT}\nEnglish question:\n{question}'
                and inp['translator'] == dict(translator_id=model['model_id'], version=model['revision'], local=True,
                    artifact_manifest_sha256=TRANSLATION_MANIFEST_SHA)
                and inp['source_language'] == 'en' and inp['target_language'] == 'es'
                and inp['generation'] == dict(do_sample=False, temperature=None, maximum_new_tokens=128,
                                             automatic_retries=0, fallbacks=0, seed=0, enable_thinking=False),
                'traducción Qwen CPU divergente')
    else:
        raise ValueError('componente no compatible con Qwen CPU')
    return operation_id


def asset_hashes(target):
    paths = (WORKER, 'research/dq_supervised_qwen_cpu.py', 'research/dq_pilot_supervised_v1.py',
             'research/dq_pilot_supervised_visual_v1.py', 'research/dq_pilot_translation_v1.py',
             'research/dq_pilot53_supervisor.py', 'research/dq_pilot_stage_lease_v1.py',
             'scripts/run_dq_pilot47_qwen_e0.py', 'scripts/run_dq_pilot32_qwen_e0_worker.py',
             'scripts/dq_pilot32_e0_contract.py', 'scripts/dq_pilot34_memory_telemetry.py',
             'scripts/run_dq_pilot32_qwen_e0.py', 'scripts/run_dq_pilot35_qwen_e0.py',
             'scripts/dq_pilot37_memory_policy.py', 'src/tfg_phase0/dialogue_freetext_v1.py')
    code = {p: base.digest((host.ROOT/p).read_bytes()) for p in paths}
    require(code['scripts/dq_pilot37_memory_policy.py'] == POLICY_B_SHA256, 'código de política B divergente')
    return dict(code=digest(code), target=digest(target), snapshot=QWEN_IDENTITY['artifact_manifest_sha256'])


def launch_plan(expected, *, files, image_id):
    op = check_expected(expected)
    require(image_id == IMAGE and set(files) == {'code', 'target', 'snapshot'}
            and files['snapshot'] == QWEN_IDENTITY['artifact_manifest_sha256']
            and all(re.fullmatch('[0-9a-f]{64}', value) for value in files.values()), 'activos Qwen CPU divergentes')
    return dict(contract_version='atlas-dq-qwen-cpu-one-shot-plan-v1', profile=QWEN_CPU_PROFILE,
                **{k: expected[k] for k in ('session_id', 'stage', 'operation_id', 'mode', 'policy_sha256')},
                operation_sha256=digest(expected), files=files, image_id=image_id, container_name=f'atlas-dq-qwen-cpu-{op}',
                timeout_seconds=LIMITS['timeout_seconds'], maximum_launches=1, retries=0)


class QwenCPUSupervisor(VisualSupervisor):
    modes = ('real',)
    build_plan = staticmethod(launch_plan)
    @staticmethod
    def needs_arm(plan):
        return True

    def _observe(self, plan, identity, verdict):
        if verdict['stop_reason'] in ('supervisor_interrupted', 'release_reconciliation'):
            try:
                self.worker.stop(identity)
            except Exception:
                pass  # Sin postflight independiente no se libera el lease.
        observed = super()._observe(plan, identity, verdict)
        memory, final = verdict.get('memory_policy') or {}, verdict.get('memory_postflight') or {}
        observed['policy_compliant'] = observed['policy_compliant'] and (memory.get('version') == POLICY_B_VERSION
            and 'stopped' in memory and memory['stopped'] is None
            and final.get('container_id') == identity['container_id'] and final.get('phase') == 'postflight'
            and final.get('worker_pid') is None and final.get('cuda_pids') == [] and final.get('errors') == [])
        return {**observed, 'contract_version': 'atlas-dq-qwen-cpu-postflight-v1', 'worker_device': 'cpu',
                'memory_policy': verdict.get('memory_policy'), 'memory_postflight': verdict.get('memory_postflight')}

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        result, worker_hash, status = None, None, verdict['status']
        if status == 'SUCCEEDED':
            status = 'FAILED'
            if observed['policy_compliant']:
                try:
                    operation_sha = digest(expected)
                    envelope, proof = read(output/'result.json'), read(output/'worker-cpu.json')
                    candidate = envelope['result']
                    require(envelope['operation_sha256'] == proof['operation_sha256'] == operation_sha
                            and proof['device'] == 'cpu' and proof['dtype'] == 'bfloat16'
                            and proof['model_loads'] == proof['inferences'] == 1
                            and proof['result_sha256'] == digest(candidate), 'evidencia Qwen CPU divergente')
                    for key in ('load_ms', 'inference_ms', 'input_tokens'):
                        numeric(proof[key], integer=key == 'input_tokens')
                    if expected['component'] == 'qwen_translation':
                        project_translation(expected, candidate)
                    else:
                        inp = expected['input']
                        require(candidate['stage'] == expected['stage'] and candidate['session_id'] == expected['session_id']
                                and candidate['model'] == expected['model'] and all(candidate[k] == inp[k] for k in
                                    ('description_sha256', 'session_sha256', 'transcript_sha256', 'prompt_sha256'))
                                and candidate['text_sha256'] == digest_text(candidate['text']), 'salida de otra ronda Qwen')
                    result, worker_hash, status = candidate, digest(proof), 'SUCCEEDED'
                except (OSError, ValueError, KeyError, TypeError):
                    pass
        success = status == 'SUCCEEDED'
        post_sha = digest(observed)
        terminal = make_terminal(expected, status=status, result=result, process=observed['process'],
            release=dict(worker_device='cpu', verified=observed['resource_release_verified'],
                         cuda_released=observed['cuda_pids'] == [], worker_released=observed['worker_close_verified'],
                         policy_compliant=observed['policy_compliant'], policy_sha256=expected['policy_sha256'],
                         torch_allocated_bytes=None, torch_reserved_bytes=None),
            evidence=dict(postflight_sha256=post_sha, worker_release_sha256=worker_hash,
                supervisor_commit_sha256=digest(dict(operation_sha256=digest(expected), status=status,
                    postflight_sha256=post_sha, result_sha256=digest(result) if success else None, worker_sha256=worker_hash))),
            visual_safety=dict(exclusive_lease_verified=True, timed_out=False, stop_reason=None,
                               dq_post_exit=observed['dq_post_exit']) if success else None)
        validate_terminal(expected, terminal)
        return terminal


class QwenCPUPort:
    def __init__(self, expected, plan, target, *, lease, fetch_expected):
        self.expected, self.plan, self.target = expected, plan, target
        self.model, self.output = Path(target['model']), Path(target['output'])
        self.lease, self.fetch_expected = lease, fetch_expected

    def _live(self):
        require(self.fetch_expected() == self.expected, 'FastAPI no confirma la operación Qwen vigente')

    def preflight(self, plan):
        self._live()
        require(asset_hashes(self.target) == plan['files'], 'paquete Qwen CPU divergente')
        require(host.command('docker', 'image', 'inspect', IMAGE, '--format', '{{.Id}} {{.Architecture}}').strip()
                == f'{IMAGE} arm64' and (host.CGROUPS/'cgroup.controllers').is_file(), 'imagen/cgroup no verificables')
        verify_snapshot(self.model, full=True)
        require(host._other_pipeline_absent(), 'otro proceso del pipeline activo')
        snapshot = host._stable(self.output.parent)
        samples = []
        preflight(samples)  # Gate A original antes de ejecutar B.
        self.baseline = samples[0]
        return dict(snapshot, exclusive_pipeline_checked=True, expected_operation_sha256=digest(self.fetch_expected()),
                    verified_plan_sha256=digest(plan), policy_a_samples=samples)

    def _create_command(self):
        p = self.plan
        return ['docker', 'create', '--name', p['container_name'], '--label', f"atlas.dq.operation-sha256={p['operation_sha256']}",
                '--pull', 'never', '--runtime', 'runc', '--restart', 'no', '--network', 'none', '--read-only',
                '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--user', f'{os.getuid()}:{os.getgid()}',
                '--tmpfs', '/tmp:rw,noexec,nosuid,size=1g', '-e', 'HOME=/tmp', '-e', 'HF_HOME=/tmp/huggingface',
                *[arg for k, v in CPU_ENV.items() for arg in ('-e', f'{k}={v}')],
                '-v', f'{host.ROOT}:/workspace/project:ro', '-v', f'{self.model}:/model:ro',
                '-v', f'{self.output}:/run-output:rw', '--entrypoint', '/usr/bin/timeout', IMAGE,
                '--kill-after=2s', str(p['timeout_seconds']), 'python', '-IB', '-c', GATE,
                f'/workspace/project/{WORKER}', p['operation_sha256']]

    def _inspect(self, cid):
        require(re.fullmatch('[0-9a-f]{64}', cid), 'ID de contenedor no verificable')
        [doc] = json.loads(host.command('docker', 'inspect', '--type', 'container', cid))
        p = self.plan
        require(doc['Id'] == cid and doc['Name'] == f"/{p['container_name']}" and doc['Image'] == IMAGE
                and doc['Config']['Labels']['atlas.dq.operation-sha256'] == p['operation_sha256'], 'contenedor Qwen CPU ajeno')
        config = doc['HostConfig']
        require(config['Runtime'] == 'runc' and not config['Privileged'] and not config['Devices']
                and not config['DeviceRequests'] and config['NetworkMode'] == 'none', 'aislamiento Docker CPU divergente')
        return doc

    def start(self, plan):
        p, owner = self.plan, read(self.lease.owner)
        require(self.lease.host and plan == p and owner['operation_sha256'] == p['operation_sha256']
                and owner['mode'] == 'real' and owner['component'] == self.expected['component'], 'sin lease Qwen CPU propio')
        self._live()
        require(host._other_pipeline_absent(), 'otro proceso del pipeline activo')
        self.output.mkdir(mode=0o700)
        publish(self.output/'expected.json', native_bytes(self.expected))
        cid = host.command(*self._create_command(), timeout=15).strip()
        require(self._inspect(cid)['State']['Status'] == 'created', 'contenedor no preparado')
        self.previous = base.sample(phase='container_pre_start', container_id=cid, baseline=self.baseline, previous=self.baseline)
        base.gate(self.previous, self.baseline)
        self.started = time.monotonic_ns()
        host.command('docker', 'start', cid, timeout=15)
        state = self._inspect(cid)['State']
        require(state['Running'] is True and state['Restarting'] is False and state['Pid'] > 0, 'proceso CPU no verificable')
        identity = dict(container_id=cid, container_name=p['container_name'], image_id=IMAGE, pid=state['Pid'],
                        cgroup_path=host._cgroup(state['Pid']), operation_sha256=p['operation_sha256'])
        _owned(p, identity)
        self.policy = PolicyB(self.baseline, start_ns=self.started, container_id=cid)
        return identity

    def _sample(self, identity, *, finished=False):
        pid = None if finished else worker_pid(identity['pid'])
        point = base.sample(pid, phase='postflight' if finished else 'container_running',
                            container_id=identity['container_id'], baseline=self.baseline, previous=self.previous)
        path = str(host.CGROUPS.resolve()/identity['cgroup_path'].lstrip('/'))
        if not finished and (point.get('cuda_pids') != [] or point.get('cgroup', {}).get('path') != path):
            self.policy.abort('CUDA no vacía o cgroup CPU divergente', point)
        self.policy.evaluate(point, postflight=finished)
        self.previous = point
        return point

    def arm(self, identity):
        _owned(self.plan, identity)
        self._live()
        op = identity['operation_sha256']
        record = read(self.lease.owner)
        require(record['operation_sha256'] == op and read(self.lease.root/f'{op}.execution.json') == dict(
            lease_id=record['lease_id'], execution_id=identity['container_id'], cgroup_path=identity['cgroup_path'])
            and self._inspect(identity['container_id'])['State']['Pid'] == identity['pid'], 'armado Qwen CPU sin identidad durable')
        publish(self.output/'armed', native_bytes(identity))

    def wait(self, identity, *, timeout):
        cid = identity['container_id']
        deadline = self.started / 1e9 + timeout
        try:
            while time.monotonic() < deadline:
                state = self._inspect(cid)['State']
                if state['OOMKilled']:
                    raise PolicyStop('OOM Docker')
                if state['Status'] == 'exited':
                    if state['ExitCode'] == 124:
                        raise TimeoutError
                    if state['ExitCode'] != 0:
                        return dict(status='FAILED', stop_reason='worker_exit')
                    require(self.policy.previous is not None, 'ejecución sin muestra viva')
                    final = self._sample(identity, finished=True)
                    return dict(status='SUCCEEDED', stop_reason=None, monitor_verified=True,
                                memory_policy=self.policy.report(), memory_postflight=final)
                require(state['Running'] is True and state['Pid'] == identity['pid'], 'PID Qwen CPU divergente')
                self._sample(identity)
                time.sleep(min(.5, max(0, deadline-time.monotonic())))
            raise TimeoutError
        except PolicyStop as error:
            self.policy.abort(error, self.previous)
            return dict(status='STOPPED_MEMORY', stop_reason=str(error), memory_policy=self.policy.report())

    def stop(self, identity):
        _owned(self.plan, identity)
        cid = identity['container_id']
        self._inspect(cid)  # Nunca actuar sobre procesos ajenos.
        base.stop(cid)

    def postflight(self, identity):
        return container_observation(self.plan, identity, inspect=self._inspect(identity['container_id']),
                                     cgroup_root=host.CGROUPS, host_snapshot=host._stable(self.output.parent))


def cli_parser(parser):
    sub = parser.add_subparsers(dest='cpu_action', required=True)
    for action in ('prepare', 'run-authorized', 'reconcile'):
        cmd = sub.add_parser(action)
        cmd.add_argument('--packet', type=Path, required=True)
        if action != 'reconcile':
            cmd.add_argument('--api-port', type=int, required=True)
        if action == 'prepare':
            cmd.add_argument('--session', required=True)
            cmd.add_argument('--model', type=Path, required=True)
            cmd.add_argument('--output', type=Path, required=True)
        else:
            cmd.add_argument('--inbox', type=Path, required=True)
            cmd.add_argument('--state', type=Path, required=True)
        if action == 'run-authorized':
            cmd.add_argument('--authorization', type=Path, required=True)
            cmd.add_argument('--approved-sha256', required=True)


def cli(args):
    from scripts.run_dq_pilot56_host import current_expected

    packet = args.packet.resolve()
    if args.cpu_action == 'prepare':
        expected = current_expected(args.api_port, args.session)
        target = dict(model=str(args.model.resolve(strict=True)), output=str(args.output.resolve()))
        require(not Path(target['output']).exists(), 'salida Qwen CPU preexistente')
        plan = launch_plan(expected, files=asset_hashes(target), image_id=IMAGE)
        packet.mkdir(mode=0o700)
        publish(packet/'pending.json', native_bytes(dict(approved=False, target=target, plan=plan, expected=expected)))
        print(digest(plan))
        return
    manifest = read(packet/'pending.json')
    expected, target, plan = (manifest[k] for k in ('expected', 'target', 'plan'))
    require(manifest['approved'] is False and plan['files']['target'] == digest(target), 'paquete Qwen CPU divergente')
    lease = StageLease.for_host()
    inbox, state = args.inbox.resolve(), args.state.resolve()
    model, output = (Path(target[k]) for k in ('model', 'output'))
    require(all(p.is_absolute() and p == p.resolve() and ':' not in str(p) for p in (model, output))
            and all(not a.is_relative_to(b) and not b.is_relative_to(a)
                    for i, a in enumerate((model, output, packet, lease.root, inbox, state))
                    for b in (model, output, packet, lease.root, inbox, state)[i+1:]),
            'separar snapshot, worker, paquete, lease, buzón y diario')
    fetch = None if args.cpu_action == 'reconcile' else lambda: current_expected(args.api_port, expected['session_id'])
    port = QwenCPUPort(expected, plan, target, lease=lease, fetch_expected=fetch)
    supervisor = QwenCPUSupervisor(state=state, inbox=inbox, lease=lease, worker=port)
    if args.cpu_action == 'reconcile':
        require(read(state/digest(expected)/'intent.json')['plan'] == plan, 'paquete distinto del intento durable')
        terminal = supervisor.reconcile(expected, output=output)
    else:
        terminal = supervisor.run(expected, plan, authorization=read(args.authorization),
                                  approved_sha256=args.approved_sha256, output=output)
    print(native_bytes({k: terminal[k] for k in ('session_id', 'operation_id', 'status', 'output_sha256')}).decode().strip())
