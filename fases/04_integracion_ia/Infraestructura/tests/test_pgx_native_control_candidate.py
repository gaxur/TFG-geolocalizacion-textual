from datetime import datetime, timedelta, timezone
import json
import os
from types import SimpleNamespace

import pytest

from src.tfg_phase0 import pgx_native_control_candidate as controls
from src.tfg_phase0 import pgx_supervisor_broker as supervisor_broker
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest


SESSION = "694fa4d1-b02c-44d8-86c6-33e9b08feef4"
OPERATION = "7c78a79b-584a-4278-9d99-a05623f85597"


@pytest.mark.parametrize("reuse_mature_window", [False, True])
def test_native_port_uses_fixed_channels_and_retains_live_snapshot(tmp_path, monkeypatch, reuse_mature_window):
    calls = []
    identity = {"pid": 42, "cgroup_path": "/owned"}
    row = {"ActiveState": "active", "MainPID": "42"}

    def stop(owned):
        assert owned == identity
        calls.append("stop")
        row["MainPID"] = "0"

    broker = SimpleNamespace(preflight=lambda: calls.append("preflight"),
                             start=lambda: identity, status=lambda owned: row, stop=stop)
    host = SimpleNamespace(CGROUPS=tmp_path, _cgroup=lambda pid: "/owned",
                           ollama_models=list, _stable=lambda path: {"samples": [0, 1, 2, 3, 4]})
    (tmp_path / "cgroup.controllers").touch()
    monkeypatch.setattr(controls, "pipeline_absent", lambda *a, **k: True)
    worker = supervisor_broker.BrokeredPort()
    worker.bind_controls(launcher=broker, inventory_socket=tmp_path / "inventory", inventory_uid=0, host=host)
    worker.plan, worker.control, worker.output = {"name": "fixture"}, tmp_path / "control", tmp_path / "output"
    worker.verify_packet = lambda: calls.append("verify_packet")
    worker.verify_view = lambda plan: calls.append("verify_view")
    worker._stopping_processes = lambda owned: row["MainPID"] != "0"
    worker.fetch_expected = lambda: {"fixture": True}
    if reuse_mature_window:
        worker.continuous_preflight_snapshot = lambda path: {"samples": [0, 1, 2, 3, 5],
                                                              "snapshot_source": "continuous_and_native"}
    preflight = worker.preflight(worker.plan)
    assert preflight["samples"] == [0, 1, 2, 3, 5 if reuse_mature_window else 4]
    assert ("snapshot_source" in preflight) is reuse_mature_window
    assert preflight["exclusive_pipeline_checked"] is True
    assert preflight["expected_operation_sha256"] == digest({"fixture": True})
    assert preflight["verified_plan_sha256"] == digest(worker.plan)
    assert worker.launch_registered(worker.plan) == identity
    worker.stop(identity)
    assert calls == ["verify_view", "verify_packet", "preflight", "stop"]


def test_native_port_returns_the_scoped_broker_veto(tmp_path, monkeypatch):
    queries = []
    worker = controls.BrokeredPort()
    worker.bind_controls(launcher=None, inventory_socket=tmp_path / "veto.sock", inventory_uid=0, host=None)

    def busy(endpoint, *, telemetry_uid):
        queries.append((endpoint, telemetry_uid))
        return False

    monkeypatch.setattr(controls, "pipeline_absent", busy)
    assert worker.pipeline_absent() is False
    assert queries == [(tmp_path / "veto.sock", 0)]


def test_factory_binds_only_the_registered_native_session(tmp_path):
    own_uid = os.geteuid()
    telemetry = supervisor_broker.ScopedHostTelemetry(object(), tmp_path / "inventory.sock", own_uid + 1, None)
    factory = supervisor_broker.brokered_port_factory({"launcher_socket": str(tmp_path / "launcher.sock"),
                                                     "inventory_socket": str(tmp_path / "inventory.sock"),
                                                     "launcher_uid": own_uid + 1, "inventory_uid": own_uid + 1},
                                                     object(), telemetry)
    expected = {"operation_id": OPERATION, "session_id": "dq-iterative-" + SESSION, "component": "qwen"}
    scope = {"profile": "qwen-text", "session_id": SESSION, "native_operation_sha256": digest(expected)}
    port = factory(SimpleNamespace, digest(scope), {"scope": scope}, expected, verify_packet=lambda: None)
    assert isinstance(port, supervisor_broker.BrokeredPort)
    assert port.launcher.native_id == OPERATION
    assert port.launcher.native_sha256 == digest(expected)
    assert port.scoped_telemetry is telemetry
    with pytest.raises(Denied, match="PGX_LAUNCH_PACKET_DIVERGENT"):
        factory(SimpleNamespace, "0" * 64, {"scope": scope}, expected)
    telemetry.shared = SimpleNamespace(scope_sha256="b"*64)
    with pytest.raises(Denied, match="PGX_GPU_PERMISSION_DIVERGENT"):
        factory(SimpleNamespace, digest(scope), {"scope":scope, "approval":{"authority_sha256":"a"*64}}, expected)
    registered = {"scope":scope, "approval":{"authority_sha256":"b"*64}}
    assert factory(SimpleNamespace, digest(scope), registered, expected).scoped_telemetry is telemetry


