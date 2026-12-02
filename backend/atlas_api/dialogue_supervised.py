"""Adaptador para los supervisores existentes del runtime de host.

Las factorías de planes y la custodia de autorizaciones pertenecen al runtime
operador. FastAPI recibe el adaptador por inyección y nunca emite autorizaciones.
"""
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from threading import Event
from typing import Callable

from src.tfg_phase0 import dialogue_text_blocks as blocks

from .dialogue_workers import SequentialWorkers, StageStopped, Terminal

COMPONENTS = {"text": "qwen", "retrieval": "crosstext2loc", "question": "dq_pilot"}
INVALID_OUTPUT = {"text": "INVALID_TEXT", "retrieval": "INVALID_RANKING", "question": "INVALID_QUESTION"}


def qwen_phases(output: Path, operation_sha256: str) -> list[dict]:
    phases = []
    last_timestamp = -1
    for path in sorted((output / "phases").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        phase = data.get("phase")
        timestamp = data.get("monotonic_ns")
        if (data.get("operation_sha256") != operation_sha256 or type(timestamp) is not int
                or timestamp <= last_timestamp or path.name != f"{len(phases) + 1:02d}-{phase}.json"):
            raise ValueError("telemetría de fases Qwen divergente")
        phases.append(data)
        last_timestamp = timestamp
    return phases


def rejected_question_status(output: Path, request_sha256: str | None) -> str | None:
    if not request_sha256:
        return None
    try:
        terminal = json.loads((output / "terminal-commit.json").read_bytes())
        decision_bytes = (output / "host-decision.json").read_bytes()
        decision = json.loads(decision_bytes)
        verified = (
            terminal["contract_version"] == "dq-pilot-generation-terminal-commit-v1"
            and terminal["status"] == "HOST_REJECTED"
            and terminal["request_sha256"] == decision["request_sha256"] == request_sha256
            and terminal["refs"]["host_decision_sha256"] == sha256(decision_bytes).hexdigest()
            and terminal["refs"]["raw_commit_sha256"] == decision["raw_commit_sha256"]
            and decision["decision"] == "REJECT" and decision["publishable"] is False
        )
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return "INVALID_QUESTION" if verified else None


@dataclass(frozen=True)
class SupervisedStage:
    # Instancia de QwenCPUSupervisor, CT2LSupervisor o VisualSupervisor.
    supervisor: object
    expected: dict
    plan: dict
    output: Path
    authorization: dict
    approved_sha256: str
    input_sha256: str
    project: Callable[[dict], dict]
    telemetry: Callable[[], dict]


class SupervisedWorkers(SequentialWorkers):
    def __init__(self, prepare: Callable, select_panel: Callable):
        self.prepare = prepare
        self.select_panel = select_panel
        super().__init__("supervised", {
            "text": self.run, "retrieval": self.run, "question": self.run, "panel": self.panel,
        }, blocks.audit_clip)

    def panel(self, operation: dict, payload: dict, cancelled: Event) -> Terminal:
        if cancelled.is_set():
            return Terminal(**operation, status="CANCELLED", released=True)
        try:
            panel = self.select_panel(payload)
        except (OSError, ValueError, KeyError, TypeError) as error:
            return Terminal(**operation, status="INCOMPLETE_PANEL", released=True, reason=str(error))
        return Terminal(**operation, status="SUCCEEDED", released=True, result=panel)

    def run(self, operation: dict, payload: dict, cancelled: Event) -> Terminal:
        if cancelled.is_set():
            return Terminal(**operation, status="CANCELLED", released=True)
        try:
            stage = self.prepare(operation, payload, cancelled)
        except StageStopped as error:
            return Terminal(**operation, status=error.code, released=True, reason=str(error))
        if cancelled.is_set():
            return Terminal(**operation, status="CANCELLED", released=True)
        expected = stage.expected
        if (stage.input_sha256 != operation["input_sha256"] or expected["mode"] != "real"
                or expected["operation_id"] != operation["operation_id"]
                or expected["stage"] != f"E{operation['round']}"
                or expected["component"] != COMPONENTS[operation["stage"]]):
            return Terminal(**operation, status="INVALID_TERMINAL", released=True)
        if operation["stage"] == "question":
            request = expected.get("input", {}).get("request", {})
            if request.get("automatic_abstention", False) is not False:
                return Terminal(**operation, status="INVALID_TERMINAL", released=True)
        # run comprueba el plan y la autorización de un solo uso, reclama StageLease,
        # aplica las guardas del puerto y publica el terminal después del postflight.
        native = stage.supervisor.run(expected, stage.plan, authorization=stage.authorization,
                                      approved_sha256=stage.approved_sha256, output=stage.output)
        release = native.get("release", {})
        released = all(release.get(key) is True for key in ("verified", "worker_released", "cuda_released"))
        telemetry = {"supervisor_terminal": native}
        try:
            telemetry.update(stage.telemetry())
            if operation["stage"] == "text":
                telemetry["phases"] = qwen_phases(stage.output, stage.plan["operation_sha256"])
        except (ValueError, OSError, KeyError, TypeError) as error:
            telemetry["telemetry_error"] = str(error)
        status = native.get("status", "INVALID_TERMINAL")
        if (native.get("operation_id") != expected["operation_id"] or
                native.get("operation_sha256") != stage.plan.get("operation_sha256")):
            status = "INVALID_TERMINAL"
        if status == "FAILED" and released and operation["stage"] == "question":
            rejected = rejected_question_status(stage.output, expected["input"].get("request_sha256"))
            if rejected:
                status = rejected
        if status != "SUCCEEDED" or not released:
            return Terminal(**operation, status=status, released=released, telemetry=telemetry)
        if release.get("policy_compliant") is not True:
            return Terminal(**operation, status="INVALID_TERMINAL", released=released, telemetry=telemetry)
        try:
            result = stage.project(native)
        except (OSError, ValueError, KeyError, TypeError) as error:
            return Terminal(**operation, status=INVALID_OUTPUT[operation["stage"]],
                            released=released, telemetry=telemetry, reason=str(error))
        return Terminal(**operation, status=status, released=released, result=result, telemetry=telemetry)

