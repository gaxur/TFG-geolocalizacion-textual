"""Telemetría pasiva v1. No define gates ni importa runtimes de modelos."""
from datetime import datetime, timezone
from pathlib import Path
import os
import time

COUNTERS = ('pswpin', 'pswpout', 'pgscan_direct', 'pgsteal_direct', 'oom_kill')
VERSION = 'dq-pilot34-memory-sample-v1'


class DeadlineExpired(TimeoutError):
    """Deadline de operación: no confundir con un fallo ordinario de lectura."""


def timestamp():
    return {'utc': datetime.now(timezone.utc).isoformat(), 'monotonic_ns': time.monotonic_ns()}


def psi(text):
    rows = {}
    for line in text.splitlines():
        name, *parts = line.split()
        rows[name] = {k: int(v) if k == 'total' else float(v)
                      for k, v in (item.split('=') for item in parts)}
    for kind in ('some', 'full'):
        for key in ('avg10', 'avg60', 'avg300', 'total'):
            rows[kind][key]  # No sustituir métricas ausentes por cero.
    return rows


def key_values(text):
    return {key: int(value) for key, value in (line.split() for line in text.splitlines())}


def cgroup(pid, proc_root, cgroup_root):
    result = {'scope': 'worker_cgroup', 'available': False, 'path': None, 'errors': [],
              'semantics': {'memory.swap.current': 'occupancy_bytes_not_swap_io',
                            'pgmajfault': 'major_faults_not_exclusively_swap',
                            'accounting': 'hierarchical_cgroup_not_exclusive_pid'}}
    if not pid:
        result['reason'] = 'no_live_worker_pid'
        return result
    try:
        lines = (proc_root / str(pid) / 'cgroup').read_text().splitlines()
        relative = next(line.split(':', 2)[2] for line in lines if line.startswith('0::'))
        root = cgroup_root.resolve()
        path = (root / relative.lstrip('/')).resolve()
        if not path.is_relative_to(root):
            raise ValueError('ruta cgroup fuera del mount')
        result['path'] = str(path)
    except DeadlineExpired:
        raise
    except (OSError, ValueError, StopIteration) as error:
        result['reason'] = 'cgroup_v2_unavailable'
        result['errors'].append(str(error))
        return result
    result['metrics'] = {}
    for name in ('memory.current', 'memory.swap.current', 'memory.max', 'memory.swap.max',
                 'memory.stat', 'memory.events', 'memory.events.local', 'memory.pressure'):
        try:
            text = (path / name).read_text().strip()
            if name == 'memory.pressure':
                value = psi(text)
            elif name in ('memory.stat', 'memory.events', 'memory.events.local'):
                value = key_values(text)
            else:
                value = text if text == 'max' else int(text)
            result['metrics'][name] = value
        except DeadlineExpired:
            raise
        except (OSError, ValueError, KeyError) as error:
            result['errors'].append(f'{name}: {error}')
    result['available'] = bool(result['metrics'])
    return result


