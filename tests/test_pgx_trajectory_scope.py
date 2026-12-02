from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import pytest

from src.tfg_phase0 import pgx_trajectory_scope as scope
from src.tfg_phase0.pgx_observer_dispatch import authorize_question
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest


PLAN = Path(__file__).resolve().parents[1] / "config/development_centre_trajectory_scope_v2.json"
SESSION = "399bc7e7-9b29-4205-b469-f60241b8d61a"


@pytest.fixture
def sealed():
    draft = json.loads(PLAN.read_bytes())
    all_slots = {row["id"] for row in draft["stage_order"]}
    fixed = {key: "1"*64 for row in draft["stage_order"] for key in row["requires"] if key not in all_slots}
    doc = {**draft, "fixed_inputs": fixed, "status": "SEALED_FOR_APPROVAL", "session_id": SESSION}
    permission = {"approved": True, "manifest_sha256": digest(doc), "authority_sha256": "2"*64,
                  "session_id": SESSION, "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()}
    return doc, permission, fixed


def derive(sealed, prefix, slot, input_sha="3"*64):
    document, permission, fixed = sealed
    return scope.child(document, permission, prefix, fixed, stage_id=slot,
                       input_sha256=input_sha, plan_sha256="4"*64)


def result(operation, status="ADMITTED_AND_RELEASED", output="5"*64):
    return scope.terminal(operation, status=status, output_sha256=output, validated_decision_sha256="6"*64,
                          native_terminal_sha256="7"*64, release_sha256="8"*64)


def test_manifest_cannot_execute_and_wrong_budget_is_rejected(sealed):
    draft = json.loads(PLAN.read_bytes())
    _, approval, _ = sealed
    with pytest.raises(Denied, match="PGX_TRAJECTORY_NOT_AUTHORIZED"):
        scope.child(draft, approval, [], {}, stage_id="qwen-e0", input_sha256="3"*64, plan_sha256="4"*64)
    draft["limits"]["retries"] = 1
    with pytest.raises(Denied, match="PGX_INVALID_BUDGET"):
        scope.validate_budget(draft)


def test_all_18_children_chain_in_order_and_reject_veto(sealed):
    document, _, _ = sealed
    prefix = []
    for row in document["stage_order"]:
        operation = derive(sealed, prefix, row["id"])
        prefix.append({"operation": operation, "terminal": result(operation)})
    assert len(set(digest(row["operation"]) for row in prefix)) == 18
    with pytest.raises(Denied, match="PGX_SLOT_OUT_OF_ORDER"):
        derive(sealed, prefix, "handoff")
    truncated = deepcopy(prefix[:2])
    with pytest.raises(Denied, match="PGX_SLOT_OUT_OF_ORDER"):
        derive(sealed, truncated, "observer-q1")
    truncated[1]["terminal"]["release_sha256"] = "9"*64
    with pytest.raises(Denied, match="PGX_TERMINAL_VETO_OR_DIVERGENCE"):
        derive(sealed, truncated, "panel-q1")
    truncated[1]["terminal"] = result(truncated[1]["operation"], "TERMINAL_VETO")
    with pytest.raises(Denied, match="PGX_TERMINAL_VETO_OR_DIVERGENCE"):
        derive(sealed, truncated, "panel-q1")


def test_observer_grant_is_one_slot_for_main_and_clarifications(sealed, tmp_path):
    document, approval, _ = sealed
    question = {"round": 1, "question": "¿Ves un puente?",
                "clarifications": ["¿Tiene arcos?", "¿El material visible es piedra?"]}
    request = {"query_id": "test", "description": "Veo una plaza.", "question": question, "prior_turns": []}
    prefix = []
    for row in document["stage_order"][:4]:
        operation = derive(sealed, prefix, row["id"])
        prefix.append({"operation": operation, "terminal": result(
            operation, output=digest(question) if row["kind"] == "dq_pilot" else "5"*64)})
    operation = derive(sealed, prefix, "observer-q1", digest(request))
    target = tmp_path / "grants"
    target.mkdir(mode=0o750)
    target.chmod(0o2750)
    args = {"approval": approval, "request": request, "observer_sha256": "9"*64, "expires_at": approval["expires_at"]}
    first = authorize_question(target, operation, prefix[-1]["terminal"], **args)
    assert authorize_question(target, operation, prefix[-1]["terminal"], **args) == first
    with pytest.raises(Denied, match="PGX_QUESTION_SLOT_ALREADY_USED"):
        authorize_question(target, operation, prefix[-1]["terminal"], **{**args, "observer_sha256": "a"*64})
    with pytest.raises(Denied, match="PGX_QUESTION_SCOPE_DIVERGENT"):
        authorize_question(target, operation, prefix[-1]["terminal"], **{
            **args, "request": {**request, "question": {**question, "question": "¿Hay árboles?"}}})
