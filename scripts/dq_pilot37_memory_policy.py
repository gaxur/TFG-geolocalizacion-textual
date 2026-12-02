"""Política B E0 v1: estado privado por operación, sin accesos al sistema/GPU.

PSI avg10 se expresa en PORCENTAJE. Totales en microsegundos y reloj en ns:
percent = 100 * delta_total_us / (delta_monotonic_ns / 1000).
Se usan extremos muestreados dentro de los últimos 10 s, sin interpolación.
"""
import copy
from datetime import datetime
import math
from pathlib import Path

from scripts.dq_pilot32_e0_contract import RESOURCES, LIMITS, digest, equal, require

VERSION = 'dq-pilot37-qwen-e0-memory-policy-b-v1'
WINDOW_NS = 10_000_000_000
DEFAULT_POLICY = 'A'
RECLAIM = ('pgscan_direct', 'pgsteal_direct')
SWAP = ('pswpin', 'pswpout')
COUNTERS = (*RECLAIM, *SWAP, 'oom_kill')


def binding():
    """Identidad exacta que deberá quedar vinculada al plan y su autorización."""
    return dict(id='B', version=VERSION, module_sha256=digest(Path(__file__).read_bytes()),
                window_ns=WINDOW_NS, psi_percent=RESOURCES['max_psi_avg10'],
                min_available_kib=RESOURCES['min_available_kib'],
                max_worker_rss_kib=RESOURCES['max_worker_rss_kib'],
                timeout_seconds=LIMITS['timeout_seconds'], global_swap_tolerance_pages=0)


def authorize_selection(plan, selection=DEFAULT_POLICY):
    require(selection in ('A', 'B'), 'política de memoria desconocida')
    expected = 'B' if 'memory_policy' in plan else 'A'
    require(selection == expected, 'política seleccionada no vinculada al plan autorizado')
    if selection == 'B':
        equal(plan['memory_policy'], binding(), 'identidad/configuración de política B')


def numeric(value, *, integer=False):
    require(not isinstance(value, bool) and isinstance(value, (int, float))
            and math.isfinite(value) and value >= 0
            and (not integer or isinstance(value, int)), 'métrica inválida')
    return value


def pressure(scope):
    return {kind: {key: numeric(scope[kind][key], integer=key == 'total')
                   for key in ('avg10', 'avg60', 'avg300', 'total')}
            for kind in ('some', 'full')}


def normalize(raw):
    require(isinstance(raw['errors'],list), 'estado de telemetría ausente')
    require(not raw['errors'], 'fallo de telemetría obligatoria')
    stamp = raw['timestamp']
    require(datetime.fromisoformat(stamp['utc']).utcoffset().total_seconds() == 0,
            'timestamp no UTC')
    p = dict(ns=numeric(stamp['monotonic_ns'], integer=True), utc=stamp['utc'],
             phase=raw['phase'], container_id=raw['container_id'], pid=raw['worker_pid'],
             available=numeric(raw['available_kib'], integer=True),
             rss=numeric(raw['worker_rss_kib'], integer=True),
             counters={k: numeric(raw['counters'][k], integer=True) for k in COUNTERS},
             psi=pressure(raw['host']['psi']), cgroup=None)
    require(isinstance(raw['ollama'], bool), 'estado Ollama ausente/inválido')
    require(isinstance(raw['cuda_pids'], list) and all(isinstance(pid, int) and not isinstance(pid, bool)
            and pid > 0 for pid in raw['cuda_pids']), 'estado CUDA inválido')
    p.update(ollama=raw['ollama'], cuda_pids=raw['cuda_pids'])
    require(numeric(raw['timestamp_end']['monotonic_ns'], integer=True) >= p['ns'],
            'fin de muestra anterior al inicio')
    group = raw['cgroup']
    require(isinstance(group['available'],bool) and isinstance(group['errors'],list), 'estado cgroup inválido')
    require(not group['errors'], 'fallo de lectura cgroup')
    if group['available']:
        m = group['metrics']
        require(isinstance(group['path'], str) and group['path'], 'identidad cgroup ausente')
        p['cgroup'] = dict(path=group['path'], swap=numeric(m['memory.swap.current'], integer=True),
            counters={k: numeric(m['memory.stat'][k], integer=True) for k in (*RECLAIM, *SWAP)},
            events={k: numeric(m['memory.events'][k], integer=True) for k in ('oom', 'oom_kill')},
            psi=pressure(m['memory.pressure']))
    return p


class PolicyStop(ValueError):
    pass


