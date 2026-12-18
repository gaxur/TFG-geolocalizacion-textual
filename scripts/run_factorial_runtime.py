#!/usr/bin/env python3
"""Fase 5. Planifica, ejecuta o evalúa la campaña con el runtime ordinario."""

import argparse
import asyncio
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from time import sleep
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import tfg_phase0
from src.tfg_phase0 import pgx_purpose as purpose

SOURCE = ROOT.with_name(f"{ROOT.name}-maplibre-pgx")
if purpose.CAMPAIGN or not SOURCE.is_dir():
    SOURCE = ROOT
tfg_phase0.__path__.append(str(SOURCE / "src" / "tfg_phase0"))

from src.tfg_phase0.append_jsonl_checkpoint import checkpoint_writer_lock, finalize_json_atomic
from src.tfg_phase0.dialogue_continuity import PARTIAL_POLICY
from src.tfg_phase0.dialogue_text_blocks import SEGMENTED_UNITS_PROMPT_VERSION
from src.tfg_phase0.development_dialogue_profile import TEXT as EXTERIOR_TEXT, VERSION as EXTERIOR_VERSION
from src.tfg_phase0.expansion_profile import ExpansionProfile
from src.tfg_phase0.dq_recovery_policy import DIRECTED_OBSERVATION_VERSIONS, FLEXIBLE_VERSIONS, VERSIONS as DQ_RECOVERY_POLICIES
from src.tfg_phase0.factorial_observer import (
    PUBLIC_ERRORS,
    PROTOCOL as OBSERVER_PROTOCOL, ObserverFailure, observer_work_timeout, private_read, private_write, validate_public,
)
from src.tfg_phase0.factorial_execution import (
    DEVELOPMENT_BLOCK, PREFIX_REUSE, evaluate_campaign, export_operations, export_report, plan_campaign, read,
    _paths, run_campaign, verify,
)
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion
from src.tfg_phase0.pgx_supervisor_dispatch import digest, valid_sha

VARIANT_LABELS = {
    "D0-O0-V0": "V01", "D0-O1-V0": "V02", "D0-O0-V1": "V03", "D0-O1-V1": "V04",
    "D1-O0-V0": "V05", "D1-O1-V0": "V06", "D1-O0-V1": "V07", "D1-O1-V1": "V08",
}
PAUSED_EXIT = 3
INDEPENDENT_RUNTIMES = (
    ("qwen_text_runtime", "ATLAS_QWEN_TEXT_RUNTIME", "qwen_text_profile", ("gb10_ats", "gb10_ats_contextual")),
    ("dq_pilot_runtime", "ATLAS_DQ_INDEPENDENT_RUNTIME", "dq_pilot_profile", ("gb10_ats_sequential",)),
    ("f53_runtime", "ATLAS_INTERACTIVE_F53_RUNTIME", "f53_profile", ("gb10_ats_static",)),
    ("f53_selector_runtime", "ATLAS_INTERACTIVE_F53_SELECTOR_RUNTIME", "f53_profile", ("gb10_ats_static",)),
    ("vlm_runtime", "ATLAS_INTERACTIVE_VLM_RUNTIME", "vlm_profile", ("gb10_ats_joint",)),
)


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def development_dialogue(environment, *, development, protected):
    """Liga el perfil del ejecutor exterior al manifiesto antes de abrir sesiones."""
    from src.tfg_phase0.development_dialogue_profile import VERSION, read_profile

    if purpose.CAMPAIGN:
        from src.tfg_phase0.pgx_campaign import campaign_dialogue

        if development or environment.get("ATLAS_DQ_RECOVERY_POLICY") != VERSION:
            raise ValueError("La entrega de campaña exige v11 y las 400 sesiones independientes")
        return campaign_dialogue(ROOT, environment, protected=protected)
    if environment.get("ATLAS_DQ_RECOVERY_POLICY") != VERSION:
        return {}
    seal = os.environ.get("ATLAS_DEVELOPMENT_DIALOGUE_SHA256")
    if not development or not protected or not valid_sha(seal):
        raise ValueError("Se requiere el perfil exterior de desarrollo bajo Atlas")
    profile = read_profile(ROOT, expected=seal, environment=environment)
    if profile.get("simulation_only") or profile.get("dispatch_allowed") is False:
        raise ValueError("La copia de simulación no permite el despacho protegido")
    if "ATLAS_EXPANSION_PHOTO_INVENTORY" in environment and profile.get("pgx_scope") == "development_only":
        from scripts.pgx_exterior import EXTERIOR_SHA256

        catalogue = Path(environment["ATLAS_EXPANSION_PHOTO_INVENTORY"]) / "actas-exterior-1412.json"
        if ("MAPILLARY_ACCESS_TOKEN" in os.environ or not valid_sha(environment.get("ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256"))
                or catalogue.resolve(strict=True) != catalogue or checksum(catalogue) != EXTERIOR_SHA256):
            raise ValueError("El panel de desarrollo requiere caché cerrada, exclusiones y actas verificadas")
    return {"dialogue_development_profile": profile, "dialogue_development_sha256": seal}


def exterior_keys():
    if purpose.CAMPAIGN:
        return ("dialogue_campaign_profile", "dialogue_campaign_sha256",
                "closed_photo_pool_sha256", "photo_exclusion_sha256")
    return ("dialogue_development_profile", "dialogue_development_sha256")


