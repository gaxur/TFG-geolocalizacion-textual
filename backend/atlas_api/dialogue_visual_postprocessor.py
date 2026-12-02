"""Adaptador opcional del postprocesador visual al último ranking FreeText."""
from __future__ import annotations

from typing import Any, Mapping


class DialogueVisualPostprocessor:
    def __init__(self, visual, *, processing_variant: str = "dialogue_en_cartographic"):
        self.visual = visual
        self.processing_variant = processing_variant

    def apply(self, *, stage: str, query_text: str, retrieval: Mapping[str, Any]) -> Mapping[str, Any]:
        reserve_k = int(self.visual.reserve_k)
        if reserve_k < 10 or reserve_k > len(retrieval.get("results", [])):
            raise ValueError("reserva visual incompatible con ranking DialogueVPR")
        reserve = {
            **dict(retrieval),
            "requested_k": reserve_k,
            "effective_k": reserve_k,
            "results": [dict(row) for row in retrieval["results"][:reserve_k]],
        }
        result = dict(self.visual.apply(query_text=query_text, processing_variant=self.processing_variant, retrieval=reserve))
        result.update({"stage": stage, "processing_variant": self.processing_variant, "ct2l_full_reserve_count": len(retrieval["results"]), "visual_reserve_count": reserve_k, "ct2l_ranking_preserved": True})
        return result
