"""Append-only CT2L phase journal on the same monotonic clock as MemoryGuard."""

from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import os
from time import monotonic_ns


CONTRACT = "ct2l-phase-trace/v1"
TRACE_FILE = "phase-trace.jsonl"
MAX_RECORD_BYTES = 4096
MAX_TRACE_BYTES = 256 * 1024
REQUIRED_PHASES = frozenset({
    "worker_start", "dependencies_import", "environment_verification", "cuda_initialization", "device_identification",
    "checkpoint_verification", "model_load", "embeddings_load", "tokenization", "text_preprocessing", "text_encoding",
    "input_transfer", "output_transfer", "l2_normalization", "cosine_scoring", "ranking_sort", "persistence", "publication",
    "cuda_release", "worker_close",
})


class TraceError(ValueError):
    """The journal does not belong to this operation or was damaged."""


class Trace:
    def __init__(self, path, *, scope_sha256, operation_sha256, pid):
        self.fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND | os.O_NOFOLLOW, 0o600)
        self.seq = 0
        try:
            self.write("header", scope_sha256=scope_sha256, operation_sha256=operation_sha256, pid=pid, contract=CONTRACT)
        except BaseException:
            os.close(self.fd)
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        os.close(self.fd)

    def write(self, event, **fields):
        row = dict(seq=self.seq, event=event, monotonic_ns=monotonic_ns(), **fields)
        payload = json.dumps(row, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode() + b"\n"
        if len(payload) > MAX_RECORD_BYTES:
            raise TraceError("Evento CT2L demasiado largo")
        if os.write(self.fd, payload) != len(payload):
            raise TraceError("Escritura parcial de un evento CT2L")
        self.seq += 1
        return row["monotonic_ns"]

    @contextmanager
    def phase(self, phase, **detail):
        self.write("start", phase=phase, detail=detail)
        try:
            yield
        except BaseException as error:
            self.write("error", phase=phase, error_type=type(error).__name__)
            raise
        else:
            self.write("finish", phase=phase)


def inspect_trace(path, *, scope_sha256, operation_sha256, pid):
    with path.open("rb") as stream:
        data = stream.read(MAX_TRACE_BYTES + 1)
    if len(data) > MAX_TRACE_BYTES:
        raise TraceError("Traza CT2L fuera del límite")
    last_newline = data.rfind(b"\n") + 1
    prefix, tail = data[:last_newline], data[last_newline:]
    if not prefix or len(tail) >= MAX_RECORD_BYTES:
        raise TraceError("Cabecera ausente o cola CT2L inválida")

    stack, ordered, durations = [], [], []
    completed = Counter()
    last_started = last_completed = last_error = None
    previous_ns = -1
    for seq, payload in enumerate(prefix.split(b"\n")[:-1]):
        try:
            row = json.loads(payload)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise TraceError(f"Registro CT2L inválido en {seq}") from error
        if (len(payload) + 1 > MAX_RECORD_BYTES or not isinstance(row, dict) or type(row.get("seq")) is not int
                or row["seq"] != seq or type(row.get("monotonic_ns")) is not int or row["monotonic_ns"] < previous_ns):
            raise TraceError(f"Secuencia o reloj CT2L inválidos en {seq}")
        previous_ns = row["monotonic_ns"]
        ordered.append(row)
        if seq == 0:
            if row != dict(seq=0, event="header", monotonic_ns=previous_ns, scope_sha256=scope_sha256,
                           operation_sha256=operation_sha256, pid=pid, contract=CONTRACT):
                raise TraceError("Identidad de la traza CT2L divergente")
            continue
        event, phase = row.get("event"), row.get("phase")
        if not isinstance(phase, str) or not phase:
            raise TraceError("Nombre de fase CT2L inválido")
        if event == "start" and isinstance(row.get("detail"), dict):
            stack.append(row)
            last_started = row
        elif event in ("finish", "error") and stack and stack[-1]["phase"] == phase:
            earlier = stack.pop()
            if event == "finish":
                completed[phase] += 1
                last_completed = row
                durations.append({"phase": phase, "detail": earlier["detail"], "start_ns": earlier["monotonic_ns"],
                                  "finish_ns": previous_ns, "elapsed_ns": previous_ns - earlier["monotonic_ns"]})
            else:
                last_error = row
        else:
            raise TraceError(f"Transición CT2L inválida en {seq}")
    return {"trace_sha256": hashlib.sha256(data).hexdigest(), "verified_prefix_sha256": hashlib.sha256(prefix).hexdigest(),
            "trace_bytes": len(data), "records": len(ordered), "truncated_tail_bytes": len(tail),
            "last_started": last_started, "last_completed": last_completed, "last_error": last_error,
            "open_phases": stack, "completed_phases": dict(completed), "durations": durations,
            "last_event_ns": previous_ns, "first_event_ns": ordered[0]["monotonic_ns"]}


def trace_complete(report):
    return (not report["truncated_tail_bytes"] and not report["open_phases"] and report["last_error"] is None
            and REQUIRED_PHASES <= report["completed_phases"].keys()
            and report["last_completed"]["phase"] == "worker_close")
