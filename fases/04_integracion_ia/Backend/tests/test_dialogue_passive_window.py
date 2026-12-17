from datetime import datetime, timedelta, timezone
from threading import Event, Lock
from types import SimpleNamespace

import pytest

from backend.atlas_api import dialogue_passive_window as stability


@pytest.mark.parametrize("event", ["memory_pulse", "missing_sample", "stagelease", "prior_cgroup", "swap"])
def test_stability_window_requires_continuous_idle_telemetry(event):
    host = SimpleNamespace(COUNTERS=("oom_kill",), POLICY=SimpleNamespace(
        minimum_host_available_bytes=100, maximum_psi_avg10=1, maximum_available_spread_bytes=10,
    ))
    window = stability.RollingStability(host)
    cadence = stability.CADENCE_NS
    last = 30 * cadence
    sample = {"boot_id": "boot", "lease_revision": (1,), "clock_offset_ns": 0,
              "stagelease_owner": False, "compute_contexts": 0, "previous_cgroups": {}, "ollama": [],
              "available_bytes": 110, "swap_used_bytes": 0, "vmstat": {"oom_kill": 0},
              "host_psi": {kind: {"avg10": 0.0, "total_us": 0} for kind in ("some", "full")}}
    for index in range(31):
        window.observe({**sample, "monotonic_ns": index * cadence})
    assert len(window.evidence(now_ns=last, boot_id="boot", lease_revision=(1,))) == 31
    assert window.evidence(now_ns=last + cadence + 1, boot_id="boot", lease_revision=(1,)) is None
    assert window.evidence(now_ns=last, boot_id="other-boot", lease_revision=(1,)) is None
    change = {
        "memory_pulse": {"host_psi": {**sample["host_psi"], "some": {"avg10": 0.0, "total_us": 1}}},
        "missing_sample": {"monotonic_ns": last + 2 * cadence},
        "stagelease": {"lease_revision": (2,)},
        "prior_cgroup": {"previous_cgroups": {"owned-operation": True}},
        "swap": {"swap_used_bytes": 1},
    }[event]
    next_sample = {**sample, "monotonic_ns": last + cadence, **change}
    window.observe(next_sample)
    assert window.evidence(now_ns=next_sample["monotonic_ns"], boot_id="boot",
                           lease_revision=next_sample["lease_revision"]) is None


@pytest.fixture
def preflight_monitor(monkeypatch):
    now = 60 * stability.CADENCE_NS
    rows = ({"monotonic_ns": now - stability.DURATION_NS, "lease_revision": (1,), "boot_id": "boot"},
            {"monotonic_ns": now, "lease_revision": (1,), "boot_id": "boot"})
    monkeypatch.setattr(stability, "monotonic_ns", lambda: now)
    monitor = stability.ContinuousStability.__new__(stability.ContinuousStability)
    monitor.lock = Lock()
    monitor.window = SimpleNamespace(invalidate=lambda: None)
    monitor._evidence = lambda: rows
    monitor._collect = lambda: None
    return monitor


def test_mature_window_checks_cancellation_before_native_preflight(preflight_monitor):
    cancelled = Event()
    cancelled.set()
    receipts = []
    with pytest.raises(stability.StabilityVeto, match="cancelado"):
        preflight_monitor.preflight(lambda: pytest.fail("Preflight nativo tras cancelar"), cancelled=cancelled,
                                    expires=datetime.now(timezone.utc) + timedelta(minutes=1), save=receipts.append)
    assert [row["reason"] for row in receipts] == ["cancelled_or_expired_before_native_preflight"]


def test_waiting_preflight_checks_window_when_sampler_notifies(preflight_monitor):
    rows = preflight_monitor._evidence()
    reads = []
    notifications = iter((False, False, True))
    preflight_monitor.sample_ready = SimpleNamespace(wait=lambda _: next(notifications))
    preflight_monitor._identity = lambda: ("boot", (1,), False)

    def evidence():
        reads.append(True)
        return rows if len(reads) > 1 else None

    preflight_monitor._evidence = evidence
    receipts = []
    assert preflight_monitor.preflight(
        lambda: "native", cancelled=Event(),
        expires=datetime.now(timezone.utc) + timedelta(minutes=1), save=receipts.append,
    ) == "native"
    assert len(reads) == 3
    assert receipts[0]["verdict"] == "pass_clean" and receipts[0]["reused"] is False


