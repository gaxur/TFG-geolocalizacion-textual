from dataclasses import asdict
from pathlib import Path
from threading import Event
from time import monotonic, sleep
from uuid import uuid4

import pytest

from backend.atlas_api.dialogue_catalogs import ExpansionSessions
from backend.atlas_api.dialogue_workers import FixtureWorkers, Terminal
from src import tfg_phase0


@pytest.fixture
def contracts(monkeypatch):
    source = Path(__file__).resolve().parents[2] / "TFG-geolocalizacion-textual-maplibre-pgx/src/tfg_phase0"
    if not source.is_dir():
        pytest.skip("Adaptadores PGX del perfil ampliado ausentes")
    monkeypatch.setattr(tfg_phase0, "__path__", [*tfg_phase0.__path__, str(source)])


def fixture_handoff(session, code):
    latest = session["rankings"][-1]
    return {"refinement_result": {
        "contract_version": "refinement_result/v1", "final_stage": "E0", "human_answers": [],
        "cartographic_description": latest["query"]["text"], "last_valid_ranking": latest["ranking"],
        "reserve_top_n": [row["candidate_id"] for row in latest["reserve"]],
    }, "provenance": {"dialogue_enabled": session["interactive_modules"]["dialogue"], "ground_truth_used": False}}


def wait_until(store, sid, status):
    deadline = monotonic() + 5
    while monotonic() < deadline:
        state = store.load(sid)
        if state["status"] == status and sid not in store.cancellations:
            return state
        if state["status"] in {"completed", "stopped", "cancelled"} and state["status"] != status:
            pytest.fail(f"Estado {state['status']} en lugar de {status}: {state.get('stop_detail')}")
        sleep(.01)
    pytest.fail(f"No se alcanzó {status}: {store.load(sid)['status']}")


def make_store(tmp_path, monkeypatch, port):
    from shapely.geometry import box, mapping

    area = {"bbox": {"west": -3.74, "east": -3.66, "north": 40.46, "south": 40.38}}
    workers = FixtureWorkers(area["bbox"])
    original = workers.ports["retrieval"]
    gallery = "madrid-50m"
    area["catalog_identity"] = {"gallery_id": gallery, "candidate_count": 50}
    cells = {f"cell-{i:02}": mapping(box(-3.735 + i * .001, 40.41, -3.7345 + i * .001, 40.4105))
             for i in range(50)}

    def retrieval(operation, payload, cancelled):
        terminal = original(operation, payload, cancelled)
        rows = terminal.result["results"]
        results = [{**rows[i % len(rows)], "rank": i + 1, "candidate_id": f"cell-{i:02}", "score": 1 - i / 100}
                   for i in range(50)]
        return Terminal(**operation, status="SUCCEEDED", released=True,
                        result={**terminal.result, "candidate_count": 50, "results": results})

    monkeypatch.setitem(workers.ports, "retrieval", retrieval)
    workers.ports.update(osm=port, vlm=port)
    return ExpansionSessions(tmp_path / "sessions", workers, area, experimental_root=tmp_path / "history",
                             refinement_handoff=fixture_handoff, consensus_geometry={gallery: cells}, consensus_radius_m=0)