class PolicyB:
    def __init__(self, baseline, *, start_ns, container_id):
        self.baseline = normalize(baseline)
        self.start_ns = numeric(start_ns, integer=True)
        self.container_id = container_id
        self.previous = None
        self.history = []
        self.episodes = []
        self.active = None
        self.stopped = None
        self.decisions = []

    def recent(self, point, *, group=False):
        scope = point['cgroup']['psi'] if group else point['psi']
        history = [p for p in self.history if p['ns'] >= point['ns']-WINDOW_NS
                   and (not group or p['cgroup'] and p['cgroup']['path'] == point['cgroup']['path'])]
        if not history:
            return None
        ref = history[0]
        old = ref['cgroup']['psi'] if group else ref['psi']
        elapsed = (point['ns']-ref['ns'])/1000
        require(elapsed > 0, 'ventana PSI sin tiempo positivo')
        delta = {k: scope[k]['total']-old[k]['total'] for k in ('some','full')}
        require(min(delta.values()) >= 0, 'contador PSI reiniciado')
        return dict(reference_utc=ref['utc'], elapsed_us=elapsed, delta_total_us=delta,
                    percent={k: delta[k]*100/elapsed for k in delta})

    def _check(self, p, raw, *, postflight=False):
        previous = self.previous or self.baseline
        require(p['ns'] > previous['ns'], 'muestras no monotónicas')
        require(p['container_id'] == self.container_id, 'identidad de contenedor distinta')
        if not postflight:
            require(p['ns'] >= self.start_ns, 'muestra anterior al inicio de operación')
            require(p['ns']-self.start_ns < LIMITS['timeout_seconds']*10**9, 'timeout E0')
            require(p['phase'] == 'container_running' and isinstance(p['pid'], int)
                    and not isinstance(p['pid'],bool) and p['pid'] > 0,
                    'identidad/fase del worker inválida')
            if self.previous and self.previous['pid']:
                equal(p['pid'], self.previous['pid'], 'PID del worker')
        else:
            require(p['phase'] == 'postflight' and p['pid'] is None, 'worker aún activo en postflight')
        require(p['available'] >= RESOURCES['min_available_kib'], 'memoria disponible insuficiente')
        require(p['rss'] <= RESOURCES['max_worker_rss_kib'], 'RSS excedido')
        require(not p['ollama'], 'Ollama residente')
        require(set(p['cuda_pids']) <= ({p['pid']} if p['pid'] else set()), 'CUDA ajena o residual')
        delta = {k: p['counters'][k]-previous['counters'][k] for k in COUNTERS}
        require(min(delta.values()) >= 0, 'contador global reiniciado')
        require(all(p['counters'][k] >= self.baseline['counters'][k] for k in COUNTERS), 'contador global reiniciado')
        require(p['counters']['oom_kill'] == self.baseline['counters']['oom_kill'], 'OOM global')
        require(all(p['counters'][k] == self.baseline['counters'][k] for k in SWAP), 'swap global')
        scopes = [p['psi']]
        g, old = p['cgroup'], previous['cgroup']
        if g:
            if old:
                equal(g['path'], old['path'], 'identidad de cgroup')
                for family in ('counters', 'events'):
                    require(all(g[family][k] >= old[family][k] for k in g[family]), 'contador cgroup reiniciado')
            # Cgroup privado creado para esta operación: referencia de nacimiento 0.
            # Nunca establecer como benigno un primer contador ya positivo.
            require(not any(g['events'].values()), 'OOM cgroup')
            require(not any(g['counters'].values()) and g['swap'] == 0, 'reclaim o swap cgroup')
            scopes.append(g['psi'])
        for scope in scopes:
            require(max(scope[k]['avg10'] for k in ('some','full')) < RESOURCES['max_psi_avg10'], 'PSI avg10 excedido')
        for scope, ref in ((p['psi'], previous['psi']), (g['psi'] if g else None, old['psi'] if old else None)):
            if scope and ref:
                require(all(scope[k]['total'] >= ref[k]['total'] for k in ('some','full')), 'PSI total reiniciado')
        recent = self.recent(p)
        cg_recent = self.recent(p, group=True) if g else None
        for window in (recent, cg_recent):
            if window:
                require(max(window['percent'].values()) < RESOURCES['max_psi_avg10'], 'PSI reciente excedido')
        if self.active is not None and p['ns']-self.active['started_ns'] >= WINDOW_NS:
            self.active.update(status='CLOSED_QUIET_WINDOW', closed_ns=p['ns'], closed_utc=p['utc'])
            self.active = None
        if any(delta[k] > 0 for k in RECLAIM):
            require(not postflight and g is not None and cg_recent is not None,
                    'reclaim global sin referencia cgroup viva')
            require(self.active is None, 'segundo reclaim global dentro de 10 segundos')
            self.active = dict(number=len(self.episodes)+1, started_ns=p['ns'], started_utc=p['utc'],
                status='WATCHING', deltas=delta, metrics=copy.deepcopy(raw))
            self.episodes.append(self.active)
        outcome = dict(decision='WATCH_GLOBAL_RECLAIM' if self.active else 'CONTINUE',
                       utc=p['utc'], monotonic_ns=p['ns'], deltas=delta,
                       recent_host_psi=recent, recent_cgroup_psi=cg_recent)
        self.previous = p
        self.history = [x for x in self.history if x['ns'] >= p['ns']-WINDOW_NS] + [p]
        return outcome

    def evaluate(self, raw, *, postflight=False):
        if self.stopped:
            raise PolicyStop(self.stopped['reason'])
        try:
            p = normalize(raw)
            outcome = self._check(p, raw, postflight=postflight)
        except (KeyError, TypeError, ValueError, AttributeError, IndexError) as error:
            self.stopped = dict(reason=str(error), sample=copy.deepcopy(raw))
            if self.active:
                self.active.update(status='STOPPED_POLICY', stop_reason=str(error))
            self.decisions.append(dict(decision='STOP', reason=str(error)))
            raise PolicyStop(str(error)) from error
        self.decisions.append(outcome)
        if postflight and self.active:
            self.active.update(status='CLOSED_WORKER_TERMINATED', closed_ns=p['ns'], closed_utc=p['utc'])
            self.active = None
        return outcome

    def report(self):
        return copy.deepcopy(dict(version=VERSION, episodes=self.episodes, stopped=self.stopped,
                                  decisions=self.decisions, has_memory_warning=bool(self.episodes)))

    def abort(self,reason,raw=None):
        """Latch también para timeout/fallo externo al lector de muestras."""
        if self.stopped is None:
            self.stopped = dict(reason=str(reason),sample=copy.deepcopy(raw))
            self.decisions.append(dict(decision='STOP',reason=str(reason)))
            if self.active:
                self.active.update(status='STOPPED_POLICY',stop_reason=str(reason))
