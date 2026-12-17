from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
import socket
from types import SimpleNamespace
from threading import Event, Thread

import pytest

from src.tfg_phase0 import pgx_supervisor_dispatch as dispatch


SESSION = "399bc7e7-9b29-4205-b469-f60241b8d61a"


class Harness:
    def __init__(self):
        self.started = Event()
        self.blocked = False
        self.crash = False
        self.launches = 0

    def preflight(self, key, record):
        return {"ready": True}

    def run(self, key, record, cancelled):
        self.launches += 1
        self.started.set()
        if self.crash:
            raise OSError("test interrupted")
        if self.blocked:
            assert cancelled.wait(2)
            return self.terminal("CANCELLED")
        return self.terminal("SUCCEEDED")

    def recover(self, key, record):
        return self.terminal("FAILED")

    @staticmethod
    def terminal(status):
        return {"status": status, "terminal_sha256": "a" * 64, "release_sha256": "b" * 64}


def prepare(tmp_path, *, profile="custody-probe", overdue=False):
    base = tmp_path / "registry"
    base.mkdir(mode=0o700)
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    scope = {"contract": dispatch.CONTRACT, "session_id": SESSION, "profile": profile,
             "plan_sha256": "1"*64, "native_operation_sha256": "2"*64,
             "native_approval_sha256": None if profile == "custody-probe" else "3"*64,
             "mount_sha256": "4"*64, "timeout_seconds": 30, "custody_sha256": "5"*64}
    key = dispatch.digest(scope)
    expiry = datetime.now(timezone.utc) + timedelta(hours=-1 if overdue else 1)
    approval = {"operation_sha256": key, "authority_sha256": "6"*64,
                "expires_at": expiry.isoformat(), "maximum_launches": 1, "approved": True}
    operation = base / (key + ".json")
    operation.write_text(json.dumps({"scope": scope, "approval": approval}))
    operation.chmod(0o600)
    registry = base / "registry.json"
    registry.write_text(json.dumps({"contract": "atlas-pgx-dispatch-registry/v1",
                                    "operations": {key: sha256(operation.read_bytes()).hexdigest()}}))
    registry.chmod(0o600)
    return key, base, state, registry


def setup(tmp_path, **options):
    key, base, state, registry = prepare(tmp_path, **options)
    check = dispatch.Registry(base, publisher_uid=os.geteuid(),
                              registry_sha256=sha256(registry.read_bytes()).hexdigest())
    adapter = Harness()
    supervisor = dispatch.Dispatcher(check, state, {"custody-probe": adapter, "qwen-text": adapter}, custody_only=True)
    return supervisor, adapter, {"session_id": SESSION, "operation_sha256": key}, base


def send(supervisor, value, action):
    return supervisor.handle({**value, "action": action})


@pytest.mark.parametrize("extra", [{"cmd": "id"}, {"path": "/tmp"}, {"mounts": []}, {"env": {"HOME": "/"}}])
def test_excess_protocol_values_are_rejected(tmp_path, extra):
    supervisor, adapter, value, _ = setup(tmp_path)
    with pytest.raises(dispatch.Denied, match="PGX_INVALID_REQUEST"):
        send(supervisor, {**value, **extra}, "submit")
    assert adapter.launches == 0


def test_sealed_record_tampering_and_other_session(tmp_path):
    supervisor, adapter, value, base = setup(tmp_path)
    with pytest.raises(dispatch.Denied, match="PGX_INVALID_SCOPE"):
        send(supervisor, {**value, "session_id": "58938a94-25e5-4e00-ac23-b12fcc078ea9"}, "submit")
    location = base / (value["operation_sha256"] + ".json")
    location.write_bytes(location.read_bytes() + b"\n")
    with pytest.raises(dispatch.Denied, match="PGX_INVALID_SCOPE"):
        send(supervisor, value, "submit")
    assert adapter.launches == 0


def test_launch_is_used_once_and_status_matches_persistent_receipt(tmp_path):
    supervisor, adapter, value, _ = setup(tmp_path)
    assert send(supervisor, value, "status")["status"] == "PENDING"
    assert send(supervisor, value, "preflight")["status"] == "PREFLIGHT_OK"
    first = send(supervisor, value, "submit")
    assert first["status"] == "SUCCEEDED"
    assert send(supervisor, value, "submit") == send(supervisor, value, "status") == first
    assert adapter.launches == 1


