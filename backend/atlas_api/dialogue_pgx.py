"""Puertos de sesión para operaciones registradas en PGX."""

from hashlib import sha256
import os
from pathlib import Path
import stat
from threading import Event, Thread
from types import MappingProxyType
from time import monotonic, sleep

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, checkpoint_writer_lock, finalize_json_atomic
from src.tfg_phase0.dialogue_text_blocks import text_digest
from src.tfg_phase0.pgx_native_session import bound_native_session
from src.tfg_phase0.pgx_observer_session import operation_sha256 as observer_operation_sha256
from src.tfg_phase0.pgx_supervisor_client import SupervisorClient, TERMINAL_STATES, verify_terminal
from src.tfg_phase0.pgx_supervisor_dispatch import (
    Denied, bounded_file, checked_refinement_profiles, decode, digest, valid_session, valid_sha,
)

from .dialogue_pgx_projection import CT2L_CPU_PROFILE, ReleasedProjection
from .dialogue_workers import StagePending, StageStopped, Terminal


DISPATCH_FIELDS = {"operation", "authority_sha256", "operation_sha256", "sha256"}


def session_permissions(authorities, seal):
    """El resumen del conjunto nunca es un permiso válido de una de sus sesiones."""
    if (not isinstance(authorities, dict) or len(authorities) not in (8, 400)
            or any(not valid_session(sid) or not valid_sha(pin) for sid, pin in authorities.items())
            or len(set(authorities.values())) != len(authorities)
            or seal != digest(authorities) or seal in authorities.values()):
        raise ValueError("Permisos de sesión ausentes, repetidos o divergentes")
    return MappingProxyType(dict(authorities))


def load_pgx_worker_config(path, *, allow_human_answers=False, factorial=False):
    """Lee la configuración raíz de despacho para factorial o diálogo humano."""
    raw = bounded_file(path, 0)
    config = decode(raw)
    if not isinstance(config, dict):
        raise ValueError("Configuración protegida de Atlas u observador de sesión incompatible")
    human = config.get("contract") == "atlas-interactive-pgx-runtime/v1"
    paths = {"supervisor_socket", "supervisor_outbox", "dispatch_bindings"}
    roles = {"supervisor_uid", "dispatch_publisher_uid"}
    if not human:
        paths.add("question_envelopes")
        roles.add("question_publisher_uid")
    required = paths | roles | {"contract", "timeout_seconds", "authority_sha256"}
    if factorial and not human and "session_authorities" in config:
        session_permissions(config["session_authorities"], config.get("authority_sha256"))
        required.add("session_authorities")
    if "refinement_profiles" in config:
        profiles = checked_refinement_profiles(config["refinement_profiles"])
        required.add("refinement_profiles")
        if "vlm-batch" in profiles:
            required.add("refinement_packets")
            paths.add("refinement_packets")
            if not human and "vlm_assets" in config:
                # Queda dentro del hash de canales. El ejecutor coteja los archivos antes de E0.
                required.add("vlm_assets")
    allowed_fields = (required | {"retrieval_profile"},) if human else (required, required | {"retrieval_profile"})
    if (set(config) not in allowed_fields
            or not (allow_human_answers if human else config["contract"] == "atlas-factorial-pgx-runtime/v1")
            or ("retrieval_profile" in config and (config["retrieval_profile"] != CT2L_CPU_PROFILE
                                                   or type(config["retrieval_profile"]["threads"]) is not int))
            or not all(isinstance(config[key], str) and Path(config[key]).is_absolute() for key in paths)
            or any(type(config[key]) is not int or config[key] < 0 or config[key] == os.geteuid() for key in roles)
            or config["supervisor_uid"] == 0
            or type(config["timeout_seconds"]) is not int or not 1 <= config["timeout_seconds"] <= 540
            or not valid_sha(config["authority_sha256"])):
        raise ValueError("Configuración protegida de Atlas u observador de sesión incompatible")
    return config, sha256(raw).hexdigest()


def build_pgx_worker(config, profile, submissions):
    client = SupervisorClient(config["supervisor_socket"], config["supervisor_outbox"],
                              supervisor_uid=config["supervisor_uid"], timeout_seconds=config["timeout_seconds"])
    return PGXWorkerPort(client, config["dispatch_bindings"], submissions,
                         publisher_uid=config["dispatch_publisher_uid"], authority_sha256=config["authority_sha256"],
                         session_authorities=config.get("session_authorities"),
                         project=ReleasedProjection(profile, require_cpu="retrieval_profile" in config),
                         refinement_profiles=config.get("refinement_profiles"),
                         refinement_packets=config.get("refinement_packets"))


