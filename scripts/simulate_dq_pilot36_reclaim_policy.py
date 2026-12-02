"""Comparación CPU de una PROPUESTA, nunca un gate del runtime ni un lanzador.

Lee telemetría existente. No importa Torch, llama Docker o crea autorizaciones.
Las continuaciones sintéticas se etiquetan y no son evidencia de inferencia.
"""
import argparse
import copy
import csv
import hashlib
import json
import math
from pathlib import Path

from scripts.dq_pilot32_e0_contract import RESOURCES, LIMITS

VERSION = 'dq-pilot36-reclaim-policy-simulation-v1'
WINDOW_NS = 10 * 10**9  # Misma escala temporal que PSI avg10; no tasa de páginas nueva.
COUNTERS = ('pgscan_direct', 'pgsteal_direct', 'pswpin', 'pswpout', 'oom_kill')
RECLAIM = ('pgscan_direct', 'pgsteal_direct')


def normalize(raw):
    """No convertir lecturas ausentes en cero: una muestra incompleta se rechaza."""
    point = dict(utc=raw['timestamp']['utc'], ns=raw['timestamp']['monotonic_ns'],
                 phase=raw['phase'], available_kib=raw['available_kib'],
                 rss_kib=raw['worker_rss_kib'], pid=raw['worker_pid'],
                 cuda_pids=raw['cuda_pids'], ollama=raw['ollama'], errors=raw['errors'],
                 counters={k: raw['counters'][k] for k in COUNTERS},
                 psi=copy.deepcopy(raw['host']['psi']), cgroup=None)
    group = raw['cgroup']
    if group['available']:
        m = group['metrics']
        point['cgroup'] = dict(path=group['path'], errors=group['errors'],
            swap_bytes=m['memory.swap.current'],
            stat={k: m['memory.stat'][k] for k in COUNTERS if k != 'oom_kill'},
            events={k: m['memory.events'][k] for k in ('oom', 'oom_kill')},
            psi=copy.deepcopy(m['memory.pressure']))
    elif group['errors']:
        point['cgroup_unavailable_errors'] = group['errors']
    return point


def numbers(point):
    values = [point['ns'], point['available_kib'], point['rss_kib'], *point['counters'].values()]
    scopes = [point['psi']]
    if point['cgroup'] is not None:
        g = point['cgroup']
        values += [g['swap_bytes'], *g['stat'].values(), *g['events'].values()]
        scopes += [g['psi']]
    for scope in scopes:
        for kind in ('some', 'full'):
            values += [scope[kind][k] for k in ('avg10', 'avg60', 'avg300', 'total')]
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
           or v < 0 for v in values):
        raise ValueError('telemetría numérica inválida')


def common(point, baseline, previous, start_ns):
    numbers(point)
    numbers(baseline)
    if point['errors'] or baseline['errors']:
        return 'MISSING_TELEMETRY'
    if previous and point['ns'] <= previous['ns']:
        return 'NON_MONOTONIC_TELEMETRY'
    if point['ns'] - start_ns >= LIMITS['timeout_seconds'] * 10**9:
        return 'TIMEOUT'
    if point['available_kib'] < RESOURCES['min_available_kib']:
        return 'INSUFFICIENT_MEMORY'
    if max(point['psi'][k]['avg10'] for k in ('some', 'full')) >= RESOURCES['max_psi_avg10']:
        return 'HOST_PSI_AVG10'
    if point['rss_kib'] > RESOURCES['max_worker_rss_kib']:
        return 'RSS_EXCEEDED'
    if point['ollama']:
        return 'OLLAMA_RESIDENT'
    if set(point['cuda_pids']) - ({point['pid']} if point['pid'] else set()):
        return 'FOREIGN_CUDA'
    if any(point['counters'][k] < baseline['counters'][k] for k in COUNTERS):
        return 'COUNTER_RESET'
    if previous and any(point['counters'][k] < previous['counters'][k] for k in COUNTERS):
        return 'COUNTER_RESET'
    return None


def strict(point, baseline, previous, start_ns):
    reason = common(point, baseline, previous, start_ns)
    if not reason and point['counters'] != baseline['counters']:
        reason = 'GLOBAL_COUNTER_DIVERGENCE'
    return dict(decision='STOP' if reason else 'CONTINUE', reason=reason)


