#!/usr/bin/env python3
"""Prepara o ejecuta una continuación privada de E3 bajo un plan de un solo uso."""

import argparse
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from hashlib import file_digest
from importlib import import_module
import json
import os
from pathlib import Path
import shutil
import sys
from uuid import UUID, uuid4


ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def install_environment(env_path, case, *, socket=None, cuda_runtime=None):
    inherited = read(env_path)
    inherited.pop("ATLAS_INTERACTIVE_F53_RUNTIME", None)
    inherited.pop("ATLAS_INTERACTIVE_VLM_RUNTIME", None)
    os.environ.pop("ATLAS_INTERACTIVE_F53_RUNTIME", None)
    os.environ.pop("ATLAS_INTERACTIVE_VLM_RUNTIME", None)
    inherited.pop("MAPILLARY_ACCESS_TOKEN", None)
    os.environ.pop("MAPILLARY_ACCESS_TOKEN", None)
    environment = {key: value for key, value in inherited.items()
                   if key.startswith("ATLAS_") or key == "PYTHONDONTWRITEBYTECODE"}
    environment.update(
        ATLAS_EXPANSION_RUNTIME=str(case / "expanded"),
        ATLAS_DIALOGUE_ROOT=str(case / "history" / "sessions"),
        ATLAS_DIALOGUE_SOCKET=str(socket or (case / "socket" / "api.sock")),
        ATLAS_FACTORIAL_STRICT_WORKER_STATUS="true",
        ATLAS_INTERACTIVE_F53_PROFILE="gb10_ats_static" if cuda_runtime else "cpu",
        ATLAS_INTERACTIVE_VLM_PROFILE="gb10_ats_joint",
        ATLAS_INTERACTIVE_VLM_MAX_VIEWS="4",
        ATLAS_INTERACTIVE_VLM_REUSE_VISION_FEATURES="true",
        ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS="true",
        HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", CUDA_VISIBLE_DEVICES="",
    )
    if cuda_runtime:
        environment["ATLAS_INTERACTIVE_F53_RUNTIME"] = str(cuda_runtime.resolve(strict=True))
    os.environ.update(environment)
    native = Path(environment["ATLAS_DIALOGUE_NATIVE_ROOT"]).resolve(strict=True)
    sys.path[:0] = [str(ROOT), str(native)]
    if support := environment.get("ATLAS_DIALOGUE_HOST_SUPPORT_SITE"):
        sys.path.append(str(Path(support).resolve(strict=True)))
    from src import tfg_phase0

    pgx = Path(environment["ATLAS_INTERACTIVE_REFINEMENT_SOURCE"]).resolve(strict=True)
    tfg_phase0.__path__.extend(str(path / "src/tfg_phase0") for path in (native, pgx))
    return environment


