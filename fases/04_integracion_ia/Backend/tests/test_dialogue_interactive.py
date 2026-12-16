from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Event
from types import SimpleNamespace
from time import monotonic, sleep
from uuid import uuid4

from fastapi.testclient import TestClient
from fastapi.encoders import jsonable_encoder
import pytest

from backend.atlas_api.dialogue_catalogs import DialogueCatalogs
from backend.atlas_api.dialogue_interactive import ApprovedStage, InteractiveAdmission, InteractiveDeferred
from backend.atlas_api.dialogue_interactive_routes import InteractiveSessions
from backend.atlas_api.dialogue_sessions import Conflict, DialogueSessions, public
from backend.atlas_api.dialogue_supervised import SupervisedStage, SupervisedWorkers
from backend.atlas_api.dialogue_workers import FixtureWorkers
from backend.atlas_api.main import create_app
from backend.atlas_api.routes.dialogue import settings as dialogue_settings
from backend.atlas_api.settings import Settings
from src.tfg_phase0.dialogue_text_blocks import digest


def test_expanded_settings_use_the_active_retrieval_profile():
    expanded = SimpleNamespace(visual_profile="B_adaptive", visual_minimum=9, area={},
                               dialogue_available=True, refinement_handoff=None,
                               workers=SimpleNamespace(source="supervised"))
    catalogs = SimpleNamespace(active=expanded, expanded=expanded)
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(dialogue=catalogs)))
    assert dialogue_settings(request)["profile"]["retrieval"] == "CrossText2Loc/CUDA/FP32/direct_mmap_text"
    expanded.workers.retrieval_profile = "CrossText2Loc/CPU/FP32/direct_mmap_text"
    assert dialogue_settings(request)["profile"]["retrieval"] == expanded.workers.retrieval_profile


def test_public_retrieval_profile_requires_a_released_native_result():
    native = {"status": "SUCCEEDED", "release_verified": True,
              "runtime_profile": {"device": "CPU", "dtype": "float32", "threads": 4, "private": "ignored"}}
    terminal = {"released": True, "telemetry": {"supervisor_terminal": native}}
    operation = {"operation": {"stage": "retrieval"}, "terminal": terminal, "status": "SUCCEEDED"}
    session = {"id": "fixture", "mode": "normal", "source": "supervised", "description": "Veo una torre.",
               "status": "stopped", "round": 0, "stop_code": None, "events": [], "search_area": {},
               "rankings": [], "workers": [operation], "turns": []}
    assert public(session)["operations"][0]["retrieval_profile"] == {
        "device": "CPU", "dtype": "float32", "threads": 4,
    }
    assert "operations" not in public({**session, "mode": "witness"})
    native["release_verified"] = False
    assert "retrieval_profile" not in public(session)["operations"][0]
    terminal["telemetry"].clear()
    assert "retrieval_profile" not in public(session)["operations"][0]


def test_approval_poller_reads_changed_sessions_without_reparsing_idle_snapshots(tmp_path, monkeypatch):
    workers = FixtureWorkers({})
    store = DialogueSessions(tmp_path, workers, {})
    ids = {status: str(uuid4()) for status in ("completed", "awaiting_answer", "awaiting_authorization")}
    try:
        for status, session_id in ids.items():
            state = store.new_session(session_id, "Veo una fachada.", "normal", None)
            if status == "awaiting_authorization":
                state["pending"] = {"ready_file": str(tmp_path / "ticket"), "stage": "text"}
            store.transition(state, status)
        store.resume_pending()
        original = store.load
        read_ids = []

        def load(session_id):
            read_ids.append(session_id)
            return original(session_id)

        monkeypatch.setattr(store, "load", load)
        store.resume_pending()
        assert read_ids == [ids["awaiting_authorization"]]
        changed = original(ids["awaiting_answer"])
        store.transition(changed, "cancelled", "USER_CANCELLED")
        read_ids.clear()
        store.resume_pending()
        assert set(read_ids) == {ids["awaiting_answer"], ids["awaiting_authorization"]}
    finally:
        store.close()


