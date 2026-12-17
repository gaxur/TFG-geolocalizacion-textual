"""Fase 5. Adaptación del almacén ordinario de sesiones al ejecutor factorial."""

from collections import Counter
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import os
from time import monotonic, sleep
from uuid import NAMESPACE_URL, uuid5

from src.tfg_phase0.dialogue_continuity import PARTIAL_OUTCOME, PARTIAL_POLICY, PARTIAL_STOP
from src.tfg_phase0.factorial_observer import ObserverFailure, PROTOCOL, private_read, private_write
from src.tfg_phase0.dq_recovery_policy import FLEXIBLE_VERSIONS
from src.tfg_phase0.factorial_execution import PREFIX_REUSE, CampaignPaused, CampaignUnsuccessful, digest, outcome_class, read
from src.tfg_phase0.mapillary_visual_pilot import reject_ground_truth

from .dialogue_handoff import project_expanded_refinement
from .dialogue_interactive_routes import InteractiveStart
from .dialogue_sessions import ACTIVE, WAITING, directed_review_enabled, partial_dialogue_receipt, refinement_condition
from .dialogue_workers import MAX_ROUNDS
from .routes.dialogue import Answer

OPTIONAL = ("dialogue", "osm", "vlm")
ACTUAL = {"qwen": "text", "ct2l": "retrieval", "dialogue": ("panel", "question"), "osm": "osm", "vlm": "vlm"}
PREFIX_STATE_FIELDS = (
    "round", "text_state", "queries", "rankings", "turns", "panels", "text_proposals",
    "text_admissions", "question_recoveries",
    "dialogue_continuation", "dialogue_continuation_resume", "text_readmissions", "projection_recovery",
)
PREFIX_POLICY_FIELDS = (
    "source", "profile", "admission_policy", "visual_profile", "visual_minimum", "flexible_units_only",
    "cartographic_fidelity", "qwen_units_prompt_version", "question_policy", "question_review_policy",
    "dialogue_continuation_policy", "dialogue_profile_sha256", "question_reviewer",
    "question_maximum_attempts", "question_visual_token_budget", "refinement_text_policy",
)


def session_id_for(campaign_sha, job):
    return str(uuid5(NAMESPACE_URL, digest({
        "campaign_sha256": campaign_sha, "location_id": job["location_id"], "variant": job["variant"],
    })))


def check_issuer_veto(port, sid, store):
    """Concilia un cierre del emisor antes de intentar otro despacho o respuesta."""
    from src.tfg_phase0.pgx_supervisor_dispatch import must, valid_session
    from .dialogue_pgx import published_document

    invalid = "PGX_DERIVATION_AUTHORITY_DIVERGENT"
    must(valid_session(sid), invalid)
    name = f"{sid}.terminal-veto.json"
    # El formato anterior solo identificaba una sesión en todo el directorio.
    if os.path.lexists(port.bindings / "terminal-veto.json"):
        must(port.session_authorities is None and not os.path.lexists(port.bindings / name), invalid)
        name = "terminal-veto.json"
    elif not os.path.lexists(port.bindings / name):
        return
    marker = published_document(port.bindings, name, port.publisher_uid)
    must(isinstance(marker, dict), invalid)
    slot = marker.get("slot")
    stop = dict(status="TERMINAL_VETO", slot=slot, session_id=sid, permission_sha256=port.authority_for(sid))
    must(isinstance(slot, str) and 0 < len(slot) <= 32 and marker == {**stop, "sha256": digest(stop)}, invalid)
    # El terminal local de un trabajador todavía activo debe persistirse primero.
    with store.lock:
        if store.load(sid)["status"] in WAITING | {"awaiting_answer"}:
            raise CampaignUnsuccessful("failed", "PGX_TERMINAL_VETO", {"session_id": sid, "slot": slot})


def observation_request(location_id, state, turn_index):
    fields = ("round", "question", "clarifications")
    return {
        "query_id": location_id, "description": state["description"],
        "question": {key: state["turns"][turn_index][key] for key in fields},
        "prior_turns": [{key: turn[key] for key in (*fields, "answer")} for turn in state["turns"][:turn_index]],
    }


def durations(session):
    """Intervalos visibles de servicio, con la espera humana fuera de las etapas."""
    events = session["events"]
    elapsed = {}
    for begin, end in zip(events, events[1:]):
        start = datetime.fromisoformat(begin["at"])
        duration = (datetime.fromisoformat(end["at"]) - start).total_seconds()
        if duration < 0:
            raise ValueError("Reloj del expediente no monótono")
        key = begin["round"], begin["status"]
        elapsed[key] = elapsed.get(key, 0) + duration
    return elapsed