@pytest.mark.parametrize(("osm", "vlm"), [(False, False), (True, False), (False, True), (True, True)])
def test_pipeline_keeps_reserve_and_persists_optional_stages(tmp_path, monkeypatch, contracts, osm, vlm):
    from src.tfg_phase0.refinement_pipeline import OptionalStage

    def port(operation, payload, cancelled):
        stage = operation["stage"]
        ids = payload["handoff"]["refinement_result"]["reserve_top_n"]
        prior = list(payload["osm"]["candidate_order"]) if stage == "vlm" and payload["osm"] else ids
        order = [prior[1], prior[0], *prior[2:]] if stage == "osm" else prior
        key = "osm_score" if stage == "osm" else "visual_score"
        result = OptionalStage(tuple(order), {cid: {key: .1 if stage == "osm" else 0} for cid in ids},
                               {"fixture": True}, "no_valid_views" if stage == "vlm" else None)
        return Terminal(**operation, status="SUCCEEDED", released=True, result=asdict(result))

    store = make_store(tmp_path, monkeypatch, port)
    sid = str(uuid4())
    try:
        store.start(sid, "Una plaza con soportales.", "normal", {"dialogue": False, "osm": osm, "vlm": vlm})
        state = wait_until(store, sid, "completed")
        initial = state["rankings"][0]["reserve"]
        assert len(initial) == 50
        assert "spatial_consensus" not in state["rankings"][0]
        assert state["final_ranking"]["spatial_consensus"]["features"] == []
        assert {row["candidate_id"] for row in initial} == set(state["refinement"]["final_order"])
        assert state["final_ranking"]["results"][0]["ct2l_rank"] == (2 if osm else 1)
        optional = [key for key, enabled in (("osm", osm), ("vlm", vlm)) if enabled]
        assert [row["operation"]["stage"] for row in state["workers"]] == ["text", "retrieval", *optional]
        assert [event["status"] for event in state["events"]] == ["queued", "text", "retrieval", *optional, "completed"]
        assert state["refinement"]["execution_states"] == {
            "dialogue": "disabled", "osm": "completed" if osm else "disabled",
            "vlm": "fallback" if vlm else "disabled",
        }
    finally:
        store.close()


def test_voluntary_finish_publishes_consensus_after_selected_refinements(tmp_path, monkeypatch, contracts):
    from src.tfg_phase0.refinement_pipeline import OptionalStage

    entered, release = Event(), Event()

    def osm(operation, payload, _cancelled):
        entered.set()
        assert release.wait(5)
        order = tuple(payload["handoff"]["refinement_result"]["reserve_top_n"])
        result = OptionalStage(order, {key: {"osm_score": None} for key in order}, {}, "no_eligible_osm_claim")
        return Terminal(**operation, status="SUCCEEDED", released=True, result=asdict(result))

    store = make_store(tmp_path, monkeypatch, osm)
    sid = str(uuid4())
    try:
        store.start(sid, "Una plaza con soportales.", "normal", {"dialogue": True, "osm": True, "vlm": False})
        checkpoint = wait_until(store, sid, "awaiting_answer")
        assert not checkpoint.get("final_ranking")
        assert "spatial_consensus" not in checkpoint["rankings"][0]
        store.stop(sid, True)
        assert entered.wait(5)
        assert store.view(sid)["status"] == "osm"
        assert "final_ranking" not in store.view(sid)
        release.set()
        state = wait_until(store, sid, "completed")
        assert state["stop_code"] == "USER_FINISHED"
        assert state["rankings"] == checkpoint["rankings"]
        final = state["final_ranking"]
        assert final["spatial_consensus"]["summary"]["minimum_candidates"] == 5
        assert [{key: value for key, value in row.items() if key not in {"ct2l_rank", "osm_score"}}
                for row in final["results"]] == checkpoint["rankings"][0]["reserve"][:10]
    finally:
        release.set()
        store.close()


def test_resource_deferral_reuses_operation_and_previous_stages(tmp_path, monkeypatch, contracts):
    from src.tfg_phase0.refinement_pipeline import OptionalStage

    attempts = []

    def port(operation, payload, cancelled):
        attempts.append(operation["operation_id"])
        if len(attempts) == 1:
            return Terminal(**operation, status="INTERACTIVE_RESOURCES_BUSY", released=True)
        ids = payload["handoff"]["refinement_result"]["reserve_top_n"]
        result = OptionalStage(tuple(ids), {cid: {"osm_score": None} for cid in ids}, {}, "no_evidence")
        return Terminal(**operation, status="SUCCEEDED", released=True, result=asdict(result))

    store = make_store(tmp_path, monkeypatch, port)
    sid = str(uuid4())
    try:
        store.start(sid, "Una plaza con soportales.", "normal", {"dialogue": False, "osm": True, "vlm": False})
        initial = wait_until(store, sid, "stopped")
        store.retry_resources(sid)
        final = wait_until(store, sid, "completed")
        assert len(attempts) == 2 and attempts[0] == attempts[1]
        assert initial["rankings"] == final["rankings"]
        assert [row["operation"]["stage"] for row in final["workers"]] == ["text", "retrieval", "osm"]
    finally:
        store.close()


