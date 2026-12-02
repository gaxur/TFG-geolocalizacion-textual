"""Guardas DQ56, sin procesos ni GPU; se simulan muestras y reloj."""
from copy import deepcopy
from itertools import count
import json
from unittest.mock import Mock

import pytest

from research import dq_pilot56_host as host


def sample(second, change=None):
    psi = dict(some=dict(avg10=0.0, total_us=0), full=dict(avg10=0.0, total_us=0))
    row = dict(monotonic_ns=second*10**9, host_available_bytes=host.POLICY.minimum_host_available_bytes+1,
               memory_psi_avg10=0.0, host_memory_pressure=psi, vmstat=dict.fromkeys(host.COUNTERS, 0),
               cuda=[], ollama=[], cgroup_memory=dict(device=1, inode=2, stat=dict.fromkeys(host.DIRECT, 0),
                   events=dict.fromkeys(host.EVENTS, 0), pressure=deepcopy(psi)))
    for key, value in (change or {}).items():
        target, *parts = key.split('.')
        node = row
        for part in [target, *parts][:-1]:
            node = node[part]
        node[parts[-1] if parts else target] = value
    return row


def port_for(tmp_path):
    port = host.GB10HostPort(
        plan={'operation_id': 'fixture', 'operation_sha256': 'a' * 64},
        packet=tmp_path, checkpoint=tmp_path, control=tmp_path,
        output=tmp_path / 'output', fetch_expected=Mock(), lease=Mock(),
    )
    return port


pulse = {'vmstat.pgscan_direct': 59, 'vmstat.pgsteal_direct': 59}
repeated = {'vmstat.pgscan_direct': 60, 'vmstat.pgsteal_direct': 60}
psi_pulse = {'host_memory_pressure.some.total_us': 15, 'host_memory_pressure.full.total_us': 15}
psi_repeated = {'host_memory_pressure.some.total_us': 30, 'host_memory_pressure.full.total_us': 30}
psi_pending = 'isolated_host_psi_stall_pending'
psi_confirmed = 'isolated_host_psi_stall_confirmed'
transfer_pulse = {'host_memory_pressure.some.total_us': 1055, 'host_memory_pressure.full.total_us': 1052}
transfer_pulse_repeated = {**transfer_pulse, 'host_memory_pressure.some.total_us': 1056}