def native_environment(config, directory, profile):
    runtime = directory / "native"
    refinement_source = Path(config.get("refinement_source", SOURCE)).resolve(strict=True)
    if not refinement_source.is_dir():
        raise ValueError("La fuente de refinamiento debe ser un directorio")
    if (runtime.resolve() != runtime or any(
            (runtime / name).resolve() != runtime / name for name in ("expanded", "history", "history/sessions"))):
        raise ValueError("El expediente exige almacenes de sesiones propios")
    compact_history = config.get("dq_compact_history", False)
    if type(compact_history) is not bool or (compact_history and config.get("dq_pilot_profile") != "gb10_ats_sequential"):
        raise ValueError("Historial compacto factorial fuera del perfil secuencial")
    question_policy = config.get("dq_recovery_policy")
    if "dq_recovery_policy" in config and (
        question_policy not in DQ_RECOVERY_POLICIES or config.get("dq_pilot_profile") != "gb10_ats_sequential"
    ):
        raise ValueError("Política de recuperación factorial fuera del perfil secuencial")
    continuous_stability = config.get("continuous_stability", False)
    reuse_native_preflight = config.get("reuse_native_preflight", False)
    if (type(continuous_stability) is not bool or type(reuse_native_preflight) is not bool
            or (reuse_native_preflight and not continuous_stability)):
        raise ValueError("Configuración factorial de estabilidad inválida")
    conditioned_f53 = config.get("conditioned_f53", False)
    f53_profile = config.get("f53_profile", "cpu")
    if type(conditioned_f53) is not bool or f53_profile not in ("cpu", "gb10_ats_static"):
        raise ValueError("Configuración factorial de F5.3 inválida")
    if "f53_selector_runtime" in config and not conditioned_f53:
        raise ValueError("El selector semántico requiere el extractor condicionado")
    visual_profile = config.get("vlm_profile", "cpu")
    visual_views = config.get("vlm_max_views", 1)
    visual_close = config.get("vlm_explicit_cuda_close", False)
    if (type(visual_views) is not int or not 1 <= visual_views <= 4
            or (visual_views > 1 and (visual_profile, config["vlm_worker"]) != ("gb10_ats_joint", "joint"))):
        raise ValueError("Presupuesto visual fuera del perfil multivista CUDA calificado")
    if type(visual_close) is not bool or (visual_close and (
        (visual_profile, config["vlm_worker"]) != ("gb10_ats_joint", "joint") or "vlm_runtime" not in config
    )):
        raise ValueError("El cierre explícito VLM requiere el worker conjunto CUDA independiente")
    visual_grounding_env = {}
    if "vlm_grounding_refiner" in config:
        binding = config["vlm_grounding_refiner"]
        if ((visual_profile, config["vlm_worker"]) != ("gb10_ats_joint", "joint")
                or visual_views < 2 or not isinstance(binding, dict) or set(binding) != {"path", "sha256"}):
            raise ValueError("El cotejo factorial requiere el refinador sellado y dos vistas CUDA")
        path = Path(binding["path"]).resolve(strict=True)
        if checksum(path) != binding["sha256"]:
            raise ValueError("La huella del refinador visual factorial no coincide")
        visual_grounding_env = {"ATLAS_INTERACTIVE_VLM_REFINER": str(path),
                                "ATLAS_INTERACTIVE_VLM_REFINER_SHA256": binding["sha256"]}
    text_profile = config.get("qwen_text_profile", "cpu")
    text_prefill = config.get("qwen_text_prefill_mlp_tokens")
    if "qwen_text_prefill_mlp_tokens" in config and (
        type(text_prefill) is not int or text_prefill != 256 or text_profile != "gb10_ats_contextual"
                or "qwen_text_runtime" not in config
    ):
        raise ValueError("Los bloques MLP de Qwen requieren el perfil contextual independiente")
    independent_env = {}
    for key, variable, profile_key, accepted_profiles in INDEPENDENT_RUNTIMES:
        if key in config:
            binding = config[key]
            if (config.get(profile_key) not in accepted_profiles or not isinstance(binding, dict)
                    or set(binding) != {"path", "sha256"}):
                profiles = " o ".join(accepted_profiles)
                raise ValueError(f"{key} requiere el perfil {profiles} y una ruta sellada")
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
        **visual_grounding_env,
        **({"ATLAS_DQ_RECOVERY_POLICY": question_policy} if question_policy else {}),
        "ATLAS_MVP_MODE": "real", "ATLAS_DIALOGUE_NATIVE_ROOT": str(Path(config["native_root"]).resolve(strict=True)),
        "ATLAS_DIALOGUE_ROOT": str(runtime / "history" / "sessions"),
        "ATLAS_DIALOGUE_ADMISSION_POLICY": "general", "ATLAS_DIALOGUE_AUTOMATIC_ABSTENTION": "false",
        "ATLAS_QWEN_TEXT_PROFILE": text_profile,
        **({"ATLAS_QWEN_UNITS_PROMPT": EXTERIOR_TEXT if question_policy == EXTERIOR_VERSION
            else SEGMENTED_UNITS_PROMPT_VERSION} if text_profile == "gb10_ats_contextual" else {}),
        **({"ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS": str(text_prefill)} if text_prefill else {}),
        "ATLAS_DQ_PILOT_PROFILE": config.get("dq_pilot_profile", "cpu"),
        "ATLAS_DQ_COMPACT_HISTORY": str(compact_history).lower(),
        "ATLAS_INTERACTIVE_DIALOGUE_PAUSED": "false",
        **({"ATLAS_CONTINUOUS_STABILITY": "true"} if continuous_stability else {}),
        **({"ATLAS_REUSE_NATIVE_PREFLIGHT": "true"} if reuse_native_preflight else {}),
        "ATLAS_FACTORIAL_STRICT_WORKER_STATUS": "true",
        "ATLAS_DIALOGUE_VISUAL_PROFILE": "B_adaptive",
        "ATLAS_DIALOGUE_VISUAL_MINIMUM": "0" if question_policy == EXTERIOR_VERSION else "9",
        "ATLAS_DIALOGUE_RESERVE_SIZE": "50", "ATLAS_EXPANSION_PROFILE": str(profile.path),
        "ATLAS_EXPANSION_PROFILE_SHA256": profile.seal, "ATLAS_EXPANSION_RUNTIME": str(runtime / "expanded"),
        "ATLAS_EXPANSION_PHOTO_INVENTORY": str(Path(config["photo_inventory"]).resolve(strict=True)),
        "ATLAS_INTERACTIVE_F53_DECODER": str(Path(config["f53_decoder"]).resolve(strict=True)),
        "ATLAS_INTERACTIVE_F53_CONDITIONED": str(conditioned_f53).lower(),
        "ATLAS_INTERACTIVE_F53_PROFILE": f53_profile,
        "ATLAS_INTERACTIVE_REFINEMENT_SOURCE": str(refinement_source),
        "ATLAS_INTERACTIVE_VLM_CHECKPOINT_RUNTIME": str(Path(config["vlm_checkpoint_runtime"]).resolve(strict=True)),
        "ATLAS_INTERACTIVE_VLM_REUSE_VISION_FEATURES": "true",
        "ATLAS_INTERACTIVE_VLM_PROFILE": visual_profile, "ATLAS_INTERACTIVE_VLM_MAX_VIEWS": str(visual_views),
        **({"ATLAS_INTERACTIVE_VLM_EXPLICIT_CUDA_CLOSE": "true"} if visual_close else {}),
        "ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS": str(config["vlm_worker"] == "joint").lower(),
    }


