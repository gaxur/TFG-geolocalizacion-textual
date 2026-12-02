"""Publicación de permisos del observador desde una pregunta admitida."""

import os
from pathlib import Path
import tempfile

from .append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock
from .pgx_observer_session import operation_sha256
from .pgx_supervisor_dispatch import bounded_file, digest, expiry, must, valid_session, valid_sha


def authorize_question(grant_root, operation, question_receipt, *, approval, request, observer_sha256, expires_at):
    """Liga una pregunta y una sola respuesta al terminal anterior del coordinador."""
    must(valid_sha(observer_sha256) and valid_session(operation["session_id"])
         and approval["approved"] is True and digest(approval) == operation["authorization_sha256"]
         and approval["session_id"] == operation["session_id"]
         and expiry(expires_at) <= expiry(approval["expires_at"])
         and operation["slot_id"] in {"observer-q1", "observer-q2", "observer-q3"}
         and question_receipt["status"] == "ADMITTED_AND_RELEASED"
         and digest(question_receipt) in operation["ordered_parent_receipt_sha256s"],
         "PGX_QUESTION_NOT_RELEASED")
    question = request["question"]
    must(digest(question) == question_receipt["output_sha256"]
         and question["round"] == int(operation["slot_id"][-1])
         and len(question["clarifications"]) <= operation["budget"]["max_clarifications"]
         and digest(request) == operation["input_sha256"], "PGX_QUESTION_SCOPE_DIVERGENT")
    envelope = {"session_id": operation["session_id"], "authorization_sha256": operation["authorization_sha256"],
                "question_terminal_sha256": question_receipt["native_terminal_sha256"], "request": request}
    key = operation_sha256(envelope)
    body = {"operation_sha256": key, "observer_sha256": observer_sha256, "expires_at": expires_at}
    grant = {**body, "sha256": digest(body)}
    root = Path(grant_root)
    info = root.lstat()
    must(root.is_absolute() and root.resolve(strict=True) == root and info.st_uid == os.geteuid()
         and info.st_mode & 0o2000 and not info.st_mode & 0o027, "PGX_UNTRUSTED_GRANTS")
    target = root / (key + ".json")
    # Una segunda traducción de la misma ranura no puede emitir otro permiso.
    slot = root / f"{operation['session_id']}-{operation['slot_id']}.json"
    with checkpoint_writer_lock(root / "questions"):
        reserve = canonical_bytes({"child_sha256": digest(operation), "grant_sha256": grant["sha256"]}) + b"\n"
        fixed_file(slot, reserve)
        fixed_file(target, canonical_bytes(grant) + b"\n")
    return envelope


def fixed_file(path, payload, *, limit=64 * 1024):
    must(len(payload) <= limit, "PGX_CONTROL_FILE_OVERSIZED")
    if path.exists():
        must(bounded_file(path, os.geteuid(), limit=limit) == payload, "PGX_QUESTION_SLOT_ALREADY_USED")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent) as stream:
        os.fchmod(stream.fileno(), 0o640)
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
        os.link(stream.name, path)
        fd = os.open(path.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
