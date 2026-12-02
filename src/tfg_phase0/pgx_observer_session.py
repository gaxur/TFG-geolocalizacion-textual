"""Vinculación de preguntas al terminal y autorización del operador PGX."""

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from uuid import UUID

from .factorial_observer import (
    MAX_FRAME, ObserverClient, ObserverFailure, PUBLIC_RESPONSE, SEALED_ID,
    digest, fields, validate_request,
)


ENVELOPE = {"session_id", "authorization_sha256", "question_terminal_sha256", "request"}
GRANT = {"operation_sha256", "observer_sha256", "expires_at", "sha256"}


def operation_sha256(envelope):
    fields(envelope, ENVELOPE)
    session_id = envelope["session_id"]
    if not isinstance(session_id, str) or str(UUID(session_id)) != session_id:
        raise ValueError("Identidad de sesión no canónica")
    if any(not isinstance(value, str) or not SEALED_ID.fullmatch(value)
           for value in (envelope["authorization_sha256"], envelope["question_terminal_sha256"])):
        raise ValueError("Sello de autorización o terminal incompatible")
    validate_request(envelope["request"])
    return digest({"contract": "atlas-pgx-observer-operation/v1", **envelope})


class SessionBoundArchive:
    """Consume permisos de pregunta emitidos fuera del ejecutor y del observador."""

    def __init__(self, archive, grant_root, publisher_uid, *, custody_only):
        self.archive = archive
        self.config = archive.config
        identity = {**archive.manifest, "parent_sha256": archive.manifest["sha256"],
                    "session_binding_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                    "grant_publisher_uid": publisher_uid, "custody_only": custody_only}
        del identity["sha256"]
        self.manifest = {**identity, "sha256": digest(identity)}
        self.grant_root = Path(grant_root)
        self.publisher_uid = publisher_uid
        root = self.grant_root.lstat()
        if (not self.grant_root.is_absolute() or self.grant_root.resolve(strict=True) != self.grant_root
                or not stat.S_ISDIR(root.st_mode) or root.st_uid != publisher_uid
                or root.st_mode & 0o027 or publisher_uid in {os.geteuid(), self.config["runner_uid"]}):
            raise ValueError("Buzón de autorizaciones fuera de la frontera del operador")

    def check_budget(self):
        return self.archive.check_budget()

    def answer(self, envelope):
        operation = operation_sha256(envelope)
        try:
            self._verify_grant(operation)
        except (OSError, ValueError, TypeError, KeyError) as error:
            raise ObserverFailure("OBSERVER_SESSION_NOT_AUTHORIZED") from error
        result = self.archive.answer(envelope["request"])
        return {**result, "observer_sha256": self.manifest["sha256"],
                "session_id": envelope["session_id"], "operation_sha256": operation}

    def _verify_grant(self, operation):
        folder = os.open(self.grant_root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fd = os.open(operation + ".json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=folder)
            with os.fdopen(fd, "rb") as stream:
                info = os.fstat(stream.fileno())
                if (not stat.S_ISREG(info.st_mode) or info.st_uid != self.publisher_uid
                        or info.st_nlink != 1 or info.st_mode & 0o027 or info.st_size > MAX_FRAME):
                    raise ValueError("Permiso de pregunta no íntegro")
                approval = json.loads(stream.read(MAX_FRAME + 1))
        finally:
            os.close(folder)
        fields(approval, GRANT)
        fingerprint = approval.pop("sha256")
        expiry = datetime.fromisoformat(approval["expires_at"])
        if (digest(approval) != fingerprint or approval["operation_sha256"] != operation
                or approval["observer_sha256"] != self.manifest["sha256"]
                or expiry.tzinfo is None or expiry <= datetime.now(timezone.utc)):
            raise ValueError("Permiso de sesión ajeno o vencido")


class SessionObserverClient(ObserverClient):
    def respond(self, envelope):
        operation = operation_sha256(envelope)
        result = self._call({"action": "answer", "request": envelope})
        if (set(result) != PUBLIC_RESPONSE | {"session_id", "operation_sha256"}
                or result["request_sha256"] != digest(envelope["request"])
                or result["session_id"] != envelope["session_id"]
                or result["operation_sha256"] != operation
                or not SEALED_ID.fullmatch(result["receipt_sha256"])):
            raise ObserverFailure("OBSERVER_SESSION_RESPONSE_MISMATCH")
        return result
