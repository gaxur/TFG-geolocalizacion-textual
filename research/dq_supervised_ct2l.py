"""CT2L v3 en el ciclo de custodia DQ53/DQ56, sin imports de modelos."""
from __future__ import annotations

from collections import deque
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import time

from pydantic import TypeAdapter

from research import dq_pilot56_host as host
from research.ct2l_supervisor_v3 import sha, validate_ranking
from research.dq_pilot53_supervisor import (
    POLICY, POLICY_SHA256, VisualSupervisor, _owned, container_observation,
)
from research.dq_pilot_stage_lease_v1 import LEASE_CODE
from research.dq_pilot_supervised_v1 import CT2L_IDENTITY, OPERATION, OperationId, from_ct2l_postflight, project_ct2l
from research.dq_pilot_supervised_visual_v1 import HEX_RE, digest, digest_text, file_digest, native_bytes, require
from scripts.prepare_dq_pilot52_visual import publish, read
from scripts.run_dq_dev53_ct2l_adapter import IMAGE_ID, git_environment

ROOT = host.ROOT
CONFIG = ROOT/'config/madrid_f46_retriever.json'
REGION = ROOT/'config/madrid.yaml'
WORKER = ROOT/'scripts/dq_supervised_ct2l_worker.py'
TIMEOUT = 240

# El contenedor sale incluso si cae el supervisor antes de armar o mientras monitorea.
GATE = """import os, pathlib, sys, time
limit = time.monotonic() + 20
while not pathlib.Path('/run-output/armed').is_file():
    if time.monotonic() >= limit: raise SystemExit(124)
    time.sleep(.05)
os.execv('/usr/bin/timeout', ['timeout', '--kill-after=5s', sys.argv[1], sys.executable, '-IB', *sys.argv[2:]])
"""


# Una sola excepción por arranque. Los topes se expresan en bytes de página.
RECLAIM_LIMITS = dict(min_available=60 * 2**30, global_bytes=8 * 2**20,
                      local_bytes=2 * 2**20, local_stall_us=50_000, interval_ns=2_000_000_000)
DIRECT = ('pgscan_direct', 'pgsteal_direct')
LIMIT_EVENTS = ('high', 'max', 'oom', 'oom_kill', 'oom_group_kill')