def test_cancellation_while_optional_worker_owns_the_operation(tmp_path, monkeypatch, contracts):
    started = Event()

    def port(operation, payload, cancelled):
        started.set()
        assert cancelled.wait(3)
        return Terminal(**operation, status="CANCELLED", released=True)

    store = make_store(tmp_path, monkeypatch, port)
    sid = str(uuid4())
    try:
        store.start(sid, "Una plaza con soportales.", "normal", {"dialogue": False, "osm": False, "vlm": True})
        assert started.wait(3)
        store.stop(sid, False)
        state = wait_until(store, sid, "cancelled")
        assert state["rankings"] and "final_ranking" not in state
        assert state["workers"][-1]["terminal"]["released"] is True
    finally:
        store.close()


@pytest.mark.parametrize(("live_cgroup", "clean_exit", "expected_inspections"), [
    (True, True, 0), (False, True, 1), (False, False, 1),
])
def test_visual_sampling_rechecks_container_exit_with_missing_cgroup(
    contracts, live_cgroup, clean_exit, expected_inspections,
):
    from backend.atlas_api.dialogue_refinement import refresh_visual_exit

    running = {"Status": "running", "Running": True, "Pid": 42, "OOMKilled": False}
    exited = {"Status": "exited", "Running": False, "Pid": 0, "OOMKilled": False}
    state = dict(running)
    diagnostic = {"memory_current": 1024, "memory_events": {}, "memory_swap_current": 0, "local_pressure": {}}
    if not live_cgroup:
        diagnostic["memory_events"] = None
    inspections = []

    def inspect():
        inspections.append(True)
        return exited if clean_exit else running

    refreshed = refresh_visual_exit(state, diagnostic, inspect)

    assert len(inspections) == expected_inspections
    assert refreshed is (not live_cgroup and clean_exit)
    assert state == (exited if refreshed else running)


def test_visual_geometry_filters_before_gate_without_replacing_selection(tmp_path, contracts):
    from types import SimpleNamespace

    from backend.atlas_api.dialogue_refinement import ExpansionRefinement
    from backend.atlas_api.dialogue_sessions import atomic

    candidates = [
        {"candidate_id": key, "latitude": 40.415, "longitude": -3.682, "rank": rank}
        for rank, key in enumerate(("accepted", "too-far", "bad-orientation", "overlap", "gate-review"), 1)
    ]
    photo = {"latitude": 40.415, "longitude": -3.682, "classification": "camera_inside_candidate",
             "overlap_decision": "retain", "camera_type": "perspective"}
    photos = {
        "accepted": {**photo, "image_id": "1"},
        "too-far": {**photo, "image_id": "2", "latitude": 40.417},
        "bad-orientation": {**photo, "image_id": "3", "classification": "orientation_incompatible"},
        "overlap": {**photo, "image_id": "4", "overlap_decision": "reject"},
        "gate-review": {**photo, "image_id": "5"},
    }
    calls = []

    def quality(_operation, candidate, _photo, _directory, _cancelled):
        calls.append(candidate)
        return {"quality_decision": "REVIEW" if candidate == "gate-review" else "ACCEPT"}, {"status": "SUCCEEDED"}

    atomic(tmp_path / "photo-selection.json", {"photos": photos, "report": {}})
    source = SimpleNamespace(last_valid_ranking={"results": candidates})
    engine = ExpansionRefinement(None, tmp_path, SimpleNamespace(quality=quality), None)
    qualified, _, receipts, timing = engine.qualified_views({"operation_id": "offline"}, source, tmp_path, Event())
    assert set(qualified) == {"accepted"}
    assert set(calls) == {"accepted", "gate-review"}
    assert all(receipts[cid] == {"status": "SKIPPED_GEOMETRY", "assessment": None}
               for cid in ("too-far", "bad-orientation", "overlap"))
    assert timing["selection_reused"] is True
    assert timing["geometry_filter_seconds"] >= 0
    assert timing["quality_or_joint_worker_seconds"] >= 0


