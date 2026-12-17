"""Comprobaciones focalizadas del puente de Fase 5, sin workers reales."""

from dataclasses import asdict
from functools import partial
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from src import tfg_phase0
from src.tfg_phase0.dq_recovery_policy import FLEXIBLE_VERSIONS


@pytest.fixture
def contracts(monkeypatch):
    source = Path(__file__).resolve().parents[2] / "TFG-geolocalizacion-textual-maplibre-pgx/src/tfg_phase0"
    root = Path(__file__).resolve().parents[1]
    if (root / "config/dialogue-exterior-development.json").is_file():
        assert Path(tfg_phase0.__file__).resolve().is_relative_to(root)
        monkeypatch.setattr(tfg_phase0, "__path__", [str(root/"src/tfg_phase0")])
    elif source.is_dir():
        monkeypatch.setattr(tfg_phase0, "__path__", [*tfg_phase0.__path__, str(source)])


DESCRIPTION = "Estoy en una plaza amplia con soportales."


def job(dialogue, osm, vlm):
    return {"location_id": "fixture", "variant": f"D{int(dialogue)}-O{int(osm)}-V{int(vlm)}",
            "description_sha256": sha256(DESCRIPTION.encode()).hexdigest(),
            "modules": dict(qwen=True, ct2l=True, dialogue=dialogue, osm=osm, vlm=vlm)}


def test_independent_switches_and_no_launch_on_missing_resume(tmp_path, contracts):
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter, session_id_for
    from src.tfg_phase0.factorial_execution import CampaignUnsuccessful

    calls = []

    class Store:
        def load(self, sid):
            if not calls or calls[-1][0] != sid:
                raise FileNotFoundError
            return {"status": "completed"}

        def start(self, *args):
            calls.append(args)

    adapter = FactorialSessionAdapter(Store(), None, campaign_sha="fixed", responses=tmp_path)
    adapter._check_session = lambda *args: None
    adapter._result = lambda state, modules, *, job: (modules, job)
    for dialogue, osm, vlm in product((False, True), repeat=3):
        row = job(dialogue, osm, vlm)
        with pytest.raises(CampaignUnsuccessful, match="INTERRUPTED_BEFORE_SESSION"):
            adapter.resume(row, DESCRIPTION)
        switches = dict(dialogue=dialogue, osm=osm, vlm=vlm)
        assert adapter.execute(row, DESCRIPTION) == (switches, row)
        assert calls[-1] == (session_id_for("fixed", row), DESCRIPTION, "witness", switches)
    assert len({call[0] for call in calls}) == 8


def ordinary_store(tmp_path, *, shortage=None):
    from shapely.geometry import box, mapping

    from backend.atlas_api.dialogue_catalogs import ExpansionSessions
    from backend.atlas_api.dialogue_handoff import project_expanded_refinement
    from backend.atlas_api.dialogue_panel import MISSING_REASON
    from backend.atlas_api.dialogue_workers import FixtureWorkers, Terminal
    from src.tfg_phase0.refinement_pipeline import OptionalStage

    bounds = {"west": -3.74, "east": -3.66, "north": 40.46, "south": 40.38}
    workers = FixtureWorkers(bounds)
    original_retrieval = workers.ports["retrieval"]
    ids = [f"fixture-{row}-{column}" for row in range(16) for column in range(16)]
    identity = {"gallery_id": "madrid-50m", "candidate_count": len(ids)}
    area = {"bbox": bounds, "catalog_identity": identity}
    profile = SimpleNamespace(ids=ids, area=area, seal="fixture-profile")
    cells = {cid: mapping(box(-3.735, 40.41, -3.7345, 40.4105)) for cid in ids}

    def retrieval(operation, payload, cancelled):
        previous = original_retrieval(operation, payload, cancelled)
        raw = previous.result
        rows = [{"candidate_id": row["candidate_id"], "rank": row["rank"], "cosine_similarity": row["score"],
                 "latitude": row["lat"], "longitude": row["lon"]} for row in raw["results"]]
        native = {"ranking": rows, "catalog_identity": identity, "profile_sha256": profile.seal,
                  "ground_truth_used": False, "query": payload["query"],
                  "reserve_top50": [row["candidate_id"] for row in rows[:50]]}
        return Terminal(**operation, status="SUCCEEDED", released=True, result={**raw, "native_ranking": native})

    def panel(operation, payload, _cancelled):
        if shortage:
            return Terminal(**operation, status="INCOMPLETE_PANEL", released=True,
                            telemetry={"panel_coverage": shortage})
        options = payload["candidates"]
        images = [
            {"rank": row["rank"], "candidate_id": row["candidate_id"], "image_id": row["candidate_id"],
             "source": "synthetic", "width": 560, "height": 400, "logical_path": f"I{row['rank']}.jpg",
             "association": "camera_inside_candidate", "sha256": str(row["rank"]),
             "source_sha256": str(row["rank"])} for row in options[:9]
        ]
        manifest = [
            {"rank": row["rank"], "candidate_id": row["candidate_id"],
             "visual_status": "available" if row["rank"] <= 9 else "unavailable",
             "image_ref": f"I{row['rank']}" if row["rank"] <= 9 else None,
             "missing_reason": None if row["rank"] <= 9 else MISSING_REASON,
             "association": "camera_inside_candidate" if row["rank"] <= 9 else None} for row in options
        ]
        return Terminal(**operation, status="SUCCEEDED", released=True,
                        result={"profile": "B_adaptive", "candidate_count": 10, "image_count": 9,
                                "minimum_images": 9, "candidates": manifest, "images": images})

    def refine(operation, payload, _cancelled):
        ids = list(payload["handoff"]["refinement_result"]["reserve_top_n"])
        stage = operation["stage"]
        if stage == "osm":
            order = ids[1:2] + ids[:1] + ids[2:]
        else:
            order = payload["osm"]["candidate_order"] if payload["osm"] is not None else ids
        evidence = {} if stage == "osm" else {
            "quality": {}, "plan": {"physical": {"tasks": []}}, "physical_results": {},
            "photography": {"candidates": []},
        }
        result = OptionalStage(tuple(order), {cid: {"osm_score": 0.1, "visual_score": 0.0} for cid in ids},
                               evidence, "no_quality_admitted_view" if stage == "vlm" else None)
        return Terminal(**operation, status="SUCCEEDED", released=True, result=asdict(result),
                        telemetry={"visual_workers": []} if stage == "vlm" else {})

    workers.ports.update(retrieval=retrieval, panel=panel, osm=refine, vlm=refine)
    store = ExpansionSessions(
        tmp_path / "expanded", workers, area, experimental_root=tmp_path / "history",
        consensus_geometry={identity["gallery_id"]: cells}, consensus_radius_m=0,
        visual_profile="B_adaptive", visual_minimum=9,
        refinement_handoff=partial(project_expanded_refinement, profile=profile),
    )
    return store, profile


def test_ordinary_dialogue_reuses_session_through_three_answers_and_refinement(tmp_path, contracts):
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter
    from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
    from src.tfg_phase0.factorial_execution import CampaignPaused, _check_result

    store, profile = ordinary_store(tmp_path)
    adapter = FactorialSessionAdapter(store, profile, campaign_sha="fixed", responses=tmp_path / "answers", interval=.01)
    row = job(True, True, True)
    execute = adapter.execute
    try:
        for number in range(1, 4):
            with pytest.raises(CampaignPaused) as caught:
                execute(row, DESCRIPTION)
            pause = caught.value.detail
            assert pause["round"] == number and "rankings" not in pause and "photos" not in pause
            sid = pause["session_id"]
            finalize_json_atomic(output_path=tmp_path / "answers" / sid / f"Q{number}.json", document={
                "session_id": sid, "round": number, "question_sha256": pause["question_sha256"],
                "source": "simulated_fixture", "answer": ("Veo soportales.", "Hay una fuente.", "Es estrecha.")[number - 1],
            })
            execute = adapter.resume
        result = adapter.resume(row, DESCRIPTION)
        assert [stage["name"] for stage in result["stages"]] == ["qwen", "ct2l", "dialogue", "osm", "vlm"]
        osm, vlm = result["stages"][-2:]
        assert osm["top1_changed"] and osm["top10_order_changed"]
        assert not osm["top10_membership_changed"] and osm["changed_positions"] == 2
        assert vlm["condition"] == "coverage_missing"
        assert not vlm["top1_changed"] and not vlm["top10_order_changed"] and vlm["changed_positions"] == 0
        assert result["runtime"]["outcome"] == "succeeded"
        assert len(result["ct2l_e0"]) == len(result["ct2l_terminal"]) == len(profile.ids)
        assert result["final_order"][0] == result["reserve_order"][1]
        tops = result["runtime"]["stage_top10"]
        assert set(tops) == {"E0", "E1", "E2", "E3", "osm", "vlm"}
        for checkpoint in store.load(sid)["rankings"]:
            assert tops[f"E{checkpoint['round']}"] == [r["candidate_id"] for r in checkpoint["reserve"][:10]]
        assert tops["osm"] == tops["vlm"] == result["final_order"][:10]
        _check_result(row, result, set(profile.ids))
        tops["osm"] = tops["E3"]
        with pytest.raises(ValueError, match="fallback"):
            _check_result(row, result, set(profile.ids))
        assert len(store.load(sid)["workers"]) == 16
        assert len(list(store.root.glob("*.json"))) == 1
    finally:
        store.close()


