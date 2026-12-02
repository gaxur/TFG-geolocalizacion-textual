"""Encaminamiento de sesiones existentes y selección reversible para las nuevas."""

from dataclasses import asdict
from threading import Event, RLock
from uuid import uuid4

from src.tfg_phase0.dialogue_text_blocks import digest
from .dialogue_interactive_routes import InteractiveSessions
from .dialogue_sessions import Conflict, public
from .dialogue_workers import StageStopped


class ExpansionSessions(InteractiveSessions):
    def __init__(self, *args, refinement_handoff=None, **kwargs):
        self.refinement_handoff = refinement_handoff
        super().__init__(*args, **kwargs)

    def start(self, session_id, description, mode, modules=None):
        if modules is None:
            modules = {"dialogue": False, "osm": False, "vlm": False}
        if self.refinement_handoff is None and (modules.get("osm") or modules.get("vlm")):
            raise Conflict("El refinamiento del catálogo ampliado no está configurado")
        return super().start(session_id, description, mode, modules)

    def finish_early(self, session):
        session["finish_requested"] = "USER_FINISHED"
        self.enqueue(session)

    def finish_ranking(self, session, event, code):
        if self.refinement_handoff is None:
            return super().finish_ranking(session, event, code)
        from src.tfg_phase0.refinement_pipeline import OptionalStage, RefinementModules, run_refinements

        modules = RefinementModules(**session["interactive_modules"])
        handoff = session.get("refinement_handoff")
        if handoff is None:
            handoff = self.refinement_handoff(session, code)
            session["refinement_handoff"] = handoff
        latest = session["rankings"][-1]

        def run_stage(name, payload):
            result = self.execute(session, event, name, payload)
            return OptionalStage(**{**result, "candidate_order": tuple(result["candidate_order"])})

        result = run_refinements(
            handoff, modules,
            osm=lambda source: run_stage("osm", {"handoff": source}),
            vlm=lambda source, osm: run_stage("vlm", {"handoff": source, "osm": asdict(osm) if osm else None}),
        )
        stored = {**result, "modules": asdict(modules),
                  "osm": asdict(result["osm"]) if modules.osm else None,
                  "vlm": asdict(result["vlm"]) if modules.vlm else None}
        for record in session["workers"]:
            timing = record.get("terminal", {}).get("telemetry", {}).get("stage_wall_seconds")
            if timing is not None:
                stored["latencies_seconds"][record["operation"]["stage"]] = timing
        rows = {row["candidate_id"]: row for row in latest["reserve"]}
        final = []
        for rank, cid in enumerate(result["visible_top10"], 1):
            row = {**rows[cid], "rank": rank, "ct2l_rank": rows[cid]["rank"]}
            if result["osm"]:
                row["osm_score"] = result["osm"].scores[cid]["osm_score"]
            if result["vlm"]:
                row["visual_score"] = result["vlm"].scores[cid]["visual_score"]
            final.append(row)
        final_ranking = self.build_final_ranking(latest, final)
        with self.lock:
            if event.is_set():
                raise StageStopped("CANCELLED")
            session["refinement"] = stored
            session["final_ranking"] = final_ranking
            self.transition(session, "completed", code)

    def retrieval_payload(self, session):
        return {**super().retrieval_payload(session), "catalog_identity": session["search_area"]["catalog_identity"]}

    def retry_resources(self, session_id):
        with self.lock:
            session = self.load(session_id)
            if session["stop_code"] != "STOPPED_MEMORY":
                return super().retry_resources(session_id)
            if (session["status"] != "stopped" or session_id in self.cancellations
                    or session["source"] != "supervised" or session["round"] != 0
                    or session.get("visual_close_recovery") or session.get("interactive_modules", {}).get("dialogue")
                    or len(session["rankings"]) != 1 or not session.get("refinement_handoff")
                    or not session["workers"] or not hasattr(self.workers, "lease")):
                raise Conflict("La sesión no tiene un E0 apto para recuperar el cierre visual")
            prior = session["workers"][-1]
            operation, terminal = prior["operation"], prior.get("terminal", {})
            if (operation["stage"] != "vlm" or prior["status"] != "STOPPED_MEMORY"
                    or terminal.get("status") != "STOPPED_MEMORY" or terminal.get("released") is not True
                    or any(terminal.get(key) != value for key, value in operation.items())):
                raise Conflict("La sesión no tiene un terminal visual recuperable")
            from src.tfg_phase0.expansion_profile import read
            from .dialogue_refinement import prepare_visual_recovery

            scope = {"session_id": session_id, "session_sha256": digest(session),
                     "previous_operation_id": operation["operation_id"], "maximum_launches": 1, "retries": 0}
            approval = self.root.parent / "visual-close-recovery" / f"{session_id}.json"
            try:
                if read(approval) != scope:
                    raise ValueError("Autorización de cierre visual divergente")
                successor = {**operation, "operation_id": str(uuid4())}
                receipt = prepare_visual_recovery(self.workers.root, self.workers.lease.root, operation, successor)
            except (ValueError, KeyError, TypeError, OSError) as error:
                raise Conflict("Falta acreditar la recuperación visual delegada") from error
            session["visual_close_recovery"] = {**scope, **receipt, "successor_operation_id": successor["operation_id"]}
            session["workers"].append({"operation": successor, "status": "queued"})
            session.pop("stop_detail", None)
            self.enqueue(session)
            return public(session)

    def replay_retrieval(self, session_id):
        """Recupera la proyección de un E0 ya comprometido por el supervisor."""
        with self.lock:
            session = self.load(session_id)
            modules = session.get("interactive_modules", {})
            if (session["status"] != "stopped" or session["stop_code"] != "WORKER_INTERRUPTED"
                    or session_id in self.cancellations or session["round"] != 0 or session["rankings"]
                    or not modules or modules["dialogue"] or len(session["queries"]) != 1):
                raise Conflict("La sesión no tiene una proyección E0 recuperable")
            record = session["workers"][-1]
            operation, terminal = record["operation"], record.get("terminal", {})
            if (operation["stage"] != "retrieval" or record["status"] != "SUCCEEDED"
                    or terminal.get("released") is not True
                    or not terminal.get("telemetry", {}).get("supervisor_terminal", {}).get("release", {}).get("policy_compliant")):
                raise Conflict("La recuperación no acredita un terminal con recursos liberados")
            ranking = self.workers.validate(operation, terminal)
            self.validate_ranking(ranking, session)
            session["rankings"].append(self.ranking_checkpoint(session, session["queries"][0], ranking))
            session["projection_recovery"] = {"operation_id": operation["operation_id"],
                                              "previous_stop_detail": session.pop("stop_detail", None)}
            if self.refinement_handoff is None:
                self.finish_ranking(session, Event(), "DIALOGUE_DISABLED")
            else:
                self.enqueue(session)
            return public(session)


