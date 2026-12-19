from importlib import import_module
from collections import Counter

import pytest

from src.tfg_phase0.factorial_execution import evaluate_campaign, export_operations, read, run_campaign

examples = import_module("fases.05_experimentos.Evaluacion_factorial.run_factorial_fixture")


def test_factorial_fixture_resumes_and_scores_all_rows(tmp_path):
    cohort, catalog = examples.fixture()
    execute = examples.fixture_adapter(catalog)
    attempts = Counter()

    def exercise(job, text):
        key = job["location_id"], job["variant"]
        attempts[key] += 1
        if job["location_id"] == failed and job["variant"] == "D0-O0-V0":
            raise OSError("Fallo simulado")
        return execute(job, text)

    failed = cohort[0]["location_id"]
    options = dict(cohort=cohort, catalog=catalog, runtime={"fixture": "test/v1"}, execute=exercise)
    assert run_campaign(tmp_path, **options, maximum_new=9) == {"finished": 9, "new": 9, "planned": 400}
    assert not (tmp_path / "operations.json").exists()
    with pytest.raises(FileNotFoundError):
        evaluate_campaign(tmp_path, catalog=catalog, load_references=lambda: pytest.fail("GT leído antes del cierre"))
    with pytest.raises(FileNotFoundError):
        export_operations(tmp_path, catalog=catalog)
    assert not (tmp_path / "completion.json").exists()

    assert run_campaign(tmp_path, **options) == {"finished": 400, "new": 391, "planned": 400}
    assert len(attempts) == 400 and set(attempts.values()) == {1}
    exported = read(tmp_path / "operations.json")
    assert exported["completion_sha256"] == read(tmp_path / "completion.json")["sha256"]
    assert exported["continuity"]["final_top10"] == {"hits": 399, "n": 400, "rate": .9975}
    assert exported["continuity"]["three_dialogue_rounds"]["n"] == 200
    assert [row["failure_cause"] for row in exported["rows"] if row["status"] == "failed"] == ["OSError"]
    (tmp_path / "operations.json").unlink()
    assert export_operations(tmp_path, catalog=catalog) == exported
    assert read(tmp_path / "operations.json") == exported

    def references_with_boundary():
        references, centers = examples.fixture_references(cohort, catalog)
        boundary = references[cohort[-1]["location_id"]]
        boundary.update(assignment_status="boundary", candidate_id=None)
        return references, centers

    report = evaluate_campaign(tmp_path, catalog=catalog, load_references=references_with_boundary)
    assert len(report["rows"]) == 400
    assert len(report["summary"]) == 8
    failed_row, = [row for row in report["rows"] if row["status"] == "failed"]
    assert failed_row["recall"] == {"1": False, "5": False, "10": False}
    assert failed_row["minimum_error_m"]["10"] is None
    assert report["summary"]["D0-O0-V0"]["georecall"]["10"]["50"]["n"] == 50
    effects = report["factorial_effects"]
    assert effects["n_locations"] == 50
    assert effects["unit"] == "proportion_difference"
    # La fixture obtiene un acierto Top-1 en todos los brazos salvo el
    # fallo inyectado. La referencia de borde afecta solo a Recall exacto.
    lost_hit_signs = {
        "dialogue": 1,
        "osm": 1,
        "vlm": 1,
        "dialogue*osm": -1,
        "dialogue*vlm": -1,
        "osm*vlm": -1,
        "dialogue*osm*vlm": 1,
    }
    assert effects["recall"]["1"] == {
        label: {"effect": sign / (4 * 49), "n": 49}
        for label, sign in lost_hit_signs.items()
    }
    assert effects["georecall"]["1"]["25"] == {
        label: {"effect": sign / (4 * 50), "n": 50}
        for label, sign in lost_hit_signs.items()
    }

    failed_index = report["rows"].index(failed_row)
    terminal = tmp_path / "runs" / f"{failed_index:03d}" / "terminal.json"
    terminal.write_bytes(terminal.read_bytes().replace(b"Fallo simulado", b"Fallo alterado"))
    with pytest.raises(ValueError, match="Sello"):
        export_operations(tmp_path, catalog=catalog)
    with pytest.raises(ValueError, match="Sello"):
        evaluate_campaign(tmp_path, catalog=catalog, load_references=lambda: pytest.fail("GT leído con datos alterados"))