class CT2LMemoryGuard:
    def __init__(self):
        self.previous = None
        self.warned = False
        self.pending = False
        self.page_bytes = os.sysconf('SC_PAGE_SIZE')

    def inspect(self, sample, *, cgroup_removed=False):
        triggers = []

        def check(metric, value, threshold, comparison):
            triggers.append(dict(metric=metric, observed=value, threshold=threshold, comparison=comparison))

        old = self.previous
        self.previous = sample
        try:
            current_host = sample['host']
            available = current_host['host_available_bytes']
            psi = current_host['memory_psi_avg10']
            if available < POLICY.minimum_host_available_bytes:
                check('host_available_bytes', available, POLICY.minimum_host_available_bytes, '<')
            if psi >= POLICY.maximum_psi_avg10:
                check('memory_psi_avg10', psi, POLICY.maximum_psi_avg10, '>=')
            for kind in ('some', 'full'):
                value = sample['global_pressure'][kind]['avg10']
                if value >= POLICY.maximum_psi_avg10 and psi < POLICY.maximum_psi_avg10:
                    check(f'global_psi_{kind}_avg10', value, POLICY.maximum_psi_avg10, '>=')
            deltas = host._delta(old['host'], current_host) if old else {}
            for key in ('pswpin', 'pswpout', 'oom_kill'):
                if key in deltas:
                    check(key, deltas[key], 0, '!=')
            if sample['container_oom_killed'] is True:
                check('container_oom_killed', True, False, '!=')
            global_reclaim = max((deltas.get(key, 0) for key in DIRECT), default=0)
            if any(deltas.get(key, 0) < 0 for key in DIRECT):
                check('global_reclaim_counter_regressed', True, False, '!=')
            if cgroup_removed:
                # Docker acredita el cierre y el cgroup ya no existe. No se
                # concede una excepción pendiente sin poder confirmarla.
                if old is None or global_reclaim or self.pending:
                    check('missing_live_confirmation', True, False, '!=')
                return triggers, None

            events = sample['memory_events']
            for key in LIMIT_EVENTS:
                if events[key]:
                    check(f'memory.events.{key}', events[key], 0, '!=')
            swap = sample['memory_swap_current']
            if swap:
                check('memory.swap.current', swap, 0, '!=')
            local = sample['local_pressure']
            before_local = old['local_pressure'] if old else None
            elapsed_ns = current_host['monotonic_ns'] - old['host']['monotonic_ns'] if old else 0
            if not (type(sample['memory_current']) is int and sample['memory_current'] >= 0
                    and type(swap) is int and swap >= 0
                    and type(sample['container_oom_killed']) is bool
                    and all(type(events[k]) is int and events[k] >= 0 for k in LIMIT_EVENTS)
                    and (old is None or 0 < elapsed_ns <= RECLAIM_LIMITS['interval_ns'])):
                check('telemetry_invalid_or_late', True, False, '!=')
            for kind in ('some', 'full'):
                value = local[kind]['avg10']
                stall_us = local[kind]['total_us'] - (before_local[kind]['total_us'] if old else 0)
                if value >= POLICY.maximum_psi_avg10:
                    check(f'local_psi_{kind}_avg10', value, POLICY.maximum_psi_avg10, '>=')
                if not 0 <= stall_us <= RECLAIM_LIMITS['local_stall_us']:
                    check(f'local_psi_{kind}_stall_us', stall_us, [0, RECLAIM_LIMITS['local_stall_us']], 'outside')

            local_deltas = [sample['local_reclaim'][k] - (old['local_reclaim'][k] if old else 0)
                            for k in DIRECT]
            if min(local_deltas) < 0:
                check('local_reclaim_counter_regressed', True, False, '!=')
            local_reclaim = max(local_deltas)
        except (KeyError, TypeError, ValueError):
            check('telemetry_incomplete', True, False, '!=')
            return triggers, None

        for metric, pages, limit in (
            ('global_reclaim_bytes', global_reclaim, RECLAIM_LIMITS['global_bytes']),
            ('local_reclaim_bytes', local_reclaim, RECLAIM_LIMITS['local_bytes']),
        ):
            size = pages * self.page_bytes
            if size > limit:
                check(metric, size, limit, '>')
        if global_reclaim or local_reclaim:
            if available < RECLAIM_LIMITS['min_available']:
                check('reclaim_available_bytes', available, RECLAIM_LIMITS['min_available'], '<')
            if self.warned or old is None:
                check('reclaim_consecutive' if self.pending else 'reclaim_without_budget',
                      True, False, '!=')
            if not triggers:
                self.warned = self.pending = True
                return [], dict(event='isolated_reclaim_pending', global_pages=global_reclaim,
                                local_pages=local_reclaim, global_deltas={k:deltas.get(k, 0) for k in DIRECT},
                                local_deltas=dict(zip(DIRECT, local_deltas)))
        self.pending = False
        return triggers, None


def check_expected(expected):
    inp = expected['input']
    stage = expected['stage']
    sid = expected['session_id']
    op = TypeAdapter(OperationId).validate_python(expected['operation_id'])
    require(expected['contract_version'] == OPERATION and expected['mode'] == 'real'
            and expected['component'] == 'crosstext2loc' and expected['ground_truth_used'] is False
            and re.fullmatch(r'dq-iterative-[0-9a-f-]{36}', sid) and stage in ('E0','E1','E2','E3')
            and expected['model'] == CT2L_IDENTITY and expected['model_revision'] == CT2L_IDENTITY['cvg_commit']
            and expected['policy_sha256'] == POLICY_SHA256 and expected['configuration_sha256'] == sha(CONFIG)
            and inp['query_id'] == f'{sid}-{stage}' and inp['language'] == 'en'
            and inp['gallery_ids'] == ['madrid-50m'] and type(inp['k']) is int and inp['k'] == 253
            and isinstance(inp['text'], str) and 0 < len(inp['text'].strip()) <= 2400
            and inp['text_sha256'] == digest_text(inp['text']) and expected['input_sha256'] == digest(inp)
            and all(HEX_RE.fullmatch(inp[k]) for k in ('qwen_terminal_sha256', 'interpretation_sha256',
                'accumulated_description_sha256', 'description_sha256', 'candidate_set_sha256')),
            'operación CT2L no compatible con la ronda Qwen supervisada')
    return op


