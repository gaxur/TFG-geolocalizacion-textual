"""Pruebas del flujo offline. Los workers y revisiones son dobles."""
from dataclasses import replace
import json
from pathlib import Path
import time
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

from backend.atlas_api.dialogue_sessions import HISTORICAL_QUESTION_POLICY
from backend.atlas_api.dialogue_workers import FixtureWorkers, Terminal
from backend.atlas_api.main import create_app
from backend.atlas_api.settings import Settings
from src.tfg_phase0 import dialogue_text_blocks as blocks

PREFIX = "/api/v1/dialogue/sessions"
DESCRIPTION = "  Estoy en una plaza peatonal.  "


def app(root, worker_factory=FixtureWorkers):
    settings = Settings(Path("config/madrid_f46_retriever.json"), Path("config/madrid.yaml"),
                        "", "", (), dialogue_root=root, dialogue_reserve_size=50)
    return create_app(settings=settings, dialogue_workers=worker_factory(settings.region_bbox()))


def start(client, mode="normal"):
    body = {"id": str(uuid4()), "description": DESCRIPTION, "mode": mode}
    response = client.post(PREFIX, json=body)
    assert response.status_code == 202
    assert response.json()["description"] == DESCRIPTION
    return body, f"{PREFIX}/{body['id']}"


def wait(client, path, status):
    for _ in range(150):
        result = client.get(path).json()
        if result["status"] == status:
            return result
        if result["status"] in {"stopped", "completed", "cancelled"}:
            pytest.fail(str({key: result[key] for key in ("status", "stop_code")}))
        time.sleep(.02)
    pytest.fail(f"No se alcanzó {status}: {result['status']}")


class UnitsFixtureWorkers(FixtureWorkers):
    flexible_units_only = True

    @staticmethod
    def text(payload, index):
        if index == 0:
            return FixtureWorkers.text(payload, index)
        legacy_request = blocks.cartographic_request(payload["state"], payload["turns"], arm="flexible")
        legacy = FixtureWorkers.text({**payload, "request": legacy_request}, index)
        raw = json.dumps([{"text": unit["text"]} for unit in json.loads(legacy["raw_output"])[0]["units"]])
        proposal = blocks.cartographic_proposal(payload["state"], payload["turns"], payload["request"],
                                              raw_output=raw, producer=legacy["producer"])
        return {**legacy, "raw_output": raw,
                "review": {**legacy["review"], "update_kind": "append", "proposal_sha256": blocks.digest(proposal)}}


class LocalTextFixtureWorkers(UnitsFixtureWorkers):
    def review_text(self, operation, proposal, *, mode, directed):
        assert directed is False
        return {
            "decision": "accepted", "update_kind": "append", "proposal_sha256": blocks.digest(proposal),
            "reviewer": "fixture", "evidence": "Control textual local del doble",
            "checks": dict.fromkeys((*blocks.REVIEW_CHECKS, "cartographic_fidelity"), True),
        }


@pytest.mark.parametrize("worker_factory", [FixtureWorkers, UnitsFixtureWorkers, LocalTextFixtureWorkers])
def test_flexible_e0_e3_and_sse(tmp_path, worker_factory):
    with TestClient(app(tmp_path, worker_factory)) as client:
        original, path = start(client)
        assert client.post(PREFIX, json=original).json()["id"] == original["id"]
        assert client.post(PREFIX, json={**original, "mode": "witness"}).status_code == 409
        for index in range(1, 4):
            state = wait(client, path, "awaiting_answer")
            assert state["turns"][-1]["round"] == index
            assert state["rankings"][-1]["round"] == index - 1
            literal = {"round": index, "answer": f"  Respuesta {index}. "}
            assert client.post(f"{path}/answers", json=literal).status_code == 202
            assert client.post(f"{path}/answers", json=literal).status_code == 202
            assert client.post(f"{path}/answers", json={**literal, "answer": "Otra"}).status_code == 409
        state = wait(client, path, "completed")
        assert state["stop_code"] == "MAX_ROUNDS"
        assert [row["round"] for row in state["rankings"]] == [0, 1, 2, 3]
        assert all(len(row["results"]) == 10 for row in state["rankings"])
        events = client.get(f"{path}/events", headers={"Last-Event-ID": str(state["revision"] - 2)})
        assert events.status_code == 200
        assert events.text.count("event: transition") == 2
        assert 'event: transition\ndata: ' in events.text
        assert "candidate_id" not in events.text
        assert client.post(f"{path}/cancel").json()["status"] == "completed"

    saved = json.loads((tmp_path / f"{original['id']}.json").read_text())
    assert all(len(row["reserve"]) == 50 and len(row["ranking"]["results"]) == 256 for row in saved["rankings"])
    assert all(row["reserve"] == row["ranking"]["results"][:50] for row in saved["rankings"])
    assert len({row["images"][0]["candidate_id"] for row in saved["panels"]}) == 3
    assert len(saved["text_state"]["events"]) == 4
    assert saved["text_state"]["original"]["literal"] == DESCRIPTION
    assert len(saved["workers"]) == 14
    assert all(row["terminal"]["released"] and row["terminal"]["telemetry"]["simulated"] for row in saved["workers"])
    assert all(right["query"]["text"].startswith(left["query"]["text"] + " ")
               for left, right in zip(saved["rankings"], saved["rankings"][1:]))
    assert saved["turns"][2]["answer"] == "  Respuesta 3. "
    with TestClient(app(tmp_path, worker_factory)) as client:
        assert client.get(path).json() == state