@pytest.mark.parametrize("campaign, attempts", [(False, 2), (True, 3)])
def test_factorial_scores_partial_top10_and_keeps_failures_in_denominators(tmp_path, monkeypatch, campaign, attempts):
    from src.tfg_phase0 import pgx_purpose
    monkeypatch.setattr(pgx_purpose, "CAMPAIGN", campaign)
    from src.tfg_phase0.dialogue_continuity import PARTIAL_OUTCOME, PARTIAL_POLICY, PARTIAL_STOP
    from src.tfg_phase0.factorial_execution import CampaignUnsuccessful, outcome_class
    from src.tfg_phase0.dq_recovery_policy import TECHNICAL_END

    cohort, catalog = examples.fixture()
    sample = cohort[0]["location_id"]
    fixture_execute = examples.fixture_adapter(catalog)

    def execute(job, description):
        result = fixture_execute(job, description)
        dialogue = job["modules"]["dialogue"]
        if job["location_id"] == sample and job["variant"] == "D1-O1-V1":
            raise CampaignUnsuccessful("failed", "RELEASE_UNVERIFIED", {"completed_rounds": 0})
        completed_rounds = 3 if dialogue else 0
        outcome = "valid_without_refinement" if result["final_order"] == result["reserve_order"] else "succeeded"
        runtime = {"elapsed_seconds": 1., "recovery_used": []}
        if job["location_id"] == sample and job["variant"] == "D1-O0-V0":
            completed_rounds, outcome = 1, PARTIAL_OUTCOME
            result["stages"][2]["status"] = "partial"
            runtime["stage_top10"] = {"E0": catalog[:10], "E1": result["reserve_order"][:10]}
            runtime.update(stop_code=PARTIAL_STOP, last_ct2l_round=completed_rounds, dialogue_continuation={
                "policy": PARTIAL_POLICY, "cause": TECHNICAL_END, "completed_rounds": completed_rounds,
                "exhausted_round": 2, "attempts": [{"attempt": n + 1} for n in range(attempts)],
            })
        runtime.update(outcome=outcome, completed_rounds=completed_rounds,
                       outcome_class=outcome_class(outcome, result["stages"], runtime))
        return {**result, "runtime": runtime}

    runtime = {"fixture": "continuity", "dialogue_continuation_policy": PARTIAL_POLICY}
    assert run_campaign(tmp_path, cohort=cohort, catalog=catalog, runtime=runtime, execute=execute)["finished"] == 400
    report = evaluate_campaign(tmp_path, catalog=catalog, load_references=lambda: examples.fixture_references(cohort, catalog))
    dialogue = report["continuity"]["dialogue_enabled"]
    assert dialogue["final_top10"] == {"hits": 199, "n": 200, "rate": .995}
    assert dialogue["three_dialogue_rounds"]["hits"] == 198
    assert dialogue["partial_dialogue_with_top10"]["hits"] == dialogue["failed_without_result"]["hits"] == 1
    assert report["continuity"]["all"]["final_top10"]["n"] == 400
    assert report["continuity"]["dialogue_disabled"]["final_top10"]["hits"] == 200
    partial, = [row for row in report["rows"] if row["status"] == PARTIAL_OUTCOME]
    failed, = [row for row in report["rows"] if row["status"] == "failed"]
    assert "stage_scores" not in failed
    assert set(partial["stage_scores"]) == {"E0", "E1"}
    assert partial["stage_scores"]["E1"]["georecall"] == partial["georecall"]
    exported = read(tmp_path / "operations.json")
    trace, = [row["runtime"] for row in exported["rows"] if row["status"] == PARTIAL_OUTCOME]
    assert trace["stage_top10"] == {"E0": catalog[:10], "E1": catalog[1:11]}
    assert "stage_scores" not in trace
    assert partial["final_top10_available"] and partial["georecall"]["10"]["500"]
    assert partial["failure_cause"] == TECHNICAL_END and partial["completed_rounds"] == 1
    assert failed["failure_cause"] == "RELEASE_UNVERIFIED" and failed["georecall"]["10"]["50"] is False
    assert report["summary"]["D1-O1-V1"]["georecall"]["10"]["50"]["n"] == 50