def test_protected_catalog_reads_history_and_sends_new_sessions_to_expansion(tmp_path):
    history_id = str(uuid4())

    def historical_session(session_id):
        if session_id != history_id:
            raise FileNotFoundError(session_id)
        return {"id": session_id}

    def missing(session_id):
        raise FileNotFoundError(session_id)

    calls = []
    historical = SimpleNamespace(workers=None, load=historical_session, view=historical_session)
    expanded = SimpleNamespace(workers=SimpleNamespace(source="supervised"), load=missing,
                               start=lambda *args: args, resume_pending=lambda: calls.append("expanded"))
    selector = tmp_path / "active-gallery"
    selector.write_text("D004\n")
    catalogs = DialogueCatalogs(historical, expanded, selector, protected=True)
    assert catalogs.view(history_id) == {"id": history_id}
    request = (str(uuid4()), "Veo una fachada.", "normal", {"dialogue": True})
    assert catalogs.start(*request) == request
    with pytest.raises(Conflict):
        catalogs.answer(history_id, 1, "Hay una puerta.")
    catalogs.resume_pending()
    assert calls == ["expanded"]


def test_read_only_history_leaves_an_active_sessions_checkpoint_untouched(tmp_path):
    sid = str(uuid4())
    primary = DialogueSessions(tmp_path, FixtureWorkers({}), {})
    try:
        state = primary.new_session(sid, "Veo una fachada.", "normal", None)
        primary.transition(state, "text")
        path = tmp_path / f"{sid}.json"
        checkpoint = path.read_bytes()
        reader = DialogueSessions(tmp_path, None, {}, read_only=True)
        try:
            assert reader.view(sid)["status"] == "text"
            with pytest.raises(Conflict):
                reader.start(str(uuid4()), "Veo una plaza.", "normal")
            with pytest.raises(Conflict):
                reader.save(state)
            reader.resume_pending()
        finally:
            reader.close()
        assert path.read_bytes() == checkpoint
        assert list(tmp_path.glob("*.json")) == [path]
    finally:
        primary.close()