def test_exhausted_question_preserves_real_answer_and_finishes_all_selected_stages(tmp_path, contracts):
    from backend.atlas_api.dialogue_workers import Terminal
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter, session_id_for
    from src.tfg_phase0 import dq_recovery_policy
    from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
    from src.tfg_phase0.dialogue_continuity import PARTIAL_OUTCOME, PARTIAL_STOP
    from src.tfg_phase0.factorial_execution import CampaignPaused

    store, profile = ordinary_store(tmp_path)
    store.workers.question_recovery_policy = dq_recovery_policy.SIMPLE_RETRY_VERSION
    adapter = FactorialSessionAdapter(store, profile, campaign_sha="partial", responses=tmp_path / "answers",
                                      interval=.005, reuse_prefixes=True)
    original = store.workers.ports["question"]
    attempted = []

    def admit_fixture_question(state, _payload, _question):
        state["workers"][-1]["question_admission"] = {"level": "B", "reasons": []}
        return []

    store.review_question = admit_fixture_question

    def question(operation, payload, cancelled):
        attempted.append((operation["round"], payload["question_recovery"]["retry"]))
        if operation["round"] == 1:
            code = "STOPPED_MEMORY" if payload["question_recovery"]["retry"] is None else "INVALID_QUESTION"
            return Terminal(**operation, status=code, released=True)
        return original(operation, payload, cancelled)

    store.workers.ports["question"] = question
    base = job(True, False, False)
    try:
        with pytest.raises(CampaignPaused) as waiting:
            adapter.execute(base, DESCRIPTION)
        pause = waiting.value.detail
        sid = pause["session_id"]
        literal = "Veo soportales."
        finalize_json_atomic(output_path=tmp_path / "answers" / sid / "Q1.json", document={
            "session_id": sid, "round": 1, "question_sha256": pause["question_sha256"],
            "source": "simulated_fixture", "answer": literal,
        })
        first = adapter.resume(base, DESCRIPTION)
        assert first["runtime"]["outcome"] == PARTIAL_OUTCOME
        assert first["runtime"]["completed_rounds"] == 1
        assert set(first["runtime"]["stage_top10"]) == {"E0", "E1"}
        assert first["final_order"] == first["reserve_order"]
        source = store.load(sid)
        assert source["refinement"]["execution_states"]["dialogue"] == "partial"
        assert source["refinement"]["refinement_result"]["human_answers"] == [literal]
        assert source["refinement"]["refinement_result"]["final_stage"] == "E1"

        # Los dos intentos y la respuesta se comprueban al reutilizar el prefijo.
        for osm, vlm in ((True, False), (False, True), (True, True)):
            row = job(True, osm, vlm)
            result = adapter.execute(row, DESCRIPTION)
            assert result["ct2l_terminal"] == first["ct2l_terminal"]
            assert result["runtime"]["prefix_reuse"]["base_session_id"] == sid
            assert result["runtime"]["outcome_class"] == "partial_dialogue_with_top10"
            assert result["stages"][2]["status"] == "partial"
            assert result["final_order"][0] == result["reserve_order"][int(osm)]
            state = store.load(session_id_for("partial", row))
            assert state["stop_code"] == PARTIAL_STOP
            assert state["turns"] == source["turns"]
            assert state["final_ranking"]["round"] == 1
            assert state["dialogue_continuation"] == source["dialogue_continuation"]
            assert state["refinement"]["refinement_result"]["original_description"] == DESCRIPTION
        assert attempted == [(0, None), (1, None), (1, "computational")]
    finally:
        store.close()


@pytest.mark.parametrize("released", [True, False])
def test_exhaustion_human_view_publishes_top10_only_after_verified_release(tmp_path, contracts, released):
    from time import monotonic, sleep
    from uuid import uuid4

    from backend.atlas_api.dialogue_workers import Terminal
    from src.tfg_phase0 import dq_recovery_policy

    store, _ = ordinary_store(tmp_path)
    store.workers.question_recovery_policy = dq_recovery_policy.SIMPLE_RETRY_VERSION
    attempted = []

    def rejected(operation, payload, cancelled):
        attempted.append(operation["operation_id"])
        return Terminal(**operation, status="INVALID_QUESTION", released=released)

    store.workers.ports["question"] = rejected
    sid = str(uuid4())
    try:
        view = store.start(sid, DESCRIPTION, "normal", dict(dialogue=True, osm=True, vlm=True))
        deadline = monotonic() + 5
        while view["status"] not in {"completed", "stopped"} and monotonic() < deadline:
            sleep(.005)
            view = store.view(sid)
        assert len(attempted) == (2 if released else 1)
        assert view["turns"] == [] and view["completed_rounds"] == 0
        if released:
            assert view["status"] == "completed"
            assert len(view["final_ranking"]["results"]) == 10
            assert view["dialogue_continuation"]["exhausted_round"] == 1
            assert view["refinement_states"] == {"osm": "completed", "vlm": "coverage_missing"}
        else:
            assert view["status"] == "stopped" and view["stop_code"] == "RELEASE_UNVERIFIED"
            assert "final_ranking" not in view and "dialogue_continuation" not in view
    finally:
        store.close()


@pytest.mark.parametrize("version", FLEXIBLE_VERSIONS)
def test_flexible_factorial_review_admits_b_and_retries_only_c(tmp_path, contracts, version):
    from backend.atlas_api.dialogue_workers import Terminal
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter, session_id_for
    from scripts.pgx_publish_question_review import publish
    from src.tfg_phase0 import dialogue_text_blocks as blocks, dq_recovery_policy
    from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
    from src.tfg_phase0.factorial_execution import CampaignPaused
    from src.tfg_phase0.pgx_supervisor_dispatch import digest

    exterior = Path(__file__).resolve().parents[1] / "config/dialogue-exterior-development.json"
    if exterior.is_file() and version == dq_recovery_policy.CLAUSE_OBSERVATION_VERSION:
        from factorial_exterior_simulation import exercise_arms
        with pytest.MonkeyPatch.context() as environment:
            exercise_arms(tmp_path, environment, reject_color=True)
        return
    store, profile = ordinary_store(tmp_path)
    store.workers.question_recovery_policy = version
    directed = version == dq_recovery_policy.DIRECTED_OBSERVATION_VERSION
    rejection = "natural_spanish" if directed else "grounded_options_or_neutral"
    store.workers.protected_dispatch = True
    store.workers.root = tmp_path / "operations"
    store.workers.root.mkdir()
    calls = []

    def question(operation, payload, _cancelled):
        recovery = payload["question_recovery"]
        calls.append((operation["round"], recovery["retry"], recovery.get("review_issue")))
        literal = {
            (0, None): "¿De qué material es el pavimento de la plaza?",
            (1, None): "¿Qué costura bebe la plaza?" if directed else "¿De qué material es la fuente de la plaza?",
            (1, "semantic"): "¿Se ve una fuente en el centro de la plaza?",
            (2, None): "¿Hay árboles junto a los soportales?",
        }[operation["round"], recovery["retry"]]
        receipt = {"status": "SUCCEEDED", "operation_sha256": "1" * 64, "reservation_sha256": "2" * 64,
                   "terminal_sha256": "3" * 64, "release_sha256": "4" * 64, "output_sha256": "5" * 64}
        receipt["sha256"] = digest(receipt)
        return Terminal(**operation, status="SUCCEEDED", released=True, result={
            "main_question": literal, "clarifications": [], "validated": True,
            "panel_sha256": blocks.digest(payload["panel"]),
        }, telemetry={"supervisor_terminal": receipt, "pgx_authority_sha256": "a" * 64})

    store.workers.ports["question"] = question
    adapter = FactorialSessionAdapter(store, profile, campaign_sha="flexible", responses=tmp_path / "answers", interval=.01)
    row = job(True, True, True)
    sid = session_id_for("flexible", row)
    execute = adapter.execute
    try:
        for index, level in enumerate(("B", "C", "A", "B")):
            with pytest.raises(CampaignPaused) as waiting:
                execute(row, DESCRIPTION)
            assert waiting.value.detail["status"] == "awaiting_question_review"
            state = store.load(sid)
            path = Path(state["pending"]["ready_file"])
            request = json.loads(path.with_name("question-review.request.json").read_bytes())
            assert request["admission_policy"] == version
            assert request["ground_truth_used"] is False
            assert len(request["images"]) == 9
            checks = dict.fromkeys(dq_recovery_policy.REVIEW_CHECKS, True)
            checks.update(discriminative=level == "A", grounded_options_or_neutral=directed or level != "C")
            literal = request["projection"]["main_question"]
            verdict = {
                "review_request_sha256": blocks.digest(request), "round_sha256": request["round_sha256"],
                "reviewer": "Codex", "ground_truth_used": False, "checks": checks,
                "interrogatives": [{"question": literal, "nonredundant": True,
                                    "natural_spanish": not directed or level != "C",
                                    "physical_environment": True, "related_to_main": True,
                                    "requested_detail": "Propiedad física de la plaza.", "basis": "Ficha sintética."}],
            }
            verdict_path = tmp_path / f"verdict-{index}.json"
            verdict_path.write_text(json.dumps({**verdict, "round_sha256": "0" * 64}))
            verdict_path.chmod(0o600)
            if exterior.is_file():
                # Los perfiles anteriores no tienen identidad del perfil v11.
                # Rechazar tanto el recibo manipulado como uno antes admisible.
                for document in ({**verdict, "round_sha256":"0"*64}, verdict):
                    verdict_path.write_text(json.dumps(document))
                    with pytest.raises(ValueError, match="perfil exterior v11"):
                        publish(store.root, sid, verdict_path)
                    assert not path.exists()
                    assert store.load(sid) == state
                assert calls == [(0, None, None)]
                return
            with pytest.raises(ValueError, match="vinculación válida"):
                publish(store.root, sid, verdict_path)
            assert not path.exists()
            verdict_path.write_text(json.dumps(verdict))
            published = publish(store.root, sid, verdict_path)
            assert published["level"] == level
            assert published["reasons"] == ([rejection] if level == "C" else [])
            assert publish(store.root, sid, verdict_path) == published
            execute = adapter.resume
            if level != "C":
                with pytest.raises(CampaignPaused) as awaiting_answer:
                    execute(row, DESCRIPTION)
                pause = awaiting_answer.value.detail
                assert pause["round"] == state["round"] + 1 and pause["question"] == literal
                finalize_json_atomic(output_path=tmp_path / "answers" / sid / f"Q{pause['round']}.json", document={
                    "session_id": sid, "round": pause["round"], "question_sha256": pause["question_sha256"],
                    "source": "simulated_fixture", "answer": ("Es de piedra.", None, "No la veo.", "No puedo confirmarlo.")[index],
                })
        result = adapter.resume(row, DESCRIPTION)
        assert calls == [(0, None, None), (1, None, None), (1, "semantic", rejection), (2, None, None)]
        assert [row["level"] for row in result["runtime"]["question_admissions"]] == ["B", "C", "A", "B"]
        assert len(store.load(sid)["rankings"]) == 4
        assert len(result["final_order"]) == 50
    finally:
        store.close()


