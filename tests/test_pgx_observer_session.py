from datetime import datetime, timedelta, timezone
import json
import os

import pytest

from src.tfg_phase0 import pgx_observer_session as session
from src.tfg_phase0.factorial_observer import ObserverFailure, digest


class Archive:
    def __init__(self):
        self.config = {"runner_uid": os.geteuid() + 1}
        self.manifest = {"sha256": "1" * 64}
        self.calls = 0

    def answer(self, request):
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
