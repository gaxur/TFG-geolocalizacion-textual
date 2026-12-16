"""Entrada de desarrollo hasta E0 o E3. El refinamiento requiere su propio permiso."""
import argparse
from functools import partial
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import sleep

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import run_factorial_runtime as runtime
from src.tfg_phase0.development_dialogue_profile import ENVIRONMENT, file_sha
from src.tfg_phase0.factorial_execution import CampaignPaused, plan_campaign
from src.tfg_phase0.pgx_trajectory_scope import CONTROL_MODULES, CONTROL_TEMPLATE, DIALOGUE_MODULES, control_scope
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, expiry, must, valid_sha
from src.tfg_phase0.refinement_pipeline import PGX_DEVELOPMENT_TEXT_SHA256, pgx_development_case

INVALID = "PGX_DERIVATION_AUTHORITY_DIVERGENT"


def literal_osm_assets(profile):
    """Coteja los insumos adicionales de ambas regiones antes del primer despacho."""
    from src.tfg_phase0.expansion_profile import MADRID_PROFILE_SHA256, OSM_PHASE, PARK_AUDIT_SHA256
    from src.tfg_phase0.f3_inputs import D049_RULES_SHA256

    code = "PGX_REFINEMENT_NOT_QUALIFIED"
    must(profile.seal == MADRID_PROFILE_SHA256, code)
    parks = profile.madrid_park_exports()
    root = profile.root
    paths = {root / OSM_PHASE / "madrid-expansion-final/multipolygons/audit.json": PARK_AUDIT_SHA256,
             root / "third_party/osm-polygon-features/v0.9.2/polygon-features.json": D049_RULES_SHA256}
    source = root / "data/raw/osm/f4_sources/madrid-geofabrik-20261014/provenance.json"
    for region, parts in profile.manifests.items():
        f2 = parts["f2"]
        provenance = json.loads(f2.read_bytes())
        path, pin = parks[region]
        paths[path] = pin
        paths[profile.seed_directory / f"{region}-source.osm.pbf"] = provenance["source_seed_sha256"]
        paths[f2.parent / "source.osm"] = provenance["raw_sha256"]
        paths[f2.parent / "sha256.txt"] = file_sha(f2.parent / "sha256.txt")
        must((f2.parent / "sha256.txt").read_text(encoding="ascii").strip() == provenance["raw_sha256"]
             and paths.setdefault(source, provenance["source_provenance_sha256"]) == provenance["source_provenance_sha256"], code)
    must(len(paths) == 11 and all(p.resolve(strict=True) == p and p.is_relative_to(root)
         and p.is_file() and file_sha(p) == pin for p, pin in paths.items()), code)
    return {str(p.relative_to(root)): pin for p, pin in sorted(paths.items())}


def attach_literal_osm(workers, profile):
    """El cálculo regional no tiene cliente de modelo, aprobación automática ni red."""
    from backend.atlas_api.dialogue_refinement import ExpansionRefinement
    from src.tfg_phase0.literal_refinement_evidence import POLICY

    must(workers.protected_dispatch and workers.approval is None and workers.lease is None
         and workers.acquisition.client is None, INVALID)
    refiner = ExpansionRefinement(profile, workers.root, None, None, allow_network=False)

    def evaluate(operation, payload, cancelled):
        must(operation["stage"] == "osm" and operation["source"] == "supervised"
             and operation["input_sha256"] == digest(payload) and set(payload) == {"handoff"}
             and payload["handoff"]["provenance"].get("refinement_text_policy") == POLICY, INVALID)
        return refiner.run(operation, payload, cancelled)

    workers.ports["osm"] = evaluate


