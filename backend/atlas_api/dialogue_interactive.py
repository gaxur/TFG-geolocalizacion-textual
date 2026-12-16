"""Admisión aislada para el futuro operador ordinario de DialogueVPR."""

from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from threading import Event, Lock

from src.tfg_phase0.dialogue_text_blocks import canonical_bytes, digest

from .dialogue_supervised import COMPONENTS, SupervisedStage
from .dialogue_workers import StageStopped

INTERACTIVE_COMPONENTS = {**COMPONENTS, "osm": "qwen", "vlm": "qwen3_vl_final"}


class InteractiveDeferred(RuntimeError):
    """La operación todavía no adquirió StageLease y admite otra comprobación."""

    stop_code = "INTERACTIVE_RESOURCES_BUSY"


@dataclass(frozen=True)
class ApprovedStage:
    component: str
    model_revision: str
    configuration_sha256: str
    policy_sha256: str


class InteractiveAdmission:
    """Emite una autorización nativa efímera, exclusivamente en el perfil ordinario.

    El supervisor sigue siendo el único punto de lanzamiento. Su preflight
    bajo StageLease y sus comprobaciones de cgroup y postflight son obligatorios.
    """

    def __init__(self, lease, approved: frozenset[ApprovedStage], *, clock=None):
        self.lease = lease
        self.approved = frozenset(approved)
        self._issued = {}
        self._issuance_lock = Lock()
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    def prepare(self, operation, stage: SupervisedStage, *, profile, preflight, cancelled: Event):
        expected, plan = stage.expected, stage.plan
        operation_sha = digest(expected)
        plan_sha = digest(plan)
        config = ApprovedStage(*(expected[key] for key in (
            "component", "model_revision", "configuration_sha256", "policy_sha256",
        )))
        session_id = operation["session_id"]
        native_session_matches = (expected["input"]["request"]["query_id"] == f"{session_id}-{expected['stage']}"
                                  if operation["stage"] == "question"
                                  else expected["session_id"] == f"dq-iterative-{session_id}")
        if (profile != "interactive" or config not in self.approved or stage.authorization
                or stage.supervisor.lease is not self.lease
                or expected["mode"] != "real" or plan["mode"] != "real"
                or not native_session_matches
                or plan["session_id"] != expected["session_id"]
                or operation["operation_id"] != expected["operation_id"]
                or operation["operation_id"] != plan["operation_id"]
                or expected["stage"] != f"E{operation['round']}" or plan["stage"] != expected["stage"]
                or INTERACTIVE_COMPONENTS.get(operation["stage"]) != expected["component"]
                or operation["input_sha256"] != stage.input_sha256
                or plan["operation_sha256"] != operation_sha
                or any(key in plan and plan[key] != expected[key] for key in (
                    "model_revision", "configuration_sha256", "policy_sha256",
                ))
                or (preflight is None and not stage.monitored_gpu)
                or plan["maximum_launches"] != 1 or plan["retries"] != 0):
            raise ValueError("La operación queda fuera del perfil interactivo aprobado")
        claim = self.lease.root / f"{operation_sha}.claim.json"
        if claim.exists() or stage.output.exists():
            raise ValueError("La operación ya fue consumida")
        if cancelled.is_set():
            raise ValueError("La sesión está cancelada")
        if self.lease.owner.exists():
            raise InteractiveDeferred("Recursos ocupados. Puedes volver a comprobar su disponibilidad.")
        if preflight is not None:
            proof = preflight(plan)
            if (proof["status"] != "PASS_NO_INFERENCE" or proof["exclusive_pipeline_checked"] is not True
                    or proof["expected_operation_sha256"] != operation_sha
                    or proof["verified_plan_sha256"] != plan_sha):
                raise InteractiveDeferred("El preflight no permite lanzar esta etapa.")
        with self._issuance_lock:
            if cancelled.is_set() or claim.exists() or stage.output.exists():
                raise ValueError("La operación dejó de estar disponible")
            if self.lease.owner.exists():
                raise InteractiveDeferred("Recursos ocupados después del preflight.")
            now = self.clock()
            self._issued = {key: value for key, value in self._issued.items() if value[0] > now}
            previous = self._issued.get(operation_sha)
            if previous is not None:
                _, prior_plan_sha, authorization, approved_sha256 = previous
                if prior_plan_sha != plan_sha:
                    raise ValueError("La operación ya tiene otra autorización vigente")
            else:
                expires_at = now + timedelta(minutes=2)
                authorization = {
                    "contract_version": "atlas-dq53-operator-approval-v1",
                    "operation_sha256": operation_sha, "plan_sha256": plan_sha, "mode": "real",
                    "expires_at": expires_at.isoformat(), "maximum_launches": 1, "approved": True,
                }
                approved_sha256 = sha256(canonical_bytes(authorization) + b"\n").hexdigest()
                self._issued[operation_sha] = (expires_at, plan_sha, authorization, approved_sha256)
        return replace(stage, authorization=dict(authorization), approved_sha256=approved_sha256)

    def bind(self, build_stage):
        """Adapta la factoría aislada al contrato de SupervisedWorkers."""
        def prepare(operation, payload, cancelled):
            stage, preflight = build_stage(operation, payload, cancelled)
            try:
                return self.prepare(operation, stage, profile="interactive", preflight=preflight,
                                    cancelled=cancelled)
            except InteractiveDeferred as error:
                raise StageStopped(error.stop_code, str(error)) from error

        return prepare
