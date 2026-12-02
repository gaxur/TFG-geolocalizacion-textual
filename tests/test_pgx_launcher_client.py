from datetime import datetime, timezone
import os

import pytest

from src.tfg_phase0.pgx_launcher_client import LauncherClient
from src.tfg_phase0.pgx_restricted_launcher import RestrictedLauncher
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest

SESSION = "694fa4d1-b02c-44d8-86c6-33e9b08feef4"
NATIVE = "7c78a79b-584a-4278-9d99-a05623f85597"
NATIVE_HASH = "b" * 64
UNIT = f"atlas-dq56-{NATIVE}.service"


def row(active):
    if not active:
        return {"LoadState": "not-found"}
    return {
        "LoadState": "loaded", "Description": "Atlas DQ56 " + NATIVE_HASH, "InvocationID": "c" * 32,
        "ControlGroup": "/user.slice/" + UNIT, "MainPID": "42", "ExecMainPID": "42",
        "ExecMainCode": "0", "ExecMainStatus": "0", "ActiveState": "active", "SubState": "running",
        "Result": "success",
    }


@pytest.fixture
def connected(tmp_path, monkeypatch):
    state = tmp_path / "state"
    state.mkdir(mode=0o700)
    scope = {"session_id": SESSION, "native_operation_sha256": NATIVE_HASH}
    key = digest(scope)
    client = LauncherClient(tmp_path / "launcher.sock", launcher_uid=os.geteuid() + 1, session_id=SESSION,
                            operation_sha256=key, native_id=NATIVE, native_sha256=NATIVE_HASH)
    actions = []
    current = row(False)

    def launch(argv):
        actions.append(("launch", argv))
        current.update(row(True))

    def stop(unit, identity):
        actions.append(("stop", unit, identity))
        current.update(MainPID="0", ControlGroup="", SubState="failed", ExecMainCode="2", ExecMainStatus="15")

    resolve = lambda session, incoming: (
        {"sha256": "1" * 64, "dispatch": {"scope": scope}}, {"sha256": "2" * 64},
        {"native_expected": {"operation_id": NATIVE}, "now": datetime(2026, 12, 2, tzinfo=timezone.utc)},
    )
    launcher = RestrictedLauncher(state, resolve_launch=resolve, launch=launch,
                                  inspect=lambda name: current, signal=stop)
    monkeypatch.setattr("src.tfg_phase0.pgx_restricted_launcher.launch_argv", lambda *args, **kwargs: ["fixture"])
    monkeypatch.setattr(client, "_exchange", lambda action: launcher.handle({**client.body, "action": action}))
    return client, current, actions


def test_restricted_launch_status_stop_and_duplicate(connected):
    client, current, actions = connected
    identity = client.start()
    assert client.status(identity)["MainPID"] == "42"
    with pytest.raises(Denied, match="PGX_LAUNCH_CONSUMED"):
        client.start()
    client.stop(identity)
    assert client.status(identity)["MainPID"] == "0"
    client.stop(identity)
    assert [a[0] for a in actions] == ["launch", "stop"]


def test_reused_unit_never_cancels_the_wrong_invocation(connected):
    client, current, actions = connected
    identity = client.start()
    current["InvocationID"] = "d" * 32
    with pytest.raises(Denied, match="PGX_LAUNCH_UNIT_DIVERGENT"):
        client.stop(identity)
    assert [a[0] for a in actions] == ["launch"]


def test_client_refuses_cross_operation_identity(connected):
    client, _, actions = connected
    identity = client.start()
    with pytest.raises(Denied, match="PGX_LAUNCHER_IDENTITY_DIVERGENT"):
        client.stop({**identity, "operation_sha256": "f" * 64})
    assert [a[0] for a in actions] == ["launch"]


def test_client_rechecks_identity_before_sending_stop(connected):
    client, _, actions = connected
    identity = client.start()
    with pytest.raises(Denied, match="PGX_LAUNCHER_RESPONSE_DIVERGENT"):
        client.stop({**identity, "invocation_id": "d" * 32})
    assert [a[0] for a in actions] == ["launch"]


def test_client_refuses_regular_file_as_socket(connected):
    client, _, _ = connected
    client.endpoint.write_text("fixture")
    with pytest.raises(Denied, match="PGX_UNTRUSTED_LAUNCHER_SOCKET"):
        LauncherClient._exchange(client, "launch")