def completed_workers(records):
    """Conserva el éxito y deja los vetos visuales liberados en el historial."""
    if not records:
        return records
    final = records[-1]
    operation = final["operation"]
    final_terminal = final.get("terminal", {})
    if (operation["stage"] != "vlm" or final["status"] != "SUCCEEDED"
            or final_terminal.get("status") != "SUCCEEDED" or final_terminal.get("released") is not True
            or any(final_terminal.get(key) != value for key, value in operation.items())):
        return records
    identity = {key: value for key, value in operation.items() if key != "operation_id"}
    accepted = []
    for row in records:
        terminal = row.get("terminal", {})
        previous = row["operation"]
        if (row["status"] in {"STOPPED_MEMORY", "PREFLIGHT_FAILED"}
                and terminal.get("released") is True and terminal.get("status") == row["status"]
                and all(terminal.get(key) == value for key, value in previous.items())
                and previous["operation_id"] != operation["operation_id"]
                and {key: value for key, value in previous.items() if key != "operation_id"} == identity):
            continue
        accepted.append(row)
    return accepted


def matching_osm_worker(base, refined):
    if not refined["workers"]:
        return None
    row = refined["workers"][-1]
    operation = row["operation"]
    terminal = row.get("terminal", {})
    handoff = base["refinement_handoff"]
    if (operation["stage"] == "osm" and row["status"] == "SUCCEEDED"
            and terminal.get("status") == "SUCCEEDED" and terminal.get("released") is True
            and all(terminal.get(key) == value for key, value in operation.items())
            and refined["refinement_handoff"] == handoff
            and all(refined.get(key) == base.get(key) for key in (*PREFIX_STATE_FIELDS, *PREFIX_POLICY_FIELDS))
            and operation["input_sha256"] == digest({"handoff": handoff})):
        return row
    return None


class ExecutionWindow:
    def __init__(self, stop_at, drain_seconds, *, clock=lambda: datetime.now(timezone.utc)):
        if stop_at.tzinfo is None or type(drain_seconds) is not int or drain_seconds <= 0:
            raise ValueError("La ventana precisa zona horaria y margen de cierre positivo")
        self.stop_at = stop_at
        self.drain_at = stop_at - timedelta(seconds=drain_seconds)
        self.clock = clock

    def admits_stage(self):
        return self.clock() < self.drain_at

    def expired(self):
        return self.clock() >= self.stop_at