def test_protected_telemetry_uses_only_aggregates_and_registered_worker(tmp_path, monkeypatch):
    fd_checks = []
    clear, count = True, 0
    probes = ("_sample", "_cuda_pids", "ollama_models", "_other_pipeline_absent")

    def forbidden(*args, **kwargs):
        raise AssertionError("Sonda histórica fuera del alcance")

    def memory(*, target_pid, stage):
        assert target_pid is None and stage is None
        return {"vmstat": {"pswpin": 0}, "memory_psi_avg10": 0.0}

    host = SimpleNamespace(**dict.fromkeys(probes, forbidden), CGROUPS=tmp_path, COUNTERS=("pswpin",),
                           ProcSampleProvider=lambda: SimpleNamespace(sample=memory))
    telemetry = supervisor_broker.ScopedHostTelemetry(host, tmp_path / "inventory", 0,
                                                     SimpleNamespace(count=lambda: count))
    monkeypatch.setattr(supervisor_broker, "pipeline_absent", lambda *a, **k: clear)
    monkeypatch.setattr(supervisor_broker, "own_gpu_fds", lambda *args, alive: fd_checks.append(args) or alive())
    identity = {"cgroup_path": "/atlas-dq56-" + OPERATION + ".service", "pid": os.getpid()}
    with telemetry.monitor():
        assert host._sample()["cuda"] == [] and host._other_pipeline_absent()
        count = 1
        assert host._sample(identity["cgroup_path"])["cuda"] == host._cuda_pids() == ["aggregate_occupancy"]
        assert fd_checks == []
        telemetry.register(identity)
        assert host._sample("/unregistered")["cuda"] == ["aggregate_occupancy"]
        assert fd_checks == []
        own = host._sample(identity["cgroup_path"])
        assert own["own_device_descriptors"] is True and own["cuda"] == [] and own["compute_context_count"] == 1
        assert fd_checks == [(identity["cgroup_path"], tmp_path, os.getpid())]
        count = 2
        assert host._sample(identity["cgroup_path"])["cuda"] == ["aggregate_occupancy"]
        clear = False
        assert host.ollama_models() == ["atlas_unleased"] and not host._other_pipeline_absent()
        assert host._sample()["ollama"] == ["atlas_unleased"]
        telemetry.unregister(identity)
        assert telemetry.worker is None
    assert all(getattr(host, name) is forbidden for name in probes)


