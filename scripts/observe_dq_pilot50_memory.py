"""Ventana pasiva fija: reclaim, compacción y watermarks; sin GPU ni gates."""
import argparse
import json
import os
from pathlib import Path
import re
import time

from scripts.dq_pilot34_memory_telemetry import collect, timestamp
from scripts.observe_dq_pilot49_memory import GROUPS, group_batch

ZONE = re.compile(r'Node\s+(\d+),\s+zone\s+(\S+)')
FIELD = re.compile(r'(pages free|boost|min|low|high|managed|nr_free_cma|nr_free_highatomic)\s+(\d+)')
MEM = ('MemFree', 'MemAvailable', 'Cached', 'Active(file)', 'Inactive(file)', 'SwapTotal', 'SwapFree')
VM = ('pgscan_', 'pgsteal_', 'compact_', 'allocstall_', 'kswapd_')
PERIOD_NS = 500_000_000
SAMPLES = 361  # 180 s, sin extender la ventana ante ausencia de eventos.


def zone_summary(text):
    result = {}
    zone = None
    for raw in text.splitlines():
        line = raw.strip()
        if match := ZONE.fullmatch(line):
            zone = result.setdefault(':'.join(match.groups()), {})
        elif zone is not None:
            if match := FIELD.fullmatch(line):
                zone[match[1].replace(' ', '_')] = int(match[2])
            elif line.startswith('protection:'):
                zone['protection'] = [int(x) for x in re.findall(r'\d+', line)]
    if not result or any(not {'pages_free', 'min', 'low', 'high', 'managed'} <= z.keys()
                         for z in result.values()):
        raise ValueError('zoneinfo sin zonas o campos obligatorios')
    return result


def sample_host(sequence):
    s = collect(phase='dq50_passive')
    host = s['host']
    zones_start = timestamp()
    try:
        zones = zone_summary(Path('/proc/zoneinfo').read_text())
    except (OSError, ValueError) as error:
        zones = None
        s['errors'].append(f'zoneinfo: {error}')
    return dict(kind='host', sequence=sequence, timestamp=s['timestamp'],
                zoneinfo_timestamp=zones_start, timestamp_end=timestamp(), zones=zones,
                meminfo_kib={k: host.get('meminfo_kib', {}).get(k) for k in MEM},
                psi=host.get('psi'), vmstat={k: v for k, v in host.get('vmstat', {}).items()
                                            if k.startswith(VM) or k in ('pswpin', 'pswpout', 'oom_kill')},
                errors=s['errors'] + s['optional_errors'])


def observe(path):
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as out:
        def emit(record):
            out.write(json.dumps(record, allow_nan=False, separators=(',', ':'))+'\n')

        emit(dict(kind='metadata', page_size_bytes=os.sysconf('SC_PAGE_SIZE'),
                  target_seconds=(SAMPLES-1)*PERIOD_NS/1e9, host_period_ns=PERIOD_NS,
                  cgroup_period_ns=2*PERIOD_NS, scope='cgroup v2 no incluye raíz sin memory.current'))
        t0, cpu0 = time.monotonic_ns(), time.process_time_ns()
        for i in range(SAMPLES):
            if (delay := t0+i*PERIOD_NS-time.monotonic_ns()) > 0:
                time.sleep(delay/1e9)
            emit(sample_host(i))
            if i % 2 == 0:
                batch = group_batch()
                missing_root = f"{GROUPS}: [Errno 2] No such file or directory: '{GROUPS}/memory.current'"
                batch['root_without_current'] = missing_root in batch['errors']
                batch['errors'] = [err for err in batch['errors'] if err != missing_root]
                emit(batch)
        emit(dict(kind='summary', timestamp=timestamp(),
                  wall_seconds=(time.monotonic_ns()-t0)/1e9,
                  observer_cpu_seconds=(time.process_time_ns()-cpu0)/1e9))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    observe(parser.parse_args().output)
