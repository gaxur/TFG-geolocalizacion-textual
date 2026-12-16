"""Contrato público del observador, con datos sintéticos y canales locales efímeros."""
from contextlib import contextmanager
from io import BytesIO
from multiprocessing import Process
import os
from pathlib import Path
import socket
import tempfile
from time import monotonic, sleep

import pytest

from src.tfg_phase0 import factorial_observer as observer
from src.tfg_phase0.pgx_observer_session import SessionObserverClient, operation_sha256


REQUEST = {"query_id": "fixture", "description": "Veo una plaza.", "prior_turns": [],
           "question": {"round": 1, "question": "¿Qué se ve?", "clarifications": []}}
ENVELOPE = {"session_id": "00000000-0000-4000-8000-000000000001",
            "authorization_sha256": "2"*64, "question_terminal_sha256": "3"*64, "request": REQUEST}
MANIFEST = {"sha256": "a"*64, "model": "fixture", "timeout_seconds": 1, "observer_uid": os.geteuid()}
SAFE = {"observer_sha256": MANIFEST["sha256"], "request_sha256": observer.digest(REQUEST),
        "receipt_sha256": "b"*64, "answer": observer.UNKNOWN, "model": None, "cached": False,
        "elapsed_seconds": 0.1, "prompt_version": observer.PROTOCOL}
MARKER = "detalle privado de prueba"


class Fixture:
    """Sin archivos, referencias, generación ni concesiones reales."""
    manifest = MANIFEST

    def __init__(self, value, runner_uid):
        self.value = value
        self.config = {"runner_uid": runner_uid}

    def check_budget(self):
        if isinstance(self.value, str):
            raise observer.ObserverFailure(self.value)

    def answer(self, request):
        if request == ENVELOPE:
            return {**self.value, "session_id": ENVELOPE["session_id"],
                    "operation_sha256": operation_sha256(ENVELOPE)}
        return self.value


@contextmanager
def local_service(value, runner_uid=None):
    with tempfile.TemporaryDirectory() as name:
        path = Path(name) / "fixture.sock"
        service = Process(target=observer.serve, args=(path, Fixture(value, os.geteuid() if runner_uid is None else runner_uid)))
        service.start()
        try:
            end = monotonic() + 4
            while monotonic() < end and service.is_alive():
                if path.exists() and path.stat().st_mode & 0o777 == 0o660:
                    break
                sleep(.01)
            assert service.is_alive() and path.is_socket() and path.stat().st_mode & 0o777 == 0o660
            yield path
        finally:
            service.terminate()
            service.join(5)
            assert not service.is_alive()


def public_bytes(path, body):
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(3)
        conn.connect(str(path))
        assert observer.peer_uid(conn) == os.geteuid()
        conn.sendall(observer.canonical_bytes(body) + b"\n")
        with conn.makefile("rb") as stream:
            return observer.read_frame(stream)


@pytest.mark.parametrize("data", [
    b'{"a":1,"a":2}\n', b'{"nested":{"a":1,"a":1}}\n',
    b'{"value":NaN}\n', b'{"value":Infinity}\n', b'{"value":1e999}\n',
    b'{"action":"preflight"}', b'{}' + b' ' * observer.MAX_FRAME + b'\n',
])
def test_frames_have_a_single_finite_interpretation(data):
    with pytest.raises(ValueError):
        observer.read_frame(BytesIO(data))


def test_duplicate_fields_in_stored_evidence_are_rejected(tmp_path):
    p = tmp_path / "synthetic.json"
    seal = observer.digest({"value": 2})
    p.write_text('{"value":1,"value":2,"sha256":"' + seal + '"}')
    with pytest.raises(ValueError):
        observer.private_read(p)


@pytest.mark.parametrize("error, expected", [
    (MARKER, "OBSERVER_INPUT_OR_ARCHIVE_ERROR"),
    ("OBSERVER_BUDGET_EXHAUSTED", "OBSERVER_BUDGET_EXHAUSTED"),
    ("OBSERVER_HISTORY_MISMATCH", "OBSERVER_HISTORY_MISMATCH"),
])
def test_server_serializes_only_public_error_codes(error, expected):
    with local_service(error) as path:
        assert public_bytes(path, {"action": "preflight"}) == {"error": expected}


@pytest.mark.parametrize("change", [
    {"answer": "Coordenadas del lugar."}, {"private_note": MARKER}, {"answer": MARKER},
    {"model": "otro modelo"}, {"elapsed_seconds": -1}, {"cached": 1},
    {"prompt_version": "other"}, {"receipt_sha256": 7}, {"request_sha256": "9"*64},
])
def test_server_filters_at_source_before_sending(change):
    with local_service({**SAFE, **change}) as path:
        reply = public_bytes(path, {"action": "answer", "request": REQUEST})
        assert reply == {"error": "OBSERVER_INPUT_OR_ARCHIVE_ERROR"}


def test_socket_fixture_checks_peer_and_keeps_abstention():
    with local_service(SAFE) as path:
        client = observer.ObserverClient(path, MANIFEST)
        assert client.respond(REQUEST) == SAFE
        extended = SessionObserverClient(path, MANIFEST).respond(ENVELOPE)
        assert extended == {**SAFE, "operation_sha256": operation_sha256(ENVELOPE), "session_id": ENVELOPE["session_id"]}
        with pytest.raises(observer.ObserverFailure, match="OBSERVER_PEER_MISMATCH"):
            observer.ObserverClient(path, {**MANIFEST, "observer_uid": os.geteuid()+1}).respond(REQUEST)


def test_service_declines_an_unexpected_peer_before_result():
    with local_service(SAFE, runner_uid=os.geteuid()+1) as path:
        with pytest.raises(observer.ObserverFailure, match="OBSERVER_TRANSPORT_ERROR"):
            observer.ObserverClient(path, MANIFEST).respond(REQUEST)


@pytest.mark.parametrize("reply", [
    {"status": "ready", "observer_sha256": MANIFEST["sha256"], "extra": MARKER},
    {"error": MARKER}, {"error": "OBSERVER_BUDGET_EXHAUSTED", "extra": MARKER},
    {"observer_sha256": MANIFEST["sha256"]}, {"error": [MARKER]},
])
def test_client_fails_closed_even_when_other_endpoint_is_outdated(monkeypatch, reply):
    monkeypatch.setattr(observer, "read_frame", lambda _: reply)
    with local_service(SAFE) as path:
        with pytest.raises(observer.ObserverFailure) as failure:
            observer.ObserverClient(path, MANIFEST)._call({"action": "preflight"})
    assert str(failure.value) in {"OBSERVER_PROTOCOL_DIVERGENCE", "OBSERVER_INPUT_OR_ARCHIVE_ERROR",
                                  "OBSERVER_TRANSPORT_ERROR"}
    assert MARKER not in str(failure.value)


@pytest.mark.parametrize("change", [{"answer": MARKER}, {"model": MARKER}, {"cached": 0}, {"elapsed_seconds": -1}])
def test_response_validation_applies_to_both_clients(monkeypatch, change):
    with local_service(SAFE) as path:
        for cls, question in [(observer.ObserverClient, REQUEST), (SessionObserverClient, ENVELOPE)]:
            extra = {} if question is REQUEST else dict(session_id=ENVELOPE["session_id"],
                                                      operation_sha256=operation_sha256(ENVELOPE))
            monkeypatch.setattr(observer, "read_frame", lambda _: {**SAFE, **extra, **change})
            with pytest.raises(observer.ObserverFailure):
                cls(path, MANIFEST).respond(question)
