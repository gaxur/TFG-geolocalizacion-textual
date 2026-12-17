"""Controles en CPU. Ninguna reserva, escritura de cgroup ni carga de modelo."""
from importlib import import_module
from types import SimpleNamespace
import pytest

from backend.atlas_api.dialogue_passive_window import RollingStability
from scripts import personal_memory_policy as policy
healthy_sample = import_module("fases.04_integracion_ia.Backend.tests.test_dialogue_passive_window").healthy_sample
sample = import_module("fases.04_integracion_ia.Infraestructura.tests.test_memory_guard_candidate").sample

host = pytest.importorskip("research.dq_pilot56_host")
NS = 10**9


def measurement(tick, pulse=0):
    return dict(sample(tick, psi=pulse), swap_used_bytes=12, memory_peak_bytes=10,
                cgroup_memory_current=9, memory_max_bytes=100, memory_swap_current=0)


def replay(*samples):
    guard = policy.guard_type(host)(allow_warning=True)
    return [guard.observe(row) for row in samples]


def test_v08_short_global_activity_is_audited():
    rows = [measurement(i, 0 if i < 2 else 14 if i < 7 else 15) for i in range(8)]
    old = host.MemoryGuard(allow_warning=True)
    assert [old.observe(row) for row in rows][-1]["memory_guard_reason"] == "host_psi_stall_repeated"
    new = replay(*rows)
    assert all(r["memory_guard"] == "OK" for r in new)
    assert new[-1]["host_psi_interval"]["rolling"]["10"]["full"] == 15
    assert new[-1]["host_psi_interval"]["rate_pct"]["some"] == 0.0001


@pytest.mark.parametrize("risk", ["oom_kill", "pswpin", "pswpout", "pgscan_direct", "pgsteal_direct",
                                  "high", "max", "oom", "oom_group_kill", "local", "local_direct",
                                  "missing", "swap", "available", "identity", "peak", "current",
                                  "average", "regression", "late", "cgroup_swap"])
def test_hard_veto_even_with_one_microsecond(risk):
    first, bad = measurement(0, 3), measurement(1, 4)
    local = bad["cgroup_memory"]
    if risk in host.COUNTERS:
        bad["vmstat"][risk] += 1
    elif risk in local["events"]:
        local["events"][risk] += 1
    elif risk == "local":
        local["pressure"]["some"]["total_us"] = 1
    elif risk == "local_direct":
        local["stat"]["pgscan_direct"] = 1
    elif risk == "missing":
        bad["cgroup_memory"] = None
    elif risk == "identity":
        local["inode"] += 1
    elif risk == "regression":
        bad["host_memory_pressure"]["full"]["total_us"] = 2
    else:
        key, value = {"average": ("memory_psi_avg10", 0.1), "late": ("monotonic_ns", 4 * NS),
                      "available": ("host_available_bytes", 40 * 2**30 - 1), "swap": ("swap_used_bytes", 13),
                      "peak": ("memory_peak_bytes", 100), "current": ("cgroup_memory_current", 100),
                      "cgroup_swap": ("memory_swap_current", 1)}[risk]
        bad[key] = value
    assert replay(first, bad)[-1]["memory_guard"] == "STOP"


