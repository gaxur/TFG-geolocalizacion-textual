"""Observador lateral DQ56: solo lee procfs/cgroup v2 y escribe JSONL privado."""
import argparse
from itertools import islice
import json
import os
from pathlib import Path, PurePosixPath
import time

from scripts.dq_pilot34_memory_telemetry import key_values, psi, timestamp
from scripts.observe_dq_pilot50_memory import zone_summary

MEM = ('MemAvailable', 'MemFree', 'AnonPages', 'Cached', 'Shmem', 'SReclaimable',
       'Active(anon)', 'Inactive(anon)', 'Active(file)', 'Inactive(file)', 'SwapTotal', 'SwapFree')
PROC_MEM = ('VmRSS', 'RssAnon', 'RssFile', 'RssShmem', 'VmSwap')
VM_PREFIX = ('pgscan_', 'pgsteal_', 'allocstall_', 'compact_')
VM = ('pswpin', 'pswpout', 'oom_kill', 'pgmajfault', 'nr_free_pages')
CGROUP_FILES = {'memory.current':int, 'memory.peak':int, 'memory.swap.current':int,
                'memory.stat':key_values, 'memory.events':key_values,
                'memory.events.local':key_values, 'memory.pressure':psi}
MAX_PIDS = 16


def kib(text, keys):
    return {k: int(value.split()[0]) for row in text.splitlines()
            for k, _, value in (row.partition(':'),) if k in keys}


def capture(path, parse, errors):
    try:
        return parse(path.read_text())
    except (OSError, ValueError, KeyError) as exc:
        errors[path.name] = getattr(exc, 'errno', None) or type(exc).__name__
        return None


def process(proc, pid, relative):
    path = proc/str(pid)
    try:
        # stat: starttime, minflt, majflt y CPU; el nombre puede contener ') '.
        def stat():
            return (path/'stat').read_text().rsplit(') ', 1)[1].split()

        first = stat()
        status = kib((path/'status').read_text(), PROC_MEM)
        if f'0::{relative}' not in (path/'cgroup').read_text().splitlines() or stat()[19] != first[19]:
            return None
        return dict(pid=pid, start_ticks=int(first[19]), minor_faults=int(first[7]), major_faults=int(first[9]),
                    cpu_ticks=int(first[11])+int(first[12]), mem_kib=status)
    except (OSError, ValueError, IndexError):
        return None


def group(cgroups, proc, relative):
    path = cgroups/relative.lstrip('/')
    row = dict(path=relative, started=timestamp())
    try:
        st = path.stat()
        row.update(device=st.st_dev, inode=st.st_ino)
        errors = {}
        metrics = {name:capture(path/name, parse, errors) for name,parse in CGROUP_FILES.items()}
        with (path/'cgroup.procs').open() as members:
            entries = [int(line) for line in islice(members, MAX_PIDS+1)]
        pids = dict.fromkeys(entries[:MAX_PIDS])
        metrics['processes'] = [process(proc,pid,relative) or {'pid':pid,'unavailable':True} for pid in pids]
        end = path.stat()
        if (end.st_dev,end.st_ino) != (st.st_dev,st.st_ino):
            return {**row, 'status':'replaced', 'ended':timestamp()}
        return {**row, 'status':'partial' if errors else 'ok', 'metrics':metrics, 'errors':errors,
                'pids_truncated':len(entries)>MAX_PIDS, 'ended':timestamp()}
    except (OSError, ValueError) as exc:
        return {**row, 'status':'unavailable', 'error':getattr(exc, 'errno', None) or type(exc).__name__, 'ended':timestamp()}


def sample(proc, cgroups, scopes, *, previous=None, zones_due=False, progress=None):
    start = timestamp()
    errors = {}
    vm = capture(proc/'vmstat', key_values, errors)
    vm = None if vm is None else {k:v for k,v in vm.items() if k in VM or k.startswith(VM_PREFIX)}
    counters = ('pgscan_direct', 'pgsteal_direct')
    changed = bool(vm is not None and previous is not None and any(k in vm and k in previous and vm[k]>previous[k] for k in counters))
    data = dict(started=start, vmstat=vm, meminfo_kib=capture(proc/'meminfo', lambda text:kib(text,MEM), errors),
                pressure=capture(proc/'pressure/memory', psi, errors),
                cgroups=[group(cgroups,proc,path) for path in scopes], errors=errors)
    if zones_due or changed:
        data['zones'] = dict(started=timestamp(), reason='direct_reclaim_delta' if changed else 'periodic',
                             values_pages=capture(proc/'zoneinfo', zone_summary, errors))
    if progress is not None:
        try:
            st = progress.stat()  # No lee ni reescribe el registro del worker.
            data['progress_log'] = dict(mtime_unix_ns=st.st_mtime_ns, size_bytes=st.st_size)
        except OSError as exc:
            data['progress_log'] = dict(unavailable=exc.errno)
    return {**data, 'ended':timestamp()}


def observe(output, *, scopes, period, duration, progress=None, proc=Path('/proc'), cgroups=Path('/sys/fs/cgroup')):
    if not 0.5 <= period <= 2 or not period <= duration <= 420:
        raise ValueError('período entre 0,5 y 2 s; duración hasta 420 s')
    if len(scopes) > 3 or len(set(scopes)) != len(scopes) or any(
            not p.startswith('/') or p != str(PurePosixPath(p)) or p in ('/', '//') or p.startswith('//') or '..' in PurePosixPath(p).parts
            for p in scopes):
        raise ValueError('indicar hasta tres cgroups v2 absolutos, no raíz, sin duplicados')
    if any(not (cgroups/p.lstrip('/')).resolve().is_relative_to(cgroups.resolve()) for p in scopes):
        raise ValueError('cgroup fuera del mount')
    with os.fdopen(os.open(output,os.O_CREAT | os.O_EXCL | os.O_WRONLY,0o600),'w',buffering=1) as log:
        def emit(kind, **data):
            log.write(json.dumps(dict(kind=kind,**data),allow_nan=False,separators=(',',':'))+'\n')

        t0, cpu0 = time.monotonic(), time.process_time()
        emit('metadata', started=timestamp(), period_seconds=period, duration_seconds=duration,
             boot_id=(proc/'sys/kernel/random/boot_id').read_text().strip(), page_size_bytes=os.sysconf('SC_PAGE_SIZE'),
             cgroups=scopes, pid_limit_per_cgroup=MAX_PIDS, zone_period_seconds=5)
        i, last_zone, previous = 0, float('-inf'), None
        while True:
            now = time.monotonic()
            row = sample(proc,cgroups,scopes,previous=previous,zones_due=now-last_zone>=5,progress=progress)
            emit('sample',sequence=i,**row)
            if 'zones' in row:
                last_zone = now
            previous = row['vmstat']
            i += 1
            next_sample = max(now+period,time.monotonic())
            if next_sample > t0+duration:
                break
            time.sleep(max(0,next_sample-time.monotonic()))
        emit('summary', samples=i, wall_seconds=time.monotonic()-t0, observer_cpu_seconds=time.process_time()-cpu0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--cgroup', action='append', default=[], help='ruta cgroup desde la raíz del mount, p.ej. /user.slice/...')
    parser.add_argument('--period', type=float, default=1)
    parser.add_argument('--duration', type=float, default=360)
    parser.add_argument('--progress-log', type=Path)
    args = parser.parse_args()
    try:
        observe(args.output,scopes=args.cgroup,period=args.period,duration=args.duration,progress=args.progress_log)
    except (ValueError, OSError) as exc:
        parser.exit(1,f'Observación detenida: {exc}\n')
