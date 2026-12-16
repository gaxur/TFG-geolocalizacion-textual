"""Contrato común para ensayar el perfil exterior en un ejecutor factorial aislado."""
from hashlib import sha256
from pathlib import Path
import json
import re

from .dialogue_text_blocks import digest

VERSION = "dq-flexible-admission-v11-variable-panel"
TEXT = "dialogue-en-cartographic-observations-units-v11"
REVIEW = "dq-flexible-directed-question-review-v1"
REVIEWER = "local-qwen3-vl-2b-abc-v1"
PROFILE = "punto4-exterior-conservado"
LIMITS = {"qwen": 4, "ct2l": 4, "question_per_round": 3, "f53": 1, "vlm": 1}
BUDGET = 2000
CONTRACT = "factorial-exterior-development/v1"
SESSION_KEYS = ("question_maximum_attempts", "question_review_policy", "question_reviewer",
                "refinement_text_policy", "dialogue_profile_sha256", "question_visual_token_budget")
ENVIRONMENT = {
    "ATLAS_DQ_RECOVERY_POLICY": VERSION,
    "ATLAS_DQ_PILOT_PROFILE": "gb10_ats_sequential",
    "ATLAS_QWEN_UNITS_PROMPT": TEXT,
    "ATLAS_QWEN_TEXT_PROFILE": "gb10_ats_contextual",
    "ATLAS_DIALOGUE_VISUAL_PROFILE": "B_adaptive",
    "ATLAS_DIALOGUE_VISUAL_MINIMUM": "0",
    "ATLAS_DIALOGUE_RESERVE_SIZE": "50",
}


def file_sha(path):
    return sha256(path.read_bytes()).hexdigest()


def read_profile(root, *, expected, environment):
    """El plan y las sesiones quedan ligados a la misma lista de fuentes."""
    root = Path(root).resolve(strict=True)
    file = root / "config/dialogue-exterior-development.json"
    raw = file.read_bytes()
    if sha256(raw).hexdigest() != expected or file.resolve(strict=True) != file:
        raise ValueError("Sello del perfil de diálogo divergente")
    profile = json.loads(raw)
    if (profile.get("contract") != CONTRACT or profile["name"] != PROFILE
            or profile["development_only"] is not True or profile["campaign_authorized"] is not False
            or profile["ground_truth_used"] is not False or profile["question_policy"] != VERSION
            or profile["reviewer"] != REVIEWER or profile["review_policy"] != REVIEW
            or profile["text_units"] != TEXT or profile["bounds"] != LIMITS
            or profile["visual_token_budget"] != BUDGET or profile["visual_minimum"] != 0
            or profile["visual_profile"] != "B_adaptive" or profile["decoder"]["do_sample"] is not False
            or profile["decoder"]["num_beams"] != 1 or profile["decoder"]["repetition_penalty"] != 1.05
            or any(environment.get(k) != v for k, v in ENVIRONMENT.items())):
        raise ValueError("Entorno incompatible con el perfil exterior de desarrollo")
    required = {
        "backend/atlas_api/dialogue_sessions.py", "backend/atlas_api/dialogue_personal_question_review.py",
        "backend/atlas_api/factorial_adapter.py", "backend/atlas_api/dialogue_panel.py",
        "src/tfg_phase0/dq_iterative_context.py", "src/tfg_phase0/dq_recovery_policy.py",
        "src/tfg_phase0/dq_observation_ledger.py", "src/tfg_phase0/witness_spatial.py",
        "src/tfg_phase0/dialogue_text_blocks.py", "src/tfg_phase0/qwen_cartographic_normalization.py",
        "research/dq_pilot_gb10_runtime_v1.py", "scripts/dq_exact_question_repetition.py",
        "scripts/personal_review_worker.py", "scripts/personal_review_runtime.py",
        "scripts/personal_dq_fallback.py", "scripts/run_factorial_runtime.py",
        "src/tfg_phase0/development_dialogue_profile.py", "src/tfg_phase0/development_review_authority.py",
        "src/tfg_phase0/development_trajectory_receipts.py", "src/tfg_phase0/pgx_trajectory_scope.py",
        "src/tfg_phase0/factorial_observer_receipts.py", "scripts/pgx_publish_question_review.py",
        "src/tfg_phase0/pgx_supervisor_client.py", "src/tfg_phase0/pgx_supervisor_dispatch.py",
    }
    if not required.issubset(profile["files"]):
        raise ValueError("Faltan componentes del perfil exterior")
    for name, seal in profile["files"].items():
        target = root / name
        if (target.resolve(strict=True) != target or not target.is_relative_to(root)
                or target.suffix != ".py" or file_sha(target) != seal):
            raise ValueError(f"Fuente de diálogo divergente en {name}")
    validate_selection(profile)
    if "selection" in profile:
        settings = profile.get("settings")
        if not isinstance(settings, dict) or set(settings) != SIMULATION_SETTINGS:
            raise ValueError("Configuración factorial incompleta")
        for name, seal in settings.items():
            path = root / name
            if path.resolve(strict=True) != path or file_sha(path) != seal:
                raise ValueError(f"Configuración factorial divergente en {name}")
    return profile