def test_native_question_rejection_can_be_released_without_a_public_question(tmp_path):
    from src.tfg_phase0.dq_question_admission import native_rejection
    from src.tfg_phase0.pgx_supervisor_client import verify_terminal

    request_sha = "d" * 64
    raw_sha = "e" * 64
    decision = json.dumps({"decision": "REJECT", "reason_codes": ["question:incomplete"],
                           "publishable": False, "request_sha256": request_sha,
                           "raw_commit_sha256": raw_sha}).encode()
    native = json.dumps({
        "contract_version": "dq-pilot-generation-terminal-commit-v1", "status": "HOST_REJECTED",
        "request_sha256": request_sha,
        "refs": {"raw_commit_sha256": raw_sha, "host_decision_sha256": sha256(decision).hexdigest()},
    }).encode()
    assert native_rejection(native, decision + b" ", request_sha) is None
    issue = native_rejection(native, decision, request_sha)
    assert issue == "incomplete_question"
    key = "a" * 64
    destination = tmp_path / "receipt.json"
    accepted = {**Harness.terminal("INVALID_QUESTION"), "question_issue": issue}
    receipt = dispatch.Dispatcher._finish(key, destination, {"sha256": "c" * 64}, accepted)
    verify_terminal(receipt, key)
    assert "output_sha256" not in receipt
    with pytest.raises(dispatch.Denied, match="PGX_RELEASE_UNVERIFIED"):
        dispatch.Dispatcher._finish(key, destination, {"sha256": "c" * 64},
                                    {**accepted, "question_issue": "texto privado arbitrario"})


def test_explicit_transport_probe_leaves_operation_pending(tmp_path):
    supervisor, adapter, value, _ = setup(tmp_path)
    calls = []

    def transport(operation, record):
        assert operation == value["operation_sha256"]
        assert record["scope"]["session_id"] == value["session_id"]
        calls.append(operation)
        return {"launcher": "verified"}

    adapter.preflight_transport = transport
    result = send(supervisor, value, "preflight")
    assert result["proof_sha256"] == dispatch.digest({"launcher": "verified"})
    assert send(supervisor, value, "status")["status"] == "PENDING"
    assert adapter.launches == 0
    assert send(supervisor, value, "submit")["status"] == "SUCCEEDED"
    assert calls == [value["operation_sha256"]]


def test_cancel_is_owned_and_does_not_reload(tmp_path):
    supervisor, adapter, value, _ = setup(tmp_path)
    adapter.blocked = True
    with pytest.raises(dispatch.Denied, match="PGX_NO_OWNED_ACTIVE_OPERATION"):
        send(supervisor, value, "cancel")
    output = []
    thread = Thread(target=lambda: output.append(send(supervisor, value, "submit")))
    thread.start()
    assert adapter.started.wait(2)
    assert send(supervisor, value, "cancel")["status"] == "CANCEL_REQUESTED"
    thread.join(2)
    assert not thread.is_alive()
    assert output[0]["status"] == "CANCELLED"
    assert send(supervisor, value, "submit") == output[0] and adapter.launches == 1


def test_resume_after_interrupt_reconciles_without_launch(tmp_path):
    supervisor, adapter, value, _ = setup(tmp_path)
    adapter.crash = True
    with pytest.raises(OSError):
        send(supervisor, value, "submit")
    assert send(supervisor, value, "status")["status"] == "RESERVED"
    with pytest.raises(dispatch.Denied, match="PGX_OPERATION_CONSUMED"):
        send(supervisor, value, "submit")
    assert send(supervisor, value, "recover")["status"] == "FAILED"
    assert adapter.launches == 1


@pytest.mark.parametrize(("options", "error"), [
    ({"profile": "qwen-text"}, "PGX_PROFILE_DISABLED"),
    ({"overdue": True}, "PGX_APPROVAL_EXPIRED"),
])
def test_custody_class_and_expiry_prevent_launch(tmp_path, options, error):
    supervisor, adapter, value, _ = setup(tmp_path, **options)
    with pytest.raises(dispatch.Denied, match=error):
        send(supervisor, value, "submit")
    assert adapter.launches == 0


def test_listener_identity_allows_access_time_only(tmp_path):
    with socket.socket(socket.AF_UNIX) as server:
        path = tmp_path / "s"
        server.bind(str(path))
        fields = {name: getattr(path.lstat(), name) for name in (
            "st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_mtime_ns",
            "st_ctime_ns", "st_atime", "st_atime_ns")}
        original = dispatch._socket_identity(path.lstat())
        for name in fields:
            changed = SimpleNamespace(**{**fields, name: fields[name] + 1})
            assert (dispatch._socket_identity(changed) == original) == name.startswith("st_atime")


@pytest.mark.parametrize("action", ["connection", "replaced", "chmod", "missing"])
def test_listener_only_retires_its_own_endpoint(tmp_path, monkeypatch, action):
    tmp_path.chmod(0o2700)
    path = tmp_path / "s"
    runner = os.geteuid() + 1

    def stop_after_use(server):
        if action == "connection":
            with socket.socket(socket.AF_UNIX) as client:
                client.connect(str(path))
                server.handle_request()
        elif action == "replaced":
            path.unlink()
            path.write_text("ajeno")
        elif action == "chmod":
            path.chmod(0o600)
        else:
            path.unlink()

    monkeypatch.setattr(dispatch.BoundedServer, "serve_forever", stop_after_use)
    dispatch.serve(path, runner, None)
    if action == "replaced":
        assert path.read_text() == "ajeno"
    elif action == "chmod":
        assert path.is_socket()
    else:
        assert not path.exists()
        dispatch.serve(path, runner, None)
        assert not path.exists()