def verified_visual_assets(binding):
    """Metadatos y entorno del lote. La apertura de los pesos sigue en el worker autorizado."""
    from scripts import qwen_vl_gb10_supervised as cuda

    code = "PGX_REFINEMENT_NOT_QUALIFIED"
    must(isinstance(binding, dict) and binding.keys() == {
         "checkpoint", "index_sha256", "runtime", "max_views", "assets_sha256"}
         and type(binding["max_views"]) is int and 1 <= binding["max_views"] <= 4
         and isinstance(binding["checkpoint"], str) and valid_sha(binding["assets_sha256"])
         and binding["index_sha256"] == "520b2e05079402e9468a8701d03d1154d14b2599593afb6effa7fb60c1bff070", code)
    rt = binding["runtime"]
    must(isinstance(rt, dict) and rt.keys() == {"python", "artifact_lock", "decoder_seal", "decoder_seal_sha256"}
         and valid_sha(rt["decoder_seal_sha256"]) and all(isinstance(rt[key], str)
         and Path(rt[key]).is_absolute() and ".." not in Path(rt[key]).parts
         for key in ("python", "artifact_lock", "decoder_seal")), code)
    checkpoint = Path(binding["checkpoint"])
    index = checkpoint / "model.safetensors.index.json"
    must(checkpoint.is_absolute() and ".." not in checkpoint.parts and index.is_file()
         and index.resolve(strict=True) == index and file_sha(index) == binding["index_sha256"], code)
    files = cuda.independent_helper().installed_assets(rt)
    must(digest(files) == binding["assets_sha256"], code)
    return checkpoint, rt


def native_visual(workers, binding):
    from backend.atlas_api.dialogue_refinement_native import NativeRefinement

    checkpoint, rt = verified_visual_assets(binding)
    return NativeRefinement(workers, ROOT, None, visual_profile="gb10_ats_joint",
                                 visual_independent_runtime=rt, visual_prefill_mlp_tokens=256,
                                 visual_checkpoint=checkpoint, visual_explicit_cuda_close=True,
                                 strict_worker_status=True)


def attach_visual_batch(workers, profile, port, binding):
    """Selecciona un solo lote en el puerto protegido. No hay adquisición externa."""
    from backend.atlas_api.dialogue_refinement import ExpansionRefinement

    code = "PGX_REFINEMENT_NOT_QUALIFIED"
    must(workers.protected_dispatch and workers.approval is None and workers.lease is None
         and workers.acquisition is not None and workers.acquisition.client is None
         and "vlm-batch" in port.refinement_profiles and port.refinement_packets is not None
         and getattr(workers, "protected_refinement_dispatch", None) == port.refinement, code)
    inference = native_visual(workers, binding)
    refiner = ExpansionRefinement(profile, workers.root, inference, workers.acquisition, allow_network=False,
                                  max_visual_views=binding["max_views"], joint_visual_worker=True)
    must(callable(refiner.cuda_visual_batch), code)
    workers.ports["vlm"] = refiner.run


def require_refiners(channels, variant, *, literal_profile=None):
    """Detecta perfiles ausentes antes de consumir una reserva E0 o presupuesto de observación."""
    from src.tfg_phase0.pgx_supervisor_dispatch import checked_refinement_profiles
    from src.tfg_phase0.pgx_trajectory_scope import REFINEMENT_STAGES

    modules = {**CONTROL_MODULES, **DIALOGUE_MODULES}
    must(variant in modules, INVALID)
    required = {profile for stage, (_, profile) in REFINEMENT_STAGES.items() if modules[variant][stage]}
    if modules[variant]["osm"] and literal_profile is not None:
        # El testimonio literal se evalúa con reglas. No hay un worker F5.3 que autorizar.
        literal_osm_assets(literal_profile)
        required.remove("f53-extraction")
    profiles = checked_refinement_profiles(channels.get("refinement_profiles", []))
    must(required <= profiles and ("vlm-batch" not in required
         or Path(channels.get("refinement_packets", "")).is_absolute()), "PGX_REFINEMENT_NOT_QUALIFIED")
    if modules[variant]["vlm"] and literal_profile is not None:
        verified_visual_assets(channels.get("vlm_assets"))


