"""Permisos del intermediario de sistema y errores públicos de su gestor."""

from datetime import datetime, timezone
import os
from src.tfg_phase0.pgx_launcher_client import LauncherClient
from src.tfg_phase0.pgx_restricted_launcher import RestrictedLauncher
from src.tfg_phase0.pgx_supervisor_dispatch import digest
from pathlib import Path
import subprocess

import pytest

from scripts import pgx_launcher_service as service
from src.tfg_phase0.pgx_supervisor_dispatch import Denied


def status(**changes):
    values = dict(CapEff="e3", CapPrm="e3", CapBnd="e3", CapInh="0", CapAmb="0", NoNewPrivs="1")
    values.update(changes)
    return "".join(f"{key}:\t{value}\n" for key, value in values.items())


def test_launcher_accepts_declared_permissions():
    service.check_service_permissions(status())


@pytest.mark.parametrize("value", [False, None, 1, "true"])
def test_cuda_requires_thread_name_access_in_addition_to_device_nodes(value):
    proof = {} if value is None else {"own_thread_name_available": value}
    with pytest.raises(Denied, match="PGX_CUDA_THREAD_NAME_UNAVAILABLE"):
        service.check_cuda_probe(proof, service.DEVICES)
    service.check_cuda_probe(proof, set())


@pytest.mark.parametrize("value", [False, None, 1, "true"])
def test_cuda_requires_proc_controls_even_if_thread_name_writable(value):
    proof = {"own_thread_name_available": True}
    if value is not None:
        proof["proc_write_controls_denied"] = value
    with pytest.raises(Denied, match="PGX_CUDA_PROC_WRITES_UNVERIFIED"):
        service.check_cuda_probe(proof, service.DEVICES)
    service.check_cuda_probe(proof, set())
    positive = dict(proof, proc_write_controls_denied=True)
    with pytest.raises(Denied, match="PGX_CUDA_PROFILE_UNVERIFIED"):
        service.check_cuda_probe(positive, service.DEVICES)
    service.check_cuda_probe(dict(positive, cuda_thread_profile=service.CUDA_PROFILE), service.DEVICES)


@pytest.mark.parametrize("effective", ["63", "a3"])
def test_ceiling_alone_does_not_allow_switching_identity(effective):
    with pytest.raises(Denied, match="PGX_LAUNCHER_IDENTITY_CHANGE_UNAVAILABLE"):
        service.check_service_permissions(status(CapEff=effective, CapPrm=effective))


@pytest.mark.parametrize("delta", [
    {"CapInh": "80"}, {"CapAmb": "80"}, {"NoNewPrivs": "0"}, {"CapBnd": "1e3"},
    {"CapPrm": "63"}, {"CapEff": "e1"}, {"CapEff": "?"}, {"CapEff": "1e3"},
])
def test_rejects_missing_or_excessive_privileges(delta):
    with pytest.raises(Denied):
        service.check_service_permissions(status(**delta))


@pytest.mark.parametrize("check_only", [True, False])
def test_no_listener_when_only_config_is_valid(monkeypatch, check_only, capsys):
    monkeypatch.setattr(service.sys, "argv", ["launcher", "--config", "config"] + (["--check-config"] if check_only else []))
    monkeypatch.setattr(service, "bounded_file", lambda *args: b'{"socket":"/unused","supervisor_uid":1000}')
    monkeypatch.setattr(service, "configured_launcher", lambda settings: object())
    monkeypatch.setattr(service, "serve_launcher", lambda *args: pytest.fail("No debe abrir el canal"))
    monkeypatch.setattr(service.os, "umask", lambda mask: None)
    monkeypatch.setattr(Path, "read_text", lambda path: status(CapEff="63", CapPrm="63"))
    if check_only:
        service.main()
        assert capsys.readouterr().out.strip() == "PGX_LAUNCHER_CONFIG_OK"
    else:
        with pytest.raises(Denied, match="PGX_LAUNCHER_IDENTITY_CHANGE_UNAVAILABLE"):
            service.main()


@pytest.mark.parametrize("error,code", [
    (PermissionError(1, "detalle", "/privado"), "PGX_MANAGER_PERMISSION_DENIED"),
    (subprocess.TimeoutExpired(["privado"], 8), "PGX_MANAGER_TIMEOUT"),
])
def test_manager_does_not_retry_or_publish_private_errors(monkeypatch, error, code):
    calls = []

    def fail(*args, **kwargs):
        calls.append(kwargs)
        raise error

    monkeypatch.setattr(subprocess, "run", fail)
    with pytest.raises(Denied) as exc:
        service.UserManager(1000, 1000).run(("/usr/bin/true",))
    assert str(exc.value) == code and exc.value.__suppress_context__
    assert len(calls) == 1
    assert calls[0]["user"] == calls[0]["group"] == 1000 and calls[0]["extra_groups"] == ()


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