def test_development_block_keeps_official_reference_loader_closed(tmp_path, capsys):
    import json
    from scripts.run_factorial_runtime import recover_completed, report_run
    from src.tfg_phase0.factorial_execution import DEVELOPMENT_BLOCK, plan_campaign

    cohort, catalog = examples.fixture()
    case = [{**cohort[0], "location_id": "H31"}]
    runtime = {"fixture": "eight-arms"}
    options = dict(catalog=catalog, runtime=runtime, execute=examples.fixture_adapter(catalog), development=True)
    assert run_campaign(tmp_path, cohort=case, **options) == {"finished": 8, "new": 8, "planned": 8}
    manifest = read(tmp_path / "manifest.json")
    assert manifest["contract"] == DEVELOPMENT_BLOCK
    report = read(tmp_path / "operations.json")
    assert report["campaign_contract"] == DEVELOPMENT_BLOCK
    assert [row["terminal_sha256"] for row in report["rows"]] == read(tmp_path / "completion.json")["terminal_sha256"]
    assert report["continuity"]["final_top10"] == {"hits": 8, "n": 8, "rate": 1.0}
    assert report["continuity"]["three_dialogue_rounds"]["n"] == 4
    assert sum(row["top1_changed"] for row in report["rows"]) == 4
    assert not any(row["top10_membership_changed"] for row in report["rows"])
    (tmp_path / "operations.json").unlink()
    (tmp_path / "completion.json").unlink()
    with pytest.raises(ValueError, match="plan autorizado"):
        recover_completed(tmp_path, dict(manifest, sha256="0"*64), catalog)
    assert not (tmp_path / "completion.json").exists()
    result = recover_completed(tmp_path, manifest, catalog)
    assert report_run(result, 8) == 0
    assert json.loads(capsys.readouterr().out) == dict(status="completed", finished=8, planned=8, new=0,
                                                       operations_sha256=report["sha256"])
    assert read(tmp_path / "operations.json") == report
    assert run_campaign(tmp_path, cohort=case, **options)["new"] == 0
    with pytest.raises(ValueError, match="Campaña, protocolo o catálogo"):
        evaluate_campaign(tmp_path, catalog=catalog, load_references=lambda: pytest.fail("Referencias abiertas"))
    with pytest.raises(ValueError, match="escena admitida"):
        plan_campaign([{**case[0], "location_id": "H38"}], catalog, runtime, development=True)
    with pytest.raises(ValueError, match="50 identificadores"):
        plan_campaign(case, catalog, runtime)


def test_interruption_is_terminal_and_never_reexecuted(tmp_path):
    cohort, catalog = examples.fixture()

    def abort(*args):
        raise KeyboardInterrupt

    options = dict(cohort=cohort, catalog=catalog, runtime={"fixture": "test/v1"})
    with pytest.raises(KeyboardInterrupt):
        run_campaign(tmp_path, **options, execute=abort)
    assert run_campaign(tmp_path, **options, execute=lambda *_: pytest.fail("Reintento"),
                        maximum_new=0)["finished"] == 1
    terminal = read(tmp_path / "runs/000/terminal.json")
    assert terminal["error"]["type"] == "Interrupted"
    assert terminal["elapsed_seconds"] is None


def test_factorial_fallback_is_only_valid_for_refinement(tmp_path):
    cohort, catalog = examples.fixture()
    execute = examples.fixture_adapter(catalog)

    def dialogue_fallback(job, text):
        result = execute(job, text)
        for stage in result["stages"]:
            if stage["name"] == "dialogue":
                stage["status"] = "fallback"
        return result

    result = run_campaign(tmp_path, cohort=cohort, catalog=catalog, runtime={"fixture": "test/v1"},
                          execute=dialogue_fallback, maximum_new=8)
    assert result == {"finished": 8, "new": 8, "planned": 400}
    jobs = read(tmp_path / "manifest.json")["jobs"]
    for index, job in enumerate(jobs[:8]):
        terminal = read(tmp_path / "runs" / f"{index:03d}" / "terminal.json")
        if job["modules"]["dialogue"]:
            assert terminal["status"] == "failed"
            assert terminal["result"] is None
            assert terminal["error"]["type"] == "ValueError"
        else:
            assert terminal["status"] == "succeeded"


