"""Emisión y consumo durable de ranuras de una autorización compuesta Atlas."""

from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import stat

from .append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock, finalize_json_atomic
from .pgx_supervisor_client import verify_terminal
from .pgx_supervisor_dispatch import CONTRACT, bounded_file, decode, digest, expiry, must, valid_sha
from .pgx_trajectory_scope import (
    CONTROL_CONTRACT, ORDINARY_CONDITIONAL_CONTRACT, ORDINARY_CONTRACTS, REFINEMENT_CONTRACT, REFINEMENT_MEMORY_BYTES,
    REFINEMENT_STAGES, REFINEMENT_TIME_SECONDS, REVIEWED_CONTRACT, child, stages_for, terminal, validate_budget,
)


PROFILES = {
    "qwen": ("qwen-text", 240, 32 * 2**30),
    "ct2l": ("ct2l-text", 240, 24 * 2**30),
    "dq_pilot": ("dq-question", 300, 32 * 2**30),
    "panel": ("panel-cpu", 60, None),
    "observer": ("observer-session", 120, None),
    "handoff": ("handoff-cpu", 60, None),
}
ORDINARY_PROFILES = {**{kind: profile for kind, profile in PROFILES.items() if kind != "observer"},
                     "answer": ("human-answer", 120, None)}
REFINEMENT_PROFILES = {kind: (profile, REFINEMENT_TIME_SECONDS, REFINEMENT_MEMORY_BYTES)
                       for kind, profile in REFINEMENT_STAGES.values()}
GPU_FIELDS = {"native_operation_sha256", "native_approval_sha256", "mount_sha256"}
RESULT_FIELDS = {
    "status", "output_sha256", "validated_decision_sha256", "native_terminal_sha256", "release_sha256",
}