def runtime_identity(config, environment, profile, protocol, observer, directory):
    required = {"native_root", "photo_inventory", "f53_decoder", "vlm_checkpoint_runtime", "vlm_worker"}
    optional = {"photo_exclusion", "refinement_source", "qwen_text_profile", "qwen_text_prefill_mlp_tokens",
                "dq_pilot_profile", "dq_compact_history", "dq_recovery_policy",
                "continuous_stability", "reuse_native_preflight", "conditioned_f53", "f53_profile", "reuse_admitted_prefixes",
                "vlm_profile", "vlm_max_views", "vlm_explicit_cuda_close", "vlm_grounding_refiner",
                *(entry[0] for entry in INDEPENDENT_RUNTIMES)}
    if not required <= config.keys() <= required | optional:
        raise ValueError("Configuración del runtime factorial incompatible")
    if config["vlm_worker"] not in {"separate", "joint"}:
        raise ValueError("Modo de worker visual inválido")
    reuse_prefixes = config.get("reuse_admitted_prefixes", False)
    if type(reuse_prefixes) is not bool:
        raise ValueError("Configuración factorial de reutilización inválida")
    local_files = (
        "backend/atlas_api/main.py", "backend/atlas_api/dialogue_sessions.py", "backend/atlas_api/dialogue_catalogs.py",
        "backend/atlas_api/dialogue_checkpoint.py", "backend/atlas_api/dialogue_interactive_routes.py",
        "backend/atlas_api/dialogue_panel.py", "backend/atlas_api/dialogue_handoff.py",
        "backend/atlas_api/dialogue_expansion_native.py", "backend/atlas_api/dialogue_native.py",
        "backend/atlas_api/dialogue_supervised.py", "backend/atlas_api/dialogue_workers.py",
        "backend/atlas_api/dialogue_interactive.py",
        "backend/atlas_api/dialogue_refinement.py", "backend/atlas_api/dialogue_refinement_native.py",
        "backend/atlas_api/factorial_adapter.py", "scripts/run_factorial_runtime.py",
        "backend/atlas_api/routes/dialogue.py", "src/tfg_phase0/factorial_observer.py",
        "scripts/run_factorial_observer.py", "src/tfg_phase0/interactive_mapillary.py",
        "src/tfg_phase0/interactive_photo_cache.py", "src/tfg_phase0/camera_candidate_spatial.py",
        "src/tfg_phase0/private_photo_exclusion.py", "scripts/dq_gb10_sequential_backend.py",
        "src/tfg_phase0/dq_iterative_context.py", "src/tfg_phase0/dq_recovery_policy.py",
        "src/tfg_phase0/dq_question_admission.py", "src/tfg_phase0/dialogue_text_blocks.py",
        "src/tfg_phase0/dialogue_visual_refinement.py", "src/tfg_phase0/dialogue_visual_candidate_policy.py",
        "src/tfg_phase0/dialogue_continuity.py", "src/tfg_phase0/factorial_execution.py", "src/tfg_phase0/refinement_pipeline.py",
        "src/tfg_phase0/h26_h37_reference_access.py",
        "src/tfg_phase0/osm_geometry_verifier.py", "src/tfg_phase0/osm_candidate_scoring.py",
        "src/tfg_phase0/osm_f53_adapter.py", "src/tfg_phase0/compact_osm_extraction.py",
        "src/tfg_phase0/f53_budgeted_contract.py", "src/tfg_phase0/f53_closure_evidence.py",
        "src/tfg_phase0/f53_self_contained.py", "src/tfg_phase0/f53_literal_grounding.py",
        "src/tfg_phase0/f53_unconfirmed_admission.py", "src/tfg_phase0/dialogue_osm_extraction.py",
        "src/tfg_phase0/f5_geographic_extraction.py", "src/tfg_phase0/hybrid_osm_extraction.py",
        "src/tfg_phase0/literal_observer_location.py", "src/tfg_phase0/expansion_f3.py",
        "src/tfg_phase0/visual_reranking.py",
        "backend/atlas_api/dialogue_cpu_deadline.py",
    )
    if "qwen_text_runtime" in config:
        local_files += ("scripts/qwen_gb10_ats_text.py", "scripts/qwen_gb10_supervised_text.py",
                        "src/tfg_phase0/dialogue_append_admission.py")
    if config.get("qwen_text_profile") == "gb10_ats_contextual":
        local_files += ("src/tfg_phase0/qwen_fidelity_constrained.py", "src/tfg_phase0/qwen_cartographic_normalization.py",
                        "src/tfg_phase0/qwen_cartographic_lexicon.py", "src/tfg_phase0/qwen_grounded_clauses.py",
                        "src/tfg_phase0/dialogue_fidelity_equivalence.py",
                        "src/tfg_phase0/dialogue_fidelity_candidate.py", "src/tfg_phase0/dialogue_observer_position.py",
                        "src/tfg_phase0/dialogue_general_admission_candidate.py", "src/tfg_phase0/dialogue_propositions.py")
    if config.get("continuous_stability"):
        local_files += ("backend/atlas_api/dialogue_passive_window.py", "src/tfg_phase0/pgx_compute_occupancy.py")
    if config.get("conditioned_f53"):
        local_files += ("backend/atlas_api/dialogue_refinement_conditioned.py",
                        "backend/atlas_api/dialogue_refinement_selector_candidate.py",
                        "src/tfg_phase0/f53_hybrid.py", "src/tfg_phase0/f53_literal_plan.py",
                        "src/tfg_phase0/f53_selector_contract.py")
    if config.get("f53_profile") == "gb10_ats_static" and "qwen_text_runtime" not in config:
        local_files += ("scripts/qwen_gb10_ats_text.py", "scripts/qwen_gb10_supervised_text.py")
    if environment.get("ATLAS_INTERACTIVE_VLM_PROFILE") == "gb10_ats_joint":
        local_files += ("scripts/qwen_vl_gb10_ats_joint.py", "scripts/qwen_vl_gb10_supervised.py",
                        "scripts/run_visual_fixture_v4.py")
    if environment.get("ATLAS_INTERACTIVE_VLM_REFINER"):
        local_files += ("backend/atlas_api/dialogue_literal_refinement.py",
                        "src/tfg_phase0/literal_refinement_evidence.py",
                        "src/tfg_phase0/witness_facts.py", "src/tfg_phase0/witness_spatial.py")
    if environment.get("ATLAS_INTERACTIVE_VLM_EXPLICIT_CUDA_CLOSE") == "true":
        local_files += ("scripts/pgx_cuda_context_close.py",)
    if (environment.get("ATLAS_QWEN_TEXT_PROFILE") in {"gb10_ats", "gb10_ats_contextual"}
            or environment.get("ATLAS_INTERACTIVE_F53_PROFILE") == "gb10_ats_static"
            or environment.get("ATLAS_INTERACTIVE_VLM_PROFILE") == "gb10_ats_joint"):
        local_files += ("scripts/run_qwen3_gb10_load_worker.py", "scripts/dq56_host_close.py")
    if any(entry[0] in config for entry in INDEPENDENT_RUNTIMES):
        local_files += ("scripts/f53_independent_runtime.py",)
    refinement_files = (
        "scripts/run_osm_extraction_supervised.py", "src/tfg_phase0/compact_osm_extraction.py",
        "scripts/run_visual_fixture_v4.py", "src/tfg_phase0/qwen_visual_feature_cache.py",
        "src/tfg_phase0/visual_quality_gate.py", "config/visual_quality_gate_v1.json",
    )
    refinement_source = Path(environment["ATLAS_INTERACTIVE_REFINEMENT_SOURCE"])
    photo = Path(environment["ATLAS_EXPANSION_PHOTO_INVENTORY"])
    native = Path(environment["ATLAS_DIALOGUE_NATIVE_ROOT"])
    question_sources = {}
    if environment["ATLAS_DQ_PILOT_PROFILE"] == "gb10_ats_sequential":
        question_sources = {name: checksum(native / name) for name in (
            "research/dq_pilot_flexible_v1.py", "research/dq_pilot_gb10_runtime_v1.py",
            "scripts/run_dq_pilot17_generic_worker.py", "src/tfg_phase0/dq_iterative_context.py",
        )}
        if environment.get("ATLAS_DQ_RECOVERY_POLICY"):
            question_sources["src/tfg_phase0/dq_recovery_policy.py"] = checksum(
                native / "src/tfg_phase0/dq_recovery_policy.py"
            )
        if environment.get("ATLAS_DQ_RECOVERY_POLICY") in DIRECTED_OBSERVATION_VERSIONS:
            relative = "scripts/dq_exact_question_repetition.py"
            question_sources[relative] = checksum(native / relative)
            if question_sources[relative] != checksum(ROOT / relative):
                raise ValueError("El decodificador factorial diverge del perfil DialogueVPR v8")
            local_files += (relative, "backend/atlas_api/dialogue_pgx.py", "scripts/pgx_native_dq.py",
                            "scripts/pgx_publish_question_review.py",
                            "src/tfg_phase0/pgx_supervisor_dispatch.py", "src/tfg_phase0/pgx_supervisor_client.py")
    return {
        "contract": "atlas-ordinary-runtime-factorial/v3", "profile_sha256": profile.seal,
        "observer_sha256": observer["sha256"], "execution_directory": str(directory),
        "variant_labels": VARIANT_LABELS,
        "dq_native_source_sha256": question_sources,
        "protocol_sha256": checksum(protocol), "catalog_identity": profile.area["catalog_identity"],
        "photo_metadata_sha256": {region: checksum(photo / f"{region}-metadata.json") for region in profile.manifests},
        **({"dialogue_continuation_policy": PARTIAL_POLICY}
           if environment.get("ATLAS_DQ_RECOVERY_POLICY") in FLEXIBLE_VERSIONS else {}),
        **({"prefix_reuse": PREFIX_REUSE} if reuse_prefixes else {}),
        "source_sha256": {name: checksum(ROOT / name) for name in local_files},
        "refinement_source_sha256": {name: checksum(refinement_source / name) for name in refinement_files},
        "runtime_environment": {key: value for key, value in environment.items()
                                if key not in {"ATLAS_DIALOGUE_ROOT", "ATLAS_EXPANSION_RUNTIME"}},
    }


