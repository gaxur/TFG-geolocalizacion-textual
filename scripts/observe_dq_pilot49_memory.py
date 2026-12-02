"""Observación pasiva /proc y cgroup v2; no usa Docker, CUDA ni los gates."""
import argparse
import json
import os
from pathlib import Path
import time

from scripts.dq_pilot34_memory_telemetry import collect, key_values, psi, timestamp

STAT = ('pgscan_direct', 'pgsteal_direct', 'pgscan_kswapd', 'pgsteal_kswapd', 'pgscan_khugepaged',
        'pgsteal_khugepaged', 'pswpin', 'pswpout', 'pgmajfault')
VM = (*STAT, 'pgscan', 'pgsteal', 'allocstall_normal', 'oom_kill')
GROUPS = Path('/sys/fs/cgroup')
PROC = Path('/proc')


def host():
    sample = collect(phase='dq49_passive', proc_root=PROC, cgroup_root=GROUPS)
    h = sample['host']
    sample['host'] = {**h, 'vmstat': {k: h.get('vmstat', {}).get(k) for k in VM}}
    sample['timestamp_end'] = timestamp()
    return sample


def group_batch():
    started = timestamp()
    groups, errors = {}, []
    for parent, _, files in os.walk(GROUPS, onerror=lambda err: errors.append(str(err))):
        if 'memory.stat' not in files:
            continue
        p = Path(parent)
        try:
            stats = key_values((p/'memory.stat').read_text())
            groups['/'+str(p.relative_to(GROUPS)).removeprefix('.').lstrip('/')] = dict(
                inode=p.stat().st_ino, monotonic_ns=time.monotonic_ns(), stat={k: stats.get(k) for k in STAT},
                current=int((p/'memory.current').read_text()), swap=int((p/'memory.swap.current').read_text()),
                psi=psi((p/'memory.pressure').read_text()), events_local=key_values((p/'memory.events.local').read_text()))
        except (OSError, ValueError, KeyError) as err:
            errors.append(f'{p}: {err}')
    return dict(kind='cgroups', timestamp=started, timestamp_end=timestamp(), groups=groups, errors=errors)


def process_batch():
    started = timestamp()
    rows, missed = {}, 0
    for proc in PROC.iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            # comm puede contener espacios o paréntesis; el separador final delimita stat.
            left, fields = (proc/'stat').read_text().rsplit(') ', 1)
            values = fields.split()
            cgroup = next(row[3:] for row in (proc/'cgroup').read_text().splitlines() if row.startswith('0::'))
            rows[proc.name] = dict(comm=left.split('(', 1)[1], cgroup=cgroup, started_ticks=int(values[19]),
                minor_faults=int(values[7]), major_faults=int(values[9]), cpu_ticks=int(values[11])+int(values[12]),
                rss_pages=int(values[21]))
        except (OSError, ValueError, IndexError, StopIteration):
            missed += 1
    return dict(kind='processes', timestamp=started, timestamp_end=timestamp(), processes=rows, missed=missed)


def observe(output, duration, period):
    require_step = round(1e9 * period)
    group_every = max(1, round(1/period))
    process_every = max(1, round(2/period))
    with os.fdopen(os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as stream:
        def emit(data):
            stream.write(json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':'))+'\n')

        epoch, cpu = time.monotonic_ns(), time.process_time_ns()
        count = round(duration/period)
        emit(dict(kind='metadata', boot_id=(PROC/'sys/kernel/random/boot_id').read_text().strip(),
                  host_period_seconds=period, target_duration_seconds=duration, cgroup_every_host_samples=group_every,
                  process_every_host_samples=process_every, page_size_bytes=os.sysconf('SC_PAGE_SIZE'),
                  semantics='memory.stat/PSI cgroup may be hierarchical; never sum ancestors with descendants'))
        for i in range(count+1):
            deadline = epoch+i*require_step
            if (remaining := deadline-time.monotonic_ns()) > 0:
                time.sleep(remaining/1e9)
            emit(dict(kind='host', sequence=i, **host()))
            if i % group_every == 0:
                emit(group_batch())
            if i % process_every == 0:
                emit(process_batch())
        emit(dict(kind='summary', wall_seconds=(time.monotonic_ns()-epoch)/1e9,
                  observer_cpu_seconds=(time.process_time_ns()-cpu)/1e9, timestamp=timestamp()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--duration', type=float, default=120)
    parser.add_argument('--period', type=float, default=0.5)
    args = parser.parse_args()
    if not 0.4 <= args.period <= 2 or args.duration < args.period:
        parser.error('usar período entre 0,4 y 2 s y duración suficiente')
    observe(args.output, args.duration, args.period)