def test_invalidated_handoff_preserves_evidence_and_records_final_veto(preflight_monitor):
    preflight_monitor._identity = lambda: ("boot", (2,), False)
    checked, receipts = [], []
    with pytest.raises(stability.StabilityVeto, match="caducó"):
        preflight_monitor.preflight(lambda: checked.append(True), cancelled=Event(),
                                    expires=datetime.now(timezone.utc) + timedelta(minutes=1), save=receipts.append)
    assert checked == [True]
    accepted_window, veto = receipts
    assert accepted_window["verdict"] == "pass_clean"
    assert veto["verdict"] == "blocked" and veto["reason"] == "window_invalidated_after_receipt"
    assert veto["invalidated_handoff_ns"] == accepted_window["handoff_ns"]


def test_preflight_identifies_an_elapsed_wait_without_touching_native(preflight_monitor, monkeypatch):
    now = iter((0, stability.DEADLINE_NS, stability.DEADLINE_NS))
    monkeypatch.setattr(stability, "monotonic_ns", lambda: next(now))
    preflight_monitor._evidence = lambda: None
    receipts = []
    with pytest.raises(stability.StabilityVeto) as blocked:
        preflight_monitor.preflight(lambda: pytest.fail("No hay ventana vigente"), cancelled=Event(),
                                    expires=datetime.now(timezone.utc) + timedelta(minutes=5), save=receipts.append)
    assert blocked.value.window_wait_elapsed and not blocked.value.window_invalidated
    assert receipts[0]["reason"] == "no_fresh_stability_window"


def test_native_preflight_reuses_four_mature_samples_and_rejects_changed_counters(tmp_path):
    monitor = stability.ContinuousStability.__new__(stability.ContinuousStability)
    monitor.lock = Lock()
    monitor._collect = lambda: None
    monitor._identity = lambda: ("boot", (1,), False)
    sample = {"boot_id": "boot", "lease_revision": (1,), "available_bytes": 110,
              "native_psi_avg10": 0.1, "swap_used_bytes": 5, "vmstat": {"oom_kill": 0}}
    cadence = stability.CADENCE_NS
    rows = tuple({**sample, "monotonic_ns": index * cadence} for index in range(31))
    monitor._evidence = lambda: rows
    fresh = {"monotonic_ns": 30 * cadence + 1, "host_available_bytes": 115, "memory_psi_avg10": 0.2,
             "swap_used_bytes": 5, "vmstat": {"oom_kill": 0}, "cuda": [], "ollama": []}
    monitor.host = SimpleNamespace(COUNTERS=("oom_kill",), _sample=lambda: fresh)
    observed = []
    proof = monitor.native_preflight_snapshot(tmp_path, on_sample=observed.append)
    assert proof["samples"] == observed and observed[-1] is fresh
    assert [row["monotonic_ns"] for row in observed] == [index * cadence for index in range(26, 30)] + [30 * cadence + 1]
    assert proof["snapshot_source"] == "continuous_and_native"
    assert (proof["host_available_bytes"], proof["host_available_spread_bytes"], proof["memory_psi_avg10"]) == (110, 5, 0.2)
    invalidated = []
    monitor.window = SimpleNamespace(invalidate=lambda: invalidated.append(True))
    fresh["vmstat"] = {"oom_kill": 1}
    with pytest.raises(stability.StabilityVeto, match="sonda vigente"):
        monitor.native_preflight_snapshot(tmp_path)
    assert invalidated == [True]


def test_native_history_schedule_uses_a_complete_series_despite_nearby_samples():
    fresh = 60_000
    offsets = (11_992, 9_222, 6_381, 4_980, 2_985, 1_906, 1_270)
    history = [{"monotonic_ns": (fresh - offset) * 1_000_000} for offset in offsets]
    schedule = stability.native_history_schedule(history, fresh * 1_000_000)
    assert schedule == tuple((fresh - offset) * 1_000_000 for offset in (9_222, 6_381, 4_980, 2_985))
    assert stability.native_history_schedule(history[2:], fresh * 1_000_000) == ()