@pytest.mark.parametrize("interrupt_in_drain", [False, True])
def test_factorial_recovers_interrupted_dispatch_without_a_new_session_or_operation(
        tmp_path, contracts, interrupt_in_drain):
    from datetime import datetime, timedelta, timezone

    from backend.atlas_api.dialogue_pgx import PGXWorkerPort
    from backend.atlas_api.factorial_adapter import ExecutionWindow, FactorialSessionAdapter, session_id_for
    from src.tfg_phase0.factorial_execution import CampaignPaused

    store, profile = ordinary_store(tmp_path)
    store.workers.protected_dispatch = True
    fixture_text = store.workers.ports["text"]
    calls = []
    start = datetime(2026, 12, 8, 22, tzinfo=timezone.utc)
    clock = [start]

    class InterruptedPort(PGXWorkerPort):
        def __call__(self, operation, payload, cancelled):
            calls.append(operation)
            if len(calls) == 1:
                if interrupt_in_drain:
                    clock[0] = start + timedelta(seconds=9)
                raise ConnectionResetError("Conexión perdida después de enviar la operación")
            return fixture_text(operation, payload, cancelled)

    store.workers.ports["text"] = InterruptedPort(
        object(), tmp_path, tmp_path, publisher_uid=os.geteuid() + 1, authority_sha256="f" * 64, project=None,
    )
    row = job(False, False, False)
    sid = session_id_for("test-recovery", row)

    def adapter(stop_seconds):
        window = ExecutionWindow(start + timedelta(seconds=stop_seconds), 2, clock=lambda: clock[0])
        return FactorialSessionAdapter(store, profile, campaign_sha="test-recovery", responses=tmp_path,
                                       window=window, interval=.01)

    try:
        if interrupt_in_drain:
            with pytest.raises(CampaignPaused) as deferred:
                adapter(10).execute(row, DESCRIPTION)
            assert deferred.value.detail["stage"] == "text"
            interrupted = store.load(sid)
            assert interrupted["stop_code"] == "WORKER_INTERRUPTED"
            assert interrupted["workers"][0]["operation"] == calls[0]
            assert "protected_resume" not in interrupted["workers"][0]
            with pytest.raises(CampaignPaused):
                adapter(10).resume(row, DESCRIPTION)
            assert store.load(sid) == interrupted
            assert len(calls) == 1
            result = adapter(30).resume(row, DESCRIPTION)
        else:
            result = adapter(10).execute(row, DESCRIPTION)
        state = store.load(sid)
        assert result["runtime"]["outcome"] == "valid_without_refinement"
        assert len(calls) == 2 and calls[0] == calls[1] == state["workers"][0]["operation"]
        assert state["workers"][0]["protected_resume"]["previous_status"] == "interrupted"
        assert list(store.root.glob("*.json")) == [store.root / f"{sid}.json"]
    finally:
        store.close()


@pytest.mark.parametrize("technical", [False, True])
def test_native_panel_deficit_and_technical_error_remain_distinct(tmp_path, contracts, technical):
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter
    from src.tfg_phase0.factorial_execution import CampaignUnsuccessful

    store, profile = ordinary_store(tmp_path, shortage={
        "available": 8, "minimum": 9, "technical_acquisition": technical,
    })
    try:
        adapter = FactorialSessionAdapter(store, profile, campaign_sha="coverage", responses=tmp_path, interval=.01)
        with pytest.raises(CampaignUnsuccessful) as caught:
            adapter.execute(job(True, False, False), DESCRIPTION)
        error = caught.value
        assert error.status == ("failed" if technical else "coverage_missing")
        assert str(error) == "INCOMPLETE_PANEL"
        assert error.diagnostic["last_ct2l_round"] == 0
        assert len(error.diagnostic["diagnostic_ct2l_top10"]) == 10
    finally:
        store.close()


def test_simulated_observer_completes_q1_q3_and_resumes_saved_answer(tmp_path, contracts, monkeypatch):
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter, session_id_for
    from src.tfg_phase0.factorial_observer import ObservationArchive, private_read

    calls = []

    def generate(context, images):
        assert set(context) == {"description", "orientation_degrees", "prior_turns", "current_questions", "statements",
                                "evidence_dates_by_statement"}
        assert images == []
        calls.append(context)
        return {"selected": ["s1"], "unconfirmed": list(range(1, len(context["current_questions"])))}, None

    root, config = archive_fixture(tmp_path, description=DESCRIPTION)
    archive = ObservationArchive(root, config, generate)
    store, profile = ordinary_store(tmp_path / "native")
    adapter = FactorialSessionAdapter(
        store, profile, campaign_sha="simulated", observer=SimpleNamespace(respond=archive.answer),
        answer_receipts=tmp_path / "receipt", interval=.01,
    )
    row = job(True, False, False)
    sid = session_id_for("simulated", row)
    submit = store.answer

    def interrupt(*args):
        raise KeyboardInterrupt

    try:
        monkeypatch.setattr(store, "answer", interrupt)
        with pytest.raises(KeyboardInterrupt):
            adapter.execute(row, DESCRIPTION)
        first = private_read(tmp_path / "receipt" / sid / "Q1.json")
        assert store.load(sid)["status"] == "awaiting_answer"
        monkeypatch.setattr(store, "answer", submit)
        result = adapter.resume(row, DESCRIPTION)
        assert result["runtime"]["observer_receipt_sha256"][0] == first["sha256"]
        fresh = result["runtime"]["observer_answers"]
        assert [row["round"] for row in fresh] == [1, 2, 3]
        assert all(not row["cached"] and row["new_codex_inference"] for row in fresh)
        assert all(row["exchange_seconds"] >= 0 for row in fresh)
        assert len(store.load(sid)["rankings"]) == 4
        assert len(calls) == 3 and [len(context["prior_turns"]) for context in calls] == [0, 1, 2]
        assert calls[1]["prior_turns"][0]["answer"].startswith("Veo una puerta verde.")

        other = job(True, True, False)
        result = adapter.execute(other, DESCRIPTION)
        assert len(result["runtime"]["observer_receipt_sha256"]) == 3
        cached = result["runtime"]["observer_answers"]
        assert all(row["cached"] and not row["new_codex_inference"] for row in cached)
        assert [row["source_receipt_sha256"] for row in fresh] == [row["source_receipt_sha256"] for row in cached]
        assert [row["source_elapsed_seconds"] for row in fresh] == [row["source_elapsed_seconds"] for row in cached]
        assert len(calls) == 3
        other_sid = session_id_for("simulated", other)
        assert private_read(tmp_path / "receipt" / other_sid / "Q1.json")["result"]["cached"] is True
    finally:
        store.close()


@pytest.mark.parametrize("wait_for_permissions", [False, True])
def test_protected_observer_grant_pauses_and_reuses_question(tmp_path, contracts, wait_for_permissions):
    from time import sleep

    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter, session_id_for
    from src.tfg_phase0.factorial_execution import CampaignPaused
    from src.tfg_phase0.factorial_observer import ObserverFailure, UNKNOWN, private_read

    store, profile = ordinary_store(tmp_path)
    receipts = tmp_path / "observer-receipts"
    row = job(True, False, False)
    sid = session_id_for("protected", row)
    authorized = False
    requests = []
    pending = None

    def bind(state, request):
        assert state["id"] == sid
        return {"session_id": sid, "request": request}

    def respond(envelope):
        requests.append(envelope)
        if not authorized:
            raise ObserverFailure("OBSERVER_SESSION_NOT_AUTHORIZED")
        return {"answer": UNKNOWN, "receipt_sha256": "a" * 64, "cached": False,
                "model": None, "elapsed_seconds": 0.0}

    def wait(interval):
        nonlocal authorized, pending
        if wait_for_permissions and requests and not authorized:
            pending = store.load(sid)
            assert pending["status"] == "awaiting_answer" and not receipts.exists()
            authorized = True
        sleep(interval)

    adapter = FactorialSessionAdapter(
        store, profile, campaign_sha="protected", observer=SimpleNamespace(respond=respond),
        observer_binding=bind, answer_receipts=receipts, interval=.01, wait=wait,
        wait_for_permissions=wait_for_permissions,
        window=SimpleNamespace(admits_stage=lambda: True, expired=lambda: False) if wait_for_permissions else None,
    )
    try:
        if wait_for_permissions:
            result = adapter.execute(row, DESCRIPTION)
        else:
            with pytest.raises(CampaignPaused) as caught:
                adapter.execute(row, DESCRIPTION)
            assert caught.value.detail["status"] == "awaiting_observer_grant"
            assert caught.value.detail["round"] == 1
            pending = store.load(sid)
            assert not receipts.exists()
            authorized = True
            result = adapter.resume(row, DESCRIPTION)
        assert pending["status"] == "awaiting_answer"
        assert pending["workers"][-1]["terminal"]["released"]
        assert requests[0] == requests[1]
        assert [request["request"]["question"]["round"] for request in requests] == [1, 1, 2, 3]
        assert private_read(receipts / sid / "Q1.json")["result"]["answer"] == UNKNOWN
        assert store.load(sid)["workers"][:len(pending["workers"])] == pending["workers"]
        assert result["runtime"]["outcome"] == "valid_without_refinement"
    finally:
        store.close()


def test_factorial_resumes_persisted_observation_after_envelope_removal(tmp_path, contracts):
    from datetime import datetime, timedelta, timezone

    from backend.atlas_api.factorial_adapter import ExecutionWindow, FactorialSessionAdapter, session_id_for
    from src.tfg_phase0.factorial_execution import CampaignPaused
    from src.tfg_phase0.factorial_observer import UNKNOWN, private_read

    store, profile = ordinary_store(tmp_path / "sessions")
    receipts = tmp_path / "observer-receipts"
    row = job(True, False, False)
    sid = session_id_for("protected", row)
    now = datetime.now(timezone.utc)
    clock = [now]
    requested = []

    class Binding:
        published = True

        def released_envelope(self, state, request):
            assert state["id"] == sid
            terminal = state["workers"][-1]["terminal"]
            assert terminal["released"]
            return {"session_id": sid, "request": request, "terminal": terminal}

        def __call__(self, state, request):
            if not self.published:
                raise FileNotFoundError("sobre retirado de la primera ronda")
            return self.released_envelope(state, request)

    binding = Binding()

    def respond(envelope):
        requested.append(envelope)
        clock[0] = now + timedelta(seconds=9)
        return {"answer": UNKNOWN, "receipt_sha256": "a" * 64, "cached": False,
                "model": None, "elapsed_seconds": 0.0}

    def adapter(stop_seconds):
        window = ExecutionWindow(now + timedelta(seconds=stop_seconds), 2, clock=lambda: clock[0])
        return FactorialSessionAdapter(store, profile, campaign_sha="protected", answer_receipts=receipts,
                                       observer=SimpleNamespace(respond=respond), observer_binding=binding,
                                       window=window, interval=.01)

    try:
        with pytest.raises(CampaignPaused) as first_pause:
            adapter(10).execute(row, DESCRIPTION)
        assert first_pause.value.detail["stage"] == "observer_submit"
        receipt_path = receipts / sid / "Q1.json"
        saved = private_read(receipt_path)
        pending = store.load(sid)
        assert pending["status"] == "awaiting_answer" and pending["round"] == 0

        binding.published = False
        with pytest.raises(CampaignPaused) as second_pause:
            adapter(30).resume(row, DESCRIPTION)
        assert second_pause.value.detail["status"] == "awaiting_observer_grant"
        assert second_pause.value.detail["round"] == 2
        resumed = store.load(sid)
        assert resumed["workers"][:len(pending["workers"])] == pending["workers"]
        assert resumed["turns"][0]["answer"] == UNKNOWN
        assert private_read(receipt_path) == saved
        assert len(requested) == 1
    finally:
        store.close()