def published_document(root, filename, uid):
    info = root.lstat()
    if (not root.is_absolute() or root.resolve(strict=True) != root or not stat.S_ISDIR(info.st_mode)
            or info.st_uid != uid or info.st_mode & 0o027):
        raise StageStopped("PGX_UNTRUSTED_BINDINGS")
    return decode(bounded_file(root / filename, uid))


class PGXWorkerPort:
    """Reanuda una operación con el mismo ticket y la misma reserva durable."""

    refinement_stages = {"osm": "f53-extraction", "vlm": "vlm-batch"}

    def __init__(self, client, bindings, submissions, *, publisher_uid, authority_sha256, project,
                 refinement_profiles=None, refinement_packets=None, session_authorities=None):
        if (type(publisher_uid) is not int or publisher_uid < 0 or publisher_uid == os.geteuid()
                or not valid_sha(authority_sha256)):
            raise ValueError("Identidad del publicador o autoridad PGX inválida")
        self.client = client
        self.bindings, self.submissions = Path(bindings), Path(submissions)
        self.publisher_uid, self.authority_sha256 = publisher_uid, authority_sha256
        self.session_authorities = (None if session_authorities is None else
                                    session_permissions(session_authorities, authority_sha256))
        self.capture_requests = False
        self.project = project
        self.refinement_profiles = checked_refinement_profiles([] if refinement_profiles is None else refinement_profiles)
        self.refinement_packets = Path(refinement_packets) if refinement_packets is not None else None
        if ("vlm-batch" in self.refinement_profiles
                and (self.refinement_packets is None or not self.refinement_packets.is_absolute()
                     or ".." in self.refinement_packets.parts)):
            raise ValueError("El refinamiento VLM requiere la ruta absoluta de paquetes de Atlas")

    def authority_for(self, sid):
        if self.session_authorities is None:
            return self.authority_sha256
        if not valid_session(sid) or sid not in self.session_authorities:
            raise StageStopped("PGX_OPERATION_DIVERGENT")
        return self.session_authorities[sid]

    def visual_packet_target(self, expected):
        return self.refinement_packets / digest(expected)

    def _ticket(self, operation, *, native_binding=None, handoff_sha256=None):
        local_id = operation["operation_id"]
        if not valid_session(local_id) or not valid_session(operation["session_id"]):
            raise StageStopped("PGX_OPERATION_DIVERGENT")
        authority = self.authority_for(operation["session_id"])
        if native_binding is None:
            native_fields = {}
            required_request = {"authority_sha256": authority}
        else:
            native_fields = {"native_binding": native_binding}
            required_request = {**native_fields, "handoff_sha256": handoff_sha256}
        path = self.bindings / (local_id + ".json")
        try:
            ticket = published_document(self.bindings, path.name, self.publisher_uid)
        except FileNotFoundError as error:
            if error.filename is None or Path(error.filename) != path:
                raise
            raise StagePending("awaiting_authorization", path, stage=operation["stage"], approval_scope={
                "contract": "atlas-pgx-protected-dispatch-request/v1",
                "operation": operation,
                **required_request,
            }) from error
        if (not isinstance(ticket, dict) or ticket.keys() != DISPATCH_FIELDS | native_fields.keys()
                or ticket["operation"] != operation or not valid_sha(ticket["authority_sha256"])
                or (native_binding is None and ticket["authority_sha256"] != authority)
                or (native_binding is not None and self.session_authorities is not None
                    and ticket["authority_sha256"] in (*self.session_authorities.values(), self.authority_sha256))
                or not valid_sha(ticket["operation_sha256"])
                or any(ticket[key] != value for key, value in native_fields.items())
                or ticket["sha256"] != digest({key: value for key, value in ticket.items() if key != "sha256"})):
            raise StageStopped("PGX_OPERATION_DIVERGENT")
        return ticket

    def verify_prefix_terminal(self, operation, terminal):
        """Contrastar el permiso y el cierre de origen sin solicitar otro despacho."""
        try:
            ticket = self._ticket(operation)
        except (StagePending, StageStopped) as error:
            raise ValueError("Falta el permiso original del prefijo de PGX") from error
        telemetry = terminal.get("telemetry", {})
        if telemetry.get("pgx_authority_sha256") != ticket["authority_sha256"]:
            raise ValueError("El terminal del prefijo corresponde a otro permiso de PGX")
        receipt = telemetry.get("supervisor_terminal")
        verify_terminal(receipt, ticket["operation_sha256"])
        if (terminal.get("released") is not True or terminal.get("status") != "SUCCEEDED"
                or receipt["status"] != "SUCCEEDED" or "output_sha256" not in receipt):
            raise ValueError("El prefijo de PGX requiere una salida admitida y liberada")

    def _recover_reserved(self, key):
        # Si la conexión se perdió tras la reserva, el supervisor puede
        # seguir ejecutando esa operación. El lock protege su único despacho.
        deadline = monotonic() + self.client.timeout_seconds
        while (remaining := deadline - monotonic()) > 0:
            try:
                return self.client.call("recover", timeout_seconds=remaining, **key)
            except Denied as error:
                if str(error) != "PGX_SUPERVISOR_BUSY":
                    raise
                sleep(min(1, max(0, deadline - monotonic())))
        raise TimeoutError("Atlas sigue conciliando la reserva original")

    def _dispatch(self, key, cancelled, *, recover=False):
        finished = Event()

        def forward_cancellation():
            while not finished.is_set():
                if not cancelled.wait(0.25):
                    continue
                if finished.is_set():
                    return
                try:
                    self.client.call("cancel", **key)
                except Denied as error:
                    if str(error) != "PGX_NO_OWNED_ACTIVE_OPERATION":
                        return
                    # El supervisor aún puede estar en preflight. Solo
                    # acepta cancelar tras registrar la operación activa.
                    finished.wait(0.25)
                except OSError:
                    return
                else:
                    return

        Thread(target=forward_cancellation, name="pgx-forward-cancellation", daemon=True).start()
        try:
            if recover:
                return self._recover_reserved(key)
            return self.client.call("submit", **key)
        finally:
            finished.set()

    def _capture(self, operation, payload):
        """Mantiene la vista privada del ejecutor y de custodia separada del observador."""
        if not valid_session(operation["operation_id"]) or not valid_session(operation["session_id"]):
            raise StageStopped("PGX_OPERATION_DIVERGENT")
        directory = self.submissions / "requests"
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = directory.lstat()
        if (directory.resolve(strict=True) != directory or not stat.S_ISDIR(info.st_mode)
                or info.st_uid != os.geteuid() or info.st_mode & 0o077):
            raise StageStopped("PGX_UNTRUSTED_BINDINGS")
        path = directory / (operation["operation_id"] + ".json")
        body = dict(operation=operation, authority_sha256=self.authority_for(operation["session_id"]), payload=payload)
        raw = canonical_bytes(body) + b"\n"
        if len(raw) > 4 * 1024**2:
            raise StageStopped("PGX_OPERATION_DIVERGENT")
        with checkpoint_writer_lock(path):
            if os.path.lexists(path):
                if (path.lstat().st_mode & 0o077 or
                        bounded_file(path, os.geteuid(), limit=4 * 1024**2) != raw):
                    raise StageStopped("PGX_OPERATION_DIVERGENT")
            else:
                finalize_json_atomic(output_path=path, document=body)

    def __call__(self, operation, payload, cancelled):
        if operation["stage"] not in {"text", "retrieval", "question"} or operation["input_sha256"] != digest(payload):
            raise StageStopped("PGX_OPERATION_DIVERGENT")
        if self.capture_requests:
            self._capture(operation, payload)
        return self._call(operation, payload, cancelled, self._ticket(operation), self.project)

    def refinement(self, operation, expected, plan, cancelled):
        profile = self.refinement_stages.get(operation["stage"])
        if profile not in self.refinement_profiles:
            raise StageStopped("PGX_REFINEMENT_NOT_QUALIFIED")
        try:
            bound_native_session(profile, expected, operation["session_id"])
        except Denied as error:
            raise StageStopped("PGX_OPERATION_DIVERGENT") from error
        key = digest(expected)
        handoff_sha256 = expected["input"].get("handoff_sha256")
        if (expected["operation_id"] != operation["operation_id"] or expected["stage"] != f"E{operation['round']}"
                or not valid_sha(handoff_sha256) or plan["operation_sha256"] != key or plan["image_id"] is not None
                or (profile == "vlm-batch" and expected["input"]["operation_input_sha256"] != operation["input_sha256"])):
            raise StageStopped("PGX_OPERATION_DIVERGENT")
        native_binding = {"operation_sha256": key, "plan_sha256": digest(plan)}
        if self.capture_requests:
            self._capture(operation, dict(expected=expected, plan=plan))
        ticket = self._ticket(operation, native_binding=native_binding, handoff_sha256=handoff_sha256)
        return self._call(operation, expected, cancelled, ticket, project_refinement)

    def _call(self, operation, payload, cancelled, ticket, project):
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
                    receipt = self._dispatch(key, cancelled, recover=True)
                elif status == "PENDING":
                    if cancelled.is_set() and saved is None:
                        return Terminal(**operation, status="CANCELLED", released=True)
                    if cancelled.is_set():
                        raise StageStopped("RELEASE_UNVERIFIED")
                    if saved is None:
                        finalize_json_atomic(output_path=marker, document=intent)
                    # El supervisor valida el preflight y reserva la misma clave bajo
                    # su lock antes de lanzar. Un segundo envío no puede lanzar otra vez.
                    try:
                        receipt = self._dispatch(key, cancelled)
                    except (TimeoutError, ConnectionError):
                        # Si hubo reserva, conciliar el mismo ticket antes de pausar la sesión.
                        # Un estado pendiente deja la decisión al mecanismo durable de reanudación.
                        receipt = self.client.call("status", timeout_seconds=min(5, self.client.timeout_seconds), **key)
                        if receipt["status"] == "PENDING":
                            raise
                        if receipt["status"] == "RESERVED":
                            receipt = self._dispatch(key, cancelled, recover=True)
                    except Denied as error:
                        if str(error) != "PGX_OPERATION_CONSUMED":
                            raise
                        receipt = self._dispatch(key, cancelled, recover=True)
                else:
                    raise StageStopped("PGX_SUBMISSION_OUTCOME_UNKNOWN")
        if receipt["status"] not in TERMINAL_STATES:
            raise StageStopped("PGX_SUBMISSION_OUTCOME_UNKNOWN")
        verify_terminal(receipt, key["operation_sha256"])
        telemetry = {"supervisor_terminal": receipt, "pgx_authority_sha256": ticket["authority_sha256"]}
        if receipt["status"] != "SUCCEEDED":
            status = receipt["status"]
            if status == "INVALID_QUESTION":
                if operation["stage"] != "question":
                    raise StageStopped("INVALID_TERMINAL", "El rechazo de pregunta pertenece a otra etapa")
                telemetry["question_issue"] = receipt["question_issue"]
            return Terminal(**operation, status=status, released=True, telemetry=telemetry)
        projection = self.client.read_released(receipt, **key)
        result = project(operation, payload, projection)
        return Terminal(**operation, status="SUCCEEDED", released=True, result=result, telemetry=telemetry)