class FactorialSessionAdapter:
    def __init__(self, store, profile, *, campaign_sha, responses=None, observer=None, answer_receipts=None,
                 observer_binding=None, window=None, interval=1.0, wait=sleep, reuse_prefixes=False,
                 wait_for_permissions=False, continuity_policy=None, session_namespace=None, text_control=False,
                 stop_before_refinement=False):
        self.store = store
        self.profile = profile
        self.campaign_sha = campaign_sha
        self.session_namespace = campaign_sha if session_namespace is None else session_namespace
        if stop_before_refinement and (stop_before_refinement is not True or text_control or reuse_prefixes
                                       or observer_binding is None or not wait_for_permissions):
            raise ValueError("El traspaso E3 necesita una sesión PGX revisada independiente")
        self.stop_before_refinement = text_control or stop_before_refinement
        self.text_control = text_control
        if text_control:
            if (text_control is not True or reuse_prefixes or any(value is not None for value in
                    (observer, responses, answer_receipts, observer_binding))):
                raise ValueError("El control E0 solo admite una sesión sin respuestas ni reutilización")
        elif (observer is None) == (responses is None) or (observer is not None and answer_receipts is None):
            raise ValueError("Configura un observador o un directorio histórico de respuestas")
        self.responses = responses
        self.observer = observer
        if observer_binding is not None and observer is None:
            raise ValueError("La vinculación PGX requiere un observador de sesión")
        self.observer_binding = observer_binding
        self.answer_receipts = answer_receipts
        self.reuse_prefixes = reuse_prefixes
        self.continuity_policy = continuity_policy
        if wait_for_permissions and window is None:
            raise ValueError("La espera de permisos requiere una ventana con cierre")
        self.wait_for_permissions = wait_for_permissions
        self.window = window
        if window is not None:
            self.store.stage_window_open = window.admits_stage
        self.interval = interval
        self.wait = wait

    def execute(self, job, description):
        return self._run(job, description, existing_only=False)

    def resume(self, job, description):
        return self._run(job, description, existing_only=True)

    def _run(self, job, description, *, existing_only):
        if self.text_control and (job["modules"]["dialogue"] is not False
                                  or job["modules"]["qwen"] is not True or job["modules"]["ct2l"] is not True):
            raise ValueError("El control E0 requiere Qwen y CT2L sin diálogo")
        sid = session_id_for(self.session_namespace, job)
        request = InteractiveStart(
            id=sid, description=description, mode="witness", modules={key: job["modules"][key] for key in OPTIONAL},
        )
        modules = request.modules.model_dump()
        if sha256(description.encode()).hexdigest() != job["description_sha256"]:
            raise ValueError("Descripción divergente del manifiesto")
        try:
            existing = self.store.load(sid)
        except FileNotFoundError:
            if existing_only:
                raise CampaignUnsuccessful("failed", "INTERRUPTED_BEFORE_SESSION", {"session_id": sid})
            if not (self.reuse_prefixes and (modules["osm"] or modules["vlm"])
                    and self._start_from_prefix(job, sid, request.description, modules)):
                self.store.start(sid, request.description, request.mode, modules)
        else:
            self._check_session(existing, sid, request.description, modules)
            if self._verify_prefix(existing, job) and modules["dialogue"]:
                origin = existing["prefix_reuse"]["base_session_id"]
                self._validate_reused_answers(job, existing, origin)
        cancelled_by_window = False
        while True:
            state = self.store.load(sid)
            self._check_session(state, sid, request.description, modules)
            status = state["status"]
            if self.wait_for_permissions and status in WAITING | {"awaiting_answer"}:
                from .dialogue_pgx import PGXWorkerPort

                port = getattr(self.store.workers, "ports", {}).get("question")
                if isinstance(port, PGXWorkerPort):
                    check_issuer_veto(port, sid, self.store)
            if status in ACTIVE:
                if self.window is not None and self.window.expired() and status != "cancelling":
                    with self.store.lock:
                        if self.store.load(sid)["status"] in ACTIVE:
                            self.store.stop(sid, early=False)
                            cancelled_by_window = True
                self.wait(self.interval)
                continue
            if status == "awaiting_execution_window":
                with self.store.lock:
                    current = self.store.load(sid)
                    if current["status"] != status:
                        continue
                    if sid in self.store.cancellations:
                        settling = True
                    elif self.store.resume_execution_window(current):
                        continue
                    else:
                        settling = False
                if settling:
                    self.wait(self.interval)
                    continue
                self._window_pause(sid, state["pending"]["stage"])
            if status == "awaiting_answer":
                if self.text_control:
                    raise ValueError("Pregunta inesperada en el control E0")
                if self.window is not None and not self.window.admits_stage():
                    self._window_pause(sid, "observer")
                if self.observer is None:
                    self._answer(state)
                else:
                    try:
                        self._observe(job, state)
                    except CampaignPaused as pause:
                        if not self.wait_for_permissions or pause.detail["status"] != "awaiting_observer_grant":
                            raise
                        self.wait(self.interval)
                continue
            if status in WAITING:
                if self.stop_before_refinement and status == "awaiting_authorization" and state["pending"]["stage"] in ("osm", "vlm"):
                    raise CampaignPaused({"session_id": sid, "status": status, "stage": state["pending"]["stage"]})
                if self.window is not None and not self.window.admits_stage():
                    self._window_pause(sid, state["pending"]["stage"])
                if status == "awaiting_question_review" and self.wait_for_permissions:
                    from src.tfg_phase0.development_dialogue_profile import VERSION

                    if state.get("question_policy") == VERSION:
                        from scripts.pgx_publish_question_review import publish

                        review = dict(self.store.development_review)
                        if "authority_for" in review:
                            review["authority_sha256"] = review.pop("authority_for")(sid)
                        if publish(self.store.root, sid, **review) is None:
                            self.wait(self.interval)
                            continue
                        if self.window is not None and not self.window.admits_stage():
                            self._window_pause(sid, "question")
                with self.store.lock:
                    current = self.store.load(sid)
                    if current["status"] != status or self.store.resume_waiting(current):
                        continue
                if self.wait_for_permissions:
                    self.wait(self.interval)
                    continue
                raise CampaignPaused({"session_id": sid, "status": status, "stage": state["pending"]["stage"]})
            if status == "stopped" and state["stop_code"] == "WORKER_INTERRUPTED" and not cancelled_by_window:
                with self.store.lock:
                    current = self.store.load(sid)
                    settling = sid in self.store.cancellations
                    if not settling:
                        if self.store.resume_protected_dispatch(current) or self.store.resume_dialogue_continuation(current):
                            continue
                        if (self.window is not None and not self.window.admits_stage()
                                and (record := self.store.protected_dispatch_to_resume(current)) is not None):
                            self._window_pause(sid, record["operation"]["stage"])
                if settling:
                    self.wait(self.interval)
                    continue
            if cancelled_by_window:
                raise CampaignUnsuccessful("failed", "NIGHT_WINDOW_EXPIRED_IN_STAGE", {
                    "session_id": sid, "elapsed_seconds": sum(durations(state).values()),
                    "round": state["round"], "runtime_stop_code": state["stop_code"],
                    "completed_rounds": state["rankings"][-1]["round"] if state["rankings"] else 0,
                    "last_stage": state["workers"][-1]["operation"]["stage"] if state["workers"] else None,
                })
            return self._result(state, modules, job=job)

    def _prefix_identity(self, job, *, osm):
        dialogue = job["modules"]["dialogue"]
        modules = {"dialogue": dialogue, "osm": osm, "vlm": False}
        source_job = {**job, "variant": f"D{int(dialogue)}-O{int(osm)}-V0"}
        return session_id_for(self.session_namespace, source_job), modules, source_job["variant"]

    def _prefix_source(self, job, description, *, osm):
        source_id, modules, variant = self._prefix_identity(job, osm=osm)
        try:
            source = self.store.load(source_id)
        except FileNotFoundError:
            return None
        if source["status"] != "completed":
            return None
        self._check_session(source, source_id, description, modules)
        try:
            self._result(source, modules, job=job)
        except CampaignUnsuccessful:
            return None
        if modules["dialogue"]:
            if prefix := source.get("prefix_reuse"):
                self._validate_reused_answers(job, source, prefix["base_session_id"])
            else:
                self._validate_reused_answers(job, source, source_id, variant)
        for row in completed_workers(source["workers"]):
            self.store.workers.validate(row["operation"], row["terminal"])
        handoff = source["refinement_handoff"]
        if (source["refinement"]["provenance"] != handoff["provenance"]
                or source["refinement"]["refinement_result"] != handoff["refinement_result"]):
            raise ValueError("El prefijo factorial diverge del handoff admitido")
        return source

    def _start_from_prefix(self, job, sid, description, modules):
        started = monotonic()
        with self.store.lock:
            try:
                self.store.load(sid)
            except FileNotFoundError:
                pass
            else:
                return True
            base = self._prefix_source(job, description, osm=False)
            if base is None:
                return False
            session = self.store.new_session(sid, description, "witness", modules)
            if any(session.get(key) != base.get(key) for key in PREFIX_POLICY_FIELDS):
                return False
            handoff = base["refinement_handoff"]
            rows = completed_workers(base["workers"])
            origins = {base["id"]: digest(base)}
            if modules["osm"] and modules["vlm"] and (refined := self._prefix_source(job, description, osm=True)):
                if row := matching_osm_worker(base, refined):
                    rows = [*rows, row]
                    origins[refined["id"]] = digest(refined)
            session.update({key: base[key] for key in PREFIX_STATE_FIELDS if key in base})
            session.update(workers=rows, refinement_handoff=handoff, prefix_reuse={
                "contract": PREFIX_REUSE, "campaign_sha256": self.campaign_sha,
                "base_session_id": base["id"], "origins": origins, "handoff_sha256": digest(handoff),
                "terminals": [{"operation_id": row["operation"]["operation_id"],
                               "terminal_sha256": digest(row["terminal"])} for row in rows],
                "projection_seconds": monotonic() - started,
            })
            self.store.enqueue(session)
        return True

    def _verify_dispatches(self, base):
        # El UUID de sesión se calcula antes de firmar cada permiso del lote.
        from .dialogue_pgx import PGXWorkerPort

        port = getattr(self.store.workers, "ports", {}).get("text")
        if isinstance(port, PGXWorkerPort) and port.session_authorities is not None:
            for row in base["workers"]:
                if row["operation"]["stage"] in {"text", "retrieval", "question"}:
                    port.verify_prefix_terminal(row["operation"], row["terminal"])

    def _verify_prefix(self, state, job):
        prefix = state.get("prefix_reuse")
        if prefix is None:
            if any(row["operation"]["session_id"] != state["id"] for row in state.get("workers", ())):
                raise ValueError("Falta el recibo de los expedientes de origen")
            if self.reuse_prefixes and state.get("status") == "completed":
                self._verify_dispatches(state)
            return frozenset()
        modules = state["interactive_modules"]
        if (job is None or not self.reuse_prefixes or not (modules["osm"] or modules["vlm"])
                or prefix["base_session_id"] not in prefix["origins"]):
            raise ValueError("Falta el expediente base de los recibos reutilizados")
        # Recalcular los UUID desde la misma fila antes de abrir cualquier expediente.
        # Un inventario resellado por sí solo no identifica el literal ni los módulos de origen.
        origins = {}
        for osm in (False, True):
            sid, switches, _ = self._prefix_identity(job, osm=osm)
            if osm and not (modules["osm"] and modules["vlm"] and sid in prefix["origins"]):
                continue
            if not osm and sid != prefix["base_session_id"]:
                raise ValueError("El expediente de origen pertenece a otra ubicación o variante")
            source = self.store.load(sid)
            self._check_session(source, sid, state["description"], switches)
            if source["status"] != "completed" or digest(source) != prefix["origins"][sid]:
                raise ValueError("Los recibos reutilizados divergen de sus expedientes de origen")
            origins[sid] = source
        base = origins[prefix["base_session_id"]]
        if (prefix["contract"] != PREFIX_REUSE or prefix["campaign_sha256"] != self.campaign_sha
                or prefix["handoff_sha256"] != digest(state["refinement_handoff"])
                or base["refinement_handoff"] != state["refinement_handoff"]
                or any(state.get(key) != base.get(key) for key in (*PREFIX_STATE_FIELDS, *PREFIX_POLICY_FIELDS))
                or origins.keys() != prefix["origins"].keys()):
            raise ValueError("Los recibos reutilizados divergen de sus expedientes de origen")

        self._verify_dispatches(base)
        expected = list(completed_workers(base["workers"]))
        if base.get("prefix_reuse") or any(row["operation"]["session_id"] != base["id"] for row in expected):
            raise ValueError("El expediente de origen no es la trayectoria base")
        if len(origins) > 1:
            refined = next(origin for sid, origin in origins.items() if sid != prefix["base_session_id"])
            if (row := matching_osm_worker(base, refined)) is None or row["operation"]["session_id"] != refined["id"]:
                raise ValueError("Los recibos reutilizados divergen de sus expedientes de origen")
            expected.append(row)

        rows = state["workers"][:len(expected)]
        if (prefix["terminals"] != [{"operation_id": row["operation"]["operation_id"],
                                    "terminal_sha256": digest(row["terminal"])} for row in expected]
                or len(rows) != len(expected)
                or any(row["operation"]["session_id"] != state["id"] for row in state["workers"][len(expected):])):
            raise ValueError("Los recibos reutilizados divergen de sus expedientes de origen")
        for prior, row in zip(expected, rows, strict=True):
            if (prior["operation"] != row["operation"] or prior["terminal"] != row["terminal"]
                    or prior["status"] != row["status"]):
                raise ValueError("La operación reutilizada no coincide con su terminal original")
        return frozenset(row["operation"]["operation_id"] for row in rows)

    def _window_pause(self, sid, stage):
        raise CampaignPaused({"session_id": sid, "status": "awaiting_execution_window", "stage": stage,
                              "stop_at": self.window.stop_at.isoformat()})

    def _check_session(self, state, sid, description, modules):
        from src.tfg_phase0.development_dialogue_profile import VERSION, verify_session

        exterior = state.get("question_policy") == VERSION
        binding = getattr(self.store, "development_review", None)
        if exterior != (binding is not None):
            raise ValueError("El perfil de la sesión no coincide con el revisor protegido")
        if exterior:
            verify_session(state, seal=binding["profile_sha256"])
        if (state["id"] != sid or state["description"] != description
                or state["mode"] != "witness" or state["interactive_modules"] != modules
                or state["source"] != self.store.workers.source
                or state["search_area"]["catalog_identity"] != self.profile.area["catalog_identity"]
                or state["reserve_size"] != 50 or state.get("automatic_abstention", False) is not False
                or directed_review_enabled(state) != exterior
                or (state["visual_profile"], state["visual_minimum"]) != ("B_adaptive", 0 if exterior else 9)):
            raise ValueError("Sesión ordinaria divergente del manifiesto factorial")

    def _submitted_answer(self, state, turn, sid):
        question = {key: turn[key] for key in ("round", "question", "clarifications")}
        question_sha = digest(question)
        path = self.responses / sid / f"Q{turn['round']}.json"
        if not path.is_file():
            raise CampaignPaused({"session_id": sid, "status": "awaiting_answer",
                                  "question_sha256": question_sha, **question})
        submitted = read(path)
        reject_ground_truth(submitted)
        source = "simulated_fixture" if state["source"] == "simulation" else "human_observer"
        if (set(submitted) != {"session_id", "question_sha256", "round", "source", "answer"}
                or submitted["session_id"] != sid or submitted["question_sha256"] != question_sha
                or submitted["round"] != turn["round"] or submitted["source"] != source):
            raise ValueError("Respuesta fuera de la pregunta sellada o del protocolo de observación humana")
        return Answer(round=submitted["round"], answer=submitted["answer"])

    def _answer(self, state):
        turn = state["turns"][-1]
        if turn["round"] != state["round"] + 1:
            raise ValueError("La pregunta pendiente pertenece a otra ronda")
        validated = self._submitted_answer(state, turn, state["id"])
        self.store.answer(state["id"], validated.round, validated.answer)

    def _verify_protected_answer(self, state, receipt, origin, variant, answer):
        from src.tfg_phase0.pgx_observer_session import SessionObserverClient

        if isinstance(self.observer, SessionObserverClient):
            from src.tfg_phase0.factorial_observer_receipts import verify_persisted

            base = state if origin == state["id"] else self.store.load(origin)
            if (self.observer_binding is None or base["id"] != origin
                    or base["description"] != state["description"] or base["turns"] != state["turns"]):
                raise ValueError("Historial protegido ajeno a la respuesta")
            envelope = self.observer_binding.released_envelope(base, receipt["request"])
            verify_persisted(receipt, envelope, self.observer.manifest, origin_variant=variant, answer=answer)

    def _validate_reused_answers(self, job, state, origin, variant="D1-O0-V0"):
        base_job = {**job, "variant": variant}
        if origin != session_id_for(self.session_namespace, base_job):
            raise ValueError("El diálogo no procede del brazo base de la ubicación")
        for index, turn in enumerate(state["turns"]):
            if self.observer is None:
                answer = self._submitted_answer(state, turn, origin).answer
            else:
                request = observation_request(job["location_id"], state, index)
                receipt = private_read(self.answer_receipts / origin / f"Q{turn['round']}.json")
                if (receipt["session_id"] != origin or receipt["source"] != PROTOCOL
                        or receipt["variant"] != variant or receipt["request"] != request
                        or receipt["request_sha256"] != digest(request)):
                    raise ValueError("Las observaciones de origen divergen del diálogo reutilizado")
                answer = Answer(round=turn["round"], answer=receipt["result"]["answer"]).answer
                self._verify_protected_answer(state, receipt, origin, variant, answer)
            if turn["answer"] != answer:
                raise ValueError("Las observaciones de origen divergen del diálogo reutilizado")

    def _observe(self, job, state):
        sid = state["id"]
        turn = state["turns"][-1]
        request = observation_request(job["location_id"], state, len(state["turns"]) - 1)
        question = request["question"]
        reject_ground_truth(request)
        path = self.answer_receipts / sid / f"Q{turn['round']}.json"
        identity = {"source": PROTOCOL, "session_id": sid,
                    "variant": job["variant"], "request": request, "request_sha256": digest(request)}
        awaiting_grant = {"session_id": sid, "status": "awaiting_observer_grant",
                          "round": turn["round"], "question_sha256": digest(question)}
        if path.exists():
            receipt = private_read(path)
            if self.observer_binding is not None:
                envelope = self.observer_binding.released_envelope(state, request)
                identity["pgx_envelope_sha256"] = digest(envelope)
            if any(receipt.get(key) != value for key, value in identity.items()):
                raise ValueError("Recibo de observación de otra ronda o variante")
        else:
            message = request
            if self.observer_binding is not None:
                try:
                    message = self.observer_binding(state, request)
                except FileNotFoundError as error:
                    raise CampaignPaused(awaiting_grant) from error
                identity["pgx_envelope_sha256"] = digest(message)
            started = monotonic()
            try:
                result = self.observer.respond(message)
            except ObserverFailure as error:
                code = str(error)
                if self.observer_binding is not None and code == "OBSERVER_SESSION_NOT_AUTHORIZED":
                    # El observador comprueba el permiso antes de consultar el expediente.
                    raise CampaignPaused(awaiting_grant) from error
                if code in {"OBSERVER_TRANSPORT_ERROR", "OBSERVER_PEER_MISMATCH",
                            "OBSERVER_PROTOCOL_DIVERGENCE", "OBSERVER_BUDGET_EXHAUSTED",
                            "OBSERVER_BUDGET_UNVERIFIED"}:
                    raise CampaignPaused({"session_id": sid, "status": code, "round": turn["round"],
                                          "question_sha256": digest(question)}) from error
                result = {"error": code}
            receipt = private_write(path, {**identity, "result": result,
                                           "exchange_seconds": monotonic() - started})
        result = receipt["result"]
        if result.get("error"):
            diagnostic = {
                "session_id": sid, "round": turn["round"], "observer_receipt_sha256": receipt["sha256"],
                "completed_dialogue_rounds": state["round"],
                "completed_rounds": state["rankings"][-1]["round"] if state["rankings"] else 0,
            }
            raise CampaignUnsuccessful("failed", result["error"], diagnostic)
        validated = Answer(round=turn["round"], answer=result["answer"])
        reject_ground_truth(validated.model_dump())
        self._verify_protected_answer(state, receipt, sid, job["variant"], validated.answer)
        if self.window is not None and not self.window.admits_stage():
            self._window_pause(sid, "observer_submit")
        self.store.answer(sid, validated.round, validated.answer)

    def _result(self, state, modules, *, job=None):
        if getattr(self.store, "development_review", None):
            from src.tfg_phase0.development_review_authority import audit_completed

            audit_completed(self.store, state)
        elapsed = durations(state)
        transition_counts = Counter((event["round"], event["status"]) for event in state["events"][:-1])
        workers = state["workers"]
        checkpoints = state["rankings"]
        reused = self._verify_prefix(state, job)

        def worker_elapsed(row):
            operation = row["operation"]
            if reused and operation["session_id"] != state["id"]:
                return 0.0
            key = operation["round"], operation["stage"]
            measured = row.get("terminal", {}).get("telemetry", {}).get("stage_wall_seconds")
            if measured is not None:
                return measured
            if "launch_wall_seconds" in row:
                return row["launch_wall_seconds"]
            if transition_counts[key] == 1:
                return elapsed[key]
            return None

        diagnostic = {
            "session_id": state["id"], "session_sha256": digest(state),
            "elapsed_seconds": sum(elapsed.values()), "stop_code": state["stop_code"],
            "execution_window_wait_seconds": sum(value for (_, status), value in elapsed.items()
                                                 if status == "awaiting_execution_window"),
            "transition_timings": [
                {"round": round_index, "status": status, "interval_count": transition_counts[(round_index, status)],
                 "elapsed_seconds": seconds}
                for (round_index, status), seconds in elapsed.items()
            ],
            "last_ct2l_round": checkpoints[-1]["round"] if checkpoints else None,
            "completed_rounds": checkpoints[-1]["round"] if checkpoints else 0,
            "diagnostic_ct2l_top10": [row["candidate_id"] for row in checkpoints[-1]["reserve"][:10]] if checkpoints else [],
            "workers": [
                {"operation_id": row["operation"]["operation_id"], "round": row["operation"]["round"],
                 "stage": row["operation"]["stage"], "status": row["status"],
                 "elapsed_seconds": worker_elapsed(row),
                 "released": row.get("terminal", {}).get("released"),
                 "input_sha256": row["operation"]["input_sha256"],
                 "result_sha256": (digest(row["terminal"]["result"]) if row["status"] == "SUCCEEDED"
                                   and row.get("terminal", {}).get("released") is True else None),
                 "terminal_sha256": digest(row["terminal"]) if "terminal" in row else None}
                for row in workers
            ],
        }
        if continuation := state.get("dialogue_continuation"):
            diagnostic["dialogue_continuation"] = continuation
        recovery_used = [
            {"method": method, "operation_id": worker["operation"]["operation_id"]}
            for worker in workers for method in ("protected_resume", "released_resume") if worker.get(method)
        ]
        recovery_used.extend({"method": method} for method in (
            "projection_recovery", "visual_close_recovery", "dialogue_continuation_resume",
        ) if state.get(method))
        diagnostic["recovery_used"] = recovery_used
        diagnostic["text_readmissions"] = sorted(state.get("text_readmissions", {}))
        if reused:
            diagnostic["prefix_reuse"] = state["prefix_reuse"]
            diagnostic["elapsed_seconds"] += state["prefix_reuse"]["projection_seconds"]
        if recoveries := state.get("question_recoveries"):
            diagnostic["question_recoveries"] = [{
                "round": int(index) + 1,
                "category": row["category"],
                "code": row["code"],
                "terminal_sha256": digest(row["attempt"]["terminal"]),
            } for index, attempts in sorted(recoveries.items()) for row in attempts]
        if modules["dialogue"] and state.get("question_policy") in FLEXIBLE_VERSIONS:
            diagnostic["question_policy"] = state["question_policy"]
            diagnostic["question_admissions"] = []
            diagnostic["question_attempts"] = []
            attempts = state.get("question_recoveries", {})
            rounds = Counter()
            rejected = [(row["attempt"], row["code"]) for rows in attempts.values() for row in rows]
            live = [(row, row["status"]) for row in workers if row["operation"]["stage"] == "question"]
            for worker, code in (*rejected, *live):
                operation = worker["operation"]
                number = operation["round"] + 1
                rounds[number] += 1
                row = {"round": number, "attempt": rounds[number], "operation_id": operation["operation_id"]}
                assessment = worker.get("question_admission", {})
                if assessment:
                    diagnostic["question_admissions"].append({**row, **assessment})
                diagnostic["question_attempts"].append({
                    **row, **assessment, "code": code,
                    **({"origin": worker["question_origin"]} if "question_origin" in worker else {}),
                    "technical_veto": not assessment and code != "SUCCEEDED",
                    "reused": bool(reused) and operation["session_id"] != state["id"],
                    "elapsed_seconds": worker_elapsed(worker),
                })
            for key in ("question_attempts", "question_admissions"):
                diagnostic[key].sort(key=lambda row: (row["round"], row["attempt"]))
        recovery_used.extend({"method": "question_memory_retry", "round": int(index) + 1}
                             for index, attempts in state.get("question_recoveries", {}).items()
                             if int(index) < diagnostic["completed_rounds"]
                             and any(row["category"] == "computational" for row in attempts))
        if self.observer is not None and modules["dialogue"]:
            diagnostic["response_source"] = PROTOCOL
            observer_session = state["prefix_reuse"]["base_session_id"] if reused else state["id"]
            receipts = [private_read(self.answer_receipts / observer_session / f"Q{turn['round']}.json")
                        for turn in state["turns"] if turn["answer"] is not None]
            for receipt, turn in zip(receipts, state["turns"]):
                variant = "D1-O0-V0" if reused else f"D1-O{int(modules['osm'])}-V{int(modules['vlm'])}"
                self._verify_protected_answer(state, receipt, observer_session, variant, turn["answer"])
            if reused and any(row["session_id"] != observer_session or row["source"] != PROTOCOL
                              or row["request_sha256"] != digest(row["request"])
                              or row["request"]["question"] != {key: turn[key] for key in ("round", "question", "clarifications")}
                              or row["result"]["answer"] != turn["answer"]
                              for row, turn in zip(receipts, state["turns"], strict=True)):
                raise ValueError("Las observaciones de origen divergen del diálogo reutilizado")
            diagnostic["observer_receipt_sha256"] = [row["sha256"] for row in receipts]
            diagnostic["observer_answers"] = [{
                "round": row["request"]["question"]["round"],
                "request_sha256": row["request_sha256"],
                "source_receipt_sha256": row["result"]["receipt_sha256"],
                "cached": bool(reused) or row["result"]["cached"],
                "new_codex_inference": not reused and row["result"]["model"] is not None and not row["result"]["cached"],
                "source_elapsed_seconds": row["result"]["elapsed_seconds"],
                "exchange_seconds": 0.0 if reused else row.get("exchange_seconds"),
            } for row in receipts]
        if state["status"] in {"stopped", "cancelled"}:
            terminal = workers[-1].get("terminal", {}) if workers else {}
            coverage = terminal.get("telemetry", {}).get("panel_coverage")
            code = state["stop_code"]
            if (code in {"INCOMPLETE_PANEL", "DIALOGUE_NOT_STARTED_INSUFFICIENT_PANEL"}
                    and terminal.get("status") == "INCOMPLETE_PANEL"
                    and terminal["stage"] == "panel" and terminal["released"] is True and modules["dialogue"]
                    and coverage and checkpoints and coverage["technical_acquisition"] is False
                    and 0 <= coverage["available"] < coverage["minimum"] == 9):
                diagnostic["panel_coverage"] = coverage
                raise CampaignUnsuccessful("coverage_missing", code, diagnostic)
            raise CampaignUnsuccessful("failed", code, diagnostic)

        workers = completed_workers(workers)
        last_round = state["round"]
        partial = (state["stop_code"] == PARTIAL_STOP and modules["dialogue"]
                   and continuation is not None and continuation == partial_dialogue_receipt(state))
        expected = [(round_index, name) for round_index in range(last_round + 1)
                    for name in (("text", "retrieval", "panel", "question") if round_index < last_round
                                 else ("text", "retrieval"))]
        if partial:
            expected.append((last_round, "panel"))
        expected.extend((last_round, name) for name in ("osm", "vlm") if modules[name])
        observed = [(row["operation"]["round"], row["operation"]["stage"]) for row in workers]
        allowed_end = "MAX_ROUNDS" if modules["dialogue"] else "DIALOGUE_DISABLED"
        if (state["status"] != "completed"
                or (not partial and (state["stop_code"] != allowed_end
                                     or last_round != (MAX_ROUNDS if modules["dialogue"] else 0)))
                or observed != expected
                or any(row["status"] != "SUCCEEDED" or row["terminal"]["released"] is not True for row in workers)):
            raise CampaignUnsuccessful("failed", "INCOMPLETE_RUNTIME_RECEIPTS", diagnostic)

        projection = project_expanded_refinement(state, state["stop_code"], self.profile)
        handoff = projection["refinement_result"]
        stored = state["refinement"]
        reserve = handoff["reserve_top_n"]
        final = stored["final_order"]
        if (stored["modules"] != modules or stored["refinement_result"] != handoff
                or stored["provenance"]["ground_truth_used"] is not False
                or stored["visible_top10"] != final[:10]
                or [row["candidate_id"] for row in state["final_ranking"]["results"]] != final[:10]):
            raise CampaignUnsuccessful("failed", "DIVERGENT_REFINEMENT", diagnostic)

        optionals = {row["operation"]["stage"]: row for row in workers if row["operation"]["stage"] in {"osm", "vlm"}}
        # Conservar los puestos para la evaluación posterior sin copiar las
        # consultas ni repetir las galerías completas de E1 y E2.
        retrievals = [row for row in workers if row["operation"]["stage"] == "retrieval"]
        tops = {}
        for index, (checkpoint, worker) in enumerate(zip(checkpoints, retrievals, strict=True)):
            if checkpoint["round"] != index or checkpoint["ranking"] != worker["terminal"]["result"]:
                raise ValueError("El ranking intermedio no coincide con la recuperación liberada")
            tops[f"E{index}"] = [row["candidate_id"] for row in checkpoint["ranking"]["results"][:10]]
        stage_conditions = {name: refinement_condition(name, stored[name], row) for name, row in optionals.items()}
        diagnostic["stage_conditions"] = stage_conditions
        ranking_effects = {}
        prior = list(reserve)
        for name, condition in stage_conditions.items():
            stage = stored[name]
            current = list(stage["candidate_order"])
            if current != list(optionals[name]["terminal"]["result"]["candidate_order"]):
                raise ValueError("El orden del refinador difiere del terminal liberado")
            tops[name] = current[:10]
            if condition == "technical_failure":
                policy = state.get("dialogue_continuation_policy", self.continuity_policy)
                if policy != PARTIAL_POLICY or not stage["fallback"] or current != prior:
                    raise CampaignUnsuccessful("failed", "REFINEMENT_TECHNICAL_FAILURE", diagnostic)
                diagnostic.setdefault("refinement_technical_fallbacks", {})[name] = stage["fallback"]
            ranking_effects[name] = {
                "changed_positions": sum(a != b for a, b in zip(prior, current, strict=True)),
                "top1_changed": prior[0] != current[0],
                "top10_order_changed": prior[:10] != current[:10],
                "top10_membership_changed": set(prior[:10]) != set(current[:10]),
            }
            prior = current

        stages = []
        for name in ("qwen", "ct2l", *OPTIONAL):
            if not modules.get(name, name in ("qwen", "ct2l")):
                continue
            actual = ACTUAL[name]
            actual = (actual,) if isinstance(actual, str) else actual
            stage = {"name": name, "status": "partial" if name == "dialogue" and partial else "succeeded",
                     "elapsed_seconds": sum(value for (_, part), value in elapsed.items() if part in actual)}
            if name in optionals:
                stage.update(status="fallback" if stored[name]["fallback"] else "succeeded",
                             condition=stage_conditions[name], fallback=stored[name]["fallback"],
                             **ranking_effects[name])
            stages.append(stage)
        diagnostic["stage_top10"] = tops
        diagnostic["outcome"] = "valid_without_refinement" if final == reserve else "succeeded"
        if partial:
            diagnostic["outcome"] = PARTIAL_OUTCOME
        diagnostic["outcome_class"] = outcome_class(diagnostic["outcome"], stages, diagnostic)
        return {"stages": stages, "ct2l_e0": handoff["original_ct2l_ranking"]["results"],
                "ct2l_terminal": handoff["last_valid_ranking"]["results"], "reserve_order": reserve,
                "final_order": final, "runtime": diagnostic}