def test_manifest_binds_description_and_rejects_reference_in_adapter(tmp_path):
    cohort, catalog = examples.fixture()
    execute = examples.fixture_adapter(catalog)

    def with_reference(job, text):
        return {**execute(job, text), "ground_truth_latitude": 40.0}

    options = dict(catalog=catalog, runtime={"fixture": "test/v1"}, execute=with_reference, maximum_new=1)
    run_campaign(tmp_path, cohort=cohort, **options)
    assert read(tmp_path / "runs/000/terminal.json")["status"] == "failed"
    changed = [{**cohort[0], "description": "Otra fixture"}, *cohort[1:]]
    with pytest.raises(ValueError, match="output existente diferente"):
        run_campaign(tmp_path, cohort=changed, **options)


@pytest.mark.parametrize("reason", [
    "PGX_TERMINAL_VETO", "PGX_SUBMISSION_OUTCOME_UNKNOWN", "STOPPED_MEMORY", "RELEASE_UNVERIFIED", "unexpected",
])
def test_protected_dispatch_stops_before_next_variant(tmp_path, capsys, reason):
    import json
    from scripts.run_factorial_runtime import PAUSED_EXIT, report_run
    from src.tfg_phase0.factorial_execution import CampaignUnsuccessful

    cohort, catalog = examples.fixture()
    case = [{**cohort[0], "location_id": "H31"}]
    options = dict(cohort=case, catalog=catalog, runtime={"pgx_runtime_config_sha256": "a" * 64}, development=True)
    opened = []

    def interrupted(job, text):
        opened.append(job["variant"])
        if reason == "unexpected":
            raise ValueError("detalle reservado")
        raise CampaignUnsuccessful("failed", reason, {"session_id": "privada", "completed_rounds": 0})

    first = run_campaign(tmp_path, **options, execute=interrupted)
    assert len(opened) == 1 and not (tmp_path / "runs/001/start.json").exists()
    assert report_run(first, 8) == PAUSED_EXIT
    assert json.loads(capsys.readouterr().out) == dict(status="paused", reason="pgx_dispatch_stopped",
                                                       planned=8, finished=1, new=1, window_closed=False)
    terminal = read(tmp_path / "runs/000/terminal.json")
    assert terminal["status"] == "failed"
    assert terminal["error"]["message"] == ("detalle reservado" if reason == "unexpected" else reason)
    run = examples.fixture_adapter(catalog)

    def advance(job, text):
        assert job["variant"] not in opened
        opened.append(job["variant"])
        return run(job, text)

    assert run_campaign(tmp_path, **options, execute=advance, maximum_new=1) == {"finished": 2, "planned": 8, "new": 1}
    assert len(opened) == 2 and read(tmp_path / "runs/000/terminal.json") == terminal


