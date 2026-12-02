"""Puente process-local, verificado, entre LMFE 0.11.3 y Transformers 5.x."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


COMPATIBILITY_ID = "lmfe-transformers-pretrained-tokenizer-base-alias-v1"


class LmfeTransformersCompatibilityError(RuntimeError):
    pass


@dataclass(frozen=True)
class CompatibilityResult:
    compatibility_id: str
    transformers_version: str
    alias_installed: bool
    class_module: str
    tokenizer_class: str | None


def install_lmfe_transformers_compatibility(*, tokenizer: Any | None = None) -> CompatibilityResult:
    """Expone solo el alias retirado que LMFE importa; no modifica paquetes en disco."""
    import transformers
    import transformers.tokenization_utils as tokenization_utils
    from transformers import PreTrainedTokenizerBase
    from transformers.tokenization_utils_base import PreTrainedTokenizerBase as BaseFromCanonicalModule

    if PreTrainedTokenizerBase is not BaseFromCanonicalModule:
        raise LmfeTransformersCompatibilityError("Transformers exporta clases tokenizer base divergentes")
    existing = getattr(tokenization_utils, "PreTrainedTokenizerBase", None)
    if existing is not None and existing is not PreTrainedTokenizerBase:
        raise LmfeTransformersCompatibilityError("alias existente incompatible; no se sobrescribe")
    installed = existing is None
    if installed:
        tokenization_utils.PreTrainedTokenizerBase = PreTrainedTokenizerBase
    if tokenizer is not None and not isinstance(tokenizer, PreTrainedTokenizerBase):
        raise LmfeTransformersCompatibilityError("tokenizer real no deriva de PreTrainedTokenizerBase")
    return CompatibilityResult(
        compatibility_id=COMPATIBILITY_ID,
        transformers_version=transformers.__version__,
        alias_installed=installed,
        class_module=PreTrainedTokenizerBase.__module__,
        tokenizer_class=type(tokenizer).__name__ if tokenizer is not None else None,
    )
