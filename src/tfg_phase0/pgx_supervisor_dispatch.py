"""Puerto PGX de operaciones aprobadas con reserva durable y recuperación."""

from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import fcntl
import json
import os
from pathlib import Path
import re
import socket
from socketserver import StreamRequestHandler, ThreadingUnixStreamServer
import stat
import struct
from threading import BoundedSemaphore, Event, Lock
from uuid import UUID

from .append_jsonl_checkpoint import canonical_bytes, finalize_json_atomic


HEX = re.compile(r"[a-f0-9]{64}")
ACTIONS = frozenset({"status", "preflight", "submit", "cancel", "recover"})
PROFILES = frozenset({"custody-probe", "qwen-text", "ct2l-text", "dq-question"})
CONTRACT = "atlas-pgx-dispatch-operation/v1"
LIMIT = 64 * 1024


class Denied(ValueError):
    """Fallo público codificado, sin rutas ni información del operador."""


def must(condition, code):
    if not condition:
        raise Denied(code)


def digest(value):
    return sha256(canonical_bytes(value)).hexdigest()


def valid_sha(value):
    return isinstance(value, str) and HEX.fullmatch(value) is not None


def valid_session(value):
    try:
        return isinstance(value, str) and str(UUID(value)) == value
    except ValueError:
        return False


def unique_object(items):
    result = {}
    for key, value in items:
        must(key not in result, "PGX_INVALID_REQUEST")
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=unique_object)