def test_exit_after_sealing_dispatch_stop_cannot_advance_by_restart(tmp_path, capsys):
    import json
    import os
    from datetime import datetime, timedelta, timezone
    from types import SimpleNamespace
    from backend.atlas_api.factorial_adapter import ExecutionWindow
    from scripts import run_factorial_runtime as runtime
    from src.tfg_phase0.factorial_execution import CampaignUnsuccessful, plan_campaign

    cohort, catalog = examples.fixture()
    window = ExecutionWindow(datetime.now(timezone.utc) + timedelta(hours=1), 120)
    identity = dict(protocol_sha256="b"*64, observer_sha256="d"*64, pgx_runtime_config_sha256="a"*64)
    inputs = dict(cohort=[{**cohort[0], "location_id": "H31"}], catalog=catalog, runtime=identity, development=True)
    manifest, _ = plan_campaign(**inputs)
    approval = dict(runner_restart_limit=1, approved=True, maximum_rows=8, automatic_retries=0,
                    contract="atlas-factorial-development-authorization/v1", scope="development_factorial_block",
                    manifest_sha256=manifest["sha256"], protocol_sha256="b"*64, observer_sha256="d"*64,
                    observer_transport_retries_authorized=True, development_runtime_authorized=True,
                    vlm_worker="separate", authority="prueba", expires_at=window.stop_at.isoformat())
    args = SimpleNamespace(verified_approval=approval, verified_config={"vlm_worker": "separate"},
                           directory=tmp_path, maximum_new=None, approval=tmp_path / "approval.json")
    args.approval.write_text(json.dumps(approval))
    runtime.finalize_json_atomic(output_path=tmp_path / "manifest.json", document=manifest)
    opened = []

    def interrupted(job, text):
        opened.append(job["variant"])
        raise CampaignUnsuccessful("failed", "PGX_TERMINAL_VETO", {})

    def invoke(remaining):
        run_campaign(tmp_path, **inputs, execute=interrupted, maximum_new=remaining)
        return os.EX_TEMPFAIL  # El proceso se pierde antes de poder comunicar la pausa.

    code = runtime.supervise_window(args, manifest, window, invoke, wait=lambda _: None, kills=lambda: 0)
    assert code == runtime.PAUSED_EXIT and len(opened) == 1
    assert json.loads(capsys.readouterr().out)["reason"] == "pgx_dispatch_stopped"
    assert not list((tmp_path / "controller").glob("*/restart-*.json"))


def test_runtime_pause_preserves_start_and_records_coverage_on_resume(tmp_path):
    from src.tfg_phase0.factorial_execution import CampaignPaused, CampaignUnsuccessful

    cohort, catalog = examples.fixture()
    options = dict(cohort=cohort, catalog=catalog, runtime={"fixture": "pending-runtime/v1"})

    def pending(job, text):
        raise CampaignPaused({"status": "awaiting_answer", "session_id": "runtime-session"})

    first = run_campaign(tmp_path, **options, execute=pending, maximum_new=1)
    assert first["pending"]["session_id"] == "runtime-session"
    assert first["new"] == 1 and first["finished"] == 0
    start = read(tmp_path / "runs/000/start.json")

    def resume(job, text):
        raise CampaignUnsuccessful("coverage_missing", "INCOMPLETE_PANEL", {
            "elapsed_seconds": 4.5, "session_id": "runtime-session", "last_ct2l_round": 0,
        })

    after = run_campaign(tmp_path, **options, execute=lambda *_: pytest.fail("Relanzamiento"),
                         resume=resume, maximum_new=0)
    assert after["finished"] == 1 and after["new"] == 0
    assert read(tmp_path / "runs/000/start.json") == start
    terminal = read(tmp_path / "runs/000/terminal.json")
    assert terminal["status"] == "coverage_missing" and terminal["elapsed_seconds"] == 4.5
    assert terminal["diagnostic"]["session_id"] == "runtime-session"


def test_factorial_export_recovers_legacy_partial_csv_and_preserves_a_conflict(tmp_path):
    from src.tfg_phase0.factorial_execution import export_report, sealed

    rate = {"hits": 1, "n": 2, "rate": 0.5}
    report = sealed({"summary": {"D0-O0-V0": {
        "recall": {"1": rate}, "georecall": {"1": {"25": rate}},
    }}})
    csv_path = tmp_path / "metrics.csv"
    json_path = tmp_path / "evaluation.json"
    export_report(tmp_path, report)
    expected = csv_path.read_bytes()
    stored = json_path.read_bytes()
    assert b"D0-O0-V0,GeoRecall,1,25,1,2,0.5" in expected

    export_report(tmp_path, report)
    assert csv_path.read_bytes() == expected

    csv_path.write_bytes(expected[:-4])
    export_report(tmp_path, report)
    assert csv_path.read_bytes() == expected
    assert json_path.read_bytes() == stored

    conflict = expected.replace(b"0.5", b"0.8")
    csv_path.write_bytes(conflict)
    with pytest.raises(ValueError, match="output existente diferente"):
        export_report(tmp_path, report)
    assert csv_path.read_bytes() == conflict
    assert json_path.read_bytes() == stored