def test_ordinary_modules_persist_and_dialogue_off_stops_at_e0(tmp_path):
    root = tmp_path / "interactive"
    historical = tmp_path / "experimental"
    area = {"north": 40.42, "south": 40.412, "east": -3.699, "west": -3.709}
    session_id = str(uuid4())
    body = {"id": session_id, "description": "Veo una estación.",
            "modules": {"dialogue": False, "osm": False, "vlm": False}}
    bounds = Settings(Path("config/madrid_f46_retriever.json"), Path("config/madrid.yaml"),
                      "", "", (), dialogue_root=root, dialogue_reserve_size=50)
    cells = {}
    for row in range(16):
        south = area["south"] + row * (area["north"] - area["south"]) / 16
        north = area["south"] + (row + 1) * (area["north"] - area["south"]) / 16
        for col in range(16):
            west = area["west"] + col * (area["east"] - area["west"]) / 16
            east = area["west"] + (col + 1) * (area["east"] - area["west"]) / 16
            cells[f"fixture-{row}-{col}"] = {"type": "Polygon", "coordinates": [[
                [west, south], [east, south], [east, north], [west, north], [west, south],
            ]]}

    def factory(location, workers, search_area, reserve_size, **options):
        return InteractiveSessions(location, workers, search_area, experimental_root=historical,
                                   reserve_size=reserve_size, consensus_geometry={"madrid-50m": cells},
                                   consensus_radius_m=0, consensus_minimum_candidates=4,
                                   consensus_maximum_gap_m=180, **options)

    app = create_app(settings=bounds, dialogue_workers=FixtureWorkers(area), interactive_store_factory=factory)
    path = f"/api/v1/dialogue/sessions/{session_id}"
    with TestClient(app) as client:
        assert client.get("/api/v1/dialogue/settings").json()["interactive_available"] is True
        response = client.post("/api/v1/dialogue/interactive/sessions", json=body)
        assert response.status_code == 202
        deadline = monotonic() + 3
        state = client.get(path).json()
        while state["status"] not in {"completed", "stopped"} and monotonic() < deadline:
            sleep(.02)
            state = client.get(path).json()
        assert state["status"] == "completed" and state["stop_code"] == "DIALOGUE_DISABLED"
        assert state["max_rounds"] == 0 and state["turns"] == []
        assert len(state["rankings"]) == 1 and len(state["rankings"][0]["results"]) == 10
        assert state["interactive_modules"] == body["modules"]
        (checkpoint,) = state["rankings"]
        assert "spatial_consensus" not in checkpoint
        assert state["final_ranking"]["results"] == checkpoint["results"]
        policy = state["final_ranking"]["spatial_consensus"]["summary"]
        assert (policy["minimum_candidates"], policy["maximum_group_gap_m"]) == (4, 180)
        assert state["refinement_states"] == {"osm": "disabled", "vlm": "disabled"}
        assert client.get(f"{path}/events", headers={"Last-Event-ID": str(state["revision"] - 1)}).text.count(
            "event: transition") == 1
        assert client.post("/api/v1/dialogue/interactive/sessions", json=body).status_code == 202
        conflicting = {**body, "modules": {**body["modules"], "dialogue": True}}
        assert client.post("/api/v1/dialogue/interactive/sessions", json=conflicting).status_code == 409
        other = {**body, "id": str(uuid4()), "description": "Se ven árboles.",
                 "modules": {"dialogue": False, "osm": False, "vlm": True}}
        assert client.post("/api/v1/dialogue/interactive/sessions", json=other).status_code == 202
        separate = client.get(f"/api/v1/dialogue/sessions/{other['id']}").json()
        assert separate["description"] == other["description"] and separate["interactive_modules"] == other["modules"]
        assert client.get(path).json() == state
    reopened = InteractiveSessions(root, FixtureWorkers(area), {"bbox": area}, experimental_root=historical)
    try:
        persisted = reopened.load(session_id)
        assert len(persisted["rankings"][0]["reserve"]) == 50
        assert persisted["final_ranking"] == state["final_ranking"]
        assert [row["operation"]["stage"] for row in persisted["workers"]] == ["text", "retrieval"]
        assert persisted["interactive_modules"] == body["modules"]
        assert not historical.exists()
    finally:
        reopened.close()

    # Los snapshots previos se proyectan al leer, incluso si guardaban el
    # agrupamiento de un checkpoint y un resumen final con la regla antigua.
    legacy = {**persisted, "final_ranking": {**persisted["final_ranking"], "spatial_consensus": {"features": []}}}
    legacy["rankings"][0]["spatial_consensus"] = {"features": []}
    reopened = factory(root, FixtureWorkers(area), {"bbox": area}, 50)
    try:
        reopened.save(legacy)
        assert jsonable_encoder(reopened.view(session_id)) == state
        assert reopened.load(session_id) == legacy
    finally:
        reopened.close()