class Proposed:
    """Solo simulación B. El runtime mantiene A sin cambios.

    Un incremento global de reclaim sin corroboración produce WATCH; otro
    incremento en la ventana de 10 s produce STOP. No hay cupo de páginas
    extrapolado de las 67 observadas ni supuesta calibración de seguridad.
    """
    def __init__(self):
        self.history = []
        self.first_reclaim_ns = None

    def rolling_psi(self, point, group=False):
        scope = point['cgroup']['psi'] if group else point['psi']
        candidates = [p for p in self.history if p['ns'] >= point['ns'] - WINDOW_NS
                      and (not group or p['cgroup'] is not None
                           and p['cgroup']['path'] == point['cgroup']['path'])]
        if not candidates:
            return None  # Ventana no formada: no presentar ausencia como presión cero.
        reference = candidates[0]
        previous = reference['cgroup']['psi'] if group else reference['psi']
        elapsed_us = (point['ns'] - reference['ns']) / 1000
        changes = [scope[k]['total'] - previous[k]['total'] for k in ('some', 'full')]
        if min(changes) < 0 or elapsed_us <= 0:
            raise ValueError('PSI total/tiempo reiniciado')
        return max(changes) * 100 / elapsed_us

    def evaluate(self, point, baseline, previous, start_ns):
        reason = common(point, baseline, previous, start_ns)
        reference = previous or baseline
        if not reason and point['counters']['oom_kill'] > baseline['counters']['oom_kill']:
            reason = 'GLOBAL_OOM'
        if not reason and any(point['counters'][k] > baseline['counters'][k] for k in ('pswpin', 'pswpout')):
            reason = 'GLOBAL_SWAP_IO'  # No se propone tolerancia de swap.
        g, old = point['cgroup'], reference['cgroup']
        if not reason and g is not None:
            if g['errors']:
                reason = 'CGROUP_TELEMETRY_ERROR'
            elif any(g['events'].values()):
                reason = 'CGROUP_OOM'
            elif any(g['stat'][k] for k in (*RECLAIM, 'pswpin', 'pswpout')) or g['swap_bytes']:
                reason = 'CGROUP_RECLAIM_OR_SWAP'
            elif old and old['path'] != g['path']:
                reason = 'CGROUP_IDENTITY_CHANGED'
            elif max(g['psi'][k]['avg10'] for k in ('some', 'full')) >= RESOURCES['max_psi_avg10']:
                reason = 'CGROUP_PSI_AVG10'
        if not reason and previous:
            if any(point['psi'][k]['total'] < previous['psi'][k]['total'] for k in ('some', 'full')):
                reason = 'PSI_COUNTER_RESET'
        rolling = self.rolling_psi(point) if not reason else None
        cg_rolling = self.rolling_psi(point, group=True) if not reason and g else None
        recent = [v for v in (rolling, cg_rolling) if v is not None]
        if not reason and recent and max(recent) >= RESOURCES['max_psi_avg10']:
            reason = 'RECENT_PSI_TOTAL_PRESSURE'
        changed = any(point['counters'][k] > reference['counters'][k] for k in RECLAIM)
        decision = 'CONTINUE'
        if not reason and self.first_reclaim_ns is not None and point['ns'] - self.first_reclaim_ns >= WINDOW_NS:
            self.first_reclaim_ns = None
        if not reason and changed:
            if point['phase'] != 'container_running' or g is None or cg_rolling is None:
                reason = 'GLOBAL_RECLAIM_WITHOUT_LIVE_CGROUP'
            elif self.first_reclaim_ns is not None:
                reason = 'REPEATED_GLOBAL_RECLAIM'
            else:
                self.first_reclaim_ns = point['ns']
        if not reason and self.first_reclaim_ns is not None:
            decision = 'WATCH_GLOBAL_RECLAIM'
        self.history.append(point)
        return dict(decision='STOP' if reason else decision, reason=reason,
                    recent_host_psi_percent=rolling, recent_cgroup_psi_percent=cg_rolling)


def replay(raw_points, baseline, policy, start_ns=None):
    start_ns = start_ns if start_ns is not None else raw_points[0]['timestamp']['monotonic_ns']
    baseline = normalize(baseline)
    previous = None
    b = Proposed()
    decisions = []
    for index, raw in enumerate(raw_points):
        try:
            point = normalize(raw)
            outcome = strict(point, baseline, previous, start_ns) if policy == 'A' else b.evaluate(
                point, baseline, previous, start_ns)
            previous = point
        except (KeyError, TypeError, ValueError, IndexError) as error:
            outcome = dict(decision='STOP', reason='MISSING_OR_INVALID_TELEMETRY', error=str(error))
        decisions.append(dict(index=index, utc=raw.get('timestamp', {}).get('utc'), **outcome))
        if outcome['decision'] == 'STOP':
            break
    return decisions