def projected_campaign(monkeypatch):
    """Proyección artificial. Los documentos no son permisos ni credenciales."""
    from hashlib import sha256
    from scripts.run_factorial_runtime import VARIANT_LABELS
    from src.tfg_phase0 import factorial_observer
    from src.tfg_phase0.factorial_execution import plan_campaign, sealed

    cohort, _ = examples.fixture()
    for i, row in enumerate(cohort):
        count = {"short": 25, "medium": 55, "long": 100}[row["description_length"]]
        row["description"] = "vista " * (count - 1) + str(i)
    monkeypatch.setattr(factorial_observer.os, "geteuid", lambda: 1000)
    observer = sealed(dict(protocol=factorial_observer.PROTOCOL, partition="independent_evaluation",
                           runner_uid=1000, observer_uid=995, documents=50, max_calls=600,
                           document_bindings={r["location_id"]: sha256(r["description"].encode()).hexdigest()
                                              for r in cohort},
                           budget_mode="included_only", custody_only=False,
                           projection_sha256="b"*64, session_binding_sha256="c"*64))
    runtime = dict(observer_sha256=observer["sha256"], variant_labels=VARIANT_LABELS,
                   pgx_batch_config_sha256="d"*64, pgx_runtime_config_sha256="a"*64)
    manifest, _ = plan_campaign(cohort, [f"x{i}" for i in range(1671)], runtime)
    return cohort, observer, manifest


matrix = import_module("fases.05_experimentos.Evaluacion_factorial.prepare_factorial_matrix")


def test_offline_literal_and_manifest_check(monkeypatch):
    cohort, observer, manifest = projected_campaign(monkeypatch)
    result = matrix.check_cohort(cohort, observer=observer, manifest=manifest, positions=lambda _: 300)
    assert result == dict(descripciones=50, maximo_posiciones=300, filas_previstas=400, con_dialogo=200,
                          maximo_respuestas_independientes=600, manifiestos_cotejados=True,
                          acredita_referencias=False, autoriza_ejecucion=False)
    assert not matrix.check_cohort(cohort, positions=lambda _: 21)["manifiestos_cotejados"]
    with pytest.raises(ValueError):
        matrix.check_cohort(cohort, positions=lambda _: 301)


@pytest.mark.parametrize("error", ["gt", "words", "dupe", "labels", "order", "literal", "budget",
                                  "reuse", "uid", "observed", "paid"])
def test_offline_check_rejects_mismatch(monkeypatch, error):
    from src.tfg_phase0.factorial_execution import digest
    cohort, observer, manifest = projected_campaign(monkeypatch)
    if error == "gt":
        cohort[0]["latitude"] = 0
    elif error == "words":
        cohort[0]["description"] = "vista " * 46
    elif error == "dupe":
        cohort[0]["description"] = cohort[1]["description"]
    elif error == "labels":
        manifest["runtime"]["variant_labels"] = {}
    elif error == "order":
        manifest["jobs"].reverse()
    elif error == "literal":
        for job in manifest["jobs"][:8]:
            job["description_sha256"] = "c"*64
    elif error == "budget":
        observer["max_calls"] = 599
    elif error == "reuse":
        manifest["runtime"]["prefix_reuse"] = "released-factorial-prefix/v1"
    elif error == "uid":
        observer["observer_uid"] = observer["runner_uid"]
    elif error == "observed":
        observer["document_bindings"][cohort[0]["location_id"]] = "b"*64
    elif error == "paid":
        observer["budget_mode"] = "credits"
    observer["sha256"] = digest({k: v for k, v in observer.items() if k != "sha256"})
    manifest["runtime"]["observer_sha256"] = observer["sha256"]
    manifest["sha256"] = digest({k: v for k, v in manifest.items() if k != "sha256"})
    with pytest.raises(ValueError):
        matrix.check_cohort(cohort, observer=observer, manifest=manifest, positions=lambda _: 25)