def test_factorial_reuses_admitted_prefixes_and_keeps_eight_distinct_results(tmp_path, contracts, monkeypatch):
    from backend.atlas_api.factorial_adapter import ExecutionWindow, FactorialSessionAdapter, session_id_for
    from src.tfg_phase0.factorial_execution import CampaignPaused
    from src.tfg_phase0.factorial_observer import ObservationArchive, digest, private_read
    from datetime import datetime, timedelta, timezone

    def generate(context, images):
        assert images == []
        return {"selected": ["s1"], "unconfirmed": list(range(1, len(context["current_questions"])))}, None

    root, config = archive_fixture(tmp_path)
    archive = ObservationArchive(root, config, generate)
    store, profile = ordinary_store(tmp_path / "native")
    calls = []

    def track(stage, port):
        def execute(operation, payload, event):
            calls.append((stage, operation["round"]))
            return port(operation, payload, event)
        return execute

    monkeypatch.setattr(store.workers, "ports", {stage: track(stage, port) for stage, port in store.workers.ports.items()})
    end = datetime(2026, 12, 6, 13, 30, tzinfo=timezone.utc)
    clock = [end - timedelta(minutes=10)]
    adapter = FactorialSessionAdapter(
        store, profile, campaign_sha="test-prefixes", observer=SimpleNamespace(respond=archive.answer),
        answer_receipts=tmp_path / "receipts", interval=.01, reuse_prefixes=True,
        window=ExecutionWindow(end, 30, clock=lambda: clock[0]),
    )
    try:
        results = {}
        for dialogue, osm, vlm in product((False, True), repeat=3):
            row = job(dialogue, osm, vlm)
            if dialogue and osm and vlm:
                clock[0] = end - timedelta(seconds=10)
                with pytest.raises(CampaignPaused) as deferred:
                    adapter.execute(row, DESCRIPTION)
                assert deferred.value.detail["stage"] == "vlm"
                origin_id = session_id_for("test-prefixes", job(True, False, False))
                origin = store.load(origin_id)
                store.save({**origin, "stop_code": "UNEXPECTED_CHANGE"})
                prior_calls = calls.copy()
                clock[0] = end - timedelta(minutes=10)
                with pytest.raises(ValueError, match="expedientes de origen"):
                    adapter.resume(row, DESCRIPTION)
                assert calls == prior_calls
                assert store.load(deferred.value.detail["session_id"])["status"] == "awaiting_execution_window"
                store.save(origin)
                receipt_path = tmp_path / "receipts" / origin_id / "Q2.json"
                verified_receipt = receipt_path.read_bytes()
                altered = private_read(receipt_path)
                altered["request"]["prior_turns"][0]["answer"] += " Alterada."
                altered["request_sha256"] = digest(altered["request"])
                del altered["sha256"]
                receipt_path.write_text(json.dumps({**altered, "sha256": digest(altered)}))
                with pytest.raises(ValueError, match="observaciones de origen"):
                    adapter.resume(row, DESCRIPTION)
                assert calls == prior_calls
                assert store.load(deferred.value.detail["session_id"])["status"] == "awaiting_execution_window"
                receipt_path.write_bytes(verified_receipt)
                target = store.load(deferred.value.detail["session_id"])
                changed = store.load(target["id"])
                changed["turns"][0]["answer"] += " Alterada."
                store.save(changed)
                with pytest.raises(ValueError, match="expedientes de origen"):
                    adapter.resume(row, DESCRIPTION)
                assert calls == prior_calls
                store.save(target)
                truncated = store.load(target["id"])
                truncated["prefix_reuse"]["terminals"].pop()
                store.save(truncated)
                with pytest.raises(ValueError, match="expedientes de origen"):
                    adapter.resume(row, DESCRIPTION)
                assert calls == prior_calls
                store.save(target)
                wrong_status = store.load(target["id"])
                wrong_status["workers"][-1]["status"] = "FAILED"
                store.save(wrong_status)
                with pytest.raises(ValueError, match="terminal original"):
                    adapter.resume(row, DESCRIPTION)
                assert calls == prior_calls
                store.save(target)
                missing_osm = store.load(target["id"])
                reuse = missing_osm["prefix_reuse"]
                osm_origin = session_id_for("test-prefixes", job(True, True, False))
                del reuse["origins"][osm_origin]
                reuse["terminals"].pop()
                store.save(missing_osm)
                with pytest.raises(ValueError, match="expedientes de origen"):
                    adapter.resume(row, DESCRIPTION)
                assert calls == prior_calls
                store.save(target)
                missing = store.load(target["id"])
                del missing["prefix_reuse"]
                store.save(missing)
                with pytest.raises(ValueError, match="expedientes de origen"):
                    adapter.resume(row, DESCRIPTION)
                assert calls == prior_calls
                store.save(target)
            results[dialogue, osm, vlm] = adapter.execute(row, DESCRIPTION)
        assert len({result["runtime"]["session_id"] for result in results.values()}) == 8
        assert calls.count(("text", 0)) == calls.count(("retrieval", 0)) == 2
        assert [round_index for stage, round_index in calls if stage == "question"] == [0, 1, 2]
        assert [round_index for stage, round_index in calls if stage == "osm"] == [0, 3]
        assert [round_index for stage, round_index in calls if stage == "vlm"] == [0, 0, 3, 3]
        base = results[True, False, False]
        final = results[True, True, True]
        assert final["ct2l_terminal"] == base["ct2l_terminal"]
        for stage, ranking in base["runtime"]["stage_top10"].items():
            assert final["runtime"]["stage_top10"][stage] == ranking
        assert final["runtime"]["observer_receipt_sha256"] == base["runtime"]["observer_receipt_sha256"]
        assert not any(row["new_codex_inference"] for row in final["runtime"]["observer_answers"])
        assert len(final["runtime"]["prefix_reuse"]["terminals"]) == 15
        assert adapter.resume(job(True, True, True), DESCRIPTION) == final

        # Un sello recalculado no hace equivalente un control con otro literal.
        control = job(False, True, False)
        target = store.load(session_id_for("test-prefixes", control))
        origin_id = target["prefix_reuse"]["base_session_id"]
        origin = store.load(origin_id)
        changed = dict(origin, description="Otra descripción exterior de prueba.")
        store.save(changed)
        target["prefix_reuse"]["origins"][origin_id] = digest(changed)
        store.save(target)
        with pytest.raises(ValueError, match="origen|manifiesto"):
            adapter.resume(control, DESCRIPTION)
        store.save(origin)

        origin = store.load(session_id_for("test-prefixes", job(True, False, False)))
        origin["refinement"]["provenance"]["unexpected_change"] = True
        store.save(origin)
        with pytest.raises(ValueError, match="expedientes de origen"):
            adapter.resume(job(True, True, True), DESCRIPTION)
        assert calls.count(("vlm", 3)) == 2
    finally:
        store.close()


def archive_fixture(tmp_path, *, description=DESCRIPTION, statement="Veo una puerta verde."):
    import os

    root = tmp_path / "observer"
    folder = root / "dossiers"
    folder.mkdir(parents=True, mode=0o700)
    evidence = "Registro de campo sintético para esta prueba.".encode()
    (root / "record.txt").write_bytes(evidence)
    document = {
        "query_id": "fixture", "description": description,
        "observer_reference": {"latitude": 40.41001, "longitude": -3.71001, "accuracy_m": 5,
                               "source": "fixture", "date": "2026-11-29"},
        "orientation_degrees": None,
        "evidence": [{"id": "obs-1", "kind": "field_record", "path": "record.txt", "sha256": sha256(evidence).hexdigest(),
                      "source": "Registro de prueba", "date": "2026-11-29", "authorized_for_codex": True}],
        "statements": [{"id": "s1", "literal": statement, "evidence_ids": ["obs-1"], "verified_by": "fixture"}],
    }
    data = json.dumps(document).encode()
    (folder / "fixture.json").write_bytes(data)
    (root / "index.json").write_text(json.dumps({"fixture": sha256(data).hexdigest()}))
    config = {"partition": "development_fixture", "runner_uid": os.geteuid(), "model": "fixture",
              "cli_version": "fixture", "cli_sha256": "0" * 64, "timeout_seconds": 10, "max_calls": 4,
              "max_image_bytes": 65536, "max_images": 3}
    return root, config


def test_observer_cache_binds_entire_dialogue_and_logs_evidence(tmp_path):
    from src.tfg_phase0.factorial_observer import ObservationArchive, UNKNOWN, private_read, validate_public

    root, config = archive_fixture(tmp_path)
    calls = []

    def generate(context, _images):
        calls.append(context)
        return {"selected": ["s1"], "unconfirmed": [1]}, {"input_tokens": 10, "output_tokens": 2}

    archive = ObservationArchive(root, config, generate)
    q1 = {"round": 1, "question": "¿De qué color es la puerta?", "clarifications": ["¿Pone un nombre?"]}
    request = {"query_id": "fixture", "description": DESCRIPTION, "question": q1, "prior_turns": []}
    first = archive.answer(request)
    assert first["answer"] == f"Veo una puerta verde. {UNKNOWN}"
    assert first["cached"] is False
    assert archive.answer(request)["cached"] is True
    audit, = archive.cache.glob("*.result.json")
    record = private_read(audit)
    assert record["evidence"][0]["source"] == "Registro de prueba"
    assert record["unconfirmed"] == ["¿Pone un nombre?"]
    assert record["usage"]["input_tokens"] == 10
    q2 = {**q1, "round": 2}
    revised = {**request, "question": q2, "prior_turns": [{**q1, "answer": first["answer"]}]}
    archive.answer(revised)
    archive.answer({**revised, "prior_turns": [{**q1, "answer": UNKNOWN}]})
    archive.answer({**request, "question": {**q1, "clarifications": ["¿Se lee un nombre?"]}})
    assert len(calls) == 4
    from src.tfg_phase0.factorial_observer import ObserverFailure
    with pytest.raises(ObserverFailure, match="OBSERVER_BUDGET_EXHAUSTED"):
        archive.answer({**request, "question": {**q1, "question": "¿La puerta es verde?"}})
    with pytest.raises(ValueError):
        validate_public(archive.manifest, [{"location_id": "fixture", "description": DESCRIPTION}])
    with pytest.raises(ValueError):
        archive.answer({**request, "ranking": [1]})
    with pytest.raises(ValueError):
        archive.answer({**request, "query_id": "H38"})