@pytest.mark.parametrize("changes_during_wait", [False, True])
def test_native_preflight_can_align_the_fresh_sample_without_accepting_stale_history(
        tmp_path, monkeypatch, changes_during_wait):
    monitor = stability.ContinuousStability.__new__(stability.ContinuousStability)
    monitor.lock = Lock()
    monitor._collect = lambda: None
    monitor._identity = lambda: ("boot", (1,), False)
    invalidated = []
    monitor.window = SimpleNamespace(invalidate=lambda: invalidated.append(True))
    sample = {"boot_id": "boot", "lease_revision": (1,), "available_bytes": 110,
              "native_psi_avg10": 0.1, "swap_used_bytes": 5, "vmstat": {"oom_kill": 0}}
    times = [*range(0, 60_001, 2_000), 61_000]
    ready = tuple({**sample, "monotonic_ns": timestamp * 1_000_000} for timestamp in times)
    monitor._evidence = lambda: ready
    current = 61_100_000_000
    monkeypatch.setattr(stability, "monotonic_ns", lambda: current)
    waits, probes = [], []

    def wait(seconds):
        nonlocal current
        waits.append(seconds)
        current += round(seconds * 1e9)

    def probe():
        probes.append(current)
        return {"monotonic_ns": current, "host_available_bytes": 115, "memory_psi_avg10": 0.1,
                "swap_used_bytes": 5, "vmstat": {"oom_kill": int(changes_during_wait and len(probes) == 2)},
                "cuda": [], "ollama": []}

    monitor.stop = SimpleNamespace(wait=wait)
    monitor.host = SimpleNamespace(COUNTERS=("oom_kill",), _sample=probe)
    if changes_during_wait:
        with pytest.raises(stability.StabilityVeto, match="sonda vigente"):
            monitor.native_preflight_snapshot(tmp_path)
        assert invalidated == [True]
    else:
        proof = monitor.native_preflight_snapshot(tmp_path)
        observed = [row["monotonic_ns"] for row in proof["samples"]]
        assert proof["snapshot_source"] == "continuous_and_native"
        assert len(observed) == 5 and observed[-1] == probes[-1]
        assert observed[-1] - observed[0] >= 4 * stability.CADENCE_NS
    assert probes == [61_100_000_000, 62_100_000_000]
    assert waits == [1.0]


@pytest.mark.parametrize("fault", [None, "second_veto", "expired_window", "claim", "execution", "release"])
def test_handoff_renews_a_lost_window_only_before_native_claim(tmp_path, fault):
    operation = "operation"
    plan = {"operation_sha256": operation}
    expiry = datetime.now(timezone.utc) + timedelta(minutes=5)
    calls = []
    tracked = []
    lease = SimpleNamespace(root=tmp_path, owner=tmp_path / "owner.json")
    native = SimpleNamespace(preflight=lambda plan: plan)
    supervisor = SimpleNamespace(lease=lease, worker=native)

    def observe(check, *, cancelled, expires, save):
        assert expires == expiry and not cancelled.is_set()
        calls.append(check())
        save({"verdict": "blocked" if len(calls) == 1 or fault else "pass_clean"})
        if len(calls) == 1:
            if fault in {"claim", "execution", "release"}:
                (tmp_path / f"{operation}.{fault}.json").touch()
            raise stability.StabilityVeto("veto de prueba", window_invalidated=fault != "expired_window")
        if fault == "second_veto":
            raise stability.StabilityVeto("segundo veto", window_invalidated=True)
        return "preflight nativo"

    monitor = SimpleNamespace(lease=lease, preflight=observe, track_operation=tracked.append)
    with stability.handoff_preflight(monitor, supervisor, plan, {"expires_at": expiry.isoformat()}, Event(), tmp_path):
        if fault is None:
            assert native.preflight(plan) == "preflight nativo"
        else:
            with pytest.raises(stability.StabilityVeto):
                native.preflight(plan)
    assert calls == ([plan, plan] if fault in {None, "second_veto"} else [plan])
    assert len(list(tmp_path.glob("stability-*.json"))) == len(calls)
    assert tracked == ([operation] if fault == "claim" else [])
    assert native.preflight(plan) == plan


