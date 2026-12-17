"""Procfs y cgroup ficticios; no se crean cgroups ni se usa CUDA."""
import errno
import json
import stat

import pytest

from importlib import import_module

observe_dq56_memory = import_module("fases.04_integracion_ia.Infraestructura.scripts.observe_dq56_memory")
MAX_PIDS = observe_dq56_memory.MAX_PIDS
observe = observe_dq56_memory.observe
sample = observe_dq56_memory.sample

PSI = '\n'.join(f'{kind} avg10=0.00 avg60=0.00 avg300=0.00 total=201' for kind in ('some','full'))


@pytest.fixture
def roots(tmp_path):
    proc, cg = tmp_path/'proc', tmp_path/'cg'
    for base, name, data in (
        (proc, 'vmstat', 'pgscan_direct 300\npgsteal_direct 280\nallocstall_normal 1\npswpin 2\noom_kill 0\n'),
        (proc, 'zoneinfo', 'Node 0, zone DMA\n pages free 90\n min 4\n low 5\n high 6\n managed 1024\n'),
        (proc, 'pressure/memory', PSI), (proc, 'meminfo','MemAvailable: 9012 kB\nSwapFree: 12 kB\n'),
        (proc, 'sys/kernel/random/boot_id', 'fixture'),
        (cg, 'worker/memory.stat', 'anon 201\nfile 301\npgscan_direct 4\n'),
        (cg, 'worker/memory.events', 'high 0\noom 0\noom_kill 0\n'), (cg, 'worker/memory.events.local', 'high 0\n'),
        (cg, 'worker/memory.pressure', PSI), (cg, 'worker/memory.current','512'),
        (cg, 'worker/memory.swap.current','0'), (cg,'worker/cgroup.procs','8\n9\n'),
        (proc,'8/status','RssAnon: 40 kB\nRssFile: 15 kB\nVmSwap: 2 kB\n'),
        (proc,'8/cgroup','0::/worker\n'),(proc,'8/stat','8 (test ) label) S '+' '.join('3' for _ in range(22))),
    ):
        path=base/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(data)
    return proc, cg


def test_separate_scopes_and_zone_capture_on_reclaim(roots, tmp_path):
    proc, cg = roots
    progress = tmp_path/'worker.log'
    progress.write_text('pesos ficticios')
    rec = sample(proc,cg,['/worker','/not-yet-created'],previous={'pgscan_direct':186},progress=progress)
    assert rec['zones']['reason']=='direct_reclaim_delta' and rec['zones']['values_pages']['0:DMA']['low']==5
    assert rec['vmstat']['pgscan_direct']==300 and rec['pressure']['full']['total']==201
    assert 'pswpout' not in rec['vmstat']  # ausente, no cero ficticio
    group, absent = rec['cgroups']
    assert group['status']=='partial' and group['metrics']['memory.peak'] is None
    assert group['metrics']['memory.stat']['pgscan_direct']==4 and group['metrics']['memory.swap.current']==0
    assert group['metrics']['processes'][0]['mem_kib']=={'RssAnon':40,'RssFile':15,'VmSwap':2}
    assert group['metrics']['processes'][1]=={'pid':9,'unavailable':True} and absent['status']=='unavailable'
    assert rec['progress_log']['size_bytes']==progress.stat().st_size
    assert rec['started']['monotonic_ns']<=group['started']['monotonic_ns']<=group['ended']['monotonic_ns']<=rec['ended']['monotonic_ns']
    assert 'zones' not in sample(proc,cg,[],previous=rec['vmstat'])


def test_foreign_or_moved_pid_not_attributed(roots):
    proc, cg = roots
    (proc/'8/cgroup').write_text('0::/other\n')
    assert sample(proc,cg,['/worker'])['cgroups'][0]['metrics']['processes'][0]=={'pid':8,'unavailable':True}


def test_cgroup_lifecycle_and_new_identity(roots):
    proc, cg = roots
    worker = cg/'worker'
    parked = worker.rename(cg/'parked')

    def read_worker():
        row = sample(proc, cg, ['/worker'])
        assert not row['errors']
        return row['cgroups'][0]

    def assert_absent(row):
        assert row['status'] == 'unavailable' and row['error'] == errno.ENOENT
        assert 'metrics' not in row

    assert_absent(read_worker())
    parked.rename(worker)
    active = read_worker()
    assert active['metrics']['memory.current'] == 512
    assert active['metrics']['processes'][0]['pid'] == 8
    worker.rename(parked)
    assert_absent(read_worker())
    worker.mkdir()
    (worker/'cgroup.procs').write_text('')
    replacement = read_worker()
    assert replacement['inode'] != active['inode']
    assert replacement['status'] == 'partial'
    assert replacement['metrics']['memory.current'] is None


def test_membership_sampling_is_bounded_even_with_duplicates(roots):
    proc, cg = roots
    (cg/'worker/cgroup.procs').write_text('8\n'*MAX_PIDS+'9\n10\n')
    group = sample(proc,cg,['/worker'])['cgroups'][0]
    assert group['pids_truncated']
    assert [p['pid'] for p in group['metrics']['processes']]==[8]


def test_private_output_and_path_validation(roots, tmp_path):
    proc, cg = roots
    output = tmp_path/'observe.jsonl'
    with pytest.raises(ValueError):
        observe(output,scopes=['/../other'],period=.5,duration=.5,proc=proc,cgroups=cg)
    assert not output.exists()
    kwargs=dict(scopes=['/worker'],period=.5,duration=.5,proc=proc,cgroups=cg)
    observe(output,**kwargs)
    original=output.read_bytes()
    rows=list(map(json.loads,original.splitlines()))
    assert stat.S_IMODE(output.stat().st_mode)==0o600
    assert rows[0]['boot_id']=='fixture' and rows[1]['zones']['reason']=='periodic' and rows[-1]['kind']=='summary'
    with pytest.raises(FileExistsError):
        observe(output,**kwargs)
    assert output.read_bytes()==original