def test_admission_preserves_native_supervisor_and_deferred_work_can_be_rechecked(tmp_path):
    lease = SimpleNamespace(root=tmp_path, owner=tmp_path / "owner.json")
    operation = {"session_id": str(uuid4()), "operation_id": str(uuid4()), "input_sha256": "input",
                 "stage": "text", "round": 0, "source": "supervised"}
    expected = {**operation, "session_id": "dq-iterative-" + operation["session_id"], "stage": "E0",
                "component": "qwen", "model_revision": "revision", "configuration_sha256": "config",
                "policy_sha256": "policy", "mode": "real"}
    operation_sha = digest(expected)
    plan = {**expected, "maximum_launches": 1, "retries": 0, "operation_sha256": operation_sha}
    calls = []

    def run(expected, plan, *, authorization, approved_sha256, output):
        calls.append((authorization, approved_sha256))
        (lease.root / f"{operation_sha}.claim.json").touch()
        return {"operation_id": operation["operation_id"], "operation_sha256": operation_sha, "status": "SUCCEEDED",
                "release": dict(verified=True, worker_released=True, cuda_released=True)}

    supervisor = SimpleNamespace(lease=lease, run=run)
    stage = SupervisedStage(supervisor, expected, plan, tmp_path / "output", {}, "", "input", lambda _: {}, dict)
    checks = []
    proof = {"status": "PASS_NO_INFERENCE", "exclusive_pipeline_checked": True,
             "expected_operation_sha256": operation_sha, "verified_plan_sha256": digest(plan)}

    def preflight(plan):
        checks.append(plan)
        return proof

    now = [datetime(2026, 11, 27, tzinfo=timezone.utc)]
    admission = InteractiveAdmission(lease, frozenset({ApprovedStage("qwen", "revision", "config", "policy")}),
                                     clock=lambda: now[0])
    cancelled = Event()
    with pytest.raises(ValueError, match="fuera del perfil"):
        admission.prepare(operation, stage, profile="experimental", preflight=preflight, cancelled=cancelled)
    lease.owner.touch()
    workers = SupervisedWorkers(admission.bind(lambda *args: (stage, preflight)), None)
    terminal = workers.execute(operation, {}, cancelled)
    assert terminal["status"] == InteractiveDeferred.stop_code and terminal["released"]
    assert not calls and not checks
    lease.owner.unlink()
    proof["status"] = "REFUSED"
    terminal = workers.execute(operation, {}, cancelled)
    assert terminal["status"] == InteractiveDeferred.stop_code and not calls
    proof["status"] = "PASS_NO_INFERENCE"

    with pytest.raises(ValueError, match="fuera del perfil"):
        admission.prepare(operation, stage, profile="interactive", preflight=None, cancelled=cancelled)
    prior_checks = len(checks)
    native_only = admission.prepare(operation, replace(stage, monitored_gpu=True), profile="interactive",
                                    preflight=None, cancelled=cancelled)
    assert native_only.authorization["plan_sha256"] == digest(plan)
    assert len(checks) == prior_checks and not calls and not lease.owner.exists()

    def prepare_concurrently(_):
        return admission.prepare(operation, stage, profile="interactive", preflight=preflight,
                                 cancelled=cancelled).approved_sha256

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert len(set(executor.map(prepare_concurrently, range(2)))) == 1
    issued = prepare_concurrently(None)
    now[0] += timedelta(seconds=1)
    assert prepare_concurrently(None) == issued
    other_plan = {**plan, "counterfactual": True}
    with pytest.raises(ValueError, match="otra autorización vigente"):
        admission.prepare(operation, SupervisedStage(
            supervisor, expected, other_plan, stage.output, {}, "", "input", lambda _: {}, dict,
        ), profile="interactive", cancelled=cancelled,
            preflight=lambda p: {**proof, "verified_plan_sha256": digest(p)})
    with pytest.raises(ValueError, match="dejó de estar disponible"):
        def cancelled_preflight(p):
            cancelled.set()
            return proof
        admission.prepare(operation, stage, profile="interactive", preflight=cancelled_preflight,
                          cancelled=cancelled)
    cancelled.clear()
    workers.execute(operation, {}, cancelled)
    approval, approval_sha = calls[0]
    assert approval["plan_sha256"] == digest(plan) and approval["maximum_launches"] == 1
    assert approval["expires_at"] == "2026-11-27T00:02:00+00:00" and len(approval_sha) == 64
    with pytest.raises(ValueError, match="consumida"):
        admission.prepare(operation, stage, profile="interactive", preflight=preflight, cancelled=cancelled)
    assert len(calls) == 1


def test_recovery_requeues_same_operation_and_serializes_requests(tmp_path, monkeypatch):
    root = tmp_path / "interactive"
    experimental = tmp_path / "experimental"
    with pytest.raises(ValueError, match="independiente"):
        InteractiveSessions(experimental, None, {}, experimental_root=experimental)
    store = InteractiveSessions(root, None, {}, experimental_root=experimental)
    try:
        session_id = str(uuid4())
        queued = []
        code = InteractiveDeferred.stop_code
        worker = {"operation": {"operation_id": str(uuid4()), "stage": "text"},
                  "status": code, "terminal": {"status": code, "released": True}}
        store.save(dict(id=session_id, status="stopped", stop_code=code, workers=[worker]))
        monkeypatch.setattr(store, "enqueue", lambda session: (queued.append(session["workers"][0]),
                                                              store.save(dict(session, status="queued"))))
        monkeypatch.setattr("backend.atlas_api.dialogue_interactive_routes.public", lambda session: session)
        store.retry_resources(session_id)
        assert queued == [{"operation": worker["operation"], "status": "queued"}]
        with pytest.raises(Conflict):
            store.retry_resources(session_id)
    finally:
        store.close()