@pytest.mark.parametrize("outcome", ["ready", "ready_on_fourth", "ready_on_sixth", "second_timeout", "claimed", "cancelled"])
def test_handoff_waits_again_after_an_unconsumed_window_time_limit(tmp_path, outcome):
    operation = "operation"
    plan = {"operation_sha256": operation}
    expiry = datetime.now(timezone.utc) + timedelta(minutes=5)
    lease = SimpleNamespace(root=tmp_path, owner=tmp_path / "owner.json")
    cancelled = Event()
    waits, native_checks = [], []
    worker = SimpleNamespace(preflight=native_checks.append)
    supervisor = SimpleNamespace(lease=lease, worker=worker)
    options = {"window_attempts":4} if outcome == "ready_on_fourth" else {}
    retests = 3 if outcome == "ready_on_fourth" else 1
    wait_until = expiry
    if outcome == "ready_on_sixth":
        wait_until = expiry - timedelta(minutes=1)
        options = {"window_attempts": None, "wait_until": wait_until}
        retests = 5

    def observe(check, *, cancelled, expires, save):
        assert expires == wait_until
        waits.append(True)
        if len(waits) <= retests or outcome == "second_timeout":
            save({"verdict": "blocked", "reason": "no_fresh_stability_window"})
            if outcome == "claimed":
                lease.owner.touch()
            if outcome == "cancelled":
                cancelled.set()
            raise stability.StabilityVeto("Sin ventana vigente", window_wait_elapsed=True)
        save({"verdict": "pass_clean"})
        return check()

    monitor = SimpleNamespace(lease=lease, preflight=observe)
    with stability.handoff_preflight(monitor, supervisor, plan, {"expires_at": expiry.isoformat()}, cancelled, tmp_path, **options):
        if outcome.startswith("ready"):
            worker.preflight(plan)
        else:
            with pytest.raises(stability.StabilityVeto):
                worker.preflight(plan)
    assert native_checks == ([plan] if outcome.startswith("ready") else [])
    assert len(waits) == {"ready":2, "ready_on_fourth":4, "ready_on_sixth":6, "second_timeout":2}.get(outcome, 1)
    assert len(list(tmp_path.glob("stability-*.json"))) == len(waits)


def test_direct_monitor_preserves_released_result_and_tracks_unreleased_cgroups(tmp_path):
    operation = "operation"
    plan = {"operation_sha256": operation}
    expiry = datetime.now(timezone.utc) + timedelta(minutes=5)
    cgroups = tmp_path / "cgroups"
    group = cgroups / "worker"
    group.mkdir(parents=True)
    lease = SimpleNamespace(root=tmp_path, owner=tmp_path / "owner.json")
    host = SimpleNamespace(CGROUPS=cgroups, ollama_models=list, ProcSampleProvider=object)
    monitor = stability.ContinuousStability(host, lease, object(), previous_cgroups=lambda: {"external": True})
    native_preflight = lambda plan: plan
    native = SimpleNamespace(preflight=native_preflight, requires_continuous_stability=False)
    supervisor = SimpleNamespace(lease=lease, worker=native)

    with stability.handoff_preflight(monitor, supervisor, plan, {"expires_at": expiry.isoformat()}, Event(), tmp_path):
        (tmp_path / f"{operation}.claim.json").touch()

    assert native.preflight is native_preflight
    assert monitor._active_previous_cgroups() == {"external": True, operation: True}
    (tmp_path / f"{operation}.execution.json").write_text('{"cgroup_path":"/worker"}')
    (tmp_path / f"{operation}.release.json").touch()
    assert monitor._active_previous_cgroups() == {"external": True, "/worker": True}
    (tmp_path / f"{operation}.release.json").unlink()
    group.rmdir()
    assert monitor._active_previous_cgroups() == {"external": True, "/worker": True}
    (tmp_path / f"{operation}.release.json").touch()
    assert monitor._active_previous_cgroups() == {"external": True}
    assert not monitor.tracked


@pytest.mark.parametrize("cancel", [None, "before", "during"])
def test_cpu_preflight_runs_natively_and_tracks_its_claim_without_a_gpu_window(tmp_path, cancel):
    operation = "ct2l-cpu-operation"
    plan = {"operation_sha256": operation}
    expiry = datetime.now(timezone.utc) + timedelta(minutes=5)
    lease = SimpleNamespace(root=tmp_path, owner=tmp_path / "owner.json")
    native_checks, tracked = [], []
    cancelled = Event()
    if cancel == "before":
        cancelled.set()

    def native_preflight(current):
        native_checks.append(current)
        assert native.continuous_preflight_snapshot is None
        if cancel == "during":
            cancelled.set()
        return "muestras nativas"

    native = SimpleNamespace(preflight=native_preflight, requires_continuous_stability=False,
                             continuous_preflight_snapshot=None)
    supervisor = SimpleNamespace(lease=lease, worker=native)

    def unexpected_gpu_observation(*args, **kwargs):
        pytest.fail("CT2L CPU solicitó una ventana GPU")

    monitor = SimpleNamespace(lease=lease, reuse_native_preflight=True, preflight=unexpected_gpu_observation,
                              native_preflight_snapshot=unexpected_gpu_observation,
                              track_operation=tracked.append)

    with stability.handoff_preflight(monitor, supervisor, plan, {"expires_at": expiry.isoformat()}, cancelled, tmp_path):
        with pytest.raises(ValueError, match="otra operación"):
            native.preflight({"operation_sha256": "other"})
        if cancel is None:
            assert native.preflight(plan) == "muestras nativas"
            (tmp_path / f"{operation}.claim.json").touch()
        else:
            with pytest.raises(stability.StabilityVeto, match="cancelado"):
                native.preflight(plan)
    assert native_checks == ([] if cancel == "before" else [plan])
    assert tracked == ([operation] if cancel is None else [])
    assert native.preflight is native_preflight
    assert not list(tmp_path.glob("stability-*.json"))


