"""API pública de DialogueVPR y reproducción duradera de transiciones SSE."""
import asyncio
import json
from hashlib import sha256
from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Header, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, field_validator
from typing import Literal

from ..dialogue_sessions import Conflict, TERMINAL
from ..dialogue_workers import MAX_ROUNDS, PANEL_SIZE, PROFILE
from ..errors import ApiError, ApiServiceUnavailable

router = APIRouter(prefix="/api/v1/dialogue")


class LiteralBody(BaseModel):
    @field_validator("description", "answer", check_fields=False)
    @classmethod
    def nonempty(cls, value: str) -> str:
        if not value.strip() or "\x00" in value:
            raise ValueError("Introduce una descripción o respuesta.")
        return value


class Start(LiteralBody):
    id: UUID
    description: str = Field(min_length=1, max_length=2400)
    mode: Literal["normal", "witness"] = "normal"


class Answer(LiteralBody):
    round: int = Field(ge=1, le=3, strict=True)
    answer: str = Field(min_length=1, max_length=2400)


class PrepareQwenE0(BaseModel):
    previous_operation_id: UUID


def service(request: Request):
    value = getattr(request.app.state, "dialogue", None)
    if value is None:
        raise ApiServiceUnavailable("DIALOGUE_UNAVAILABLE", "El diálogo no está habilitado en este perfil.")
    return value


def invoke(action, *args):
    try:
        return action(*args)
    except FileNotFoundError as error:
        raise ApiError(404, "SESSION_NOT_FOUND", "No se encontró la sesión.") from error
    except Conflict as error:
        raise ApiError(409, "SESSION_CONFLICT", str(error)) from error


@router.get("/settings")
def settings(request: Request):
    workers = getattr(request.app.state, "dialogue", None)
    active = getattr(workers, "active", None)
    if active is not None:
        is_expanded = active is workers.expanded
        profile = ({**PROFILE, "panel": active.visual_profile, "panel_minimum": active.visual_minimum}
                   if is_expanded else PROFILE)
        if is_expanded:
            profile["retrieval"] = getattr(active.workers, "retrieval_profile",
                                           "CrossText2Loc/CUDA/FP32/direct_mmap_text")
            profile["dq_pilot_profile"] = getattr(active.workers, "question_profile", "cpu")
            if policy := getattr(active.workers, "question_recovery_policy", None):
                profile["dq_recovery_policy"] = policy
                from src.tfg_phase0.dialogue_continuity import PARTIAL_POLICY
                from src.tfg_phase0.dq_recovery_policy import FLEXIBLE_VERSIONS

                if policy in FLEXIBLE_VERSIONS:
                    profile["dialogue_continuation_policy"] = PARTIAL_POLICY
            if profile["dq_pilot_profile"] == "gb10_ats_sequential":
                profile["visual"] = "DQ-Pilot/Qwen2.5-VL-7B/CUDA/ATS/BF16/SDPA/sequential_vision"
            profile["qwen_text_profile"] = getattr(active.workers, "text_profile", "cpu")
            if prompt_version := getattr(active.workers, "qwen_units_prompt_version", None):
                from src.tfg_phase0.dialogue_text_blocks import GROUNDED_UNITS_PROMPT_VERSION, SEGMENTED_UNITS_PROMPT_VERSION

                if prompt_version in {SEGMENTED_UNITS_PROMPT_VERSION, GROUNDED_UNITS_PROMPT_VERSION}:
                    profile["qwen_units_prompt_version"] = prompt_version
            if profile["qwen_text_profile"] in {"gb10_ats", "gb10_ats_contextual"}:
                profile["text"] = "Qwen3-8B/CUDA/ATS/BF16/SDPA/en_cartographic"
                prefill_tokens = getattr(active.workers, "text_prefill_mlp_tokens", None)
                if prefill_tokens and not getattr(active.workers, "protected_dispatch", False):
                    profile["qwen_text_prefill_mlp_tokens"] = prefill_tokens
            ports = getattr(active.workers, "ports", {})
            refinement = getattr(ports.get("vlm"), "__self__", None)
            visual = getattr(refinement, "inference", None)
            if getattr(active.workers, "protected_dispatch", False):
                from ..dialogue_pgx import PGXWorkerPort

                stages = {stage for stage, worker in ports.items() if isinstance(worker, PGXWorkerPort)}
                dispatch = getattr(active.workers, "protected_refinement_dispatch", None)
                native = getattr(dispatch, "__self__", None)
                if isinstance(native, PGXWorkerPort):
                    osm = getattr(getattr(ports.get("osm"), "__self__", None), "inference", None)
                    conditioned = getattr(osm, "conditioned_f53", None)
                    extractor_runtime = (getattr(osm, "f53_selector_runtime", None) if conditioned
                                         else getattr(osm, "f53_independent_runtime", None))
                    if ("f53-extraction" in native.refinement_profiles
                            and getattr(osm, "f53_profile", None) == "gb10_ats_static"
                            and type(conditioned) is bool and extractor_runtime):
                        stages.add("osm")
                    if ("vlm-batch" in native.refinement_profiles and getattr(refinement, "cuda_visual_batch", None)
                            and getattr(visual, "visual_independent_runtime", None)):
                        stages.add("vlm")
                profile["atlas_dispatch_stages"] = sorted(stages)
            visual_profile = getattr(visual, "visual_profile", None)
            if visual_profile is not None:
                profile["vlm_profile"] = visual_profile
                profile["vlm_max_views"] = refinement.max_visual_views
                if prefill_tokens := getattr(visual, "visual_prefill_mlp_tokens", None):
                    profile["vlm_prefill_mlp_tokens"] = prefill_tokens
        return {"available": True, "source": active.workers.source, "profile": profile,
                "search_area": active.area,
                "interactive_available": is_expanded,
                **({"dialogue_available": active.dialogue_available} if is_expanded else {}),
                "refinement_available": is_expanded and active.refinement_handoff is not None}
    return {
        "available": workers is not None, "source": workers.workers.source if workers else None,
        "profile": PROFILE, "search_area": request.app.state.search_area,
        **({"interactive_available": True, "dialogue_available": getattr(workers, "dialogue_available", True),
            "refinement_available": getattr(workers, "refinement_handoff", None) is not None}
           if getattr(request.app.state, "interactive_available", False) else {}),
    }


