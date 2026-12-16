"""Puerto GB10 para DQ53: venv histórico, systemd de usuario y sonda del host."""
from __future__ import annotations

from collections import deque
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from research.dq_pilot53_supervisor import POLICY, _owned, digest, file_digest, native_bytes, require
from research.dq_pilot_deep_preflight_v1 import inspect_static_packages
from research.dq_pilot_gb10_runtime_v1 import load_and_validate_request
from research import dq_pilot56_isolation as isolation
from research.dq_pilot_resident_monitor_v1 import ProcSampleProvider
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest
from scripts.check_dq_pilot53_processor import AUXILIARY
from scripts.prepare_dq_pilot52_visual import publish, read

PYTHON = Path('/tmp/opencode/venvs/dq-pilot-arm64-v1/bin/python')
ROOT = Path(__file__).resolve().parents[1]
HOST_CODE = Path(__file__).resolve()
CGROUPS = Path('/sys/fs/cgroup')
COUNTERS = ('pswpin', 'pswpout', 'pgscan_direct', 'pgsteal_direct', 'oom_kill')
DIRECT = ('pgscan_direct', 'pgsteal_direct')
EVENTS = ('low', 'high', 'max', 'oom', 'oom_kill')
MEMORY_MONITOR = 'atlas-dq56-memory-monitor-v4'
CPU_MEMORY_MONITOR = 'atlas-dq56-cpu-micro-psi-v1'
CONFIRMATION_NS = 3_000_000_000  # Solo la siguiente muestra, con límite incluso si la sonda se retrasa.
LEGACY_ISOLATED_PSI_US = 100
MAX_ISOLATED_PSI_US = 2_000  # Tope absoluto para el aviso, no para PSI avg10.
ISOLATED_PSI_NS_PER_US = 500_000  # 0,20 % del intervalo observado (ns / 1000 / 500).
ENV = {'OLLAMA_HOST':'127.0.0.1:11434', 'HF_HUB_OFFLINE':'1', 'TRANSFORMERS_OFFLINE':'1',
       'PYTHONNOUSERSITE':'1', 'PYTHONDONTWRITEBYTECODE':'1', 'PATH':'/usr/bin:/bin:/snap/bin'}


def command(*argv, timeout=5):
    return subprocess.run(argv, check=True, capture_output=True, text=True, timeout=timeout).stdout


def ollama_models():
    # HTTP directo al loopback del host; sin proxies, redirects ni CLI ambiguo.
    conn = HTTPConnection('127.0.0.1', 11434, timeout=3)
    try:
        conn.request('GET', '/api/ps')
        response = conn.getresponse()
        require(response.status == 200 and response.headers.get_content_type() == 'application/json', 'Ollama no verificable')
        raw = response.read(1024 * 1024 + 1)
        require(len(raw) <= 1024 * 1024, 'respuesta Ollama fuera de límite')
        rows = json.loads(raw)['models']
        require(isinstance(rows, list) and all(isinstance(row, dict) and isinstance(row.get('name'), str)
                    and row['name'].strip() for row in rows), 'respuesta Ollama no verificable')
        return [row['name'] for row in rows]
    finally:
        conn.close()