def preservation(snapshot, state, store):
    from backend.atlas_api.dialogue_refinement_native import digest, require

    lease_root = store.workers.lease.root
    require((state["status"], state["round"], state["source"]) == ("stopped", 3, "supervised")
            and state["interactive_modules"] == {"dialogue": True, "osm": True, "vlm": True}
            and not state.get("final_ranking") and not state.get("pending")
            and len(state["queries"]) == len(state["rankings"]) == 4 and len(state["turns"]) == 3
            and state["refinement_handoff"]["refinement_result"]["final_stage"] == "E3"
            and state["refinement_handoff"]["provenance"]["ground_truth_used"] is False,
            "La sesión carece de una E3 persistida apta")
    for index, row in enumerate(state["rankings"]):
        store.validate_ranking(row["ranking"], state)
        require(row["round"] == index and row["reserve"] == row["ranking"]["results"][:50]
                and len(row["ranking"]["results"]) == 1671 and len(row["reserve"]) == 50,
                "Ranking histórico divergente")
    prior = state["workers"][-1]
    operation = prior["operation"]
    require(operation["stage"] == "osm" and prior["terminal"]["released"] is True
            and prior["terminal"]["status"] == state["stop_code"]
            and state["stop_code"] in {"STOPPED_MEMORY", "TIMED_OUT", "POSTFLIGHT_FAILED", "FAILED", "INVALID_F53_EVIDENCE",
                                       "F53_WORKER_FAILED", "F53_GENERATION_FAILED", "F53_OUTPUT_INVALID",
                                       "F53_INVALID_REFERENCE", "F53_EXPANSION_FAILED"},
            "Parada histórica de refinamiento divergente")
    source = snapshot.parent.parent
    origins = [source]
    while (origins[-1].parent / "scope.json").is_file():
        prior_scope = read(origins[-1].parent / "scope.json")
        prior_snapshot = Path(prior_scope["source_snapshot"])
        require(prior_scope["operation"]["session_id"] == state["id"]
                and sha(prior_snapshot) == prior_scope["preservation"]["snapshot_sha256"],
                "Expediente fuente anterior divergente")
        prior_root = prior_snapshot.parent.parent
        require(prior_root not in origins, "El enlace al expediente anterior forma un ciclo")
        origins.append(prior_root)
    attempts = {}
    for row in state["workers"]:
        entry = row["operation"]
        if (entry["stage"], entry["round"]) != ("osm", 3):
            continue
        operation_id = str(UUID(entry["operation_id"]))
        directories = [root / "operations" / operation_id for root in origins
                       if (root / "operations" / operation_id / "pending.json").is_file()]
        require(len(directories) == 1, "Falta identificar un único expediente para el intento anterior")
        directory, = directories
        native = read(directory / "pending.json")
        key = digest(native["expected"])
        release_path = lease_root / f"{key}.release.json"
        release = read(release_path)
        decision = read(directory / "state" / key / "decision.json")
        require(native["plan"]["operation_sha256"] == key
                and release["cgroup_state"] == "removed"
                and release["terminal_sha256"] == digest(decision["terminal"])
                and release["postflight_sha256"] == digest(decision["postflight"])
                and decision["postflight"]["worker_close_verified"] is True
                and decision["postflight"]["cuda_pids"] == [],
                "Un intento anterior carece de liberación verificada")
        attempts[operation_id] = {"operation_sha256": key, "release_sha256": sha(release_path)}
    panel = state["panels"][-1]
    media = Path(panel["media_directory"])
    images = panel["images"]
    require(len(images) == 9 and all(item["source"] == "mapillary"
            and sha(media / item["logical_path"]) == item["sha256"] for item in images),
            "Panel histórico de Q3 divergente")
    return {"snapshot_sha256": sha(snapshot),
            "rankings_sha256": [digest(row["ranking"]) for row in state["rankings"]],
            "reserve_e3_sha256": digest(state["rankings"][-1]["reserve"]),
            "turns_sha256": digest(state["turns"]),
            "panel_sha256": digest(panel), "panel_images": [
                {"path": item["logical_path"], "sha256": item["sha256"]} for item in images],
            "handoff_sha256": digest(state["refinement_handoff"]),
            "previous_operation_id": operation["operation_id"], "previous_attempts": attempts}


