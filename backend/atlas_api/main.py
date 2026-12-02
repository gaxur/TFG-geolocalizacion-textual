"""Factory FastAPI del MVP.1."""

from __future__ import annotations

import asyncio
from functools import partial
import json
import os
import uuid
from typing import Callable
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .errors import install_error_handlers
from .lifespan import build_lifespan, default_retriever_factory, default_transformer_factory
from contextlib import asynccontextmanager

from src.tfg_phase0.dialogue_text_blocks import audit_clip

from .dialogue_sessions import DialogueSessions
from .dialogue_workers import FixtureWorkers
from .routes.dialogue import router as dialogue_router
from .routes.health import router as health_router
from .routes.retrieval import router as retrieval_router
from .settings import ROOT, ApplicationSettings, Settings
from .model_gate import ModelGate
from .progress import ProgressHub
from .routes.progress import router as progress_router


def create_app(*, settings: Settings | None = None, retriever_factory: Callable | None = None, transformer_factory: Callable | None = None, visual_factory: Callable | None = None, dialogue_workers=None, interactive_store_factory=None,
               poll_dialogue_approvals: bool = True, expanded_store_factory=None, **application_options) -> FastAPI:
    settings = settings or Settings.from_env()
    if (application_options or isinstance(settings, ApplicationSettings) or settings.dialogue_enabled
            or settings.freetext_application_enabled or settings.freetext_operational_enabled
            or settings.dq_iterative_enabled):
        from .application_main import create_app as create_application
        return create_application(settings=settings, retriever_factory=retriever_factory,
                                  transformer_factory=transformer_factory, visual_factory=visual_factory,
                                  **application_options)
    expansion_path = os.getenv("ATLAS_EXPANSION_PROFILE") if settings.dialogue_real else None
    factory = retriever_factory or default_retriever_factory
    qwen_factory = transformer_factory or default_transformer_factory
    from .lifespan import default_visual_factory
    area = {"region_id": "madrid_pilot", "crs": "EPSG:4326", "bbox": settings.region_bbox()}

    @asynccontextmanager
    async def dialogue_lifespan(app):
        from anyio import to_thread

        root = settings.dialogue_root or ROOT / ".runtime/mvp-dialogue"
        workers = dialogue_workers
        if workers is None and settings.dialogue_real:
            import src.tfg_phase0 as phase0

            native_root = Path(os.environ["ATLAS_DIALOGUE_NATIVE_ROOT"]).resolve(strict=True)
            native_modules = str(native_root / "src/tfg_phase0")
            if native_modules not in phase0.__path__:
                phase0.__path__.append(native_modules)
            from .dialogue_native import NativeWorkers

            workers = NativeWorkers(root)
        if workers is None:
            workers = FixtureWorkers(
                area["bbox"], ROOT / "data/processed/map-assets/cells-50m.geojson",
                audit=audit_clip if os.getenv("ATLAS_DIALOGUE_CLIP") == "true" else None,
            )
        store_factory = interactive_store_factory or DialogueSessions
        options = dict(
            visual_profile=settings.dialogue_visual_profile, visual_minimum=settings.dialogue_visual_minimum,
            admission_policy=settings.dialogue_admission_policy,
        )
        history = store_factory(
            root,
            workers, area, settings.dialogue_reserve_size,
            **options,
        )
        app.state.dialogue = history
        if expansion_path:
            from shapely import geometry
            from src.tfg_phase0.expansion_profile import ExpansionProfile, GALLERY
            from src.tfg_phase0.spatial_top10 import DEFAULT_MAXIMUM_GAP_M, DEFAULT_MINIMUM_CANDIDATES
            from .dialogue_catalogs import DialogueCatalogs, ExpansionSessions
            from .dialogue_expansion_native import ExpansionWorkers
            from .dialogue_handoff import project_expanded_refinement
            from .dialogue_native import independent_runtime

            try:
                profile = ExpansionProfile(ROOT, Path(expansion_path), os.environ["ATLAS_EXPANSION_PROFILE_SHA256"])
                expanded_root = Path(os.environ["ATLAS_EXPANSION_RUNTIME"]).resolve()
                if (expanded_root == root.parent.resolve()
                        or (options["visual_profile"], options["visual_minimum"]) != ("B_adaptive", 9)
                        or settings.dialogue_reserve_size != 50
                        or geometry.shape(next(iter(profile.cells.values()))).is_empty):
                    raise ValueError("Configuración interactiva ampliada incompatible")
                expanded_workers = ExpansionWorkers(expanded_root / "sessions", profile)
                refinement_handoff = None
                source_root = Path(os.getenv("ATLAS_INTERACTIVE_REFINEMENT_SOURCE",
                    str(ROOT.with_name(f"{ROOT.name}-maplibre-pgx")))).resolve()
                if source_root.is_dir():
                    import src.tfg_phase0 as phase0

                    modules = str(source_root / "src/tfg_phase0")
                    if modules not in phase0.__path__:
                        phase0.__path__.append(modules)
                    from .dialogue_refinement import ExpansionRefinement
                    from .dialogue_refinement_native import NativeRefinement

                    checkpoint_runtime = Path(os.getenv("ATLAS_INTERACTIVE_VLM_CHECKPOINT_RUNTIME",
                        str(native_root.with_name("native-ct2l-text-dq-8x1")))).resolve(strict=True)
                    decoder_path = os.getenv("ATLAS_INTERACTIVE_F53_DECODER")
                    f53_runtime_path = os.getenv("ATLAS_INTERACTIVE_F53_RUNTIME")
                    f53_runtime = json.loads(Path(f53_runtime_path).read_text()) if f53_runtime_path else None
                    if f53_runtime and os.getenv("ATLAS_INTERACTIVE_F53_PROFILE") == "gb10_ats_static":
                        from src.tfg_phase0.f3_geometry import validate_geometry_runtime

                        validate_geometry_runtime()
                    vlm_runtime = independent_runtime("ATLAS_INTERACTIVE_VLM_RUNTIME")
                    inference = NativeRefinement(
                        expanded_workers, source_root, checkpoint_runtime,
                        decoder_root=Path(decoder_path).expanduser().resolve() if decoder_path else None,
                        reuse_vision_features=os.getenv("ATLAS_INTERACTIVE_VLM_REUSE_VISION_FEATURES", "true") == "true",
                        strict_worker_status=os.getenv("ATLAS_FACTORIAL_STRICT_WORKER_STATUS") == "true",
                        visual_profile=os.getenv("ATLAS_INTERACTIVE_VLM_PROFILE", "cpu"),
                        f53_profile=os.getenv("ATLAS_INTERACTIVE_F53_PROFILE", "cpu"),
                        f53_independent_runtime=f53_runtime,
                        visual_independent_runtime=vlm_runtime,
                    )
                    joint_visual = os.getenv("ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS", "false") == "true"
                    if joint_visual and inference.vision_cache_source is None:
                        raise ValueError("El worker visual conjunto requiere reutilización del encoder")
                    refinement = ExpansionRefinement(
                        profile, expanded_workers.root, inference, expanded_workers.acquisition,
                        joint_visual_worker=joint_visual,
                        max_visual_views=int(os.getenv("ATLAS_INTERACTIVE_VLM_MAX_VIEWS", "1")),
                    )
                    expanded_workers.ports.update(osm=refinement.run, vlm=refinement.run)
                    refinement_handoff = partial(project_expanded_refinement, profile=profile)
                expanded_factory = expanded_store_factory or ExpansionSessions
                expanded = expanded_factory(
                    expanded_root / "sessions", expanded_workers,
                    profile.area, experimental_root=root, consensus_geometry={GALLERY: profile.cells},
                    consensus_radius_m=0,
                    consensus_minimum_candidates=int(os.getenv(
                        "ATLAS_SPATIAL_MIN_CANDIDATES", str(DEFAULT_MINIMUM_CANDIDATES),
                    )),
                    consensus_maximum_gap_m=float(os.getenv(
                        "ATLAS_SPATIAL_MAX_GAP_M", str(DEFAULT_MAXIMUM_GAP_M),
                    )),
                    reserve_size=50, refinement_handoff=refinement_handoff, **options,
                )
                app.state.dialogue = DialogueCatalogs(history, expanded, expanded_root / "active-gallery")
            except BaseException:
                history.close()
                raise
        async def poll_approvals():
            while True:
                await to_thread.run_sync(app.state.dialogue.resume_pending)
                await asyncio.sleep(1)

        poller = asyncio.create_task(poll_approvals()) if settings.dialogue_real and poll_dialogue_approvals else None
        try:
            yield
        finally:
            if poller:
                poller.cancel()
                await asyncio.gather(poller, return_exceptions=True)
            await to_thread.run_sync(app.state.dialogue.close)

    lifespan = dialogue_lifespan if settings.offline_only or settings.dialogue_real or dialogue_workers is not None or interactive_store_factory is not None else build_lifespan(
        settings, factory, qwen_factory, visual_factory or default_visual_factory
    )
    app = FastAPI(title="Geolocalización textual", version="3.0-experimental", lifespan=lifespan)
    app.state.inference_gate = asyncio.Lock()
    model_gate = ModelGate()
    app.state.model_gate = model_gate
    app.state.inference_gate = model_gate
    app.state.dialogue_gate = model_gate
    app.state.progress_hub = ProgressHub()
    app.state.reject_when_busy = settings.reject_when_busy
    app.state.search_area = area
    app.state.interactive_available = interactive_store_factory is not None
    if settings.allowed_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(settings.allowed_origins), allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["Content-Type", "X-Request-ID"], expose_headers=["X-Request-ID"])

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        request.state.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    install_error_handlers(app)
    app.include_router(health_router)
    app.include_router(progress_router)
    app.include_router(retrieval_router)
    app.include_router(dialogue_router)
    if interactive_store_factory is not None or expansion_path:
        from .dialogue_interactive_routes import interactive_recovery_router

        app.include_router(interactive_recovery_router())
    return app