def read_approval(path):
    if purpose.CAMPAIGN:
        from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode
        return decode(bounded_file(path, 0))
    return read(path)


def verify_authorization(approval, manifest, config):
    development = manifest.get("contract") == DEVELOPMENT_BLOCK
    contract = "atlas-factorial-development-authorization/v1" if development else "atlas-factorial-campaign-authorization/v1"
    scope = "development_factorial_block" if development else "definitive_factorial"
    qualification = "development_runtime_authorized" if development else "dialogue_runtime_qualified"
    if purpose.CAMPAIGN:
        if (development or manifest["contract"] != "factorial-inference/v1"
                or not valid_sha(approval.get("delegation_sha256"))
                or datetime.fromisoformat(approval["starts_at"]) > datetime.now(timezone.utc)
                or approval.get("profile_sha256") != manifest["runtime"]["dialogue_campaign_sha256"]
                or approval.get("namespace_sha256") != session_namespace(manifest)
                or approval.get("additional_spend_allowed") is not False):
            raise ValueError("Falta la delegación acotada para la campaña exterior")
    if (approval["contract"] != contract
            or approval["approved"] is not True or approval["scope"] != scope
            or approval["manifest_sha256"] != manifest["sha256"]
            or type(approval["maximum_rows"]) is not int or approval["maximum_rows"] != len(manifest["jobs"])
            or type(approval["automatic_retries"]) is not int or approval["automatic_retries"] != 0
            or approval["protocol_sha256"] != manifest["runtime"]["protocol_sha256"]
            or approval.get("observer_sha256") != manifest["runtime"]["observer_sha256"]
            or approval.get("observer_transport_retries_authorized") is not True
            or approval[qualification] is not True
            or approval["vlm_worker"] != config["vlm_worker"]
            or not isinstance(approval["authority"], str) or not approval["authority"].strip()
            or datetime.fromisoformat(approval["expires_at"]) <= datetime.now(timezone.utc)):
        raise ValueError("La campaña no tiene autorización vigente para ese manifiesto y runtime")


def session_config_sha256(config):
    """Identidad de los canales de Atlas antes de solicitar el permiso por sesión."""
    return digest({key: value for key, value in config.items() if key not in {"authority_sha256", "session_authorities"}})


def propose_sessions(manifest):
    """Proyección privada para custodia. No emite tickets ni inicia el bloque."""
    from backend.atlas_api.factorial_adapter import session_id_for

    namespace = session_namespace(manifest)
    jobs = manifest["jobs"]
    if "pgx_batch_config_sha256" in manifest["runtime"]:
        # El ordinal coincide con runs/NNN. Evita incluir textos, ubicaciones o el GT en la propuesta.
        sessions = {f"{i:03d}": session_id_for(namespace, row) for i, row in enumerate(jobs)}
        contract = "atlas-pgx-campaign-proposal/v1"
    elif "pgx_session_config_sha256" in manifest["runtime"] and jobs[0]["variant"] == "D1-O0-V0":
        sessions = {VARIANT_LABELS[row["variant"]]: session_id_for(namespace, row) for row in jobs}
        contract = "atlas-pgx-session-proposal/v1"
    else:
        raise ValueError("Falta la identidad de los canales de la propuesta")
    if len(set(sessions.values())) != len(jobs) or len(jobs) != (8 if manifest["contract"] == DEVELOPMENT_BLOCK else 400):
        raise ValueError("Sesiones factoriales repetidas o incompletas")
    return {"contract": contract, "namespace_sha256": namespace, "sessions": sessions}


def verify_session_permissions(manifest, config):
    """El plan se valida por completo antes de admitir la primera operación."""
    from backend.atlas_api.dialogue_pgx import session_permissions

    runtime = manifest["runtime"]
    proposal = propose_sessions(manifest)
    expected = runtime.get("pgx_session_config_sha256", runtime.get("pgx_batch_config_sha256"))
    permissions = session_permissions(config.get("session_authorities"), config.get("authority_sha256"))
    if (expected != session_config_sha256(config) or set(permissions) != set(proposal["sessions"].values())):
        raise ValueError("Los permisos no cubren exactamente las sesiones propuestas")
    return proposal