def test_legacy_question_review_pause_reuses_the_local_terminal(tmp_path):
    from backend.atlas_api.dialogue_sessions import atomic

    with TestClient(app(tmp_path, LocalTextFixtureWorkers)) as client:
        original, path = start(client)
        published = wait(client, path, "awaiting_answer")

    snapshot = tmp_path / f"{original['id']}.json"
    saved = json.loads(snapshot.read_bytes())
    workers = saved["workers"]
    missing_receipt = tmp_path / "question-review.json"
    saved["turns"] = []
    saved["events"][-1]["status"] = saved["status"] = "awaiting_question_review"
    saved["pending"] = {"ready_file": str(missing_receipt), "stage": "question"}
    atomic(snapshot, saved)

    with TestClient(app(tmp_path, LocalTextFixtureWorkers)) as client:
        client.app.state.dialogue.resume_pending()
        resumed = wait(client, path, "awaiting_answer")
        assert resumed["turns"] == published["turns"]

    current = json.loads(snapshot.read_bytes())
    assert current["workers"] == workers
    assert "pending" not in current
    assert not missing_receipt.exists()


def test_witness_projection_and_early_finish(tmp_path):
    with TestClient(app(tmp_path)) as client:
        lease, path = start(client, "witness")
        state = wait(client, path, "awaiting_answer")
        assert state["turns"][0]["question"]
        assert client.post(f"{path}/finish").json()["stop_code"] == "USER_FINISHED"
        state = client.get(path).json()
        for key in ("rankings", "panels", "search_area", "workers", "queries", "reserve", "text_state"):
            assert key not in state
        event_text = client.get(f"{path}/events").text
        for value in ("candidate_id", "raw_output", "score", "sha256", "landmark"):
            assert value not in event_text
        saved = json.loads((tmp_path / f"{lease['id']}.json").read_text())
        assert len(saved["rankings"]) == 1


def test_cancel_during_processing(tmp_path):
    with TestClient(app(tmp_path)) as client:
        bookmark, path = start(client)
        client.post(f"{path}/cancel")
        wait(client, path, "cancelled")
        persisted = json.loads((tmp_path / f"{bookmark['id']}.json").read_text())
    assert [event["id"] for event in persisted["events"]] == list(range(1, len(persisted["events"]) + 1))
    assert any(event["status"] == "cancelling" for event in persisted["events"])
    assert not persisted["rankings"]


class FaultWorkers(FixtureWorkers):
    def __init__(self, bbox, fault):
        super().__init__(bbox)
        self.fault = fault
        self.audit = self.audit_fault

    def audit_fault(self, state):
        if self.fault == "BLOCKED_TEXT_BUDGET":
            return blocks.prepare_retrieval(state, lambda _: 299)
        return self.simulated_audit(state)

    def run(self, operation, payload, cancelled):
        if self.fault == "STOPPED_MEMORY" and operation["stage"] == "text":
            return Terminal(**operation, status=self.fault, released=True, telemetry={"phase": "prefill"})
        terminal = super().run(operation, payload, cancelled)
        result = terminal.result
        if self.fault == "INVALID_TEXT" and operation["stage"] == "text":
            result["review"]["decision"] = "rejected"
        if self.fault == "INCOMPLETE_PANEL" and operation["stage"] == "panel":
            result["images"].pop()
        if self.fault == "INVALID_QUESTION" and operation["stage"] == "question":
            result["validated"] = False
        if self.fault == "RELEASE_UNVERIFIED" and operation["stage"] == "text":
            return replace(terminal, released=False)
        return terminal


