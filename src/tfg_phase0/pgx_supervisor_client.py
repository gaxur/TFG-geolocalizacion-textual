"""Cliente Unix del supervisor PGX y lectura de sus resultados liberados."""

from hashlib import sha256
from pathlib import Path
import socket
import stat

from .append_jsonl_checkpoint import canonical_bytes
from .pgx_supervisor_dispatch import (
    LIMIT, TERMINAL_STATES, bounded_file, decode, digest, must, peer_uid, request, valid_question_issue, valid_sha,
)


CONTROL_FIELDS = {
    "PENDING": set(), "RESERVED": set(), "CANCEL_REQUESTED": set(), "PREFLIGHT_OK": {"proof_sha256"},
}
TERMINAL_HASHES = {"reservation_sha256", "terminal_sha256", "release_sha256", "sha256"}


def verify_terminal(receipt, operation_sha256):
    must(isinstance(receipt, dict) and isinstance(receipt.get("status"), str), "PGX_TERMINAL_DIVERGENT")
    fields = {"status", "operation_sha256"} | TERMINAL_HASHES
    has_output = "output_sha256" in receipt
    if has_output:
        fields.add("output_sha256")
    if receipt["status"] == "INVALID_QUESTION":
        fields.add("question_issue")
    must(receipt.keys() == fields and receipt["operation_sha256"] == operation_sha256
         and receipt["status"] in TERMINAL_STATES
         and valid_question_issue(receipt)
         and all(valid_sha(receipt[name]) for name in TERMINAL_HASHES)
         and (not has_output or (receipt["status"] == "SUCCEEDED" and valid_sha(receipt["output_sha256"])))
         and digest({key: value for key, value in receipt.items() if key != "sha256"}) == receipt["sha256"],
         "PGX_TERMINAL_DIVERGENT")


class SupervisorClient:
    def __init__(self, endpoint, outbox, *, supervisor_uid, timeout_seconds):
        self.endpoint, self.outbox = Path(endpoint), Path(outbox)
        must(type(supervisor_uid) is int and supervisor_uid > 0
             and type(timeout_seconds) is int and 1 <= timeout_seconds <= 540
             and self.endpoint.is_absolute() and self.outbox.is_absolute(), "PGX_INVALID_CLIENT_CONFIG")
        self.supervisor_uid = supervisor_uid
        self.timeout_seconds = timeout_seconds

    def call(self, action, *, session_id, operation_sha256, timeout_seconds=None):
        body = request({"action": action, "session_id": session_id, "operation_sha256": operation_sha256})
        timeout = self.timeout_seconds if timeout_seconds is None else timeout_seconds
        must(type(timeout) in {int, float} and 0 < timeout <= self.timeout_seconds, "PGX_INVALID_CLIENT_TIMEOUT")
        if action == "cancel":
            timeout = min(timeout, 5)
        info = self.endpoint.lstat()
        must(stat.S_ISSOCK(info.st_mode) and info.st_uid == self.supervisor_uid
             and stat.S_IMODE(info.st_mode) == 0o660, "PGX_UNTRUSTED_SOCKET")
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
            connection.settimeout(timeout)
            connection.connect(str(self.endpoint))
            must(peer_uid(connection) == self.supervisor_uid, "PGX_SUPERVISOR_PEER_MISMATCH")
            connection.sendall(canonical_bytes(body) + b"\n")
            with connection.makefile("rb") as stream:
                frame = stream.readline(LIMIT + 1)
        if not frame:
            raise ConnectionError("El supervisor cerró el socket sin responder")
        must(len(frame) <= LIMIT and frame.endswith(b"\n"), "PGX_SUPERVISOR_FRAME_INVALID")
        result = decode(frame)
        must(isinstance(result, dict), "PGX_SUPERVISOR_FRAME_INVALID")
        if result.keys() == {"error"}:
            must(isinstance(result["error"], str) and result["error"].startswith("PGX_"),
                 "PGX_SUPERVISOR_FRAME_INVALID")
            must(False, result["error"])
        status = result.get("status")
        must(isinstance(status, str) and result.get("operation_sha256") == operation_sha256,
             "PGX_SUPERVISOR_RESPONSE_DIVERGENT")
        if status in TERMINAL_STATES:
            verify_terminal(result, operation_sha256)
        else:
            extra = CONTROL_FIELDS.get(status)
            must(extra is not None and result.keys() == {"status", "operation_sha256"} | extra
                 and all(valid_sha(result[name]) for name in extra), "PGX_SUPERVISOR_RESPONSE_DIVERGENT")
        return result

    def read_released(self, receipt, *, session_id, operation_sha256):
        """Lee únicamente la proyección ligada al terminal y al recibo de liberación."""
        request({"action": "status", "session_id": session_id, "operation_sha256": operation_sha256})
        verify_terminal(receipt, operation_sha256)
        must(receipt["status"] == "SUCCEEDED" and "output_sha256" in receipt, "PGX_RELEASE_UNVERIFIED")
        root = self.outbox.lstat()
        must(self.outbox.resolve(strict=True) == self.outbox and stat.S_ISDIR(root.st_mode)
             and root.st_uid == self.supervisor_uid and not root.st_mode & 0o027, "PGX_UNTRUSTED_OUTBOX")
        raw = bounded_file(self.outbox / (operation_sha256 + ".json"), self.supervisor_uid, limit=1024**2)
        must(sha256(raw).hexdigest() == receipt["output_sha256"], "PGX_PROJECTION_DIVERGENT")
        result = decode(raw)
        must(isinstance(result, dict) and result.get("session_id") == session_id
             and result.get("operation_sha256") == operation_sha256
             and result.get("native_terminal_sha256") == receipt["terminal_sha256"]
             and result.get("release_sha256") == receipt["release_sha256"], "PGX_PROJECTION_DIVERGENT")
        return result


class ReviewClosures:
    """Lectura por custodia de una sola pareja. El socket queda reservado al runner."""

    def __init__(self, *, state, outbox, supervisor_uid, descriptor, session_id, authority, custody, key):
        from .pgx_reviewed_trajectory import validate_review_status
        from .pgx_supervisor_dispatch import read_review_closures

        self.outbox = Path(outbox)
        self.supervisor_uid = supervisor_uid
        self.session = session_id
        state = Path(state)
        info = state.lstat()
        must(type(supervisor_uid) is int and supervisor_uid == info.st_uid
             and state.is_absolute() and state.resolve(strict=True) == state
             and stat.S_ISDIR(info.st_mode) and not info.st_mode & 0o077
             and self.outbox.is_absolute(), "PGX_UNTRUSTED_STATE")
        query = request(dict(action="status", operation_sha256=key, session_id=session_id))
        validate_review_status(descriptor, query, authority)
        must(descriptor["custody_sha256"] == custody, "PGX_REVIEW_DIVERGENT")
        origin, final = read_review_closures(state, supervisor_uid, key, descriptor)
        self.closed = {descriptor["generation_sha256"]: origin, key: final}
        self.key = key

    def call(self, action, *, session_id, operation_sha256):
        must(action == "status" and session_id == self.session and operation_sha256 in self.closed,
             "PGX_REVIEW_STATUS_ONLY")
        return dict(self.closed[operation_sha256])

    def read_released(self, receipt, *, session_id, operation_sha256):
        must(operation_sha256 == self.key and session_id == self.session and receipt == self.closed[self.key],
             "PGX_REVIEW_DIVERGENT")
        return SupervisorClient.read_released(self, receipt, session_id=session_id, operation_sha256=self.key)
