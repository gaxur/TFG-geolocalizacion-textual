import asyncio
from contextlib import asynccontextmanager
import errno
from hashlib import sha256
import json
import multiprocessing
import os
from pathlib import Path
import socket
from threading import Event, Thread
from time import monotonic, sleep
from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.atlas_api import dialogue_pgx
from scripts.pgx_probe_operational_channels import reject_socket_channel
from scripts import run_factorial_runtime
from src.tfg_phase0 import pgx_container_inventory as inventory
from src.tfg_phase0.pgx_observer_session import SessionObserverClient
from src.tfg_phase0.pgx_supervisor_dispatch import digest


@pytest.mark.parametrize("names,image,clear", [
    (["/atlas-ordinary-web"], "nginx:stable", True),
    (["/DQ-Pilot-stage"], "local-model:latest", False),
    (["/operation"], "local/crosstext2loc:gb10", False),
])
def test_docker_query_is_fixed_and_returns_only_a_veto(tmp_path, monkeypatch, names, image, clear):
    endpoint = tmp_path / "docker.sock"
    monkeypatch.setattr(inventory, "DOCKER_SOCKET", str(endpoint))
    payload = json.dumps([{"Names": names, "Image": image, "private_metadata": "discarded"}]).encode()
    request = []

    def daemon(listener):
        connection, _ = listener.accept()
        with connection, connection.makefile("rb") as stream:
            while line := stream.readline():
                request.append(line)
                if line == b"\r\n":
                    break
            connection.sendall(
                b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: "
                + str(len(payload)).encode() + b"\r\nConnection: close\r\n\r\n" + payload)

    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(str(endpoint))
        listener.listen()
        thread = Thread(target=daemon, args=(listener,), daemon=True)
        thread.start()
        assert inventory.DockerInventory().pipeline_absent() is clear
        thread.join(timeout=3)
    assert request[0] == b"GET /containers/json?all=0 HTTP/1.1\r\n"


def test_control_channel_probe_accepts_absent_and_rejects_reachable_paths(tmp_path):
    endpoint = str(tmp_path / "control.sock")
    assert reject_socket_channel(endpoint) == errno.errorcode[errno.ENOENT]
    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(endpoint)
        listener.listen()
        with pytest.raises(ValueError, match="alcanzable"):
            reject_socket_channel(endpoint)


def test_telemetry_transport_rejects_arbitrary_requests(tmp_path):
    endpoint = tmp_path / "atlas.sock"
    tmp_path.chmod(0o2750)
    ctx = multiprocessing.get_context("fork")
    queries = ctx.Value("i", 0)

    class FixedInventory:
        def pipeline_absent(self):
            with queries.get_lock():
                queries.value += 1
            return False

    daemon = ctx.Process(target=inventory.serve, args=(endpoint, os.geteuid()),
                         kwargs={"inventory_factory": FixedInventory})
    daemon.start()
    try:
        deadline = monotonic() + 3
        while not endpoint.exists() or endpoint.stat().st_mode & 0o777 != 0o660:
            assert daemon.is_alive() and monotonic() < deadline
            sleep(0.01)
        with socket.socket(socket.AF_UNIX) as connection:
            connection.settimeout(2)
            connection.connect(str(endpoint))
            connection.sendall(b"GET /anything\n")
            assert connection.recv(64) == b""
        assert queries.value == 0
        assert inventory.pipeline_absent(endpoint, telemetry_uid=os.geteuid()) is False
        assert queries.value == 1
    finally:
        daemon.terminate()
        daemon.join(timeout=3)


def fixture_operation():
    payload = {"input": "literal"}
    operation = {"operation_id": str(uuid4()), "session_id": str(uuid4()), "stage": "question",
                 "round": 0, "source": "supervised", "input_sha256": digest(payload)}
    return operation, payload


def fixture_receipt(dispatch):
    body = {"operation_sha256": dispatch, "status": "SUCCEEDED", "terminal_sha256": "b" * 64,
            "release_sha256": "c" * 64, "reservation_sha256": "d" * 64, "output_sha256": "e" * 64}
    return {**body, "sha256": digest(body)}


