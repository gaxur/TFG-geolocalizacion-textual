"""Factory FastAPI del MVP.1."""

from __future__ import annotations

import asyncio
from functools import partial
from hashlib import sha256
import os
import uuid
from typing import Callable
from pathlib import Path
from types import ModuleType

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from .errors import install_error_handlers
from .lifespan import build_lifespan, default_retriever_factory, default_transformer_factory
from .model_gate import ModelGate
from .progress import ProgressHub
from contextlib import asynccontextmanager

from src.tfg_phase0.dialogue_text_blocks import audit_clip

from .dialogue_sessions import DialogueSessions
from .dialogue_workers import FixtureWorkers
from .routes.dialogue import router as dialogue_router
from .routes.health import router as health_router
from .routes.progress import router as progress_router
from .routes.retrieval import router as retrieval_router
from .settings import ROOT, Settings


def create_app(*, settings: Settings | None = None, retriever_factory: Callable | None = None, transformer_factory: Callable | None = None, visual_factory: Callable | None = None, dialogue_workers=None, interactive_store_factory=None,
               poll_dialogue_approvals: bool = True, expanded_store_factory=None,
               visual_views_per_candidate=1, visual_grounding_reference=None,
               automatic_visual_grounding=False, pgx_worker=None, pgx_literal_assets=None) -> FastAPI:
    settings = settings or Settings.from_env()
    expansion_path = os.getenv("ATLAS_EXPANSION_PROFILE") if settings.dialogue_real else None
    pgx_runtime_path = os.getenv("ATLAS_INTERACTIVE_PGX_RUNTIME_CONFIG") or None
    protected = pgx_runtime_path is not None or pgx_worker is not None
    if pgx_literal_assets is not None and pgx_worker is None:
        raise ValueError("El perfil literal de desarrollo requiere el puerto del ejecutor PGX")
    if pgx_runtime_path and pgx_worker is not None:
        raise ValueError("El arranque protegido requiere una sola configuración de Atlas")
    if protected and not expansion_path:
        raise ValueError("El despacho interactivo de Atlas requiere el catálogo ampliado real")
    factory = retriever_factory or default_retriever_factory
    qwen_factory = transformer_factory or default_transformer_factory
    from .lifespan import default_visual_factory
    block_profile = None
    if pgx_literal_assets is not None:
        # La entrega de desarrollo solo monta el catálogo ampliado, sin el piloto anterior.
        from src.tfg_phase0.expansion_profile import ExpansionProfile

        block_profile = ExpansionProfile(ROOT, Path(expansion_path), os.environ["ATLAS_EXPANSION_PROFILE_SHA256"])
        area = block_profile.area
    else:
        area = {"region_id": "madrid_pilot", "crs": "EPSG:4326", "bbox": settings.region_bbox()}

    @asynccontextmanager
    async def dialogue_lifespan(app):
        from anyio import to_thread

        root = settings.dialogue_root or ROOT / ".runtime/mvp-dialogue"
        workers = dialogue_workers
        if settings.dialogue_real and (workers is None or expansion_path):
            import src.tfg_phase0 as phase0

            native_root = Path(os.environ["ATLAS_DIALOGUE_NATIVE_ROOT"]).resolve(strict=True)
            native_modules = str(native_root / "src/tfg_phase0")
            if native_modules not in phase0.__path__:
                phase0.__path__.append(native_modules)
            if workers is None and not protected:
                from .dialogue_native import NativeWorkers

                workers = NativeWorkers(root)
        if workers is None and not protected:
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
            **options, **({"read_only": True} if protected else {}),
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
                profile = block_profile or ExpansionProfile(ROOT, Path(expansion_path), os.environ["ATLAS_EXPANSION_PROFILE_SHA256"])
                expanded_root = Path(os.environ["ATLAS_EXPANSION_RUNTIME"]).resolve()
                minimum = 9
                if pgx_worker is not None:
                    from src.tfg_phase0.development_dialogue_profile import VERSION

                    if os.getenv("ATLAS_DQ_RECOVERY_POLICY") == VERSION:
                        minimum = 0
                if (expanded_root == root.parent.resolve()
                        or (options["visual_profile"], options["visual_minimum"]) != ("B_adaptive", minimum)
                        or settings.dialogue_reserve_size != 50
                        or geometry.shape(next(iter(profile.cells.values()))).is_empty):
                    raise ValueError("Configuración interactiva ampliada incompatible")
                port = pgx_worker
                if pgx_runtime_path:
                    from .dialogue_pgx import build_pgx_worker, load_pgx_worker_config

                    pgx_config, _ = load_pgx_worker_config(Path(pgx_runtime_path), allow_human_answers=True)
                    if "retrieval_profile" not in pgx_config:
                        raise ValueError("El despacho interactivo de Atlas requiere el perfil híbrido acreditable")
                    port = build_pgx_worker(pgx_config, profile, expanded_root / "pgx-submissions")
                if protected:
                    from .dialogue_pgx import PGXWorkerPort

                    if (not isinstance(port, PGXWorkerPort) or not port.project.require_cpu
                            or port.project.profile_sha256 != profile.seal):
                        raise ValueError("El puerto protegido de Atlas debe corresponder al catálogo y a CT2L CPU")
                expanded_workers = ExpansionWorkers(
                    expanded_root / "sessions", profile, automatic_approval=not protected, pgx_worker=port,
                )
                if protected and (expanded_workers.text_profile not in ("gb10_ats", "gb10_ats_contextual") or
                                  expanded_workers.question_profile != "gb10_ats_sequential"):
                    raise ValueError("El despacho interactivo de Atlas requiere el perfil híbrido acreditable")
                refinement_handoff = None
                bound_refiner = None
                companion = ROOT.with_name(f"{ROOT.name}-maplibre-pgx")
                default_source = companion
                if not companion.is_dir() and (ROOT / "scripts/run_osm_extraction_supervised.py").is_file():
                    default_source = ROOT
                source_root = Path(os.getenv("ATLAS_INTERACTIVE_REFINEMENT_SOURCE") or default_source).resolve()
                if pgx_literal_assets is not None:
                    from scripts.pgx_development_session import attach_literal_osm, attach_visual_batch

                    if minimum != 0 or port.refinement_profiles != {"vlm-batch"}:
                        raise ValueError("El perfil exterior exige el canal visual de desarrollo")
                    attach_literal_osm(expanded_workers, profile)
                    attach_visual_batch(expanded_workers, profile, port, pgx_literal_assets)
                    refinement_handoff = partial(project_expanded_refinement, profile=profile)
                elif source_root.is_dir():
                    import src.tfg_phase0 as phase0

                    modules = str(source_root / "src/tfg_phase0")
                    if modules not in phase0.__path__:
                        phase0.__path__.append(modules)
                    from .dialogue_refinement import ExpansionRefinement
                    from .dialogue_refinement_native import NativeRefinement

                    # El perfil factorial puede señalar el mismo refinador sellado
                    # que la plantilla personal. Las rutas históricas siguen fijadas.
                    bound_refiner = os.getenv("ATLAS_INTERACTIVE_VLM_REFINER")
                    refiner_sha = os.getenv("ATLAS_INTERACTIVE_VLM_REFINER_SHA256")
                    if bool(bound_refiner) != bool(refiner_sha):
                        raise ValueError("El refinador visual requiere ruta y huella")
                    if bound_refiner:
                        path = Path(bound_refiner).resolve(strict=True)
                        content = path.read_bytes()
                        if sha256(content).hexdigest() != refiner_sha:
                            raise ValueError("El refinador visual difiere del perfil sellado")
                        module = ModuleType(f"{__package__}.dialogue_refinement_profile")
                        module.__package__ = __package__
                        module.__file__ = str(path)
                        exec(compile(content, str(path), "exec"), module.__dict__)
                        ExpansionRefinement = module.ExpansionRefinement

                    checkpoint_runtime = Path(os.getenv("ATLAS_INTERACTIVE_VLM_CHECKPOINT_RUNTIME",
                        str(native_root.with_name("native-ct2l-text-dq-8x1")))).resolve(strict=True)
                    decoder_path = os.getenv("ATLAS_INTERACTIVE_F53_DECODER")
                    f53_runtime = independent_runtime("ATLAS_INTERACTIVE_F53_RUNTIME")
                    if f53_runtime and os.getenv("ATLAS_INTERACTIVE_F53_PROFILE") == "gb10_ats_static":
                        from src.tfg_phase0.f3_geometry import validate_geometry_runtime

                        validate_geometry_runtime()
                    vlm_runtime = independent_runtime("ATLAS_INTERACTIVE_VLM_RUNTIME")
                    visual_profile = os.getenv("ATLAS_INTERACTIVE_VLM_PROFILE", "cpu")
                    inference = NativeRefinement(
                        expanded_workers, source_root, checkpoint_runtime,
                        decoder_root=Path(decoder_path).expanduser().resolve() if decoder_path else None,
                        reuse_vision_features=os.getenv("ATLAS_INTERACTIVE_VLM_REUSE_VISION_FEATURES", "true") == "true",
                        strict_worker_status=os.getenv("ATLAS_FACTORIAL_STRICT_WORKER_STATUS") == "true",
                        visual_profile=visual_profile,
                        f53_profile=os.getenv("ATLAS_INTERACTIVE_F53_PROFILE", "cpu"),
                        f53_independent_runtime=f53_runtime,
                        f53_selector_runtime=independent_runtime("ATLAS_INTERACTIVE_F53_SELECTOR_RUNTIME"),
                        visual_independent_runtime=vlm_runtime,
                        conditioned_f53=os.getenv("ATLAS_INTERACTIVE_F53_CONDITIONED") == "true",
                        visual_prefill_mlp_tokens=256 if visual_profile == "gb10_ats_joint" else None,
                        visual_explicit_cuda_close=os.getenv("ATLAS_INTERACTIVE_VLM_EXPLICIT_CUDA_CLOSE") == "true",
                    )
                    joint_visual = os.getenv("ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS", "false") == "true"
                    if joint_visual and inference.vision_cache_source is None:
                        raise ValueError("El worker visual conjunto requiere reutilización del encoder")
                    automatic_grounding = automatic_visual_grounding or bool(bound_refiner)
                    views_per_candidate = 2 if automatic_grounding else visual_views_per_candidate
                    grounding_options = ({"visual_views_per_candidate": views_per_candidate,
                                          "visual_grounding_reference": visual_grounding_reference}
                                         if views_per_candidate != 1 or visual_grounding_reference is not None
                                         else {})
                    if automatic_grounding:
                        grounding_options["automatic_visual_grounding"] = True
                    refinement = ExpansionRefinement(
                        profile, expanded_workers.root, inference, expanded_workers.acquisition,
                        joint_visual_worker=joint_visual,
                        max_visual_views=(2 if automatic_visual_grounding else
                                          int(os.getenv("ATLAS_INTERACTIVE_VLM_MAX_VIEWS", "1"))),
                        **grounding_options,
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
                    reserve_size=50, refinement_handoff=refinement_handoff,
                    dialogue_available=os.getenv("ATLAS_INTERACTIVE_DIALOGUE_PAUSED", "true").casefold() == "false",
                    **({"literal_refinement": True} if bound_refiner or pgx_literal_assets is not None else {}),
                    **options,
                )
                app.state.dialogue = DialogueCatalogs(history, expanded, expanded_root / "active-gallery",
                                                     protected=protected)
            except BaseException:
                history.close()
                raise
        async def poll_approvals():
            while True:
                await to_thread.run_sync(app.state.dialogue.resume_pending)
                await asyncio.sleep(1)

        from contextlib import ExitStack

        resources = ExitStack()
        poller = None
        try:
            passive = os.getenv("ATLAS_CONTINUOUS_STABILITY") == "true"
            reuse = os.getenv("ATLAS_REUSE_NATIVE_PREFLIGHT") == "true"
            if reuse and not passive:
                raise ValueError("El preflight compartido requiere monitorización continua")
            if settings.dialogue_real and passive and not protected:
                from .dialogue_native import host
                from .dialogue_passive_window import watch_host_stability

                monitored = history.workers
                monitor = resources.enter_context(watch_host_stability(host, monitored.lease))
                monitor.reuse_native_preflight = reuse
                monitored.stability_monitor = monitor
                if expansion_path:
                    expanded.workers.stability_monitor = monitor
            if settings.dialogue_real and poll_dialogue_approvals:
                poller = asyncio.create_task(poll_approvals())
            yield
        finally:
            try:
                if poller:
                    poller.cancel()
                    await asyncio.gather(poller, return_exceptions=True)
                await to_thread.run_sync(app.state.dialogue.close)
            finally:
                resources.close()

    lifespan = dialogue_lifespan if settings.offline_only or settings.dialogue_real or dialogue_workers is not None or interactive_store_factory is not None else build_lifespan(
        settings, factory, qwen_factory, visual_factory or default_visual_factory
    )
    app = FastAPI(title="Geolocalización textual", version="3.0-experimental", lifespan=lifespan)
    app.state.inference_gate = ModelGate() if settings.reject_when_busy else asyncio.Lock()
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