def launch_plan(expected, *, files, image_id):
    op = check_expected(expected)
    require(image_id == IMAGE_ID and files['runtime'] == expected['configuration_sha256']
            and all(HEX_RE.fullmatch(value) for value in files.values()), 'imagen/archivos CT2L divergentes')
    return dict(contract_version='atlas-dq-ct2l-one-shot-plan-v1', operation_sha256=digest(expected),
                **{k: expected[k] for k in ('session_id','stage','operation_id','mode','policy_sha256')},
                files=files, image_id=image_id, container_name=f'atlas-dq-ct2l-{op}',
                timeout_seconds=TIMEOUT, maximum_launches=1, retries=0)


class CT2LSupervisor(VisualSupervisor):
    """Reutiliza claim, diario, reconciliación y publicación de DQ53."""
    modes = ('real',)
    build_plan = staticmethod(launch_plan)

    @staticmethod
    def needs_arm(plan):
        return True

    def _observe(self, plan, identity, verdict):
        return {**super()._observe(plan, identity, verdict), 'contract_version': 'atlas-dq-ct2l-postflight-v1'}

    @staticmethod
    def _terminal(expected, verdict, observed, output):
        status, payload = verdict['status'], None
        if status == 'SUCCEEDED':
            status = 'FAILED'
            if observed['policy_compliant']:
                try:
                    envelope = read(output/'result.json')
                    require(envelope['operation_sha256'] == digest(expected), 'salida de otra consulta CT2L')
                    result = envelope['ranking']
                    projected = project_ct2l(expected, {'round_index': int(expected['stage'][1:])}, result)
                    validate_ranking(dict(projected, call_id=expected['operation_id'], candidate_count=253),
                                     call_id=expected['operation_id'],
                                     expected_candidate_set_sha256=expected['input']['candidate_set_sha256'])
                    payload, status = native_bytes(result), 'SUCCEEDED'
                except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError):
                    pass
        commit = dict(**{k: expected[k] for k in ('session_id','operation_id','configuration_sha256')},
                      operation_sha256=digest(expected), status=status, postflight_sha256=digest(observed),
                      result_sha256=file_digest(payload) if payload is not None else None)
        return from_ct2l_postflight(expected, commit=commit, postflight=observed, output_bytes=payload)


def target_paths(target):
    require(set(target) - {'loader'} == {'resource_root','clip','output'}
            and target.get('loader', 'legacy') in ('legacy', 'direct_mmap'), 'destino CT2L inválido')
    resource, clip, output = (Path(target[k]) for k in ('resource_root','clip','output'))
    require(all(p.is_absolute() and ':' not in str(p) and '\n' not in str(p) for p in (resource, clip, output))
            and resource.is_dir() and clip.is_file() and output.parent.is_dir(), 'rutas CT2L inválidas')
    return resource, clip, output


def asset_hashes(expected, target):
    resource, clip, _ = target_paths(target)
    cfg = read(CONFIG)
    model, gallery = cfg['model'], cfg['galleries']['madrid-50m']
    files = dict(runtime=CONFIG, region=REGION, worker=WORKER, adapter=Path(__file__), stage_lease=LEASE_CODE,
        lifecycle=ROOT/'research/dq_pilot53_supervisor.py', host=host.HOST_CODE,
        validator=ROOT/'research/ct2l_supervisor_v3.py',
        retrieval=ROOT/'src/tfg_phase0/crosstext2loc_runtime.py', port=ROOT/'research/dq_pilot_real_adapters_v1.py',
        checkpoint=resource/model['checkpoint'], clip=clip, utils=resource/model['cvg_text_root']/'utils.py',
        catalog=resource/gallery['catalog_manifest'], selection=resource/gallery['selection'],
        visual=resource/gallery['visual_bundle']/'manifest.json', embedding=resource/gallery['embedding_bundle']/'manifest.json')
    hashes = {k: sha(path) for k, path in files.items()}
    inp = expected['input']
    ids = [row['candidate_id'] for row in read(files['catalog'])['candidates']]
    require(len(ids) == len(set(ids)) == 253 and digest(sorted(ids)) == inp['candidate_set_sha256']
            and hashes['checkpoint'] == CT2L_IDENTITY['checkpoint_sha256'] and hashes['clip'] == CT2L_IDENTITY['clip_sha256']
            and read(files['visual'])['visual_dataset_id'] == inp['visual_dataset_id']
            and read(files['embedding'])['embedding_dataset_id'] == inp['embedding_dataset_id'], 'recursos CT2L divergentes')
    return dict(hashes, targets=digest(target), reclaim_policy=digest(RECLAIM_LIMITS))