@pytest.mark.parametrize("fault,rankings", [
    ("STOPPED_MEMORY", 0), ("RELEASE_UNVERIFIED", 0), ("BLOCKED_TEXT_BUDGET", 0),
    ("INVALID_TEXT", 0), ("INCOMPLETE_PANEL", 1), ("INVALID_QUESTION", 1),
])
def test_failed_stages_stop_and_keep_last_ranking(tmp_path, fault, rankings):
    with TestClient(app(tmp_path, lambda bbox: FaultWorkers(bbox, fault))) as client:
        original, path = start(client)
        stopped = wait(client, path, "stopped")
        assert stopped["stop_code"] == fault
        assert len(stopped["rankings"]) == rankings
        assert stopped["turns"] == []
    saved = json.loads((tmp_path / f"{original['id']}.json").read_text())
    if fault == "BLOCKED_TEXT_BUDGET":
        assert saved["queries"][-1]["accumulated"]["positions"] == 301
        assert [row["operation"]["stage"] for row in saved["workers"]] == ["text"]


@pytest.mark.parametrize("failure,released,status,code", [
    ("INVALID_QUESTION", True, "completed", "INVALID_QUESTION"),
    ("INVALID_QUESTION", False, "stopped", "RELEASE_UNVERIFIED"),
    ("STOPPED_MEMORY", True, "stopped", "STOPPED_MEMORY"),
    ("FAILED", True, "stopped", "FAILED"),
])
def test_historical_question_fallback_closes_only_released_invalid_questions(tmp_path, failure, released, status, code):
    class FallbackWorkers(UnitsFixtureWorkers):
        def run(self, operation, payload, cancelled):
            if operation["round"] == 1 and operation["stage"] == "question":
                assert not payload.get("automatic_abstention")
                return Terminal(**operation, status=failure, released=released, reason="fixture")
            return super().run(operation, payload, cancelled)

    with TestClient(app(tmp_path, FallbackWorkers)) as client:
        original, path = start(client)
        initial = wait(client, path, "awaiting_answer")
        store = client.app.state.dialogue
        with store.lock:
            session = store.load(original["id"])
            session["question_policy"] = HISTORICAL_QUESTION_POLICY
            store.save(session)
        assert client.post(f"{path}/answers", json={"round": 1, "answer": "  Veo soportales. "}).status_code == 202
        final = wait(client, path, status)
        assert final["stop_code"] == code
        assert final["completed_rounds"] == len(final["turns"]) == 1
        assert final["turns"][0]["answer"] == "  Veo soportales. "
        assert final["rankings"][0] == initial["rankings"][0]
        assert len(final["rankings"][1]["results"]) == 10
        events = client.get(f"{path}/events", headers={"Last-Event-ID": str(final["revision"] - 1)})
        assert f'"code": "{code}"' in events.text
        saved = store.load(original["id"])
        assert "abstention" not in saved
        last = saved["rankings"][-1]
        assert last["reserve"] == last["ranking"]["results"][:50]
        attempts = [r for r in saved["workers"] if r["operation"]["stage"] == "question"]
        assert len(attempts) == 2


def test_abandoned_operation_reconciles_without_launch(tmp_path):
    with TestClient(app(tmp_path)) as client:
        original, path = start(client)
        state = wait(client, path, "awaiting_answer")
    target = tmp_path / f"{original['id']}.json"
    saved = json.loads(target.read_text())
    saved["status"] = "question"
    saved["workers"][-1]["status"] = "running"
    target.write_text(json.dumps(saved))
    with TestClient(app(tmp_path)) as client:
        stopped = wait(client, path, "stopped")
        assert stopped["stop_code"] == "WORKER_INTERRUPTED"
        assert stopped["rankings"] == state["rankings"]
    assert json.loads(target.read_text())["workers"][-1]["status"] == "interrupted"