def session_namespace(manifest):
    """Evita que el UUID forme parte de su propia preimagen a través del permiso.

    El manifiesto firmado y los recibos de reutilización conservan el sello
    completo, incluida la autoridad. Solo el UUID se obtiene antes de la firma.
    """
    body = verify(manifest)
    runtime = dict(body["runtime"])
    if "pgx_batch_config_sha256" in runtime:
        if (body["contract"] != "factorial-inference/v1" or "pgx_session_config_sha256" in runtime
                or not valid_sha(runtime["pgx_batch_config_sha256"])
                or not valid_sha(runtime.get("pgx_runtime_config_sha256"))
                or any(k.startswith("dialogue_development_") for k in runtime)):
            raise ValueError("La campaña no admite permisos del perfil de desarrollo")
        del runtime["pgx_runtime_config_sha256"]
        return digest({**body, "runtime": runtime})
    if "pgx_session_config_sha256" not in runtime:
        return manifest["sha256"]
    if (body["contract"] != DEVELOPMENT_BLOCK or not valid_sha(runtime["pgx_session_config_sha256"])
            or not valid_sha(runtime.get("pgx_runtime_config_sha256"))
            or not valid_sha(runtime.get("dialogue_development_sha256"))):
        raise ValueError("Identidad exterior incompatible")
    del runtime["pgx_runtime_config_sha256"]
    return digest({**body, "runtime": runtime})


def load_pgx_runtime(path, observer):
    from backend.atlas_api.dialogue_pgx import load_pgx_worker_config

    config, seal = load_pgx_worker_config(path, factorial=True)
    if (observer.get("custody_only") is not False
            or not valid_sha(observer.get("session_binding_sha256"))
            or observer.get("grant_publisher_uid") != config["question_publisher_uid"]):
        raise ValueError("Configuración protegida de Atlas u observador de sesión incompatible")
    return config, seal


def validate_development_observer(manifest, cohort):
    """Exige un expediente de desarrollo y el mismo servicio de permisos de sesión."""
    from src.tfg_phase0.h26_h37_reference_access import ALLOWED_IDS
    from src.tfg_phase0.refinement_pipeline import PGX_DEVELOPMENT_TEXT_SHA256, pgx_development_case
    from src.tfg_phase0.factorial_observer import ACCOUNT_QUOTA_CHECK_SECONDS, OBSERVER_EFFORT, OBSERVER_MODEL

    pgx = len(cohort) == 1 and pgx_development_case(cohort[0]["location_id"])
    if pgx and (os.geteuid() != 994 or manifest["observer_uid"] != 995
                or type(manifest["grant_publisher_uid"]) is not int or manifest["grant_publisher_uid"] != 0
                or manifest["quota_check_timeout_seconds"] != ACCOUNT_QUOTA_CHECK_SECONDS
                or manifest["max_images"] != 1
                or manifest["model"] != OBSERVER_MODEL or manifest["model_reasoning_effort"] != OBSERVER_EFFORT
                or manifest["forced_login_method"] != "chatgpt" or manifest["model_provider"] != "openai"
                or manifest["max_calls"] != 3 or cohort[0]["region"] != "centro"
                or sha256(cohort[0]["description"].encode()).hexdigest() != PGX_DEVELOPMENT_TEXT_SHA256):
        raise ValueError("Perfil o entrada de PGX fuera del alcance de desarrollo")
    if (len(cohort) != 1 or (not pgx and cohort[0]["location_id"] not in ALLOWED_IDS)
            or manifest["protocol"] != OBSERVER_PROTOCOL or manifest["partition"] != "development_fixture"
            or os.geteuid() == 0 or manifest["runner_uid"] != os.geteuid()
            or manifest["observer_uid"] in {0, os.geteuid()} or manifest["documents"] != 1
            or manifest.get("custody_only") is not False or not valid_sha(manifest.get("session_binding_sha256"))
            or type(manifest["max_calls"]) is not int or not 1 <= manifest["max_calls"] <= 6):
        raise ValueError("El bloque requiere un expediente aislado y permisos operativos por sesión")
    case = cohort[0]
    if manifest["document_bindings"] != {case["location_id"]: sha256(case["description"].encode()).hexdigest()}:
        raise ValueError("El texto de desarrollo no coincide con el expediente congelado")


def development_refiners(config, profile, environment):
    """Para el perfil exterior v11, OSM es literal y solo el lote visual usa el supervisor."""
    from scripts import pgx_development_session as session

    assets = config.get("vlm_assets")
    runtime = environment.get("ATLAS_INTERACTIVE_VLM_RUNTIME")
    if (set(config.get("refinement_profiles", ())) != {"vlm-batch"}
            or "retrieval_profile" not in config or not isinstance(assets, dict)
            or not Path(config.get("refinement_packets", "")).is_absolute()
            or environment.get("ATLAS_DQ_RECOVERY_POLICY") != EXTERIOR_VERSION
            or environment.get("ATLAS_INTERACTIVE_VLM_PROFILE") != "gb10_ats_joint"
            or environment.get("ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS") != "true"
            or environment.get("ATLAS_INTERACTIVE_VLM_EXPLICIT_CUDA_CLOSE") != "true"
            or environment.get("ATLAS_INTERACTIVE_VLM_MAX_VIEWS") != str(assets.get("max_views"))
            or environment.get("ATLAS_INTERACTIVE_VLM_REFINER")
            or environment.get("ATLAS_INTERACTIVE_F53_CONDITIONED") != "false"
            or not runtime or checksum(Path(runtime)) != environment.get("ATLAS_INTERACTIVE_VLM_RUNTIME_SHA256")
            or read(Path(runtime)) != assets.get("runtime")):
        raise ValueError("El perfil exterior requiere OSM literal y el lote visual de la sesión")
    session.verified_visual_assets(assets)
    return digest(session.literal_osm_assets(profile))


def pgx_ports(config, profile, directory, observer_socket, manifest, *, literal_osm=False):
    from backend.atlas_api.dialogue_pgx import PGXQuestionBinding, PGXWorkerPort, build_pgx_worker
    from src.tfg_phase0.pgx_observer_session import SessionObserverClient
    if literal_osm:
        if (manifest.get("partition") != purpose.PARTITION or "vlm_assets" not in config
                or set(config.get("refinement_profiles", ())) != {"vlm-batch"}):
            raise ValueError("Canales ajenos al perfil con OSM literal")
    elif set(config.get("refinement_profiles", ())) != set(PGXWorkerPort.refinement_stages.values()):
        raise ValueError("El factorial requiere los puertos protegidos de F5.3 y VLM")
    worker = build_pgx_worker(config, profile, directory / "native" / "pgx-submissions")
    binding = PGXQuestionBinding(config["question_envelopes"], publisher_uid=config["question_publisher_uid"],
                                 authority_for=worker.authority_for if worker.session_authorities is not None else None)
    return SessionObserverClient(observer_socket, manifest), worker, binding


def memory_kills():
    """Un cierre por OOM no se considera una caída recuperable del controlador."""
    group = Path("/proc/self/cgroup").read_text().strip()
    if not group.startswith("0::/") or ".." in Path(group[3:]).parts:
        raise ValueError("No se pudo determinar el cgroup del controlador")
    events = Path("/sys/fs/cgroup") / group[4:] / "memory.events"
    counters = dict(line.split() for line in events.read_text().splitlines())
    return int(counters["oom_kill"])


def recover_completed(directory, manifest, catalog):
    """Un corte tras el último terminal solo necesita la exportación local."""
    total = len(manifest["jobs"])
    _, last = _paths(directory, total - 1)
    if not any(os.path.lexists(p) for p in (last, directory / "completion.json", directory / "operations.json")):
        return None
    report = export_operations(directory, catalog=catalog, expected_manifest=manifest)
    return dict(finished=total, planned=total, new=0, operations_sha256=report["sha256"])