class DialogueCatalogs:
    def __init__(self, history, expanded, selector):
        self.history, self.expanded, self.selector = history, expanded, selector
        self.workers = history.workers
        self.lock = RLock()

    @property
    def active(self):
        try:
            name = self.selector.read_text(encoding="ascii").strip()
        except FileNotFoundError:
            name = "D004"
        if name == "D004":
            return self.history
        if name == self.expanded.area["catalog_identity"]["gallery_id"]:
            return self.expanded
        raise ValueError("Selector de catálogo desconocido")

    def store(self, session_id):
        for store in (self.history, self.expanded):
            try:
                store.load(session_id)
            except FileNotFoundError:
                continue
            return store
        raise FileNotFoundError(session_id)

    def start(self, session_id, description, mode, modules=None):
        with self.lock:
            try:
                store = self.store(session_id)
            except FileNotFoundError:
                store = self.active
            if store is self.expanded:
                return store.start(session_id, description, mode, modules)
            if modules is not None:
                raise Conflict("El perfil interactivo ampliado está en pausa")
            return store.start(session_id, description, mode)

    def load(self, session_id):
        return self.store(session_id).load(session_id)

    def view(self, session_id):
        return self.store(session_id).view(session_id)

    def answer(self, session_id, index, answer):
        return self.store(session_id).answer(session_id, index, answer)

    def stop(self, session_id, early):
        return self.store(session_id).stop(session_id, early)

    def retry_resources(self, session_id):
        store = self.store(session_id)
        if store is not self.expanded:
            raise Conflict("La sesión no pertenece al perfil interactivo ampliado")
        return store.retry_resources(session_id)

    def replay_retrieval(self, session_id):
        store = self.store(session_id)
        if store is not self.expanded:
            raise Conflict("La sesión no pertenece al perfil interactivo ampliado")
        return store.replay_retrieval(session_id)

    def prepare_qwen_e0(self, session_id, operation_id):
        if self.store(session_id) is not self.history:
            raise Conflict("El perfil interactivo conserva una única ejecución por operación")
        return self.history.prepare_qwen_e0(session_id, operation_id)

    def reconcile_qwen_e0(self, session_id, operation_id):
        if self.store(session_id) is not self.history:
            raise Conflict("Este expediente no admite la reconciliación histórica")
        return self.history.reconcile_qwen_e0(session_id, operation_id)

    def resume_pending(self):
        self.history.resume_pending()
        self.expanded.resume_pending()

    def close(self):
        try:
            self.expanded.close()
        finally:
            self.history.close()
