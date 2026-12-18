"""Vinculaciones del factorial y del supervisor emitidas desde el registro derivado."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
import os
from pathlib import Path
import stat
from time import sleep

from .append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock
from .pgx_observer_dispatch import fixed_file
from .pgx_supervisor_dispatch import (
    REFINEMENT_DISPATCH_PROFILES, Denied, Registry, bounded_file, checked_refinement_profiles, decode, digest, expiry,
    must, request, valid_session, valid_sha,
)
from . import pgx_purpose as purpose
from .pgx_trajectory_scope import CONTROL_CONTRACT, ORDINARY_CONTRACTS, REFINEMENT_CONTRACT, REVIEWED_CONTRACT, terminal


MOUNT_LIMIT = 4 * 1024**2
LAUNCH_RECORD_LIMIT = MOUNT_LIMIT + 64 * 1024


def protected_directory(path, owner):
    root = Path(path)
    info = root.lstat()
    must(root.is_absolute() and root.resolve(strict=True) == root and stat.S_ISDIR(info.st_mode)
         and info.st_uid == owner and stat.S_IMODE(info.st_mode) == 0o2750,
         "PGX_UNTRUSTED_OPERATION_DIRECTORY")
    return root


def _permit_live(root, permission):
    # También se bloquea una marca ilegible o incompleta. La consulta del
    # estado, la cancelación y la conciliación siguen siendo posibles.
    try:
        (root / f"{permission}.revoked").lstat()
    except FileNotFoundError:
        return
    must(False, "PGX_PERMISSION_REVOKED")


class PendingEvidence(Exception):
    """El productor de confianza aún no ha publicado el material o el resultado."""


class SessionIssuer:
    """Coordinador del custodio para una sesión ya autorizada, sin interfaz del runner."""

    def __init__(self, ledger, operations, *, permission_sha256, issuer_sha256):
        self.root = protected_directory(operations, os.geteuid())
        self.ledger = ledger
        self.permission = permission_sha256
        self.issuer = issuer_sha256
        self.manifest = digest(ledger.document)
        self._verify()

    def _verify(self):
        ledger = self.ledger
        must(ledger.document["contract"] in (*ORDINARY_CONTRACTS, CONTROL_CONTRACT, REFINEMENT_CONTRACT, REVIEWED_CONTRACT,
                                             "atlas-development-trajectory-scope-candidate/v2")
             and valid_sha(self.issuer) and ledger.approval.get("authority_sha256") == self.issuer
             and digest(ledger.approval) == self.permission
             and ledger.approval.get("approved") is True
             and ledger.approval.get("session_id") == ledger.document["session_id"]
             and ledger.approval.get("manifest_sha256") == self.manifest == digest(ledger.document),
             "PGX_DERIVATION_AUTHORITY_DIVERGENT")

    def revoke(self, receipt_sha256, *, grants=None):
        """Revocación monotónica. Las operaciones iniciadas conservan su terminal."""
        self._verify()
        must(valid_sha(receipt_sha256), "PGX_INVALID_REVOCATION")
        with checkpoint_writer_lock(self.ledger.state / "issuer"):
            name = f"{self.permission}.revoked"
            body = canonical_bytes({"permission": self.permission, "receipt": receipt_sha256})
            # Ante un corte entre buzones se puede repetir la misma acta.
            fixed_file(self.root / name, body)
            if grants is not None:
                fixed_file(protected_directory(grants, os.geteuid()) / name, body)

    def supply(self, publish, *, wait=sleep):
        """Mantiene el libro del custodio hasta cierre, veto o fin de ventana.

        Solo PendingEvidence admite espera. El publicador es idempotente por
        reserva y el verificador de confianza es el único que puede cerrarla.
        """
        ledger = self.ledger
        must(callable(ledger.verify_result) and callable(ledger.materialize), "PGX_MISSING_CUSTODIAN")
        stop = expiry(ledger.approval["expires_at"])
        slots = ledger.document["stage_order"]
        with checkpoint_writer_lock(ledger.state / "supply"):
            while True:
                self._verify()
                _, first_path, _ = ledger._files(slots[0]["id"])
                first = ledger._read(first_path)
                if first is not None:
                    stop = min(stop, expiry(first["reserved_at"]) + timedelta(
                        seconds=ledger.document["limits"]["schedule_stop_after_s"]))
                try:
                    # Conciliar antes de publicar, incluso tras el vencimiento.
                    completed = 0
                    for row in ledger.stages():
                        slot = row["id"]
                        _, reservation, terminal_path = ledger._files(slot)
                        if closed := ledger._read(terminal_path):
                            if closed["terminal"]["status"] == "TERMINAL_VETO":
                                self._check_veto(slot, closed)
                                return {"status": "TERMINAL_VETO", "slot": slot}
                            completed += 1
                            continue
                        pending = ledger._read(reservation)
                        if pending is not None:
                            try:
                                closed = ledger.settle(slot, pending["sha256"])
                            except PendingEvidence:
                                marker = ledger._read(ledger.state / f"{slot}.published.json")
                                if marker is not None:
                                    must(marker["reservation_sha256"] == pending["sha256"],
                                         "PGX_DERIVATION_RESERVATION_DIVERGENT")
                                    raise
                            else:
                                if closed["terminal"]["status"] == "TERMINAL_VETO":
                                    return {"status": "TERMINAL_VETO", "slot": slot}
                                completed += 1
                                continue
                        break
                    # advance revalida el historial completo y la revocación.
                    def send(name, issued, reserved):
                        publish(name, issued, reserved)
                        ledger._write(ledger.state / f"{name}.published.json",
                                      {"reservation_sha256": reserved["sha256"]})

                    if self.advance(send) is None:
                        return {"status": "SETTLED", "slots": completed}
                    continue
                except Denied as exc:
                    if ledger.document["contract"] == REVIEWED_CONTRACT and str(exc) in {
                            "PGX_MEMORY_RECOVERY_EXHAUSTED", "PGX_QUESTION_ATTEMPTS_EXHAUSTED"}:
                        return {"status": str(exc), "slot": slot}
                    raise
                except PendingEvidence:
                    _permit_live(self.root, self.permission)
                    remaining = (stop - datetime.now(timezone.utc)).total_seconds()
                    if remaining <= 0:
                        return {"status": "WINDOW_CLOSED", "slot": slot}
                    wait(min(remaining, 2.0))

    def _check_veto(self, slot, closed):
        ledger = self.ledger
        issued, reserved, _ = map(ledger._read, ledger._files(slot))
        must(issued and reserved and reserved["issued_sha256"] == issued["sha256"]
             and closed["reservation_sha256"] == reserved["sha256"],
             "PGX_DERIVATION_RESERVATION_DIVERGENT")
        operation = ledger._child(slot, ledger._history(slot), issued["material"], expiry(reserved["reserved_at"]))
        result = closed["terminal"]
        must(issued["operation"] == operation and result == terminal(operation, **{
            k: result[k] for k in ("status", "output_sha256", "validated_decision_sha256",
                                   "native_terminal_sha256", "release_sha256")}), "PGX_TERMINAL_VETO_OR_DIVERGENCE")

    def advance(self, publish):
        """Deriva la siguiente ranura. El publicador del custodio debe ser idempotente.

        La llamada nunca ejecuta modelos. Tras una caída se vuelve a presentar
        la misma reserva al publicador. El verificador de resultados del libro
        es el único que puede conciliarla mediante settle().
        """
        ledger = self.ledger
        with checkpoint_writer_lock(ledger.state / "issuer"):
            self._verify()
            _permit_live(self.root, self.permission)
            # Vincular antes de materializar. Una sesión no puede tener dos
            # libros diferentes en el mismo registro tras un reinicio.
            fixed_file(self.root / f"{self.permission}.ledger",
                       canonical_bytes({"manifest": self.manifest, "state": digest(str(ledger.state))}))
            stop = expiry(ledger.approval["expires_at"])
            history = []
            for row in ledger.stages():
                slot = row["id"]
                issued, reserved, closed = map(ledger._read, ledger._files(slot))
                if reserved is not None:
                    must(issued is not None and reserved["issued_sha256"] == issued["sha256"],
                         "PGX_DERIVATION_RESERVATION_DIVERGENT")
                    start = expiry(reserved["reserved_at"])
                    if not history:
                        stop = min(stop, start + timedelta(seconds=ledger.document["limits"]["schedule_stop_after_s"]))
                if closed is not None:
                    must(reserved is not None and closed["reservation_sha256"] == reserved["sha256"],
                         "PGX_DERIVATION_RESERVATION_DIVERGENT")
                    operation = ledger._child(slot, history, issued["material"], start)
                    result = closed["terminal"]
                    must(issued["operation"] == operation and result == terminal(operation, **{
                        k: result[k] for k in ("status", "output_sha256", "validated_decision_sha256",
                                               "native_terminal_sha256", "release_sha256")})
                        and (result["status"] == "ADMITTED_AND_RELEASED" or
                             ledger.document["contract"] == REVIEWED_CONTRACT and result["status"] != "TERMINAL_VETO"),
                         "PGX_TERMINAL_VETO_OR_DIVERGENCE")
                    history.append({"operation": operation, "terminal": result})
                    continue
                duration = timedelta(seconds=ledger.document["operation_types"][row["kind"]]["timeout_s"])
                must(datetime.now(timezone.utc) + duration <= stop, "PGX_TRAJECTORY_WINDOW_EXPIRED")
                issued = ledger.issue(slot)
                if reserved is None:
                    reserved = ledger.reserve(slot, issued["sha256"])
                _permit_live(self.root, self.permission)
                must(datetime.now(timezone.utc) + duration <= stop, "PGX_TRAJECTORY_WINDOW_EXPIRED")
                publish(slot, issued, reserved)
                return {"slot": slot, "reservation_sha256": reserved["sha256"]}
            return None


def campaign_permission(root, publisher, aggregate, sid, *, visual=False):
    """El resumen de los 400 permisos nunca sirve de permiso individual."""
    from .pgx_supervisor_dispatch import valid_session

    error = "PGX_DERIVATION_AUTHORITY_DIVERGENT"
    must(purpose.CAMPAIGN and valid_session(sid) and valid_sha(aggregate), error)
    directory = protected_directory(root, publisher)
    table = decode(bounded_file(directory / f"{aggregate}.campaign.json", publisher))
    must(isinstance(table, dict) and len(table) == 400 and sid in table and digest(table) == aggregate
         and all(valid_session(k) and valid_sha(v) for k, v in table.items())
         and len(set(table.values())) == 400 and aggregate not in table.values(), error)
    primary = table[sid]
    if not visual:
        return primary
    binding = decode(bounded_file(directory / f"{primary}.visual.json", publisher))
    must(binding.keys() == {"primary", "session_id", "visual"} and binding["primary"] == primary
         and binding["session_id"] == sid and valid_sha(binding["visual"])
         and binding["visual"] not in table.values() and binding["visual"] != aggregate, error)
    return binding["visual"]


class OperationalRegistry:
    """Conserva el registro estático y lee las operaciones derivadas del custodio."""

    def __init__(self, static_registry, operations, *, publisher_uid, authority_sha256, refinement_profiles=None):
        must(type(publisher_uid) is int and publisher_uid >= 0 and valid_sha(authority_sha256),
             "PGX_DERIVATION_AUTHORITY_DIVERGENT")
        self.static = static_registry
        self.root = protected_directory(operations, publisher_uid)
        self.publisher_uid = publisher_uid
        self.authority_sha256 = authority_sha256
        self.refinement_profiles = checked_refinement_profiles([] if refinement_profiles is None else refinement_profiles)

    def authority_for(self, sid, *, visual=False):
        if purpose.CAMPAIGN:
            return campaign_permission(self.root, self.publisher_uid, self.authority_sha256, sid, visual=visual)
        return self.authority_sha256

    def get(self, value):
        value = request(value)
        key = value["operation_sha256"]
        if purpose.CAMPAIGN:
            must(key not in self.static.operations, "PGX_PROFILE_DISABLED")
        if key in self.static.operations:
            record = self.static.get(value)
            must(record["scope"]["profile"] not in REFINEMENT_DISPATCH_PROFILES, "PGX_REFINEMENT_RESERVATION_REQUIRED")
            return record
        path = self.root / f"{key}.json"
        review = self.root / f"{key}.review.json"
        if os.path.lexists(review):
            must(not os.path.lexists(path), "PGX_REVIEW_DIVERGENT")
            # El lanzador solo pide preflight y no instala el perfil de diálogo.
            must(value["action"] == "status", "PGX_REVIEW_STATUS_ONLY")
            from .pgx_reviewed_trajectory import validate_review_status
            return validate_review_status(decode(bounded_file(review, self.publisher_uid)),
                                          value, self.authority_for(value["session_id"]))
        must(os.path.lexists(path), "PGX_OPERATION_UNKNOWN")
        record = Registry.validate(value, decode(bounded_file(path, self.publisher_uid)))
        if purpose.CAMPAIGN:
            sid = record["scope"]["session_id"]
            primary = self.authority_for(sid)
            visual = record["scope"]["profile"] == "vlm-batch"
            must(record["approval"]["authority_sha256"] == (self.authority_for(sid, visual=True) if visual else primary),
                 "PGX_DERIVATION_AUTHORITY_DIVERGENT")
            if value["action"] in {"submit", "preflight"}:
                _permit_live(self.root, self.authority_sha256)
                _permit_live(self.root, primary)
        if value["action"] in {"submit", "preflight"}:
            _permit_live(self.root, record["approval"]["authority_sha256"])
        profile = record["scope"]["profile"]
        if profile in REFINEMENT_DISPATCH_PROFILES:
            # La publicación del custodio lleva la firma de esta reserva. El lanzador coteja el paquete completo.
            must(profile in self.refinement_profiles, "PGX_PROFILE_DISABLED")
            must(os.path.lexists(self.root / f"{key}.launch.json"), "PGX_REFINEMENT_RESERVATION_REQUIRED")
        else:
            must(profile != "custody-probe" and record["approval"]["authority_sha256"] == self.authority_for(record["scope"]["session_id"]),
                 "PGX_DERIVATION_AUTHORITY_DIVERGENT")
        return record

    def reserved_launch(self, value):
        """Lee una reserva y su montaje emitidos por la misma autoridad del despacho."""
        record = self.get(value)
        path = self.root / f'{value["operation_sha256"]}.launch.json'
        must(os.path.lexists(path), "PGX_DERIVATION_RESERVATION_UNPUBLISHED")
        bundle = decode(bounded_file(path, self.publisher_uid, limit=LAUNCH_RECORD_LIMIT))
        must(isinstance(bundle, dict) and bundle.keys() == {"issued", "reservation", "mount"},
             "PGX_DERIVATION_RESERVATION_DIVERGENT")
        issued, reservation, mount = (bundle[key] for key in ("issued", "reservation", "mount"))
        must(all(isinstance(row, dict) and row.get("sha256") == digest({key: value for key, value in row.items()
                                                                        if key != "sha256"})
                 for row in (issued, reservation)) and issued["dispatch"] == record
             and reservation["issued_sha256"] == issued["sha256"] and isinstance(mount, dict)
             and mount.get("operation_sha256") == record["scope"]["native_operation_sha256"],
             "PGX_DERIVATION_RESERVATION_DIVERGENT")
        return issued, reservation, mount


def publish_reserved(ledger, slot, envelope, *, native_expected, operations, bindings, permitted_mount=None):
    """Publica solo a partir de una reserva persistida por el coordinador."""
    expected_stage = {"qwen": "text", "ct2l": "retrieval", "dq_pilot": "question", "f53": "osm", "vlm": "vlm"}
    stage = next((row for row in ledger.stages() if row["id"] == slot), None)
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
        _permit_live(operations, operation["authorization_sha256"])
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
        body = {"operation": envelope, "authority_sha256": operation["authorization_sha256"],
                "operation_sha256": key}
        if ledger.document["contract"] == REFINEMENT_CONTRACT:
            inputs = native_expected["input"]
            must(permitted_mount is not None, "PGX_REFINEMENT_RESERVATION_REQUIRED")
            must(native_expected["stage"] == f"E{round_index}"
                 and inputs.get("handoff_sha256") == ledger.document["fixed_inputs"]["handoff"]
                 and (stage["kind"] == "f53" or inputs.get("operation_input_sha256") == envelope["input_sha256"]),
                 "PGX_REFINEMENT_INPUT_DIVERGENT")
            body["native_binding"] = {"operation_sha256": record["scope"]["native_operation_sha256"],
                                      "plan_sha256": record["scope"]["plan_sha256"]}
        ticket = {**body, "sha256": digest(body)}
        if permitted_mount is not None:
            scope = record["scope"]
            must(isinstance(permitted_mount, bytes) and len(permitted_mount) <= MOUNT_LIMIT
                 and sha256(permitted_mount).hexdigest() == scope["mount_sha256"],
                 "PGX_LAUNCH_MOUNT_DIVERGENT")
            mount = decode(permitted_mount)
            must(isinstance(mount, dict) and mount.get("operation_sha256") == scope["native_operation_sha256"],
                 "PGX_LAUNCH_MOUNT_DIVERGENT")
            bundle = {"issued": issued, "reservation": reservation, "mount": mount}
            fixed_file(operations / f"{key}.launch.json", canonical_bytes(bundle) + b"\n", limit=LAUNCH_RECORD_LIMIT)
        fixed_file(operations / f"{key}.json", canonical_bytes(record) + b"\n")
        fixed_file(bindings / f'{envelope["operation_id"]}.json', canonical_bytes(ticket) + b"\n")
        return ticket
