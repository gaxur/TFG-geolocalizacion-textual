from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from hashlib import sha256
from importlib import import_module
from uuid import uuid4
from pathlib import Path

import pytest

from src.tfg_phase0 import pgx_trajectory_scope as scope
from src.tfg_phase0.pgx_derived_ledger import DerivedLedger, ORDINARY_PROFILES
from src.tfg_phase0.pgx_observer_dispatch import authorize_question
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest


PLAN = Path(__file__).resolve().parents[4] / "config/development_centre_trajectory_scope_v2.json"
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


@pytest.mark.parametrize("conditional", [False, True])
def test_ordinary_trajectory_derives_eighteen_slots_with_three_human_answers(sealed, tmp_path, conditional):
    document, permission, fixed = deepcopy(sealed)
    document.update(contract=scope.ORDINARY_CONTRACT)
    document["limits"].update(human_answers=3, observer_calls=0, total_model_calls=11)
    kinds = document["operation_types"]
    kinds["answer"] = {**kinds.pop("observer"), "executor": "runner_human", "model_calls": 0}
    for row in document["stage_order"]:
        if row["kind"] == "observer":
            row["id"] = row["id"].replace("observer-", "answer-")
            row["kind"] = "answer"
        row["requires"] = [key.replace("observer-q", "answer-q") for key in row["requires"]]
    if conditional:
        document["contract"] = scope.ORDINARY_CONDITIONAL_CONTRACT
        document["stage_order"][0]["requires"] = scope.CONDITIONAL_E0_PARENTS
        fixed.update(e0_native_plan="4" * 64, e0_input="3" * 64, normalization_policy="2" * 64)
    else:
        document["stage_order"][0]["requires"] = ["native_scope", "qwen_qualification", "custody_receipt"]
        fixed["qwen_qualification"] = "3" * 64
    document["fixed_inputs"] = fixed
    permission["manifest_sha256"] = digest(document)

    materialize = lambda *args: pytest.fail("La validación de presupuesto no materializa ni ejecuta")
    tmp_path.chmod(0o700)
    ledger = DerivedLedger(tmp_path, document, permission, approved_manifest=digest(document),
                           approved_permission=digest(permission), custody_sha256=fixed["custody_receipt"],
                           materialize=materialize, verify_result=materialize)
    assert ledger.profiles == ORDINARY_PROFILES
    assert ledger.profiles["answer"] == ("human-answer", 120, None)

    prefix = []
    for row in document["stage_order"]:
        operation = derive((document, permission, fixed), prefix, row["id"])
        prefix.append({"operation": operation, "terminal": result(operation)})
    assert len(prefix) == 18
    assert sum(row["operation"]["budget"]["model_calls"] for row in prefix) == 11

    if conditional:
        with pytest.raises(Denied, match="PGX_CONDITIONAL_E0_DIVERGENT"):
            derive((document, permission, fixed), [], "qwen-e0", input_sha="9" * 64)
        with pytest.raises(Denied, match="PGX_SLOT_OUT_OF_ORDER"):
            derive((document, permission, fixed), [], "ct2l-e0")
        vetoed = {**prefix[0], "terminal": result(prefix[0]["operation"], status="TERMINAL_VETO")}
        with pytest.raises(Denied, match="PGX_TERMINAL_VETO_OR_DIVERGENCE"):
            derive((document, permission, fixed), [vetoed], "ct2l-e0")

    kinds["answer"]["model_calls"] = 1
    with pytest.raises(Denied, match="PGX_INVALID_MODEL_COUNTS"):
        scope.validate_budget(document)