def test_registered_preflight_rejects_altered_native_plan(tmp_path):
    expected = {"operation_id": OPERATION, "session_id": "dq-iterative-" + SESSION, "component": "qwen"}
    native = digest(expected)
    plan = {"operation_sha256": native}
    folder = tmp_path / native
    folder.mkdir()
    packet = folder / "pending.json"
    packet.write_text(json.dumps({"expected": expected, "plan": plan}))
    packet.chmod(0o600)
    scope = {"profile": "qwen-text", "session_id": SESSION, "native_operation_sha256": native,
             "plan_sha256": digest(plan)}
    key = digest(scope)
    approval = {"operation_sha256": key, "approved": True, "maximum_launches": 1,
                "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()}
    registry = SimpleNamespace(get=lambda request: {"scope": scope, "approval": approval})
    calls = []
    preflight = controls.RegisteredPreflight(registry, tmp_path, packet_uid=os.geteuid(),
                                             probe=lambda *args: calls.append(args) or True)
    native_id, check = preflight.resolve(SESSION, key)
    assert native_id == OPERATION and not calls
    assert check() and calls == [(scope, folder, expected, plan)]
    packet.write_text(json.dumps({"expected": expected, "plan": {**plan, "changed": True}}))
    with pytest.raises(Denied, match="PGX_LAUNCH_PACKET_DIVERGENT"):
        preflight.resolve(SESSION, key)


def test_provisioned_stagelease_checks_binding_without_checkout(tmp_path, monkeypatch):
    from research import dq_pilot_stage_lease_v1 as stagelease

    def no_git():
        pytest.fail('A provisioned supervisor must resolve StageLease without Git')

    monkeypatch.setattr(stagelease, 'host_lease_root', no_git)
    root = tmp_path / 'stagelease'
    root.mkdir(mode=0o700)
    lock = root / 'lease.lock'
    lock.touch(mode=0o600)
    lock.chmod(0o600)
    lease = stagelease.StageLease.for_provisioned_host(root)
    assert lease.host and lease.root == root
    alias = tmp_path / 'alias'
    alias.symlink_to(root, target_is_directory=True)
    with pytest.raises(ValueError, match='provisionada divergente'):
        stagelease.StageLease.for_provisioned_host(alias)
    lock.chmod(0o640)
    with pytest.raises(ValueError, match='provisionada divergente'):
        stagelease.StageLease.for_provisioned_host(root)


def test_pid_namespace_is_specific_to_the_question_launch():
    from src.tfg_phase0.pgx_host_launch_policy import NATIVE, worker_namespace

    assert worker_namespace("dq-question") == ("--pid", "--kill-child=SIGKILL", "--mount-proc")
    assert all(not worker_namespace(profile) for profile in NATIVE if profile != "dq-question")


@pytest.mark.parametrize("condition", ["ok", "changed_child", "extra_process", "cuda", "memory", "background",
                                       "retired", "missing_close", "changed_invocation", "writer_failed"])
def test_broker_admits_only_the_bound_question_child(tmp_path, monkeypatch, condition):
    from src.tfg_phase0 import dq56_ordinary_gate as binding

    # Solo se observa un pidfd propio. La jerarquía, los metadatos de proc y CUDA son dobles.
    unit = "atlas-dq56-" + OPERATION + ".service"
    operation = "a" * 64
    child, parent = os.getpid(), os.getppid()
    identity = dict(pid=parent, cgroup_path="/" + unit, unit=unit,
                    invocation_id="1" * 32, operation_sha256=operation)
    members = tmp_path / unit / "cgroup.procs"
    members.parent.mkdir()
    members.write_text(f"{parent}\n{child}\n" + ("9999999\n" if condition == "extra_process" else ""))
    row = dict(MainPID=str(parent), ExecMainPID=str(parent), ActiveState="active", ControlGroup="/" + unit,
               InvocationID=identity["invocation_id"], Description="Atlas DQ56 " + operation)

    def metadata(pid, check_members):
        assert pid == child and check_members()
        return dict(Pid=[str(pid)], PPid=[str(parent)], NSpid=[str(child), "1"], TracerPid=["0"])

    monkeypatch.setattr(binding, "_process_fields", metadata)
    gate_file = tmp_path / "armed"
    def publish(path, data):
        if condition == "writer_failed":
            raise OSError("fixture")
        with path.open("xb") as stream:
            stream.write(data)

    host = SimpleNamespace(CGROUPS=tmp_path, publish=publish, native_bytes=lambda value: json.dumps(value).encode())
    port = supervisor_broker.BrokeredPort()
    port.native_profile, port.host_probes, port.control = "dq-question", host, tmp_path
    port.supervised_close, port.close_wrapper = condition != "missing_close", False
    port.plan = dict(operation_sha256=operation, timeout_seconds=300)
    port._ours = lambda checked: row if checked == identity else pytest.fail("Unidad ajena")
    port.arm_failure = object()
    idle = iter((True, condition != "background"))
    shared = SimpleNamespace(idle=lambda _: next(idle), check_time=lambda seconds: seconds == 300)
    telemetry = port.scoped_telemetry = supervisor_broker.ScopedHostTelemetry(host, tmp_path, 0, None, shared=shared)

    def sample(checked):
        assert checked == identity
        if condition == "changed_child":
            members.write_text(f"{parent}\n{child}\n9999999\n")
        if condition == "changed_invocation":
            row["InvocationID"] = "2" * 32
        if condition == "retired":
            monkeypatch.setattr(supervisor_broker, "poll", lambda: SimpleNamespace(
                register=lambda fd: None, poll=lambda _: [1]))
        return dict(cuda=condition == "cuda", ollama=False), dict(memory_guard="STOP" if condition == "memory" else "OK")

    port._monitor_memory = sample
    if condition == "ok":
        port.arm(identity)
        try:
            assert port.arm_failure is None
            assert json.loads(gate_file.read_bytes()) == {**identity, "pid": 1, "contract": binding.CONTRACT,
                                                         "host_unit_pid": parent, "host_worker_pid": child}
            assert telemetry.worker[0] == identity and telemetry.worker[3] == child
            telemetry.unregister(dict(identity, pid=child))
            assert telemetry.worker is not None
        finally:
            telemetry.unregister(identity)
    else:
        if condition == "memory":
            port.arm(identity)
        else:
            with pytest.raises((Denied, ValueError, OSError)):
                port.arm(identity)
        assert not gate_file.exists() and port.arm_failure is not None
    assert telemetry.worker is None
