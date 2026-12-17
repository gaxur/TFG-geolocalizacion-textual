"""Offline behavior checks with the archived DQ56 reference."""

from importlib import import_module
import copy

import pytest

memory_guard_candidate = import_module("fases.04_integracion_ia.Infraestructura.memory_guard_candidate")
RecoveryPolicy = memory_guard_candidate.RecoveryPolicy
RecoveredMicroPSIGuard = memory_guard_candidate.RecoveredMicroPSIGuard


@pytest.fixture
def pair():
    host = pytest.importorskip("research.dq_pilot56_host")
    reference = host.MemoryGuard(allow_warning=True)
    candidate = RecoveredMicroPSIGuard(
        host.MemoryGuard(allow_warning=True), RecoveryPolicy(),
        confirmation_ns=host.CONFIRMATION_NS, micro_budget_us=host.LEGACY_ISOLATED_PSI_US,
        ns_per_us=host.ISOLATED_PSI_NS_PER_US,
    )
    return reference, candidate


def pressure(some=0, full=0, avg10=0):
    return {"some": {"total_us": some, "avg10": avg10}, "full": {"total_us": full, "avg10": avg10}}


def sample(seconds, *, psi=0):
    return {
        "monotonic_ns": seconds * 10**9, "host_available_bytes": 75 * 2**30,
        "host_memory_pressure": pressure(psi, psi), "memory_psi_avg10": 0.0,
        "cuda": [], "ollama": [],
        "vmstat": dict.fromkeys(("pswpin", "pswpout", "oom_kill", "pgscan_direct", "pgsteal_direct"), 0),
        "cgroup_memory": {
            "device": 1, "inode": 2, "pressure": pressure(),
            "stat": dict.fromkeys(("pgscan_direct", "pgsteal_direct"), 0),
            "events": dict.fromkeys(("low", "high", "max", "oom", "oom_kill", "oom_group_kill"), 0),
        },
    }


def apply(pair, row, *, exited=False):
    return tuple(guard.observe(copy.deepcopy(row), exited=exited) for guard in pair)


def asserted_same(pair, row, level, reason, *, exited=False):
    reference, candidate = apply(pair, row, exited=exited)
    for result in (reference, candidate):
        assert (result["memory_guard"], result["memory_guard_reason"]) == (level, reason)
    return candidate


@pytest.mark.parametrize("first,second", [(37, 45), (100, 100)])
def test_two_uncorrelated_pulses_can_get_separate_warnings(pair, first, second):
    asserted_same(pair, sample(0), "OK", "baseline")
    assert asserted_same(pair, sample(1, psi=first), "WARNING",
                         "isolated_host_psi_stall_pending")["candidate_state"] == "ADVERTENCIA"
    for seconds in range(2, 13):
        apply(pair, sample(seconds, psi=first))
    reference, candidate = apply(pair, sample(13, psi=first + second))
    assert reference["memory_guard_reason"] == "host_psi_stall_repeated"
    assert candidate["memory_guard"] == "WARNING"
    assert candidate["candidate_rearmed"] is True
    assert pair[1].observe(sample(14, psi=first + second))["candidate_state"] == "NORMAL"
    assert pair[1].observe(sample(15, psi=first + second + 3))["candidate_state"] == "PRESIÓN SOSTENIDA"


@pytest.mark.parametrize("seconds,psi", [(10, 5), (11, 5), (12, 150), (13, 5)])
def test_insufficient_contiguous_recovery_or_beyond_micro_budget(pair, seconds, psi):
    apply(pair, sample(0))
    apply(pair, sample(1, psi=5))
    timestamps = range(2, seconds + 1)
    if seconds == 13:
        timestamps = [2, *range(6, 14)]  # One sampling gap between clean samples.
    for timestamp in timestamps:
        apply(pair, sample(timestamp, psi=5))
    verdict = asserted_same(pair, sample(seconds + 1, psi=5 + psi), "STOP", "host_psi_stall_repeated")
    assert verdict["candidate_state"] == "PRESIÓN SOSTENIDA"