def runtime_receipt(python, runtime, *, independent=None):
    spec = load_runtime_manifest(runtime)
    environment = {}
    if independent:
        from scripts.f53_independent_runtime import installed_assets

        require(str(python) == independent["python"], "Intérprete DQ56 no sellado")
        environment = {"independent_runtime": independent, "installed_assets": installed_assets(independent)}
    code = """import importlib.metadata as m, importlib.util as u, json, platform, sys
names = ('torch','torchvision','transformers','tokenizers','safetensors','Pillow','numpy','psutil','accelerate','jsonschema')
mods = ('torch','torchvision','transformers','tokenizers','safetensors','PIL','numpy','psutil','accelerate','jsonschema')
print(json.dumps(dict(machine=platform.machine(), python=platform.python_version(), prefix=sys.prefix,
 versions={n:m.version(n) for n in names}, locations={n:u.find_spec(n).origin for n in mods},
 model_imported=any(n in sys.modules for n in ('torch','transformers')), paths=sys.path)))
"""
    evidence = json.loads(command(str(python), '-IB', '-c', code, timeout=15))
    base = python.parent.parent
    require(evidence['machine'] == spec.architecture == 'aarch64' and evidence['python'] == spec.versions.python
            and evidence['prefix'] == str(base) and evidence['model_imported'] is False, 'intérprete histórico divergente')
    paths = evidence.pop("paths")
    if independent:
        site = base / "lib/python3.12/site-packages"
        require(all("vllm-docker" not in Path(path).resolve().parts
                    and ("site-packages" not in Path(path).parts or Path(path).resolve() == site)
                    for path in paths), "Entorno DQ56 con rutas de paquetes externas")
    else:
        sites = sorted((base/'lib/python3.12/site-packages').glob('dq_pilot_reuse_runtime.pth'))
        require(len(sites) == 1, 'falta el enlace al site-packages histórico')
        site = Path(sites[0].read_text().strip()).resolve(strict=True)
        environment["pth_sha256"] = file_digest(sites[0].read_bytes())
    for pkg, key in (('torch','torch'), ('torchvision','torchvision'), ('transformers','transformers'),
                     ('tokenizers','tokenizers'), ('safetensors','safetensors'), ('Pillow','pillow'),
                     ('numpy','numpy'), ('psutil','psutil'), ('accelerate','accelerate')):
        require(evidence['versions'][pkg] == getattr(spec.versions, key).split('+', 1)[0], f'{pkg} divergente')
    locations = evidence["locations"]
    packages = locations if independent else ("torch", "torchvision", "transformers")
    require(all(Path(locations[pkg]).resolve().is_relative_to(site) for pkg in packages),
            "Paquetes DQ56 fuera de su entorno")
    return dict(**evidence, **environment, executable=str(python),
                executable_sha256=file_digest(python.read_bytes()), packages=inspect_static_packages(site, spec))


def _cuda_pids():
    text = command('nvidia-smi', '--query-compute-apps=pid', '--format=csv,noheader,nounits')
    pids = [line.strip() for line in text.splitlines() if line.strip()]
    require(all(re.fullmatch(r'[1-9][0-9]*', pid) for pid in pids), 'procesos CUDA no verificables')
    return list(map(int, pids))


def _cgroup(pid):
    paths = [row[3:] for row in Path(f'/proc/{pid}/cgroup').read_text().splitlines() if row.startswith('0::')]
    require(len(paths) == 1, 'cgroup de proceso no verificable')
    return paths[0]


def _delta(old, new):
    return {key:new['vmstat'][key] - old['vmstat'][key] for key in COUNTERS if new['vmstat'][key] != old['vmstat'][key]}


def _sample(group=None):
    row = ProcSampleProvider().sample(target_pid=None, stage=None)
    require(all(key in row['vmstat'] for key in COUNTERS) and row['memory_psi_avg10'] >= 0, 'sonda de memoria incompleta')
    pids = _cuda_pids()
    row.update(monotonic_ns=time.monotonic_ns(), cuda=[pid for pid in pids if group is None or _cgroup(pid) != group],
               ollama=ollama_models())
    return row


def _counters(path, required):
    values = {}
    for key, raw in (line.split() for line in path.read_text().splitlines()):
        value = int(raw)
        if key in values or value < 0:
            raise ValueError(f'contador inválido en {path.name}')
        values[key] = value
    if not set(required) <= values.keys():
        raise ValueError(f'contadores ausentes en {path.name}')
    return values


def _pressure(path):
    result = {}
    for line in path.read_text().splitlines():
        name, *fields = line.split()
        values = dict(field.split('=', 1) for field in fields)
        avg10, total = float(values['avg10']), int(values['total'])
        if name in result or not 0 <= avg10 <= 100 or total < 0:
            raise ValueError(f'PSI inválido en {path.name}')
        result[name] = dict(avg10=avg10, total_us=total)
    if result.keys() != {'some', 'full'}:
        raise ValueError(f'PSI incompleto en {path.name}')
    return result