class DerivedLedger:
    """Escritor privado del coordinador, con materializadores y verificadores de confianza."""

    def __init__(self, state, document, approval, *, approved_manifest, approved_permission,
                 custody_sha256, materialize, verify_result):
        self.state = Path(state)
        info = self.state.lstat()
        must(self.state.is_absolute() and self.state.resolve(strict=True) == self.state
             and stat.S_ISDIR(info.st_mode) and info.st_uid == os.geteuid()
             and stat.S_IMODE(info.st_mode) == 0o700, "PGX_UNTRUSTED_DERIVATION_STATE")
        must(digest(document) == approved_manifest and digest(approval) == approved_permission
             and valid_sha(custody_sha256), "PGX_DERIVATION_AUTHORITY_DIVERGENT")
        self.document = decode(canonical_bytes(document))
        self.approval = decode(canonical_bytes(approval))
        self.custody_sha256 = custody_sha256
        self.materialize, self.verify_result = materialize, verify_result
        counts = validate_budget(self.document)
        contract = self.document["contract"]
        if contract == REFINEMENT_CONTRACT:
            self.profiles = {kind: REFINEMENT_PROFILES[kind] for kind in counts}
        elif contract == CONTROL_CONTRACT:
            self.profiles = {kind: PROFILES[kind] for kind in counts}
        elif contract == REVIEWED_CONTRACT:
            self.profiles = {**PROFILES, "review":("independent-review", 180, None)}
        else:
            self.profiles = ORDINARY_PROFILES if contract in ORDINARY_CONTRACTS else PROFILES
        must(self.document["fixed_inputs"].get("custody_receipt") == custody_sha256
             and all(row["id"].isascii() and row["id"].replace("-", "").isalnum()
                     for row in self.document["stage_order"]), "PGX_DERIVATION_AUTHORITY_DIVERGENT")
        for kind, (_, seconds, memory) in self.profiles.items():
            spec = self.document["operation_types"][kind]
            must(spec["timeout_s"] == seconds and spec.get("memory_bytes") == memory, "PGX_DERIVATION_PROFILE_DIVERGENT")

    def _read(self, path):
        if not os.path.lexists(path):
            return None
        record = decode(bounded_file(path, os.geteuid()))
        must(isinstance(record, dict)
             and record.get("sha256") == digest({key: value for key, value in record.items() if key != "sha256"}),
             "PGX_DERIVATION_STATE_DIVERGENT")
        return record

    def _write(self, path, body):
        result = {**body, "sha256": digest(body)}
        finalize_json_atomic(output_path=path, document=result)
        return result

    def _files(self, slot):
        return (self.state / f"{slot}.{suffix}.json" for suffix in ("issued", "reserved", "terminal"))

    def stages(self):
        def status(name):
            closed = self._read(self.state / f"{name}.terminal.json")
            return closed["terminal"]["status"] if closed else None
        return stages_for(self.document, status)

    def _history(self, slot):
        history = []
        for row in self.stages():
            previous = row["id"]
            if previous == slot:
                return history
            issued_path, reserved_path, terminal_path = self._files(previous)
            issued, reserved, outcome = map(self._read, (issued_path, reserved_path, terminal_path))
            must(issued is not None and reserved is not None and outcome is not None
                 and reserved["issued_sha256"] == issued["sha256"]
                 and outcome["reservation_sha256"] == reserved["sha256"], "PGX_MISSING_PARENTS")
            history.append({"operation": issued["operation"], "terminal": outcome["terminal"]})
        must(False, "PGX_SLOT_OUT_OF_ORDER")

    def _child(self, stage, history, material, now):
        return child(self.document, self.approval, history, self.document["fixed_inputs"], stage_id=stage,
                     input_sha256=material["input_sha256"], plan_sha256=material["plan_sha256"], now=now)

    def issue(self, slot, *, now=None):
        """Materializa la ranura siguiente a partir de sus recibos; solo recibe el ID de ranura."""
        now = now or datetime.now(timezone.utc)
        with checkpoint_writer_lock(self.state / "derivation"):
            history = self._history(slot)
            stage = next(row for row in self.stages() if row["id"] == slot)
            issued_path, _, _ = self._files(slot)
            existing = self._read(issued_path)
            if existing is not None:
                # El plazo de la firma sigue siendo exigible al expedir o consultar una emisión vigente.
                must(existing["operation"] == self._child(slot, history, existing["material"], now),
                     "PGX_DERIVATION_STATE_DIVERGENT")
                return existing
            # Coteja la autoridad y los padres antes de llamar al constructor de entradas.
            fixed = self.document["fixed_inputs"]
            identity = {"input_sha256": "0"*64, "plan_sha256": "0"*64}
            if slot == "qwen-e0" and self.document["contract"] == ORDINARY_CONDITIONAL_CONTRACT:
                identity = {"input_sha256": fixed["e0_input"], "plan_sha256": fixed["e0_native_plan"]}
            if self.document["contract"] == REFINEMENT_CONTRACT:
                identity = {"input_sha256": fixed["stage_input"], "plan_sha256": fixed["native_plan"]}
            self._child(slot, history, identity, now)
            profile, seconds, memory = self.profiles[stage["kind"]]
            material = self.materialize(stage, tuple(history), dict(self.document["fixed_inputs"]))
            fields = {"profile", "input_sha256", "plan_sha256"} | (GPU_FIELDS if memory is not None else set())
            must(isinstance(material, dict) and material.keys() == fields and material["profile"] == profile
                 and all(valid_sha(material[field]) for field in fields - {"profile"}), "PGX_DERIVATION_INPUT_DIVERGENT")
            operation = self._child(slot, history, material, now)
            dispatch = None
            if memory is not None:
                scope = {"contract": CONTRACT, "session_id": operation["session_id"], "profile": profile,
                         "plan_sha256": material["plan_sha256"], "timeout_seconds": seconds,
                         "custody_sha256": self.custody_sha256, **{key: material[key] for key in GPU_FIELDS}}
                dispatch = {"scope": scope, "approval": {"operation_sha256": digest(scope),
                            "authority_sha256": operation["authorization_sha256"],
                            "expires_at": self.approval["expires_at"], "maximum_launches": 1, "approved": True}}
            return self._write(issued_path, {"operation": operation, "material": material, "dispatch": dispatch})

    def reserve(self, slot, issued_sha256, *, now=None):
        now = now or datetime.now(timezone.utc)
        with checkpoint_writer_lock(self.state / "derivation"):
            history = self._history(slot)
            issued_path, reserved_path, terminal_path = self._files(slot)
            issued = self._read(issued_path)
            must(issued is not None and issued["sha256"] == issued_sha256
                 and issued["operation"] == self._child(slot, history, issued["material"], now)
                 and not os.path.lexists(reserved_path) and not os.path.lexists(terminal_path), "PGX_SLOT_ALREADY_RESERVED")
            end = expiry(self.approval["expires_at"])
            if history:
                first = self._read(self.state / f"{self.document['stage_order'][0]['id']}.reserved.json")
                end = min(end, expiry(first["reserved_at"]) +
                          timedelta(seconds=self.document["limits"]["schedule_stop_after_s"]))
            must(now + timedelta(seconds=issued["operation"]["budget"]["timeout_s"]) <= end,
                 "PGX_TRAJECTORY_WINDOW_EXPIRED")
            return self._write(reserved_path, {"issued_sha256": issued_sha256, "reserved_at": now.isoformat()})

    def settle(self, slot, reservation_sha256):
        """Publica a partir de evidencia del verificador de confianza."""
        with checkpoint_writer_lock(self.state / "derivation"):
            self._history(slot)
            issued_path, reserved_path, terminal_path = self._files(slot)
            issued, reserved, existing = map(self._read, (issued_path, reserved_path, terminal_path))
            must(issued is not None and reserved is not None and reserved["sha256"] == reservation_sha256
                 and reserved["issued_sha256"] == issued["sha256"], "PGX_DERIVATION_RESERVATION_DIVERGENT")
            if existing is not None:
                must(existing["reservation_sha256"] == reservation_sha256, "PGX_DERIVATION_STATE_DIVERGENT")
                return existing
            evidence, dispatch_receipt = self.verify_result(issued, reserved)
            must(isinstance(evidence, dict) and evidence.keys() == RESULT_FIELDS,
                 "PGX_DERIVATION_RELEASE_UNVERIFIED")
            dispatch = issued["dispatch"]
            if dispatch is not None:
                verify_terminal(dispatch_receipt, dispatch["approval"]["operation_sha256"])
                recovery = (self.document["contract"] == REVIEWED_CONTRACT
                            and issued["material"]["profile"] == "dq-question"
                            and (evidence["status"], dispatch_receipt["status"]) in {
                                ("REJECTED_AND_RELEASED", "INVALID_QUESTION"),
                                ("MEMORY_STOP_AND_RELEASED", "STOPPED_MEMORY")})
                must(dispatch_receipt["terminal_sha256"] == evidence["native_terminal_sha256"]
                     and dispatch_receipt["release_sha256"] == evidence["release_sha256"]
                     and (recovery or evidence["status"] == "TERMINAL_VETO"
                          or (dispatch_receipt["status"] == "SUCCEEDED" and "output_sha256" in dispatch_receipt
                              and evidence["status"] != "MEMORY_STOP_AND_RELEASED")),
                     "PGX_DERIVATION_RELEASE_UNVERIFIED")
            else:
                must(dispatch_receipt is None, "PGX_DERIVATION_RELEASE_UNVERIFIED")
            result = terminal(issued["operation"], **evidence)
            return self._write(terminal_path, {"reservation_sha256": reservation_sha256, "terminal": result})