def test_operational_development_observer_requires_live_quota_and_uses_verified_text(tmp_path, monkeypatch):
    from scripts import run_pgx_session_observer as runtime
    from src.tfg_phase0.factorial_observer import ObserverFailure

    root, config = archive_fixture(tmp_path)
    path = root / "dossiers/fixture.json"
    dossier = json.loads(path.read_bytes())
    dossier.pop("observer_reference")

    def seal_dossier():
        raw = json.dumps(dossier).encode()
        path.write_bytes(raw)
        (root / "index.json").write_text(json.dumps({"fixture": sha256(raw).hexdigest()}))

    calls = []

    def generate(context, images):
        assert images == [] and "observer_reference" not in context
        calls.append(context)
        return {"selected": ["s1"], "unconfirmed": []}, None

    dossier["evidence"][0]["kind"] = "photo"
    seal_dossier()
    with pytest.raises(ValueError, match="tipo de evidencia autorizado"):
        runtime.BoundDevelopmentArchive(root, config, generate, grants=tmp_path, publisher_uid=os.geteuid())
    dossier["evidence"][0]["kind"] = "field_record"
    seal_dossier()
    archive = runtime.BoundDevelopmentArchive(root, config, generate, grants=tmp_path, publisher_uid=os.geteuid())
    assert archive.manifest["quota_check_timeout_seconds"] == runtime.ACCOUNT_QUOTA_CHECK_SECONDS
    request = {"query_id": "fixture", "description": DESCRIPTION, "prior_turns": [],
               "question": {"round": 1, "question": "¿De qué color es la puerta?", "clarifications": []}}
    budgets = {}
    monkeypatch.setattr(runtime, "read_account_windows", lambda: budgets)
    with pytest.raises(ObserverFailure, match="OBSERVER_BUDGET_UNVERIFIED"):
        archive.answer(request)
    from src.tfg_phase0.factorial_observer import private_write
    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone.utc)
    body = dict(contract="atlas-observer-included-only/v1", observer_sha256=archive.manifest["sha256"],
                confirmed_at=now.isoformat(), expires_at=(now + timedelta(minutes=5)).isoformat(),
                maximum_calls=config["max_calls"], additional_spend_allowed=False, proof_sha256="b"*64)
    budget = tmp_path / (archive.manifest["sha256"] + ".budget.json")
    private_write(budget, body)
    with pytest.raises(ObserverFailure, match="OBSERVER_BUDGET_UNVERIFIED"):
        archive.answer(request)
    budgets["codex/primary"] = {"remaining_percent": 0}
    with pytest.raises(ObserverFailure, match="OBSERVER_BUDGET_EXHAUSTED"):
        archive.answer(request)
    assert not list(archive.cache.glob("*.attempt.json"))
    budgets["codex/primary"]["remaining_percent"] = 1
    answer = archive.answer(request)
    del budgets["codex/primary"]
    assert archive.answer(request)["receipt_sha256"] == answer["receipt_sha256"]
    assert len(calls) == 1 and calls[0]["statements"] == {"s1": "Veo una puerta verde."}


def test_observer_socket_waits_for_the_sealed_quota_probe_and_generation(monkeypatch, tmp_path):
    from io import BytesIO

    from src.tfg_phase0 import factorial_observer as observer
    from src.tfg_phase0.pgx_observer_session import SessionObserverClient

    manifest = {"sha256": "a" * 64, "observer_uid": 995, "timeout_seconds": 10}
    timeouts = []

    class Socket:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return None

        def settimeout(self, value):
            timeouts.append(value)

        def connect(self, _):
            pass

        def sendall(self, _):
            pass

        def makefile(self, _):
            return BytesIO(json.dumps({"status": "ready", "observer_sha256": manifest["sha256"]}).encode() + b"\n")

    monkeypatch.setattr(observer.socket, "socket", lambda *_: Socket())
    monkeypatch.setattr(observer, "peer_uid", lambda _: manifest["observer_uid"])
    for quota in ({}, {"quota_check_timeout_seconds": observer.ACCOUNT_QUOTA_CHECK_SECONDS}):
        scoped = {**manifest, **quota}
        client = SessionObserverClient(tmp_path / "observer.sock", scoped)
        assert client._call({"action": "preflight"})["status"] == "ready"
    assert timeouts == [20, 66]
    assert observer.observer_work_timeout(scoped) + 30 == 86
    with pytest.raises(ValueError, match="plazo del observador"):
        observer.observer_work_timeout({**manifest, "quota_check_timeout_seconds": 47})


def test_observer_response_must_cite_frozen_statements_and_failures_do_not_retry(tmp_path):
    from src.tfg_phase0.factorial_observer import ObservationArchive, ObserverFailure

    root, config = archive_fixture(tmp_path)
    calls = 0

    def generate(_context, _images):
        nonlocal calls
        calls += 1
        return {"selected": ["inventado"], "unconfirmed": []}, None

    archive = ObservationArchive(root, config, generate)
    request = {"query_id": "fixture", "description": DESCRIPTION, "prior_turns": [],
               "question": {"round": 1, "question": "¿De qué color es la puerta?", "clarifications": []}}
    for _ in range(2):
        with pytest.raises(ObserverFailure, match="OBSERVER_GENERATION_FAILED"):
            archive.answer(request)
    assert calls == 1
    result, = archive.cache.glob("*.result.json")
    result.unlink()
    with pytest.raises(ObserverFailure, match="OBSERVER_INTERRUPTED_NO_RETRY"):
        archive.answer(request)
    assert calls == 1


@pytest.mark.parametrize("statement", ["Veo algo a mi izquierda.", "La puerta está en 40.41001, -3.71001."])
def test_dossier_rejects_unsupported_orientation_and_coordinate_literals(tmp_path, statement):
    from src.tfg_phase0.factorial_observer import ObservationArchive

    root, config = archive_fixture(tmp_path, statement=statement)
    with pytest.raises(ValueError, match="Enunciado sin soporte admisible"):
        ObservationArchive(root, config, None)


def test_unix_observer_returns_only_literal_and_receipt(tmp_path):
    from multiprocessing import Process
    from time import monotonic, sleep

    from src.tfg_phase0.factorial_observer import ObservationArchive, ObserverClient, serve

    root, config = archive_fixture(tmp_path)
    archive = ObservationArchive(root, config, lambda *_: ({"selected": ["s1"], "unconfirmed": []}, None))
    path = tmp_path / "observer.sock"
    service = Process(target=serve, args=(path, archive))
    service.start()
    try:
        limit = monotonic() + 5
        while not path.exists() and monotonic() < limit:
            sleep(.02)
        client = ObserverClient(path, archive.manifest)
        assert client._call({"action": "preflight"})["status"] == "ready"
        result = client.respond({"query_id": "fixture", "description": DESCRIPTION, "prior_turns": [],
                                 "question": {"round": 1, "question": "¿De qué color es?", "clarifications": []}})
        assert result["answer"] == "Veo una puerta verde."
        assert {"request_sha256", "receipt_sha256", "observer_sha256", "answer", "cached",
                "elapsed_seconds", "model", "prompt_version"} == set(result)
    finally:
        service.terminate()
        service.join(5)


def test_night_deadline_resumes_after_persisted_stage_without_relaunch(tmp_path, contracts):
    from datetime import datetime, timedelta, timezone

    from backend.atlas_api.factorial_adapter import ExecutionWindow, FactorialSessionAdapter, session_id_for
    from src.tfg_phase0.factorial_execution import CampaignPaused

    t0 = datetime(2026, 11, 29, 19, tzinfo=timezone.utc)
    now = [t0]
    store, profile = ordinary_store(tmp_path / "native")
    observed = []
    execute = store.workers.execute

    def record(operation, payload, event):
        observed.append(operation["stage"])
        result = execute(operation, payload, event)
        if observed == ["text"]:
            now[0] = t0 + timedelta(seconds=9)
        return result

    store.workers.execute = record
    row = job(False, False, False)

    def adapter(stop_at):
        return FactorialSessionAdapter(store, profile, campaign_sha="night", responses=tmp_path / "answers",
                                       window=ExecutionWindow(stop_at, 2, clock=lambda: now[0]), interval=.01)

    try:
        with pytest.raises(CampaignPaused) as paused:
            adapter(t0 + timedelta(seconds=10)).execute(row, DESCRIPTION)
        assert paused.value.detail["stage"] == "retrieval"
        sid = session_id_for("night", row)
        state = store.load(sid)
        assert state["status"] == "awaiting_execution_window"
        assert len(state["workers"]) == 1 and state["workers"][0]["terminal"]["released"] is True
        assert adapter(t0 + timedelta(seconds=30)).resume(row, DESCRIPTION)["runtime"]["stop_code"] == "DIALOGUE_DISABLED"
        assert observed == ["text", "retrieval"]
    finally:
        store.close()


def test_text_rejection_and_execution_pause_have_distinct_terminals(tmp_path, contracts):
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter
    from src.tfg_phase0.factorial_execution import CampaignPaused, read, run_campaign
    from src.tfg_phase0.refinement_pipeline import FACTORIAL_PROVISIONAL_STRATA, FACTORIAL_REGIONS

    cohort = [
        {"location_id": f"fixture-{region}-{length}-{index}", "region": region, "description_length": length,
         "description": f"Fixture de software {index}, {region}, {length}."}
        for region in FACTORIAL_REGIONS
        for length, count in FACTORIAL_PROVISIONAL_STRATA.items()
        for index in range(count)
    ]
    catalog = [f"candidate-{index:02}" for index in range(50)]
    adapter = FactorialSessionAdapter(SimpleNamespace(), None, campaign_sha="text-admission", responses=tmp_path)
    checkpoint = {"round": 0, "reserve": [{"candidate_id": item} for item in catalog]}
    attempts = []

    def execute(row, _description):
        attempts.append(row["variant"])
        if len(attempts) == 1:
            return adapter._result({
                "id": "text-rejection", "status": "stopped", "stop_code": "INVALID_TEXT",
                "workers": [], "rankings": [checkpoint], "round": 0, "events": [],
            }, row["modules"])
        raise CampaignPaused({"status": "awaiting_execution_window", "session_id": "paused"})

    options = dict(cohort=cohort, catalog=catalog, runtime={"fixture": "text-admission"}, execute=execute)
    result = run_campaign(tmp_path, **options, maximum_new=2)
    first = read(tmp_path / "runs/000/terminal.json")
    assert first["status"] == "failed" and first["error"]["message"] == "INVALID_TEXT"
    assert first["result"] is None and first["diagnostic"]["last_ct2l_round"] == 0
    assert first["diagnostic"]["diagnostic_ct2l_top10"] == catalog[:10]
    assert result["finished"] == 1 and result["pending"]["session_id"] == "paused"
    assert not (tmp_path / "runs/001/terminal.json").exists()
    start = read(tmp_path / "runs/001/start.json")

    def resume(row, _description):
        assert row["variant"] == attempts[-1]
        raise CampaignPaused({"status": "awaiting_execution_window", "session_id": "paused"})

    result = run_campaign(tmp_path, **options, maximum_new=0, resume=resume)
    assert result["new"] == 0 and result["finished"] == 1 and len(attempts) == 2
    assert read(tmp_path / "runs/000/terminal.json") == first
    assert read(tmp_path / "runs/001/start.json") == start


