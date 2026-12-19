"""Prueba exclusivamente sintética de la comparación privada y pública."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from hashlib import sha256
from uuid import uuid4

import os

import pytest

from src.tfg_phase0 import pgx_observer_session as session
from src.tfg_phase0.factorial_observer import PROTOCOL, UNKNOWN, ObserverFailure, digest, private_write
from src.tfg_phase0.observer_custody_review import review_in_custody
from tests.test_observer_private_recovery import fixture, continuation, reseal

VARIANT = "D1-O0-V0"


def seal(data):
    data.pop("sha256", None)
    data["sha256"] = digest(data)
    return data


def example(tmp_path, *, empty=False):
    archive, calls, request = fixture(tmp_path, empty=empty)
    # Identidades de la simulación sin cambiar el UID efectivo.
    archive.manifest.update(observer_uid=995, runner_uid=994)
    seal(archive.manifest)
    manifest = seal({**archive.manifest, "parent_sha256": archive.manifest["sha256"],
                     "session_binding_sha256": sha256(Path(session.__file__).read_bytes()).hexdigest(),
                     "grant_publisher_uid": 996, "custody_only": False})
    sid = str(uuid4())
    rows = []
    for index in range(3):
        envelope = dict(session_id=sid, authorization_sha256=digest("permiso de sesión"),
                        question_terminal_sha256=digest(index), request=request)
        key = session.operation_sha256(envelope)
        grant = seal(dict(operation_sha256=key, observer_sha256=manifest["sha256"],
                          expires_at="2025-01-01T10:00:00+00:00"))
        first = archive.answer(request)
        result = {**first, "session_id":sid, "observer_sha256":manifest["sha256"], "operation_sha256":key}
        receipt = seal(dict(source=PROTOCOL, session_id=sid, variant=VARIANT, request=request,
                            request_sha256=digest(request), pgx_envelope_sha256=digest(envelope),
                            result=result, exchange_seconds=0.1))
        rows.append(dict(envelope=envelope, grant=grant, receipt=receipt))
        request = continuation(request, result["answer"])
    return archive, manifest, rows, calls


def verify(archive, manifest, rows, commitment=None):
    anchor = commitment or digest(dict(observer_sha256=manifest["sha256"], variant=VARIANT, exchanges=rows))
    return review_in_custody(archive, manifest, rows, variant=VARIANT, expected_sha256=anchor)


@pytest.mark.parametrize("empty", [True, False])
def test_three_receipts_no_regrant_no_output_data(tmp_path, empty):
    archive, manifest, rows, calls = example(tmp_path,empty=empty)
    before = {p.name:p.read_bytes() for p in archive.cache.glob("*.json")}
    result = verify(archive, manifest, rows)
    assert result["matched"] == 3 and result["complete_abstentions"] == (3 if empty else 0)
    assert all(type(v) in (int,bool) for v in result.values())
    assert not any(result[k] for k in ("certifies_b11","dispatch_allowed","issued_authorizations",
                                      "model_calls","certifies_custody","authenticates_grant_time"))
    assert len(calls) == (0 if empty else 3)
    assert before == {p.name:p.read_bytes() for p in archive.cache.glob("*.json")}


@pytest.mark.parametrize("turn", range(3))
@pytest.mark.parametrize("defect", ["answer","private","grant","terminal","private_reseal","private_id",
                                    "operation","variant","auth","question","receipt","cached","elapsed","clock"])
def test_divergence_after_independent_reseal(tmp_path,turn,defect):
    archive, manifest, rows, calls = example(tmp_path)
    row = rows[turn]
    env, grant, receipt = row["envelope"], row["grant"], row["receipt"]
    out = receipt["result"]
    other = digest("otro")
    if defect == "private":
        (archive.cache / (out["request_sha256"]+".result.json")).unlink()
    elif defect == "private_reseal":
        reseal(archive.cache / (out["request_sha256"]+".result.json"), elapsed_seconds=3.0)
    elif defect == "answer":
        out["answer"] = UNKNOWN
    elif defect == "grant":
        grant["operation_sha256"] = other
    elif defect == "terminal":
        env["question_terminal_sha256"] = rows[(turn+1)%3]["envelope"]["question_terminal_sha256"]
    elif defect == "private_id":
        out["receipt_sha256"] = other
    elif defect == "operation":
        out["operation_sha256"] = other
    elif defect == "variant":
        receipt["variant"] = "D1-O1-V1"
    elif defect == "auth":
        env["authorization_sha256"] = other
    elif defect == "question":
        env["request"]["question"]["question"] = "¿Se distingue?"
    elif defect == "receipt":
        receipt["source"] = "otro"
    elif defect == "cached":
        out["cached"] = 1
    elif defect == "elapsed":
        out["elapsed_seconds"] = 12.5
    else:
        grant["expires_at"] = "2025-01-01"
    seal(grant)
    seal(receipt)
    with pytest.raises(ValueError,match="^No se pudo conciliar el historial del observador$"):
        verify(archive,manifest,rows)
    assert len(calls)==3


@pytest.mark.parametrize("defect", ["anchor","manifest","missing","order","extra","session"])
def test_missing_or_unbound_chain(tmp_path, defect):
    archive, manifest, rows, calls = example(tmp_path)
    if defect=="manifest":
        manifest["custody_only"]=True
        seal(manifest)
    if defect=="missing":
        rows.pop()
    if defect=="order":
        rows.reverse()
    if defect=="extra":
        rows[0]["evidence"]=[]
    if defect=="session":
        rows[2]["envelope"]["session_id"]=str(uuid4())
    with pytest.raises(ValueError):
        verify(archive, manifest, rows, digest("distinto") if defect=="anchor" else None)
    assert len(calls)==3


def test_coste_incluido_solo_tras_conciliar_las_tres_respuestas(tmp_path):
    from datetime import datetime, timedelta
    from src.tfg_phase0.factorial_observer import private_read, private_write
    from src.tfg_phase0.observer_custody_review import review_included_usage
    archive, manifest, rows, calls = example(tmp_path)
    for row in rows:
        result = row["receipt"]["result"]
        path = archive.cache / (result["request_sha256"] + ".result.json")
        reseal(path, usage=dict(input_tokens=173, output_tokens=23))
        doc = private_read(path)
        result["receipt_sha256"] = doc["sha256"]
        seal(row["receipt"])
        start = datetime.fromisoformat(doc["date"])
        row["grant"]["expires_at"] = (start + timedelta(minutes=5)).isoformat()
        seal(row["grant"])
        key = result["operation_sha256"]
        quota = archive.cache / (key + ".quota.json")
        reading = dict(at=doc["date"], remaining={"codex/primary": 55})
        private_write(quota, dict(operation_sha256=key, before=reading, after=reading, status="measured"))
        private_write(archive.cache / (key + ".released.json"), dict(operation_sha256=key,
                      observer_sha256=manifest["sha256"], response_sha256=digest(
                          {k:v for k,v in result.items() if k != "cached"})))
    for p in archive.cache.glob("*.json"):
        p.chmod(0o600)
    def audit(previous=None, intervening=None):
        expected = digest(dict(observer_sha256=manifest["sha256"], variant=VARIANT, exchanges=rows))
        return review_included_usage(archive, manifest, rows, variant=VARIANT, expected_sha256=expected,
                                     previous_first=previous, previous_cached_first=intervening)

    before = {p.name:p.read_bytes() for p in archive.cache.glob("*.json")}
    report = audit()
    assert report["new_responses"] == report["measured_after"] == 3 and not report["model_calls"]
    assert report["input_tokens"] == 519 and report["output_tokens"] == 69
    assert report["remaining_before"] == report["remaining_after"] == {"codex/primary": 55}
    assert before == {p.name:p.read_bytes() for p in archive.cache.glob("*.json")}
    # La misma solicitud abre una entrega nueva con la primera generación anterior.
    from copy import deepcopy
    previous = deepcopy(rows[0])
    current = rows[0]
    first = current["receipt"]
    # Construir el caso previo con un identificador distinto al bloque verificado.
    prior_envelope = previous["envelope"]
    prior_envelope.update(session_id=str(uuid4()), authorization_sha256=digest("permiso anterior"))
    original_op = session.operation_sha256(prior_envelope)
    prior = previous["receipt"]
    prior.update(session_id=prior_envelope["session_id"], pgx_envelope_sha256=digest(prior_envelope))
    prior["result"].update(session_id=prior["session_id"], operation_sha256=original_op)
    seal(prior)
    previous["grant"]["operation_sha256"] = original_op
    seal(previous["grant"])
    first["result"]["cached"] = True
    seal(first)
    former = archive.cache / (first["result"]["operation_sha256"] + ".quota.json")
    target = archive.cache / (original_op + ".quota.json")
    former.rename(target)
    reseal(target, operation_sha256=original_op)
    released = archive.cache / (original_op + ".released.json")
    private_write(released, dict(operation_sha256=original_op, observer_sha256=manifest["sha256"],
                  response_sha256=digest({k:v for k,v in prior["result"].items() if k != "cached"})))
    released.chmod(0o600)
    with pytest.raises(ValueError, match="consumo"):
        audit()
    reopened = audit(previous)
    assert reopened["inherited_responses"] == 1 and reopened["new_responses"] == 2
    assert reopened["input_tokens"] == 519 and reopened["new_input_tokens"] == 346
    assert reopened["new_output_tokens"] == 46 and reopened["measured_after"] == 3
    # Tras un veto en Q2 puede existir otra entrega de Q1 sin consumo.
    middle = deepcopy(current)
    envelope = middle["envelope"]
    envelope.update(session_id=str(uuid4()), authorization_sha256=digest("permiso de recuperación"),
                    question_terminal_sha256=digest("terminal de recuperación"))
    key = session.operation_sha256(envelope)
    replay = middle["receipt"]
    replay.update(session_id=envelope["session_id"], pgx_envelope_sha256=digest(envelope))
    replay["result"].update(session_id=envelope["session_id"], operation_sha256=key)
    seal(replay)
    middle["grant"]["operation_sha256"] = key
    seal(middle["grant"])
    with pytest.raises(ValueError, match="consumo"):
        audit(previous, middle)
    recovered = archive.cache / (key + ".released.json")
    private_write(recovered, dict(operation_sha256=key, observer_sha256=manifest["sha256"],
                  response_sha256=digest({k:v for k,v in replay["result"].items() if k != "cached"})))
    recovered.chmod(0o600)
    assert audit(previous, middle) == dict(reopened, previous_cached_deliveries=1)
    for origin, duplicate in ((None, middle), (previous, previous), (previous, current), (previous, rows[1])):
        with pytest.raises(ValueError, match="consumo"):
            audit(origin, duplicate)
    private_write(archive.cache / (key + ".quota.json"), {"operation_sha256":key})
    with pytest.raises(ValueError, match="consumo"):
        audit(previous, middle)
    with pytest.raises(ValueError, match="consumo"):
        audit(rows[1])
    reseal(quota, after=None, status="unverified")
    report = audit(previous)
    assert report["measured_after"] == 2 and report["remaining_after"] is None
    reseal(quota, operation_sha256=digest("ajena"))
    with pytest.raises(ValueError, match="consumo"):
        audit(previous)
    assert len(calls) == 3


@pytest.mark.parametrize("event", ["valid", "missing", "expired", "revoked", "foreign"])
def test_cached_turns_require_independent_grants(tmp_path, monkeypatch, event):
    # La caché ya contiene las tres respuestas. Cambian sesión, permiso y terminal.
    archive, _, rows, calls = example(tmp_path)
    assert len(calls) == 3
    before = {p.name: p.read_bytes() for p in archive.cache.glob("*.json")}
    grants = tmp_path / "grants"
    grants.mkdir(mode=0o750)
    publisher = os.geteuid()
    # Separar los roles del constructor solo en la prueba local sin cambiar permisos del sistema.
    with monkeypatch.context() as patch:
        patch.setattr(os, "geteuid", lambda: publisher + 2)
        patch.setitem(archive.config, "runner_uid", publisher + 1)
        service = session.SessionBoundArchive(archive, grants, publisher, custody_only=False)

    sid = str(uuid4())
    permission = digest(["nueva sesión", sid])
    if event == "revoked":
        (grants / (permission + ".revoked")).touch()
    for turn, row in enumerate(rows, 1):
        envelope = dict(row["envelope"], session_id=sid, authorization_sha256=permission,
                        question_terminal_sha256=digest([sid, turn]))
        operation = session.operation_sha256(envelope)
        original = row["receipt"]["result"]
        assert operation != original["operation_sha256"]
        if event != "missing":
            deadline = datetime.now(timezone.utc) + timedelta(minutes=-5 if event == "expired" else 5)
            private_write(grants / (operation + ".json"), dict(
                operation_sha256=original["operation_sha256"] if event == "foreign" else operation,
                observer_sha256=service.manifest["sha256"], expires_at=deadline.isoformat()))
        if event == "valid":
            assert service.answer(envelope) == dict(original, cached=True, session_id=sid,
                operation_sha256=operation, observer_sha256=service.manifest["sha256"])
        else:
            with pytest.raises(ObserverFailure, match="OBSERVER_SESSION_NOT_AUTHORIZED"):
                service.answer(envelope)
    assert len(calls) == 3
    assert before == {p.name: p.read_bytes() for p in archive.cache.glob("*.json")}


@pytest.mark.parametrize("rounds", range(4))
def test_campaign_reconciles_exact_handoff_count_even_when_empty(tmp_path, monkeypatch, rounds):
    from src.tfg_phase0 import pgx_campaign, observer_custody_review as review
    archive, manifest, rows, calls = example(tmp_path)
    # Esta prueba aísla el cotejo. El perfil completo y las cuentas se prueban en test_pgx_campaign.
    monkeypatch.setattr(pgx_campaign, "check_observer", lambda given: assert_manifest(given))

    def assert_manifest(given):
        assert given == manifest

    sid = rows[0]["envelope"]["session_id"]
    permission = rows[0]["envelope"]["authorization_sha256"]
    entries = rows[:rounds]
    for entry in entries:
        grant = entry["grant"]
        key = grant["operation_sha256"]
        entry["check"] = private_write(archive.cache / (key + ".checked.json"),
                                       dict(operation_sha256=key, grant_sha256=grant["sha256"],
                                            checked_at="2025-01-01T09:59:58+00:00"))

    def anchor():
        return review.campaign_commitment(manifest["sha256"], VARIANT, entries,
                                          session_id=sid, permission_sha256=permission)

    args = dict(variant=VARIANT, expected_sha256=anchor(), session_id=sid,
                permission_sha256=permission, completed_rounds=rounds)
    result = review.review_campaign_exchanges(archive, manifest, entries, **args)
    assert result["matched"] == result["grants_checked"] == rounds
    assert not result["certifies_b11"] and not result["authenticates_grant_time"]
    assert len(calls) == 3
    for change in (dict(session_id=str(uuid4())), dict(permission_sha256=digest(4)),
                   dict(completed_rounds=(rounds+1)%4), dict(completed_rounds=True)):
        with pytest.raises(ValueError):
            review.review_campaign_exchanges(archive, manifest, entries, **{**args, **change})
    if rounds < 3:
        with pytest.raises(ValueError):
            verify(archive, manifest, entries)
    if entries:
        proof = entries[0]["check"]
        proof["checked_at"] = entries[0]["grant"]["expires_at"]
        seal(proof)
        with pytest.raises(ValueError):
            review.verify_campaign_check(proof, entries[0]["grant"])
        with pytest.raises(ValueError):
            review.review_campaign_exchanges(archive, manifest, entries, **dict(args, expected_sha256=anchor()))
