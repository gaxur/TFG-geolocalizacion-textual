"""Copia exterior independiente. El permiso de ejecución se comprueba por separado."""
from hashlib import sha256
import os
from pathlib import Path

from . import pgx_purpose as purpose
from .development_dialogue_profile import ENVIRONMENT, file_sha
from .pgx_supervisor_dispatch import bounded_file, decode, digest, must, valid_sha

PARENT = "3d018f8869445d74907b5736c1a200baa5bd64a1a3358edaa4f10b2b48f5c962"
PROFILE = "config/dialogue-exterior-campaign.json"
ORIGIN = "config/parent-exterior.json"
CONTRACT = "factorial-exterior-campaign/v1"
SCOPE = "definitive_factorial"
VARIABLE = "ATLAS_CAMPAIGN_DIALOGUE_SHA256"
BINDING = "src/tfg_phase0/pgx_purpose.py"
# La copia parte del controlador, la política DQ, el productor local y los pesos
# de referencia. Los cambios de interfaces quedan enumerados y sellados.
OVERLAY = (
    "src/tfg_phase0/factorial_execution.py",
    "scripts/run_factorial_runtime.py", "scripts/run_factorial_observer.py",
    "scripts/pgx_publish_reserved_operation.py", "scripts/pgx_review_producer.py",
    "scripts/pgx_session_supply.py", "scripts/prepare_pgx_text_scope.py",
    "src/tfg_phase0/pgx_operational_registry.py", "scripts/pgx_native_qwen.py",
    "scripts/pgx_supervisor_service.py", "scripts/pgx_campaign_supply.py",
    "src/tfg_phase0/pgx_observer_session.py", "src/tfg_phase0/observer_custody_review.py",
    "src/tfg_phase0/pgx_campaign.py", "src/tfg_phase0/pgx_observer_dispatch.py",
    "src/tfg_phase0/pgx_reviewed_trajectory.py", "src/tfg_phase0/pgx_trajectory_scope.py",
    "src/tfg_phase0/pgx_shared_gpu.py", "src/tfg_phase0/development_review_authority.py",
    "src/tfg_phase0/development_trajectory_receipts.py", "src/tfg_phase0/pgx_supervisor_broker.py",
)
ADAPTED = ("backend/atlas_api/dialogue_sessions.py", "scripts/pgx_exterior.py")


def profile_document(parent, files):
    return {**parent, "contract": CONTRACT, "name": "exterior-v11-factorial",
            "pgx_scope": SCOPE, "parent_sha256": PARENT, "development_only": False,
            "campaign_authorized": False, "separate_approval_required": True, "files": files}


def read_campaign_profile(root, *, expected, environment):
    """Exige la receta completa. Ni el perfil padre ni su variable habilitan la copia."""
    root = Path(root).resolve(strict=True)
    origin, path = root / ORIGIN, root / PROFILE
    if (not purpose.CAMPAIGN or not valid_sha(expected) or origin.resolve(strict=True) != origin
            or path.resolve(strict=True) != path or "ATLAS_DEVELOPMENT_DIALOGUE_SHA256" in os.environ
            or any(environment.get(k) != v for k, v in ENVIRONMENT.items())):
        raise ValueError("Se requiere la entrega de campaña aislada y su perfil exterior")
    raw, prior = path.read_bytes(), origin.read_bytes()
    if sha256(raw).hexdigest() != expected or sha256(prior).hexdigest() != PARENT:
        raise ValueError("Sello de entrega o antecedente de campaña divergente")
    profile, parent = decode(raw), decode(prior)
    files = profile["files"]
    changed = {*OVERLAY, *ADAPTED, BINDING}
    if (digest(profile) != digest(profile_document(parent, files))
            or set(files) != parent["files"].keys() | changed
            or any(files[k] != v for k, v in parent["files"].items() if k not in changed)):
        raise ValueError("El perfil no conserva los componentes del exterior v11")
    for name, seal in {**files, **parent["pgx_dq_files"], **parent["pgx_osm_files"]}.items():
        target = root / name
        if target.resolve(strict=True) != target or not target.is_file() or file_sha(target) != seal:
            raise ValueError(f"Fuente de campaña divergente en {name}")
    return profile


