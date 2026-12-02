"""Proyecciones Atlas de terminales liberados para DialogueVPR y factorial."""

from math import isfinite

from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0.pgx_supervisor_dispatch import valid_sha

from .dialogue_workers import StageStopped


QWEN_MODEL = "Qwen/Qwen3-8B"
RELEASE_FIELDS = {"operation_sha256", "session_id", "native_terminal_sha256", "release_sha256"}


class ReleasedProjection:
    def __init__(self, profile):
        self.identity = profile.area["catalog_identity"]
        self.profile_sha256 = profile.seal
        self.candidate_ids = frozenset(profile.ids)
        if self.identity["candidate_count"] != len(self.candidate_ids) or len(self.candidate_ids) < 50:
            raise ValueError("El catálogo Atlas no acredita una reserva de 50 candidatos")

    def __call__(self, operation, payload, receipt):
        result = {key: value for key, value in receipt.items() if key not in RELEASE_FIELDS}
        try:
            if operation["stage"] == "text":
                return self.text(payload, result)
            if operation["stage"] == "retrieval":
                return self.retrieval(payload, result)
            if operation["stage"] == "question":
                return self.question(payload, result)
        except (KeyError, TypeError, ValueError) as error:
            raise StageStopped("PGX_PROJECTION_DIVERGENT", str(error)) from error
        raise StageStopped("PGX_PROJECTION_DIVERGENT")

    @staticmethod
    def text(payload, result):
        text = result["text"]
        raw = result.get("raw_output", text)
        permitted = {"text", "text_sha256", "prompt_version"}
        if (result.keys() not in (permitted, permitted | {"raw_output", "producer"})
                or not isinstance(text, str) or not text or not isinstance(raw, str) or raw.strip() != text
                or blocks.text_digest(text) != result["text_sha256"]
                or result.get("producer", QWEN_MODEL) != QWEN_MODEL
                or result["prompt_version"] != payload["request"]["prompt_version"]):
            raise ValueError("Salida Qwen fuera del contrato de texto")
        blocks.decode_cartographic(payload["request"], raw)
        return {"raw_output": raw, "producer": QWEN_MODEL}

    def retrieval(self, payload, result):
        query = payload["query"]["text"]
        ranking = result["ranking"]
        rows = ranking["rows"]
        if (result.keys() != {"ranking"} or ranking.keys() != {"text_sha256", "rows", "reserve", "top_k"}
                or ranking["text_sha256"] != blocks.text_digest(query)
                or payload.get("catalog_identity", self.identity) != self.identity
                or ranking["reserve"] != rows[:50] or ranking["top_k"] != rows[:10]
                or len(rows) != len(self.candidate_ids)
                or {row["candidate_id"] for row in rows} != self.candidate_ids):
            raise ValueError("Ranking fuera de la consulta o del catálogo autorizado")
        projected = []
        previous = float("inf")
        for index, row in enumerate(rows, 1):
            score, lat, lon = row["cosine_similarity"], row["latitude"], row["longitude"]
            if (type(row["rank"]) is not int or row["rank"] != index or any(
                    type(value) not in {float, int} or not isfinite(value) for value in (score, lat, lon))
                    or not -1 <= score <= min(previous, 1) or not -90 <= lat <= 90 or not -180 <= lon <= 180):
                raise ValueError("Fila CT2L divergente")
            projected.append({"candidate_id": row["candidate_id"], "rank": index, "lat": lat, "lon": lon, "score": score})
            previous = score
        native = {
            "ranking": rows, "text_sha256": ranking["text_sha256"], "catalog_identity": self.identity,
            "profile_sha256": self.profile_sha256, "ground_truth_used": False, "query": {"text": query},
            "reserve_top50": [row["candidate_id"] for row in ranking["reserve"]],
        }
        return {"gallery_id": self.identity["gallery_id"], "results": projected, "candidate_count": len(rows),
                "exhaustive": True, "native_ranking": native}

    @staticmethod
    def question(payload, result):
        main, clarifications = result["question"], result["clarifications"]
        if (result.keys() != {"question", "clarifications", "request_sha256"}
                or not isinstance(clarifications, list) or len(clarifications) > 2
                or not all(isinstance(text, str) and text == text.strip() and text.endswith("?")
                           for text in (main, *clarifications))
                or len(set((main, *clarifications))) != len(clarifications) + 1
                or not valid_sha(result["request_sha256"])):
            raise ValueError("Pregunta DQ-Pilot fuera del contrato del panel")
        return {"main_question": main, "clarifications": clarifications, "validated": True,
                "panel_sha256": blocks.digest(payload["panel"])}
