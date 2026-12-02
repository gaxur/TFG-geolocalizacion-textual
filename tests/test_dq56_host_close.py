import errno
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def monitor(monkeypatch, tmp_path):
    from src import tfg_phase0

    pgx = Path(__file__).resolve().parents[2] / "TFG-geolocalizacion-textual-maplibre-pgx/src/tfg_phase0"
    monkeypatch.setattr(tfg_phase0, "__path__", [*tfg_phase0.__path__, str(pgx)])
    pytest.importorskip("research.dq_pilot56_host")
    from scripts.dq56_host_close import ClosingHostPort, host

    monkeypatch.setattr(host, "CGROUPS", tmp_path)
    plan = {"operation_id": "synthetic", "operation_sha256": "test"}
    port = ClosingHostPort(plan=plan, packet=tmp_path, checkpoint=None, control=tmp_path, output=tmp_path,
                           fetch_expected=lambda: {}, lease=None)
    port.arm_failure = None
    return port, host


@pytest.mark.parametrize("failure", [None, "running", "oom", "host", "missing_file_live", "unstable"])
def test_cgroup_disappearance_requires_clean_exit_and_intact_memory_guard(monitor, monkeypatch, tmp_path, failure):
    port, host = monitor
    identity = {"cgroup_path": "/owned"}
    active = {"MainPID": "42", "Result": "success", "SubState": "running"}
    clean = {"MainPID": "0", "Result": "success", "SubState": "exited", "ExecMainStatus": "0"}
    rechecked = active if failure == "running" else {**clean, "Result": "oom-kill"} if failure == "oom" else clean
    rows = iter([active, rechecked])
    monkeypatch.setattr(port, "_ours", lambda _: next(rows))
    group = tmp_path / "owned"
    if failure == "missing_file_live":
        group.mkdir()
    calls = []

    def sample(_path, *, exited):
        calls.append(exited)
        if not exited:
            filename = "/proc/pressure/memory" if failure == "host" else str(group / "memory.events")
            raise FileNotFoundError(errno.ENOENT, "missing", filename)
        return {"cgroup_memory": None, "cuda": [], "ollama": []}

    def observe(sample, *, exited):
        assert exited and sample["cgroup_exit_confirmed_after_sampling"]
        return {"memory_guard": "STOP" if failure else "OK"}

    monkeypatch.setattr(host, "_memory_sample", sample)
    port.memory_guard = SimpleNamespace(observe=observe)
    result = port.wait(identity, timeout=1)
    assert result["status"] == ("STOPPED_MEMORY" if failure else "SUCCEEDED")
    assert calls == ([False, True] if failure in (None, "unstable") else [False])


@pytest.mark.parametrize(
    ("state", "expected_status"),
    [("success", "SUCCEEDED"), ("technical", "FAILED"), ("race", "SUCCEEDED"),
     ("race_pressure", "STOPPED_MEMORY"), ("live_pressure", "STOPPED_MEMORY")],
)
def test_closing_monitor_applies_real_memory_guard(monitor, monkeypatch, tmp_path, state, expected_status):
    from scripts import dq56_host_close

    port, host = monitor
    identity = {"cgroup_path": "/owned"}
    running = {"MainPID": "42", "Result": "success", "SubState": "running"}
    clean = {"MainPID": "0", "Result": "success", "SubState": "exited", "ExecMainStatus": "0"}
    failed = {**clean, "Result": "exit-code", "SubState": "failed", "ExecMainStatus": "1"}
    second_row = {"success": clean, "technical": failed}.get(state, running)
    rows = iter([running, second_row, clean])
    monkeypatch.setattr(port, "_ours", lambda _: next(rows))
    monkeypatch.setattr(dq56_host_close, "sleep", lambda _: None)

    group = tmp_path / "owned"
    local_pressure = {key: {"avg10": 0.0, "total_us": 0} for key in ("some", "full")}
    local = {"pressure": local_pressure, "device": 1, "inode": 2,
             "stat": dict.fromkeys(host.DIRECT, 0), "events": dict.fromkeys(host.EVENTS, 0)}
    calls = []

    def sample(_path, *, exited):
        calls.append(exited)
        if len(calls) == 2 and state in {"race", "race_pressure"}:
            raise FileNotFoundError(errno.ENOENT, "missing", str(group / "memory.current"))
        pressure = 100 if len(calls) > 1 and state in {"race_pressure", "live_pressure"} else 0
        return {
            "cgroup_memory": None if exited else local,
            "cuda": [], "ollama": [], "monotonic_ns": len(calls) * 1_000_000_000,
            "host_available_bytes": host.POLICY.minimum_host_available_bytes,
            "memory_psi_avg10": pressure, "host_memory_pressure": local_pressure,
            "vmstat": dict.fromkeys(host.COUNTERS, 0),
        }

    monkeypatch.setattr(host, "_memory_sample", sample)
    result = port.wait(identity, timeout=2)
    last = json.loads((tmp_path / "monitor.jsonl").read_text().splitlines()[-1])
    assert result["status"] == expected_status
    assert not last.get("memory_telemetry_error")
    assert bool(last.get("cgroup_exit_confirmed_after_sampling")) == (state in {"race", "race_pressure"})
    if state in {"race_pressure", "live_pressure"}:
        assert last["memory_guard_reason"] == "host_psi_high"
