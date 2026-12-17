import errno
from hashlib import sha256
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


@pytest.mark.parametrize(("matching_ack", "expected"), [(True, 0), (False, 125)])
def test_worker_waits_for_matching_close_ack(monitor, monkeypatch, tmp_path, matching_ack, expected):
    import os
    from scripts import dq56_host_close as close

    finished = tmp_path / "worker-exited.json"
    ack = tmp_path / "close-ack.json"

    def receive_ack(delay):
        assert delay > 0
        receipt = json.loads(finished.read_bytes())
        assert receipt["pid"] == os.getpid()
        assert receipt["operation_sha256"] == "test"
        assert receipt["exit_code"] == 0
        digest = sha256(finished.read_bytes()).hexdigest() if matching_ack else "different"
        ack.write_text(json.dumps({"worker_exited_sha256": digest}))

    monkeypatch.setattr(close, "sleep", receive_ack)
    assert close.await_cgroup_close(tmp_path, "test", 0) == expected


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


def test_closing_monitor_preserves_a_known_secondary_guard_veto(monitor, monkeypatch, tmp_path):
    from scripts.dq56_host_close import MemoryGuardVeto

    port, _ = monitor
    sample = {"historical_ct2l_guard": {"triggers": [{"metric": "global_reclaim_bytes",
                                                     "observed": 10084352, "threshold": 8388608}]}}

    def closing_sample(identity, *, exited):
        raise MemoryGuardVeto(sample, "ct2l_historical_guard_veto")

    monkeypatch.setattr(port, "_ours", lambda _: {"MainPID": "42", "Result": "success"})
    monkeypatch.setattr(port, "closing_sample", closing_sample)
    assert port.wait({"cgroup_path": "/owned"}, timeout=1)["status"] == "STOPPED_MEMORY"
    record = json.loads((tmp_path / "monitor.jsonl").read_bytes())
    assert record["memory_guard_reason"] == "ct2l_historical_guard_veto"
    assert record["historical_ct2l_guard"] == sample["historical_ct2l_guard"]
    assert not record.get("memory_telemetry_error")


@pytest.mark.parametrize("state", ["clean", "pending", "pressure", "vanished", "invalid_receipt",
                                   "non_object_receipt", "failed_worker"])
def test_supervised_close_requires_complete_sample_before_ack(monitor, monkeypatch, tmp_path, state):
    from scripts import dq56_host_close as close

    port, host = monitor
    port.supervised_command(["/usr/bin/true"])
    identity = {"cgroup_path": "/owned", "pid": 42, "operation_sha256": "test"}
    receipt = {"contract": close.CLOSE_VERSION, "operation_sha256": "test", "pid": 42,
               "monotonic_ns": 1, "exit_code": int(state == "failed_worker")}
    ready = tmp_path / "worker-exited.json"
    invalid_receipts = {"invalid_receipt": "{", "non_object_receipt": "[]"}
    ready.write_text(invalid_receipts.get(state, json.dumps(receipt)))
    ack = tmp_path / "close-ack.json"
    samples = []

    def row(_identity):
        if ack.exists() or state == "vanished":
            return {"MainPID": "0", "Result": "success", "SubState": "exited", "ExecMainStatus": "0"}
        return {"MainPID": "42", "Result": "success", "SubState": "running"}

    def sample(_group, *, exited):
        return {"monotonic_ns": len(samples) + 2, "cuda": [], "ollama": [],
                "cgroup_memory": None if exited else {"inode": 42}}

    def observe(sample, *, exited):
        samples.append(exited)
        if not exited:
            assert not ack.exists()
        verdict = "STOP" if state == "pressure" else "OK"
        if state == "pending" and len(samples) == 1:
            verdict = "WARNING"
        return {"memory_guard": verdict}

    monkeypatch.setattr(port, "_ours", row)
    monkeypatch.setattr(host, "_memory_sample", sample)
    monkeypatch.setattr(close, "sleep", lambda _: None)
    port.memory_guard = SimpleNamespace(observe=observe)
    expected = {"pressure": "STOPPED_MEMORY", "vanished": "STOPPED_MEMORY", "invalid_receipt": "STOPPED_MEMORY",
                "non_object_receipt": "STOPPED_MEMORY", "failed_worker": "FAILED"}
    assert port.wait(identity, timeout=1)["status"] == expected.get(state, "SUCCEEDED")
    if state in {"pressure", "vanished"} or state in invalid_receipts:
        assert not ack.exists()
        if state in invalid_receipts:
            record = json.loads((tmp_path / "monitor.jsonl").read_bytes())
            assert record["memory_guard_reason"] == "memory_telemetry_unavailable"
    else:
        assert samples == ([False, False, True] if state == "pending" else [False, True])
        evidence = json.loads(ack.read_bytes())
        records = (tmp_path / "monitor.jsonl").read_bytes().splitlines(keepends=True)
        assert evidence["worker_exited_sha256"] == sha256(ready.read_bytes()).hexdigest()
        assert evidence["sample_sha256"] == sha256(records[-2]).hexdigest()