def test_supply_reopens_once_per_slot_with_verified_results_and_grants(tmp_path, sealed, monkeypatch):
    """Prueba el suministro de 18 posiciones sin credenciales ni modelos."""
    import os
    from scripts import pgx_publish_reserved_operation as app
    from src.tfg_phase0.pgx_derived_ledger import PROFILES
    from src.tfg_phase0.pgx_operational_registry import SessionIssuer
    from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes

    doc, approval, fixed = sealed
    uid = os.geteuid()
    for folder in ("operations", "bindings", "grants", "inbox", "questions", "state"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder).chmod(0o700 if folder == "state" else 0o2750)
    for name, value in (("permission", approval), ("document", doc)):
        (tmp_path / name).write_bytes(canonical_bytes(value))
        (tmp_path / name).chmod(0o600)
    config = {name: str(tmp_path / name) for name in ("document", "permission", "state", "operations", "bindings")}
    config.update(approved_manifest=digest(doc), approved_permission=digest(approval),
                  custody_sha256=fixed["custody_receipt"], packet_uid=uid, packets=str(tmp_path / "packets"))
    spec = dict(config=config, contract="atlas-custodian-session/v1", issuer_sha256="2"*64,
                inputs=str(tmp_path / "inbox"), observer={"sha256": "9"*64, "grants": str(tmp_path / "grants"),
                                                       "envelopes": str(tmp_path / "questions")})
    dispatch = []
    history, turns = [], []
    current = None
    state = tmp_path / "state"

    def stage_input(row):
        nonlocal current
        slot, kind = row["id"], row["kind"]
        if kind == "dq_pilot":
            current = {"round": int(slot[-1]), "question": "¿Ves bancos?", "clarifications": []}
        request = {"query_id": "test", "description": "Veo una plaza.", "question": current, "prior_turns": turns}
        profile, _, memory = PROFILES[kind]
        material = dict(profile=profile, input_sha256=digest(request), plan_sha256=digest(slot))
        if memory:
            material.update(native_operation_sha256=digest(row), native_approval_sha256="b"*64, mount_sha256="c"*64)
        send(slot, "input", history_sha256=digest(history), material=material, envelope={}, request=request)

    def send(slot, suffix, **payload):
        body = dict(permission_sha256=digest(approval), slot=slot, **payload)
        dest = tmp_path / "inbox" / f"{slot}.{suffix}.json"
        dest.write_bytes(canonical_bytes({**body, "sha256": digest(body)}))
        dest.chmod(0o600)

    def release(_):
        row = doc["stage_order"][len(history)]
        slot = row["id"]
        issued = json.loads((state / f"{slot}.issued.json").read_bytes())
        reserved = json.loads((state / f"{slot}.reserved.json").read_bytes())
        assert (state / f"{slot}.published.json").exists()
        output = digest(current) if row["kind"] == "dq_pilot" else digest(slot)
        processed = result(issued["operation"], output=output)
        evidence = {k: processed[k] for k in ("status", "output_sha256", "validated_decision_sha256",
                                               "native_terminal_sha256", "release_sha256")}
        receipt = None
        if issued["dispatch"]:
            receipt = dict(operation_sha256=issued["dispatch"]["approval"]["operation_sha256"],
                           status="SUCCEEDED", reservation_sha256=reserved["sha256"], output_sha256=output,
                           terminal_sha256="7"*64, release_sha256="8"*64)
            receipt["sha256"] = digest(receipt)
        if row["kind"] == "observer":
            envelope = json.loads((tmp_path / "questions" / f"{SESSION}-{slot}.json").read_bytes())
            assert envelope["request"]["question"] == current and envelope["request"]["prior_turns"] == turns
            turns.append({**current, "answer": "Veo bancos."})
        send(slot, "verified", issued_sha256=issued["sha256"], reservation_sha256=reserved["sha256"],
             evidence=evidence, dispatch_receipt=receipt)
        history.append(dict(operation=issued["operation"], terminal=processed))
        if len(history) < 18:
            stage_input(doc["stage_order"][len(history)])

    def run():
        return app.supply(spec, custodian_uid=uid, expected_sha256=digest(spec))

    waits = iter([InterruptedError(), None])
    def wait(seconds):
        if not history and next(waits):
            raise InterruptedError
        release(seconds)

    original = SessionIssuer.supply
    monkeypatch.setattr(SessionIssuer, "supply", lambda self, send: original(self, send, wait=wait))
    monkeypatch.setattr(app, "publish", lambda config, **kw: dispatch.append(config["slot"]))
    stage_input(doc["stage_order"][0])
    with pytest.raises(InterruptedError):
        run()
    assert dispatch == ["qwen-e0"]
    for _ in range(2):
        assert run() == {"status": "SETTLED", "slots": 18}
    assert len(set(dispatch)) == len(dispatch) == 11
    assert len(turns) == 3 and len(list(state.glob("*.reserved.json"))) == 18
    assert len(list((tmp_path / "grants").glob(f"{SESSION}-observer-*.json"))) == 3
    for _ in range(2):
        assert app.supply(spec, custodian_uid=uid, expected_sha256=digest(spec),
                          revoke_sha256="7"*64)["status"] == "REVOKED"
    marker = digest(approval) + ".revoked"
    assert (tmp_path / "grants" / marker).read_bytes() == (tmp_path / "operations" / marker).read_bytes()
    with pytest.raises(Denied, match="REVOKED"):
        run()