def plan(scene, profile, config, *, observer, pool_sha256, exclusion_sha256, release, variant="V05"):
    """El emisor y UID 994 calculan la misma sesión sin incluir el permiso en su propia preimagen."""
    must(set(scene) == {"query_id", "description"} and pgx_development_case(scene["query_id"])
         and sha256(scene["description"].encode()).hexdigest() == PGX_DEVELOPMENT_TEXT_SHA256
         and all(valid_sha(x) for x in (pool_sha256, exclusion_sha256, release))
         and len(profile.ids) == 1671 and config["contract"] == "atlas-factorial-pgx-runtime/v1", INVALID)
    require_refiners(config, variant, literal_profile=profile)
    if variant in CONTROL_MODULES:
        must(observer is None, INVALID)
    else:
        must(variant in DIALOGUE_MODULES and isinstance(observer, dict) and valid_sha(observer["sha256"])
             and observer["document_bindings"] == {scene["query_id"]: PGX_DEVELOPMENT_TEXT_SHA256}
             and observer["partition"] == "development_fixture" and observer["custody_only"] is False
             and observer["max_calls"] == 3 and observer["runner_uid"] == 994 and observer["observer_uid"] == 995, INVALID)
    case = dict(location_id=scene["query_id"], description=scene["description"],
                region="centro", description_length="short")
    exterior = runtime.development_dialogue(os.environ, development=True, protected=True)
    must(exterior["dialogue_development_sha256"] == release
         and exterior["dialogue_development_profile"].get("pgx_scope") == "development_only", INVALID)
    identity = dict(**exterior, pgx_session_config_sha256=runtime.session_config_sha256(config),
                    pgx_runtime_config_sha256=digest(config),
                    closed_photo_pool_sha256=pool_sha256, photo_exclusion_sha256=exclusion_sha256)
    if observer is not None:
        identity["observer_sha256"] = observer["sha256"]
    manifest, _ = plan_campaign([case], list(profile.ids), identity, development=True)
    proposal = runtime.propose_sessions(manifest)
    jobs = manifest["jobs"]
    must(len(set(proposal["sessions"].values())) == len(jobs) == 8
         and jobs[0]["variant"] == "D1-O0-V0", INVALID)
    modules = {**CONTROL_MODULES, **DIALOGUE_MODULES}
    must(set(proposal["sessions"]) == set(modules)
         and all(digest(row["modules"]) == digest(dict(qwen=True, ct2l=True, **modules[runtime.VARIANT_LABELS[row["variant"]]]))
                 for row in jobs), INVALID)
    return case, manifest, proposal["sessions"][variant]


def draft_control(template, sid, *, variant, issuer, mounts, release, assets, fixed):
    from scripts.pgx_publish_reserved_operation import native_scope

    must(digest(template) == CONTROL_TEMPLATE and set(assets) == {"qwen", "ct2l"}
         and set(fixed) == {"scene_seal", "custody_receipt", "catalogue", "namespace"}, INVALID)
    document = control_scope(variant, sid, dict(fixed, dialogue_profile=release,
                             native_assets=digest(assets), native_scope="0"*64))
    for kind, spec in document["operation_types"].items():
        must(digest(template["operation_types"][kind]) == digest(spec), INVALID)
    document["fixed_inputs"]["native_scope"] = digest(native_scope(document, issuer, mounts))
    return document


def draft(template, sid, *, issuer, mounts, release, assets, work, fixed, variant="V05"):
    """Genera un borrador v3 para una revisión externa de custodia. No emite permisos."""
    from scripts.pgx_publish_reserved_operation import native_scope
    from src.tfg_phase0.pgx_reviewed_trajectory import propose, validate

    doc = propose(template, release)
    must(variant in DIALOGUE_MODULES, INVALID)
    if variant != "V05":
        doc["variant"] = variant
        doc["fixed_inputs"]["refinement_modules"] = digest(DIALOGUE_MODULES[variant])
    doc["session_id"] = sid
    doc["operation_types"]["panel"].update(photos_min=0, photos_max=10)
    must(set(fixed) == {"observer_manifest", "observer_budget", "closed_photo_pool", "photo_exclusion",
                        "custody_receipt", "scene_seal", "namespace", "catalogue"}
         and all(valid_sha(v) for v in fixed.values()) and Path(work).is_absolute(), INVALID)
    doc["fixed_inputs"].update(**fixed, native_assets=digest(assets), dq_runtime=digest(assets["dq_runtime"]),
                               operator_work=digest(str(work)), native_scope=digest(native_scope(doc, issuer, mounts)))
    validate(doc)
    return doc


def load(directory, name, limit=65536):
    return decode(bounded_file(directory / name, 0, limit=limit))