def test_night_deadline_cancels_only_inflight_owned_stage(tmp_path, contracts):
    from datetime import datetime, timedelta, timezone

    from backend.atlas_api.factorial_adapter import ExecutionWindow, FactorialSessionAdapter, session_id_for
    from backend.atlas_api.dialogue_workers import Terminal
    from src.tfg_phase0.factorial_execution import CampaignUnsuccessful

    t0 = datetime(2026, 11, 29, 19, tzinfo=timezone.utc)
    now = [t0]
    store, profile = ordinary_store(tmp_path / "native")
    observed = []

    def hold(operation, _payload, cancelled):
        observed.append(operation["stage"])
        now[0] = t0 + timedelta(seconds=11)
        assert cancelled.wait(3)
        from dataclasses import asdict
        return asdict(Terminal(**operation, status="CANCELLED", released=True))

    store.workers.execute = hold
    row = job(False, False, False)
    adapter = FactorialSessionAdapter(store, profile, campaign_sha="night-cancel", responses=tmp_path / "answers",
                                      window=ExecutionWindow(t0 + timedelta(seconds=10), 2, clock=lambda: now[0]),
                                      interval=.01)
    try:
        with pytest.raises(CampaignUnsuccessful, match="NIGHT_WINDOW_EXPIRED_IN_STAGE") as failure:
            adapter.execute(row, DESCRIPTION)
        assert failure.value.diagnostic["last_stage"] == "text"
        sid = session_id_for("night-cancel", row)
        assert store.load(sid)["workers"][-1]["terminal"]["released"] is True
        assert observed == ["text"]
    finally:
        store.close()


def test_production_observer_requires_current_quota_and_credit_reserve(tmp_path):
    from datetime import datetime, timedelta, timezone
    import os

    from src.tfg_phase0.factorial_observer import ObservationArchive, ObserverFailure, private_write

    archive = ObservationArchive.__new__(ObservationArchive)
    archive.root = archive.cache = tmp_path
    archive.config = {"max_calls": 4}
    archive.manifest = {"observer_uid": os.geteuid(), "sha256": "a" * 64}
    archive.production = True
    with pytest.raises(ObserverFailure, match="OBSERVER_BUDGET_UNVERIFIED"):
        archive.check_budget()

    now = datetime.now(timezone.utc)
    body = {"contract": "atlas-observer-account-budget/v1", "observer_sha256": archive.manifest["sha256"],
            "confirmed_at": (now - timedelta(minutes=1)).isoformat(),
            "expires_at": (now + timedelta(minutes=30)).isoformat(), "attempts_accounted": 0,
            "available_calls": 4, "available_microcredits": 3_000_000, "reserved_microcredits_per_call": 1_000_000}
    budget = tmp_path / "account-budget.json"
    private_write(budget, body)
    with pytest.raises(ObserverFailure, match="OBSERVER_BUDGET_EXHAUSTED"):
        archive.check_budget()
    archive.check_budget(required=1)
    budget.unlink()
    private_write(budget, {**body, "available_microcredits": 4_000_000})
    archive.check_budget()
    for index in range(4):
        (tmp_path / f"{index}.attempt.json").touch()
    with pytest.raises(ObserverFailure, match="OBSERVER_BUDGET_EXHAUSTED"):
        archive.check_budget(required=1)


def test_factorial_receipts_bind_stage_input_and_output_without_merging_arms(tmp_path, contracts):
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter
    from src.tfg_phase0.factorial_execution import digest

    store, profile = ordinary_store(tmp_path)
    adapter = FactorialSessionAdapter(store, profile, campaign_sha="fingerprints",
                                      responses=tmp_path / "answers", interval=.01)
    try:
        results = [adapter.execute(job(False, osm, vlm), DESCRIPTION)
                   for osm, vlm in ((False, False), (True, False), (False, True), (True, True))]
        assert len({result["runtime"]["session_id"] for result in results}) == 4
        assert all(row["ct2l_e0"] == results[0]["ct2l_e0"] for row in results)
        for result in results:
            runtime = result["runtime"]
            state = store.load(runtime["session_id"])
            for receipt, worker in zip(runtime["workers"], state["workers"], strict=True):
                assert receipt["input_sha256"] == worker["operation"]["input_sha256"]
                assert receipt["result_sha256"] == digest(worker["terminal"]["result"])
                assert receipt["terminal_sha256"] == digest(worker["terminal"])
        assert results[2]["runtime"]["workers"][-1]["stage"] == "vlm"
        assert results[3]["runtime"]["workers"][-1]["stage"] == "vlm"
        assert results[2]["runtime"]["workers"][-1]["input_sha256"] != results[3]["runtime"]["workers"][-1]["input_sha256"]
    finally:
        store.close()


def test_equal_e0_and_ct2l_with_changed_photo_bind_distinct_question_inputs(tmp_path, contracts):
    from copy import deepcopy
    from dataclasses import replace

    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter
    from src.tfg_phase0.dialogue_text_blocks import digest
    from src.tfg_phase0.factorial_execution import CampaignPaused

    store, profile = ordinary_store(tmp_path)
    adapter = FactorialSessionAdapter(store, profile, campaign_sha="changed-photo",
                                      responses=tmp_path / "answers", interval=.01)
    select_panel = store.workers.ports["panel"]
    question_port = store.workers.ports["question"]
    question_inputs = {}

    def capture_question(operation, payload, cancelled):
        question_inputs[operation["session_id"]] = deepcopy(payload)
        return question_port(operation, payload, cancelled)

    store.workers.ports["question"] = capture_question

    def changed_panel(operation, payload, cancelled):
        terminal = select_panel(operation, payload, cancelled)
        images = [dict(image) for image in terminal.result["images"]]
        photos_sha = sha256(b"alternate fixture jpeg").hexdigest()
        images[7].update(sha256=photos_sha, source_sha256=photos_sha)
        return replace(terminal, result={**terminal.result, "images": images})

    try:
        with pytest.raises(CampaignPaused) as first:
            adapter.execute(job(True, False, False), DESCRIPTION)
        store.workers.ports["panel"] = changed_panel
        with pytest.raises(CampaignPaused) as second:
            adapter.execute(job(True, True, False), DESCRIPTION)
        first_id, second_id = [paused.value.detail["session_id"] for paused in (first, second)]
        first_state, second_state = map(store.load, (first_id, second_id))

        def worker(state, stage):
            return next(row for row in state["workers"] if row["operation"]["stage"] == stage)

        def result(state, stage):
            return worker(state, stage)["terminal"]["result"]

        assert result(first_state, "text")["raw_output"] == result(second_state, "text")["raw_output"]
        assert (result(first_state, "retrieval")["native_ranking"]["ranking"]
                == result(second_state, "retrieval")["native_ranking"]["ranking"])
        first_payload = question_inputs[first_id]
        second_payload = question_inputs[second_id]
        assert first_payload["history"] == second_payload["history"] == []
        first_input_sha = worker(first_state, "question")["operation"]["input_sha256"]
        assert first_input_sha == digest(first_payload)
        assert first_input_sha != digest({**first_payload, "panel": second_payload["panel"]})
        assert (result(first_state, "question")["panel_sha256"]
                != result(second_state, "question")["panel_sha256"])
    finally:
        store.close()
def test_factorial_shares_compact_q3_and_qualified_visual_profile(tmp_path):
    from types import SimpleNamespace

    from scripts.run_factorial_runtime import native_environment

    profile = SimpleNamespace(path=tmp_path / "profile.json", seal="a" * 64)
    config = {name: str(tmp_path) for name in (
        "native_root", "photo_inventory", "f53_decoder", "vlm_checkpoint_runtime",
    )}
    config.update(dq_pilot_profile="gb10_ats_sequential", dq_compact_history=True,
                  vlm_profile="gb10_ats_joint", vlm_worker="joint", vlm_max_views=4)
    environment = native_environment(config, tmp_path, profile)
    assert environment["ATLAS_DQ_COMPACT_HISTORY"] == "true"
    assert environment["ATLAS_DQ_PILOT_PROFILE"] == "gb10_ats_sequential"
    assert environment["ATLAS_INTERACTIVE_DIALOGUE_PAUSED"] == "false"
    assert environment["ATLAS_INTERACTIVE_VLM_PROFILE"] == "gb10_ats_joint"
    assert environment["ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS"] == "true"
    assert environment["ATLAS_INTERACTIVE_VLM_MAX_VIEWS"] == "4"
    assert environment["ATLAS_INTERACTIVE_F53_CONDITIONED"] == "false"
    assert environment["ATLAS_INTERACTIVE_F53_PROFILE"] == "cpu"
    refiner = tmp_path / "refinement.py"
    refiner.write_text("# Fixture del refinador sellado\n")
    refiner_binding = {"path": str(refiner), "sha256": sha256(refiner.read_bytes()).hexdigest()}
    visual_config = {**config, "vlm_grounding_refiner": refiner_binding}
    grounded = native_environment(visual_config, tmp_path, profile)
    assert grounded["ATLAS_INTERACTIVE_VLM_REFINER"] == str(refiner)
    assert grounded["ATLAS_INTERACTIVE_VLM_REFINER_SHA256"] == refiner_binding["sha256"]
    with pytest.raises(ValueError, match="dos vistas CUDA"):
        native_environment({**visual_config, "vlm_max_views": 1}, tmp_path, profile)
    refiner.write_text("# Fixture alterado\n")
    with pytest.raises(ValueError, match="huella del refinador"):
        native_environment(visual_config, tmp_path, profile)
    runtime = tmp_path / "qwen-runtime.json"
    runtime.write_text("{}\n")
    binding = {"path": str(runtime), "sha256": sha256(runtime.read_bytes()).hexdigest()}
    sealed = {**config, "qwen_text_profile": "gb10_ats",
              "qwen_text_runtime": binding, "dq_pilot_runtime": binding, "vlm_runtime": binding}
    environment = native_environment(sealed, tmp_path, profile)
    assert environment["ATLAS_QWEN_TEXT_RUNTIME"] == str(runtime)
    assert environment["ATLAS_QWEN_TEXT_RUNTIME_SHA256"] == sealed["qwen_text_runtime"]["sha256"]
    assert environment["ATLAS_DQ_INDEPENDENT_RUNTIME_SHA256"] == binding["sha256"]
    assert environment["ATLAS_INTERACTIVE_VLM_RUNTIME_SHA256"] == binding["sha256"]
    contextual = native_environment({**sealed, "qwen_text_profile": "gb10_ats_contextual",
                                     "continuous_stability": True, "conditioned_f53": True,
                                     "f53_profile": "gb10_ats_static", "f53_runtime": binding}, tmp_path, profile)
    assert contextual["ATLAS_QWEN_TEXT_PROFILE"] == "gb10_ats_contextual"
    assert contextual["ATLAS_QWEN_TEXT_RUNTIME_SHA256"] == binding["sha256"]
    assert contextual["ATLAS_CONTINUOUS_STABILITY"] == "true"
    assert contextual["ATLAS_INTERACTIVE_F53_CONDITIONED"] == "true"
    assert contextual["ATLAS_INTERACTIVE_F53_PROFILE"] == "gb10_ats_static"
    assert contextual["ATLAS_INTERACTIVE_F53_RUNTIME_SHA256"] == binding["sha256"]
    with pytest.raises(ValueError, match="Configuración factorial de F5.3 inválida"):
        native_environment({**sealed, "conditioned_f53": "true"}, tmp_path, profile)
    with pytest.raises(ValueError, match="f53_runtime requiere el perfil gb10_ats_static"):
        native_environment({**sealed, "f53_profile": "cpu", "f53_runtime": binding}, tmp_path, profile)
    with pytest.raises(ValueError, match="requiere el perfil gb10_ats"):
        native_environment({**sealed, "qwen_text_profile": "cpu"}, tmp_path, profile)
    with pytest.raises(ValueError, match="worker conjunto"):
        native_environment({**sealed, "vlm_max_views": 1, "vlm_worker": "separate"}, tmp_path, profile)
    runtime.write_text("{}")
    with pytest.raises(ValueError, match="huella del entorno qwen_text_runtime"):
        native_environment(sealed, tmp_path, profile)
    with pytest.raises(ValueError, match="multivista CUDA calificado"):
        native_environment({**config, "vlm_profile": "cpu"}, tmp_path, profile)
    with pytest.raises(ValueError, match="fuera del perfil secuencial"):
        native_environment({**config, "dq_pilot_profile": "cpu"}, tmp_path, profile)