def build_scope(app, *, case, snapshot, operation_id, environment, version=None):
    from backend.atlas_api.dialogue_refinement import prepare_osm_extraction, refinement, visual_claims
    from backend.atlas_api.dialogue_refinement_native import digest, require
    from backend.atlas_api.dialogue_workers import operation_for
    from scripts import qwen_gb10_supervised_text as cuda
    from scripts import qwen_vl_gb10_supervised as visual
    from src.tfg_phase0 import f53_budgeted_contract as bounded

    store = app.state.dialogue.expanded
    stage = store.workers.ports["osm"].__self__
    inference = stage.inference
    gpu = inference.f53_profile == cuda.F53_PROFILE
    require(not stage.allow_network and stage.acquisition.client is None and inference.decoder_root is not None
            and (inference.f53_profile == "cpu" or (gpu and inference.f53_independent_runtime is not None))
            and inference.strict_worker_status
            and inference.visual_profile == visual.PROFILE and stage.max_visual_views == 4
            and stage.joint_visual_worker, "El puerto de continuación no corresponde al perfil aprobado")
    state = read(snapshot)
    historical = preservation(snapshot, state, store)
    handoff = state["refinement_handoff"]
    # Se utiliza el mismo payload y extractor que en ExpansionSessions.finish_ranking.
    operation = operation_for(state["id"], "osm", 3, state["source"], {"handoff": handoff})
    operation["operation_id"] = operation_id
    require(operation["input_sha256"] == state["workers"][-1]["operation"]["input_sha256"],
            "No coincide la entrada F5.3 con la E3 archivada")
    source = refinement(handoff)
    claims = visual_claims(source)
    require(not claims, "El alcance de E3 admite un único lanzamiento F5.3 y cero lanzamientos visuales")
    require(version is None or (gpu and version in bounded.VERSIONS),
            "El sucesor F5.3 solo puede prepararse para GB10")
    extraction = prepare_osm_extraction(source, state["id"], **({"version": version} if version else {}))
    require(extraction["generation"]["max_new_tokens"] == 768 and extraction["generation"]["max_attempts"] == 1,
            "Presupuesto de generación F5.3 divergente")
    inputs = inference.extraction_inputs(handoff, extraction)
    directory = store.workers.root / operation_id
    target = inference.extraction_target(directory)
    if gpu:
        from threading import Event

        expected, plan = inference.prepare_cuda(operation, inputs, Path(target["model"]))
        decoder_seal = read(Path(inference.f53_independent_runtime["decoder_seal"]))
        probe = read(Path(decoder_seal["decoder_probe"]["path"]))
        require(probe["cache"] == expected["f53_static_cache"]
                and probe["input_ids_sha256"] == expected["f53_input_ids_sha256"],
                "La caché o los tokens del paquete CUDA no coinciden con la sonda offline")
        cuda.Port(directory, expected, plan, lease=None, fetch_expected=lambda: expected,
                  cancelled=Event()).verify_packet()
    else:
        expected, plan, _, _ = inference.prepare_cpu(operation, inputs, target)
    photos = case / "expanded" / "photos"
    return {
        "contract": "atlas-e3-refinement-continuation/v1", "operation": operation,
        "source_snapshot": str(snapshot), "preservation": historical,
        "expected": expected, "native_plan": plan, "native_plan_sha256": digest(plan),
        "catalog_sha256": environment["ATLAS_EXPANSION_PROFILE_SHA256"],
        "environment_sha256": digest(environment),
        "launcher_sha256": sha(Path(__file__)),
        "pipeline_sha256": {name: sha(Path(import_module(name).__file__)) for name in (
                *(("src.tfg_phase0.f53_budgeted_contract", "backend.atlas_api.dialogue_refinement_native") if version else ()),
                *(("src.tfg_phase0.f53_self_contained",) if version == bounded.ROWS_VERSION else ()),
                "backend.atlas_api.dialogue_catalogs", "backend.atlas_api.dialogue_refinement",
                "src.tfg_phase0.f53_closure_evidence", "src.tfg_phase0.f53_literal_grounding",
                "src.tfg_phase0.f5_geographic_extraction", "src.tfg_phase0.dialogue_osm_extraction",
                "src.tfg_phase0.refinement_pipeline", "src.tfg_phase0.osm_geometry_verifier",
                "src.tfg_phase0.osm_candidate_scoring", "src.tfg_phase0.hybrid_osm_extraction",
                "src.tfg_phase0.dialogue_visual_refinement", "scripts.qwen_vl_gb10_supervised",
            )},
        "photos_sha256": {str(path.relative_to(photos)): sha(path) for path in
                          [photos / "interactive-index.json", *sorted((photos / "blobs").iterdir())]},
        "visual": {"profile": visual.PROFILE, "model": visual.MODEL, "revision": visual.REVISION,
                   "configuration_sha256": inference.cuda_visual_config, "policy_sha256": visual.POLICY_SHA256,
                   "maximum_views": stage.max_visual_views, "maximum_claims": stage.max_visual_claims,
                   "timeout_seconds": visual.TIMEOUT, "candidate_claim_count": len(claims),
                   "maximum_launches": int(bool(claims)),
                   "conditional": "only_admitted_cached_mapillary_views_and_claims"},
        "maximum_launches_f53": 1, "retries": 0, "downloads": 0, "ground_truth_used": False,
        "f53_timing": {"watchdog_seconds": plan["timeout_seconds"], **({} if gpu else {"kill_after_seconds": 2}),
                       "postflight_samples": 5, "postflight_interval_seconds": 2},
        "stages": ["F5.3 CUDA restringido" if gpu else "F5.3 CPU restringido", "OSM", "VLM condicional", "Top-10 final"],
    }


