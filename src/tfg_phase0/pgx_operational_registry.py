"""Vinculaciones del factorial y del supervisor emitidas desde el registro derivado."""

import os
from pathlib import Path
import stat

from .append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock
from .pgx_observer_dispatch import fixed_file
from .pgx_native_session import bound_native_session
from .pgx_supervisor_dispatch import Registry, bounded_file, decode, digest, must, request, valid_session, valid_sha


def protected_directory(path, owner):
    root = Path(path)
    info = root.lstat()
    must(root.is_absolute() and root.resolve(strict=True) == root and stat.S_ISDIR(info.st_mode)
         and info.st_uid == owner and stat.S_IMODE(info.st_mode) == 0o2750,
         "PGX_UNTRUSTED_OPERATION_DIRECTORY")
    return root


class OperationalRegistry:
    """Conserva el registro estático y lee las operaciones derivadas del custodio."""

    def __init__(self, static_registry, operations, *, publisher_uid, authority_sha256):
        must(type(publisher_uid) is int and publisher_uid >= 0 and valid_sha(authority_sha256),
             "PGX_DERIVATION_AUTHORITY_DIVERGENT")
        self.static = static_registry
        self.root = protected_directory(operations, publisher_uid)
        self.publisher_uid = publisher_uid
        self.authority_sha256 = authority_sha256

    def get(self, value):
        value = request(value)
        key = value["operation_sha256"]
        if key in self.static.operations:
            return self.static.get(value)
        path = self.root / f"{key}.json"
        must(os.path.lexists(path), "PGX_OPERATION_UNKNOWN")
        record = Registry.validate(value, decode(bounded_file(path, self.publisher_uid)))
        must(record["scope"]["profile"] != "custody-probe"
             and record["approval"]["authority_sha256"] == self.authority_sha256,
             "PGX_DERIVATION_AUTHORITY_DIVERGENT")
        return record


def publish_reserved(ledger, slot, envelope, *, native_expected, operations, bindings):
    """Publica solo a partir de una reserva persistida por el coordinador."""
    expected_stage = {"qwen": "text", "ct2l": "retrieval", "dq_pilot": "question"}
    stage = next((row for row in ledger.document["stage_order"] if row["id"] == slot), None)
    must(stage is not None and stage["kind"] in expected_stage, "PGX_SLOT_OUT_OF_ORDER")
    operations = protected_directory(operations, os.geteuid())
    bindings = protected_directory(bindings, os.geteuid())
    with checkpoint_writer_lock(ledger.state / "derivation"):
        issued_path, reserved_path, _ = ledger._files(slot)
        issued, reservation = ledger._read(issued_path), ledger._read(reserved_path)
        must(issued is not None and reservation is not None
             and reservation["issued_sha256"] == issued["sha256"]
             and issued["dispatch"] is not None, "PGX_DERIVATION_RESERVATION_DIVERGENT")
        operation, record = issued["operation"], issued["dispatch"]
        key = record["approval"]["operation_sha256"]
        round_index = int(slot[-1]) - (stage["kind"] == "dq_pilot")
        must(isinstance(envelope, dict)
             and envelope.keys() == {"operation_id", "session_id", "stage", "round", "source", "input_sha256"}
             and valid_session(envelope["operation_id"])
             and digest(native_expected) == record["scope"]["native_operation_sha256"]
             and envelope["operation_id"] == native_expected["operation_id"]
             and envelope["session_id"] == operation["session_id"]
             and envelope["stage"] == expected_stage[stage["kind"]]
             and type(envelope["round"]) is int and envelope["round"] == round_index
             and envelope["source"] == "supervised"
             and envelope["input_sha256"] == operation["input_sha256"],
             "PGX_OPERATION_DIVERGENT")
        Registry.validate({"session_id": envelope["session_id"], "operation_sha256": key}, record)
        bound_native_session(record["scope"]["profile"], native_expected, envelope["session_id"])
        body = {"operation": envelope, "authority_sha256": operation["authorization_sha256"],
                "operation_sha256": key}
        ticket = {**body, "sha256": digest(body)}
        fixed_file(operations / f"{key}.json", canonical_bytes(record) + b"\n")
        fixed_file(bindings / f'{envelope["operation_id"]}.json', canonical_bytes(ticket) + b"\n")
        return ticket