def report_run(result, planned):
    """El estado de proceso no divulga identificadores ni el detalle privado de la pausa."""
    summary = dict(planned=planned, finished=result.get("finished"), new=result["new"])
    if result.get("pending") or result.get("window_closed"):
        reason = (result.get("pending") or {}).get("status")
        known = PUBLIC_ERRORS | {"pgx_dispatch_stopped", "awaiting_execution_window",
                                 "awaiting_observer_grant", "awaiting_authorization",
                                 "OBSERVER_TRANSPORT_ERROR", "OBSERVER_PEER_MISMATCH", "OBSERVER_PROTOCOL_DIVERGENCE"}
        summary.update(status="paused", reason=reason if reason in known else "pending",
                       window_closed=result.get("window_closed", False))
    else:
        summary["status"] = "completed" if result["finished"] == planned else "limit_reached"
        if "operations_sha256" in result:
            summary["operations_sha256"] = result["operations_sha256"]
    print(json.dumps(summary, sort_keys=True), flush=True)
    return PAUSED_EXIT if summary["status"] == "paused" else 0


def supervise_window(args, manifest, window, invoke, *, wait=sleep, kills=memory_kills):
    """Solo reabre el controlador. El hijo reconstruye el plan y concilia los intentos durables."""
    limit = args.verified_approval.get("runner_restart_limit")
    if type(limit) is not int or limit <= 0:
        raise ValueError("Falta delegación para reiniciar el controlador")
    permission = digest(args.verified_approval)
    folder = args.directory / "controller" / permission
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    total = len(manifest["jobs"])

    def started():
        return sum(os.path.lexists(args.directory / "runs" / f"{i:03d}" / "start.json") for i in range(total))

    with checkpoint_writer_lock(args.directory / "controller"):
        identity = folder / "window.json"
        if not identity.exists():
            private_write(identity, {"permission": permission, "manifest": manifest["sha256"],
                                     "maximum_new": args.maximum_new, "initial": started()})
        scope = private_read(identity)
        if (scope["permission"] != permission or scope["manifest"] != manifest["sha256"]
                or scope["maximum_new"] != args.maximum_new):
            raise ValueError("Ventana de recuperación divergente")
        count = len(list(folder.glob("restart-*.json")))
        while window.admits_stage():
            if read_approval(args.approval) != args.verified_approval or read(args.directory / "manifest.json") != manifest:
                raise ValueError("Permiso o manifiesto sustituido durante la ventana")
            verify_authorization(args.verified_approval, manifest, args.verified_config)
            previous = started()
            delta = previous - scope["initial"]
            if delta < 0 or (args.maximum_new is not None and delta > args.maximum_new):
                raise ValueError("Altas incompatibles con la ventana de recuperación")
            open_row = previous > 0 and not _paths(args.directory, previous - 1)[1].exists()
            before = kills()
            code = invoke(None if args.maximum_new is None else args.maximum_new - delta)
            if code in (0, PAUSED_EXIT):
                return code
            # Una salida normal de error, una cancelación, el veto del sistema
            # o el agotamiento del cupo no relanzan el proceso.
            if code not in (-signal.SIGKILL, os.EX_TEMPFAIL) or kills() != before or count >= limit:
                raise RuntimeError(f"Controlador detenido sin reinicio autorizado ({code})")
            # El hijo pudo perderse entre sellar el veto y devolver PAUSED_EXIT.
            # Un terminal anterior a esta invocación ya tuvo su oportunidad de pausa.
            current = started()
            if 0 < current < total and (current > previous or (current == previous and open_row)):
                terminal = _paths(args.directory, current - 1)[1]
                if terminal.exists() and (verify(read(terminal))["error"] or {}).get("dispatch_stopped") is True:
                    return report_run(dict(finished=current, new=current - scope["initial"],
                                           pending={"status": "pgx_dispatch_stopped"}), total)
            if not window.admits_stage():
                break
            count += 1
            private_write(folder / f"restart-{count}.json", {
                "window_sha256": scope["sha256"], "exit": code, "number": count,
                "recorded_at": datetime.now(timezone.utc).isoformat(), "started": started(),
            })
            wait(min(5, max(0, (window.drain_at - window.clock()).total_seconds())))
        raise RuntimeError("Ventana cerrada antes de reabrir el controlador")


def resume_observer_window(directory, manifest, window, *, preflight, authorize, run, maximum_new, wait=sleep):
    """Reabre el transporte autorizado. No crea una segunda fila ni reintenta una generación."""
    retryable = {"OBSERVER_TRANSPORT_ERROR", "OBSERVER_BUDGET_EXHAUSTED",
                 "OBSERVER_BUDGET_UNVERIFIED", "OBSERVER_NOT_READY"}
    total, delay, previous = 0, 2, None
    result = {"pending": {"status": "awaiting_execution_window"}}

    def record(code, seconds):
        nonlocal previous
        path = directory / "observer-waits" / f"{uuid4()}.json"
        event = private_write(path, {"manifest_sha256": manifest["sha256"], "status": code,
                                     "at": datetime.now(timezone.utc).isoformat(),
                                     "wait_seconds": seconds, "previous_sha256": previous})
        previous = event["sha256"]

    while window.admits_stage():
        authorize()
        try:
            preflight()
        except ObserverFailure as error:
            code = str(error)
            if code not in retryable:
                raise
            result = {**result, "pending": {"status": code}}
        else:
            if not window.admits_stage():
                break
            authorize()
            if previous:
                record("OBSERVER_PREFLIGHT_RECOVERED", 0)
            result = run(None if maximum_new is None else maximum_new - total)
            total += result["new"]
            code = (result.get("pending") or {}).get("status")
            if code not in retryable:
                return {**result, "new": total}
        remaining = (window.drain_at - window.clock()).total_seconds()
        if remaining <= 0:
            break
        seconds = min(remaining, 300 if code == "OBSERVER_BUDGET_EXHAUSTED" else delay)
        record(code, seconds)
        wait(seconds)
        delay = min(delay * 2, 60)
    if previous:
        record("WINDOW_CLOSED", 0)
    return {**result, "new": total, "window_closed": True}


def check_protected_workers(workers, port):
    """El supervisor es el único propietario de StageLease durante el despacho PGX."""
    if (workers.approval is not None or workers.lease is not None or not workers.protected_dispatch
            or any(workers.ports.get(stage) is not port for stage in ("text", "retrieval", "question"))
            or (port.refinement_profiles and getattr(workers, "protected_refinement_dispatch", None) != port.refinement)):
        raise ValueError("El montaje factorial no corresponde al puerto protegido de Atlas")