def check_operator(scope_sha, path):
    approval = read(path)
    expires = datetime.fromisoformat(approval["expires_at"])
    if (approval != {"scope_sha256": scope_sha, "approved": True,
                     "authority": approval["authority"], "expires_at": approval["expires_at"]}
            or not isinstance(approval["authority"], str) or not approval["authority"].strip()
            or expires.tzinfo is None or expires <= datetime.now(timezone.utc)):
        raise ValueError("Autorización del titular ausente, divergente o caducada")
    return approval


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "verify", "run"))
    parser.add_argument("--case", type=Path, required=True)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--environment", type=Path, required=True)
    parser.add_argument("--socket", type=Path, help="Socket privado de ruta corta incluido en el alcance")
    parser.add_argument("--cuda-runtime", type=Path, help="Sello independiente F5.3 CUDA del nuevo expediente")
    sys.path.insert(0, str(ROOT))
    from src.tfg_phase0 import f53_budgeted_contract as bounded

    contract = parser.add_mutually_exclusive_group()
    contract.add_argument("--budgeted-contract", dest="version", action="store_const", const=bounded.VERSION,
                          help="Usa el contrato F5.3 v6 en GB10")
    contract.add_argument("--grounded-contract", dest="version", action="store_const", const=bounded.GROUNDED_VERSION,
                          help="Usa el contrato F5.3 v7 en GB10")
    contract.add_argument("--self-contained-rows", dest="version", action="store_const", const=bounded.ROWS_VERSION,
                          help="Usa filas de evidencia autocontenidas F5.3 en GB10")
    parser.add_argument("--approval", type=Path)
    parser.add_argument("--approved-sha256")
    args = parser.parse_args()
    case = args.case.resolve()
    snapshot = args.snapshot.resolve(strict=True)
    if case.is_relative_to(snapshot.parent.parent) or snapshot.is_relative_to(case):
        raise ValueError("El expediente nuevo y el snapshot de origen deben estar separados")
    source = snapshot.parent.parent
    if args.action == "prepare":
        case.mkdir(mode=0o700)
        (case / "expanded").mkdir(mode=0o700)
        shutil.copytree(source / "photos", case / "expanded" / "photos")
        shutil.copy2(source / "active-gallery", case / "expanded" / "active-gallery")
        (case / "socket").mkdir(mode=0o700)
        operation_id = str(uuid4())
    else:
        scope = read(case / "scope.json")
        operation_id = str(UUID(scope["operation"]["operation_id"]))
        if args.action == "run":
            if not (args.approval and args.approved_sha256) or sha(case / "scope.json") != args.approved_sha256:
                parser.error("Se requiere la autorización y el SHA-256 exacto de scope.json")
            approval = check_operator(args.approved_sha256, args.approval)
            if (case / "consumed.json").exists():
                raise ValueError("El plan del expediente ya se consumió")

    socket = args.socket.resolve() if args.socket is not None else case / "socket/api.sock"
    if len(os.fsencode(socket)) >= 108 or socket.parent.stat().st_mode & 0o077:
        parser.error("El socket debe estar en un directorio privado y caber en sockaddr_un")
    if args.action == "run" and socket.exists():
        parser.error("El socket seleccionado ya existe")
    environment = install_environment(args.environment, case, socket=socket, cuda_runtime=args.cuda_runtime)
    from backend.atlas_api.dialogue_checkpoint import CheckpointSessions
    from backend.atlas_api.main import create_app
    from scripts.prepare_dq_pilot52_visual import native_bytes, publish, require

    def private_store(folder, workers, area, **options):
        def forbidden(*args, **kwargs):
            from backend.atlas_api.dialogue_workers import StageStopped

            raise StageStopped("OUTSIDE_APPROVED_SCOPE")

        workers.approval = None
        stage = workers.ports["osm"].__self__
        stage.allow_network = False
        stage.cuda_visual_batch = forbidden
        stage.inference.visual_call = forbidden
        stage.acquisition.acquire = forbidden
        for name in ("text", "retrieval", "panel", "question"):
            workers.ports[name] = forbidden
        return CheckpointSessions(folder, workers, area, **options)

    app = create_app(expanded_store_factory=private_store, poll_dialogue_approvals=False)
    installed = app.router.lifespan_context

    if args.action != "run":
        async def offline():
            async with installed(app):
                prepared = build_scope(app, case=case, snapshot=snapshot, operation_id=operation_id,
                                       environment=environment, version=args.version)
                if args.action == "prepare":
                    publish(case / "scope.json", native_bytes(prepared))
                else:
                    require(scope == prepared, "Divergencia al reconstruir el plan")
                print(json.dumps({"scope_sha256": sha(case / "scope.json"),
                                  "native_plan_sha256": prepared["native_plan_sha256"],
                                  "operation_id": operation_id}))

        asyncio.run(offline())
        return

    @asynccontextmanager
    async def startup(application):
        async with installed(application):
            rebuilt = build_scope(application, case=case, snapshot=snapshot, operation_id=operation_id,
                                  environment=environment, version=args.version)
            require(rebuilt == scope and sha(snapshot) == scope["preservation"]["snapshot_sha256"],
                    "Divergencia al reconstruir el plan aprobado")
            check_operator(args.approved_sha256, args.approval)
            store = application.state.dialogue.expanded
            state = read(snapshot)
            with store.lock:
                # El marcador durable se escribe antes de encolar cualquier worker.
                publish(case / "consumed.json", native_bytes(approval))
                operation = scope["operation"]
                directory = store.workers.root / operation_id
                directory.mkdir(mode=0o700)
                store.workers.seal(directory, scope["expected"], scope["native_plan"])
                state["f53_e3_refinement_continuation"] = {"scope_sha256": args.approved_sha256,
                                                           "operation_id": operation_id}
                state["workers"].append({"operation": operation, "status": "queued"})
                state.pop("stop_detail", None)
                store.enqueue(state)
            yield

    import uvicorn

    app.router.lifespan_context = startup
    uvicorn.run(app, uds=environment["ATLAS_DIALOGUE_SOCKET"], workers=1)


if __name__ == "__main__":
    main()
