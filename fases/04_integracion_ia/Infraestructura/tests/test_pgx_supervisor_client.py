from hashlib import sha256
import os
import socket
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from uuid import uuid4

import pytest

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.pgx_supervisor_client import SupervisorClient
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, decode, digest


@pytest.fixture
def endpoint():
    """Una ruta corta para AF_UNIX, independiente del nombre de prueba de pytest."""
    with TemporaryDirectory(prefix="pgx-") as directory:
        yield Path(directory).resolve() / "supervisor.sock"


def test_authenticated_receipt_gates_projection(tmp_path, endpoint):
    session = str(uuid4())
    operation = "a" * 64
    key = {"session_id": session, "operation_sha256": operation}
    outbox = tmp_path / "outbox"
    outbox.mkdir(mode=0o750)
    result = {**key, "native_terminal_sha256": "b" * 64, "release_sha256": "c" * 64, "text": "literal local"}
    payload = canonical_bytes(result) + b"\n"
    output = outbox / f"{operation}.json"
    output.write_bytes(payload)
    output.chmod(0o640)
    body = {"operation_sha256": operation, "status": "SUCCEEDED", "terminal_sha256": "b" * 64,
            "release_sha256": "c" * 64, "reservation_sha256": "d" * 64,
            "output_sha256": sha256(payload).hexdigest()}
    receipt = {**body, "sha256": digest(body)}
    client = SupervisorClient(endpoint, outbox, supervisor_uid=os.geteuid(), timeout_seconds=2)
    requests = []

    def respond(listener):
        connection, _ = listener.accept()
        with connection, connection.makefile("rb") as stream:
            requests.append(decode(stream.readline()))
            connection.sendall(canonical_bytes(receipt) + b"\n")

    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(str(endpoint))
        endpoint.chmod(0o660)
        listener.listen()
        thread = Thread(target=respond, args=(listener,), daemon=True)
        thread.start()
        returned = client.call("status", **key)
        thread.join(timeout=3)
    assert requests == [{"action": "status", **key}]
    assert client.read_released(returned, **key) == result
    with pytest.raises(Denied, match="PGX_TERMINAL_DIVERGENT"):
        client.read_released({**returned, "release_sha256": "e" * 64}, **key)
    with pytest.raises(Denied, match="PGX_PROJECTION_DIVERGENT"):
        client.read_released(returned, **{**key, "session_id": str(uuid4())})
    output.write_bytes(b"{}\n")
    with pytest.raises(Denied, match="PGX_PROJECTION_DIVERGENT"):
        client.read_released(returned, **key)


@pytest.mark.parametrize('reply,error', [(b'', ConnectionError), (b'{}', Denied)])
def test_closed_socket_is_recoverable_but_malformed_response_is_rejected(tmp_path, endpoint, reply, error):
    client = SupervisorClient(endpoint, tmp_path, supervisor_uid=os.geteuid(), timeout_seconds=2)

    def respond(listener):
        connection, _ = listener.accept()
        with connection, connection.makefile('rb') as stream:
            stream.readline()
            if reply:
                connection.sendall(reply)

    with socket.socket(socket.AF_UNIX) as listener:
        listener.bind(str(endpoint))
        endpoint.chmod(0o660)
        listener.listen()
        thread = Thread(target=respond, args=(listener,), daemon=True)
        thread.start()
        with pytest.raises(error):
            client.call('status', session_id=str(uuid4()), operation_sha256='a' * 64)
        thread.join(timeout=3)
