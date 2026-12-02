#!/usr/bin/env python3
"""Fase 5. Planifica, ejecuta o evalúa la campaña con el runtime ordinario."""

import argparse
import asyncio
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import tfg_phase0

SOURCE = ROOT.with_name(f"{ROOT.name}-maplibre-pgx")
tfg_phase0.__path__.append(str(SOURCE / "src" / "tfg_phase0"))

from src.tfg_phase0.append_jsonl_checkpoint import checkpoint_writer_lock, finalize_json_atomic
from src.tfg_phase0.expansion_profile import ExpansionProfile
from src.tfg_phase0.factorial_observer import ObserverClient, private_read, validate_public
from src.tfg_phase0.factorial_execution import evaluate_campaign, export_report, plan_campaign, read, run_campaign, verify
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion

VARIANT_LABELS = {
    "D0-O0-V0": "V01", "D0-O1-V0": "V02", "D0-O0-V1": "V03", "D0-O1-V1": "V04",
    "D1-O0-V0": "V05", "D1-O1-V0": "V06", "D1-O0-V1": "V07", "D1-O1-V1": "V08",
}
INDEPENDENT_RUNTIMES = (
    ("qwen_text_runtime", "ATLAS_QWEN_TEXT_RUNTIME", "qwen_text_profile", "gb10_ats"),
    ("dq_pilot_runtime", "ATLAS_DQ_INDEPENDENT_RUNTIME", "dq_pilot_profile", "gb10_ats_sequential"),
    ("vlm_runtime", "ATLAS_INTERACTIVE_VLM_RUNTIME", "vlm_profile", "gb10_ats_joint"),
)


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def native_environment(config, directory, profile):
    runtime = directory / "native"
    if (runtime.resolve() != runtime or any(
            (runtime / name).resolve() != runtime / name for name in ("expanded", "history", "history/sessions"))):
        raise ValueError("El expediente exige almacenes de sesiones propios")
    compact_history = config.get("dq_compact_history", False)
    if type(compact_history) is not bool or (compact_history and config.get("dq_pilot_profile") != "gb10_ats_sequential"):
        raise ValueError("Historial compacto factorial fuera del perfil secuencial")
    visual_profile = config.get("vlm_profile", "cpu")
    visual_views = config.get("vlm_max_views", 1)
    if (type(visual_views) is not int or not 1 <= visual_views <= 4
            or (visual_views > 1 and (visual_profile, config["vlm_worker"]) != ("gb10_ats_joint", "joint"))):
        raise ValueError("Presupuesto visual fuera del perfil multivista CUDA calificado")
    text_profile = config.get("qwen_text_profile", "cpu")
    independent_env = {}
    for key, variable, profile_key, required_profile in INDEPENDENT_RUNTIMES:
        if key in config:
            binding = config[key]
            if (config.get(profile_key) != required_profile or not isinstance(binding, dict)
                    or set(binding) != {"path", "sha256"}):
                raise ValueError(f"{key} requiere el perfil {required_profile} y una ruta sellada")
            path = Path(binding["path"]).resolve(strict=True)
            if checksum(path) != binding["sha256"]:
                raise ValueError(f"La huella del entorno {key} no coincide")
            independent_env.update({variable: str(path), variable + "_SHA256": binding["sha256"]})
    if "vlm_runtime" in config and config["vlm_worker"] != "joint":
        raise ValueError("El entorno VLM independiente requiere el worker conjunto")
    exclusions = config.get("photo_exclusion")
    exclusion_env = {}
    if exclusions is not None:
        if not isinstance(exclusions, dict) or set(exclusions) != {"path", "sha256"}:
            raise ValueError("Configuración de la exclusión global incompatible")
        path = Path(exclusions["path"]).resolve(strict=True)
        policy = PhotoExclusion.load(path, exclusions["sha256"])
        exclusion_env = {"ATLAS_PRIVATE_PHOTO_EXCLUSION": str(path), "ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256": policy.seal}
    return {
        **exclusion_env,
        **independent_env,
        "ATLAS_MVP_MODE": "real", "ATLAS_DIALOGUE_NATIVE_ROOT": str(Path(config["native_root"]).resolve(strict=True)),
        "ATLAS_DIALOGUE_ROOT": str(runtime / "history" / "sessions"),
        "ATLAS_DIALOGUE_ADMISSION_POLICY": "general", "ATLAS_DIALOGUE_AUTOMATIC_ABSTENTION": "false",
        "ATLAS_QWEN_TEXT_PROFILE": text_profile,
        "ATLAS_DQ_PILOT_PROFILE": config.get("dq_pilot_profile", "cpu"),
        "ATLAS_DQ_COMPACT_HISTORY": str(compact_history).lower(),
        "ATLAS_FACTORIAL_STRICT_WORKER_STATUS": "true",
        "ATLAS_DIALOGUE_VISUAL_PROFILE": "B_adaptive", "ATLAS_DIALOGUE_VISUAL_MINIMUM": "9",
        "ATLAS_DIALOGUE_RESERVE_SIZE": "50", "ATLAS_EXPANSION_PROFILE": str(profile.path),
        "ATLAS_EXPANSION_PROFILE_SHA256": profile.seal, "ATLAS_EXPANSION_RUNTIME": str(runtime / "expanded"),
        "ATLAS_EXPANSION_PHOTO_INVENTORY": str(Path(config["photo_inventory"]).resolve(strict=True)),
        "ATLAS_INTERACTIVE_F53_DECODER": str(Path(config["f53_decoder"]).resolve(strict=True)),
        "ATLAS_INTERACTIVE_REFINEMENT_SOURCE": str(SOURCE),
        "ATLAS_INTERACTIVE_VLM_CHECKPOINT_RUNTIME": str(Path(config["vlm_checkpoint_runtime"]).resolve(strict=True)),
        "ATLAS_INTERACTIVE_VLM_REUSE_VISION_FEATURES": "true",
        "ATLAS_INTERACTIVE_VLM_PROFILE": visual_profile, "ATLAS_INTERACTIVE_VLM_MAX_VIEWS": str(visual_views),
        "ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS": str(config["vlm_worker"] == "joint").lower(),
    }