def test_confirmation_limits_and_recovery():
    assert replay(measurement(0), measurement(0.01, 21))[-1]["memory_guard"] == "STOP"
    assert replay(measurement(0), measurement(1, 2001))[-1]["memory_guard"] == "STOP"
    assert replay(*(measurement(i, i * 40) for i in range(4)))[-1]["memory_guard"] == "STOP"
    assert replay(*(measurement(i, i // 2 * 21) for i in range(11)))[-1]["memory_guard"] == "STOP"
    assert replay(measurement(0), measurement(1, 500), measurement(2, 501))[-1]["memory_guard"] == "STOP"
    rows = [measurement(0)] + [measurement(i, 500) for i in range(1, 13)]
    result = replay(*rows, measurement(13, 900), measurement(14, 900))
    assert result[1]["memory_guard"] == result[-2]["memory_guard"] == "WARNING"
    assert result[-2]["host_psi_interval"]["rearmed"]
    assert result[-1]["memory_guard"] == "OK"


def window():
    return RollingStability(SimpleNamespace(ordinary_budget=policy.Budget, COUNTERS=("oom_kill",),
        POLICY=SimpleNamespace(minimum_host_available_bytes=100, maximum_psi_avg10=.1,
                               maximum_available_spread_bytes=10),
        CONFIRMATION_NS=3*NS, LEGACY_ISOLATED_PSI_US=100, MAX_ISOLATED_PSI_US=2000, ISOLATED_PSI_NS_PER_US=500000))


def test_admission_quiet_tail_without_destroying_one_minute():
    w = window()
    for i in range(31):
        w.observe(healthy_sample(i*2*NS, psi_some=int(i >= 30), psi_full=int(i >= 30)))
        assert w.evidence(now_ns=i*2*NS, boot_id="boot", lease_revision=(1,)) is None
    w.observe(healthy_sample(62*NS, psi_some=1, psi_full=1))
    assert len(w.evidence(now_ns=62*NS, boot_id="boot", lease_revision=(1,))) == 31
    assert w.pressure_events[-1]["interval"]["veto"] is None
    w.observe(healthy_sample(64*NS, psi_some=1, psi_full=0))
    assert len(w.samples) == 1
    assert w.pressure_events[-1]["interval"]["veto"] == "counter_or_clock"


def test_full_is_more_restrictive_than_some():
    for full, expected in ((0, None), (1200, "budget_10s")):
        w = window()
        for i in range(4):
            w.observe(healthy_sample(i*2*NS, psi_some=1200*((i+1)//2), psi_full=full*((i+1)//2)))
        assert w.pressure_events[-1]["interval"]["veto"] == expected


def test_pressure_parser(tmp_path):
    path = tmp_path / "memory.pressure"
    body = " avg10=0.00 avg60=0.03 avg300=0.01 total=16\n"
    path.write_text("some" + body + "full" + body)
    assert policy.pressure(path)["some"] == dict(avg10=0.0, avg60=.03, avg300=.01, total_us=16)
    path.write_text("some" + body + "full" + body.replace("0.03", "nan"))
    with pytest.raises(ValueError):
        policy.pressure(path)


def test_no_install_outside_personal(tmp_path):
    with pytest.raises(ValueError):
        policy.install(SimpleNamespace(host=host), tmp_path, dict(ordinary_profile="protected"))
    assert not hasattr(host, "ordinary_budget")


def exit_fixture(tmp_path, monkeypatch):
    from research import dq_pilot56_host
    from scripts import dq56_host_close
    from hashlib import sha256
    import json
    from unittest.mock import Mock
    identity = dict(pid=18, operation_sha256="b"*64, cgroup_path="/test")
    guard = policy.guard_type(host)(allow_warning=True)
    guard.observe(measurement(0))
    prior = dict(measurement(1), compute_context_count=0)
    version = dq56_host_close.CLOSE_VERSION
    receipt = json.dumps(dict(contract=version, exit_code=0, monotonic_ns=NS-1,
                              pid=18, operation_sha256="b"*64)).encode()
    prior["worker_exited_sha256"] = sha256(receipt).hexdigest()
    raw = json.dumps(dict(prior, **guard.observe(prior), operation_sha256="b"*64)).encode()+b"\n"
    ack = dict(contract=version, monotonic_ns=NS, worker_exited_sha256=sha256(receipt).hexdigest(),
               sample_sha256=sha256(raw).hexdigest())
    (tmp_path/"close-ack.json").write_text(json.dumps(ack))
    (tmp_path/"worker-exited.json").write_bytes(receipt)
    (tmp_path/"monitor.jsonl").write_bytes(raw)
    port = SimpleNamespace(control=tmp_path, memory_guard=guard, supervised_close=True,
                           _ours=Mock(return_value={}), clean_exit=Mock(return_value=True))
    def removed(t):
        return dict(measurement(t, 44), cgroup_memory=None, cgroup_memory_current=None,
                    compute_context_count=0)
    final, fresh = removed(2), removed(3)
    monkeypatch.setattr(policy, "sleep", lambda _: None)
    monkeypatch.setattr(dq_pilot56_host, "_memory_sample", Mock(return_value=fresh))
    return dq56_host_close, port, identity, final, fresh


@pytest.mark.parametrize("event", ["clean", "no_wrapper", "still_running", "wrong_hash", "oom", "reclaim",
                                   "missing_ack", "changed_sample", "second_pulse", "active", "too_large"])
def test_exit_needs_current_proof_and_clean_confirmation(tmp_path, monkeypatch, event):
    close, port, identity, row, check = exit_fixture(tmp_path, monkeypatch)
    if event == "no_wrapper":
        port.supervised_close = False
    elif event == "still_running":
        port.clean_exit.return_value = False
    elif event == "wrong_hash":
        (tmp_path/"worker-exited.json").write_bytes((tmp_path/"worker-exited.json").read_bytes()+b" ")
    elif event == "missing_ack":
        (tmp_path/"close-ack.json").unlink()
        with pytest.raises(FileNotFoundError):
            policy.confirm_exit(close, port, identity, row)
        return
    elif event == "changed_sample":
        (tmp_path/"monitor.jsonl").write_bytes((tmp_path/"monitor.jsonl").read_bytes()[:-1]+b" \n")
    elif event == "second_pulse":
        check["host_memory_pressure"]["some"]["total_us"] += 1
    elif event == "active":
        check["compute_context_count"] = 1
    elif event == "too_large":
        row["host_memory_pressure"]["some"]["total_us"] = 101
    elif event == "oom":
        check["vmstat"]["oom_kill"] += 1
    elif event == "reclaim":
        check["vmstat"]["pgscan_direct"] += 1
    guard = port.memory_guard
    confirmation = policy.confirm_exit(close, port, identity, row)
    guard.confirmation = row["confirmed_close"] = confirmation
    result = guard.observe(row, exited=True)
    assert bool(confirmation) == (event == "clean")
    assert result["memory_guard"] == ("OK" if event == "clean" else "STOP")


def test_frequency_alone_does_not_veto_tiny_intervals():
    results = replay(*(measurement(i, value) for i, value in enumerate([0, 1, 26, 40, 100, 101])))
    assert [r["memory_guard"] for r in results] == ["OK"] * 5 + ["STOP"]
    assert results[-1]["host_psi_interval"]["rolling"]["10"]["full"] == 101


@pytest.mark.parametrize("event", ["ollama", "compute_contexts", "available_bytes", "previous_cgroups", "stagelease_owner"])
def test_admission_trace_omits_external_identifiers(event):
    w = window()
    w.observe(healthy_sample(0))
    invalid = healthy_sample(2*NS)
    invalid[event] = {"ollama": ["EXTERNAL"], "previous_cgroups": {"EXTERNAL": True},
                      "available_bytes": 99, "compute_contexts": 1, "stagelease_owner": True}[event]
    w.observe(invalid)
    assert w.admission_events[-1]["issues"] == [event]
    assert "EXTERNAL" not in repr(w.admission_events)
    assert not w.samples


def test_reclaim_and_swap_are_visible_in_admission():
    w = window()
    w.observe(healthy_sample(0))
    w.observe(dict(healthy_sample(2*NS), vmstat={"oom_kill": 1}, swap_used_bytes=1024))
    assert w.admission_events[-1]["issues"] == ["vmstat", "swap_used_bytes"]
    assert len(w.samples) == 1


def close_snapshot(*, unstable=False, change=None):
    counters = dict.fromkeys(host.COUNTERS, 0)
    if change:
        counters[change] = 1
    snap = dict(samples=[dict(vmstat=counters.copy()) for _ in range(5)],
                foreign_cuda_processes=[], ollama_models=[], blocking_vmstat_deltas={},
                host_available_bytes=host.POLICY.minimum_host_available_bytes,
                disk_free_bytes=host.POLICY.minimum_disk_free_bytes, memory_psi_avg10=0,
                host_available_spread_bytes=host.POLICY.maximum_available_spread_bytes + int(unstable))
    return dict(cgroup_state="removed", host_snapshot=snap,
                process=dict(terminated=True, pid=0, running=False, restarting=False,
                             oom_killed=False, exit_code=0))


@pytest.mark.parametrize("event", ["cuda", "ollama", "oom", "live", "vmstat", "psi", "disk",
                                   "available", "samples", "exit", "restart", "pid"])
def test_spread_cannot_hide_other_postflight_risks(event):
    row = close_snapshot(unstable=True)
    snap = row["host_snapshot"]
    proc = row["process"]
    if event == "cuda":
        snap["foreign_cuda_processes"] = [42]
    elif event == "ollama":
        snap["ollama_models"] = ["loaded"]
    elif event == "oom":
        proc["oom_killed"] = True
    elif event == "live":
        row["cgroup_state"] = "populated"
    elif event == "vmstat":
        snap["blocking_vmstat_deltas"]["pswpin"] = 1
    elif event == "psi":
        snap["memory_psi_avg10"] = host.POLICY.maximum_psi_avg10
    elif event == "disk":
        snap["disk_free_bytes"] -= 1
    elif event == "available":
        snap["host_available_bytes"] -= 1
    elif event == "samples":
        snap["samples"].pop()
    elif event == "exit":
        proc["exit_code"] = 1
    elif event == "restart":
        proc["restarting"] = True
    elif event == "pid":
        proc["pid"] = 42
    assert not policy.spread_only(row, host.POLICY)


@pytest.mark.parametrize("event", ["recovered", "persistent", *host.COUNTERS])
def test_postflight_rechecks_only_spread_and_preserves_intervals(tmp_path, event):
    """El doble conserva el monitor global sin modificarlo ni cargar un modelo."""
    import json
    from unittest.mock import Mock

    bridge = event if event in host.COUNTERS else None
    samples = [close_snapshot(unstable=True), close_snapshot(unstable=event == "persistent", change=bridge),
               close_snapshot(unstable=True)]
    original = Mock(side_effect=samples)

    class TestPort:
        control = tmp_path
        postflight = original
        closing_sample = None

    fake = SimpleNamespace(ClosingHostPort=TestPort,
                           native_bytes=lambda row: json.dumps(row).encode(),
                           host=SimpleNamespace(POLICY=host.POLICY, MemoryGuard=host.MemoryGuard,
                                                _delta=host._delta, _memory_sample=None))
    case = tmp_path / "consulta-personal-8080-unit" / "personal-referentes"
    scope = dict(ordinary_profile="exterior-interactivo-nativo-v9", slots=[dict(id="unit")],
                 ground_truth_used=False, campaign_authorized=False)
    policy.install(fake, case, scope)
    result = TestPort().postflight({"operation_sha256": "a" * 64})
    assert original.call_count == (3 if event == "persistent" else 2)
    assert result is samples[original.call_count - 1]
    saved = sorted(tmp_path.glob("postflight-spread-*.json"))
    assert [json.loads(p.read_bytes()) for p in saved] == samples[:original.call_count - 1]
    assert result["host_snapshot"]["blocking_vmstat_deltas"] == ({bridge: 1} if bridge else {})
    assert policy.spread_only(result, host.POLICY) == (event == "persistent")
    assert not hasattr(host, "ordinary_budget")


def page_in(tick, pages=0):
    row = measurement(tick)
    row["vmstat"]["pswpin"] = pages
    return row


def test_small_host_read_needs_confirmation_and_keeps_raw_counter():
    rows = replay(page_in(0), page_in(1, 4), page_in(2, 4))
    assert rows[-2]["memory_guard"] == "WARNING"
    assert rows[-2]["observed_vmstat_deltas"] == {"pswpin": 4}
    assert rows[-1]["memory_guard_reason"] == "host_pagein_confirmed"
    assert replay(page_in(0), page_in(1, 4), page_in(2, 5), page_in(3, 6))[-1]["memory_guard"] == "STOP"
    assert replay(page_in(0), page_in(1, 4), page_in(5, 4))[-1]["memory_guard"] == "STOP"


def test_v07_isolated_live_read_uses_minute_budget_and_needs_confirmation():
    rows = replay(*[page_in(t) for t in range(12)], page_in(12, 24), page_in(13, 24))
    assert rows[-2]["memory_guard"] == "WARNING" and rows[-2]["isolated_minute_read"]
    assert rows[-1]["memory_guard_reason"] == "host_pagein_confirmed"
    assert replay(page_in(0), page_in(1, 24))[-1]["memory_guard"] == "STOP"
    assert not policy.Budget(host).isolated_read(page_in(0), page_in(1, 24),
        pressure="host_memory_pressure", available="host_available_bytes")


@pytest.mark.parametrize("event", ["too_many", "large", "rate", "out", "growth", "stock_drop", "local",
                                   "psi", "gpu", "oom", "reclaim", "new", "peak", "previous_read", "delay",
                                   "confirmation", "late_confirmation", "second", "minute", "budget", "missing"])
def test_minute_read_only_in_a_clean_live_interval(event):
    rows = [page_in(t) for t in range(12)]
    bad = page_in(12, 24)
    if event == "too_many":
        bad["vmstat"]["pswpin"] = 65
    elif event == "large":
        bad["vmstat"]["pswpin"] = 17554
    elif event == "rate":
        bad["monotonic_ns"] -= 3 * NS // 4
    elif event == "out":
        bad["vmstat"]["pswpout"] += 1
    elif event == "growth":
        bad["swap_used_bytes"] += 4096
    elif event == "stock_drop":
        bad["swap_used_bytes"] -= 1
    elif event == "local":
        bad["cgroup_memory"]["pressure"]["some"]["total_us"] = 1
    elif event == "psi":
        bad["host_memory_pressure"]["some"]["total_us"] = 1
    elif event == "gpu":
        bad["cuda"] = ["other"]
    elif event == "oom":
        bad["vmstat"]["oom_kill"] += 1
    elif event == "reclaim":
        bad["vmstat"]["pgscan_direct"] += 1
    elif event == "new":
        rows = rows[1:]
    elif event == "peak":
        bad["memory_peak_bytes"] = bad["memory_max_bytes"]
    elif event == "previous_read":
        rows = [page_in(t, int(t>0)) for t in range(15)]
        bad = page_in(15, 25)
    elif event == "delay":
        bad["monotonic_ns"] += 3*NS
    elif event == "confirmation":
        rows.append(bad)
        bad = page_in(13, 24)
        bad["memory_swap_current"] = 4096
    elif event == "late_confirmation":
        rows.append(bad)
        bad = page_in(16, 24)
    elif event == "second":
        rows.append(bad)
        bad = page_in(13, 25)
    elif event == "minute":
        rows.extend(page_in(t, 64) for t in range(12, 25))
        bad = page_in(25, 65)
    elif event == "budget":
        bad["memory_max_bytes"] = 33*2**30
    elif event == "missing":
        bad.pop("memory_peak_bytes")
    assert replay(*rows, bad)[-1]["memory_guard"] == "STOP"


def test_v08_two_small_reads_have_one_deadline_and_one_budget():
    rows = replay(page_in(0), page_in(1, 1), page_in(2, 2), page_in(3, 2))
    assert [r["memory_guard"] for r in rows] == ["OK", "WARNING", "WARNING", "OK"]
    assert rows[1]["read_start_ns"] == rows[2]["read_start_ns"]
    assert rows[2]["read_intervals"] == 2
    assert rows[-1]["memory_guard_reason"] == "host_pagein_confirmed"
    assert rows[-1]["read_elapsed_ns"] == 2*NS
    assert replay(page_in(0), page_in(1, 1), page_in(2, 2), page_in(5, 2))[-1]["memory_guard"] == "STOP"
    assert replay(page_in(0), page_in(1, 12), page_in(2, 17))[-1]["memory_guard"] == "STOP"
    assert replay(page_in(0), page_in(1, 17554))[-1]["memory_guard"] == "STOP"


@pytest.mark.parametrize("event", ["oom_kill", "pgscan_direct", "pgsteal_direct", "pswpout", "growth",
                                   "psi", "local", "swap", "cuda", "limit", "missing", "low"])
@pytest.mark.parametrize("tick", [2, 3])
def test_second_interval_and_confirmation_still_reject_risk(event, tick):
    rows = [page_in(i, min(i, 2)) for i in range(tick+1)]
    bad = rows[-1]
    if event in bad["vmstat"]:
        bad["vmstat"][event] += 1
    elif event == "growth":
        bad["swap_used_bytes"] += 1
    elif event == "psi":
        bad["host_memory_pressure"]["some"]["total_us"] += 1
    elif event == "local":
        bad["cgroup_memory"]["pressure"]["some"]["total_us"] += 1
    elif event == "swap":
        bad["memory_swap_current"] = 4096
    elif event == "cuda":
        bad["cuda"] = ["other"]
    elif event == "limit":
        bad["memory_peak_bytes"] = bad["memory_max_bytes"]
    elif event == "missing":
        bad["cgroup_memory"] = None
    elif event == "low":
        bad["host_available_bytes"] = 71 * 2**30
    assert replay(*rows)[-1]["memory_guard"] == "STOP"


@pytest.mark.parametrize("event", ["excess", "rate", "serial", "local", "oom_kill", "pswpout", "growth",
                                   "pgscan_direct", "pgsteal_direct", "headroom", "avg10", "swap", "cuda"])
def test_pagein_never_masks_risk(event):
    row = page_in(1, 1)
    if event == "excess":
        row["vmstat"]["pswpin"] = 17
    elif event == "rate":
        row["monotonic_ns"] = NS // 20
    elif event == "serial":
        row["vmstat"]["pswpin"] = 16
        assert replay(page_in(0), row, page_in(2, 16), page_in(3, 17))[-1]["memory_guard"] == "STOP"
        return
    elif event == "local":
        row["cgroup_memory"]["pressure"]["some"]["total_us"] = 1
    elif event in row["vmstat"]:
        row["vmstat"][event] += 1
    elif event == "growth":
        row["swap_used_bytes"] += 1
    elif event == "headroom":
        row["host_available_bytes"] = 71 * 2**30
    elif event == "avg10":
        row["host_memory_pressure"]["some"]["avg10"] = .01
    elif event == "swap":
        row["memory_swap_current"] = 1
    elif event == "cuda":
        row["cuda"] = ["outside"]
    assert replay(page_in(0), row)[-1]["memory_guard"] == "STOP"


def test_pagein_requires_clean_native_tail():
    w = window()
    w.host.COUNTERS = host.COUNTERS
    for tick in range(0, 71, 2):
        history = page_in(tick, int(tick >= 58))
        row = dict(healthy_sample(tick * NS), available_bytes=76 * 2**30, vmstat=history["vmstat"])
        w.observe(row)
        proof = w.evidence(now_ns=tick * NS, boot_id="boot", lease_revision=(1,))
        if tick >= 60:
            assert bool(proof) is (tick == 70)
    assert w.admission_events[-1]["issues"] == ["isolated_host_pagein"]
    assert len({r["vmstat"]["pswpin"] for r in proof[-5:]}) == 1


def test_decreasing_swap_does_not_erase_window_but_growth_still_does():
    w = window()
    w.host.COUNTERS = host.COUNTERS
    for tick in range(0, 61, 2):
        row = dict(healthy_sample(tick * NS), available_bytes=76 * 2**30, vmstat=page_in(0)["vmstat"],
                   swap_used_bytes=40960 if tick < 30 else 0)
        w.observe(row)
    assert w.evidence(now_ns=60*NS, boot_id="boot", lease_revision=(1,))
    assert w.admission_events[-1]["issues"] == ["swap_released"]
    w.observe(dict(row, monotonic_ns=62*NS, swap_used_bytes=4096))
    assert len(w.samples) == 1


@pytest.mark.parametrize("event", ["read", "partial", "gpu", "local", "exit", "delay", "oom", "swap",
                                   "reclaim", "second", "reset", "limit", "missing", "no_warning"])
def test_secondary_retrieval_guard_only_delegates_to_exact_confirmation(event):
    from research.dq_supervised_ct2l import CT2LMemoryGuard

    live = policy.guard_type(host)(allow_warning=event != "no_warning")
    pair = policy.PairedRetrievalGuard(CT2LMemoryGuard(), live)

    def diagnostic(row):
        group = row["cgroup_memory"]
        return dict(host=row, global_pressure=row["host_memory_pressure"], container_oom_killed=False,
                    local_pressure=group["pressure"], local_reclaim=group["stat"], memory_events=group["events"],
                    memory_current=row["cgroup_memory_current"], memory_swap_current=row["memory_swap_current"])

    first, after = page_in(0), page_in(1, 4)
    if event == "reset":
        first["vmstat"]["pswpin"] = 12
    pair.inspect(diagnostic(first))
    live.observe(first)
    if event == "partial":
        after["host_memory_pressure"]["some"]["total_us"] = 1
    elif event == "gpu":
        after["cuda"] = ["outside"]
    elif event == "local":
        after["cgroup_memory"]["pressure"]["some"]["total_us"] = 5
    elif event == "delay":
        after["monotonic_ns"] = 4 * NS
    elif event == "swap":
        after["memory_swap_current"] = 4096
    elif event == "reclaim":
        after["vmstat"]["pgscan_direct"] = 2
    elif event == "second":
        live.read_pending = True
    elif event == "limit":
        after["memory_peak_bytes"] = after["memory_max_bytes"]
    elif event == "missing":
        after["vmstat"]["pswpin"] = 32
    reading = diagnostic(after)
    reading["container_oom_killed"] = event == "oom"
    triggers, warning = pair.inspect(reading, cgroup_removed=event == "exit")
    if event != "read":
        assert triggers
        return
    assert not triggers and warning["original"][0]["metric"] == "pswpin"
    assert live.previous is first and not live.read_pending
    assert live.observe(after)["memory_guard"] == "WARNING"
    assert live.observe(page_in(2, 4))["memory_guard_reason"] == "host_pagein_confirmed"


@pytest.mark.parametrize("event", ["small", "large", "second", "gap", "swapout", "oom_kill",
                                   "pgscan_direct", "pgsteal_direct", "memory", "psi", "gpu", "growth", "late"])
def test_inner_dq_window_preserves_hard_veto_and_requires_fresh_full_check(monkeypatch, event):
    import time
    from pathlib import Path
    from research.dq_pilot_gb10_runtime_v1 import RuntimePolicy, evaluate_resource_guard
    from scripts.personal_8080_case import personal_dq_resources

    tick, calls = 0, []
    monkeypatch.setattr(time, "monotonic_ns", lambda: tick)
    monkeypatch.setattr(Path, "read_text", lambda p: "some total=4\nfull total=3\n")

    def snapshot():
        nonlocal tick
        second = bool(calls)
        tick += (13 if event == "late" else 8) * NS
        inc = 17 if event == "large" else 1
        rows = []
        for i in range(5):
            counters = dict(pswpin=inc if second or i else 0, pswpout=0, oom_kill=0, pgscan_direct=0, pgsteal_direct=0)
            if second and (event == "gap" or (event == "second" and i)):
                counters["pswpin"] += 1
            if i and event in ("oom_kill", "pgscan_direct", "pgsteal_direct", "swapout"):
                counters["pswpout" if event == "swapout" else event] += 1
            rows.append(dict(available=(71 if event == "memory" else 80)*2**30, vmstat=counters,
                             swap_used=int(i and event == "growth"), psi=0.01 if event == "psi" else 0,
                             gpu=["other"] if event == "gpu" else []))
        delta = {k:v - rows[0]["vmstat"][k] for k,v in rows[-1]["vmstat"].items()}
        calls.append(second)
        return dict(samples=rows, vmstat_deltas=delta, blocking_vmstat_deltas={k:v for k,v in delta.items() if v},
                    host_available_bytes=rows[0]["available"], memory_psi_avg10=rows[0]["psi"],
                    disk_free_bytes=100*2**30, foreign_cuda_processes=rows[0]["gpu"], ollama_models=[])

    rules = RuntimePolicy(mode="one_shot")
    result = personal_dq_resources(SimpleNamespace(snapshot=snapshot), rules, evaluate_resource_guard)
    assert bool(evaluate_resource_guard(result, rules)) == (event != "small")
    assert len(calls) == (2 if event in ("small", "second", "gap") else 1)


@pytest.mark.parametrize("event", ["clean", "exit", "removed", "another", "swapout", "local", "psi",
                                   "oom", "reclaim", "limit", "foreign", "delay", "growth"])
def test_personal_cpu_review_needs_clean_running_container_after_pagein(event):
    from research.dq_supervised_ct2l import CT2LMemoryGuard

    guard = policy.ReviewGuard(CT2LMemoryGuard(), host)

    def diagnostic(tick, pages=0):
        row = page_in(tick, pages)
        group = row["cgroup_memory"]
        return dict(host=row, global_pressure=row["host_memory_pressure"], container_oom_killed=False,
                    container_status="running", local_pressure=group["pressure"], local_reclaim=group["stat"],
                    memory_events=group["events"], memory_current=row["cgroup_memory_current"], memory_swap_current=0)

    assert guard.inspect(diagnostic(0)) == ([], None)
    triggers, warning = guard.inspect(diagnostic(1, 1))
    assert not triggers and warning["event"] == "host_pagein_pending"
    row = diagnostic(2, 1)
    if event == "exit":
        row["container_status"] = "exited"
    elif event == "another":
        row["host"]["vmstat"]["pswpin"] += 1
    elif event == "swapout":
        row["host"]["vmstat"]["pswpout"] += 1
    elif event == "local":
        row["local_pressure"]["some"]["total_us"] += 1
    elif event == "psi":
        row["global_pressure"]["some"]["total_us"] += 1
    elif event == "oom":
        row["memory_events"]["oom"] = 1
    elif event == "reclaim":
        row["local_reclaim"]["pgscan_direct"] += 1
    elif event == "limit":
        row["memory_current"] = 4 * 2**30
    elif event == "foreign":
        row["host"]["cuda"] = ["outside"]
    elif event == "delay":
        row["host"]["monotonic_ns"] += 4 * NS
    elif event == "growth":
        row["host"]["swap_used_bytes"] += 4096
    triggers, warning = guard.inspect(row, cgroup_removed=event == "removed")
    if event == "another":
        assert not triggers and warning["event"] == "host_pagein_pending" and warning["read_intervals"] == 2
        assert guard.inspect(diagnostic(3, 3))[0]
    elif event == "clean":
        assert not triggers and warning["event"] == "host_pagein_confirmed"
    else:
        assert triggers


@pytest.mark.parametrize("event", ["quiet", "shared", "missing", "no_lease", "amount", "busy", "own", "swapout",
                                   "oom", "pressure", "pending", "late", "repeated", "insufficient", "large"])
def test_exit_read_requires_bound_ack_and_exact_gpu_baseline(tmp_path, monkeypatch, event):
    from hashlib import sha256
    import json
    from scripts import personal_shared_gpu as gpu
    from research.dq_supervised_ct2l import CT2LMemoryGuard

    close, port, identity, row, check = exit_fixture(tmp_path, monkeypatch)
    guard = port.memory_guard
    previous = guard.previous
    for sample in (row, check):
        sample["host_memory_pressure"] = measurement(0)["host_memory_pressure"]
        sample["vmstat"]["pswpin"] = 20 if event == "large" else 1
    if event != "quiet":
        baseline = dict(version=gpu.VERSION, driver=gpu.DRIVER, mode="Default", contexts=1,
                        memory_mib=[170], gpu_pct=0, memory_pct=0)
        device = gpu.SharedDevice(host, baseline)
        monkeypatch.setattr(host, "personal_device", device, raising=False)
        monitor = tmp_path / "monitor.jsonl"
        record = json.loads(monitor.read_bytes())
        for sample in (previous, row, check, record):
            sample.update(compute_context_count=1, gpu_observation=dict(baseline),
                          permitted_cuda_contexts=1, own_device_descriptors=False)
        if event == "missing":
            record.pop("gpu_observation")
        monitor.write_bytes(json.dumps(record).encode() + b"\n")
        ack = tmp_path / "close-ack.json"
        ack.write_text(json.dumps(dict(json.loads(ack.read_bytes()),
                                       sample_sha256=sha256(monitor.read_bytes()).hexdigest())))
    if event == "no_lease":
        row.pop("permitted_cuda_contexts")
    elif event == "amount":
        check["gpu_observation"]["memory_mib"] = [175]
    elif event == "busy":
        row["gpu_observation"]["gpu_pct"] = 15
    elif event == "own":
        row["own_device_descriptors"] = True
    elif event == "swapout":
        row["vmstat"]["pswpout"] = 1
    elif event == "oom":
        check["vmstat"]["oom_kill"] = 1
    elif event == "pressure":
        row["host_memory_pressure"]["full"]["total_us"] = 12
    elif event == "pending":
        guard.read_pending = True
    elif event == "late":
        check["monotonic_ns"] += 4 * NS
    elif event == "repeated":
        check["vmstat"]["pswpin"] += 1
    elif event == "insufficient":
        check["host_available_bytes"] = 71 * 2**30
    confirmation = policy.confirm_exit(close, port, identity, row)
    guard.confirmation = row["confirmed_close"] = confirmation
    allowed = event in ("quiet", "shared")
    assert bool(confirmation) == allowed
    pair = policy.PairedRetrievalGuard(CT2LMemoryGuard(), guard)
    pair.original.previous = dict(host=previous)
    triggers, _ = pair.inspect(dict(host=row, global_pressure=row["host_memory_pressure"],
                                   container_oom_killed=False), cgroup_removed=True)
    assert bool(triggers) != allowed
    result = guard.observe(row, exited=True)
    assert (result["memory_guard"] == "OK") == allowed


def test_dq_receipt_checks_both_process_identities_and_the_validated_digest(tmp_path):
    import json
    from hashlib import sha256
    from src.tfg_phase0.dq56_ordinary_gate import CONTRACT

    identity = dict(operation_sha256="b" * 64, pid=53)
    gate = dict(identity, contract=CONTRACT, pid=1, host_unit_pid=53, host_worker_pid=77)
    raw = json.dumps(dict(identity, pid=1)).encode()
    (tmp_path / "worker-exited.json").write_bytes(raw)
    (tmp_path / "armed").write_text(json.dumps(gate))
    port = SimpleNamespace(control=tmp_path, output=tmp_path,
        plan=dict(files={"dq_supervised_close":"x"}, operation_sha256=identity["operation_sha256"]),
        _exited_worker=lambda _: (json.loads(raw), sha256(raw).hexdigest()))
    assert policy.exit_receipt(port, identity) == (gate, raw)
    for field in ("host_unit_pid", "host_worker_pid", "pid"):
        (tmp_path / "armed").write_text(json.dumps(dict(gate, **{field: 0})))
        with pytest.raises(ValueError):
            policy.exit_receipt(port, identity)
    (tmp_path / "armed").write_text(json.dumps(gate))
    (tmp_path / "worker-exited.json").write_bytes(raw+b" ")
    with pytest.raises(ValueError):
        policy.exit_receipt(port, identity)


@pytest.mark.parametrize("event", ["quiet", "absent", "oom", "failed", "busy", "cgroup", "page", "late",
                                   "reclaim", "local", "psi", "wrong_start", "wrong_lease", "other_context"])
def test_review_docker_exit_after_pagein_is_verified_twice(tmp_path, monkeypatch, event):
    from research.dq_supervised_ct2l import CT2LMemoryGuard
    from research.dq_pilot53_supervisor import container_observation
    from scripts import personal_shared_gpu as gpu
    from unittest.mock import Mock
    import json

    baseline = dict(version=gpu.VERSION, driver=gpu.DRIVER, mode="Default", contexts=1,
                    memory_mib=[170], gpu_pct=0, memory_pct=0)
    device = gpu.SharedDevice(host, baseline)

    def diagnostic(tick, pages=0):
        row = page_in(tick, pages)
        row.update(gpu_observation=dict(baseline), compute_context_count=1, permitted_cuda_contexts=1,
                   own_device_descriptors=False)
        group = row["cgroup_memory"]
        return dict(host=row, global_pressure=row["host_memory_pressure"], container_started_at="then",
                    container_oom_killed=False, container_status="running" if tick == 1 else "exited",
                    local_pressure=group["pressure"], local_reclaim=group["stat"], memory_events=group["events"],
                    memory_current=row["cgroup_memory_current"], memory_swap_current=0)

    cid, oid = "a"*64, "b"*64
    identity = dict(pid=25, operation_sha256=oid, container_name="reviewer", image_id="cpu",
                    container_id=cid, cgroup_path="/"+cid)
    state = dict(Status="exited", Pid=0, ExitCode=int(event=="failed"), Running=False, Restarting=False,
                 OOMKilled=event=="oom", StartedAt="other" if event=="wrong_start" else "then")
    if event == "busy":
        state["Running"] = True
    doc = dict(State=state, Id=cid, Image="cpu", Name="/reviewer",
               Config=dict(Labels={"atlas.dq.operation-sha256":oid}))
    (tmp_path/"armed").write_text(json.dumps(identity))
    (tmp_path/"cgroup.controllers").touch()
    owner = tmp_path/"owner.json"
    owner.write_text(json.dumps(dict(operation_sha256="wrong" if event=="wrong_lease" else oid)))
    if event != "absent":
        (tmp_path/"result.json").touch()
    if event == "cgroup":
        (tmp_path/cid).mkdir()
    port = SimpleNamespace(lease=SimpleNamespace(owner=owner), output=tmp_path, plan=identity,
                           _inspect=Mock(return_value=doc), _live=Mock())
    old, last, fresh = diagnostic(1), diagnostic(2, 3), diagnostic(3, 3)
    if event == "page":
        fresh["host"]["vmstat"]["pswpin"] += 1
    elif event == "late":
        fresh["host"]["monotonic_ns"] += 4*NS
    elif event == "reclaim":
        fresh["host"]["vmstat"]["pgscan_direct"] = 1
    elif event == "local":
        old["memory_swap_current"] = 4096
    elif event == "psi":
        fresh["global_pressure"]["some"]["total_us"] = 1
    elif event == "other_context":
        fresh["host"]["gpu_observation"]["memory_mib"] = [175]
    monkeypatch.setattr(policy, "sleep", lambda _: None)
    monkeypatch.setattr(host, "personal_device", device, raising=False)
    monkeypatch.setattr(host, "CGROUPS", tmp_path)
    monkeypatch.setattr(host, "_sample", Mock(return_value=fresh["host"]))
    monkeypatch.setattr(host, "_pressure", Mock(return_value=fresh["global_pressure"]))
    env = dict(host=host, container_observation=container_observation)
    guard = policy.ReviewGuard(CT2LMemoryGuard(), host, lambda row: policy.review_exit(env, port, identity, row))
    guard.inspect(old)
    triggers, warning = guard.inspect(last, cgroup_removed=True)
    if event == "quiet":
        assert not triggers and warning["event"] == "host_pagein_after_verified_exit"
        assert port._inspect.call_count == 2
    else:
        assert triggers


@pytest.mark.parametrize("event", ["read", "second", "gap", "swap", "wrong", "foreign", "failed", "busy",
                                   "clean_after_two", "over_total", "large", "mismatch", "never_clean"])
def test_review_rechecks_before_terminal_only_while_holding_its_lease(tmp_path, event):
    from unittest.mock import Mock
    from scripts.personal_shared_gpu import quiet_pageins
    import json

    first, following = close_snapshot(), close_snapshot()
    for i, record in enumerate((first, following)):
        snap = record["host_snapshot"]
        snap.update(host_available_bytes=80*2**30)
        for t, row in enumerate(snap["samples"]):
            row.update(monotonic_ns=(9*i+2*t)*NS, swap_used_bytes=0)
            row["vmstat"]["pswpin"] = int(bool(i or t))
    first["host_snapshot"]["blocking_vmstat_deltas"] = {"pswpin":1}
    start = following["host_snapshot"]["samples"][0]
    if event == "gap":
        start["monotonic_ns"] += 4*NS
    elif event == "second":
        start["vmstat"]["pswpin"] += 1
    elif event == "swap":
        start["swap_used_bytes"] = 4096
    elif event == "foreign":
        first["host_snapshot"]["foreign_cuda_processes"] = ["other"]
    elif event == "failed":
        first["process"]["exit_code"] = 2
    elif event == "busy":
        first["cgroup_state"] = "populated"
    observations = [first, following]
    if event in ("clean_after_two", "over_total", "large", "mismatch", "never_clean"):
        from copy import deepcopy
        observations.append(deepcopy(following))
        total = 0
        for i, pages in enumerate((17554 if event == "large" else 53,
                                   12 if event == "over_total" else 11, int(event == "never_clean"))):
            snap = observations[i]["host_snapshot"]
            snap["blocking_vmstat_deltas"] = {"pswpin": pages} if pages else {}
            for t, row in enumerate(snap["samples"]):
                row["monotonic_ns"] = (9*i + 2*t)*NS
                row["vmstat"]["pswpin"] = total + pages * (t >= 3)
            total += pages
        if event == "mismatch":
            first["host_snapshot"]["blocking_vmstat_deltas"] = {"pswpin": 1}
        assert not quiet_pageins(first["host_snapshot"], host.COUNTERS)
    original = Mock(side_effect=observations)
    owner = tmp_path / "owner.json"
    owner.write_text(json.dumps(dict(operation_sha256="b" if event == "wrong" else "a")))
    port = SimpleNamespace(lease=SimpleNamespace(owner=owner), output=tmp_path / "out",
                           plan=dict(component="personal_question_review", mode="real", operation_sha256="a"))
    local = SimpleNamespace(POLICY=host.POLICY, MemoryGuard=host.MemoryGuard, COUNTERS=host.COUNTERS,
        _delta=host._delta, _memory_sample=None, personal_device=True, CONFIRMATION_NS=3*NS,
        personal_pagein_observation=quiet_pageins)
    fake = SimpleNamespace(host=local, native_bytes=lambda row: json.dumps(row).encode(),
                           ClosingHostPort=SimpleNamespace(postflight=None, closing_sample=None))
    policy.install(fake, tmp_path / "consulta-personal-8080-unit" / "personal-referentes",
                   dict(ordinary_profile="exterior-interactivo-nativo-v9", slots=[dict(id="unit")],
                        ground_truth_used=False, campaign_authorized=False))
    args = (original, port, dict(operation_sha256="a"))
    if event == "wrong":
        with pytest.raises(ValueError):
            local.personal_review_postflight(*args)
        original.assert_not_called()
        return
    observed = local.personal_review_postflight(*args)
    expected = (3 if event in ("clean_after_two", "never_clean") else
                2 if event in ("read", "second", "gap", "swap", "over_total") else 1)
    assert original.call_count == expected
    assert bool(observed["host_snapshot"]["blocking_vmstat_deltas"]) != (event in ("read", "clean_after_two"))
    assert len(list(tmp_path.glob("postflight-pagein-*.json"))) == expected-1
    if expected == 2:
        assert json.loads(next(tmp_path.glob("postflight-pagein-*.json")).read_bytes()) == first


@pytest.mark.parametrize("event", ["quiet", "unbound", "previous_no_worker", "not_during", "two_percent",
                                   "no_receipt", "other", "failed", "high", "pressure", "guard", "oom",
                                   "identity", "late", "still_busy", "growth", "other_client", "removed",
                                   "missing", "page", "before", "after", "no_handoff", "owner_changed",
                                   "worker_descriptors_back", "receipt_changed", "new_compute_context",
                                   "unrelated_pressure", "unclean_second_read"])
def test_worker_exiting_during_gpu_read_requires_new_clean_measurement(tmp_path, monkeypatch, event):
    from unittest.mock import Mock
    from hashlib import sha256
    import json
    from scripts.personal_shared_gpu import SharedDevice, DRIVER, VERSION
    from scripts import dq56_host_close as close

    baseline = dict(version=VERSION, driver=DRIVER, mode="Default", contexts=1, gpu_pct=0,
                    memory_pct=0, memory_mib=[170])
    device = SharedDevice(host, baseline)
    monkeypatch.setattr(host, "personal_device", device, raising=False)
    monkeypatch.setattr(policy, "sleep", lambda x: None)
    guard = policy.guard_type(host)(allow_warning=True)
    identity = dict(operation_sha256="b"*64, pid=88)
    owner = tmp_path / "owner.json"
    owner.write_text(json.dumps(identity))
    proc = tmp_path / "worker-exited.json"
    receipt = dict(identity, contract=close.CLOSE_VERSION, exit_code=0, monotonic_ns=NS//2)
    if event == "before":
        receipt["monotonic_ns"] = 0
    elif event == "after":
        receipt["monotonic_ns"] = NS+1
    elif event == "failed":
        receipt["exit_code"] = 1
    proc.write_text(json.dumps(receipt))
    port = SimpleNamespace(control=tmp_path, plan=dict(identity), supervised_close=True, memory_guard=guard,
                           lease=SimpleNamespace(owner=owner))
    port._exited_worker = lambda key: close.ClosingHostPort._exited_worker(port, key)
    before, during, after = [dict(measurement(i), own_worker_alive=True, own_device_descriptors=False,
                            compute_context_count=1, initial_compute_context_count=1,
                            permitted_cuda_contexts=1, gpu_observation=dict(baseline)) for i in range(3)]
    before.update(compute_context_count=2, own_device_descriptors=True,
                  gpu_observation=dict(baseline, contexts=2, memory_mib=[170,299],gpu_pct=95))
    during.update(initial_compute_context_count=2, gpu_observation=dict(baseline, gpu_pct=1),
                  cuda=["cuda_outside_personal_policy"])
    if event == "unbound":
        owner.write_text(json.dumps(dict(operation_sha256="x")))
    elif event == "previous_no_worker":
        before["own_device_descriptors"] = False
    elif event == "not_during":
        during["initial_compute_context_count"] = 1
    elif event == "two_percent":
        during["gpu_observation"]["gpu_pct"] = 2
    elif event == "no_receipt":
        proc.unlink()
    elif event == "other":
        during["gpu_observation"]["memory_mib"] = [175]
    elif event == "high":
        during["cgroup_memory"]["events"]["high"] = 1
    elif event == "pressure":
        during["host_memory_pressure"]["some"]["total_us"] = 1
    elif event == "guard":
        during["memory_swap_current"] = 4096
    elif event == "oom":
        after["vmstat"]["oom_kill"] += 1
    elif event == "identity":
        after["cgroup_memory"]["inode"] += 1
    elif event == "late":
        after["monotonic_ns"] += 2*NS
    elif event == "still_busy":
        after["gpu_observation"]["gpu_pct"] = 1
    elif event == "growth":
        after["swap_used_bytes"] += 1
    elif event == "other_client":
        after["compute_context_count"] = 2
    elif event == "removed":
        after["cgroup_memory"] = None
    elif event == "missing":
        after["own_worker_alive"] = False
    elif event == "page":
        after["vmstat"]["pswpin"] += 1
    elif event == "no_handoff":
        during["own_device_descriptors"] = True
    elif event == "worker_descriptors_back":
        after["own_device_descriptors"] = True
    elif event == "new_compute_context":
        after["initial_compute_context_count"] = 2
    elif event == "unrelated_pressure":
        after["host_memory_pressure"]["full"]["total_us"] = 1000000

    def read_again(*args, **kwargs):
        if event == "owner_changed":
            owner.write_text(json.dumps(dict(operation_sha256="x")))
        if event == "receipt_changed":
            proc.write_text(json.dumps(dict(receipt, monotonic_ns=NS//2+1)))
        return after, "FAILED" if event == "unclean_second_read" else None
    collect = Mock(side_effect=read_again)
    guard.observe(before)
    out = policy.recheck_device_exit(close, collect, port, identity, during)
    assert guard.previous is before and collect.call_count <= 1
    if event == "quiet":
        assert collect.call_count == 1 and not out["cuda"] and out["gpu_exit_observation"] == during
        assert out["gpu_exit_receipt_sha256"] == sha256(proc.read_bytes()).hexdigest()
        assert guard.observe(out)["memory_guard"] == "OK"
    else:
        assert out["cuda"] == ["cuda_outside_personal_policy"]
