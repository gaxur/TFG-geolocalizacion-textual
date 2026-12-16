"""Reanudación explícita de una admisión aplazada. Router sin montar."""

from threading import Event
from uuid import UUID

from fastapi import APIRouter, Request
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from .dialogue_interactive import InteractiveDeferred
from .dialogue_sessions import TEXT_ADMISSION_STOPS, Conflict, DialogueSessions, public
from .dialogue_workers import PANEL_SIZE, StageStopped
from .errors import ApiError
from .routes.dialogue import Start, invoke
from src.tfg_phase0.spatial_top10 import (
    DEFAULT_MAXIMUM_GAP_M, DEFAULT_MINIMUM_CANDIDATES, spatial_top10_summary, validate_group_limits,
)


class InteractiveModules(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dialogue: StrictBool = True
    osm: StrictBool = False
    vlm: StrictBool = False


class InteractiveStart(Start):
    modules: InteractiveModules = Field(default_factory=InteractiveModules)


class InteractiveSessions(DialogueSessions):
    def __init__(self, root, workers, area, *, experimental_root, consensus_geometry=None,
                 consensus_radius_m=None, consensus_minimum_candidates=DEFAULT_MINIMUM_CANDIDATES,
                 consensus_maximum_gap_m=DEFAULT_MAXIMUM_GAP_M, **configuration):
        resolved, experimental = root.resolve(), experimental_root.resolve()
        if (resolved == experimental or resolved in experimental.parents or experimental in resolved.parents):
            raise ValueError("El perfil interactivo requiere un directorio de sesiones independiente")
        if (consensus_geometry is None) != (consensus_radius_m is None):
            raise ValueError("El resumen espacial requiere geometrías y un radio explícito")
        self.consensus_geometry = consensus_geometry
        self.consensus_radius_m = consensus_radius_m
        validate_group_limits(consensus_minimum_candidates, consensus_maximum_gap_m)
        self.consensus_minimum_candidates = consensus_minimum_candidates
        self.consensus_maximum_gap_m = consensus_maximum_gap_m
        super().__init__(root, workers, area, **configuration)

    def start(self, session_id, description, mode, modules=None):
        policy = InteractiveModules.model_validate(modules if modules is not None else {}).model_dump()
        return self._start(session_id, description, mode, interactive_modules=policy)

    def ranking_checkpoint(self, session, query, ranking):
        entry = super().ranking_checkpoint(session, query, ranking)
        cells = (self.consensus_geometry or {}).get(ranking["gallery_id"], {})
        identity = session["search_area"].get("catalog_identity")
        if identity is not None:
            ranked_ids = [row["candidate_id"] for row in ranking["results"]]
            if (identity["gallery_id"] != ranking["gallery_id"] or not ranking.get("exhaustive")
                    or len(ranked_ids) != len(cells) or set(ranked_ids) != cells.keys()):
                raise ValueError("El ranking no corresponde al catálogo fijado al abrir la sesión")
            entry["catalog_identity"] = identity
        return entry

    def spatial_consensus(self, ranking):
        cells = (self.consensus_geometry or {}).get(ranking["gallery_id"])
        rows = ranking["results"]
        if cells and len(rows) == PANEL_SIZE and all(row["candidate_id"] in cells for row in rows):
            return spatial_top10_summary(
                rows, radius_m=self.consensus_radius_m, cell_geometries=cells,
                minimum_candidates=self.consensus_minimum_candidates, maximum_gap_m=self.consensus_maximum_gap_m,
                include_diagonal=False,
            )
        return None

    def build_final_ranking(self, latest, rows):
        ranking = {"round": latest["round"], "gallery_id": latest["ranking"]["gallery_id"],
                   "results": rows, "text": latest["query"]["text"], "final": True}
        if (summary := self.spatial_consensus(ranking)) is not None:
            ranking["spatial_consensus"] = summary
        return ranking

    def view(self, session_id):
        view = super().view(session_id)
        final = view.get("final_ranking")
        if final and "minimum_candidates" not in final.get("spatial_consensus", {}).get("summary", {}):
            # Los snapshots previos se conservan. Se proyecta su ranking final
            # bajo la política actual al abrirlos desde la API.
            if (summary := self.spatial_consensus(final)) is not None:
                view["final_ranking"] = {**final, "spatial_consensus": summary}
        return view

    def finish_early(self, session):
        self.finish_ranking(session, Event(), "USER_FINISHED")

    def finish_ranking(self, session, event, code):
        latest = session["rankings"][-1]
        final = self.build_final_ranking(latest, latest["ranking"]["results"][:PANEL_SIZE])
        with self.lock:
            if event.is_set():
                raise StageStopped("CANCELLED")
            session["final_ranking"] = final
            self.transition(session, "completed", code)

    def retry_resources(self, session_id):
        with self.lock:
            session = self.load(session_id)
            code = InteractiveDeferred.stop_code
            if session["status"] != "stopped" or session_id in self.cancellations or not session["workers"]:
                raise Conflict("La sesión no tiene una admisión de recursos pendiente.")
            record = session["workers"][-1]
            if record["operation"]["stage"] == "text" and session["stop_code"] in TEXT_ADMISSION_STOPS:
                self.readmit_contextual_text(session)
                return public(session)
            terminal = record.get("terminal", {})
            deferred = (session["stop_code"] == code and record["status"] == terminal.get("status") == code
                        and terminal.get("released") is True and not terminal.get("telemetry"))
            resumable_refinement = (
                record["operation"]["stage"] in {"osm", "vlm"}
                and session["stop_code"] in {"WORKER_INTERRUPTED", "RELEASE_UNVERIFIED"}
            )
            if not (deferred or resumable_refinement):
                raise Conflict("La sesión no acredita un aplazamiento anterior al lanzamiento.")
            if terminal and terminal.get("status") != "SUCCEEDED":
                session.setdefault("resource_deferrals", []).append(record.pop("terminal"))
            record["status"] = "queued"
            session.pop("stop_detail", None)
            self.enqueue(session)
            return public(session)


def interactive_recovery_router(sessions: InteractiveSessions | None = None):
    router = APIRouter(prefix="/api/v1/dialogue")

    @router.post("/interactive/sessions", status_code=202)
    def start(request: Request, body: InteractiveStart):
        store = sessions if sessions is not None else request.app.state.dialogue
        return invoke(store.start, str(body.id), body.description, body.mode, body.modules.model_dump())

    @router.post("/sessions/{session_id}/retry-resources", status_code=202)
    def retry_resources(request: Request, session_id: UUID):
        store = sessions if sessions is not None else request.app.state.dialogue
        return invoke(store.retry_resources, str(session_id))

    @router.post("/interactive/sessions/{session_id}/replay-retrieval")
    def replay_retrieval(request: Request, session_id: UUID):
        store = sessions if sessions is not None else request.app.state.dialogue
        if not hasattr(store, "replay_retrieval"):
            raise ApiError(409, "SESSION_CONFLICT", "La recuperación no está disponible en este perfil")
        return invoke(store.replay_retrieval, str(session_id))

    return router