def scenarios(telemetry):
    """Todas las mutaciones son escenarios CPU, nunca eventos observados."""
    prefix = copy.deepcopy(telemetry['during'])
    before, bad = prefix[-2], prefix[-1]
    good = copy.deepcopy(before)
    good['timestamp'] = copy.deepcopy(bad['timestamp'])
    good['timestamp_end'] = copy.deepcopy(bad['timestamp_end'])
    result = {'real_censored_trace': dict(synthetic=False, points=prefix)}
    result['isolated_then_quiet'] = dict(synthetic=True, points=copy.deepcopy(prefix))
    # No fingir que una sola muestra tras una laguna de 10 s prueba estabilidad.
    for step in range(1, 21):
        quiet = copy.deepcopy(bad)
        quiet['timestamp']['monotonic_ns'] += step * 500_000_000
        quiet['timestamp_end']['monotonic_ns'] += step * 500_000_000
        quiet['timestamp']['utc'] = f'SYNTHETIC_OFFSET_PLUS_{step / 2}_SECONDS'
        quiet['timestamp_end']['utc'] = quiet['timestamp']['utc'] + '_READ_END'
        result['isolated_then_quiet']['points'].append(quiet)
    repeated = copy.deepcopy(bad)
    repeated['timestamp']['monotonic_ns'] = bad['timestamp']['monotonic_ns'] + 550_000_000
    repeated['timestamp_end']['monotonic_ns'] += 550_000_000
    repeated['timestamp']['utc'] = 'SYNTHETIC_OFFSET_PLUS_0_55_SECONDS'
    repeated['timestamp_end']['utc'] = repeated['timestamp']['utc'] + '_READ_END'
    for k in RECLAIM:
        repeated['counters'][k] += 67
    result['sustained_reclaim'] = dict(synthetic=True, points=copy.deepcopy(prefix) + [repeated])
    mutations = {
        'cgroup_reclaim': lambda p: p['cgroup']['metrics']['memory.stat'].__setitem__('pgscan_direct', 1),
        'host_psi_some': lambda p: p['host']['psi']['some'].__setitem__('avg10', RESOURCES['max_psi_avg10']),
        'host_psi_full': lambda p: p['host']['psi']['full'].__setitem__('avg10', RESOURCES['max_psi_avg10']),
        'cgroup_psi': lambda p: p['cgroup']['metrics']['memory.pressure']['full'].__setitem__('avg10', RESOURCES['max_psi_avg10']),
        'swap_in': lambda p: p['counters'].__setitem__('pswpin', p['counters']['pswpin'] + 1),
        'swap_out': lambda p: p['counters'].__setitem__('pswpout', p['counters']['pswpout'] + 1),
        'cgroup_swap': lambda p: p['cgroup']['metrics']['memory.stat'].__setitem__('pswpin', 1),
        'global_oom': lambda p: p['counters'].__setitem__('oom_kill', p['counters']['oom_kill'] + 1),
        'cgroup_oom': lambda p: p['cgroup']['metrics']['memory.events'].__setitem__('oom_kill', 1),
        'insufficient_memory': lambda p: p.__setitem__('available_kib', RESOURCES['min_available_kib'] - 1),
        'telemetry_failure': lambda p: p['errors'].append('SIMULATED_VMSTAT_READ_FAILURE'),
        'foreign_cuda': lambda p: p['cuda_pids'].append(p['worker_pid'] + 1),
        'timeout': lambda p: p['timestamp'].__setitem__('monotonic_ns', prefix[0]['timestamp']['monotonic_ns'] + LIMITS['timeout_seconds'] * 10**9),
    }
    for name, mutate in mutations.items():
        p = copy.deepcopy(good)
        mutate(p)
        result[name] = dict(synthetic=True, points=copy.deepcopy(prefix[:-1]) + [p])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--telemetry', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    payload = args.telemetry.read_bytes()
    t = json.loads(payload)
    args.output.mkdir(mode=0o700)  # No sobrescribir evidencia anterior.
    baseline = t['preflight'][0]
    cases = scenarios(t)
    results = {name: dict(synthetic=c['synthetic'], decisions={p: replay(c['points'], baseline, p)
               for p in ('A', 'B')}) for name, c in cases.items()}
    report = dict(contract_version=VERSION, status='PROPOSED_NOT_APPLIED', gpu_executed=False,
                  authorization_created=False, source_sha256=hashlib.sha256(payload).hexdigest(),
                  source_path=str(args.telemetry.resolve()), session_id=t['session_id'], attempt_id=t['attempt_id'],
                  policy=dict(recent_window_seconds=WINDOW_NS / 10**9, resources=RESOURCES, limits=LIMITS,
                              page_rate_threshold=None, swap_tolerance_pages=0,
                              exception='first uncorroborated global reclaim; repeat within 10s stops'),
                  results=results)
    (args.output/'policy-comparison.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    (args.output/'scenarios.cpu.json').write_text(json.dumps(cases, ensure_ascii=False)+'\n')
    with (args.output/'timeline.csv').open('w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['utc','monotonic_ns','phase','mem_available_gib','mem_free_gib','worker_rss_gib',
                         *COUNTERS,'psi_some_total_delta_us','psi_full_total_delta_us',
                         'cgroup_current_bytes','cgroup_scan_direct','cgroup_steal_direct','cgroup_swap_bytes'])
        for p in t['during']:
            cg = p['cgroup'].get('metrics', {})
            writer.writerow([p['timestamp']['utc'],p['timestamp']['monotonic_ns'],p['phase'],
                p['available_kib']/1048576,p['host']['meminfo_kib']['MemFree']/1048576,p['worker_rss_kib']/1048576,
                *[p['counters'][k]-baseline['counters'][k] for k in COUNTERS],
                *[p['host']['psi'][k]['total']-baseline['host']['psi'][k]['total'] for k in ('some','full')],
                cg.get('memory.current'),cg.get('memory.stat',{}).get('pgscan_direct'),
                cg.get('memory.stat',{}).get('pgsteal_direct'),cg.get('memory.swap.current')])
    print(json.dumps({n:{p:d['decisions'][p][-1]['decision'] for p in ('A','B')}
                      for n,d in results.items()}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