def bounded_file(file, uid, *, limit=LIMIT):
    fd = os.open(file, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        must(stat.S_ISREG(info.st_mode) and info.st_uid == uid and info.st_nlink == 1
             and not info.st_mode & 0o022 and info.st_size <= limit, "PGX_UNTRUSTED_ARTIFACT")
        raw = stream.read(limit + 1)
        must(len(raw) <= limit, "PGX_UNTRUSTED_ARTIFACT")
        return raw


def expiry(value):
    try:
        parsed = datetime.fromisoformat(value)
        must(parsed.tzinfo is not None, "PGX_INVALID_APPROVAL")
        return parsed
    except (ValueError, TypeError) as error:
        raise Denied("PGX_INVALID_APPROVAL") from error


def request(value):
    must(isinstance(value, dict) and set(value) == {"action", "session_id", "operation_sha256"}
         and isinstance(value["action"], str) and value["action"] in ACTIONS
         and valid_session(value["session_id"]) and valid_sha(value["operation_sha256"]),
         "PGX_INVALID_REQUEST")
    return value


class Registry:
    """Solo acepta operaciones de un registro publicado por el custodio administrativo."""

    def __init__(self, base, *, publisher_uid, registry_sha256):
        self.base = Path(base)
        self.publisher_uid = publisher_uid
        must(self.base.is_absolute() and self.base.resolve(strict=True) == self.base,
             "PGX_UNTRUSTED_ARTIFACT")
        info = self.base.stat()
        must(info.st_uid == publisher_uid and not info.st_mode & 0o022, "PGX_UNTRUSTED_ARTIFACT")
        raw = bounded_file(self.base / "registry.json", publisher_uid)
        must(sha256(raw).hexdigest() == registry_sha256, "PGX_INVALID_REGISTRY")
        document = decode(raw)
        must(isinstance(document, dict) and set(document) == {"contract", "operations"}
             and document["contract"] == "atlas-pgx-dispatch-registry/v1"
             and isinstance(document["operations"], dict)
             and all(valid_sha(key) and valid_sha(value) for key, value in document["operations"].items()),
             "PGX_INVALID_REGISTRY")
        self.operations = document["operations"]

    def get(self, value):
        key = value["operation_sha256"]
        declared = self.operations.get(key)
        must(declared is not None, "PGX_OPERATION_UNKNOWN")
        raw = bounded_file(self.base / (key + ".json"), self.publisher_uid)
        must(sha256(raw).hexdigest() == declared, "PGX_INVALID_SCOPE")
        return self.validate(value, decode(raw))

    @staticmethod
    def validate(value, record):
        key = value["operation_sha256"]
        must(isinstance(record, dict) and set(record) == {"scope", "approval"}, "PGX_INVALID_SCOPE")
        scope, approval = record["scope"], record["approval"]
        must(isinstance(scope, dict) and set(scope) == {"contract", "session_id", "profile", "plan_sha256",
                                                     "native_operation_sha256", "native_approval_sha256",
                                                     "mount_sha256", "timeout_seconds", "custody_sha256"}
             and scope["contract"] == CONTRACT and scope["session_id"] == value["session_id"]
             and isinstance(scope["profile"], str) and scope["profile"] in PROFILES
             and valid_sha(scope["plan_sha256"]) and valid_sha(scope["mount_sha256"])
             and valid_sha(scope["native_operation_sha256"])
             and (scope["native_approval_sha256"] is None if scope["profile"] == "custody-probe"
                  else valid_sha(scope["native_approval_sha256"]))
             and valid_sha(scope["custody_sha256"])
             and type(scope["timeout_seconds"]) is int and 1 <= scope["timeout_seconds"] <= 480
             and digest(scope) == key, "PGX_INVALID_SCOPE")
        must(isinstance(approval, dict) and set(approval) == {"operation_sha256", "authority_sha256",
                                                             "expires_at", "maximum_launches", "approved"}
             and approval["approved"] is True and approval["operation_sha256"] == key
             and valid_sha(approval["authority_sha256"])
             and type(approval["maximum_launches"]) is int and approval["maximum_launches"] == 1,
             "PGX_INVALID_APPROVAL")
        expiry(approval["expires_at"])
        return record


def publish(path, document):
    finalize_json_atomic(output_path=path, document=document)


def load_receipt(path):
    if not path.is_file():
        return None
    row = json.loads(path.read_bytes())
    body = {key: value for key, value in row.items() if key != "sha256"}
    must(digest(body) == row.get("sha256"), "PGX_DURABLE_STATE_DIVERGENT")
    return row


class Dispatcher:
    def __init__(self, registry, state, adapters, *, custody_only, custody_sha256=None):
        self.registry = registry
        self.state = Path(state)
        info = self.state.lstat()
        must(self.state.is_absolute() and self.state.resolve(strict=True) == self.state
             and stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
             and not info.st_mode & 0o077, "PGX_UNTRUSTED_STATE")
        self.adapters = adapters
        self.custody_only = custody_only
        self.custody_sha256 = custody_sha256
        self.active = {}
        self.lock = Lock()

    @contextmanager
    def serialized(self):
        fd = os.open(self.state / "dispatch.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        try:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as error:
                raise Denied("PGX_SUPERVISOR_BUSY") from error
            yield
        finally:
            os.close(fd)

    def handle(self, value):
        value = request(value)
        record = self.registry.get(value)
        key, action = value["operation_sha256"], value["action"]
        consumed = self.state / (key + ".reserved.json")
        terminal = self.state / (key + ".terminal.json")
        published = load_receipt(terminal)
        if published is not None:
            return published
        started = load_receipt(consumed)
        if action == "status":
            return {"operation_sha256": key, "status": "RESERVED" if started is not None else "PENDING"}
        if action == "cancel":
            with self.lock:
                event = self.active.get(key)
                must(event is not None, "PGX_NO_OWNED_ACTIVE_OPERATION")
                event.set()
            return {"operation_sha256": key, "status": "CANCEL_REQUESTED"}
        profile = record["scope"]["profile"]
        adapter = self.adapters.get(profile)
        must(adapter is not None and (not self.custody_only or profile == "custody-probe"),
             "PGX_PROFILE_DISABLED")
        if profile != "custody-probe":
            must(valid_sha(self.custody_sha256) and record["scope"]["custody_sha256"] == self.custody_sha256,
                 "PGX_EFFECTIVE_CUSTODY_UNVERIFIED")
        if action != "recover":
            must(datetime.now(timezone.utc) < expiry(record["approval"]["expires_at"]), "PGX_APPROVAL_EXPIRED")
        with self.serialized():
            published = load_receipt(terminal)
            if published is not None:
                return published
            started = load_receipt(consumed)
            if action == "preflight":
                must(started is None, "PGX_OPERATION_CONSUMED")
                proof = adapter.preflight(key, record)
                return {"operation_sha256": key, "status": "PREFLIGHT_OK", "proof_sha256": digest(proof)}
            if action == "recover":
                must(started is not None, "PGX_NO_RESERVED_OPERATION")
                must(started["approval_sha256"] == digest(record["approval"]), "PGX_INVALID_APPROVAL")
                result = adapter.recover(key, record)
                return self._finish(key, terminal, started, result)
            must(started is None, "PGX_OPERATION_CONSUMED")
            must(datetime.now(timezone.utc) < expiry(record["approval"]["expires_at"]), "PGX_APPROVAL_EXPIRED")
            # DQ56 volverá a leer recursos y el permiso antes de efectuar su claim.
            adapter.preflight(key, record)
            started = {"operation_sha256": key, "approval_sha256": digest(record["approval"]),
                       "reserved_at": datetime.now(timezone.utc).isoformat()}
            started = {**started, "sha256": digest(started)}
            publish(consumed, started)
            event = Event()
            with self.lock:
                self.active[key] = event
            try:
                result = adapter.run(key, record, event)
            finally:
                with self.lock:
                    del self.active[key]
            return self._finish(key, terminal, started, result)

    @staticmethod
    def _finish(key, destination, started, result):
        fields = {"status", "terminal_sha256", "release_sha256"}
        must(isinstance(result, dict) and set(result) in (fields, fields | {"output_sha256"})
             and result["status"] in {"SUCCEEDED", "FAILED", "STOPPED_MEMORY", "TIMED_OUT", "CANCELLED"}
             and valid_sha(result["terminal_sha256"]) and valid_sha(result["release_sha256"])
             and ("output_sha256" not in result or (result["status"] == "SUCCEEDED"
                                                   and valid_sha(result["output_sha256"]))),
             "PGX_RELEASE_UNVERIFIED")
        body = {"operation_sha256": key, "reservation_sha256": started["sha256"], **result}
        receipt = {**body, "sha256": digest(body)}
        publish(destination, receipt)
        return receipt


def peer_uid(connection):
    return struct.unpack("3i", connection.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]


class BoundedServer(ThreadingUnixStreamServer):
    daemon_threads = True
    block_on_close = False

    def __init__(self, address, handler):
        self.slots = BoundedSemaphore(8)
        super().__init__(address, handler)

    def process_request(self, connection, address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(connection)
            return
        try:
            super().process_request(connection, address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self, connection, address):
        try:
            super().process_request_thread(connection, address)
        finally:
            self.slots.release()


def serve(path, runner_uid, dispatcher, *, authorize_peer=None):
    must(type(runner_uid) is int and runner_uid not in {0, os.geteuid()}, "PGX_INVALID_PEER")
    location = Path(path)
    parent = location.parent.lstat()
    must(location.is_absolute() and location.parent.resolve(strict=True) == location.parent
         and parent.st_uid == os.geteuid() and parent.st_mode & 0o2000 and not parent.st_mode & 0o027,
         "PGX_UNTRUSTED_SOCKET")

    class Handler(StreamRequestHandler):
        timeout = 5

        def handle(self):
            if peer_uid(self.connection) != runner_uid:
                return
            if authorize_peer is not None and not authorize_peer(self.connection):
                return
            try:
                frame = self.rfile.readline(LIMIT + 1)
                must(len(frame) <= LIMIT and frame.endswith(b"\n"), "PGX_INVALID_REQUEST")
                result = dispatcher.handle(decode(frame))
            except Denied as error:
                result = {"error": str(error)}
            except (OSError, ValueError, TypeError, KeyError):
                result = {"error": "PGX_REQUEST_OR_STATE_REJECTED"}
            try:
                self.wfile.write(canonical_bytes(result) + b"\n")
            except OSError:
                pass

    # Un endpoint preexistente se retira de forma expresa después de confirmar
    # su propietario y que la unidad dedicada está detenida.
    must(not os.path.lexists(location), "PGX_SOCKET_ALREADY_PRESENT")
    with BoundedServer(str(location), Handler) as server:
        location.chmod(0o660)
        identity = location.lstat()
        try:
            server.serve_forever()
        finally:
            if location.lstat() == identity:
                location.unlink()