@pytest.mark.parametrize(('changes', 'reasons', 'status'), [
    ([pulse, pulse], ['isolated_global_direct_reclaim_pending', 'isolated_global_direct_reclaim_confirmed'], 'SUCCEEDED'),
    ([pulse, repeated], ['isolated_global_direct_reclaim_pending', 'global_direct_reclaim_repeated'], 'STOPPED_MEMORY'),
    ([pulse, pulse, repeated], ['isolated_global_direct_reclaim_pending', 'isolated_global_direct_reclaim_confirmed',
                               'global_direct_reclaim_repeated'], 'STOPPED_MEMORY'),
    ([{**pulse, 'cgroup_memory.stat.pgscan_direct': 1}], ['cgroup_memory_pressure'], 'STOPPED_MEMORY'),
    ([{'cgroup_memory.pressure.some.total_us': 1}], ['cgroup_memory_pressure'], 'STOPPED_MEMORY'),
    ([{'cgroup_memory.events.high': 1}], ['cgroup_memory_pressure'], 'STOPPED_MEMORY'),
    ([{'memory_psi_avg10': .10}], ['host_psi_high'], 'STOPPED_MEMORY'),
    ([psi_pulse, psi_pulse], [psi_pending, psi_confirmed], 'SUCCEEDED'),
    ([psi_pulse, psi_repeated], [psi_pending, 'host_psi_stall_repeated'], 'STOPPED_MEMORY'),
    ([psi_pulse, psi_pulse, psi_repeated], [psi_pending, psi_confirmed, 'host_psi_stall_repeated'], 'STOPPED_MEMORY'),
    ([{**pulse, **psi_pulse}], ['host_psi_with_global_direct_reclaim'], 'STOPPED_MEMORY'),
    ([psi_pulse, psi_pulse, {**psi_pulse, **pulse}], [psi_pending, psi_confirmed,
                                                     'global_memory_pulse_repeated'], 'STOPPED_MEMORY'),
    ([{'host_memory_pressure.some.total_us': host.MAX_ISOLATED_PSI_US + 1}],
     ['host_psi_stall_above_isolated_limit'], 'STOPPED_MEMORY'),
    ([{**psi_pulse, 'cgroup_memory.pressure.some.total_us': 1}], ['cgroup_memory_pressure'], 'STOPPED_MEMORY'),
    ([psi_pulse, None], [psi_pending, 'memory_telemetry_unavailable'], 'STOPPED_MEMORY'),
    ([{'vmstat.pswpout': 1}], ['host_swap_or_oom'], 'STOPPED_MEMORY'),
    ([{'vmstat.oom_kill': 1}], ['host_swap_or_oom'], 'STOPPED_MEMORY'),
    ([{'host_available_bytes': 40*1024**3-1}], ['host_available_below_threshold'], 'STOPPED_MEMORY'),
    ([None], ['memory_telemetry_unavailable'], 'STOPPED_MEMORY'),
    ([pulse, {'cgroup_memory': None}], ['isolated_global_direct_reclaim_pending',
                                        'cgroup_telemetry_unavailable'], 'STOPPED_MEMORY'),
    ([pulse, pulse], ['isolated_global_direct_reclaim_pending', 'memory_warning_confirmation_overdue'], 'STOPPED_MEMORY'),
    ([{}], ['stable'], 'FAILED'),
    pytest.param([transfer_pulse, transfer_pulse], [psi_pending, psi_confirmed], 'SUCCEEDED', id='transfer-pulse'),
    pytest.param([transfer_pulse, transfer_pulse_repeated], [psi_pending, 'host_psi_stall_repeated'],
                 'STOPPED_MEMORY', id='transfer-pulse-persistent'),
    pytest.param([transfer_pulse, transfer_pulse, transfer_pulse_repeated], [psi_pending, psi_confirmed, 'host_psi_stall_repeated'],
                 'STOPPED_MEMORY', id='transfer-pulse-repeated-after-confirmation'),
    pytest.param([{**transfer_pulse, **pulse}], ['host_psi_with_global_direct_reclaim'], 'STOPPED_MEMORY', id='transfer-reclaim'),
    pytest.param([{**transfer_pulse, 'cgroup_memory.pressure.full.total_us': 1}], ['cgroup_memory_pressure'],
                 'STOPPED_MEMORY', id='transfer-local-psi'),
    pytest.param([{**transfer_pulse, 'cgroup_memory.events.oom_kill': 1}], ['cgroup_memory_pressure'],
                 'STOPPED_MEMORY', id='transfer-local-oom'),
    pytest.param([{**transfer_pulse, 'vmstat.pswpout': 1}], ['host_swap_or_oom'], 'STOPPED_MEMORY', id='transfer-swap'),
    pytest.param([{**transfer_pulse, 'memory_psi_avg10': .10}], ['host_psi_high'], 'STOPPED_MEMORY', id='transfer-host-avg10'),
    pytest.param([transfer_pulse, transfer_pulse], [psi_pending, 'memory_warning_confirmation_overdue'],
                 'STOPPED_MEMORY', id='transfer-confirmation-overdue'),
], ids=['isolated', 'persistent', 'repeated-after-confirmation', 'local-reclaim', 'local-psi', 'local-high', 'host-avg10',
        'isolated-psi-15us', 'consecutive-psi', 'repeated-psi-after-confirmation', 'psi-with-reclaim', 'shared-warning-budget',
        'psi-above-isolated-limit', 'psi-with-local-pressure', 'psi-with-missing-confirmation',
        'swap', 'oom', 'low-memory', 'missing', 'missing-on-exit', 'late-confirmation', 'worker-error'] + [None] * 9)