@router.post("/sessions", status_code=202)
def start(request: Request, body: Start):
    return invoke(service(request).start, str(body.id), body.description, body.mode)


@router.get("/sessions/{session_id}")
def get(request: Request, session_id: UUID):
    return invoke(service(request).view, str(session_id))


@router.post("/sessions/{session_id}/qwen-e0/prepare", status_code=202)
def prepare_qwen_e0(request: Request, session_id: UUID, body: PrepareQwenE0):
    return invoke(service(request).prepare_qwen_e0, str(session_id), str(body.previous_operation_id))


@router.post("/sessions/{session_id}/qwen-e0/reconcile", status_code=202)
def reconcile_qwen_e0(request: Request, session_id: UUID, body: PrepareQwenE0):
    return invoke(service(request).reconcile_qwen_e0, str(session_id), str(body.previous_operation_id))


@router.post("/sessions/{session_id}/answers", status_code=202)
def answer(request: Request, session_id: UUID, body: Answer):
    return invoke(service(request).answer, str(session_id), body.round, body.answer)


@router.post("/sessions/{session_id}/cancel")
def cancel(request: Request, session_id: UUID):
    return invoke(service(request).stop, str(session_id), False)


@router.post("/sessions/{session_id}/finish")
def finish(request: Request, session_id: UUID):
    return invoke(service(request).stop, str(session_id), True)


@router.get("/sessions/{session_id}/evidence/{round_index}/{rank}")
def evidence(request: Request, session_id: UUID, round_index: int, rank: int):
    store = service(request)
    session = invoke(store.load, str(session_id))
    unavailable = ApiError(404, "EVIDENCE_NOT_FOUND", "La fotografía no está disponible.")
    if (session["mode"] != "normal" or session["source"] != "supervised"
            or not 0 <= round_index < MAX_ROUNDS or not 1 <= rank <= PANEL_SIZE):
        raise unavailable
    panel = next((row for row in session["panels"] if row["round"] == round_index), None)
    if not panel:
        raise unavailable
    image = next((row for row in panel["images"]
                  if row["rank"] == rank and row["source"] == "mapillary"), None)
    if not image or image["logical_path"] != f"I{rank}.jpg":
        raise unavailable
    try:
        path = Path(panel["media_directory"]) / f"I{rank}.jpg"
        if path.is_symlink():
            raise unavailable
        content = path.read_bytes()
    except OSError as error:
        raise unavailable from error
    if sha256(content).hexdigest() != image["sha256"]:
        raise unavailable
    return Response(content, media_type="image/jpeg", headers={
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })


@router.get("/sessions/{session_id}/events")
async def events(request: Request, session_id: UUID, after: int = 0,
                 last_event_id: str | None = Header(default=None)):
    store = service(request)
    initial = invoke(store.load, str(session_id))
    try:
        cursor = max(0, int(last_event_id) if last_event_id else after)
    except ValueError:
        cursor = 0
    cursor = min(cursor, len(initial["events"]))

    async def stream():
        nonlocal cursor
        idle = 0
        while not await request.is_disconnected():
            session = await asyncio.to_thread(store.load, str(session_id))
            for event in session["events"][cursor:]:
                cursor = event["id"]
                yield f"id: {cursor}\nevent: transition\ndata: {json.dumps(event)}\n\n"
                idle = 0
            if session["status"] in TERMINAL:
                return
            if idle % 40 == 0:
                yield ": keepalive\n\n"
            idle += 1
            await asyncio.sleep(0.25)

    return StreamingResponse(stream(), media_type="text/event-stream", headers={
        "Cache-Control": "no-store", "X-Accel-Buffering": "no",
    })

