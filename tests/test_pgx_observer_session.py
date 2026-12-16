from datetime import datetime, timedelta, timezone
import json
import os

import pytest

from src.tfg_phase0 import pgx_observer_session as session
from src.tfg_phase0.factorial_observer import ObserverFailure, digest


def test_observer_probe_can_start_again_and_keeps_exclusive_creation(tmp_path):
    from scripts.pgx_accept_custody import CUSTODY_MARKER, write_checks

    cache = tmp_path / "cache"
    cache.mkdir(mode=0o700)
    marker = cache / "custody-probe.txt"
    write_checks(marker, {}, observer=True)
    assert marker.stat().st_mode & 0o777 == 0o600
    previous = marker.stat().st_ino
    with pytest.raises(FileExistsError):
        write_checks(marker, {})
    assert write_checks(marker, {}, observer=True) == {}
    saved, = cache.glob("custody-probe.*.prev")
    assert marker.read_bytes() == saved.read_bytes() == CUSTODY_MARKER.encode()
    assert saved.stat().st_ino == previous != marker.stat().st_ino
    with pytest.raises(ValueError, match="puede escribir"):
        write_checks(marker, {"private": saved}, observer=True)


@pytest.mark.parametrize("event", ["text", "hardlink", "symlink", "mode", "directory", "name", "collision"])
def test_observer_never_replaces_untrusted_or_colliding_receipts(tmp_path, monkeypatch, event):
    from scripts import pgx_accept_custody as acceptance

    cache = tmp_path / "cache"
    cache.mkdir(mode=0o700)
    marker = cache / ("other.txt" if event == "name" else "custody-probe.txt")
    marker.write_text(acceptance.CUSTODY_MARKER)
    marker.chmod(0o600)
    if event == "text":
        marker.write_bytes(b"X" * len(acceptance.CUSTODY_MARKER))
    elif event == "hardlink":
        (cache / "other").hardlink_to(marker)
    elif event == "symlink":
        marker.rename(cache / "other")
        marker.symlink_to(cache / "other")
    elif event == "mode":
        marker.chmod(0o644)
    elif event == "directory":
        cache.chmod(0o770)
    elif event == "collision":
        monkeypatch.setattr(acceptance.time, "time_ns", lambda: 5)
        (cache / "custody-probe.5.prev").write_bytes(b"otro")
    before = {p.name: (p.lstat().st_ino, p.read_bytes()) for p in cache.iterdir()}
    with pytest.raises((ValueError, FileExistsError)):
        acceptance.write_checks(marker, {}, observer=True)
    assert before == {p.name: (p.lstat().st_ino, p.read_bytes()) for p in cache.iterdir()}


class Archive:
    def __init__(self):
        self.config = {"runner_uid": os.geteuid() + 1}
        self.manifest = {"sha256": "1" * 64}
        self.calls = 0

    def answer(self, request, *, recheck_grant):
        recheck_grant()
        self.calls += 1
        return {"answer": "Veo bancos.", "request_sha256": digest(request)}


@pytest.fixture
def request_envelope():
    return {
        "session_id": "00000000-0000-4000-8000-000000000001",
        "authorization_sha256": "2" * 64,
        "question_terminal_sha256": "3" * 64,
        "request": {"query_id": "development", "description": "Veo una plaza.",
                    "question": {"round": 1, "question": "¿Qué se ve?", "clarifications": []},
                    "prior_turns": []},
    }


def test_grant_binds_exact_session_and_question(request_envelope, tmp_path, monkeypatch):
    folder = tmp_path / "grants"
    folder.mkdir(mode=0o750)
    publisher = os.geteuid()
    with pytest.raises(ValueError):
        session.SessionBoundArchive(Archive(), folder, publisher, custody_only=False)

    # La sonda posterior aplica los UID reales. Aquí se comprueba la lógica
    # de sellado, tiempo, ACL POSIX del recibo y rechazo antes de responder.
    monkeypatch.setattr(session.os, "geteuid", lambda: publisher + 2)
    archive = Archive()
    service = session.SessionBoundArchive(archive, folder, publisher, custody_only=False)
    probe = session.SessionBoundArchive(archive, folder, publisher, custody_only=True)
    assert service.manifest["sha256"] != probe.manifest["sha256"]
    operation = session.operation_sha256(request_envelope)
    receipt = folder / (operation + ".json")
    grant = {"operation_sha256": operation, "observer_sha256": service.manifest["sha256"],
             "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()}

    def publish(path, grant):
        path.write_text(json.dumps({**grant, "sha256": digest(grant)}))
        path.chmod(0o640)

    with pytest.raises(ObserverFailure, match="OBSERVER_SESSION_NOT_AUTHORIZED"):
        service.answer(request_envelope)
    publish(receipt, grant)
    assert service.answer(request_envelope)["session_id"] == request_envelope["session_id"]
    assert archive.calls == 1
    assert service.answer(request_envelope)["observer_sha256"] == service.manifest["sha256"]
    for field in ("authorization_sha256", "question_terminal_sha256"):
        with pytest.raises(ObserverFailure, match="OBSERVER_SESSION_NOT_AUTHORIZED"):
            service.answer({**request_envelope, field: "4" * 64})
    with pytest.raises(ObserverFailure, match="OBSERVER_SESSION_NOT_AUTHORIZED"):
        service.answer({**request_envelope, "session_id": "00000000-0000-4000-8000-000000000002"})
    assert archive.calls == 2

    revoked = folder / (request_envelope["authorization_sha256"] + ".revoked")
    revoked.touch()
    with pytest.raises(ObserverFailure, match="OBSERVER_SESSION_NOT_AUTHORIZED"):
        service.answer(request_envelope)
    assert archive.calls == 2
    revoked.unlink()
    receipt.chmod(0o660)
    with pytest.raises(ObserverFailure, match="OBSERVER_SESSION_NOT_AUTHORIZED"):
        service.answer(request_envelope)
    receipt.unlink()
    alternate = folder / "alternate"
    publish(alternate, grant)
    receipt.symlink_to(alternate)
    with pytest.raises(ObserverFailure, match="OBSERVER_SESSION_NOT_AUTHORIZED"):
        service.answer(request_envelope)

    receipt.unlink()
    publish(receipt, {**grant, "expires_at": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()})
    with pytest.raises(ObserverFailure, match="OBSERVER_SESSION_NOT_AUTHORIZED"):
        service.answer(request_envelope)
    assert archive.calls == 2


def test_rejects_protocol_side_channels(request_envelope):
    with pytest.raises(ValueError):
        session.operation_sha256({**request_envelope, "path": "/etc/passwd"})
    with pytest.raises(ValueError):
        session.operation_sha256({**request_envelope, "request": {**request_envelope["request"], "ranking": []}})