issuer = import_module("fases.04_integracion_ia.Infraestructura.emisor_atlas")
NOW = datetime(2001, 1, 1, tzinfo=timezone.utc)


def delegated():
    pins = {k: issuer.digest(["unit-test", k]) for k in (
        "document", "native", "plan", "packet", "release", "custody", "catalog", "worker",
        "bootstrap", "service", "input")}
    return dict(contract="atlas-administrator-e0/v1", administrator_uid=0, official=False,
                profile="qwen-text", slot="qwen-e0", calls=1, retries=0, timeout_s=240,
                memory_bytes=32 * 2**30, session_id=str(uuid4()), operation_id=str(uuid4()),
                nonce=str(uuid4()), created=NOW.isoformat(), expires=(NOW + timedelta(minutes=45)).isoformat(),
                hashes=pins)


def test_seals_and_no_privilege_extension():
    scope = delegated()
    both = issuer.issue(scope, NOW)
    assert issuer.issue(scope, NOW + timedelta(seconds=1)) == both
    permission = both["compound"]
    assert permission["authority_sha256"] == issuer.digest(scope)
    assert permission["manifest_sha256"] == scope["hashes"]["document"]
    assert permission["session_id"] == scope["session_id"]
    native = both["native"]
    assert native["approved_sha256"] == sha256(issuer.canonical(native["authorization"]) + b"\n").hexdigest()
    assert native["authorization"]["operation_sha256"] == scope["hashes"]["native"]
    assert native["authorization"]["plan_sha256"] == scope["hashes"]["plan"]
    assert native["authorization"]["maximum_launches"] == 1
    assert native["authorization"]["expires_at"] == scope["expires"] == permission["expires_at"]
    for field in scope["hashes"]:
        other = dict(scope, hashes=dict(scope["hashes"], **{field: "a" * 64}))
        assert issuer.issue(other, NOW)["compound"] != permission


@pytest.mark.parametrize("change", [
    {"administrator_uid": 1000}, {"administrator_uid": False}, {"calls": True}, {"calls": 2},
    {"retries": 1}, {"memory_bytes": 64 * 2**30}, {"timeout_s": 241}, {"official": True},
    {"slot": "qwen-e1"}, {"profile": "dq-question"}, {"arbitrary": 1}, {"nonce": "x"},
    {"session_id": "simulada"}, {"hashes": {}}, {"expires": NOW.isoformat()},
    {"expires": (NOW + timedelta(minutes=91)).isoformat()},
    {"expires": (NOW + timedelta(seconds=239)).isoformat()},
    {"created": (NOW + timedelta(seconds=1)).isoformat()},
])
def test_bad_delegation(change):
    with pytest.raises(ValueError):
        issuer.issue({**delegated(), **change}, NOW)


def test_stale_appointment():
    with pytest.raises(ValueError):
        issuer.issue(delegated(), NOW + timedelta(minutes=2))


def test_operator_has_no_service_credentials(monkeypatch):
    monkeypatch.delenv("INVOCATION_ID", raising=False)
    monkeypatch.setattr(issuer.sys, "argv", ["emisor_atlas.py"])
    with pytest.raises(ValueError):
        issuer.main()