def check_inventory(directory):
    """El único inventario admisible procede de los objetos de la caché cerrada."""
    from .expansion_profile import REGIONS

    for region in REGIONS:
        raw = bounded_file(directory / f"{region}-metadata.json", 0)
        must(decode(raw) == [], "PGX_PHOTO_POOL_DIVERGENT")


def campaign_dialogue(root, environment, *, protected):
    from scripts.pgx_exterior import EXTERIOR_SHA256

    seal = os.environ.get(VARIABLE)
    if (not protected or "MAPILLARY_ACCESS_TOKEN" in os.environ
            or environment.get("ATLAS_DQ_COMPACT_HISTORY") != "true"
            or environment.get("ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS") != "256"
            or any(not valid_sha(environment.get(k + "_SHA256"))
                   for k in ("ATLAS_QWEN_TEXT_RUNTIME", "ATLAS_DQ_INDEPENDENT_RUNTIME"))
            or not valid_sha(environment.get("ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256"))
            or any(environment.get(k) != str(root) for k in (
                "ATLAS_DIALOGUE_NATIVE_ROOT", "ATLAS_INTERACTIVE_REFINEMENT_SOURCE"))):
        raise ValueError("La campaña exige Atlas, caché cerrada, exclusiones y una única entrega")
    profile = read_campaign_profile(root, expected=seal, environment=environment)
    pool_root = Path(environment["ATLAS_EXPANSION_PHOTO_INVENTORY"])
    pool = pool_root / "pool.json"
    catalogue = pool_root / "actas-exterior-1412.json"
    if (pool_root.resolve(strict=True) != pool_root or catalogue.resolve(strict=True) != catalogue
            or file_sha(catalogue) != EXTERIOR_SHA256
            or environment["ATLAS_PRIVATE_PHOTO_EXCLUSION"] != str(pool_root / "exclusion.json")):
        raise ValueError("Actas o exclusiones fuera del montaje de campaña")
    check_inventory(pool_root)
    raw = bounded_file(pool, 0, limit=2**24)
    data = decode(raw)
    if (data["contract"] != "campaign-local-photo-pool/v1" or data["network"] is not False
            or data["exact_and_perceptual_recheck_passed"] is not True or not data["photos"]
            or data["exclusion_sha256"] != environment["ATLAS_PRIVATE_PHOTO_EXCLUSION_SHA256"]):
        raise ValueError("La selección visual no corresponde al perfil y exclusiones de campaña")
    return dict(dialogue_campaign_sha256=seal, dialogue_campaign_profile=profile,
                photo_exclusion_sha256=data["exclusion_sha256"], closed_photo_pool_sha256=sha256(raw).hexdigest())


def check_observer(manifest):
    """Solo proyección textual sellada de 50 casos, bajo las cuentas separadas de PGX."""
    from .factorial_observer import (ACCOUNT_QUOTA_CHECK_SECONDS, OBSERVER_EFFORT, OBSERVER_MODEL,
                                     PROMPT, PROTOCOL, SCHEMA, observer_work_timeout, query_id)
    body = {k: v for k, v in manifest.items() if k != "sha256"}
    parent = {k: v for k, v in body.items() if k not in {
        "parent_sha256", "grant_publisher_uid", "session_binding_sha256", "custody_only"}}
    bindings = manifest["document_bindings"]
    required = dict(partition="independent_evaluation", protocol=PROTOCOL, runner_uid=994, observer_uid=995,
                    grant_publisher_uid=0, documents=50, max_calls=600, custody_only=False,
                    model=OBSERVER_MODEL, model_reasoning_effort=OBSERVER_EFFORT, model_provider="openai",
                    forced_login_method="chatgpt", budget_mode="included_only",
                    quota_check_timeout_seconds=ACCOUNT_QUOTA_CHECK_SECONDS,
                    prompt_sha256=digest(PROMPT), schema_sha256=digest(SCHEMA),
                    code_sha256=file_sha(Path(__file__).with_name("factorial_observer.py")),
                    session_binding_sha256=file_sha(Path(__file__).with_name("pgx_observer_session.py")))
    fields = {*required, "sha256", "parent_sha256", "cli_version", "cli_sha256", "image_runtime_version",
              "archive_sha256", "document_bindings", "timeout_seconds", "max_images", "max_image_bytes",
              "projection_sha256"}
    must(manifest.keys() == fields
         and all(type(manifest.get(k)) is type(v) and manifest[k] == v for k, v in required.items())
         and manifest["sha256"] == digest(body) and manifest["parent_sha256"] == digest(parent)
         and all(valid_sha(manifest.get(k)) for k in ("projection_sha256", "cli_sha256", "archive_sha256"))
         and observer_work_timeout(manifest) <= 120
         and isinstance(bindings, dict) and len(bindings) == len(set(bindings.values())) == 50
         and all(valid_sha(v) for v in bindings.values()), "PGX_OBSERVER_BUDGET_UNVERIFIED")
    for key in bindings:
        query_id(key)