def opened(directory, *, binding):
    from backend.atlas_api.dialogue_pgx import load_pgx_worker_config
    from src.tfg_phase0.expansion_profile import ExpansionProfile, MADRID_PROFILE_SHA256

    root = directory / "runner"
    data = load(root, "scene.json")
    variant = load(root, "selection.json")["variant"] if (root/"selection.json").exists() else "V05"
    observer = load(root, "observer.json") if variant in DIALOGUE_MODULES else None
    pool = bounded_file(root / "pool.json", 0, limit=2**21)
    metadata = decode(pool)
    release = file_sha(ROOT / "config/dialogue-exterior-development.json")
    os.environ.update(ENVIRONMENT, ATLAS_DEVELOPMENT_DIALOGUE_SHA256=release, ATLAS_DIALOGUE_NATIVE_ROOT=str(ROOT),
                      ATLAS_DQ_COMPACT_HISTORY="true", ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS="256",
                      ATLAS_PRIVATE_PHOTO_EXCLUSION=str(root / "exclusion.json"),
                      ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256=metadata["exclusion_sha256"],
                      ATLAS_EXPANSION_PHOTO_INVENTORY=str(root))
    channels = (load(root, "channels.json") if binding else load_pgx_worker_config(root / "runtime.json")[0])
    profile = ExpansionProfile(ROOT, ROOT / "fases/03_catalogo/perfil-madrid-20261014.json", MADRID_PROFILE_SHA256)
    case, manifest, sid = plan(data, profile, channels, observer=observer, pool_sha256=sha256(pool).hexdigest(),
                               exclusion_sha256=metadata["exclusion_sha256"], release=release, variant=variant)
    return root, channels, profile, pool, observer, case, manifest, sid


def bind(directory):
    from scripts.personal_shared_gpu import probe
    from src.tfg_phase0.pgx_shared_gpu import policy

    must(os.getuid() == os.geteuid() == 0, INVALID)
    root, _, profile, pool, observer, case, manifest, sid = opened(directory, binding=True)
    params = load(directory, "parameters.json")
    baseline, _ = probe()
    must(baseline is not None, "PGX_GPU_BASELINE_INVALID")
    fixed = dict(custody_receipt=params["custody"], scene_seal=file_sha(root / "scene.json"),
                 namespace=runtime.session_namespace(manifest), catalogue=digest(list(profile.ids)))
    kwargs = dict(issuer=params["issuer"], mounts=params["mounts"],
                  release=manifest["runtime"]["dialogue_development_sha256"], assets=params["assets"], fixed=fixed)
    template = load(directory, "template.json")
    if observer is None:
        candidate = draft_control(template, sid, variant=load(root, "selection.json")["variant"], **kwargs)
    else:
        fixed.update(observer_manifest=observer["sha256"], observer_budget=params["budget"],
                     closed_photo_pool=sha256(pool).hexdigest(), photo_exclusion=decode(pool)["exclusion_sha256"])
        candidate = draft(template, sid, work=params["work"], variant=load(root, "selection.json")["variant"]
                          if (root/"selection.json").exists() else "V05", **kwargs)
    return dict(candidate=candidate, policy=policy(baseline), regions=sorted(profile.manifests))


def check_observer(client):
    """Una segunda lectura solo si falló la consulta previa y todavía no hay solicitud."""
    from time import sleep
    from src.tfg_phase0.factorial_observer import ObserverFailure

    for attempt in range(2):
        try:
            must(client._call({"action": "preflight"})["status"] == "ready", "PGX_OBSERVER_NOT_READY")
            return
        except ObserverFailure as exc:
            if attempt or str(exc) != "OBSERVER_BUDGET_UNVERIFIED":
                raise
            sleep(3)