def healthy_sample(tick, *, psi_some=0, psi_full=0):
    return {"boot_id": "boot", "lease_revision": (1,), "clock_offset_ns": 0, "monotonic_ns": tick,
            "stagelease_owner": False, "compute_contexts": 0, "previous_cgroups": {}, "ollama": [],
            "available_bytes": 110, "swap_used_bytes": 0, "vmstat": {"oom_kill": 0},
            "host_psi": {"some": {"avg10": 0.0, "total_us": psi_some},
                         "full": {"avg10": 0.0, "total_us": psi_full}}}


def observed_window():
    host = SimpleNamespace(COUNTERS=("oom_kill",), POLICY=SimpleNamespace(
        minimum_host_available_bytes=100, maximum_psi_avg10=1, maximum_available_spread_bytes=10,
    ))
    window = stability.RollingStability(host)
    window.observe(healthy_sample(0))
    return window


@pytest.mark.parametrize("change, category", [
    ({"vmstat": {"oom_kill": 1}}, "vmstat"), ({"swap_used_bytes": 1}, "swap_used_bytes"),
    ({"clock_offset_ns": 10_000_001}, "clock_offset"), ({"boot_id": "another"}, "boot_id"),
    ({"monotonic_ns": stability.MAX_SAMPLE_GAP_NS + 1}, "sampling_gap"), ({"lease_revision": (2,)}, "lease_revision"),
    ({"previous_cgroups": {"test": True}}, "invalid_sample"), ({"compute_contexts": 1}, "invalid_sample"),
    ({"available_bytes": 99}, "invalid_sample"),
])
def test_breaks_are_categorized_without_exposing_values_or_reusing_the_past(change, category):
    window = observed_window()
    window.observe({**healthy_sample(stability.CADENCE_NS), **change})
    assert dict(window.breaks) == {category: 1}
    assert len(window.samples) <= 1
    assert window.evidence(now_ns=stability.CADENCE_NS, boot_id="boot", lease_revision=(1,)) is None


@pytest.mark.parametrize("some, full", [(1, 0), (0, 1), (1, 1)])
def test_receipt_only_reports_counter_changes_inside_this_attempt(preflight_monitor, some, full):
    window = observed_window()
    window.breaks["lease_owned"] = 9
    preflight_monitor.window = window
    records = []

    def interrupted():
        window.observe(healthy_sample((1 + len(records)) * stability.CADENCE_NS, psi_some=some, psi_full=full))
        raise stability.StabilityVeto("Rechazo de la sonda", window_invalidated=True)

    def attempt():
        return preflight_monitor.preflight(interrupted, cancelled=Event(), save=records.append,
                                            expires=datetime.now(timezone.utc) + timedelta(seconds=90))

    for _ in range(2):
        with pytest.raises(stability.StabilityVeto) as blocked:
            attempt()
        assert blocked.value.window_invalidated
    expected = {key: 1 for key, changed in [("psi_some", some), ("psi_full", full)] if changed}
    assert records[0]["observed_breaks"] == expected
    assert "observed_breaks" not in records[1]
    assert all(r["verdict"] == "blocked" and r["reason"] == "window_invalidated_during_preflight" for r in records)


def test_diagnostics_cannot_replace_or_shorten_the_sixty_second_window():
    window = observed_window()
    cadence = stability.CADENCE_NS
    for i in range(1, 31):
        window.observe(healthy_sample(i * cadence, psi_full=1))
        assert window.evidence(now_ns=i * cadence, boot_id="boot", lease_revision=(1,)) is None
    window.observe(healthy_sample(31 * cadence, psi_full=1))
    rows = window.evidence(now_ns=31 * cadence, boot_id="boot", lease_revision=(1,))
    assert len(rows) == 31 and rows[-1]["monotonic_ns"] - rows[0]["monotonic_ns"] == 60_000_000_000
    assert dict(window.breaks) == {"psi_full": 1}