def _memory_sample(relative, *, exited=False):
    row = _sample(relative)
    row['host_memory_pressure'] = _pressure(Path('/proc/pressure/memory'))
    row['memory_psi_avg10'] = max(row['memory_psi_avg10'], *(p['avg10'] for p in row['host_memory_pressure'].values()))
    group = CGROUPS/relative.lstrip('/')
    try:
        identity = group.stat()
    except FileNotFoundError:
        if not exited:
            raise
        # Una salida ya observada por systemd puede retirar el cgroup antes de esta lectura.
        row.update(cgroup_memory=None, cgroup_memory_current=None)
    else:
        current = int((group/'memory.current').read_text())
        local = dict(stat=_counters(group/'memory.stat', DIRECT), events=_counters(group/'memory.events', EVENTS),
                     pressure=_pressure(group/'memory.pressure'), device=identity.st_dev, inode=identity.st_ino)
        after = group.stat()
        if current < 0 or (after.st_dev, after.st_ino) != (identity.st_dev, identity.st_ino):
            raise ValueError('cgroup no verificable durante el muestreo')
        row.update(cgroup_memory=local, cgroup_memory_current=current)
    row['monotonic_ns'] = time.monotonic_ns()
    return row


class MemoryGuard:
    """Un solo aviso por operación; la muestra siguiente debe confirmar estabilidad."""

    def __init__(self, *, allow_warning):
        self.allow_warning = allow_warning
        self.previous = None
        self.warning_at = None
        self.warning_signal = None
        self.pending = False

    def micro_psi(self, **_):
        return None  # CUDA y el puerto base conservan v4.

    def observe(self, sample, *, exited=False):
        previous, self.previous = self.previous, sample
        delta = _delta(previous, sample) if previous is not None else {}
        local = sample['cgroup_memory']
        evidence = dict(blocking_vmstat_deltas=delta, memory_deltas={})

        def verdict(level, reason):
            return dict(**evidence, memory_guard=level, memory_guard_reason=reason)

        if sample['host_available_bytes'] < POLICY.minimum_host_available_bytes:
            return verdict('STOP', 'host_available_below_threshold')
        if sample['memory_psi_avg10'] >= POLICY.maximum_psi_avg10:
            return verdict('STOP', 'host_psi_high')
        if local is None and (not exited or previous is None or self.pending):
            return verdict('STOP', 'cgroup_telemetry_unavailable')
        if local and max(p['avg10'] for p in local['pressure'].values()) >= POLICY.maximum_psi_avg10:
            return verdict('STOP', 'cgroup_psi_high')
        if previous is None:
            return verdict('OK', 'baseline')

        old_local = previous['cgroup_memory']
        if local and (not old_local or (local['device'], local['inode']) != (old_local['device'], old_local['inode'])):
            return verdict('STOP', 'cgroup_identity_changed')

        def selected_delta(old, new, keys):
            return {k: new[k] - old[k] for k in keys}

        def psi_delta(old, new):
            return {k: new[k]['total_us'] - old[k]['total_us'] for k in ('some', 'full')}

        memory = evidence['memory_deltas']
        memory['host_psi_us'] = psi_delta(previous['host_memory_pressure'], sample['host_memory_pressure'])
        if local:
            memory['cgroup_psi_us'] = psi_delta(old_local['pressure'], local['pressure'])
            memory['cgroup_direct'] = selected_delta(old_local['stat'], local['stat'], DIRECT)
            event_keys = EVENTS + (('oom_group_kill',) if 'oom_group_kill' in local['events'] else ())
            memory['cgroup_events'] = selected_delta(old_local['events'], local['events'], event_keys)
        if (sample['monotonic_ns'] <= previous['monotonic_ns'] or any(v < 0 for v in delta.values())
                or any(v < 0 for values in memory.values() for v in values.values())):
            return verdict('STOP', 'memory_telemetry_discontinuity')
        if any(delta.get(k, 0) for k in ('pswpin', 'pswpout', 'oom_kill')):
            return verdict('STOP', 'host_swap_or_oom')
        if any(v for name, values in memory.items() if name.startswith('cgroup_') for v in values.values()):
            return verdict('STOP', 'cgroup_memory_pressure')
        # some y full se solapan: no sumar tiempos. Reclaim y PSI comparten el único aviso.
        psi_us = max(memory['host_psi_us'].values())
        direct = any(delta.get(k, 0) for k in DIRECT)
        if psi_us and direct:
            return verdict('STOP', 'host_psi_with_global_direct_reclaim')
        elapsed_ns = sample['monotonic_ns'] - previous['monotonic_ns']
        if psi_us and not delta and local and not exited and self.allow_warning and not self.pending:
            micro = self.micro_psi(sample=sample, elapsed_ns=elapsed_ns, psi_us=psi_us, evidence=evidence)
            if micro is not None:
                return verdict(*micro)
        short_uncorroborated_psi = (self.allow_warning and elapsed_ns <= CONFIRMATION_NS
                                    and psi_us <= min(MAX_ISOLATED_PSI_US, elapsed_ns // ISOLATED_PSI_NS_PER_US))
        if psi_us > LEGACY_ISOLATED_PSI_US and not short_uncorroborated_psi:
            return verdict('STOP', 'host_psi_stall_above_isolated_limit')
        if psi_us or direct:
            signal = 'host_psi_stall' if psi_us else 'global_direct_reclaim'
            if self.warning_at is not None:
                return verdict('STOP', f'{signal}_repeated' if self.warning_signal == signal else 'global_memory_pulse_repeated')
            if not self.allow_warning or not local or exited:
                return verdict('STOP', f'{signal}_unconfirmed')
            self.warning_at, self.warning_signal, self.pending = sample['monotonic_ns'], signal, True
            return verdict('WARNING', f'isolated_{signal}_pending')
        if self.pending:
            if sample['monotonic_ns'] - self.warning_at > CONFIRMATION_NS:
                return verdict('STOP', 'memory_warning_confirmation_overdue')
            self.pending = False
            return verdict('OK', f'isolated_{self.warning_signal}_confirmed')
        return verdict('OK', 'stable')


class CPUMemoryGuard(MemoryGuard):
    """Excepción CPU para micro-PSI global aislado; no calibra presión peligrosa."""

    window_ns = 10_000_000_000
    budget_us = LEGACY_ISOLATED_PSI_US

    def __init__(self, *, allow_warning):
        super().__init__(allow_warning=allow_warning)
        self.micro_intervals = deque()

    def micro_psi(self, *, sample, elapsed_ns, psi_us, evidence):
        if elapsed_ns > CONFIRMATION_NS or psi_us > min(self.budget_us, elapsed_ns // ISOLATED_PSI_NS_PER_US):
            return None
        now = sample['monotonic_ns']
        # Cobrar todo el intervalo si su extremo derecho está dentro de la ventana.
        while self.micro_intervals and self.micro_intervals[0][0] <= now - self.window_ns:
            self.micro_intervals.popleft()
        used = psi_us + sum(value for _, value in self.micro_intervals)
        evidence['cpu_micro_psi'] = dict(interval_us=psi_us, used_us=used, budget_us=self.budget_us,
                                         window_ns=self.window_ns)
        if used > self.budget_us:
            return 'STOP', 'global_micro_psi_budget'
        self.micro_intervals.append((now, psi_us))
        return 'OK', 'global_micro_psi_diagnostic'


def _stable(path, *, on_sample=None):
    rows = []
    for index in range(5):
        sample = _sample()
        rows.append(sample)
        if on_sample is not None:
            on_sample(sample)
        if index != 4:
            time.sleep(2)
    mem = [row['host_available_bytes'] for row in rows]
    deltas = {key:value for first,last in zip(rows,rows[1:]) for key,value in _delta(first,last).items()}
    return dict(samples=rows, host_available_bytes=min(mem), host_available_spread_bytes=max(mem)-min(mem),
        memory_psi_avg10=max(row['memory_psi_avg10'] for row in rows), foreign_cuda_processes=sorted({p for r in rows for p in r['cuda']}),
        ollama_models=sorted({name for r in rows for name in r['ollama']}), blocking_vmstat_deltas=deltas,
        disk_free_bytes=shutil.disk_usage(path).free)


def monitored_ollama(path, operation_sha256):
    """El worker aislado solo acepta una muestra reciente y ligada del supervisor."""
    try:
        with path.open('rb') as stream:
            stream.seek(max(0, os.fstat(stream.fileno()).st_size - 65536))
            lines = stream.read(65536).split(b'\n')
        row = json.loads(lines[-2])  # Ignorar una posible última línea aún en escritura.
        names = row['ollama']
        require(row['operation_sha256'] == operation_sha256 and type(row['monotonic_ns']) is int
                and 0 <= time.monotonic_ns() - row['monotonic_ns'] <= 5_000_000_000
                and isinstance(names, list) and all(isinstance(name, str) and name.strip() for name in names),
                'muestra Ollama del supervisor no acreditada')
        return names
    except (OSError, ValueError, IndexError, TypeError, KeyError):
        return ['NOT_VERIFIED']


def _unit(name):
    props = ('LoadState','Description','InvocationID','ControlGroup','MainPID','ExecMainPID','ExecMainCode',
             'ExecMainStatus','ActiveState','SubState','Result')
    text = command('systemctl','--user','show','--all','--property='+','.join(props), name)
    rows = dict(row.split('=', 1) for row in text.splitlines())
    require(set(rows) == set(props), 'estado systemd incompleto')
    return rows


def _other_pipeline_absent():
    # Los lanzadores históricos no comparten lease. Bloquear operaciones conocidas incluso antes de inicializar CUDA.
    names = command('docker','ps','--format','{{.Names}}\t{{.Image}}').casefold()
    if any(key in names for key in ('dq-pilot','crosstext2loc','dialogue-worker')):
        return False
    markers = (b'run_dq_pilot17_generic_worker.py', b'run_dq_pilot20_resident_worker.py',
               b'qwen_e0_worker.py', b'exhaustive_ct2l_worker.py')
    for path in Path('/proc').glob('[0-9]*/cmdline'):
        try:
            args = path.read_bytes().split(b'\0')[1:]
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue  # la sonda CUDA del host cubre procesos ajenos que ya usan la GPU
        if any(arg.endswith(markers) for arg in args):
            return False
    return True


class GB10HostPort:
    mode = 'real'
    memory_guard_class = MemoryGuard
    memory_monitor_version = MEMORY_MONITOR

    def __init__(self, *, plan, packet, checkpoint, control, output, fetch_expected, lease, python=PYTHON):
        self.plan, self.packet, self.checkpoint, self.control, self.output = plan, packet, checkpoint, control, output
        self.fetch_expected, self.python = fetch_expected, python
        self.lease = lease
        self.unit = f"atlas-dq56-{plan['operation_id']}.service"
        self.label = f"Atlas DQ56 {plan['operation_sha256']}"
        self.memory_guard = self.memory_guard_class(allow_warning=self.mode == 'real')
        self.arm_failure = dict(status='STOPPED_MEMORY', stop_reason='host_resource_guard')

    def verify_packet(self):
        plan, packet = self.plan, self.packet
        require(plan['mode'] == self.mode and plan['image_id'] is None and self.output.parent.is_dir(), 'plan host no operativo')
        manifest = read(packet/'plan.pending.json')
        require(manifest == dict(plan=plan, plan_sha256=digest(plan), approved=False, gpu_authorized=False), 'manifest host divergente')
        assets = {k:packet/f'{k.replace("_", "-")}.json' for k in ('runtime','normalized_runtime','request','panel','ranking','reserve','processor','lineage','host_runtime','host_target')}
        assets.update(worker=ROOT/'scripts/run_dq_pilot17_generic_worker.py', outcome_schema=ROOT/'schemas/dq_pilot_host_outcome_v1.schema.json',
                      runtime_implementation=ROOT/'research/dq_pilot_gb10_runtime_v1.py', supervisor=ROOT/'research/dq_pilot53_supervisor.py',
                      host_adapter=HOST_CODE, host_isolation=isolation.CODE, prior=packet/'prior-run.json')
        from research.dq_pilot_stage_lease_v1 import LEASE_CODE
        assets.update(stage_lease=LEASE_CODE, **self.extra_assets())
        require(plan['files'] == {k:file_digest(path.read_bytes()) for k,path in assets.items()}, 'archivos del plan divergentes')
        require(read(assets['host_target']) == dict(packet=str(packet), checkpoint=str(self.checkpoint), output=str(self.output))
                and self.control == self.output.parent/'dq56-control', 'destino host no autorizado por el plan')
        recorded_runtime = read(assets['host_runtime'])
        require(recorded_runtime == runtime_receipt(self.python, assets['runtime'],
                                                    independent=recorded_runtime.get('independent_runtime')),
                'runtime host divergente')
        spec = load_runtime_manifest(assets['runtime'])
        require(self.checkpoint == Path(spec.checkpoint_root) and spec.document() == read(assets['normalized_runtime'])
                and file_digest((self.checkpoint/'atlas-checkpoint-manifest.json').read_bytes()) == spec.checkpoint_manifest_sha256
                and all(file_digest((self.checkpoint/name).read_bytes()) == sha for name,sha in AUXILIARY.items()), 'checkpoint divergente')
        _, request_sha = load_and_validate_request(assets['request'])
        require(request_sha == plan['request_sha256'], 'solicitud divergente')
        return assets

    def extra_assets(self):
        return {}

    def preflight(self, plan):
        require(plan == self.plan and not self.control.exists() and not self.output.exists(), 'operación host ya preparada para arrancar')
        self.verify_packet()
        require(shutil.which('ollama', path=ENV['PATH']) and shutil.which('nvidia-smi', path=ENV['PATH']), 'faltan sondas del host')
        require(_unit(self.unit)['LoadState'] == 'not-found' and (CGROUPS/'cgroup.controllers').is_file(), 'unidad/cgroup no disponible')
        require(not ollama_models(), 'Ollama tiene modelos residentes')  # fallo antes de consultas CUDA
        command('systemd-run', '--user', '--quiet', '--wait', '--collect', '--expand-environment=no',
                '--property=StandardInput=null', '--property=StandardOutput=null', '--property=StandardError=null',
                *isolation.PROPERTIES, '--', *isolation.launch(self.python))
        snap = _stable(self.output.parent)
        return dict(**snap, exclusive_pipeline_checked=_other_pipeline_absent(),
                    expected_operation_sha256=digest(self.fetch_expected()), verified_plan_sha256=digest(plan))

    def start(self, plan):
        # Solo llamado por DQ53 después de claim durable y comprobación de autorización externa.
        from scripts.prepare_dq_pilot53_worker import pending_native_documents

        owner = read(self.lease.owner)
        require(owner['operation_sha256'] == plan['operation_sha256'] and owner['operation_id'] == plan['operation_id'], 'sin lease propio')
        assets = self.verify_packet()
        require(plan == self.plan and _unit(self.unit)['LoadState'] == 'not-found'
                and digest(self.fetch_expected()) == plan['operation_sha256']
                and not ollama_models() and not _cuda_pids() and _other_pipeline_absent(), 'estado cambió antes del arranque')
        self.control.mkdir(mode=0o700)
        auth, envelope = pending_native_documents(plan, read(assets['processor']),
            manifest_sha256=file_digest((self.packet/'plan.pending.json').read_bytes()), checkpoint_path=str(self.checkpoint),
            output_path=str(self.output), prior_sha256=plan['files']['prior'])
        auth.update(status='OPERATOR_AUTHORIZED', approved=True, gpu_authorized=True)
        envelope['authorization_sha256'] = file_digest(native_bytes(auth))
        publish(self.control/'authorization.json', native_bytes(auth))
        publish(self.control/'launch-envelope.json', native_bytes(envelope))
        arguments = {'request':assets['request'], 'authorization':self.control/'authorization.json', 'runtime':assets['runtime'],
            'normalized-runtime':assets['normalized_runtime'], 'panel':assets['panel'], 'ranking':assets['ranking'],
            'lineage':assets['lineage'], 'preflight':assets['processor'], 'source-package-manifest':self.packet/'plan.pending.json',
            'failed-run-manifest':assets['prior'], 'launch-envelope':self.control/'launch-envelope.json',
            'outcome-schema':assets['outcome_schema'], 'checkpoint-root':self.checkpoint, 'output-root':self.output}
        argv = [token for k,p in arguments.items() for token in ('--'+k,str(p))]
        command('systemd-run','--user','--quiet','--service-type=exec','--remain-after-exit', '--expand-environment=no',
                '--unit='+self.unit, '--description='+self.label, '--working-directory='+str(ROOT),
                 '--property=KillMode=control-group','--property=TimeoutStopSec=10s','--property=Restart=no',
                 '--property=RuntimeMaxSec='+str(plan['timeout_seconds']), '--property=UMask=0077',
                  *isolation.PROPERTIES, '--property=StandardInput=null', '--property=StandardError=inherit',
                  '--property=StandardOutput=append:'+str(self.control/'worker.log'),
                 '--property=UnsetEnvironment=PYTHONPATH PYTHONHOME HF_DEACTIVATE_ASYNC_LOAD CUDA_VISIBLE_DEVICES',
                 *(f'--setenv={k}={v}' for k,v in ENV.items()), '--',
                 *isolation.launch(self.python, self.control/'armed', assets['worker'], *argv, '--host-monitor', plan['operation_sha256']))
        row = _unit(self.unit)
        identity = dict(unit=self.unit, invocation_id=row['InvocationID'], pid=int(row['MainPID']),
                        cgroup_path=row['ControlGroup'], operation_sha256=plan['operation_sha256'])
        _owned(plan, identity)
        require(self._ours(identity)['ActiveState'] == 'active' and _cgroup(identity['pid']) == identity['cgroup_path'],
                'no se acreditó pertenencia al cgroup propio')
        return identity

    def _ours(self, identity):
        _owned(self.plan, identity)
        row = _unit(identity['unit'])
        require(row['Description'] == self.label and row['InvocationID'] == identity['invocation_id']
                and int(row['ExecMainPID']) == identity['pid'] and row['ControlGroup'] in ('', identity['cgroup_path']), 'unidad sustituida')
        return row

    def arm(self, identity):
        require(self._ours(identity)['MainPID'] == str(identity['pid']), 'PID propio ya no activo')
        sample, verdict = self._monitor_memory(identity)
        if verdict['memory_guard'] == 'OK':
            if sample['cuda'] or sample['ollama']:
                self.arm_failure = dict(status='FAILED', stop_reason='foreign_cuda_or_ollama')
                return
            publish(self.control/'armed', native_bytes(identity))
            self.arm_failure = None

    def _monitor_memory(self, identity, *, exited=False):
        try:
            sample = _memory_sample(identity['cgroup_path'], exited=exited)
            verdict = self.memory_guard.observe(sample, exited=exited)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            sample = dict(monotonic_ns=time.monotonic_ns(), memory_telemetry_error=type(exc).__name__)
            verdict = dict(memory_guard='STOP', memory_guard_reason='memory_telemetry_unavailable')
        with (self.control/'monitor.jsonl').open('ab') as log:
            log.write(native_bytes({**sample, **verdict, 'operation_sha256':self.plan['operation_sha256'],
                                     'memory_monitor_version':self.memory_monitor_version}))
        return sample, verdict

    def wait(self, identity, *, timeout):
        if self.arm_failure is not None:
            return self.arm_failure
        limit = time.monotonic()+timeout
        while time.monotonic() < limit:
            row = self._ours(identity)
            exited = row['MainPID'] == '0'
            sample, verdict = self._monitor_memory(identity, exited=exited)
            if row['Result'] == 'timeout':
                raise TimeoutError
            if verdict['memory_guard'] == 'STOP':
                return dict(status='STOPPED_MEMORY', stop_reason='host_resource_guard')
            if sample['cuda'] or sample['ollama']:
                return dict(status='FAILED', stop_reason='foreign_cuda_or_ollama')
            if exited:
                ok = row['SubState'] == 'exited' and row['Result'] == 'success' and row['ExecMainStatus'] == '0'
                return dict(status='SUCCEEDED' if ok else 'FAILED', stop_reason=None, monitor_verified=True)
            time.sleep(1)
        raise TimeoutError

    def stop(self, identity):
        if self._ours(identity)['MainPID'] != '0':
            # Conservar metadatos de la unidad; no parar otras unidades ni usar pkill.
            for signal in ('TERM','KILL'):
                if self._ours(identity)['MainPID'] == '0':
                    break
                command('systemctl','--user','kill','--kill-whom=all','--signal='+signal, identity['unit'])
                for _ in range(10):
                    if self._ours(identity)['MainPID'] == '0':
                        return
                    time.sleep(1)

    def postflight(self, identity):
        snap = _stable(self.output.parent)
        log = self.control/'monitor.jsonl'
        if log.is_file():
            payload = log.read_bytes()
            snap['memory_monitor'] = dict(version=self.memory_monitor_version, sha256=file_digest(payload), bytes=len(payload))
        row = self._ours(identity)
        dead = (row['MainPID'] == '0' and row['SubState'] in ('exited','failed','dead') and int(row['ExecMainCode']) > 0)
        cg = CGROUPS/identity['cgroup_path'].lstrip('/')
        if (cg/'cgroup.events').is_file():
            events = dict(line.split() for line in (cg/'cgroup.events').read_text().splitlines())
            group = 'empty' if events.get('populated') == '0' else 'populated'
        else:
            group = 'removed' if dead and not cg.exists() and (CGROUPS/'cgroup.controllers').is_file() else 'unverified'
        return dict(identity=identity, cgroup_state=group, host_snapshot=snap,
                    process=dict(execution_id=identity['invocation_id'], terminated=dead, running=row['MainPID'] != '0',
                                 restarting=row['SubState'] == 'auto-restart', pid=int(row['MainPID']),
                                 exit_code=int(row['ExecMainStatus']) if dead else None, oom_killed=row['Result'] == 'oom-kill'))