def runtime_identity(config, environment, profile, protocol, observer, directory):
    required = {"native_root", "photo_inventory", "f53_decoder", "vlm_checkpoint_runtime", "vlm_worker"}
    optional = {"photo_exclusion", "qwen_text_profile", "dq_pilot_profile", "dq_compact_history",
                "vlm_profile", "vlm_max_views", *(entry[0] for entry in INDEPENDENT_RUNTIMES)}
    if not required <= config.keys() <= required | optional:
        raise ValueError("Configuración del runtime factorial incompatible")
    if config["vlm_worker"] not in {"separate", "joint"}:
        raise ValueError("Modo de worker visual inválido")
    local_files = (
        "backend/atlas_api/main.py", "backend/atlas_api/dialogue_sessions.py", "backend/atlas_api/dialogue_catalogs.py",
        "backend/atlas_api/dialogue_panel.py", "backend/atlas_api/dialogue_handoff.py",
        "backend/atlas_api/dialogue_expansion_native.py", "backend/atlas_api/dialogue_native.py",
        "backend/atlas_api/dialogue_refinement.py", "backend/atlas_api/dialogue_refinement_native.py",
        "backend/atlas_api/factorial_adapter.py", "scripts/run_factorial_runtime.py",
        "backend/atlas_api/routes/dialogue.py", "src/tfg_phase0/factorial_observer.py",
        "scripts/run_factorial_observer.py", "src/tfg_phase0/interactive_mapillary.py",
        "src/tfg_phase0/private_photo_exclusion.py", "scripts/dq_gb10_sequential_backend.py",
        "src/tfg_phase0/dq_iterative_context.py",
        "backend/atlas_api/dialogue_cpu_deadline.py",
    )
    if "qwen_text_runtime" in config:
        local_files += ("scripts/qwen_gb10_ats_text.py", "scripts/qwen_gb10_supervised_text.py",
                        "src/tfg_phase0/dialogue_append_admission.py", "src/tfg_phase0/dialogue_text_blocks.py")
    if "vlm_runtime" in config:
        local_files += ("scripts/qwen_vl_gb10_ats_joint.py", "scripts/qwen_vl_gb10_supervised.py")
    if any(entry[0] in config for entry in INDEPENDENT_RUNTIMES):
        local_files += ("scripts/f53_independent_runtime.py",)
    pgx_files = (
        "src/tfg_phase0/factorial_execution.py", "src/tfg_phase0/refinement_pipeline.py",
        "scripts/run_visual_fixture_v4.py", "src/tfg_phase0/qwen_visual_feature_cache.py",
    )
    photo = Path(environment["ATLAS_EXPANSION_PHOTO_INVENTORY"])
    native = Path(environment["ATLAS_DIALOGUE_NATIVE_ROOT"])
    question_sources = {}
    if environment["ATLAS_DQ_PILOT_PROFILE"] == "gb10_ats_sequential":
        question_sources = {name: checksum(native / name) for name in (
            "research/dq_pilot_flexible_v1.py", "research/dq_pilot_gb10_runtime_v1.py",
            "scripts/run_dq_pilot17_generic_worker.py", "src/tfg_phase0/dq_iterative_context.py",
        )}
    return {
        "contract": "atlas-ordinary-runtime-factorial/v2", "profile_sha256": profile.seal,
        "observer_sha256": observer["sha256"], "execution_directory": str(directory),
        "variant_labels": VARIANT_LABELS,
        "dq_native_source_sha256": question_sources,
        "protocol_sha256": checksum(protocol), "catalog_identity": profile.area["catalog_identity"],
        "photo_metadata_sha256": {region: checksum(photo / f"{region}-metadata.json") for region in profile.manifests},
        "source_sha256": {name: checksum(root / name)
                          for root, names in ((ROOT, local_files), (SOURCE, pgx_files)) for name in names},
        "runtime_environment": {key: value for key, value in environment.items()
                                if key not in {"ATLAS_DIALOGUE_ROOT", "ATLAS_EXPANSION_RUNTIME"}},
    }


