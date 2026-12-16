"""Factory FastAPI del MVP.1."""

from __future__ import annotations

import json
import os
from pathlib import Path
import uuid
from typing import Callable

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .errors import ApiServiceUnavailable, install_error_handlers
from .lifespan import build_lifespan, default_retriever_factory, default_transformer_factory
from .routes.health import capabilities as retrieval_capabilities
from .routes.health import live, ready as retrieval_ready
from .routes.dialogue_application import router as dialogue_router
from .routes.progress import router as progress_router
from .routes.retrieval import router as retrieval_router
from .routes.freetext import router as freetext_router, supervisor_router
from .progress import ProgressHub
from .dialogue_application_sessions import DialogueSessionService, sha256_file
from .application_settings import Settings
from .dialogue_freetext_executor import FreeTextRuntimeExecutor
from .dialogue_executor import SequentialDialogueExecutor
from .freetext_operational import OperationalFreeTextSessionService
from .freetext_application import ApplicationFreeTextSessionService
from .model_gate import ModelGate


def create_app(*, settings: Settings | None = None, retriever_factory: Callable | None = None, transformer_factory: Callable | None = None, visual_factory: Callable | None = None, dialogue_executor=None, freetext_service=None, freetext_operational_service=None, freetext_application_service=None, dq_iterative_service=None, operational_retriever_factory: Callable | None = None, operational_transformer_factory: Callable | None = None, freetext_question_policy_factory: Callable | None = None, freetext_final_ranking_postprocessor_factory: Callable | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    inbox = os.environ.get('ATLAS_DQ_SUPERVISED_INBOX')
    if inbox and (not settings.dq_iterative_enabled or settings.dialogue_enabled
                  or settings.freetext_operational_enabled or settings.freetext_application_enabled):
        raise ValueError('el buzón supervisado requiere el modo iterativo sin ejecutores GPU antiguos')
    if settings.freetext_operational_enabled and settings.freetext_application_enabled:
        raise ValueError("FreeText application y operacional científico son mutuamente exclusivos")
    if freetext_operational_service is not None and freetext_application_service is not None:
        raise ValueError("los servicios FreeText application y operacional científico son mutuamente exclusivos")
    factory = retriever_factory or default_retriever_factory
    qwen_factory = transformer_factory or default_transformer_factory
    from .lifespan import default_visual_factory
    lifespan_kwargs = {}
    if operational_retriever_factory is not None: lifespan_kwargs["operational_retriever_factory"] = operational_retriever_factory
    if operational_transformer_factory is not None: lifespan_kwargs["operational_transformer_factory"] = operational_transformer_factory
    app = FastAPI(title="Geolocalización textual", version="3.0-experimental", lifespan=build_lifespan(settings, factory, qwen_factory, visual_factory or default_visual_factory, **lifespan_kwargs))
    model_gate = ModelGate()
    app.state.model_gate = model_gate
    app.state.inference_gate = model_gate
    app.state.dialogue_gate = model_gate
    app.state.progress_hub = ProgressHub()
    app.state.reject_when_busy = settings.reject_when_busy
    app.state.search_area = {"region_id": "madrid_pilot", "crs": "EPSG:4326", "bbox": settings.region_bbox()}
    if dialogue_executor is None and settings.dialogue_enabled:
        required = ("ATLAS_QWEN_MODEL_PATH", "ATLAS_DIALOGUE_F3_BUNDLE", "ATLAS_OLLAMA_PS_URL")
        missing = [name for name in required if not os.environ.get(name)]
        if missing:
            raise ValueError(f"DialogueVPR requiere: {', '.join(missing)}")
        dialogue_executor = SequentialDialogueExecutor(qwen_model=Path(os.environ["ATLAS_QWEN_MODEL_PATH"]), runtime_config=settings.runtime_config, region_config=settings.region_config, f3_bundle=Path(os.environ["ATLAS_DIALOGUE_F3_BUNDLE"]), clip_weights=Path(settings.clip_weights_path), cvg_utils_sha256=settings.cvg_utils_sha256, ollama_ps_url=os.environ["ATLAS_OLLAMA_PS_URL"])
    app.state.dialogue_service = DialogueSessionService(cohort_path=settings.dialogue_cohort_path,session_root=settings.dialogue_session_root,image_root=settings.dialogue_image_root,executor=dialogue_executor if settings.dialogue_enabled else None,completed_query_ids=settings.dialogue_completed_query_ids,authorization_path=settings.dialogue_authorization_path)
    app.state.freetext_service = freetext_service
    if freetext_operational_service is None and settings.freetext_operational_enabled:
        required = ("ATLAS_QWEN_MODEL_PATH", "ATLAS_DIALOGUE_F3_BUNDLE", "ATLAS_OLLAMA_PS_URL")
        missing = [name for name in required if not os.environ.get(name)]
        if missing:
            raise ValueError(f"FreeText operacional requiere: {', '.join(missing)}")
        executor = FreeTextRuntimeExecutor(qwen_model=Path(os.environ["ATLAS_QWEN_MODEL_PATH"]), runtime_config=settings.runtime_config, region_config=settings.region_config, f3_bundle=Path(os.environ["ATLAS_DIALOGUE_F3_BUNDLE"]), clip_weights=Path(settings.clip_weights_path), cvg_utils_sha256=settings.cvg_utils_sha256, ollama_ps_url=os.environ["ATLAS_OLLAMA_PS_URL"], question_policy_factory=freetext_question_policy_factory, final_ranking_postprocessor_factory=freetext_final_ranking_postprocessor_factory)
        root = Path(__file__).resolve().parents[2]
        operational_policy = root / "config/dialogue_freetext_operational_v1.json"
        core_policy = root / "config/interactive_dialogue_freetext_v1.json"
        freetext_operational_service = OperationalFreeTextSessionService(session_root=settings.freetext_operational_session_root, executor=executor, enabled=True, authorization_root=settings.freetext_operational_authorization_root, execution_id=settings.freetext_operational_execution_id, policy_identity={"operational_policy_id":"dialogue-vpr-freetext-v1-operational","operational_policy_version":"1.0.0","operational_policy_sha256":sha256_file(operational_policy),"core_policy_id":"dialogue-vpr-freetext-v1","core_policy_version":"1.0.0","core_policy_sha256":sha256_file(core_policy)})
    app.state.freetext_operational_service = freetext_operational_service
    if freetext_application_service is None and settings.freetext_application_enabled:
        required = ("ATLAS_QWEN_MODEL_PATH", "ATLAS_DIALOGUE_F3_BUNDLE", "ATLAS_OLLAMA_PS_URL")
        missing = [name for name in required if not os.environ.get(name)]
        if missing:
            raise ValueError(f"FreeText application requiere: {', '.join(missing)}")
        application_core_policy = Path(__file__).resolve().parents[2] / "config/interactive_dialogue_freetext_application_v1.json"
        approval = Path(__file__).resolve().parents[2] / "config/freetext_application_approval_d098.json"
        executor = FreeTextRuntimeExecutor(qwen_model=Path(os.environ["ATLAS_QWEN_MODEL_PATH"]), runtime_config=settings.runtime_config, region_config=settings.region_config, f3_bundle=Path(os.environ["ATLAS_DIALOGUE_F3_BUNDLE"]), clip_weights=Path(settings.clip_weights_path), cvg_utils_sha256=settings.cvg_utils_sha256, ollama_ps_url=os.environ["ATLAS_OLLAMA_PS_URL"], policy_config=application_core_policy, ollama_status_config=Path(os.environ["ATLAS_OLLAMA_STATUS_CONFIG"]), resident_models=True, question_policy_factory=freetext_question_policy_factory, final_ranking_postprocessor_factory=freetext_final_ranking_postprocessor_factory)
        root = Path(__file__).resolve().parents[2]
        application_policy = root / "config/dialogue_freetext_application_v1.json"
        core_policy = application_core_policy
        freetext_application_service = ApplicationFreeTextSessionService(
            session_root=settings.freetext_application_session_root,
            state_root=settings.freetext_application_state_root,
            profile_path=settings.freetext_application_profile,
            executor=executor,
            enabled=True,
            policy_identity={
                "application_policy_id": "dialogue-vpr-freetext-v1-application",
                "application_policy_version": "1.0.0",
                "application_policy_sha256": sha256_file(application_policy),
                "core_policy_id": "dialogue-vpr-freetext-v1-application-core",
                "core_policy_version": "1.0.0",
                "core_policy_sha256": sha256_file(core_policy),
                "approval_reference": f"D098:{sha256_file(approval)}",
            },
        )
    app.state.freetext_application_service = freetext_application_service
    if dq_iterative_service is None and settings.dq_iterative_enabled:
        from .dq_iterative_sessions import IterativeDialogueSessionService

        dq_iterative_service = IterativeDialogueSessionService(
            session_root=settings.dq_iterative_session_root,
            enabled=True,
            controller_factory=None,
            real_inference_available=False,
            translation_available=False,
            quality_gate_available=False,
            supervised_inbox=Path(inbox) if inbox else None,
            host_lease_receipts=Path(lease) if (lease := os.environ.get('ATLAS_DQ_HOST_LEASE_RECEIPTS')) else None,
            final_visual_depth=int(os.environ.get('ATLAS_DQ_FINAL_VISUAL_DEPTH', '50')),
            cells_geojson=Path(cells) if (cells := os.environ.get('ATLAS_DQ_CELLS_GEOJSON')) else None,
            historical_root=Path(replay) if (replay := os.environ.get("ATLAS_DQ_HISTORICAL_ROOT")) else None,
        )
    app.state.dq_iterative_service = dq_iterative_service
    app.state.dialogue_variants = json.loads(settings.dialogue_variants_path.read_text()) if settings.dialogue_variants_path and settings.dialogue_variants_path.is_file() else {"schema_version":"1.0","contract_version":"description-length-experiments-v1","status":"not_configured","variant_count":0,"condition_count":0,"variants":[],"conditions":[]}
    if settings.allowed_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(settings.allowed_origins), allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type", "X-Request-ID", "Idempotency-Key", "Last-Event-ID"], expose_headers=["X-Request-ID"])

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        request.state.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    install_error_handlers(app)

    app.get("/api/v1/health/live")(live)

    @app.get("/api/v1/health/ready")
    async def ready(request: Request):
        application = app.state.freetext_application_service
        if application is not None:
            if not application.policy()["available"]:
                raise ApiServiceUnavailable("APPLICATION_PROFILE_NOT_APPROVED",
                                            "El perfil FreeText application no está aprobado.")
            return {"status": "ready", "runtime": "resident-sequential-lazy-v1"}
        dq_iterative = app.state.dq_iterative_service
        if dq_iterative is not None and app.state.retriever is None:
            runtime = "crosstext2loc" if dq_iterative.executable else "dq-pilot-blocked-no-models-loaded"
            return {"status": "ready", "runtime": runtime, "gallery_ids": ["madrid-50m"],
                    "processing_modes": {"no_llm": True, "with_llm": False}}
        result = await retrieval_ready(request)
        if settings.freetext_operational_enabled:
            result["runtime"] = "freetext-sequential-workers"
        return result

    @app.get("/api/v1/capabilities")
    async def capabilities(request: Request):
        result = await retrieval_capabilities(request)
        if settings.freetext_operational_enabled:
            result["retrievers"][0]["available"] = False
            for mode in result["processing_modes"]:
                mode["available"] = False
        if app.state.dq_iterative_service is not None:
            result["galleries"] = [{"gallery_id": "madrid-50m", "candidate_count": 253}]
            if app.state.retriever is None:
                result["retrievers"][0]["blocked_reason"] = "real_inference_authorization_required"
        policies = [] if freetext_service is None else list(freetext_service.policies()["policies"])
        for service in (app.state.freetext_operational_service, app.state.freetext_application_service,
                        app.state.dq_iterative_service):
            if service is not None:
                policies.append(service.policy())
        result["freetext_policies"] = policies
        return result

    if not settings.freetext_application_enabled and freetext_application_service is None:
        @app.get("/api/v1/dialogue/variants")
        async def dialogue_variants():
            return app.state.dialogue_variants
        app.include_router(progress_router)
        app.include_router(dialogue_router)
        app.include_router(retrieval_router)
    if freetext_service is not None or freetext_operational_service is not None or freetext_application_service is not None or dq_iterative_service is not None: app.include_router(freetext_router)
    if dq_iterative_service is not None and dq_iterative_service.supervisor is not None:
        app.include_router(supervisor_router)
    return app