@pytest.mark.parametrize("signal,reason", [
    ("low_mem", "host_available_below_threshold"), ("swap_in", "host_swap_or_oom"),
    ("swap_out", "host_swap_or_oom"), ("host_oom", "host_swap_or_oom"),
    ("local_oom", "cgroup_memory_pressure"), ("local_high", "cgroup_memory_pressure"),
    ("local_psi", "cgroup_memory_pressure"), ("local_avg", "cgroup_psi_high"),
    ("global_avg", "host_psi_high"), ("global_reclaim", "host_psi_with_global_direct_reclaim"),
    ("local_reclaim", "cgroup_memory_pressure"), ("rewind", "memory_telemetry_discontinuity"),
    ("identity", "cgroup_identity_changed"), ("disappeared_live", "cgroup_telemetry_unavailable"),
])
def test_critical_signals_still_stop_after_recovery(pair, signal, reason):
    apply(pair, sample(0))
    apply(pair, sample(1, psi=5))
    for seconds in range(2, 13):
        apply(pair, sample(seconds, psi=5))
    row = sample(13, psi=10)
    if signal in {"swap_in", "swap_out", "host_oom", "global_reclaim"}:
        row["vmstat"][{"swap_in": "pswpin", "swap_out": "pswpout",
                        "host_oom": "oom_kill", "global_reclaim": "pgscan_direct"}[signal]] = 5
    elif signal in {"local_oom", "local_high"}:
        row["cgroup_memory"]["events"]["oom" if signal == "local_oom" else "high"] = 1
    elif signal in {"local_psi", "local_avg"}:
        row["cgroup_memory"]["pressure"] = pressure(60, 55, 0.1 if signal == "local_avg" else 0)
    elif signal == "local_reclaim":
        row["cgroup_memory"]["stat"]["pgscan_direct"] = 5
    elif signal == "low_mem":
        row["host_available_bytes"] = 40 * 2**30 - 1
    elif signal == "global_avg":
        row["memory_psi_avg10"] = 0.36
    elif signal == "identity":
        row["cgroup_memory"]["inode"] += 1
    elif signal == "rewind":
        row["monotonic_ns"] = 4 * 10**9
    else:
        row["cgroup_memory"] = None
    verdict = asserted_same(pair, row, "STOP", reason)
    assert verdict["candidate_state"] == "CRÍTICO"


@pytest.mark.parametrize("pending", [True, False])
def test_verified_cgroup_exit_keeps_reference_decision(pair, pending):
    apply(pair, sample(0))
    if pending:
        apply(pair, sample(1, psi=5))
    row = sample(2, psi=5 if pending else 0)
    row["cgroup_memory"] = None
    expected = ("STOP", "cgroup_telemetry_unavailable") if pending else ("OK", "stable")
    asserted_same(pair, row, *expected, exited=True)


def test_missing_host_telemetry_is_raised_to_the_dq56_adapter(pair):
    apply(pair, sample(0))
    row = sample(1)
    del row["host_memory_pressure"]
    for guard in pair:
        with pytest.raises(KeyError):
            guard.observe(row)


@pytest.mark.parametrize("activity", ["cuda", "ollama"])
def test_foreign_activity_cannot_rearm(pair, activity):
    apply(pair, sample(0))
    apply(pair, sample(1, psi=5))
    for seconds in range(2, 13):
        apply(pair, sample(seconds, psi=5))
    row = sample(13, psi=10)
    row[activity] = ["external"]
    asserted_same(pair, row, "STOP", "host_psi_stall_repeated")


@pytest.mark.parametrize("seconds", [0, 9, True, 10.1])
def test_recovery_configuration_cannot_shorten_evidence(seconds):
    with pytest.raises(ValueError):
        RecoveryPolicy(seconds)