def test_dispatch_publishes_once_and_recovers_without_resubmit(tmp_path, monkeypatch):
    operation, payload = fixture_operation()
    dispatch, authority = "a" * 64, "f" * 64
    body = {"operation": operation, "operation_sha256": dispatch, "authority_sha256": authority}
    ticket = {**body, "sha256": digest(body)}
    monkeypatch.setattr(dialogue_pgx, "published_document", lambda *args: ticket)
    saved_receipt = fixture_receipt(dispatch)
    attempts = []
    marker = tmp_path / (dispatch + ".json")

    class Client:
        status = "PENDING"

        def call(self, action, **key):
            attempts.append(action)
            assert key == {"session_id": operation["session_id"], "operation_sha256": dispatch}
            if action == "status":
                return saved_receipt if self.status == "SUCCEEDED" else {"status": self.status}
            if action == "preflight":
                return {"status": "PREFLIGHT_OK"}
            if action == "recover":
                self.status = "SUCCEEDED"
                return saved_receipt
            assert action == "submit" and marker.exists()
            raise TimeoutError("resultado de entrega desconocido")

        def read_released(self, receipt, **key):
            assert receipt == saved_receipt
            return {"literal": "edificio"}

    client = Client()
    worker = dialogue_pgx.PGXWorkerPort(client, tmp_path, tmp_path, publisher_uid=os.geteuid() + 1,
                                       authority_sha256=authority, project=lambda op, inp, output: output)
    with pytest.raises(TimeoutError):
        worker(operation, payload, Event())
    with pytest.raises(dialogue_pgx.StageStopped, match="PGX_SUBMISSION_OUTCOME_UNKNOWN"):
        worker(operation, payload, Event())
    client.status = "RESERVED"
    terminal = worker(operation, payload, Event())
    assert terminal.released and terminal.result == {"literal": "edificio"}
    assert worker(operation, payload, Event()) == terminal
    assert attempts == ["status", "preflight", "submit", "status", "status", "recover", "status"]


def test_observer_envelope_is_bound_to_question_and_released_terminal(tmp_path, monkeypatch):
    operation, _ = fixture_operation()
    dispatch, authority = "a" * 64, "f" * 64
    terminal = fixture_receipt(dispatch)
    sid = operation["session_id"]
    request = {"query_id": "dev-7c9f", "description": "Miro a un edificio de piedra.",
               "question": {"round": 1, "question": "¿Qué forma tiene la entrada?", "clarifications": []},
               "prior_turns": []}
    envelope = {"session_id": sid, "request": request, "authorization_sha256": authority,
                "question_terminal_sha256": terminal["terminal_sha256"]}
    monkeypatch.setattr(dialogue_pgx, "published_document", lambda *args: envelope)
    worker = {"operation": operation, "terminal": {"released": True, "status": "SUCCEEDED",
              "telemetry": {"supervisor_terminal": terminal, "pgx_authority_sha256": authority}}}
    binder = dialogue_pgx.PGXQuestionBinding(Path(tmp_path), publisher_uid=os.geteuid() + 1)
    assert binder({"id": sid, "workers": [worker]}, request) == envelope
    envelope["question_terminal_sha256"] = sha256(b"otro terminal").hexdigest()
    with pytest.raises(dialogue_pgx.StageStopped, match="PGX_OBSERVER_SESSION_DIVERGENT"):
        binder({"id": sid, "workers": [worker]}, request)
    worker["terminal"]["released"] = False
    with pytest.raises(dialogue_pgx.StageStopped, match="PGX_OBSERVER_QUESTION_NOT_RELEASED"):
        binder({"id": sid, "workers": [worker]}, request)


def test_factorial_scopes_pgx_ports_to_model_stages(tmp_path, monkeypatch):
    from backend.atlas_api import main

    base = object()
    names = ("text", "retrieval", "question", "panel", "osm", "vlm")
    workers = SimpleNamespace(ports=dict.fromkeys(names, base), source="supervised", interactive_panel=True,
                              acquisition=SimpleNamespace(client=object()))
    store = SimpleNamespace(workers=workers, refinement_handoff=object())

    @asynccontextmanager
    async def lifespan(app):
        yield

    app = SimpleNamespace(state=SimpleNamespace(dialogue=SimpleNamespace(expanded=store)),
                          router=SimpleNamespace(lifespan_context=lifespan))
    monkeypatch.setattr(main, "create_app", lambda **kwargs: app)
    worker = lambda *args: None
    binding = lambda *args: None
    observer = SessionObserverClient(tmp_path / "observer.sock", {"custody_only": False})

    def run_campaign(directory, **kwargs):
        adapter = kwargs["execute"].__self__
        assert adapter.observer is observer and adapter.observer_binding is binding
        assert workers.ports == {name: worker if name in names[:3] else base for name in names}
        return "ok"

    monkeypatch.setattr(run_factorial_runtime, "run_campaign", run_campaign)
    args = SimpleNamespace(directory=tmp_path, maximum_new=0)
    profile = SimpleNamespace(ids=[])
    window = SimpleNamespace(admits_stage=lambda: True)
    result = asyncio.run(run_factorial_runtime.execute(
        args, {"sha256": "a" * 64, "runtime": {}}, [], profile, {}, observer, window,
        pgx_worker=worker, pgx_observer_binding=binding))
    assert result == "ok"