def verify_authorization(approval, manifest, config):
    if (approval["contract"] != "atlas-factorial-campaign-authorization/v1"
            or approval["approved"] is not True or approval["scope"] != "definitive_factorial"
            or approval["manifest_sha256"] != manifest["sha256"]
            or approval["maximum_rows"] != len(manifest["jobs"]) or approval["automatic_retries"] != 0
            or approval["protocol_sha256"] != manifest["runtime"]["protocol_sha256"]
            or approval.get("observer_sha256") != manifest["runtime"]["observer_sha256"]
            or approval.get("observer_transport_retries_authorized") is not True
            or approval["dialogue_runtime_qualified"] is not True
            or approval["vlm_worker"] != config["vlm_worker"]
            or not isinstance(approval["authority"], str) or not approval["authority"].strip()
            or datetime.fromisoformat(approval["expires_at"]) <= datetime.now(timezone.utc)):
        raise ValueError("La campaña no tiene autorización vigente para ese manifiesto y runtime")


async def execute(args, manifest, cohort, profile, environment, observer, window, *,
                  pgx_worker=None, pgx_observer_binding=None):
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter
    from backend.atlas_api.main import create_app
    from src.tfg_phase0.interactive_mapillary import VARIANT

    if (pgx_worker is None) != (pgx_observer_binding is None):
        raise ValueError("El factorial PGX requiere los puertos de despacho y de observador de sesión")
    if pgx_worker is not None:
        from src.tfg_phase0.pgx_observer_session import SessionObserverClient

        if not isinstance(observer, SessionObserverClient) or observer.manifest.get("custody_only") is not False:
            raise ValueError("El factorial PGX requiere un observador operativo ligado a sesión")

    # La sesión usa el mismo montaje de FastAPI, en almacenes exclusivos del expediente.
    for _, variable, _, _ in INDEPENDENT_RUNTIMES:
        for key in (variable, variable + "_SHA256"):
            if key not in environment:
                os.environ.pop(key, None)
    os.environ.update(environment)
    app = create_app(poll_dialogue_approvals=False)
    async with app.router.lifespan_context(app):
        store = app.state.dialogue.expanded
        acquisition = store.workers.acquisition
        if (store.workers.source != "supervised" or store.refinement_handoff is None
                or not acquisition or not store.workers.interactive_panel
                or (acquisition.client is None and not acquisition.cache.inventory(VARIANT))):
            raise ValueError("Falta el montaje real del panel o del refinamiento")
        if pgx_worker is not None:
            store.workers.ports.update({stage: pgx_worker for stage in ("text", "retrieval", "question")})
        adapter = FactorialSessionAdapter(
            store, profile, campaign_sha=manifest["sha256"], observer=observer,
            answer_receipts=args.directory / "observer-receipts", observer_binding=pgx_observer_binding, window=window,
        )
        return await asyncio.to_thread(
            run_campaign, args.directory, cohort=cohort, catalog=list(profile.ids), runtime=manifest["runtime"],
            execute=adapter.execute, resume=adapter.resume, maximum_new=args.maximum_new, admit_new=window.admits_stage,
        )


