"""Contrato único fail-closed de autorización one-shot para Worker V11/V9a."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Mapping

CONTRACT = "visual-v9a-one-shot-authorization-v1"
REQUIRED = {
    "schema_version", "contract_version", "authorization_id", "status",
    "approved", "gpu_authorized", "authorization_source", "runtime_manifest_sha256",
    "profile_sha256", "request_sha256", "worker_sha256", "worker_support_sha256",
    "policy_sha256", "outcome_policy_sha256", "execution_supervisor_sha256",
    "query_id", "stage", "maximum_calls", "maximum_model_loads",
    "maximum_new_tokens", "automatic_retries", "fallback_permitted", "batching",
    "qwen_text_calls", "ct2l_calls", "qwen3_vl_calls", "ground_truth_permitted",
    "h38_h61_permitted", "human_answers_permitted", "e1_permitted",
    "network_permitted", "output_root", "one_shot", "reusable",
    "authorization_consumed"
}


class VisualAuthorizationV9aError(ValueError):
    pass


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def authorization_id(document: Mapping[str, Any]) -> str:
    payload = {key: value for key, value in document.items() if key != "authorization_id"}
    return "visual-v9a-authorization-sha256-" + hashlib.sha256(canonical(payload)).hexdigest()


def validate_authorization_v9a(document: Mapping[str, Any], *, profile_path: Path, request_path: Path, output_root: Path, runtime_manifest_sha256: str, expected_supervisor_sha256: str | None = None, require_approved: bool = True, output_guard_root: Path | None = None) -> dict[str, Any]:
    missing = sorted(REQUIRED - set(document))
    if missing:
        raise VisualAuthorizationV9aError("campos obligatorios ausentes: " + ",".join(missing))
    if document.get("schema_version") != "1.0" or document.get("contract_version") != CONTRACT:
        raise VisualAuthorizationV9aError("contrato de autorización incompatible")
    if document.get("authorization_id") != authorization_id(document):
        raise VisualAuthorizationV9aError("authorization_id divergente")
    if require_approved and (document.get("status") != "OPERATOR_AUTHORIZED" or document.get("approved") is not True or document.get("gpu_authorized") is not True):
        raise VisualAuthorizationV9aError("autorización no aprobada")
    if document.get("profile_sha256") != sha(profile_path) or document.get("request_sha256") != sha(request_path):
        raise VisualAuthorizationV9aError("hash profile/request divergente")
    profile = json.loads(profile_path.read_text())
    expected = {
        "runtime_manifest_sha256": runtime_manifest_sha256,
        "worker_sha256": profile.get("worker_sha256"),
        "worker_support_sha256": profile.get("worker_support_sha256"),
        "policy_sha256": profile.get("grounding_policy_sha256"),
        "outcome_policy_sha256": profile.get("outcome_policy_sha256"),
        "query_id": "H28", "stage": "E0", "maximum_calls": 1,
        "maximum_model_loads": 1, "maximum_new_tokens": 512,
        "automatic_retries": 0, "fallback_permitted": False, "batching": False,
        "qwen_text_calls": 0, "ct2l_calls": 0, "qwen3_vl_calls": 1,
        "ground_truth_permitted": False, "h38_h61_permitted": False,
        "human_answers_permitted": False, "e1_permitted": False,
        "network_permitted": False, "output_root": str(output_root),
        "one_shot": True, "reusable": False, "authorization_consumed": False,
    }
    if expected_supervisor_sha256 is not None:
        expected["execution_supervisor_sha256"] = expected_supervisor_sha256
    divergent = sorted(key for key, value in expected.items() if document.get(key) != value)
    if divergent:
        raise VisualAuthorizationV9aError("campos de identidad/presupuesto divergentes: " + ",".join(divergent))
    if not re.fullmatch(r"[0-9a-f]{64}", str(document.get("execution_supervisor_sha256", ""))):
        raise VisualAuthorizationV9aError("identidad supervisor inválida")
    guarded = output_root if output_guard_root is None else output_guard_root
    if guarded.exists():
        raise VisualAuthorizationV9aError("output one-shot preexistente")
    return {"contract_version": CONTRACT, "authorization_id": document["authorization_id"], "profile_sha256": document["profile_sha256"], "request_sha256": document["request_sha256"], "runtime_manifest_sha256": runtime_manifest_sha256, "budget": {"maximum_calls": 1, "maximum_model_loads": 1, "maximum_new_tokens": 512, "automatic_retries": 0}, "approved": True, "one_shot": True}


def validate_pending_request_v9a(document: Mapping[str, Any], *, manifest_path: Path, profile_path: Path, request_path: Path, output_root: Path) -> dict[str, Any]:
    required = {"schema_version", "contract_version", "status", "approved", "gpu_authorized", "manifest_sha256", "profile_sha256", "request_sha256", "maximum_calls", "maximum_model_loads", "qwen_text_calls", "ct2l_calls", "qwen3_vl_calls", "proposed_future_limits_not_authorized", "automatic_retries", "fallback_permitted", "output_root", "previous_authorization_consumed_sha256"}
    missing = sorted(required - set(document))
    if missing:
        raise VisualAuthorizationV9aError("campos pending ausentes: " + ",".join(missing))
    expected = {"schema_version": "1.0", "contract_version": "dq-dev640-v9a-recovery-authorization-request-v1", "status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False, "manifest_sha256": sha(manifest_path), "profile_sha256": sha(profile_path), "request_sha256": sha(request_path), "maximum_calls": 0, "maximum_model_loads": 0, "qwen_text_calls": 0, "ct2l_calls": 0, "qwen3_vl_calls": 0, "automatic_retries": 0, "fallback_permitted": False, "output_root": str(output_root)}
    divergent = sorted(key for key, value in expected.items() if document.get(key) != value)
    proposal = document.get("proposed_future_limits_not_authorized", {})
    if proposal != {"qwen3_vl_calls": 1, "qwen3_vl_loads": 1, "maximum_new_tokens": 512}:
        divergent.append("proposed_future_limits_not_authorized")
    if divergent:
        raise VisualAuthorizationV9aError("solicitud pending divergente: " + ",".join(sorted(set(divergent))))
    if not re.fullmatch(r"[0-9a-f]{64}", str(document.get("previous_authorization_consumed_sha256", ""))):
        raise VisualAuthorizationV9aError("lineage de autorización consumida inválido")
    if not output_root.is_dir() or list(output_root.iterdir()):
        raise VisualAuthorizationV9aError("output pending ausente o no vacío")
    return {"status": "PENDING_VALIDATED", "manifest_sha256": expected["manifest_sha256"], "profile_sha256": expected["profile_sha256"], "request_sha256": expected["request_sha256"], "effective_budget": {"maximum_calls": 0, "maximum_model_loads": 0}, "future_budget_not_authorized": proposal}
