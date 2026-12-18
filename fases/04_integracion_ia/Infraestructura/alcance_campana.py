"""Contratos exclusivos de la copia de campaña. La identidad del perfil no concede permisos."""

CAMPAIGN = True
FLAGS = {"purpose": "definitive_factorial", "separate_approval_required": True}
CONTROL = "atlas-campaign-text-control/v1"
REVIEWED = "atlas-campaign-reviewed-trajectory/v1"
NATIVE = "atlas-pgx-native-campaign/v1"
REQUEST = "campaign-automatic-question-review-request/v1"
OUTPUT = "campaign-automatic-question-review-output/v1"
TEXT_SUPPLY = "atlas-custodian-campaign-control/v1"
DIALOGUE_SUPPLY = "atlas-custodian-campaign-reviewed/v1"
GPU_WINDOW = "campaign_gpu_window"
GPU_PURPOSE = "atlas_campaign"
PARTITION = "independent_evaluation"
FIXED = frozenset({"description_sha256", "query_sha256", "delegation_sha256"})


def description_seal(fixed):
    from .pgx_supervisor_dispatch import must, valid_sha
    from .refinement_pipeline import PGX_DEVELOPMENT_TEXT_SHA256

    must(isinstance(fixed, dict) and all(valid_sha(fixed.get(k)) for k in FIXED)
         and fixed["description_sha256"] != PGX_DEVELOPMENT_TEXT_SHA256, "PGX_TEXT_HISTORY_DIVERGENT")
    return fixed["description_sha256"]


def query_for(manifest, fixed):
    from .pgx_supervisor_dispatch import digest, must

    text = description_seal(fixed)
    matches = [key for key, pin in manifest["document_bindings"].items()
               if digest(key) == fixed["query_sha256"] and pin == text]
    must(len(matches) == 1, "PGX_QUESTION_SCOPE_DIVERGENT")
    return matches[0]