class DockerCT2LPort:
    def __init__(self, expected, plan, target, *, lease, fetch_expected):
        self.expected, self.plan, self.target = expected, plan, target
        self.resource, self.clip, self.output = target_paths(target)
        self.lease, self.fetch_expected = lease, fetch_expected

    def _live(self):
        require(self.fetch_expected() == self.expected, 'FastAPI no confirma la operación CT2L vigente')

    def preflight(self, plan):
        self._live()
        require(asset_hashes(self.expected, self.target) == plan['files'], 'archivos del paquete CT2L divergentes')
        require(host.command('docker', 'image', 'inspect', plan['image_id'], '--format', '{{.Id}} {{.Architecture}}').strip()
                == f"{plan['image_id']} arm64" and (host.CGROUPS/'cgroup.controllers').is_file(), 'imagen/cgroup CT2L no verificables')
        require(host._other_pipeline_absent() and not host.ollama_models(), 'otro proceso del pipeline u Ollama activo')
        return dict(host._stable(self.output.parent), exclusive_pipeline_checked=True,
                    expected_operation_sha256=digest(self.fetch_expected()), verified_plan_sha256=digest(plan))

    def _create_command(self):
        p = self.plan
        return ['docker','create','--name',p['container_name'],'--label',f"atlas.dq.operation-sha256={p['operation_sha256']}",
                '--pull','never','--gpus','all','--restart','no','--network','none','--read-only',
                '--user',f'{os.getuid()}:{os.getgid()}',
                '--tmpfs','/tmp:rw,noexec,nosuid,size=1g','-e','HOME=/tmp','-e','HF_HOME=/tmp/huggingface',
                '-e','HF_HUB_OFFLINE=1','-e','TRANSFORMERS_OFFLINE=1',*git_environment(),
                '-v',f'{ROOT}:/workspace/project:ro','-v',f'{self.resource}:/workspace/resources:ro',
                '-v',f'{self.clip}:/models/ViT-L-14-336px.pt:ro','-v',f'{self.output}:/run-output:rw',
                '-w','/workspace/project','--entrypoint','python',p['image_id'],'-IB','-c',GATE,
                str(p['timeout_seconds']),'/workspace/project/scripts/dq_supervised_ct2l_worker.py',
                self.plan['files']['utils'], self.plan['operation_sha256'], self.target.get('loader', 'legacy')]

    def _inspect(self, cid):
        [doc] = json.loads(host.command('docker', 'inspect', '--type', 'container', cid))
        p = self.plan
        require(doc['Id'] == cid and doc['Name'] == f"/{p['container_name']}" and doc['Image'] == p['image_id']
                and doc['Config']['Labels']['atlas.dq.operation-sha256'] == p['operation_sha256'], 'contenedor CT2L ajeno')
        return doc

    def start(self, plan):
        owner = read(self.lease.owner)
        require(self.lease.host and plan == self.plan and owner['operation_sha256'] == plan['operation_sha256']
                and owner['mode'] == 'real' and owner['component'] == 'crosstext2loc', 'sin lease CT2L propio')
        self._live()
        require(host._other_pipeline_absent() and not host.ollama_models() and not host._cuda_pids(), 'host ocupado antes del inicio')
        self.output.mkdir(mode=0o700)
        publish(self.output/'expected.json', native_bytes(self.expected))
        cid = host.command(*self._create_command(), timeout=15).strip()
        require(HEX_RE.fullmatch(cid) and self._inspect(cid)['State']['Status'] == 'created', 'container CT2L no identificado')
        host.command('docker', 'start', cid, timeout=15)
        state = self._inspect(cid)['State']
        require(state['Running'] is True and state['Restarting'] is False and state['Pid'] > 0, 'proceso CT2L sin identidad viva')
        identity = dict(container_id=cid, container_name=plan['container_name'], image_id=plan['image_id'],
                        pid=state['Pid'], cgroup_path=host._cgroup(state['Pid']), operation_sha256=plan['operation_sha256'])
        _owned(plan, identity)
        return identity

    def arm(self, identity):
        _owned(self.plan, identity)
        self._live()
        record = read(self.lease.owner)
        require(record['operation_sha256'] == identity['operation_sha256']
                and read(self.lease.root/f"{identity['operation_sha256']}.execution.json") == dict(
                    lease_id=record['lease_id'], execution_id=identity['container_id'], cgroup_path=identity['cgroup_path'])
                and self._inspect(identity['container_id'])['State']['Pid'] == identity['pid'], 'armado CT2L sin identidad durable')
        publish(self.output/'armed', native_bytes(identity))

    def _diagnostic_sample(self, identity, state, sample, started):
        group = host.CGROUPS/identity['cgroup_path'].lstrip('/')
        def probe(fn, path, *args):
            try:
                return fn(path, *args)
            except (OSError, ValueError, KeyError):
                return None

        local_stats = probe(host._counters, group/'memory.stat', set()) or {}
        now = datetime.now(timezone.utc)
        container_started = state.get('StartedAt')
        try:
            container_elapsed = (now - datetime.fromisoformat(container_started)).total_seconds()
        except (TypeError, ValueError):
            container_elapsed = None
        return dict(
            utc=now.isoformat(),
            elapsed_seconds=time.monotonic()-started,
            container_started_at=container_started,
            seconds_since_container_start=container_elapsed,
            container_status=state['Status'],
            container_oom_killed=state.get('OOMKilled'),
            worker_phase=probe(read, self.output/'phase.json'),
            host=sample,
            global_pressure=probe(host._pressure, Path('/proc/pressure/memory')),
            local_pressure=probe(host._pressure, group/'memory.pressure'),
            memory_current=probe(lambda p: int(p.read_text()), group/'memory.current'),
            memory_swap_current=probe(lambda p: int(p.read_text()), group/'memory.swap.current'),
            memory_events=probe(host._counters, group/'memory.events', set()),
            local_reclaim={k:v for k,v in local_stats.items() if k.startswith(('pgscan', 'pgsteal'))},
        )

    def wait(self, identity, *, timeout):
        started = time.monotonic()
        deadline = started + timeout
        recent = deque(maxlen=16)
        warnings = []
        guard = CT2LMemoryGuard()
        triggers = []
        try:
            while time.monotonic() < deadline:
                state = self._inspect(identity['container_id'])['State']
                sample = host._sample(identity['cgroup_path'])
                diagnostic = self._diagnostic_sample(identity, state, sample, started)
                group = host.CGROUPS/identity['cgroup_path'].lstrip('/')
                removed = (state['Status'] == 'exited' and state['Pid'] == 0
                           and state['Running'] is False and not group.exists())
                triggers, warning = guard.inspect(diagnostic, cgroup_removed=removed)
                recent.append(diagnostic)
                if warning:
                    warnings.append(dict(**warning, utc=diagnostic['utc']))
                if triggers:
                    return dict(status='STOPPED_MEMORY', stop_reason='host_resource_guard',
                                triggers=triggers, triggering_sample=recent[-1])
                if sample['cuda'] or sample['ollama']:
                    return dict(status='FAILED', stop_reason='foreign_cuda_or_ollama')
                if state['Status'] == 'exited':
                    if state['ExitCode'] == 124:
                        raise TimeoutError
                    return dict(status='SUCCEEDED' if state['ExitCode'] == 0 else 'FAILED',
                                stop_reason=None, monitor_verified=True)
                time.sleep(1)
            raise TimeoutError
        finally:
            try:
                publish(self.output/'monitor.json', native_bytes(dict(samples=list(recent), warnings=warnings, triggers=triggers)))
            except (OSError, ValueError):
                pass

    def stop(self, identity):
        _owned(self.plan, identity)
        cid = identity['container_id']
        if self._inspect(cid)['State']['Running'] is True:
            host.command('docker', 'stop', '--time', '5', cid, timeout=15)

    def postflight(self, identity):
        snap = host._stable(self.output.parent)
        return container_observation(self.plan, identity, inspect=self._inspect(identity['container_id']),
                                     cgroup_root=host.CGROUPS, host_snapshot=snap)