@pytest.mark.parametrize("provider", ["mapillary", "commons"])
def test_panel_evidence_is_bound_to_normal_session_and_digest(tmp_path, provider):
    from hashlib import sha256

    from backend.atlas_api.dialogue_sessions import atomic

    media = tmp_path / "panel"
    media.mkdir()
    image = media / "I1.jpg"
    image.write_bytes(b"local-evidence")
    with TestClient(app(tmp_path)) as client:
        for mode in ("normal", "witness"):
            original, path = start(client, mode)
            wait(client, path, "awaiting_answer")
            assert client.post(f"{path}/finish").status_code == 200
            snapshot = tmp_path / f"{original['id']}.json"
            state = json.loads(snapshot.read_bytes())
            state["source"] = "supervised"
            photo = {"rank": 1, "source": provider, "logical_path": image.name,
                     "sha256": sha256(image.read_bytes()).hexdigest()}
            if provider == "commons":
                photo["provenance"] = {"source": provider, "author": "Autor de prueba", "license": "cc-by-4.0",
                                       "license_url": "https://creativecommons.org/licenses/by/4.0/",
                                       "original": "https://commons.wikimedia.org/wiki/File:Ejemplo.jpg"}
            state["panels"] = [{"round": 0, "media_directory": str(media), "images": [photo]}]
            atomic(snapshot, state)
            view = client.get(path).json()
            evidence = client.get(f"{path}/evidence/0/1")
            if mode == "witness":
                assert evidence.status_code == 404
                assert "evidence" not in view and "operations" not in view
            elif provider == "commons":
                assert evidence.status_code == 404
                assert view["evidence"] == {"0": []}
                assert "evidence_credits" not in view
            else:
                assert view["evidence"] == {"0": [1]}
                assert evidence.headers["cache-control"] == "private, no-store"
                assert evidence.content == b"local-evidence"
                image.write_bytes(b"divergent")
                assert client.get(f"{path}/evidence/0/1").status_code == 404
                image.write_bytes(b"local-evidence")


def test_waiting_for_operator_survives_restart_without_launching(tmp_path):
    from backend.atlas_api.dialogue_sessions import atomic
    from backend.atlas_api.dialogue_workers import StagePending

    authorizations = tmp_path / "operator"
    authorizations.mkdir()
    approval = authorizations / "authorization.operator.json"
    attempts = []

    class PendingWorkers(FixtureWorkers):
        def run(self, operation, payload, cancelled):
            assert operation["stage"] == "text"
            attempts.append(operation["operation_id"])
            if not approval.exists():
                scope = {"operation_id": operation["operation_id"]}
                atomic(approval.with_name("authorization.request.json"), scope)
                raise StagePending("awaiting_authorization", approval)
            return Terminal(**operation, status="AUTHORIZATION_INVALID", released=True)

    with TestClient(app(tmp_path, PendingWorkers)) as client:
        body, path = start(client)
        wait(client, path, "awaiting_authorization")
        assert client.post(PREFIX, json=body).json()["status"] == "awaiting_authorization"
    assert len(attempts) == 1

    instance = app(tmp_path, PendingWorkers)
    with TestClient(instance) as client:
        instance.state.dialogue.resume_pending()
        assert client.get(path).json()["status"] == "awaiting_authorization"
        assert len(attempts) == 1
        atomic(approval, {})
        instance.state.dialogue.resume_pending()
        for _ in range(100):
            state = client.get(path).json()
            if state["status"] == "stopped":
                break
            time.sleep(.02)
        assert state["stop_code"] == "AUTHORIZATION_INVALID"
    assert len(attempts) == 2 and attempts[0] == attempts[1]