def check_panel_sources(manifest, images):
    """Coteja la tabla de derivados de custodia con las actas y los originales de esta campaña."""
    from scripts.pgx_exterior import EXTERIOR_SHA256, verified_exteriors

    runtime = decode(bounded_file(manifest, 0, limit=2**21))["runtime"]
    root = Path(runtime["runtime_environment"]["ATLAS_EXPANSION_PHOTO_INVENTORY"])
    raw = bounded_file(root / "pool.json", 0, limit=2**24)
    pool = decode(raw)
    error = "PGX_PHOTO_POOL_DIVERGENT"
    must(purpose.CAMPAIGN and sha256(raw).hexdigest() == runtime["closed_photo_pool_sha256"]
         and pool["exclusion_sha256"] == runtime["photo_exclusion_sha256"], error)
    sources = {item["image_id"]: item["sha256"] for item in pool["photos"]}
    approved = verified_exteriors(bounded_file(root / "actas-exterior-1412.json", 0, limit=2**24), EXTERIOR_SHA256)
    must(len(sources) == len(pool["photos"]) and all(
        row["sha256"] in approved and valid_sha(row["source_sha256"])
        and sources.get(row["image_id"]) == row["source_sha256"] for row in images), error)


def load_pool(runtime, directory):
    """Reconstruye la caché por contenido para el ejecutor y la verificación independiente."""
    from scripts.pgx_exterior import closed_cache

    root = Path(runtime["runtime_environment"]["ATLAS_EXPANSION_PHOTO_INVENTORY"])
    check_inventory(root)
    raw = bounded_file(root / "pool.json", 0, limit=2**24)
    content = decode(raw)
    must(purpose.CAMPAIGN and content["exclusion_sha256"] == runtime["photo_exclusion_sha256"]
         and sha256(raw).hexdigest() == runtime["closed_photo_pool_sha256"], "PGX_PHOTO_POOL_DIVERGENT")
    blobs = {p["sha256"]: root / (p["sha256"] + ".jpg") for p in content["photos"] if valid_sha(p["sha256"])}
    return closed_cache(raw, runtime["closed_photo_pool_sha256"], root / "exclusion.json", blobs, directory)[0]


def campaign_visual_pool(state, runner, profile, directory):
    from scripts.run_factorial_runtime import verify_session_permissions
    from .interactive_mapillary import InteractiveMapillary
    from .private_photo_exclusion import PhotoExclusion

    raw = bounded_file(runner["campaign_channels"], 0)
    channels = decode(raw)
    manifest = decode(bounded_file(runner["campaign_manifest"], 0, limit=2**21))
    runtime = manifest["runtime"]
    proposal = verify_session_permissions(manifest, channels)
    index, = [int(i) for i, sid in proposal["sessions"].items() if sid == state["id"]]
    job = manifest["jobs"][index]
    root = Path(runtime["runtime_environment"]["ATLAS_EXPANSION_PHOTO_INVENTORY"])
    limit = channels["vlm_assets"]["max_views"]
    must(job["modules"]["vlm"] is True and manifest["catalog_sha256"] == digest(list(profile.ids))
         and sha256(state["description"].encode()).hexdigest() == job["description_sha256"]
         and sha256(raw).hexdigest() == runtime["pgx_runtime_config_sha256"]
         and type(limit) is int and 1 <= limit <= 4, "PGX_HANDOFF_DIVERGENT")
    exclusions = PhotoExclusion.load(root / "exclusion.json", runtime["photo_exclusion_sha256"])
    cache = load_pool(runtime, directory / "cache")
    return InteractiveMapillary(None, cache, {}, profile.cells, exclusions=exclusions), limit
