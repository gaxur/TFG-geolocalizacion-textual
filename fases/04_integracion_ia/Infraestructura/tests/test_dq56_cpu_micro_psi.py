"""Memory guard with synthetic telemetry only; no hardware or weights."""
from copy import deepcopy

import pytest

from research import dq_pilot56_host as host
from scripts.run_dq_cpu_resident import CPUPort


def sample(t, psi=0):
    pressure = lambda n: {k: dict(avg10=0., total_us=n) for k in ('some', 'full')}
    return dict(monotonic_ns=t, host_available_bytes=90 * 1024**3, memory_psi_avg10=0.,
                vmstat=dict.fromkeys(host.COUNTERS, 0), host_memory_pressure=pressure(psi),
                cgroup_memory=dict(device=1, inode=2, pressure=pressure(0),
                                   stat=dict.fromkeys(host.DIRECT, 0), events=dict.fromkeys(host.EVENTS, 0)))


def run(guard, *signals):
    return [guard.observe(sample(int(t * 1e9), p))['memory_guard_reason'] for t, p in signals]


def test_cpu_only_and_window_expires_at_exact_boundary():
    assert host.GB10HostPort.memory_guard_class is host.MemoryGuard
    assert CPUPort.memory_guard_class is host.CPUMemoryGuard
    samples = [(0, 0), (1, 60), *((i, 60) for i in range(2, 11)), (11, 120)]
    legacy = run(host.MemoryGuard(allow_warning=True), *samples)
    assert legacy[1:3] == ['isolated_host_psi_stall_pending', 'isolated_host_psi_stall_confirmed']
    assert legacy[-1] == 'host_psi_stall_repeated'
    assert run(host.CPUMemoryGuard(allow_warning=True), *samples)[-1] == 'global_micro_psi_diagnostic'
    # Un intervalo antes del borde sigue cargado en la ventana.
    samples[-1] = (10.999999999, 120)
    assert run(host.CPUMemoryGuard(allow_warning=True), *samples)[-1] == 'global_micro_psi_budget'


def test_some_full_overlap_and_persistent_microincrements():
    guard = host.CPUMemoryGuard(allow_warning=True)
    guard.observe(sample(0))
    for i in range(1, 181):
        verdict = guard.observe(sample(i * 10**9, i))
        assert verdict['memory_guard'] == 'OK'
        assert verdict['cpu_micro_psi']['used_us'] == min(i, 10)
        assert verdict['memory_deltas']['host_psi_us'] == dict(some=1, full=1)


@pytest.mark.parametrize('path,value,reason', [
    (('memory_psi_avg10',), .10, 'host_psi_high'),
    (('cgroup_memory', 'pressure', 'some', 'avg10'), .10, 'cgroup_psi_high'),
    (('host_available_bytes',), 40 * 1024**3 - 1, 'host_available_below_threshold'),
    (('vmstat', 'pswpin'), 1, 'host_swap_or_oom'),
    (('vmstat', 'pswpout'), 1, 'host_swap_or_oom'),
    (('vmstat', 'oom_kill'), 1, 'host_swap_or_oom'),
    (('vmstat', 'pgscan_direct'), 1, 'host_psi_with_global_direct_reclaim'),
    (('cgroup_memory', 'stat', 'pgscan_direct'), 1, 'cgroup_memory_pressure'),
    (('cgroup_memory', 'events', 'oom'), 1, 'cgroup_memory_pressure'),
    (('cgroup_memory', 'events', 'max'), 1, 'cgroup_memory_pressure'),
    (('cgroup_memory', 'pressure', 'full', 'total_us'), 1, 'cgroup_memory_pressure'),
    (('cgroup_memory', 'inode'), 3, 'cgroup_identity_changed'),
    (('cgroup_memory',), None, 'cgroup_telemetry_unavailable'),
    (('host_memory_pressure', 'some', 'total_us'), -1, 'memory_telemetry_discontinuity'),
])
def test_other_signals_still_stop(path, value, reason):
    guard = host.CPUMemoryGuard(allow_warning=True)
    guard.observe(sample(0))
    row = sample(10**9, 1)
    target = row
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    verdict = guard.observe(row)
    assert (verdict['memory_guard'], verdict['memory_guard_reason']) == ('STOP', reason)
    assert 'cpu_micro_psi' not in verdict


@pytest.mark.parametrize('elapsed,delta', [(4, 1), (.0001, 1), (1, 101)])
def test_outside_exception_follows_v4(elapsed, delta):
    assert run(host.CPUMemoryGuard(allow_warning=True), (0, 0), (elapsed, delta))[-1] == 'isolated_host_psi_stall_pending'


def test_pending_reclaim_warning_is_not_hidden_by_micro_psi():
    guard = host.CPUMemoryGuard(allow_warning=True)
    guard.observe(sample(0))
    row = sample(10**9)
    row['vmstat']['pgscan_direct'] = 1
    assert guard.observe(row)['memory_guard'] == 'WARNING'
    next_row = deepcopy(row)
    next_row['monotonic_ns'] += 10**9
    next_row['host_memory_pressure']['some']['total_us'] = 1
    assert guard.observe(next_row)['memory_guard_reason'] == 'global_memory_pulse_repeated'