def test_live_memory_guard(tmp_path, monkeypatch, changes, reasons, status):
    port = port_for(tmp_path)
    running = dict(MainPID='123', Result='success')
    exited = dict(MainPID='0', Result='exit-code' if status == 'FAILED' else 'success',
                  SubState='failed' if status == 'FAILED' else 'exited', ExecMainStatus='2' if status == 'FAILED' else '0')
    port._ours = Mock(side_effect=[running]*(len(changes)) + [exited if status != 'STOPPED_MEMORY' or 'cgroup_telemetry_unavailable' in reasons else running])
    samples = [sample(1)] + [sample(5+index if 'memory_warning_confirmation_overdue' in reasons and index == 3 else index, row)
                             if row is not None else OSError('sin telemetría') for index,row in enumerate(changes, 2)]
    monkeypatch.setattr(host, '_memory_sample', Mock(side_effect=samples))
    monkeypatch.setattr(host.time, 'sleep', Mock())
    monkeypatch.setattr(host.time, 'monotonic', lambda clock=count(): next(clock))
    identity = dict(pid=123, cgroup_path='/fixture')
    port.arm(identity)
    assert port.wait(identity, timeout=20)['status'] == status
    rows = [json.loads(line) for line in (tmp_path/'monitor.jsonl').read_text().splitlines()]
    assert [r['memory_guard_reason'] for r in rows] == ['baseline', *reasons]
    assert all(r['memory_guard'] == 'WARNING' for r in rows if r['memory_guard_reason'].endswith('_pending'))
    assert (tmp_path/'armed').is_file()


@pytest.mark.parametrize(('elapsed_ns', 'allow_warning', 'reason'), [
    (1_033_965_007, True, psi_pending),
    (500_000_000, True, 'host_psi_stall_above_isolated_limit'),
    (3_000_000_001, True, 'host_psi_stall_above_isolated_limit'),
    (1_033_965_007, False, 'host_psi_stall_above_isolated_limit'),
])
def test_transfer_pulse_requires_live_short_window(elapsed_ns, allow_warning, reason):
    guard = host.MemoryGuard(allow_warning=allow_warning)
    guard.observe(sample(1))
    row = sample(2, transfer_pulse)
    row['monotonic_ns'] = 10**9 + elapsed_ns
    assert guard.observe(row)['memory_guard_reason'] == reason


def test_unverified_baseline_never_arms_worker(tmp_path, monkeypatch):
    port = port_for(tmp_path)
    port._ours = Mock(return_value={'MainPID':'123'})
    monkeypatch.setattr(host, '_memory_sample', Mock(side_effect=OSError('sin cgroup PSI')))
    identity = dict(pid=123, cgroup_path='/fixture')
    port.arm(identity)
    assert port.wait(identity, timeout=20)['status'] == 'STOPPED_MEMORY'
    assert not (tmp_path/'armed').exists()


def test_postflight_binds_memory_log(tmp_path, monkeypatch):
    port = port_for(tmp_path)
    payload = b'{"memory_guard":"STOP"}\n'
    (tmp_path/'monitor.jsonl').write_bytes(payload)
    (tmp_path/'cgroup.controllers').touch()
    monkeypatch.setattr(host, 'CGROUPS', tmp_path)
    monkeypatch.setattr(host, '_stable', lambda _: {})
    port._ours = Mock(return_value=dict(MainPID='0', SubState='exited', ExecMainCode='1',
                                       ExecMainStatus='0', Result='success'))
    observed = port.postflight(dict(cgroup_path='/removed', invocation_id='a'*32))
    assert observed['cgroup_state'] == 'removed'
    assert observed['host_snapshot']['memory_monitor'] == dict(version=host.MEMORY_MONITOR,
                                                              sha256=host.file_digest(payload), bytes=len(payload))