def authorized_references(path, directory, profile):
    from src.tfg_phase0.config import load_region_config
    from src.tfg_phase0.f3_inputs import load_verified_catalog
    from src.tfg_phase0.f4_evaluation import assign_reference

    # El evaluador invoca esta función después de comprobar el cierre y cada fila.
    manifest = read(directory / "manifest.json")
    closure = read(directory / "completion.json")
    data = read(path)
    verify(manifest)
    verify(closure)
    verify(data)
    if (data["contract"] != "atlas-factorial-references/v1" or data["partition"] != "independent_evaluation"
            or data["manifest_sha256"] != manifest["sha256"] or data["completion_sha256"] != closure["sha256"]
            or data["authorized_for_evaluation"] is not True):
        raise ValueError("El sidecar no está autorizado para la campaña sellada")
    locations = {job["location_id"]: job for job in manifest["jobs"]}
    catalogs = {region: load_verified_catalog(paths["f1"], load_region_config(paths["config"]))
                for region, paths in profile.manifests.items()}
    centers = {c.candidate_id: (c.latitude, c.longitude) for cat in catalogs.values() for c in cat.candidates}
    statuses = {"boundary_ambiguous": "boundary", "accuracy_insufficient": "insufficient_precision"}
    references = {}
    for location, entry in data["references"].items():
        job = locations[location]
        source = entry["observer_reference"]
        if (entry["description_sha256"] != job["description_sha256"] or entry["region"] != job["region"]
                or source["status"] != "verified" or source["crs"] != "EPSG:4326"
                or not source["evidence"] or not source["validation_method"]
                or type(source["reported_accuracy_m"]) not in (int, float)
                or not 0 < source["reported_accuracy_m"] <= 25):
            raise ValueError("Referencia humana fuera del protocolo o de su pareja sellada")
        assignment = assign_reference(source["latitude"], source["longitude"], catalogs[job["region"]],
                                      reported_accuracy_m=source["reported_accuracy_m"])
        if assignment["status"] == "outside_region":
            raise ValueError("Referencia fuera de la región declarada")
        references[location] = {
            "latitude": source["latitude"], "longitude": source["longitude"],
            "candidate_id": assignment.get("candidate_id"),
            "assignment_status": statuses.get(assignment["status"], assignment["status"]),
        }
    return references, centers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=lambda path: Path(path).resolve())
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--profile-sha256", required=True)
    commands = parser.add_subparsers(dest="action", required=True)
    for name in ("prepare", "run"):
        command = commands.add_parser(name)
        command.add_argument("--cohort", type=Path, required=True)
        command.add_argument("--runtime-config", type=Path, required=True)
        command.add_argument("--protocol", type=Path, required=True)
        command.add_argument("--observer-manifest", type=Path, required=True)
        if name == "run":
            command.add_argument("--approval", type=Path, required=True)
            command.add_argument("--observer-socket", type=Path, required=True)
            command.add_argument("--maximum-new", type=int)
            command.add_argument("--stop-at", required=True, type=datetime.fromisoformat)
            command.add_argument("--drain-seconds", required=True, type=int)
    evaluate = commands.add_parser("evaluate")
    evaluate.add_argument("--references", type=Path, required=True)
    evaluate.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    profile = ExpansionProfile(ROOT, args.profile, args.profile_sha256)
    if args.action == "evaluate":
        report = evaluate_campaign(
            args.directory, catalog=list(profile.ids),
            load_references=lambda: authorized_references(args.references, args.directory, profile),
        )
        args.output.mkdir(parents=True)
        export_report(args.output, report)
        return
    cohort = read(args.cohort)
    config = read(args.runtime_config)
    environment = native_environment(config, args.directory, profile)
    observer_manifest = private_read(args.observer_manifest)
    validate_public(observer_manifest, cohort)
    runtime = runtime_identity(config, environment, profile, args.protocol, observer_manifest, args.directory)
    manifest, _ = plan_campaign(cohort, list(profile.ids), runtime)
    if args.action == "prepare":
        finalize_json_atomic(output_path=args.directory / "manifest.json", document=manifest)
        print(manifest["sha256"])
        return
    if (manifest != read(args.directory / "manifest.json")
            or (args.maximum_new is not None and not 0 <= args.maximum_new <= len(manifest["jobs"]))):
        raise ValueError("El plan aprobado o el límite de nuevas filas no coincide")
    from backend.atlas_api.factorial_adapter import ExecutionWindow

    if not (environment.get("ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256")
            and environment["ATLAS_DQ_PILOT_PROFILE"] == "gb10_ats_sequential"):
        raise ValueError("La ejecución factorial exige el filtro global sellado y DQ-Pilot secuencial")
    approval = read(args.approval)
    verify_authorization(approval, manifest, config)
    window = ExecutionWindow(args.stop_at, args.drain_seconds)
    if window.stop_at > datetime.fromisoformat(approval["expires_at"]):
        raise ValueError("La ventana nocturna excede la autorización de la campaña")
    if args.drain_seconds < observer_manifest["timeout_seconds"] + 30:
        raise ValueError("El margen de cierre debe cubrir el timeout del observador y su transporte")
    observer = ObserverClient(args.observer_socket, observer_manifest)
    with checkpoint_writer_lock(args.directory / "runtime"):
        observer.check(cohort)
        print(asyncio.run(execute(args, manifest, cohort, profile, environment, observer, window)))


if __name__ == "__main__":
    main()