def test_memory_stop_waits_for_descendants_even_after_main_pid_exits(monitor, monkeypatch, tmp_path):
    from scripts import dq56_host_close as close

    port, host = monitor
    group = tmp_path / "owned"
    group.mkdir()
    events = group / "cgroup.events"
    events.write_text("populated 1\nfrozen 0\n")
    identity = {"cgroup_path": "/owned", "unit": "owned"}
    monkeypatch.setattr(port, "_ours", lambda _: {"MainPID": "0", "ControlGroup": "/owned"})
    times = iter((0, 10, 10))
    monkeypatch.setattr(close, "monotonic", lambda: next(times))
    signals = []

    def command(*args):
        assert args[-1] == identity["unit"]
        signals.append(args[-2])
        if args[-2] == "--signal=KILL":
            events.write_text("populated 0\nfrozen 0\n")

    monkeypatch.setattr(host, "command", command)
    port.stop(identity)
    assert signals == ["--signal=TERM", "--signal=KILL"]


@pytest.mark.parametrize("state", ["empty", "populated", "wrong_unit", "live"])
def test_stopped_cgroup_cleanup_only_removes_the_confirmed_empty_unit(monitor, monkeypatch, tmp_path, state):
    port, _ = monitor
    group = tmp_path / "owned.service"
    group.mkdir()
    (group / "cgroup.events").write_text(f"populated {int(state == 'populated')}\nfrozen 0\n")
    unit = {"MainPID": "42" if state == "live" else "0", "ControlGroup": "/owned.service",
            "SubState": "exited", "ExecMainCode": "2"}
    monkeypatch.setattr(port, "_ours", lambda _: unit)
    removed = []
    monkeypatch.setattr(Path, "rmdir", lambda path: removed.append(path))
    identity = {"cgroup_path": "/owned.service", "unit": "wrong.service" if state == "wrong_unit" else group.name}
    if state == "wrong_unit":
        with pytest.raises(ValueError, match="unidad propia"):
            port._remove_stopped_cgroup(identity)
    else:
        port._remove_stopped_cgroup(identity)
    assert removed == ([group] if state == "empty" else [])


@pytest.mark.parametrize(("repeated_psi", "private_pid", "invalid_gate"),
                         [(False, False, False), (True, False, False), (False, True, False),
                          (True, True, False), (False, True, True)])
def test_mounted_dq_keeps_cgroup_live_for_the_native_psi_confirmation(
        monitor, monkeypatch, tmp_path, repeated_psi, private_pid, invalid_gate):
    from scripts import dq56_host_close, pgx_native_dq, pgx_native_dq_worker

    _, host = monitor
    port = pgx_native_dq.Port.__new__(pgx_native_dq.Port)
    port.plan = {"operation_id": "fixture", "operation_sha256": "a" * 64,
                 "files": {"dq_supervised_close": "b" * 64}}
    port.output, port.control = tmp_path / "execution", tmp_path / "control"
    port.output.mkdir()
    port.control.mkdir()
    port.supervised_close = True
    port.arm_failure = None
    port.cancelled = SimpleNamespace(is_set=lambda: False)
    port.memory_guard = host.MemoryGuard(allow_warning=True)
    identity = {"operation_sha256": "a" * 64, "pid": 42, "cgroup_path": "/owned"}
    gate = ({**identity, "contract": pgx_native_dq.ORDINARY_GATE, "pid": 1, "host_unit_pid": 42,
             "host_worker_pid": 43} if private_pid else identity)
    armed = port.control / "armed"
    armed.write_text(json.dumps([] if invalid_gate else gate))
    armed.chmod(0o600)
    ready = port.output / "worker-exited.json"
    ack = port.control / "close-ack.json"
    samples = []

    def pressure(total):
        return {key: {"avg10": 0.0, "total_us": total} for key in ("some", "full")}

    def sample(_cgroup, *, exited):
        samples.append(exited)
        number = len(samples)
        if number == 1:
            ready.write_text(json.dumps({"contract": pgx_native_dq_worker.CLOSE_VERSION, "pid": gate["pid"],
                                         "operation_sha256": "a" * 64, "exit_code": 0,
                                         "monotonic_ns": 1_100_000_000}))
            ready.chmod(0o600)
        host_psi = 0 if number == 1 else 15 if number == 2 or not repeated_psi else 30
        local = {"device": 1, "inode": 2, "stat": dict.fromkeys(host.DIRECT, 0),
                 "events": dict.fromkeys(host.EVENTS, 0), "pressure": pressure(0)}
        return {"cuda": [], "ollama": [], "monotonic_ns": number * 1_000_000_000,
                "host_available_bytes": host.POLICY.minimum_host_available_bytes, "memory_psi_avg10": 0,
                "host_memory_pressure": pressure(host_psi), "vmstat": dict.fromkeys(host.COUNTERS, 0),
                "cgroup_memory": None if exited else local}

    def row(_identity):
        if ack.exists():
            return {"MainPID": "0", "Result": "success", "SubState": "exited", "ExecMainStatus": "0"}
        return {"MainPID": "42", "Result": "success", "SubState": "running"}

    monkeypatch.setattr(port, "_ours", row)
    monkeypatch.setattr(host, "_memory_sample", sample)
    monkeypatch.setattr(dq56_host_close, "sleep", lambda seconds: None)
    terminal = port.wait(identity, timeout=1)
    reasons = [json.loads(line)["memory_guard_reason"] for line in (port.control / "monitor.jsonl").read_text().splitlines()]
    if invalid_gate:
        assert terminal["status"] == "STOPPED_MEMORY"
        assert reasons == ["baseline", "memory_telemetry_unavailable"]
        assert not ack.exists()
        return
    assert reasons[:2] == ["baseline", "isolated_host_psi_stall_pending"]
    if repeated_psi:
        assert terminal["status"] == "STOPPED_MEMORY"
        assert not ack.exists() and reasons[2] == "host_psi_stall_repeated"
    else:
        assert terminal["status"] == "SUCCEEDED"
        assert json.loads(ack.read_bytes())["worker_exited_sha256"] == sha256(ready.read_bytes()).hexdigest()
        assert reasons[2] == "isolated_host_psi_stall_confirmed"
        assert samples == [False, False, False, True]