def resume_visual(adapter, port, job, description, sid, marker):
    """Una reapertura tras E0 o E3 solo puede consumir el permiso del mismo lote."""
    from backend.atlas_api.dialogue_workers import StagePending
    from scripts.pgx_session_supply import bound_refinement, checked_submission, local_result, verify_transfer

    variant = runtime.VARIANT_LABELS[job["variant"]]
    modules = {**CONTROL_MODULES, **DIALOGUE_MODULES}[variant]
    pause = dict(session_id=sid, status="awaiting_authorization", stage="vlm")
    must(modules["vlm"] and job["modules"] == dict(qwen=True,ct2l=True,**modules)
         and decode(bounded_file(marker, os.geteuid())) == pause
         and adapter.stop_before_refinement and adapter.window.admits_stage()
         and "vlm-batch" in port.refinement_profiles, INVALID)
    store = adapter.store
    with store.lock:
        state = store.load(sid)
        adapter._check_session(state, sid, description, modules)
        index = 3 if modules["dialogue"] else 0
        must(state["round"] == len(state["turns"]) == index
             and len(state["rankings"]) == len(state["queries"]) == index + 1
             and len(state["panels"]) == index and not {"prefix_reuse","dialogue_continuation"} & state.keys()
             and state["workers"][-1]["operation"]["stage"] == "vlm"
             and state["status"] in {"awaiting_authorization","stopped","completed"}, INVALID)
        verify_transfer(state, dialogue=modules["dialogue"])
        if state["status"] != "completed":
            waiting = state["status"] == "awaiting_authorization"
            worker = state["workers"][-1]
            must(not state.get("final_ranking") and (
                (worker["status"] == "awaiting_authorization" and "terminal" not in worker) if waiting
                else (state["stop_code"] == "WORKER_INTERRUPTED"
                      and store.protected_dispatch_to_resume(state) is worker)), INVALID)
            osm = None
            if modules["osm"]:
                _, osm = local_result(state, index, "osm", dict(handoff=state["refinement_handoff"]))
            scope = bound_refinement(state, "vlm", index, osm=osm)
            request = scope["operation"]
            name = request["operation_id"]+".json"
            if waiting:
                must(state["pending"] == dict(stage="vlm",ready_file=str(port.bindings / name)), INVALID)
            checked_submission(worker, port.submissions / "requests", os.geteuid(), port.authority_sha256)
            try:
                ticket = port._ticket(request, native_binding=scope["native_binding"], handoff_sha256=scope["handoff_sha256"])
            except StagePending as pending:
                must(pending.status == "awaiting_authorization" and pending.approval_scope == scope, INVALID)
                raise CampaignPaused(pause) from None
            # La publicación del refinador es independiente del permiso textual.
            must(ticket["authority_sha256"] != port.authority_sha256 and adapter.window.admits_stage(), INVALID)
            if waiting and not store.resume_waiting(state):
                raise CampaignPaused(pause)
    return adapter.resume(job, description)


def approved_cache(root, pool, seal, directory):
    """El emisor y la sesión materializan la misma selección privada sin red."""
    from scripts.pgx_exterior import closed_cache

    blobs = {x["sha256"]: root / (x["sha256"] + ".jpg") for x in decode(pool)["photos"] if valid_sha(x["sha256"])}
    must(len(blobs) == 64, "PGX_PHOTO_POOL_DIVERGENT")
    return closed_cache(pool, seal, root / "exclusion.json", blobs, directory)[0]


def wait_for_issuer(port, sid, store, seconds):
    """Un veto terminal del emisor cierra también la espera de un permiso posterior."""
    from backend.atlas_api.dialogue_pgx import published_document
    from src.tfg_phase0.factorial_execution import CampaignUnsuccessful

    name = "terminal-veto.json"
    if os.path.lexists(port.bindings / name):
        marker = published_document(port.bindings, name, port.publisher_uid)
        stop = dict(status="TERMINAL_VETO", slot=marker.get("slot"),
                    session_id=sid, permission_sha256=port.authority_sha256)
        must(marker == {**stop, "sha256": digest(stop)} and isinstance(stop["slot"], str)
             and 0 < len(stop["slot"]) <= 32, INVALID)
        # El terminal local de un trabajador todavía activo debe persistirse primero.
        with store.lock:
            if store.load(sid)["status"] in ("awaiting_authorization", "awaiting_question_review", "awaiting_answer"):
                raise CampaignUnsuccessful("failed", "PGX_TERMINAL_VETO", {"session_id": sid, "slot": stop["slot"]})
    sleep(seconds)


