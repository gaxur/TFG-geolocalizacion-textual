"""Preparación y lanzamiento CPU one-shot autorizado de Q1–Q3 (DQ53)."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

from research import dq_pilot56_host as host
from research.dq_pilot53_supervisor import VisualSupervisor, _owned, _snapshot_ok, launch_plan
from research.dq_pilot_cpu_resident import VARIANT
from research.dq_pilot_iterative_controller_v1 import accumulated_description, dialogue_history, digest_text
from research.dq_pilot_real_adapters_v1 import native_round_request
from research.dq_pilot_stage_lease_v1 import StageLease
from research.dq_pilot_supervised_visual_v1 import VISUAL_STAGES
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from scripts.prepare_dq_pilot53_worker import RUNTIME, pending_native_documents, prepare
from scripts.run_dq_pilot56_host import current_expected

CODE = Path(__file__).resolve()
MEMORY_MAX = 32 * 1024**3
MIN_AVAILABLE = 60 * 1024**3
BWRAP = Path('/usr/bin/bwrap')
AA = Path('/usr/bin/aa-exec')
PROPERTIES = ('--property=NoNewPrivileges=yes', '--property=SystemCallArchitectures=native')


def sandbox(*argv, writable=()):
    return (str(AA), '-p', 'rootlesskit', '--', str(BWRAP), '--unshare-user', '--unshare-net',
            '--unshare-ipc', '--unshare-pid', '--die-with-parent', '--new-session', '--cap-drop', 'ALL',
            '--ro-bind', '/', '/', '--dev', '/dev', '--proc', '/proc', '--tmpfs', '/dev/shm',
            '--setenv', 'TMPDIR', '/dev/shm', '--setenv', 'CUDA_VISIBLE_DEVICES', '',
            '--setenv', 'NVIDIA_VISIBLE_DEVICES', 'void', '--setenv', 'HF_HUB_OFFLINE', '1',
            '--setenv', 'TRANSFORMERS_OFFLINE', '1', '--setenv', 'TOKENIZERS_PARALLELISM', 'false',
            *(item for path in writable for item in ('--bind', str(path), str(path),
                '--ro-bind', str(path/'packet'), str(path/'packet'))), '--', *map(str, argv))


def assets(root):
    return {'cpu_launcher': CODE, 'cpu_worker': CODE.with_name('run_dq_cpu_worker.py'),
            'cpu_backend': host.ROOT/'research/dq_pilot_cpu_resident.py',
            'cpu_configuration': root/'cpu-policy.json', 'bwrap_binary': BWRAP, 'aa_exec_binary': AA}


def package_name(expected):
    stage = expected['stage']
    require(stage in VISUAL_STAGES, 'etapa sin pregunta CPU')
    return f"dialoguevpr-q{int(stage[1:]) + 1}-{expected['operation_id']}"


def valid_answer_source(answer):
    if answer.get('human_attested') is True:
        return answer.get('provenance') is None
    if answer.get('human_attested') is not False:
        return False
    from backend.atlas_api.models import DQAnswerProvenance
    try:
        DQAnswerProvenance.model_validate(answer.get('provenance'))
        return True
    except ValueError:
        return False


def validate_cpu_context(expected, context, panel):
    index = int(expected['stage'][1:])
    original, turns = context['original_description'], context['turns']
    inp = expected['input']
    request = inp['request']
    require(len(turns) == index and all(t['index'] == i and valid_answer_source(t['answer'])
            and digest_text(t['answer']['literal']) == t['answer']['sha256'] for i, t in enumerate(turns, 1))
            and digest_text(original) == inp['description_sha256']
            and digest_text(accumulated_description(original, turns)) == inp['accumulated_description_sha256'],
            'historial o procedencia no corresponde a la ronda CPU')
    require(request == native_round_request(session_id=expected['session_id'],
            query_id=f"{expected['session_id']}-{expected['stage']}", round_index=index,
            panel=panel, blind_images=request['images'], original_description=original,
            dialogue_history=dialogue_history(turns), expectation=request['processor_expectation']),
            'solicitud CPU divergente del historial congelado')


def plan_builder(root):
    config = read(root/'cpu-policy.json')
    timeout = config['timeout_seconds']
    require(type(timeout) is int and timeout > 0 and config == dict(timeout_seconds=timeout, memory_max=MEMORY_MAX,
            minimum_available=MIN_AVAILABLE, variant=VARIANT, keep_resident=False), 'política CPU divergente')

    def build(expected, *, files, image_id):
        require(expected['mode'] == 'real' and expected['stage'] in VISUAL_STAGES and image_id is None
                and files['cpu_configuration'] == file_digest(native_bytes(config)), 'plan fuera de DQ CPU')
        return dict(launch_plan(expected, files=files, image_id=image_id), execution_variant=VARIANT,
                    timeout_seconds=timeout)
    return build


class CPUPort(host.GB10HostPort):
    memory_guard_class = host.CPUMemoryGuard
    memory_monitor_version = host.CPU_MEMORY_MONITOR

    def extra_assets(self):
        return assets(self.packet.parent)

    def preflight(self, plan):
        self.verify_packet()
        require(not self.control.exists() and not self.output.exists()
                and host._unit(self.unit)['LoadState'] == 'not-found', 'operación ya iniciada')
        proof = host.command('systemd-run', '--user', '--quiet', '--wait', '--pipe', '--collect',
            '--working-directory='+str(host.ROOT), '--property=RuntimeMaxSec=30s',
            f'--property=MemoryMax={MEMORY_MAX}', *PROPERTIES, '--',
            *sandbox(self.python, '-Bs', '-m', 'scripts.run_dq_cpu_resident', 'probe-sandbox'), timeout=35).strip()
        require(proof == str(MEMORY_MAX), 'sandbox o límite CPU no acreditado')
        snap = host._stable(self.output.parent)
        require(snap['host_available_bytes'] >= MIN_AVAILABLE, 'margen de RAM CPU insuficiente')
        return dict(snap, exclusive_pipeline_checked=host._other_pipeline_absent(),
                    expected_operation_sha256=digest(self.fetch_expected()), verified_plan_sha256=digest(plan),
                    execution_variant=VARIANT, memory_max=MEMORY_MAX)

    def start(self, plan):
        owner = read(self.lease.owner)
        require(owner['operation_sha256'] == plan['operation_sha256'] and self.plan == plan
                and host._unit(self.unit)['LoadState'] == 'not-found'
                and digest(self.fetch_expected()) == plan['operation_sha256'] and host._other_pipeline_absent(), 'inicio CPU no acreditado')
        self.verify_packet()
        self.control.mkdir(mode=0o700)
        manifest = self.packet/'plan.pending.json'
        auth, _ = pending_native_documents(plan, read(self.packet/'processor.json'),
            manifest_sha256=file_digest(manifest.read_bytes()), checkpoint_path=str(self.checkpoint),
            output_path=str(self.output), prior_sha256=plan['files']['prior'])
        publish(self.control/'authorization.json', native_bytes(dict(auth, status='OPERATOR_AUTHORIZED', approved=True,
                execution_variant=VARIANT, worker_sha256=plan['files']['cpu_worker'])))
        host.command('systemd-run', '--user', '--quiet', '--service-type=exec', '--remain-after-exit',
            '--expand-environment=no', '--unit='+self.unit, '--description='+self.label,
            '--property=KillMode=control-group', '--property=TimeoutStopSec=10s', '--property=Restart=no',
            '--property=UMask=0077', f'--property=MemoryMax={MEMORY_MAX}',
            '--property=RuntimeMaxSec='+str(plan['timeout_seconds']), *PROPERTIES,
            '--property=StandardInput=null', '--property=StandardError=inherit',
            '--property=StandardOutput=append:'+str(self.control/'worker.log'),
            '--property=UnsetEnvironment=PYTHONPATH PYTHONHOME', '--',
            *sandbox(self.python, '-Bs', assets(self.packet.parent)['cpu_worker'], '--packet', self.packet,
                     '--control', self.control, '--checkpoint', self.checkpoint, '--output', self.output,
                     writable=(self.output.parent,)))
        row = host._unit(self.unit)
        identity = dict(unit=self.unit, invocation_id=row['InvocationID'], pid=int(row['MainPID']),
                        cgroup_path=row['ControlGroup'], operation_sha256=plan['operation_sha256'])
        _owned(plan, identity)
        require(self._ours(identity)['ActiveState'] == 'active'
                and host._cgroup(identity['pid']) == identity['cgroup_path'], 'cgroup CPU no acreditado')
        return identity

    def arm(self, identity):
        group = host.CGROUPS/identity['cgroup_path'].lstrip('/')
        require((group/'memory.max').read_text().strip() == str(MEMORY_MAX), 'límite CPU divergente')
        super().arm(identity)

    def _monitor_memory(self, identity, *, exited=False):
        if not exited and (self.control/'cancel.requested').exists():
            raise InterruptedError('cancelación CPU')
        sample, verdict = super()._monitor_memory(identity, exited=exited)
        group = host.CGROUPS/identity['cgroup_path'].lstrip('/')
        try:
            pids = list(map(int, (group/'cgroup.procs').read_text().split()))
            rss = sum(int(value.split()[0])*1024 for pid in pids for value in (
                      _status(pid).get('VmRSS', '0'),))
            swap = int((group/'memory.swap.current').read_text())
            require(not set(pids).intersection(host._cuda_pids()), 'PID CUDA en cgroup CPU')
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            if not exited:
                return sample, dict(memory_guard='STOP', memory_guard_reason=type(exc).__name__)
            rss = swap = None
        with (self.control/'cpu-memory.jsonl').open('ab') as log:
            log.write(native_bytes(dict(monotonic_ns=sample['monotonic_ns'], rss_bytes=rss, swap_bytes=swap)))
        return sample, verdict

    def wait(self, identity, *, timeout):
        try:
            return super().wait(identity, timeout=timeout)
        except InterruptedError:
            return dict(status='FAILED', stop_reason='operator_cancelled')

    def postflight(self, identity):
        observed = super().postflight(identity)
        snapshot = observed['host_snapshot']
        snapshot['execution_variant'] = VARIANT
        path = self.control/'cpu-memory.jsonl'
        if path.is_file():
            snapshot['cpu_memory_sha256'] = file_digest(path.read_bytes())
        return observed


def _status(pid):
    try:
        return dict(row.split(':', 1) for row in Path(f'/proc/{pid}/status').read_text().splitlines())
    except FileNotFoundError:  # auxiliar que terminó entre cgroup.procs y status
        return {}


def main():
    if sys.argv[1:] == ['probe-sandbox']:
        from research.dq_pilot_cpu_resident import deny_sockets, verify_sandbox
        import socket
        verify_sandbox()
        deny_sockets()
        try:
            socket.socket(socket.AF_UNIX).close()
        except PermissionError:
            pass
        else:
            raise RuntimeError('socket Unix no bloqueado')
        group = host._cgroup(os.getpid())
        print((host.CGROUPS/group.lstrip('/')/'memory.max').read_text().strip())
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('prepare', 'preflight', 'run-authorized', 'reconcile'))
    parser.add_argument('--package', type=Path, required=True)
    parser.add_argument('--media', type=Path)
    parser.add_argument('--api-port', type=int, default=18779)
    parser.add_argument('--timeout-seconds', type=int, default=14400)
    parser.add_argument('--authorization', type=Path)
    parser.add_argument('--approved-sha256')
    args = parser.parse_args()
    root = args.package.resolve(strict=True)
    lease = StageLease.for_host()
    expected = read(root/'expected.json')
    require(root.parent == lease.root.parent/'dq-integrated-e0' and root.name == package_name(expected)
             and Path(sys.prefix) == host.PYTHON.parent.parent, 'paquete o intérprete no operativo')
    output, packet = root/'execution', root/'packet'
    if args.action == 'prepare':
        require(args.media is not None and args.timeout_seconds > 0, 'faltan medios o timeout positivo')
        if expected['stage'] != 'E0':
            require(expected == current_expected(args.api_port, expected['session_id']),
                    'FastAPI no acredita la operación posterior al panel aprobado')
        from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest
        checkpoint = Path(load_runtime_manifest(RUNTIME).checkpoint_root)
        publish(root/'cpu-policy.json', native_bytes(dict(variant=VARIANT, timeout_seconds=args.timeout_seconds,
                memory_max=MEMORY_MAX, minimum_available=MIN_AVAILABLE, keep_resident=False)))
        context, panel = read(root/'context.json'), read(root/'panel.json')
        validate_cpu_context(expected, context, panel)
        manifest = prepare(expected, context, panel, media=args.media.resolve(strict=True),
                           checkpoint=checkpoint, packet=packet, image_id=None, host_output=output,
                           host_runtime=host.runtime_receipt(host.PYTHON, RUNTIME), extra_assets=assets(root),
                           plan_builder=plan_builder(root))
        print(manifest['plan_sha256'])
        return
    plan = read(packet/'plan.pending.json')['plan']
    build = plan_builder(root)
    require(plan == build(expected, files=plan['files'], image_id=None), 'plan CPU divergente')
    checkpoint = Path(read(packet/'host-target.json')['checkpoint'])
    worker = CPUPort(plan=plan, packet=packet, checkpoint=checkpoint, control=root/'dq56-control', output=output,
                     fetch_expected=lambda: current_expected(args.api_port, expected['session_id']), lease=lease)
    if args.action == 'preflight':
        with lease._guard(reject_busy=True):
            require(not lease.owner.exists() and not (lease.root/f'{digest(expected)}.claim.json').exists(), 'lease ocupado o intento consumido')
            snap = worker.preflight(plan)
            require(_snapshot_ok(snap) and snap['exclusive_pipeline_checked'] and snap['expected_operation_sha256'] == digest(expected),
                    'preflight no conforme')
            proof = host.command('systemd-run', '--user', '--quiet', '--wait', '--pipe', '--collect',
                '--property=RuntimeMaxSec=30s', f'--property=MemoryMax={MEMORY_MAX}', *PROPERTIES,
                '--', *sandbox(host.PYTHON, '-Bs', assets(root)['cpu_worker'], '--packet', packet,
                              '--control', worker.control, '--checkpoint', checkpoint, '--output', output, '--validate-only'),
                timeout=35)
            snap['worker_validate_only'] = json.loads(proof)
            print(native_bytes(dict(snap, status='PASS_NO_INFERENCE', checked_at_utc=datetime.now(timezone.utc).isoformat())).decode(), end='')
        return
    supervisor = VisualSupervisor(state=root/'state', inbox=root.parent/'inbox', lease=lease, worker=worker)
    supervisor.build_plan = build
    if args.action == 'run-authorized':
        require(args.authorization is not None and args.approved_sha256, 'aprobación explícita requerida')
        def cancel(signum, frame):
            # El monitor consume el marcador; la señal no interrumpe el claim durable.
            if worker.control.is_dir():
                (worker.control/'cancel.requested').touch()
        signal.signal(signal.SIGINT, cancel)
        signal.signal(signal.SIGTERM, cancel)
        result = supervisor.run(expected, plan, output=output, authorization=read(args.authorization),
                                approved_sha256=args.approved_sha256)
    else:
        result = supervisor.reconcile(expected, output=output)
    print(native_bytes({key:result[key] for key in ('session_id', 'operation_id', 'status', 'output_sha256')}).decode(), end='')


if __name__ == '__main__':
    main()
