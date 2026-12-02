"""Fase 5. Adaptación del almacén ordinario de sesiones al ejecutor factorial."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from time import monotonic, sleep
from uuid import NAMESPACE_URL, uuid5

from src.tfg_phase0.factorial_observer import ObserverFailure, PROTOCOL, private_read, private_write
from src.tfg_phase0.factorial_execution import CampaignPaused, CampaignUnsuccessful, digest, read
from src.tfg_phase0.mapillary_visual_pilot import reject_ground_truth

from .dialogue_handoff import project_expanded_refinement
from .dialogue_interactive_routes import InteractiveStart
from .dialogue_sessions import ACTIVE, WAITING, directed_review_enabled
from .dialogue_workers import MAX_ROUNDS
from .routes.dialogue import Answer

OPTIONAL = ("dialogue", "osm", "vlm")
ACTUAL = {"qwen": "text", "ct2l": "retrieval", "dialogue": ("panel", "question"), "osm": "osm", "vlm": "vlm"}


def session_id_for(campaign_sha, job):
    return str(uuid5(NAMESPACE_URL, digest({
        "campaign_sha256": campaign_sha, "location_id": job["location_id"], "variant": job["variant"],
    })))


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


def acquisition_failed(report):
    return any(row.get("availability_reason") == "acquisition_error" and not row.get("available")
               for row in report.get("candidates", ()))


def refinement_condition(name, stage, worker):
    fallback = stage["fallback"]
    if name == "osm":
        failed = (fallback == "extraction_worker_failed"
                  or worker["terminal"]["telemetry"].get("status", "SUCCEEDED") != "SUCCEEDED")
        return "technical_failure" if failed else "no_effect" if fallback else "applied"
    telemetry = worker["terminal"]["telemetry"]
    evidence = stage["evidence"]
    if (any(row["status"] != "SUCCEEDED" for row in telemetry["visual_workers"])
            or any(row["status"] not in {"SUCCEEDED", "SKIPPED_GEOMETRY"} for row in evidence["quality"].values())
            or any(evidence["physical_results"][task["task_id"]]["status"] != "valid"
                   for task in evidence["plan"]["physical"]["tasks"] if not task["policy_unverifiable"])
            or (fallback == "no_quality_admitted_view" and acquisition_failed(evidence["photography"]))):
        return "technical_failure"
    return {"no_quality_admitted_view": "coverage_missing"}.get(
        fallback, "no_effect" if fallback else "applied",
    )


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
                 observer_binding=None, window=None, interval=1.0, wait=sleep):
        self.store = store
        self.profile = profile
        self.campaign_sha = campaign_sha
        if (observer is None) == (responses is None) or (observer is not None and answer_receipts is None):
            raise ValueError("Configura un observador o un directorio histórico de respuestas")
        self.responses = responses
        self.observer = observer
        if observer_binding is not None and observer is None:
            raise ValueError("La vinculación PGX requiere un observador de sesión")
        self.observer_binding = observer_binding
        self.answer_receipts = answer_receipts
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
        sid = session_id_for(self.campaign_sha, job)
        request = InteractiveStart(
            id=sid, description=description, mode="witness", modules={key: job["modules"][key] for key in OPTIONAL},
        )
        modules = request.modules.model_dump()
        if sha256(description.encode()).hexdigest() != job["description_sha256"]:
            raise ValueError("Descripción divergente del manifiesto")
        try:
            self.store.load(sid)
        except FileNotFoundError:
            if existing_only:
                raise CampaignUnsuccessful("failed", "INTERRUPTED_BEFORE_SESSION", {"session_id": sid})
            self.store.start(sid, request.description, request.mode, modules)
        cancelled_by_window = False
        while True:
            state = self.store.load(sid)
            self._check_session(state, sid, request.description, modules)
            status = state["status"]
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
                if self.window is not None and not self.window.admits_stage():
                    self._window_pause(sid, "observer")
                if self.observer is None:
                    self._answer(state)
                else:
                    self._observe(job, state)
                continue
            if status in WAITING:
                if self.window is not None and not self.window.admits_stage():
                    self._window_pause(sid, state["pending"]["stage"])
                with self.store.lock:
                    current = self.store.load(sid)
                    if current["status"] != status or self.store.resume_waiting(current):
                        continue
                raise CampaignPaused({"session_id": sid, "status": status, "stage": state["pending"]["stage"]})
            if cancelled_by_window:
                raise CampaignUnsuccessful("failed", "NIGHT_WINDOW_EXPIRED_IN_STAGE", {
                    "session_id": sid, "elapsed_seconds": sum(durations(state).values()),
                    "round": state["round"], "runtime_stop_code": state["stop_code"],
                    "last_stage": state["workers"][-1]["operation"]["stage"] if state["workers"] else None,
                })
            return self._result(state, modules)

    def _window_pause(self, sid, stage):
        raise CampaignPaused({"session_id": sid, "status": "awaiting_execution_window", "stage": stage,
                              "stop_at": self.window.stop_at.isoformat()})

    def _check_session(self, state, sid, description, modules):
        if (state["id"] != sid or state["description"] != description
                or state["mode"] != "witness" or state["interactive_modules"] != modules
                or state["source"] != self.store.workers.source
                or state["search_area"]["catalog_identity"] != self.profile.area["catalog_identity"]
                or state["reserve_size"] != 50 or state.get("automatic_abstention", False) is not False
                or directed_review_enabled(state)
                or (state["visual_profile"], state["visual_minimum"]) != ("B_adaptive", 9)):
            raise ValueError("Sesión ordinaria divergente del manifiesto factorial")

    def _answer(self, state):
        sid = state["id"]
        turn = state["turns"][-1]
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
                or submitted["round"] != state["round"] + 1 or submitted["source"] != source):
            raise ValueError("Respuesta fuera de la pregunta sellada o del protocolo de observación humana")
        validated = Answer(round=submitted["round"], answer=submitted["answer"])
        self.store.answer(sid, validated.round, validated.answer)

    def _observe(self, job, state):
        sid = state["id"]
        turn = state["turns"][-1]
        question = {key: turn[key] for key in ("round", "question", "clarifications")}
        request = {
            "query_id": job["location_id"], "description": state["description"], "question": question,
            "prior_turns": [
                {key: previous[key] for key in ("round", "question", "clarifications", "answer")}
                for previous in state["turns"][:-1]
            ],
        }
        reject_ground_truth(request)
        path = self.answer_receipts / sid / f"Q{turn['round']}.json"
        identity = {"source": PROTOCOL, "session_id": sid,
                    "variant": job["variant"], "request": request, "request_sha256": digest(request)}
        message = request
        if self.observer_binding is not None:
            try:
                message = self.observer_binding(state, request)
            except FileNotFoundError as error:
                raise CampaignPaused({"session_id": sid, "status": "awaiting_observer_grant",
                                      "round": turn["round"], "question_sha256": digest(question)}) from error
            identity["pgx_envelope_sha256"] = digest(message)
        if path.exists():
            receipt = private_read(path)
            if any(receipt[key] != value for key, value in identity.items()):
                raise ValueError("Recibo de observación de otra ronda o variante")
        else:
            started = monotonic()
            try:
                result = self.observer.respond(message)
            except ObserverFailure as error:
                code = str(error)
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
            }
            raise CampaignUnsuccessful("failed", result["error"], diagnostic)
        validated = Answer(round=turn["round"], answer=result["answer"])
        reject_ground_truth(validated.model_dump())
        if self.window is not None and not self.window.admits_stage():
            self._window_pause(sid, "observer_submit")
        self.store.answer(sid, validated.round, validated.answer)

    def _result(self, state, modules):
        elapsed = durations(state)
        workers = state["workers"]
        checkpoints = state["rankings"]
        diagnostic = {
            "session_id": state["id"], "session_sha256": digest(state),
            "elapsed_seconds": sum(elapsed.values()), "stop_code": state["stop_code"],
            "execution_window_wait_seconds": sum(value for (_, status), value in elapsed.items()
                                                 if status == "awaiting_execution_window"),
            "last_ct2l_round": checkpoints[-1]["round"] if checkpoints else None,
            "diagnostic_ct2l_top10": [row["candidate_id"] for row in checkpoints[-1]["reserve"][:10]] if checkpoints else [],
            "workers": [
                {"operation_id": row["operation"]["operation_id"], "round": row["operation"]["round"],
                 "stage": row["operation"]["stage"], "status": row["status"],
                 "elapsed_seconds": elapsed.get((row["operation"]["round"], row["operation"]["stage"])),
                 "released": row.get("terminal", {}).get("released"),
                 "input_sha256": row["operation"]["input_sha256"],
                 "result_sha256": (digest(row["terminal"]["result"]) if row["status"] == "SUCCEEDED"
                                   and row.get("terminal", {}).get("released") is True else None),
                 "terminal_sha256": digest(row["terminal"]) if "terminal" in row else None}
                for row in workers
            ],
        }
        if self.observer is not None and modules["dialogue"]:
            diagnostic["response_source"] = PROTOCOL
            receipts = [private_read(self.answer_receipts / state["id"] / f"Q{turn['round']}.json")
                        for turn in state["turns"] if turn["answer"] is not None]
            diagnostic["observer_receipt_sha256"] = [row["sha256"] for row in receipts]
            diagnostic["observer_answers"] = [{
                "round": row["request"]["question"]["round"],
                "request_sha256": row["request_sha256"],
                "source_receipt_sha256": row["result"]["receipt_sha256"],
                "cached": row["result"]["cached"],
                "new_codex_inference": row["result"]["model"] is not None and not row["result"]["cached"],
                "source_elapsed_seconds": row["result"]["elapsed_seconds"],
                "exchange_seconds": row.get("exchange_seconds"),
            } for row in receipts]
        if state["status"] in {"stopped", "cancelled"}:
            terminal = workers[-1].get("terminal", {}) if workers else {}
            coverage = terminal.get("telemetry", {}).get("panel_coverage")
            code = state["stop_code"]
            if (code == terminal.get("status") == "INCOMPLETE_PANEL"
                    and terminal["stage"] == "panel" and terminal["released"] is True and modules["dialogue"]
                    and coverage and checkpoints and coverage["technical_acquisition"] is False
                    and 0 <= coverage["available"] < coverage["minimum"] == 9):
                diagnostic["panel_coverage"] = coverage
                raise CampaignUnsuccessful("coverage_missing", code, diagnostic)
            raise CampaignUnsuccessful("failed", code, diagnostic)

        last_round = state["round"]
        expected = [(round_index, name) for round_index in range(last_round + 1)
                    for name in (("text", "retrieval", "panel", "question") if round_index < last_round
                                 else ("text", "retrieval"))]
        expected.extend((last_round, name) for name in ("osm", "vlm") if modules[name])
        observed = [(row["operation"]["round"], row["operation"]["stage"]) for row in workers]
        allowed_end = "MAX_ROUNDS" if modules["dialogue"] else "DIALOGUE_DISABLED"
        if (state["status"] != "completed" or state["stop_code"] != allowed_end
                or last_round != (MAX_ROUNDS if modules["dialogue"] else 0)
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
        stage_conditions = {name: refinement_condition(name, stored[name], row) for name, row in optionals.items()}
        diagnostic["stage_conditions"] = stage_conditions
        if "technical_failure" in stage_conditions.values():
            raise CampaignUnsuccessful("failed", "REFINEMENT_TECHNICAL_FAILURE", diagnostic)

        stages = []
        for name in ("qwen", "ct2l", *OPTIONAL):
            if not modules.get(name, name in ("qwen", "ct2l")):
                continue
            actual = ACTUAL[name]
            actual = (actual,) if isinstance(actual, str) else actual
            stage = {"name": name, "status": "succeeded",
                     "elapsed_seconds": sum(value for (_, part), value in elapsed.items() if part in actual)}
            if name in optionals:
                stage.update(status="fallback" if stored[name]["fallback"] else "succeeded",
                             condition=stage_conditions[name], fallback=stored[name]["fallback"])
            stages.append(stage)
        diagnostic["outcome"] = "valid_without_refinement" if final == reserve else "succeeded"
        return {"stages": stages, "ct2l_e0": handoff["original_ct2l_ranking"]["results"],
                "ct2l_terminal": handoff["last_valid_ranking"]["results"], "reserve_order": reserve,
                "final_order": final, "runtime": diagnostic}