def project_refinement(operation, expected, projection):
    envelope = {"operation_sha256", "session_id", "native_terminal_sha256", "release_sha256"}
    body = {key: value for key, value in projection.items() if key not in envelope}
    if operation["stage"] == "osm":
        if (body.keys() != {"raw_output", "text_sha256", "model_revision", "native_operation_id"}
                or not isinstance(body["raw_output"], str) or body["text_sha256"] != text_digest(body["raw_output"])
                or body["model_revision"] != expected["model_revision"]
                or body["native_operation_id"] != expected["operation_id"]):
            raise StageStopped("PGX_PROJECTION_DIVERGENT")
    elif (body.keys() != {"views", "resources"} or not isinstance(body["views"], dict)
          or len(body["views"]) != len(expected["input"]["views"]) or not isinstance(body["resources"], dict)):
        raise StageStopped("PGX_PROJECTION_DIVERGENT")
    return body


class PGXQuestionBinding:
    """El factorial usa el permiso publicado junto al terminal liberado de DQ."""

    def __init__(self, envelopes, *, publisher_uid, authority_for=None):
        if type(publisher_uid) is not int or publisher_uid < 0 or publisher_uid == os.geteuid():
            raise ValueError("Identidad del publicador de preguntas inválida")
        self.envelopes, self.publisher_uid = Path(envelopes), publisher_uid
        self.authority_for = authority_for

    def __call__(self, state, request):
        expected = self.released_envelope(state, request)
        name = f"{state['id']}-observer-q{request['question']['round']}.json"
        envelope = published_document(self.envelopes, name, self.publisher_uid)
        if envelope != expected:
            raise StageStopped("PGX_OBSERVER_SESSION_DIVERGENT")
        return envelope

    def released_envelope(self, state, request):
        """Reconstruye la identidad para validar un recibo que ya se guardó."""
        sid, index = state["id"], request["question"]["round"]
        if not valid_session(sid) or type(index) is not int or not 1 <= index <= 3:
            raise StageStopped("PGX_OBSERVER_SESSION_DIVERGENT")
        terminals = [row["terminal"] for row in state["workers"] if "terminal" in row
                     and row["operation"]["stage"] == "question" and row["operation"]["round"] == index - 1]
        if len(terminals) != 1 or terminals[0]["released"] is not True or terminals[0]["status"] != "SUCCEEDED":
            raise StageStopped("PGX_OBSERVER_QUESTION_NOT_RELEASED")
        telemetry = terminals[0]["telemetry"]
        if self.authority_for is not None and telemetry["pgx_authority_sha256"] != self.authority_for(sid):
            raise StageStopped("PGX_OBSERVER_SESSION_DIVERGENT")
        terminal = telemetry["supervisor_terminal"]
        verify_terminal(terminal, terminal["operation_sha256"])
        if "output_sha256" not in terminal:
            raise StageStopped("PGX_OBSERVER_QUESTION_NOT_RELEASED")
        envelope = {"session_id": sid, "request": request,
                    "authorization_sha256": telemetry["pgx_authority_sha256"],
                    "question_terminal_sha256": terminal["terminal_sha256"]}
        observer_operation_sha256(envelope)
        return envelope
