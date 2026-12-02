"""Comprobaciones focalizadas del puente de Fase 5, sin workers reales."""

from dataclasses import asdict
from functools import partial
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from src import tfg_phase0


@pytest.fixture
def contracts(monkeypatch):
    source = Path(__file__).resolve().parents[2] / "TFG-geolocalizacion-textual-maplibre-pgx/src/tfg_phase0"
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
    adapter._result = lambda state, modules: modules
    for dialogue, osm, vlm in product((False, True), repeat=3):
        row = job(dialogue, osm, vlm)
        with pytest.raises(CampaignUnsuccessful, match="INTERRUPTED_BEFORE_SESSION"):
            adapter.resume(row, DESCRIPTION)
        switches = dict(dialogue=dialogue, osm=osm, vlm=vlm)
        assert adapter.execute(row, DESCRIPTION) == switches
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
    from src.tfg_phase0.factorial_execution import CampaignPaused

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
        assert result["stages"][-1]["condition"] == "coverage_missing"
        assert result["runtime"]["outcome"] == "succeeded"
        assert len(result["ct2l_e0"]) == len(result["ct2l_terminal"]) == len(profile.ids)
        assert result["final_order"][0] == result["reserve_order"][1]
        assert len(store.load(sid)["workers"]) == 16
        assert len(list(store.root.glob("*.json"))) == 1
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
    assert environment["ATLAS_INTERACTIVE_VLM_PROFILE"] == "gb10_ats_joint"
    assert environment["ATLAS_INTERACTIVE_VLM_GATE_AND_CLAIMS"] == "true"
    assert environment["ATLAS_INTERACTIVE_VLM_MAX_VIEWS"] == "4"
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