@pytest.mark.parametrize("cuda", [False, True])
def test_joint_visual_reuses_claims_only_after_geometry_and_accept(tmp_path, contracts, cuda):
    from types import SimpleNamespace

    from backend.atlas_api.dialogue_refinement import ExpansionRefinement
    from backend.atlas_api.dialogue_sessions import atomic
    from src.tfg_phase0.osm_geometry_verifier import CandidateVerification, VerificationResult

    rows = [{"candidate_id": f"joined-{i}", "rank": i + 1, "cosine_similarity": .9 - i / 100,
             "latitude": 40.415, "longitude": -3.682} for i in range(50)]
    source = {
        "contract_version": "refinement_result/v1", "original_description": "Veo un edificio y el rótulo «Salida».",
        "accumulated_description": "Veo un edificio y el rótulo «Salida».",
        "human_answers": [], "human_questions": [], "final_stage": "E0",
        "last_valid_ranking": {"results": rows}, "reserve_top_n": [row["candidate_id"] for row in rows],
    }
    photo = {"latitude": 40.415, "longitude": -3.682, "classification": "camera_inside_candidate",
             "overlap_decision": "retain", "camera_type": "perspective", "status": "reused"}
    photos = {f"joined-{i}": {**photo, "image_id": str(i), "sha256": str(i) * 64,
                              "sequence_id": str(i)} for i in range(3)}
    photos["joined-1"]["latitude"] = 40.417
    atomic(tmp_path / "photo-selection.json", {"photos": photos, "report": {}})
    targets = []

    def joint(_operation, candidate, asset, claims, _directory, _cancelled):
        targets.append(candidate)
        accepted = candidate == "joined-0"
        if accepted:
            assert any(claim["requires_ocr"] for claim in claims)
        records = [{"claim_id": claim["claim_id"], "status": "valid", "verdict": "unverifiable"}
                   for claim in claims] if accepted else []
        return {"record": {"quality_decision": "ACCEPT" if accepted else "REVIEW"}, "records": records}, {
            "status": "SUCCEEDED", "image_id": asset["image_id"],
        }

    def verdicts(_operation, plan, _directory, _cancelled):
        assert not cuda
        assert not plan["physical"]["tasks"]
        return {}, {"visual_workers": []}

    def batch(operation, views, claims, directory, cancelled):
        assert list(views) == ["joined-0", "joined-2"]
        return {cid: joint(operation, cid, photo, claims, directory, cancelled)[0]
                for cid, photo in views.items()}, {"status": "SUCCEEDED"}

    inference = SimpleNamespace(gate_and_claims=joint, verdicts=verdicts, cuda_visual_batch=batch if cuda else None)
    engine = ExpansionRefinement(None, tmp_path, inference,
                                 object(), joint_visual_worker=True)
    engine.verification = lambda refinement, _claims, _cancelled: VerificationResult(
        refinement, "snapshot", tuple(CandidateVerification(row["candidate_id"], row["cosine_similarity"], None, ())
                                      for row in rows),
        tuple(source["reserve_top_n"]), "catalog", "fixture",
    )
    result, telemetry = engine.vlm(
        {"operation_id": "joint-fixture"},
        {"handoff": {"refinement_result": source,
                     "provenance": {"catalog_identity": {}, "session_id": "joint-fixture"}}, "osm": None},
        tmp_path, Event(),
    )
    assert targets == ["joined-0", "joined-2"]
    assert result.evidence["quality"]["joined-1"]["status"] == "SKIPPED_GEOMETRY"
    device = "cuda" if cuda else "cpu"
    assert {row["source"] for row in result.evidence["physical_results"].values()} == {f"supervised_joint_{device}_bf16"}
    assert len({row["physical_task_id"] for row in result.evidence["physical_results"].values()}) >= 1
    assert result.candidate_order == tuple(source["reserve_top_n"])
    assert len(telemetry["visual_workers"]) == (1 if cuda else 2)
    assert telemetry["visual_timing"]["selection_reused"] is True
    assert telemetry["visual_timing"]["remaining_verdicts_wall_seconds"] >= 0
    assert telemetry["visual_timing"]["reranking_seconds"] >= 0