def test_retrieval_preflight_recovery_requires_bound_unlaunched_failure(tmp_path):
    from backend.atlas_api.dialogue_sessions import DialogueSessions

    service = DialogueSessions.__new__(DialogueSessions)
    service.root = tmp_path / "sessions"
    sid, operation_id = str(uuid4()), str(uuid4())
    payload = {"query": {"status": "READY_FOR_CT2L"}, "reserve_size": 50}
    session = {
        "id": sid, "status": "stopped", "stop_code": "PREFLIGHT_FAILED", "round": 0,
        "stop_detail": "Preflight no conforme", "rankings": [], "queries": [payload["query"]],
        "source": "supervised", "reserve_size": 50,
        "workers": [
            {"operation": {"stage": "text", "round": 0}, "status": "STOPPED_MEMORY", "terminal": {"released": False}},
            {"operation": {"stage": "text", "round": 0}, "status": "SUCCEEDED", "terminal": {"released": True}},
            {"operation": {"stage": "retrieval", "round": 0, "operation_id": operation_id,
                           "input_sha256": blocks.digest(payload)},
             "status": "PREFLIGHT_FAILED", "terminal": {"released": True}},
        ],
    }
    operation = tmp_path / "operations" / operation_id
    operation.mkdir(parents=True)
    (operation / "preparation-error.json").write_text(json.dumps({
        "code": "PREFLIGHT_FAILED", "detail": "Preflight no conforme",
    }))
    receipt = {"session_id": sid, "session_sha256": blocks.digest(session),
               "prior_retrieval_operation_id": operation_id}
    path = service.root / ".retrieval-preflight-recovery" / f"{sid}.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(receipt))
    assert service.retrieval_preflight_recovery(session) == receipt
    assert service.retrieval_preflight_recovery({**session, "stop_detail": "otro fallo"}) is None
    path.write_text(json.dumps({**receipt, "session_sha256": "0" * 64}))
    assert service.retrieval_preflight_recovery(session) is None
    path.write_text(json.dumps(receipt))
    (operation / "authorization.operator.json").touch()
    assert service.retrieval_preflight_recovery(session) is None
    (operation / "authorization.operator.json").unlink()
    from types import SimpleNamespace

    checked = []
    service.workers = SimpleNamespace(source="supervised",
                                      verify_retrieval_e0_recovery=lambda state, data: checked.append(data))
    enqueued = []
    def enqueue(state):
        state["status"] = "queued"
        enqueued.append(state["id"])

    service.enqueue = enqueue
    previous = session["workers"].copy()
    service.resume_retrieval_preflight(session, receipt)
    assert checked == [payload] and enqueued == [sid]
    assert session["workers"][:-1] == previous[:-1]
    assert session["queries"] == [payload["query"]]
    new = session["workers"][-1]["operation"]
    assert new["stage"] == "retrieval" and new["operation_id"] != operation_id
    assert new["input_sha256"] == previous[-1]["operation"]["input_sha256"]
    assert session["retrieval_preflight_recoveries"][0]["prior_retrieval"] == previous[-1]
    assert service.retrieval_preflight_recovery(session) is None


@pytest.mark.parametrize("parallel", [False, True])
def test_h26_question_recovery_preserves_e0_and_consumes_the_bound_receipt(tmp_path, parallel):
    from types import SimpleNamespace

    from backend.atlas_api.dialogue_h26 import (
        DQ_PARALLEL_VALIDATION, DQ_THP_VALIDATION, H26_SESSION, Q1_STOP_OPERATION, Q1_THP_STOP_OPERATION,
    )
    from backend.atlas_api.dialogue_sessions import DialogueSessions

    prior_id = Q1_THP_STOP_OPERATION if parallel else Q1_STOP_OPERATION
    session = {
        "id": H26_SESSION, "status": "stopped", "stop_code": "STOPPED_MEMORY", "round": 0,
        "stop_detail": "STOPPED_MEMORY", "turns": [],
        "rankings": [{"round": 0}], "panels": [{"round": 0}],
        "workers": [
            {"operation": {"stage": "retrieval"}, "status": "SUCCEEDED"},
            {"operation": {"stage": "question", "operation_id": prior_id},
             "status": "STOPPED_MEMORY", "terminal": {"released": True}},
        ],
    }
    if parallel:
        session["question_memory_recoveries"] = [{"prior_question_operation_id": Q1_STOP_OPERATION}]
    service = DialogueSessions.__new__(DialogueSessions)
    service.root = tmp_path / "sessions"
    verified, queued = [], []
    service.workers = SimpleNamespace(
        verify_h26_question_stop=lambda state, validation: verified.append((state["id"], validation)))
    service.enqueue = lambda state: queued.append(state["id"])
    validation = {"status": "PASS_WORKER_THP_DISABLED", "worker_sha256": "a" * 64}
    validation_name = DQ_PARALLEL_VALIDATION if parallel else DQ_THP_VALIDATION
    (tmp_path / validation_name).write_text(json.dumps(validation))
    receipt = {"session_id": H26_SESSION, "session_sha256": blocks.digest(session),
               "prior_question_operation_id": prior_id, "validation_sha256": blocks.digest(validation)}
    directory = ".question-parallel-recovery" if parallel else ".question-memory-recovery"
    path = service.root / directory / f"{H26_SESSION}.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({**receipt, "session_sha256": "b" * 64}))
    service.resume_h26_question(session)
    assert not verified and not queued

    path.write_text(json.dumps(receipt))
    ranking, panel, prior = session["rankings"][0], session["panels"][0], session["workers"][-1]
    service.resume_h26_question(session)
    assert verified == [(H26_SESSION, validation)] and queued == [H26_SESSION]
    assert session["rankings"][0] is ranking and session["panels"][0] is panel
    assert session["question_memory_recoveries"][-1]["prior_question"] is prior
    assert [worker["operation"]["stage"] for worker in session["workers"]] == ["retrieval"]
    service.resume_h26_question(session)
    assert queued == [H26_SESSION]