def test_factorial_manifest_keeps_the_two_visual_runner_fingerprints(tmp_path, monkeypatch):
    from scripts import run_factorial_runtime

    source = tmp_path / "refinement"
    source.mkdir()
    config = {"native_root": str(tmp_path), "photo_inventory": str(tmp_path),
              "f53_decoder": str(tmp_path), "vlm_checkpoint_runtime": str(tmp_path),
              "vlm_profile": "gb10_ats_joint", "vlm_worker": "joint", "refinement_source": str(source)}
    profile = SimpleNamespace(path=tmp_path / "gallery", seal="a" * 64, area={"catalog_identity": {}},
                              manifests={"centro": {}, "retiro": {}})
    protocol = tmp_path / "protocol"
    def file_sha(path):
        return sha256(str(path).encode()).hexdigest()

    monkeypatch.setattr(run_factorial_runtime, "checksum", file_sha)
    env = run_factorial_runtime.native_environment(config, tmp_path, profile)
    info = run_factorial_runtime.runtime_identity(config, env, profile, protocol, {"sha256": "b" * 64}, tmp_path)
    runner = "scripts/run_visual_fixture_v4.py"
    assert env["ATLAS_INTERACTIVE_REFINEMENT_SOURCE"] == str(source)
    assert info["source_sha256"][runner] == file_sha(run_factorial_runtime.ROOT / runner)
    assert info["refinement_source_sha256"][runner] == file_sha(source / runner)
    assert info["source_sha256"][runner] != info["refinement_source_sha256"][runner]
    for path in ("backend/atlas_api/dialogue_interactive.py", "backend/atlas_api/dialogue_workers.py",
                 "backend/atlas_api/dialogue_checkpoint.py", "backend/atlas_api/dialogue_interactive_routes.py",
                 "src/tfg_phase0/interactive_photo_cache.py", "src/tfg_phase0/camera_candidate_spatial.py",
                 "src/tfg_phase0/dialogue_text_blocks.py", "src/tfg_phase0/f53_budgeted_contract.py",
                 "src/tfg_phase0/f53_closure_evidence.py", "src/tfg_phase0/f53_self_contained.py",
                 "src/tfg_phase0/f53_literal_grounding.py", "src/tfg_phase0/f53_unconfirmed_admission.py",
                 "src/tfg_phase0/dialogue_osm_extraction.py", "src/tfg_phase0/f5_geographic_extraction.py",
                 "src/tfg_phase0/hybrid_osm_extraction.py", "src/tfg_phase0/literal_observer_location.py",
                 "src/tfg_phase0/expansion_f3.py",
                 "scripts/run_qwen3_gb10_load_worker.py", "scripts/dq56_host_close.py"):
        assert info["source_sha256"][path] == file_sha(run_factorial_runtime.ROOT / path)

    with pytest.raises(ValueError, match="cierre explícito VLM"):
        run_factorial_runtime.native_environment({**config, "vlm_explicit_cuda_close": True}, tmp_path, profile)
    runtime = tmp_path / "vlm-runtime.json"
    runtime.touch()
    closed = {**config, "vlm_explicit_cuda_close": True,
              "vlm_runtime": {"path": str(runtime), "sha256": file_sha(runtime)}}
    env = run_factorial_runtime.native_environment(closed, tmp_path, profile)
    info = run_factorial_runtime.runtime_identity(closed, env, profile, protocol, {"sha256": "b" * 64}, tmp_path)
    assert info["runtime_environment"]["ATLAS_INTERACTIVE_VLM_EXPLICIT_CUDA_CLOSE"] == "true"
    helper = "scripts/pgx_cuda_context_close.py"
    assert info["source_sha256"][helper] == file_sha(run_factorial_runtime.ROOT / helper)


def test_factorial_prepare_uses_the_campaign_writer_lock(tmp_path, monkeypatch):
    from scripts import run_factorial_runtime as runtime
    from src.tfg_phase0.append_jsonl_checkpoint import CheckpointError, checkpoint_writer_lock

    manifest = {"sha256": "a" * 64}
    monkeypatch.setattr(runtime, "ExpansionProfile", lambda *_: SimpleNamespace(ids=["candidate"]))
    monkeypatch.setattr(runtime, "read", lambda _: {})
    monkeypatch.setattr(runtime, "private_read", lambda _: {"budget_mode": "included_only", "projection_sha256": "c"*64})
    monkeypatch.setattr(runtime, "validate_public", lambda *_, **__: None)
    monkeypatch.setattr(runtime, "native_environment", lambda *_: {})
    monkeypatch.setattr(runtime, "runtime_identity", lambda *_: {})
    monkeypatch.setattr(runtime, "plan_campaign", lambda *_, **__: (manifest, {}))
    monkeypatch.setattr(runtime.sys, "argv", [
        "run_factorial_runtime.py", str(tmp_path), "--profile", "profile.json",
        "--profile-sha256", "b" * 64, "prepare", "--cohort", "cohort.json",
        "--runtime-config", "runtime.json", "--protocol", "protocol.json",
        "--observer-manifest", "observer.json",
    ])

    if (runtime.ROOT / "config/dialogue-exterior-development.json").is_file():
        with pytest.raises(SystemExit) as denied:
            runtime.main()
        assert denied.value.code == 2 and not (tmp_path / "manifest.json").exists()
        with checkpoint_writer_lock(tmp_path / "campaign"), pytest.raises(CheckpointError, match="escritor activo"):
            runtime.write_development_manifest(tmp_path, manifest)
        assert not (tmp_path / "manifest.json").exists()
        runtime.write_development_manifest(tmp_path, manifest)
        assert json.loads((tmp_path / "manifest.json").read_bytes()) == manifest
        before = (tmp_path / "manifest.json").stat()
        runtime.write_development_manifest(tmp_path, manifest)
        assert before.st_ino == (tmp_path / "manifest.json").stat().st_ino
        with pytest.raises(ValueError, match="otro plan"):
            runtime.write_development_manifest(tmp_path, {"sha256":"b"*64})
        assert json.loads((tmp_path / "manifest.json").read_bytes()) == manifest
        occupied = tmp_path / "other"
        occupied.mkdir(mode=0o700)
        note = occupied / "previous"
        note.write_text("histórico")
        with pytest.raises(ValueError, match="no está libre"):
            runtime.write_development_manifest(occupied, manifest)
        for indirect in ("manifest.json", "campaign.lock"):
            folder = tmp_path / ("case-" + indirect)
            folder.mkdir(mode=0o700)
            (folder / indirect).symlink_to(note)
            with pytest.raises(ValueError, match="indirecta"):
                runtime.write_development_manifest(folder, manifest)
            assert note.read_text() == "histórico"
        return
    with checkpoint_writer_lock(tmp_path / "campaign"), pytest.raises(CheckpointError, match="escritor activo"):
        runtime.main()
    assert not (tmp_path / "manifest.json").exists()
    runtime.main()
    assert json.loads((tmp_path / "manifest.json").read_bytes()) == manifest


def test_factorial_keeps_verified_exact_fallback_after_optional_technical_failure(tmp_path, contracts):
    from backend.atlas_api.dialogue_workers import Terminal
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter
    from src.tfg_phase0.dialogue_continuity import PARTIAL_POLICY

    store, profile = ordinary_store(tmp_path)
    osm = store.workers.ports["osm"]

    def extraction_fallback(operation, payload, cancelled):
        fixture = osm(operation, payload, cancelled)
        fallback = {**fixture.result, "candidate_order": payload["handoff"]["refinement_result"]["reserve_top_n"],
                    "fallback": "extraction_worker_failed"}
        return Terminal(**operation, status="SUCCEEDED", released=True, result=fallback, telemetry=fixture.telemetry)

    store.workers.ports["osm"] = extraction_fallback
    adapter = FactorialSessionAdapter(store, profile, campaign_sha="verified-fallback", responses=tmp_path,
                                      interval=.005, continuity_policy=PARTIAL_POLICY)
    try:
        result = adapter.execute(job(False, True, True), DESCRIPTION)
        assert result["final_order"] == result["reserve_order"]
        assert result["runtime"]["outcome_class"] == "complete_with_fallback"
        assert result["runtime"]["stage_conditions"]["osm"] == "technical_failure"
        assert result["runtime"]["refinement_technical_fallbacks"] == {"osm": "extraction_worker_failed"}
    finally:
        store.close()


@pytest.mark.parametrize("reason", ["OBSERVER_TRANSPORT_ERROR", "OBSERVER_BUDGET_EXHAUSTED",
                                    "OBSERVER_BUDGET_UNVERIFIED", "OBSERVER_NOT_READY"])
