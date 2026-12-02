from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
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
