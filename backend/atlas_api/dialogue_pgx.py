"""Puertos de sesión del factorial para operaciones registradas en PGX."""

import os
from pathlib import Path
import stat

from src.tfg_phase0.append_jsonl_checkpoint import checkpoint_writer_lock, finalize_json_atomic
from src.tfg_phase0.pgx_observer_session import operation_sha256 as observer_operation_sha256
from src.tfg_phase0.pgx_supervisor_client import TERMINAL_STATES, verify_terminal
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, valid_session, valid_sha

from .dialogue_workers import StageStopped, Terminal


DISPATCH_FIELDS = {"operation", "authority_sha256", "operation_sha256", "sha256"}


def published_document(root, filename, uid):
    info = root.lstat()
    if (not root.is_absolute() or root.resolve(strict=True) != root or not stat.S_ISDIR(info.st_mode)
            or info.st_uid != uid or info.st_mode & 0o027):
        raise StageStopped("PGX_UNTRUSTED_BINDINGS")
    return decode(bounded_file(root / filename, uid))


class PGXWorkerPort:
    """Traduce terminales liberados sin reemitir una entrega ambigua."""

    def __init__(self, client, bindings, submissions, *, publisher_uid, authority_sha256, project):
        if (type(publisher_uid) is not int or publisher_uid < 0 or publisher_uid == os.geteuid()
                or not valid_sha(authority_sha256)):
            raise ValueError("Identidad del publicador o autoridad PGX inválida")
        self.client = client
        self.bindings, self.submissions = Path(bindings), Path(submissions)
        self.publisher_uid, self.authority_sha256 = publisher_uid, authority_sha256
        self.project = project

    def _ticket(self, operation):
        local_id = operation["operation_id"]
        if not valid_session(local_id) or not valid_session(operation["session_id"]):
            raise StageStopped("PGX_OPERATION_DIVERGENT")
        ticket = published_document(self.bindings, local_id + ".json", self.publisher_uid)
        if (not isinstance(ticket, dict) or set(ticket) != DISPATCH_FIELDS or ticket["operation"] != operation
                or ticket["authority_sha256"] != self.authority_sha256 or not valid_sha(ticket["operation_sha256"])
                or ticket["sha256"] != digest({key: value for key, value in ticket.items() if key != "sha256"})):
            raise StageStopped("PGX_OPERATION_DIVERGENT")
        return ticket

    def __call__(self, operation, payload, cancelled):
        if operation["stage"] not in {"text", "retrieval", "question"} or operation["input_sha256"] != digest(payload):
            raise StageStopped("PGX_OPERATION_DIVERGENT")
        ticket = self._ticket(operation)
        key = {"session_id": operation["session_id"], "operation_sha256": ticket["operation_sha256"]}
        intent = {"ticket_sha256": ticket["sha256"], **key}
        marker = self.submissions / (ticket["operation_sha256"] + ".json")
        with checkpoint_writer_lock(marker):
            receipt = self.client.call("status", **key)
            status = receipt["status"]
            if status not in TERMINAL_STATES:
                saved = decode(bounded_file(marker, os.geteuid())) if os.path.lexists(marker) else None
                if saved is not None and saved != intent:
                    raise StageStopped("PGX_SUBMISSION_DIVERGENT")
                if status == "RESERVED" and saved == intent:
                    receipt = self.client.call("recover", **key)
                elif status == "PENDING" and saved is None:
                    if cancelled.is_set():
                        return Terminal(**operation, status="CANCELLED", released=True)
                    receipt = self.client.call("preflight", **key)
                    if receipt["status"] == "PREFLIGHT_OK" and not cancelled.is_set():
                        finalize_json_atomic(output_path=marker, document=intent)
                        receipt = self.client.call("submit", **key)
                    elif receipt["status"] == "PREFLIGHT_OK":
                        return Terminal(**operation, status="CANCELLED", released=True)
                else:
                    raise StageStopped("PGX_SUBMISSION_OUTCOME_UNKNOWN")
        if receipt["status"] not in TERMINAL_STATES:
            raise StageStopped("PGX_SUBMISSION_OUTCOME_UNKNOWN")
        verify_terminal(receipt, key["operation_sha256"])
        telemetry = {"supervisor_terminal": receipt, "pgx_authority_sha256": self.authority_sha256}
        if receipt["status"] != "SUCCEEDED":
            return Terminal(**operation, status=receipt["status"], released=True, telemetry=telemetry)
        projection = self.client.read_released(receipt, **key)
        result = self.project(operation, payload, projection)
        return Terminal(**operation, status="SUCCEEDED", released=True, result=result, telemetry=telemetry)


class PGXQuestionBinding:
    """El factorial usa el permiso publicado junto al terminal liberado de DQ."""

    def __init__(self, envelopes, *, publisher_uid):
        if type(publisher_uid) is not int or publisher_uid < 0 or publisher_uid == os.geteuid():
            raise ValueError("Identidad del publicador de preguntas inválida")
        self.envelopes, self.publisher_uid = Path(envelopes), publisher_uid

    def __call__(self, state, request):
        sid, index = state["id"], request["question"]["round"]
        if not valid_session(sid) or type(index) is not int or not 1 <= index <= 3:
            raise StageStopped("PGX_OBSERVER_SESSION_DIVERGENT")
        terminals = [row["terminal"] for row in state["workers"] if "terminal" in row
                     and row["operation"]["stage"] == "question" and row["operation"]["round"] == index - 1]
        if len(terminals) != 1 or terminals[0]["released"] is not True or terminals[0]["status"] != "SUCCEEDED":
            raise StageStopped("PGX_OBSERVER_QUESTION_NOT_RELEASED")
        telemetry = terminals[0]["telemetry"]
        terminal = telemetry["supervisor_terminal"]
        verify_terminal(terminal, terminal["operation_sha256"])
        if "output_sha256" not in terminal:
            raise StageStopped("PGX_OBSERVER_QUESTION_NOT_RELEASED")
        envelope = published_document(self.envelopes, f"{sid}-observer-q{index}.json", self.publisher_uid)
        if (envelope["session_id"] != sid or envelope["request"] != request
                or envelope["authorization_sha256"] != telemetry["pgx_authority_sha256"]
                or envelope["question_terminal_sha256"] != terminal["terminal_sha256"]):
            raise StageStopped("PGX_OBSERVER_SESSION_DIVERGENT")
        observer_operation_sha256(envelope)
        return envelope