@pytest.mark.parametrize("released", [True, False])
def test_manual_qwen_e0_preparation_preserves_history(tmp_path, released):
    from backend.atlas_api.dialogue_workers import SequentialWorkers, StagePending

    preparations = []
    release_checks = []
    approval = tmp_path / "operations" / "authorization.operator.json"
    approval.parent.mkdir()

    class StoppedQwen(SequentialWorkers):
        def __init__(self, _bounds):
            super().__init__("supervised", {"text": self.text}, None)

        def text(self, operation, payload, _cancelled):
            preparations.append(operation)
            if len(preparations) == 1:
                return Terminal(**operation, status="STOPPED_MEMORY", released=released,
                                telemetry={"phases": [], "postflight": "original"})
            assert not approval.exists()
            assert payload["state"]["original"]["literal"] == DESCRIPTION
            approval.with_name("authorization.request.json").write_text(json.dumps({
                "operation_id": operation["operation_id"], "status": "PENDING_OPERATOR_AUTHORIZATION",
            }))
            raise StagePending("awaiting_authorization", approval)

        @staticmethod
        def verify_qwen_e0_release(record):
            from backend.atlas_api.dialogue_sessions import Conflict

            assert record["terminal"]["released"] is released
            release_checks.append(record["operation"]["operation_id"])
            if len(release_checks) == 1:
                raise Conflict("StageLease ocupado")

    with TestClient(app(tmp_path, StoppedQwen)) as client:
        original, path = start(client)
        store = client.app.state.dialogue
        for _ in range(150):
            if client.get(path).json()["status"] == "stopped":
                break
            time.sleep(.02)
        before = store.load(original["id"])
        assert before["stop_code"] == "STOPPED_MEMORY"
        terminal = before["workers"][-1]
        old_operation = terminal["operation"]
        historical = tmp_path / f"{uuid4()}.json"
        historical.write_text(json.dumps(before))
        historical_bytes = historical.read_bytes()

        endpoint = f"{path}/qwen-e0/prepare"
        stale = {"previous_operation_id": str(uuid4())}
        request = {"previous_operation_id": old_operation["operation_id"]}
        assert client.post(endpoint, json=stale).status_code == 409
        store.resume_pending()
        assert len(preparations) == 1
        assert client.post(endpoint, json=request).status_code == 409
        assert store.load(original["id"]) == before
        assert client.post(endpoint, json=request).status_code == 202
        assert client.post(endpoint, json=request).status_code == 409
        after = wait(client, path, "awaiting_authorization")
        assert client.post(endpoint, json=request).status_code == 409
        store.resume_pending()
        assert len(preparations) == 2

        saved = store.load(original["id"])
        new_operation = saved["workers"][-1]["operation"]
        assert new_operation["input_sha256"] == old_operation["input_sha256"]
        assert new_operation["operation_id"] != old_operation["operation_id"]
        assert saved["workers"][:-1] == before["workers"]
        assert saved["events"][:len(before["events"])] == before["events"]
        assert after["description"] == before["description"]
        assert after["id"] == before["id"]
        assert after["operations"][-1]["approval_scope"]["operation_id"] == new_operation["operation_id"]
        assert historical.read_bytes() == historical_bytes