def delta(current, reference):
    if reference is None:
        return {'available': False, 'reason': 'no_reference'}
    counters = current.get('counters', {})
    old = reference.get('counters', {})
    differences = {key: counters[key] - old[key] for key in COUNTERS
                   if isinstance(counters.get(key), int) and isinstance(old.get(key), int)}
    result = {'available': len(differences) == len(COUNTERS), 'scope': 'host_global',
              'reference_utc': reference.get('timestamp', {}).get('utc'), 'counters_pages_or_events': differences,
              'counter_reset_detected': any(value < 0 for value in differences.values())}
    page_size = current['page_size_bytes']
    result['swap_logical_bytes'] = {key: differences[key] * page_size
                                   for key in ('pswpin', 'pswpout') if key in differences}
    a, b = current.get('cgroup', {}), reference.get('cgroup', {})
    if a.get('available') and b.get('available') and a.get('path') == b.get('path'):
        am, bm = a['metrics'], b['metrics']
        result['worker_cgroup'] = {'scope': 'worker_cgroup', 'path': a['path'],
            'swap_occupancy_delta_bytes': am['memory.swap.current']-bm['memory.swap.current']
            if isinstance(am.get('memory.swap.current'), int) and isinstance(bm.get('memory.swap.current'), int) else None,
            'stat_deltas': {k: v-bm.get('memory.stat', {})[k] for k,v in am.get('memory.stat', {}).items()
                            if k in bm.get('memory.stat', {})},
            'event_deltas': {k: v-bm.get('memory.events', {})[k] for k,v in am.get('memory.events', {}).items()
                             if k in bm.get('memory.events', {})},
            'semantics': 'occupancy_and_counters_not_proof_of_swap_io'}
    else:
        result['worker_cgroup'] = {'available': False, 'reason': 'no_matching_live_cgroup_reference'}
    for kind in ('some', 'full'):
        try:
            result.setdefault('psi_total_delta_us', {})[kind] = (
                current['host']['psi'][kind]['total'] - reference['host']['psi'][kind]['total'])
        except KeyError:
            pass
    return result


def complete(record, baseline=None, previous=None):
    record['timestamp_end'] = timestamp()
    record['delta_from_baseline'] = delta(record, baseline)
    record['delta_from_previous'] = delta(record, previous)
    return record


def collect(pid=None, *, phase='unspecified', container_id=None, proc_root=Path('/proc'),
            cgroup_root=Path('/sys/fs/cgroup')):
    record = {'contract_version': VERSION, 'timestamp': timestamp(), 'phase': phase,
              'container_id': container_id, 'worker_pid': pid, 'page_size_bytes': os.sysconf('SC_PAGE_SIZE'),
              'errors': [], 'optional_errors': [], 'host': {'scope': 'host_global'},
              'available_kib': None, 'psi': None, 'counters': {}, 'worker_rss_kib': 0}
    try:
        raw = (proc_root / 'meminfo').read_text()
        mem = {line.split(':')[0]: int(line.split()[1]) for line in raw.splitlines()}
        record['available_kib'] = mem['MemAvailable']
        record['host']['meminfo_kib'] = mem
        if all(k in mem for k in ('SwapTotal', 'SwapFree')):
            record['host']['swap_kib'] = {'total': mem['SwapTotal'], 'free': mem['SwapFree'],
                                        'used': mem['SwapTotal']-mem['SwapFree']}
        else:
            record['optional_errors'].append('swap occupancy unavailable')
    except DeadlineExpired:
        raise
    except (OSError, ValueError, KeyError, IndexError) as error:
        record['errors'].append(f'meminfo: {error}')
    try:
        vm = key_values((proc_root / 'vmstat').read_text())
        record['counters'] = {key: vm[key] for key in COUNTERS}
        record['host']['vmstat'] = vm
    except DeadlineExpired:
        raise
    except (OSError, ValueError, KeyError) as error:
        record['errors'].append(f'vmstat: {error}')
    try:
        record['host']['psi'] = psi((proc_root / 'pressure/memory').read_text())
        record['psi'] = max(record['host']['psi'][kind]['avg10'] for kind in ('some', 'full'))
    except DeadlineExpired:
        raise
    except (OSError, ValueError, KeyError) as error:
        record['errors'].append(f'psi: {error}')
    if pid:
        try:
            status = (proc_root / str(pid) / 'status').read_text()
            record['worker_rss_kib'] = next(int(line.split()[1]) for line in status.splitlines()
                                           if line.startswith('VmRSS:'))
        except DeadlineExpired:
            raise
        except (OSError, ValueError, StopIteration) as error:
            record['errors'].append(f'worker_rss: {error}')
            record['worker_rss_kib'] = None
    record['cgroup'] = cgroup(pid, proc_root, cgroup_root)
    return record
