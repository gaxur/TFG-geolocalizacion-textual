"""Datos sintéticos para probar el enlace del monitor. Sin despacho ni inferencia."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

from scripts import development_ct2l_peak as peak
from src.tfg_phase0.dialogue_text_blocks import digest


def test_candidate_changes_only_before_ack():
    source = (Path(__file__).parents[4] / "scripts/dq56_host_close.py").read_bytes()
    candidate = peak.render(source)
    assert candidate.index('log.flush()') < candidate.index('peak = capture(') < candidate.index('publish(self.control / "close-ack')
    with pytest.raises(ValueError):
        peak.render(source + b"\n")


def line(row):
    return json.dumps(row).encode() + b"\n"


@pytest.fixture
def simulated(tmp_path, monkeypatch):
    op = digest("test")
    plan = dict(component="crosstext2loc", stage="E1", operation_sha256=op, operation_id="unit",
                session_id="session", mode="real", ground_truth_used=False, cgroup_memory_max=peak.LIMIT,
                contract_version="atlas-pgx-ct2l-cpu-qualification/v1", memory_swap_max_bytes=0,
                maximum_launches=1, retries=0, timeout_seconds=240)
    group = tmp_path / "atlas-dq56-unit.service"
    group.mkdir()
    monkeypatch.setattr(peak, "CGROUPS", tmp_path)
    monkeypatch.setattr(peak, "monotonic_ns", lambda: 40)
    for k, v in {"memory.max": peak.LIMIT, "memory.swap.max": 0, "memory.swap.current": 0,
                 "cpu.stat": "usage_usec 11", "memory.peak": 900, "cgroup.procs": 42}.items():
        (group / k).write_text(str(v))
    identity = dict(operation_sha256=op, pid=42, cgroup_path="/" + group.name, unit=group.name, invocation_id="run")
    exited = dict(operation_sha256=op, pid=42, exit_code=0, monotonic_ns=20)
    (tmp_path / "worker-exited.json").write_bytes(line(exited))
    fingerprint = sha256(line(exited)).hexdigest()
    psi = {k: dict(avg10=0.0, total_us=0) for k in ("some", "full")}
    counters = dict(pgscan_direct=0, pgsteal_direct=0, pswpin=0, pswpout=0)
    local = dict(device=group.stat().st_dev, inode=group.stat().st_ino, stat=counters, pressure=psi,
                 events=dict(high=0, max=0, oom=0, oom_kill=0))
    row = dict(operation_sha256=op, cgroup_memory=local, vmstat=counters, cgroup_memory_current=600,
               host_memory_pressure=psi, host_available_bytes=50*peak.GIB, memory_guard="OK",
               swap_used_bytes=0, cuda=[], ollama=[], monotonic_ns=10)
    final = dict(row, monotonic_ns=30, worker_exited_sha256=fingerprint)
    (tmp_path / "monitor.jsonl").write_bytes(line(row) + line(final))
    return plan, identity, tmp_path, exited, fingerprint


@pytest.mark.parametrize("filename,value", [("memory.peak", None), ("memory.peak", "599"),
    ("memory.peak", str(peak.LIMIT+1)), ("memory.swap.current", "4"), ("memory.max", "1"),
    ("cgroup.procs", "42\n43"), ("close-ack.json", "{}"), ("worker-exited.json", "{}")])
def test_fail_closed_before_ack(simulated, filename, value):
    _, identity, control, *_ = simulated
    path = (control if filename.endswith(".json") else control / identity["unit"]) / filename
    if value is None:
        path.unlink()
    else:
        path.write_text(value)
    with pytest.raises((ValueError, FileNotFoundError)):
        peak.capture(*simulated)


def test_close_linked_to_full_monitor_and_release(simulated):
    plan, identity, control, _, fingerprint = simulated
    receipt = peak.capture(*simulated)
    assert receipt["peak"] == 900
    (control / "ct2l-peak.json").write_bytes(line(receipt))
    monitor = control / "monitor.jsonl"
    raw = monitor.read_bytes()
    ack = dict(worker_exited_sha256=fingerprint, monotonic_ns=30,
               sample_sha256=sha256(raw.splitlines(keepends=True)[-1]).hexdigest())
    (control / "close-ack.json").write_bytes(line(ack))
    last = dict(json.loads(raw.splitlines()[0]), monotonic_ns=50, cgroup_memory=None)
    monitor.write_bytes(raw + line(last))
    lease = {k: plan[k] for k in ("operation_id", "operation_sha256", "session_id")}
    terminal = dict(lease, status="SUCCEEDED", release_verified=True, postflight_sha256=digest("post"))
    release = dict(lease=lease, execution_id=identity["invocation_id"], cgroup_state="removed",
                   terminal_sha256=digest(terminal), postflight_sha256=digest("post"))

    def verify():
        return peak.reconcile(plan, control, terminal, release, receipt_sha256=digest(receipt),
                              monitor_sha256=sha256(monitor.read_bytes()).hexdigest(), release_sha256=digest(release))

    assert not verify()["certifies_composition"]
    release["execution_id"] = "different"
    with pytest.raises(ValueError):
        verify()
    release["execution_id"] = identity["invocation_id"]
    monitor.write_bytes(raw.replace(b"600", b"500") + line(last))
    with pytest.raises(ValueError):
        verify()


@pytest.mark.parametrize("scenario", [
    "E1", "absent", "missing_component", "missing_stage", "missing_contract",
    "generic", "dq_pilot", "qwen", "E0", "E2", "E3",
])
def test_candidate_wait_publishes_peak_before_ack_or_stops(simulated, scenario):
    """Prueba el bucle de espera candidato con la secuencia de cierre de DQ56."""
    from types import SimpleNamespace
    plan, identity, control, exited, _ = simulated
    source = Path(__file__).parents[4] / "scripts/dq56_host_close.py"
    ns = {"__name__": "candidate", "__file__": str(source)}
    exec(compile(peak.render(source.read_bytes()), str(source), "exec"), ns)
    ns["sleep"] = lambda _: None
    port = object.__new__(ns["ClosingHostPort"])
    port.plan, port.control = plan, control
    port.arm_failure = None
    port.supervised_close = True
    port.memory_guard = SimpleNamespace(observe=lambda *a, **k: dict(memory_guard="OK"))
    port._ours = lambda _: dict(MainPID="0" if (control / "close-ack.json").exists() else "42",
                                SubState="exited", Result="success", ExecMainStatus="0")
    exit_file = control / "worker-exited.json"
    exit_file.write_bytes(line(dict(exited, contract=ns["CLOSE_VERSION"])))
    path = control / "monitor.jsonl"
    baseline, row = path.read_bytes().splitlines(keepends=True)
    path.write_bytes(baseline)
    final = dict(json.loads(row), cgroup_memory=None, monotonic_ns=50)
    port.closing_sample = lambda identity, exited: (final if exited else json.loads(row), None)
    if scenario == "generic":
        port.plan = {k: plan[k] for k in ("operation_id", "operation_sha256")}
    elif scenario in ("dq_pilot", "qwen"):
        port.plan = dict(plan, component=scenario, contract_version="other")
    elif scenario.startswith("E"):
        port.plan = dict(plan, stage=scenario)
    elif scenario.startswith("missing_"):
        port.plan = plan.copy()
        del port.plan[{"missing_component": "component", "missing_stage": "stage",
                       "missing_contract": "contract_version"}[scenario]]
    if scenario == "absent":
        (control / identity["unit"] / "memory.peak").unlink()
    published = []
    original = ns["publish"]

    def log(path, payload):
        published.append(path.name)
        original(path, payload)

    ns["publish"] = log
    result = port.wait(identity, timeout=1)
    if scenario == "E1":
        assert published == ["ct2l-peak.json", "close-ack.json"]
        assert result["status"] == "SUCCEEDED"
        receipt = json.loads((control / published[0]).read_bytes())
        assert receipt["peak"] == 900
        raw = b"".join(path.read_bytes().splitlines(keepends=True)[:-1])
        assert receipt["monitor_prefix_sha256"] == sha256(raw).hexdigest()
        _, samples = peak._samples(raw, plan["operation_sha256"])
        child = dict(operation=plan["operation_sha256"], monitor=digest(samples), peak=900,
                     step=dict(memory_max=peak.LIMIT), begin_ns=1, release_ns=50)
        peak.verify_peak(samples, child, receipt, receipt_sha256=digest(receipt))
    elif scenario in ("generic", "dq_pilot", "qwen", "E0", "E2", "E3"):
        assert published == ["close-ack.json"] and result["status"] == "SUCCEEDED"
    else:
        assert not published and result["status"] == "STOPPED_MEMORY"
        assert result["stop_reason"] == "unverified_ct2l_peak"