def test_private_intake_reuses_matrix_and_checks_all_pairs(monkeypatch):
    from io import StringIO
    from types import SimpleNamespace
    from src.tfg_phase0.crs import epsg25830_to_wgs84
    from src.tfg_phase0.factorial_observer import digest

    intake = import_module("fases.05_experimentos.Evaluacion_factorial.preparar_expedientes")
    cohort, _, _ = projected_campaign(monkeypatch)
    docs, slots = {}, []
    for i, row in enumerate(cohort):
        key = row["location_id"]
        lat, lon = epsg25830_to_wgs84(400000 + i * 160, 4500000)
        docs[key] = dict(description=row["description"], observer_reference=dict(latitude=lat, longitude=lon,
                         accuracy_m=25), evidence=[dict(kind="photo", sha256=digest(i), path=str(i))])
        slots.append(dict(id_opaco=key, region=row["region"], banda=row["description_length"]))
    source = SimpleNamespace(production=True, documents=docs, config={"max_image_bytes": 100},
                             _asset=lambda path, sha, limit: path)
    codes = {str(i): int(digest(i)[:32], 16) for i in range(50)}
    policy = SimpleNamespace(hashes={digest(i) for i in range(50)}, fingerprints=set(codes.values()))
    monkeypatch.setattr(intake, "photo_fingerprints", lambda p: {format(codes[p], "032x")})
    regions = {name: (399900, 410000, 4499900, 4500100) for name in ("Centro", "Retiro")}

    def check(x=500000):
        ref = StringIO(",".join(intake.geo.CAMPOS) + f"\nEPSG:25830,{x},4500000,25\n")
        return intake.cotejar(slots, source, ref, policy, regions, posiciones=lambda _: 120)

    result, projected = check()
    assert projected == cohort and result["pares_internos"] == {"separados": 1225}
    assert result["cruce_reservado"]["separados"] == 50 and result["cruce_reservado"]["sin_datos"] == 0
    assert result["compatibilidad_geometrica"] and result["pares_visuales_a_revisar"] == 0
    assert not result["acredita_independencia"] and not result["autoriza_ejecucion"]
    assert not check(400000)[0]["compatibilidad_geometrica"]
    codes["1"] = codes["0"]
    assert check()[0]["pares_visuales_a_revisar"] == 1
    policy.fingerprints.remove(codes["0"])
    with pytest.raises(ValueError, match="perceptuales"):
        check()
    policy.fingerprints.add(codes["0"])
    first, second = list(docs.values())[:2]
    first["observer_reference"] = second["observer_reference"]
    assert not check()[0]["compatibilidad_geometrica"]
    first["evidence"] = second["evidence"]
    with pytest.raises(ValueError, match="fotografías"):
        check()


def test_intake_order_and_reviews_stay_in_custody(monkeypatch):
    import csv
    from io import StringIO
    from src.tfg_phase0.factorial_observer import digest

    intake = import_module("fases.05_experimentos.Evaluacion_factorial.preparar_expedientes")
    cohort, _ = examples.fixture()
    frame = dict(seed=20261129, minimum_distance_m=100, regions={
        zone: dict(spacing_preview=list(range(30)), planned_slots=[
            dict(planned_query_id=row["location_id"], description_length=row["description_length"])
            for row in cohort if row["region"] == zone]) for zone in ("centro", "retiro")})
    frame["sha256"] = digest(frame)
    monkeypatch.setattr(intake, "MARCO", frame["sha256"])
    rows = [dict(row, id_opaco=f"case-{i}", dificultad="media", orden_marco=str(i % 25 + 1),
                 acta_procedencia="a", acta_exterior_y_camara="b", acta_independencia="c",
                 revision_titular="sí", motivo_sustitucion="") for i, row in enumerate(intake.plazas(frame))]

    def read_rows(**changes):
        buf = StringIO()
        out = csv.DictWriter(buf, fieldnames=intake.CAMPOS)
        out.writeheader()
        out.writerows([dict(rows[0], **changes), *rows[1:]])
        buf.seek(0)
        return intake.hoja(frame, buf)

    assert read_rows() == rows
    assert len(read_rows(orden_marco="personal", motivo_sustitucion="elección previa del titular")) == 50
    with pytest.raises(ValueError):
        read_rows(orden_marco="personal")
    for changes in (dict(revision_titular=""), dict(banda="long"), dict(orden_marco=2),
                    dict(orden_marco=26), dict(acta_independencia="")):
        with pytest.raises(ValueError):
            read_rows(**changes)
    assert len(read_rows(orden_marco=26, motivo_sustitucion="sin acceso")) == 50
    with pytest.raises(ValueError):
        intake.plazas(dict(frame, seed=1))