def bind_session(state, *, units, seal):
    if (state["visual_profile"] != "B_adaptive" or state["visual_minimum"] != 0
            or state["reserve_size"] != 50 or state["question_policy"] != VERSION
            or units != TEXT or state.get("automatic_abstention", False) is not False):
        raise ValueError("Configuración de sesión exterior divergente")
    state.update(question_maximum_attempts=LIMITS["question_per_round"], qwen_units_prompt_version=TEXT,
                 question_visual_token_budget=BUDGET, refinement_text_policy="literal-spanish-refinement-v1",
                 question_review_policy=REVIEW, question_reviewer=REVIEWER, dialogue_profile_sha256=seal)
    return state


def verify_session(state, *, seal):
    fresh = bind_session(dict(state), units=state["qwen_units_prompt_version"], seal=seal)
    if fresh != state or not is_sha256(seal) or not state.get("flexible_units_only"):
        raise ValueError("Las garantías de la sesión no coinciden con el perfil")
    return digest({k: state[k] for k in (*SESSION_KEYS, "question_policy", "qwen_units_prompt_version",
                                         "visual_profile", "visual_minimum", "reserve_size")})


# Solo se instala al construir copias nuevas. El 8080 ordinario y el release
# operativo conservan sus perfiles y sus permisos originales.
SELECTED = "dq-preselected-target-v2"
RECOVERY = "qwen-evidence-recovery-dev-v2"
SELECTED_FILES = (
    "src/tfg_phase0/development_dialogue_profile.py",
    "src/tfg_phase0/dq_semantic_targets.py", "src/tfg_phase0/dq_observation_ledger.py",
    "src/tfg_phase0/witness_spatial.py", "src/tfg_phase0/qwen_reference_continuity.py",
    "src/tfg_phase0/qwen_literal_preservation.py", "src/tfg_phase0/qwen_evidence_recovery.py",
    "src/tfg_phase0/qwen_cartographic_normalization.py", "src/tfg_phase0/qwen_bilingual_alignment.py",
    "scripts/development_target_profile.py", "scripts/personal_review_ledger.py",
    "scripts/personal_review_worker.py", "scripts/personal_review_runtime.py",
    "scripts/development_parallel_verification.py", "scripts/personal_ct2l_exact_rounds.py",
    "scripts/personal_dialogue_functional_fixes.py", "scripts/personal_dq_fallback.py",
    "scripts/personal_8080_case.py",
)