def run(directory, work, *, check_only):
    from backend.atlas_api.dialogue_catalogs import ExpansionSessions
    from backend.atlas_api.dialogue_expansion_native import ExpansionWorkers
    from backend.atlas_api.dialogue_handoff import project_expanded_refinement
    from backend.atlas_api.dialogue_pgx import PGXQuestionBinding, build_pgx_worker
    from backend.atlas_api.factorial_adapter import ExecutionWindow, FactorialSessionAdapter
    from src.tfg_phase0.expansion_profile import GALLERY
    from src.tfg_phase0.pgx_observer_session import SessionObserverClient

    must(os.getuid() == os.geteuid() == 994 and work.resolve(strict=True) == work
         and work.stat().st_uid == 994 and not work.stat().st_mode & 0o077, INVALID)
    root, channels, profile, pool, observer, case, manifest, sid = opened(directory, binding=False)
    if observer is not None:
        runtime.validate_development_observer(observer, [case])
    settings = load(root, "session.json")
    variant = settings.get("variant", "V05")
    job, = [j for j in manifest["jobs"] if runtime.VARIANT_LABELS[j["variant"]] == variant]
    must(runtime.propose_sessions(manifest)["sessions"][variant] == sid
         and job["modules"]["dialogue"] is (observer is not None), INVALID)
    must(settings["session_id"] == sid and settings["namespace"] == runtime.session_namespace(manifest)
         and settings["catalogue"] == digest(list(profile.ids)) and settings["work"] == str(work)
         and settings["permission"] == channels["authority_sha256"]
         and (settings.get("socket") is None if observer is None else settings["socket"].startswith("/")), INVALID)
    window = ExecutionWindow(expiry(settings["expires_at"]), 360)
    must(window.admits_stage(), "PGX_TRAJECTORY_WINDOW_EXPIRED")
    approved_cache(root, pool, manifest["runtime"]["closed_photo_pool_sha256"], work / "photos")
    port = build_pgx_worker(channels, profile, work / "submissions")
    port.capture_requests = True
    sessions = work / "sessions"
    workers = ExpansionWorkers(sessions, profile, automatic_approval=False, pgx_worker=port)
    runtime.check_protected_workers(workers, port)
    must(workers.acquisition.client is None, "PGX_PROFILE_DISABLED")
    if job["modules"]["osm"]:
        attach_literal_osm(workers, profile)
    if job["modules"]["vlm"]:
        attach_visual_batch(workers, profile, port, channels["vlm_assets"])
    store = ExpansionSessions(sessions, workers, profile.area, experimental_root=work / "archive",
                              consensus_geometry={GALLERY:profile.cells}, consensus_radius_m=0, reserve_size=50,
                              visual_profile="B_adaptive", visual_minimum=0, admission_policy="general",
                              literal_refinement=True, refinement_handoff=partial(project_expanded_refinement, profile=profile))
    try:
        store.development_review_client = port.client
        store.development_review = dict(review_client=port.client, authority_sha256=port.authority_sha256,
                                        profile_sha256=manifest["runtime"]["dialogue_development_sha256"])
        if observer is None:
            options = dict(text_control=True)
        else:
            client = SessionObserverClient(settings["socket"], observer)
            binding = PGXQuestionBinding(channels["question_envelopes"], publisher_uid=channels["question_publisher_uid"])
            options = dict(observer=client, observer_binding=binding, answer_receipts=work / "observer-receipts",
                           stop_before_refinement=variant != "V05")
        adapter = FactorialSessionAdapter(store, profile, campaign_sha=manifest["sha256"], window=window,
                    session_namespace=runtime.session_namespace(manifest), wait_for_permissions=True,
                    wait=partial(wait_for_issuer, port, sid, store), **options)
        if check_only:
            return dict(checked=True, session_id=sid, model_calls=0)
        from scripts.pgx_session_supply import put
        marker = work / "pending-refinement.json"
        reopening = os.path.lexists(marker)
        if reopening:
            must(job["modules"]["vlm"] and digest(decode(bounded_file(
                 work / "plan.json", os.geteuid(), limit=2**20))) == digest(manifest), INVALID)
        else:
            if observer is not None:
                check_observer(client)
            put(work / "plan.json", manifest, limit=2**20)
        try:
            if reopening:
                result = resume_visual(adapter, port, job, case["description"], sid, marker)
            else:
                result = adapter.execute(job, case["description"])
        except CampaignPaused as pause:
            if (variant in ("V01", "V05") or pause.detail.get("session_id") != sid or pause.detail["status"] != "awaiting_authorization"
                    or not job["modules"]["vlm"] or pause.detail["stage"] != "vlm"):
                raise
            put(marker, pause.detail)
            return dict(session_id=sid, pending_refinement=pause.detail["stage"], variant=variant)
        put(work / "result.json", result, limit=2**24)
        return dict(session_id=sid, result_sha256=digest(result), variant=variant)
    finally:
        store.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--draft", action="store_true")
    mode.add_argument("--check-runner", type=Path)
    mode.add_argument("--run", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    result = bind(args.directory) if args.draft else run(
        args.directory, args.run or args.check_runner, check_only=args.check_runner is not None)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
