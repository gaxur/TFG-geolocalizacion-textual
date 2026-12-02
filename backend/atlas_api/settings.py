"""Configuración explícita del servicio HTTP interno."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path

from .application_settings import Settings as ApplicationSettings


ROOT = Path(__file__).resolve().parents[2]
DIALOGUE_RESERVE_SIZE = 50


@dataclass(frozen=True)
class Settings:
    runtime_config: Path
    region_config: Path
    cvg_utils_sha256: str
    clip_weights_path: str
    allowed_origins: tuple[str, ...]
    reject_when_busy: bool = True
    qwen_model_path: Path | None = None
    qwen_model_id: str = "Qwen/Qwen3-8B"
    qwen_model_revision: str = "b968826d9c46dd6066d109eabc6255188de91218"
    qwen_required: bool = False
    visual_promotion_enabled: bool = False
    visual_promotion_policy_path: Path | None = None
    visual_precomputed_bundle_path: Path | None = None
    visual_promotion_fallback: str = "baseline"
    visual_promotion_required: bool = False

    dialogue_root: Path | None = None
    dialogue_reserve_size: int = DIALOGUE_RESERVE_SIZE
    offline_only: bool = False
    dialogue_real: bool = False
    dialogue_visual_profile: str = "B"
    dialogue_visual_minimum: int = 10
    dialogue_admission_policy: str = "bounded"

    dialogue_cohort_path: Path | None = None
    dialogue_session_root: Path | None = None
    dialogue_image_root: Path | None = None
    dialogue_enabled: bool = False
    dialogue_completed_query_ids: tuple[str, ...] = ("H26",)
    dialogue_authorization_path: Path | None = None
    freetext_operational_enabled: bool = False
    freetext_operational_session_root: Path | None = None
    freetext_operational_authorization_root: Path | None = None
    freetext_operational_execution_id: str | None = None
    dialogue_variants_path: Path | None = None
    freetext_application_enabled: bool = False
    freetext_application_profile: Path | None = None
    freetext_application_state_root: Path | None = None
    freetext_application_session_root: Path | None = None
    dq_iterative_enabled: bool = False
    dq_iterative_session_root: Path | None = None

    def region_bbox(self) -> dict[str, float]:
        try:
            document = json.loads(self.region_config.read_text(encoding="utf-8"))
            bbox = document["region"]["bbox"]
            result = {key: float(bbox[key]) for key in ("north", "south", "east", "west")}
        except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
            raise ValueError(f"configuración regional inválida: {self.region_config}") from error
        if not (-90 <= result["south"] < result["north"] <= 90 and -180 <= result["west"] < result["east"] <= 180):
            raise ValueError(f"bbox regional inválida: {self.region_config}")
        return result

    @classmethod
    def from_env(cls) -> Settings | ApplicationSettings:
        application_flags = (
            "ATLAS_DIALOGUE_ENABLED", "ATLAS_FREETEXT_OPERATIONAL_ENABLED",
            "ATLAS_FREETEXT_APPLICATION_ENABLED", "ATLAS_DQ_ITERATIVE_ENABLED",
        )
        if (os.environ.get("ATLAS_API_ENTRYPOINT") == "application"
                or any(os.environ.get(key, "false").casefold() in {"1", "true", "yes"} for key in application_flags)):
            return ApplicationSettings.from_env()
        runtime_config = Path(os.environ.get("ATLAS_RUNTIME_CONFIG", ROOT / "config/madrid_f46_retriever.json"))
        region_config = Path(os.environ.get("ATLAS_REGION_CONFIG", ROOT / "config/madrid.yaml"))
        mode = os.environ.get("ATLAS_MVP_MODE", "retrieval")
        visual_profile = os.environ.get("ATLAS_DIALOGUE_VISUAL_PROFILE", "B")
        default_visual_minimum = "9" if visual_profile == "B_adaptive" else "10"
        if mode in ("real", "offline") and int(os.environ.get(
            "ATLAS_DIALOGUE_RESERVE_SIZE", str(DIALOGUE_RESERVE_SIZE),
        )) != DIALOGUE_RESERVE_SIZE:
            raise ValueError("La reserva interna de DialogueVPR es Top-50")
        dialogue_settings = {
            "dialogue_admission_policy": os.environ.get(
                "ATLAS_DIALOGUE_ADMISSION_POLICY", "general" if mode == "real" else "bounded",
            ),
            "dialogue_visual_profile": visual_profile,
            "dialogue_visual_minimum": int(os.environ.get("ATLAS_DIALOGUE_VISUAL_MINIMUM", default_visual_minimum)),
            "dialogue_root": Path(os.environ.get("ATLAS_DIALOGUE_ROOT", ROOT / ".runtime/mvp-dialogue")),
        }
        if mode == "offline":
            return cls(runtime_config, region_config, "", "", (), offline_only=True, **dialogue_settings)
        if mode == "real":
            return cls(runtime_config, region_config, "", "", (), dialogue_real=True, **dialogue_settings)
        if mode != "retrieval":
            raise ValueError("ATLAS_MVP_MODE debe ser offline, real o retrieval")
        try:
            cvg_utils_sha256 = os.environ["ATLAS_CVG_UTILS_SHA256"]
            clip_weights_path = os.environ["CLIP_WEIGHTS_PATH"]
        except KeyError as error:
            raise ValueError(f"variable obligatoria ausente: {error.args[0]}") from error
        origins = tuple(value.strip() for value in os.environ.get("ATLAS_ALLOWED_ORIGINS", "").split(",") if value.strip())
        qwen_path = os.environ.get("ATLAS_QWEN_MODEL_PATH")
        qwen_required = os.environ.get("ATLAS_QWEN_REQUIRED", "false").casefold() in {"1", "true", "yes"}
        if qwen_required and not qwen_path:
            raise ValueError("ATLAS_QWEN_MODEL_PATH es obligatorio cuando ATLAS_QWEN_REQUIRED=true")
        visual_enabled = os.environ.get("ATLAS_VISUAL_PROMOTION_ENABLED", "false").casefold() in {"1", "true", "yes"}
        visual_required = os.environ.get("ATLAS_VISUAL_PROMOTION_REQUIRED", "false").casefold() in {"1", "true", "yes"}
        visual_policy = os.environ.get("ATLAS_VISUAL_PROMOTION_POLICY")
        visual_bundle = os.environ.get("ATLAS_VISUAL_PRECOMPUTED_BUNDLE")
        visual_fallback = os.environ.get("ATLAS_VISUAL_PROMOTION_FALLBACK", "baseline")
        if visual_fallback not in {"baseline", "error"}:
            raise ValueError("ATLAS_VISUAL_PROMOTION_FALLBACK inválido")
        if visual_enabled and not visual_bundle:
            raise ValueError("ATLAS_VISUAL_PRECOMPUTED_BUNDLE es obligatorio al habilitar promoción")
        return cls(runtime_config, region_config, cvg_utils_sha256, clip_weights_path, origins, True, Path(qwen_path) if qwen_path else None, os.environ.get("ATLAS_QWEN_MODEL_ID", "Qwen/Qwen3-8B"), os.environ.get("ATLAS_QWEN_MODEL_REVISION", "b968826d9c46dd6066d109eabc6255188de91218"), qwen_required, visual_enabled, Path(visual_policy) if visual_policy else None, Path(visual_bundle) if visual_bundle else None, visual_fallback, visual_required, **dialogue_settings)
