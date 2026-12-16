"""Contrato de etapas y dobles aislados de DialogueVPR Flexible."""
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
from threading import Event
from typing import Callable
from uuid import uuid4

from src.tfg_phase0 import dialogue_text_blocks as blocks

MAX_ROUNDS = 3
PANEL_SIZE = 10
PROFILE = {
    "architecture": "flexible",
    "text": "Qwen3-8B/CPU/en_cartographic",
    "retrieval": "CrossText2Loc/CUDA/FP32/direct_mmap",
    "visual": "DQ-Pilot/Qwen2.5-VL-7B/CPU/BF16/SDPA",
    "panel": "B", "panel_size": PANEL_SIZE, "image_max_edge": 560,
    "clip_positions": blocks.CONTEXT_LENGTH,
}


@dataclass(frozen=True)
class Terminal:
    operation_id: str
    session_id: str
    stage: str
    round: int
    source: str
    input_sha256: str
    status: str
    released: bool
    result: dict = field(default_factory=dict)
    telemetry: dict = field(default_factory=dict)
    reason: str | None = None


class StageStopped(Exception):
    def __init__(self, code: str, reason: str | None = None):
        super().__init__(reason or code)
        self.code = code


class StagePending(Exception):
    def __init__(self, status: str, ready_file: Path | None, *, stage: str | None = None,
                 approval_scope: dict | None = None):
        super().__init__(status)
        self.status = status
        self.ready_file = ready_file
        self.stage = stage
        self.approval_scope = approval_scope


class SequentialWorkers:
    """Punto de entrada de un conjunto de puertos con terminales ligados a la entrada."""

    def __init__(self, source: str, ports: dict[str, Callable], audit: Callable):
        self.source = source
        self.ports = ports
        self.audit = audit

    def execute(self, operation: dict, payload: dict, cancelled: Event) -> dict:
        terminal = self.ports[operation["stage"]](operation, payload, cancelled)
        return asdict(terminal)

    @staticmethod
    def validate(operation: dict, terminal: dict) -> dict:
        if any(terminal[key] != operation[key] for key in operation):
            raise StageStopped("INVALID_TERMINAL")
        if not terminal["released"]:
            code = terminal["status"] if terminal["status"] == "STOPPED_MEMORY" else "RELEASE_UNVERIFIED"
            raise StageStopped(code, terminal["reason"])
        if terminal["status"] != "SUCCEEDED":
            raise StageStopped(terminal["status"], terminal["reason"])
        return terminal["result"]


class FixtureWorkers(SequentialWorkers):
    """Guion sintético fijo y reproducible. No abre checkpoints ni imágenes."""
    def __init__(self, bounds: dict, catalog: Path | None = None, *, audit=None):
        self.bounds = bounds
        self.catalog = catalog
        super().__init__("simulation", {
            "text": self.run, "retrieval": self.run, "panel": self.run, "question": self.run,
        }, audit or self.simulated_audit)

    @staticmethod
    def simulated_audit(state: dict) -> dict:
        result = blocks.prepare_retrieval(state, lambda text: len(text.split()))
        return {**result, "tokenizer": "simulated_whitespace"}

    def run(self, operation: dict, payload: dict, cancelled: Event) -> Terminal:
        if cancelled.wait(0.12):
            return Terminal(**operation, status="CANCELLED", released=True)
        index = operation["round"]
        stage = operation["stage"]
        result = getattr(self, stage)(payload, index)
        phases = {
            "text": ["prepare", "load_begin", "load_end", "prefill", "first_token", "decode", "generation_end", "references_released"],
            "retrieval": ["encode", "exhaustive_search"],
            "panel": ["select_profile_b"],
            "question": ["prepare_images", "generate", "validate"],
        }
        return Terminal(**operation, status="SUCCEEDED", released=True, result=result,
                        telemetry={"simulated": True, "phases": phases[stage], "postflight": "simulated"})

    @staticmethod
    def text(payload: dict, index: int) -> dict:
        sentences = (
            "The observer is in a broad pedestrian square surrounded by buildings.",
            "The square has reddish buildings with covered arcades.",
            "There is a fountain in the center of the square.",
            "A narrow street connects to the north side of the square.",
        )
        output = json.dumps([{"turn": index, "units": [{"text": sentences[index], "replaces": []}]}])
        proposal = blocks.cartographic_proposal(
            payload["state"], payload["turns"], payload["request"],
            raw_output=output, producer="synthetic fixture",
        )
        return {"raw_output": output, "producer": "synthetic fixture", "review": {
            "decision": "accepted", "proposal_sha256": blocks.digest(proposal),
            "reviewer": "fixture", "evidence": "Guion sintético con recibo de revisión de prueba",
            "checks": dict.fromkeys((*blocks.REVIEW_CHECKS, "cartographic_fidelity"), True),
        }}

    def retrieval(self, payload: dict, index: int) -> dict:
        if self.catalog and self.catalog.is_file():
            features = json.loads(self.catalog.read_text())["features"]
            points = []
            for feature in features:
                properties = feature["properties"]
                corners = feature["geometry"]["coordinates"][0][:-1]
                lon = sum(point[0] for point in corners) / len(corners)
                lat = sum(point[1] for point in corners) / len(corners)
                points.append((properties["candidate_id"], lon, lat))
        else:
            bounds = self.bounds
            points = [
                (f"fixture-{row}-{col}",
                 bounds["west"] + (col + .5) / 16 * (bounds["east"] - bounds["west"]),
                 bounds["south"] + (row + .5) / 16 * (bounds["north"] - bounds["south"]))
                for row in range(16) for col in range(16)
            ]
        # Variar el orden con cada descripción acumulada para ejercitar paneles adaptativos.
        offset = int(payload["query"]["text_sha256"][:8], 16) % len(points)
        points = points[offset:] + points[:offset]
        return {"gallery_id": "madrid-50m", "candidate_count": len(points), "exhaustive": True,
                "results": [
                    {"candidate_id": key, "rank": rank, "lon": lon, "lat": lat,
                     "score": round(.82 - rank * .0017, 6)}
                    for rank, (key, lon, lat) in enumerate(points, 1)
                ]}

    @staticmethod
    def panel(payload: dict, index: int) -> dict:
        return {"profile": "B", "images": [
            {"candidate_id": row["candidate_id"], "image_id": f"fixture-{row['candidate_id']}",
             "source": "synthetic", "width": 560, "height": 420}
            for row in payload["candidates"]
        ]}

    @staticmethod
    def question(payload: dict, index: int) -> dict:
        prompts = (
            ("¿Cómo son las fachadas que rodean la plaza?", ["¿Tienen soportales?"]),
            ("¿Qué hay en el centro de la plaza?", []),
            ("¿Cómo es la calle que sale de la plaza?", ["¿Es estrecha o ancha?"]),
        )
        question, clarifications = prompts[index]
        return {"main_question": question, "clarifications": clarifications,
                "panel_sha256": blocks.digest(payload["panel"]), "validated": True}


def operation_for(session_id: str, stage: str, index: int, source: str, payload: dict) -> dict:
    return {"operation_id": str(uuid4()), "session_id": session_id, "stage": stage, "round": index,
            "source": source, "input_sha256": blocks.digest(payload)}