async def execute(args, manifest, cohort, profile, environment, observer, window, *,
                  pgx_worker=None, pgx_observer_binding=None, literal_channels=None):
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
    if pgx_worker is not None:
        # La vigilancia del despacho protegido pertenece al supervisor. El cliente no repite sus sondas.
        environment = {key: value for key, value in environment.items()
                       if key not in {"ATLAS_CONTINUOUS_STABILITY", "ATLAS_REUSE_NATIVE_PREFLIGHT"}}
    for key in ("ATLAS_CONTINUOUS_STABILITY", "ATLAS_REUSE_NATIVE_PREFLIGHT", "ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS",
                "ATLAS_QWEN_UNITS_PROMPT", "ATLAS_DQ_RECOVERY_POLICY", "ATLAS_INTERACTIVE_VLM_EXPLICIT_CUDA_CLOSE",
                "ATLAS_INTERACTIVE_PGX_RUNTIME_CONFIG"):
        if key not in environment:
            os.environ.pop(key, None)
    os.environ.update(environment)
    exterior = development_dialogue(environment, development=args.development_block
                                     and manifest["contract"] == DEVELOPMENT_BLOCK, protected=pgx_worker is not None)
    if exterior != {k: v for k, v in manifest["runtime"].items() if k in exterior_keys()}:
        raise ValueError("El perfil de diálogo cambió después de la autorización")
    if exterior or getattr(pgx_worker, "session_authorities", None) is not None:
        pgx_worker.capture_requests = True
    options = {}
    if literal_channels is not None:
        identity = manifest["runtime"]
        profile_key = exterior_keys()[0]
        scope = "definitive_factorial" if purpose.CAMPAIGN else "development_only"
        config_key = "pgx_batch_config_sha256" if purpose.CAMPAIGN else "pgx_session_config_sha256"
        if (exterior.get(profile_key, {}).get("pgx_scope") != scope
                or session_config_sha256(literal_channels) != identity.get(config_key)
                or literal_channels["authority_sha256"] != pgx_worker.authority_sha256
                or development_refiners(literal_channels, profile, environment) != identity.get("literal_osm_sha256")):
            raise ValueError("Perfil de refinamiento distinto del plan de desarrollo")
        options["pgx_literal_assets"] = literal_channels["vlm_assets"]
        if purpose.CAMPAIGN:
            from src.tfg_phase0.pgx_campaign import load_pool
            verify_session_permissions(manifest, literal_channels)
            load_pool(identity, Path(environment["ATLAS_EXPANSION_RUNTIME"]) / "photos")
    elif purpose.CAMPAIGN:
        raise ValueError("Faltan los canales literales y visuales de campaña")
    app = create_app(poll_dialogue_approvals=False, pgx_worker=pgx_worker, **options)
    async with app.router.lifespan_context(app):
        store = app.state.dialogue.expanded
        acquisition = store.workers.acquisition
        if (store.workers.source != "supervised" or not store.dialogue_available or store.refinement_handoff is None
                or not acquisition or not store.workers.interactive_panel
                or (acquisition.client is None and not acquisition.cache.inventory(VARIANT))):
            raise ValueError("Falta el montaje real del panel o del refinamiento")
        if pgx_worker is not None:
            check_protected_workers(store.workers, pgx_worker)
            if exterior:
                store.development_review_client = pgx_worker.client
                store.development_review = dict(review_client=pgx_worker.client,
                                                profile_sha256=exterior[exterior_keys()[1]],
                                                authority_for=pgx_worker.authority_for)
        adapter = FactorialSessionAdapter(
            store, profile, campaign_sha=manifest["sha256"], observer=observer,
            session_namespace=session_namespace(manifest),
            answer_receipts=args.directory / "observer-receipts", observer_binding=pgx_observer_binding, window=window,
            reuse_prefixes=manifest["runtime"].get("prefix_reuse") == PREFIX_REUSE,
            wait_for_permissions=pgx_worker is not None,
            continuity_policy=manifest["runtime"].get("dialogue_continuation_policy"),
        )
        def run(limit):
            return run_campaign(args.directory, cohort=cohort, catalog=list(profile.ids), runtime=manifest["runtime"],
                                execute=adapter.execute, resume=adapter.resume, maximum_new=limit,
                                admit_new=window.admits_stage, development=manifest["contract"] == DEVELOPMENT_BLOCK)

        if pgx_worker is None:
            return await asyncio.to_thread(run, args.maximum_new)

        def preflight():
            if args.development_block:
                if observer._call({"action": "preflight"})["status"] != "ready":
                    raise ObserverFailure("OBSERVER_NOT_READY")
            else:
                observer.check(cohort)

        def authorize():
            if read_approval(args.approval) != args.verified_approval or read(args.directory / "manifest.json") != manifest:
                raise ValueError("Permiso o manifiesto sustituido durante la ventana")
            verify_authorization(args.verified_approval, manifest, args.verified_config)

        return await asyncio.to_thread(resume_observer_window, args.directory, manifest, window,
                                       preflight=preflight, authorize=authorize, run=run, maximum_new=args.maximum_new)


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
    for name in ("prepare", "run", "propose-sessions"):
        command = commands.add_parser(name, allow_abbrev=False)
        command.add_argument("--cohort", type=Path, required=True)
        command.add_argument("--runtime-config", type=Path, required=True)
        command.add_argument("--protocol", type=Path, required=True)
        command.add_argument("--observer-manifest", type=Path, required=True)
        command.add_argument("--development-block", action="store_true", help="Un solo caso de desarrollo, ocho brazos")
        command.add_argument("--pgx-runtime-config", type=Path)
        if name == "run":
            command.add_argument("--supervise", action="store_true", help="Admite reinicios del proceso expresamente delegados")
            command.add_argument("--approval", type=Path, required=True)
            command.add_argument("--observer-socket", type=Path, required=True)
            command.add_argument("--maximum-new", type=int)
            command.add_argument("--stop-at", required=True, type=datetime.fromisoformat)
            command.add_argument("--drain-seconds", required=True, type=int)
    evaluate = commands.add_parser("evaluate")
    evaluate.add_argument("--references", type=Path, required=True)
    evaluate.add_argument("--output", type=Path, required=True)
    commands.add_parser("export-operations", help="Recupera el cierre y el informe sin lanzar etapas")
    args = parser.parse_args()
    profile = ExpansionProfile(ROOT, args.profile, args.profile_sha256)
    if args.action == "export-operations":
        report = export_operations(args.directory, catalog=list(profile.ids))
        print(report["sha256"])
        return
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
    if args.development_block:
        validate_development_observer(observer_manifest, cohort)
    else:
        validate_public(observer_manifest, cohort)
        if (observer_manifest.get("budget_mode") != "included_only"
                or not valid_sha(observer_manifest.get("projection_sha256"))):
            raise ValueError("Se requiere la proyección textual y el uso incluido de la cuenta")
    if purpose.CAMPAIGN:
        from src.tfg_phase0.pgx_campaign import check_observer
        check_observer(observer_manifest)
        if config.get("reuse_admitted_prefixes", False) is not False:
            raise ValueError("La campaña exterior independiente no admite prefijos heredados")
    runtime = runtime_identity(config, environment, profile, args.protocol, observer_manifest, args.directory)
    runtime.update(development_dialogue(environment, development=args.development_block,
                                        protected=args.pgx_runtime_config is not None))
    pgx_config = None
    proposing = args.action == "propose-sessions"
    if proposing and args.pgx_runtime_config is None:
        raise ValueError("Se requiere la configuración de los canales de Atlas")
    if args.pgx_runtime_config is not None:
        if proposing:
            from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode

            raw = bounded_file(args.pgx_runtime_config, 0)
            pgx_config = decode(raw)
            if (not isinstance(pgx_config, dict) or {"authority_sha256", "session_authorities"} & pgx_config.keys()
                    or pgx_config.get("contract") != "atlas-factorial-pgx-runtime/v1"):
                raise ValueError("El borrador debe describir los canales sin permiso")
            runtime["pgx_runtime_config_sha256"] = sha256(raw).hexdigest()
        else:
            pgx_config, runtime["pgx_runtime_config_sha256"] = load_pgx_runtime(args.pgx_runtime_config, observer_manifest)
        if purpose.CAMPAIGN:
            if not proposing and "session_authorities" not in pgx_config:
                raise ValueError("Se necesita el mapa completo de permisos individuales")
            runtime["pgx_batch_config_sha256"] = session_config_sha256(pgx_config)
            runtime["literal_osm_sha256"] = development_refiners(pgx_config, profile, environment)
        elif runtime.get("dialogue_development_profile", {}).get("pgx_scope") == "development_only":
            runtime["pgx_session_config_sha256"] = session_config_sha256(pgx_config)
            runtime["literal_osm_sha256"] = development_refiners(pgx_config, profile, environment)
        elif not args.development_block and (proposing or "session_authorities" in pgx_config):
            runtime["pgx_batch_config_sha256"] = session_config_sha256(pgx_config)
        runtime["pgx_source_sha256"] = {name: checksum(ROOT / name) for name in (
            "scripts/run_pgx_session_observer.py", "scripts/run_development_scene_observer.py",
            "scripts/pgx_verify_observer_egress.py", "scripts/inspect_codex_observer_quota.py",
            "scripts/pgx_publish_reserved_operation.py", "src/tfg_phase0/pgx_operational_registry.py",
            "src/tfg_phase0/pgx_derived_ledger.py", "src/tfg_phase0/pgx_observer_dispatch.py",
            "backend/atlas_api/dialogue_pgx.py", "backend/atlas_api/dialogue_pgx_projection.py",
            "backend/atlas_api/dialogue_workers.py", "src/tfg_phase0/pgx_supervisor_client.py",
            "src/tfg_phase0/pgx_supervisor_dispatch.py", "src/tfg_phase0/pgx_observer_session.py",
            "src/tfg_phase0/factorial_observer_receipts.py", "src/tfg_phase0/observer_custody_review.py",
            "src/tfg_phase0/pgx_reviewed_trajectory.py", "src/tfg_phase0/development_review_authority.py",
            "src/tfg_phase0/development_dialogue_profile.py", "scripts/pgx_publish_question_review.py",
            "scripts/pgx_review_producer.py",
        )}
    manifest, _ = plan_campaign(cohort, list(profile.ids), runtime, development=args.development_block)
    if proposing:
        proposal = propose_sessions(manifest)
        with checkpoint_writer_lock(args.directory / "campaign"):
            finalize_json_atomic(output_path=args.directory / "sessions.json", document=proposal)
            if purpose.CAMPAIGN:
                finalize_json_atomic(output_path=args.directory / "proposal.json", document=manifest)
        print(proposal["namespace_sha256"])
        return
    if pgx_config is not None and "session_authorities" in pgx_config:
        proposal = verify_session_permissions(manifest, pgx_config)
    elif "pgx_session_config_sha256" in runtime:
        proposal = propose_sessions(manifest)
    else:
        proposal = None
    if proposal is None and os.path.lexists(args.directory / "sessions.json"):
        raise ValueError("La propuesta existente requiere los permisos de sus sesiones")
    if proposal is not None and read(args.directory / "sessions.json") != proposal:
        raise ValueError("Los canales o las sesiones cambiaron después de la propuesta")
    if args.action == "prepare":
        with checkpoint_writer_lock(args.directory / "campaign"):
            finalize_json_atomic(output_path=args.directory / "manifest.json", document=manifest)
        print(manifest["sha256"])
        return
    if (manifest != read(args.directory / "manifest.json")
            or (args.maximum_new is not None and not 0 <= args.maximum_new <= len(manifest["jobs"]))):
        raise ValueError("El plan aprobado o el límite de nuevas filas no coincide")
    if pgx_config is None or "retrieval_profile" not in pgx_config:
        raise ValueError("La campaña requiere el despacho protegido Atlas con CrossText2Loc CPU FP32 de cuatro hilos")
    from backend.atlas_api.factorial_adapter import ExecutionWindow

    if not (environment.get("ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256")
            and environment["ATLAS_DQ_PILOT_PROFILE"] == "gb10_ats_sequential"
            and runtime.get("dialogue_continuation_policy") == PARTIAL_POLICY):
        raise ValueError("La ejecución factorial exige el filtro global sellado, DQ-Pilot secuencial y la política de continuidad")
    approval = read_approval(args.approval)
    verify_authorization(approval, manifest, config)
    args.verified_approval, args.verified_config = approval, config
    window = ExecutionWindow(args.stop_at, args.drain_seconds)
    if window.stop_at > datetime.fromisoformat(approval["expires_at"]):
        raise ValueError("La ventana nocturna excede la autorización de la campaña")
    observer_drain = observer_work_timeout(observer_manifest) + 30
    native_drain = pgx_config["timeout_seconds"]
    if args.drain_seconds < max(observer_drain, native_drain):
        raise ValueError("El margen de cierre debe cubrir los límites del observador y del supervisor PGX")
    total = len(manifest["jobs"])
    closed = recover_completed(args.directory, manifest, list(profile.ids))
    if closed is not None:
        return report_run(closed, total)
    if not window.admits_stage():
        return report_run(dict(new=0, pending={"status": "awaiting_execution_window"}, window_closed=True), total)
    if args.supervise:
        def invoke(limit):
            argv = [value for value in sys.argv[1:] if value != "--supervise"]
            if limit is not None:
                argv += ["--maximum-new", str(limit)]
            return subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), *argv]).returncode

        return supervise_window(args, manifest, window, invoke)
    literal_osm = "literal_osm_sha256" in runtime
    observer, pgx_worker, pgx_binding = pgx_ports(
        pgx_config, profile, args.directory, args.observer_socket, observer_manifest,
        literal_osm=literal_osm,
    )
    with checkpoint_writer_lock(args.directory / "runtime"):
        result = asyncio.run(execute(args, manifest, cohort, profile, environment, observer, window,
                                     pgx_worker=pgx_worker, pgx_observer_binding=pgx_binding,
                                     literal_channels=pgx_config if literal_osm else None))
        return report_run(result, total)


if __name__ == "__main__":
    raise SystemExit(main())