# Archivos materializados, incluida la copia efectiva del backend de DQ.
# El inventario es cerrado. Mantener el número de entradas no demuestra paridad.
QWEN_SUPPORT = frozenset({
    "scripts/dq56_host_close.py", "scripts/f53_independent_runtime.py",
    "scripts/pgx_cuda_context_close.py", "scripts/probe_qwen3_safetensors_dropbehind.py",
    "scripts/qwen_gb10_ats_text.py", "scripts/run_gb10_ats_probe.py",
    "scripts/run_qwen3_gb10_load_worker.py",
})
SHARED_FILES = QWEN_SUPPORT | frozenset({
    "scripts/dq_gb10_sequential_backend.py",
    "scripts/personal_review_runtime.py",
    "scripts/personal_review_worker.py",
    "scripts/qwen_gb10_supervised_text.py",
    "src/tfg_phase0/dialogue_fidelity_candidate.py",
    "src/tfg_phase0/dialogue_fidelity_equivalence.py",
    "src/tfg_phase0/dialogue_general_admission_candidate.py",
    "src/tfg_phase0/dialogue_observer_position.py",
    "src/tfg_phase0/dialogue_observer_surface_aliases.py",
    "src/tfg_phase0/dialogue_propositions.py",
    "src/tfg_phase0/dialogue_text_blocks.py",
    "src/tfg_phase0/dq_iterative_context.py",
    "src/tfg_phase0/dq_observation_ledger.py",
    "src/tfg_phase0/personal_text_confirmation.py",
    "src/tfg_phase0/qwen_cartographic_lexicon.py",
    "src/tfg_phase0/qwen_cartographic_normalization.py",
    "src/tfg_phase0/qwen_coverage_policy.py",
    "src/tfg_phase0/qwen_event_clauses.py",
    "src/tfg_phase0/qwen_fidelity_constrained.py",
    "src/tfg_phase0/qwen_grounded_clauses.py",
    "src/tfg_phase0/qwen_nominal_groups.py",
    "src/tfg_phase0/qwen_observation_frames.py",
    "src/tfg_phase0/qwen_path_events.py",
    "src/tfg_phase0/qwen_property_clauses.py",
    "src/tfg_phase0/qwen_referent_history.py",
    "src/tfg_phase0/qwen_relative_observations.py",
    "src/tfg_phase0/qwen_retrieval_continuity.py",
    "src/tfg_phase0/qwen_spatial_predicates.py",
    "src/tfg_phase0/witness_spatial.py",
})
SIMULATION_SETTINGS = frozenset({
    "config/madrid.yaml", "config/visual_quality_gate_v1.json",
    "config/development_centre_trajectory_scope_v2.json",
})


def development_selection(root):
    """Identidad de la receta, previa al sellado de las fuentes generadas."""
    root = Path(root).resolve(strict=True)
    files = {}
    for filename in SELECTED_FILES:
        path = root / filename
        if not path.is_file() or path.resolve(strict=True) != path:
            raise ValueError(f"Fuente de desarrollo fuera del árbol {filename}")
        files[filename] = file_sha(path)
    return _selection(files)


def _selection(files):
    return {
        "strategy": SELECTED, "qwen_recovery": RECOVERY, "reference": "en_cartographic",
        "bounds": dict(LIMITS), "dq_device": "gb10_ats_sequential",
        "ct2l": {"profile": "cpu_fp32", "threads": 4, "positions": 300,
                 "reserve": 50, "output": 10, "unchanged_rounds": [1,2,3]},
        "source_sha256": files, "development_only": True, "ground_truth_used": False,
        "campaign_authorized": False,
    }


def is_sha256(value):
    return isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) is not None


def validate_selection(profile):
    """El perfil padre conserva su contrato. Una copia derivada solo permite simulación."""
    labels = {"selection", "parent_sha256", "shared", "dispatch_allowed",
              "simulation_only", "ordinary_ct2l_projection_sha256"}
    if not labels.intersection(profile):
        return
    if (not labels.issubset(profile) or profile["simulation_only"] is not True
            or profile["dispatch_allowed"] is not False
            or not is_sha256(profile["parent_sha256"])
            or not is_sha256(profile["ordinary_ct2l_projection_sha256"])):
        raise ValueError("Contrato incompleto o ejecución de desarrollo habilitada")
    selection = profile["selection"]
    sources = selection.get("source_sha256") if isinstance(selection, dict) else None
    if (not isinstance(sources, dict) or set(sources) != set(SELECTED_FILES)
            or not all(is_sha256(v) for v in sources.values())
            or digest(selection) != digest(_selection(sources))):
        raise ValueError("Selección de modelos o parámetros divergente")
    shared = profile["shared"]
    if (not isinstance(shared, dict) or set(shared) != SHARED_FILES
            or any(not is_sha256(v) or profile["files"].get(k) != v for k, v in shared.items())
            or not {"src/tfg_phase0/factorial_observer.py", "src/tfg_phase0/factorial_execution.py",
                    "src/tfg_phase0/development_continuity.py", "backend/atlas_api/dialogue_handoff.py"
                    }.issubset(profile["files"])):
        raise ValueError("Fuentes compartidas del perfil divergentes")