def test_mounted_dq_worker_selects_private_cache_before_backend_import(tmp_path, monkeypatch):
    import runpy
    import sys
    from scripts import pgx_native_dq_worker as worker

    script = tmp_path / "run_dq_pilot17_generic_worker.py"
    # Solo se ejercitan la proyección y la entrada del proceso, sin importar Torch.
    script.write_text("import os\n" + "".join("# " + source + "\n" for source, _ in worker.REPLACEMENTS)
                      + "observed = os.environ['TORCHINDUCTOR_CACHE_DIR']\n"
                      + "assert observed == '/tmp/atlas-torchinductor'\n", encoding="utf-8")
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"plan": {"files": {
        "dq_supervised_close": sha256(Path(worker.__file__).read_bytes()).hexdigest(),
        "cuda_context_close": "a" * 64}}}))
    monkeypatch.setenv("TORCHINDUCTOR_CACHE_DIR", "/home/operator/cache")
    monkeypatch.setattr(sys, "argv", [worker.__file__, str(script), sha256(script.read_bytes()).hexdigest(),
                                      "--source-package-manifest", str(plan)])
    runpy.run_path(worker.__file__, run_name="__main__")


@pytest.mark.parametrize("matching", [False, True])
def test_mounted_dq_worker_only_exits_successfully_after_matching_ack(tmp_path, monkeypatch, matching):
    from scripts import pgx_native_dq_worker as worker

    output, control = tmp_path / "execution", tmp_path / "control"
    output.mkdir()
    control.mkdir()
    ready = output / "worker-exited.json"

    def acknowledge(_duration):
        receipt = json.loads(ready.read_bytes())
        (control / "close-ack.json").write_text(json.dumps({
            "contract": worker.CLOSE_VERSION, "monotonic_ns": receipt["monotonic_ns"] + 1,
            "worker_exited_sha256": sha256(ready.read_bytes()).hexdigest() if matching else "a" * 64,
            "sample_sha256": "b" * 64,
        }))

    monkeypatch.setattr(worker, "sleep", acknowledge)
    assert worker.wait_for_supervised_release(output, control, "c" * 64, 0) == (0 if matching else 125)


def test_supervised_reset_requires_a_fresh_healthy_sample(tmp_path, monkeypatch):
    from scripts import pgx_cuda_context_close as device

    path = tmp_path / "monitor.jsonl"
    now = 5_000_000_000
    monkeypatch.setattr(device, "monotonic_ns", lambda: now)
    row = dict(operation_sha256="b"*64, monotonic_ns=now-980_000_000, cuda=[], ollama=[], memory_guard="OK")
    path.write_text(json.dumps(row)+"\n")
    states = iter(["WARNING", "OK"])

    def sample(_seconds):
        nonlocal now
        now += 1_000_000_000
        with path.open("a") as log:
            log.write(json.dumps(dict(row, monotonic_ns=now, memory_guard=next(states)))+"\n")

    monkeypatch.setattr(device, "sleep", sample)
    device.wait_for_close_sample(path, row["operation_sha256"])
    assert now == 7_000_000_000
    for change in (dict(operation_sha256="c"*64), dict(cuda=["foreign"]), dict(ollama=["busy"]),
                   dict(memory_guard="STOP"), dict(monotonic_ns=now+1)):
        path.write_text(json.dumps({**row, "monotonic_ns":now, **change})+"\n")
        with pytest.raises(ValueError, match="no admisible"):
            device.wait_for_close_sample(path, row["operation_sha256"])

    def advance(_seconds):
        nonlocal now
        now += 500_000_000

    monkeypatch.setattr(device, "sleep", advance)
    path.write_text(json.dumps(row)+"\n{")
    with pytest.raises(ValueError, match="Sin muestra reciente"):
        device.wait_for_close_sample(path, row["operation_sha256"])
