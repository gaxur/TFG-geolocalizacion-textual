"""Contratos de la entrega de desarrollo. No se seleccionan desde el entorno ni desde la petición."""

CAMPAIGN = False
FLAGS = {"development_only": True, "campaign_authorized": False}
CONTROL = "atlas-development-text-control/v1"
REVIEWED = "atlas-development-reviewed-trajectory/v3"
NATIVE = "atlas-pgx-native-development/v1"
REQUEST = "development-automatic-question-review-request/v1"
OUTPUT = "development-automatic-question-review-output/v1"
TEXT_SUPPLY = "atlas-custodian-text-control/v1"
DIALOGUE_SUPPLY = "atlas-custodian-reviewed-session/v1"
GPU_WINDOW = "development_gpu_window"
GPU_PURPOSE = "atlas_development"
PARTITION = "development_fixture"
FIXED = frozenset()


def description_seal(fixed):
    from .refinement_pipeline import PGX_DEVELOPMENT_TEXT_SHA256

    return PGX_DEVELOPMENT_TEXT_SHA256


def query_for(manifest, fixed):
    identifier, = manifest["document_bindings"]
    return identifier