def test_resume_observer_keeps_new_limit_and_reports_transient_wait(tmp_path, reason):
    from datetime import datetime, timedelta, timezone
    from scripts.run_factorial_runtime import resume_observer_window
    from src.tfg_phase0.factorial_observer import ObserverFailure, private_read
    from backend.atlas_api.factorial_adapter import ExecutionWindow
    t = datetime.now(timezone.utc)
    clock = [t]
    window = ExecutionWindow(t + timedelta(hours=1), 120, clock=lambda: clock[0])
    attempts, limits, approvals = [], [], []

    def preflight():
        attempts.append(True)
        if len(attempts) == 1:
            raise ObserverFailure(reason)

    def run(limit):
        limits.append(limit)
        if len(limits) == 1:
            return dict(new=1, pending={"status": reason})
        return dict(new=0, finished=1)

    result = resume_observer_window(tmp_path, {"sha256": "7"*64}, window, preflight=preflight,
                                    authorize=lambda: approvals.append(True), run=run, maximum_new=1,
                                    wait=lambda seconds: clock.append(clock.pop() + timedelta(seconds=seconds)))
    assert result == {"new": 1, "finished": 1}
    assert limits == [1, 0] and len(approvals) == 5
    events = [private_read(p) for p in (tmp_path / "observer-waits").glob("*.json")]
    assert len(events) == 4 and sum(e["status"] == reason for e in events) == 2


def test_observer_reconnect_never_outlives_window_or_retries_untrusted_peer(tmp_path):
    from datetime import datetime, timedelta, timezone
    from scripts.run_factorial_runtime import resume_observer_window
    from src.tfg_phase0.factorial_observer import ObserverFailure
    from backend.atlas_api.factorial_adapter import ExecutionWindow
    t = datetime.now(timezone.utc)
    clock = [t]
    window = ExecutionWindow(t + timedelta(seconds=121), 120, clock=lambda: clock[0])

    def fail():
        raise ObserverFailure(code)

    def run():
        return resume_observer_window(tmp_path, {"sha256": "7"*64}, window, preflight=fail, authorize=lambda: None,
                                      run=lambda _: pytest.fail("Sin permiso para ejecutar"), maximum_new=None,
                                      wait=lambda s: clock.append(clock.pop() + timedelta(seconds=s)))

    for code in ("OBSERVER_PEER_MISMATCH", "OBSERVER_PROTOCOL_DIVERGENCE", "OBSERVER_INTERRUPTED_NO_RETRY"):
        with pytest.raises(ObserverFailure, match=code):
            run()
    code = "OBSERVER_BUDGET_EXHAUSTED"
    assert run()["window_closed"] and clock[0] == window.drain_at


def test_controller_restart_after_abrupt_exit_keeps_the_row_limit(tmp_path, capsys):
    from datetime import datetime, timedelta, timezone
    import os
    import signal
    import subprocess
    import sys

    from scripts import run_factorial_runtime as runtime
    from backend.atlas_api.factorial_adapter import ExecutionWindow
    t = datetime.now(timezone.utc)
    window = ExecutionWindow(t + timedelta(hours=1), 120)
    manifest = {"contract": runtime.DEVELOPMENT_BLOCK, "sha256": "a"*64, "jobs": [{}] * 8,
                "runtime": {"protocol_sha256": "b"*64, "observer_sha256": "d"*64}}
    approval = dict(runner_restart_limit=1, approved=True, maximum_rows=8, automatic_retries=0,
                    contract="atlas-factorial-development-authorization/v1", scope="development_factorial_block",
                    manifest_sha256="a"*64, protocol_sha256="b"*64, observer_sha256="d"*64,
                    observer_transport_retries_authorized=True, development_runtime_authorized=True,
                    vlm_worker="separate", authority="prueba", expires_at=window.stop_at.isoformat())
    args = SimpleNamespace(verified_approval=approval, verified_config={"vlm_worker": "separate"},
                           directory=tmp_path, maximum_new=1, approval=tmp_path / "approval.json")
    args.approval.write_text(json.dumps(approval))
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    folder = tmp_path / "runs/000"
    folder.mkdir(parents=True)
    limits = []

    def invoke(remaining):
        limits.append(remaining)
        script = ("from pathlib import Path; import os, signal; Path('start.json').touch(exist_ok=False); "
                  "os.kill(os.getpid(), signal.SIGKILL)") if remaining else (
                  "from pathlib import Path; assert Path('start.json').exists(); Path('recovered').touch()")
        return subprocess.run([sys.executable, "-IB", "-c", script], cwd=folder).returncode

    runtime.supervise_window(args, manifest, window, invoke, wait=lambda _: None, kills=lambda: 0)
    assert limits == [1, 0] and (folder / "recovered").exists()
    record, = (tmp_path / "controller").glob("*/restart-*.json")
    assert runtime.private_read(record)["exit"] == -signal.SIGKILL
    def pause(remaining):
        assert remaining == 0
        pending = dict(status="OBSERVER_BUDGET_EXHAUSTED", session_id="privado", location_id="privado")
        return runtime.report_run(dict(new=0, pending=pending, window_closed=True), 8)

    assert runtime.supervise_window(args, manifest, window, pause, kills=lambda: 0) == 3
    assert json.loads(capsys.readouterr().out) == dict(
        status="paused", reason="OBSERVER_BUDGET_EXHAUSTED", window_closed=True, finished=None, planned=8, new=0)
    assert list((tmp_path / "controller").glob("*/restart-*.json")) == [record]
    with pytest.raises(RuntimeError, match="sin reinicio"):
        runtime.supervise_window(args, manifest, window, lambda _: os.EX_TEMPFAIL, kills=lambda: 0)

    approval["runner_restart_limit"] = 2
    args.approval.write_text(json.dumps(approval))
    for code, events in ((-signal.SIGKILL, [0, 1]), (1, [0]), (-signal.SIGTERM, [0])):
        counters = iter(events)
        with pytest.raises(RuntimeError, match="sin reinicio"):
            runtime.supervise_window(args, manifest, window, lambda _: code, kills=lambda: next(counters))
    with pytest.raises(ValueError, match="sustituido"):
        runtime.supervise_window(args, manifest, window, lambda _: os.EX_TEMPFAIL,
                                wait=lambda _: args.approval.write_text("{}"), kills=lambda: 0)
    approval.pop("runner_restart_limit")
    with pytest.raises(ValueError, match="delegación"):
        runtime.supervise_window(args, manifest, window, lambda _: 0)


def test_pgx_inherited_answer_requires_the_released_session_and_intact_receipt(tmp_path):
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter
    from src.tfg_phase0.pgx_observer_session import SessionObserverClient
    from src.tfg_phase0.factorial_observer import UNKNOWN, digest
    from tests.test_factorial_observer_receipts import exchange

    envelope, manifest, receipt = exchange()
    origin = envelope["session_id"]
    base = dict(id=origin, description=envelope["request"]["description"],
                turns=[{**envelope["request"]["question"], "answer": UNKNOWN}])
    inherited = dict(base, id="other")
    store = SimpleNamespace(load=lambda name: base if name == origin else None)
    client = SessionObserverClient(tmp_path/"unused", manifest)
    binding = SimpleNamespace(released_envelope=lambda state, req: envelope if state == base else None)
    adapter = FactorialSessionAdapter(store, None, campaign_sha="a"*64, observer=client, answer_receipts=tmp_path,
                                      observer_binding=binding)
    for state in (base, inherited):
        adapter._verify_protected_answer(state, receipt, origin, receipt["variant"], UNKNOWN)
    for delta in (dict(variant="D1-O1-V1"), dict(pgx_envelope_sha256="b"*64),
                  dict(result=dict(receipt["result"], operation_sha256="a"*64))):
        wrong = {**receipt, **delta}
        wrong["sha256"] = digest({k:v for k,v in wrong.items() if k != "sha256"})
        with pytest.raises(ValueError):
            adapter._verify_protected_answer(inherited, wrong, origin, receipt["variant"], UNKNOWN)
    with pytest.raises(ValueError):
        adapter._verify_protected_answer(dict(inherited, turns=[]), receipt, origin, receipt["variant"], UNKNOWN)


@pytest.mark.parametrize("status", ["awaiting_authorization", "awaiting_question_review", "awaiting_answer"])
def test_veto_del_emisor_por_sesion_sin_nuevo_despacho(tmp_path, contracts, status):
    from threading import Lock
    from backend.atlas_api.dialogue_pgx import PGXWorkerPort
    from backend.atlas_api.factorial_adapter import FactorialSessionAdapter, check_issuer_veto, session_id_for
    from scripts.pgx_publish_reserved_operation import publish_veto
    from src.tfg_phase0.factorial_execution import CampaignUnsuccessful
    from src.tfg_phase0.pgx_supervisor_dispatch import Denied, digest

    rows = [job(*flags) for flags in product((False, True), repeat=3)]
    docs = {session_id_for("block", row): dict(session_id=session_id_for("block", row),
            stage_order=[{"id": "qwen-e0"}]) for row in rows}
    grants = {s: dict(approved=True, manifest_sha256=digest(doc), session_id=s) for s, doc in docs.items()}
    pins = {s: digest(value) for s, value in grants.items()}
    bindings = tmp_path / "bindings"
    bindings.mkdir(mode=0o750)
    port = PGXWorkerPort(None, bindings, tmp_path / "submissions", publisher_uid=os.geteuid()+1,
                         authority_sha256=digest(pins), session_authorities=pins, project=None)
    port.publisher_uid = os.geteuid()  # La prueba de archivos no necesita dos cuentas del sistema.
    sid, other = list(docs)[-2:]
    store = SimpleNamespace(workers=SimpleNamespace(ports={"question": port}), lock=Lock(),
                            load=lambda s: {"status": status})
    adapter = FactorialSessionAdapter(store, None, campaign_sha="block", responses=tmp_path, wait_for_permissions=True,
                window=SimpleNamespace(admits_stage=lambda: True), wait=lambda _: pytest.fail("espera tras el veto"))
    adapter._check_session = lambda *args: None
    publish_veto(bindings, docs[other], grants[other], "qwen-e0", by_session=True)
    check_issuer_veto(port, sid, store)
    publish_veto(bindings, docs[sid], grants[sid], "qwen-e0", by_session=True)
    for row in rows[-2:]:
        with pytest.raises(CampaignUnsuccessful, match="PGX_TERMINAL_VETO") as result:
            adapter.resume(row, DESCRIPTION)
        assert result.value.diagnostic == {"session_id": session_id_for("block", row), "slot": "qwen-e0"}
    path = bindings / f"{sid}.terminal-veto.json"
    marker = json.loads(path.read_bytes())
    del marker["sha256"]
    marker["permission_sha256"] = pins[other]
    path.write_text(json.dumps({**marker, "sha256": digest(marker)}))
    with pytest.raises(Denied, match="AUTHORITY_DIVERGENT"):
        adapter.resume(rows[-2], DESCRIPTION)
