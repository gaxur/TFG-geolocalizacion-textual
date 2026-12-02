from collections import Counter

import pytest

from scripts.run_factorial_fixture import fixture, fixture_adapter, fixture_references
from src.tfg_phase0.factorial_execution import evaluate_campaign, read, run_campaign


def test_factorial_fixture_resumes_and_scores_all_rows(tmp_path):
    cohort, catalog = fixture()
    execute = fixture_adapter(catalog)
    attempts = Counter()

    def exercise(job, text):
        key = job["location_id"], job["variant"]
        attempts[key] += 1
        if job["location_id"] == failed and job["variant"] == "D0-O0-V0":
            raise OSError("Fallo simulado")
        return execute(job, text)

    failed = sorted(row["location_id"] for row in cohort)[0]
    options = dict(cohort=cohort, catalog=catalog, runtime={"fixture": "test/v1"}, execute=exercise)
    assert run_campaign(tmp_path, **options, maximum_new=9) == {"finished": 9, "new": 9, "planned": 400}
    with pytest.raises(FileNotFoundError):
        evaluate_campaign(tmp_path, catalog=catalog, load_references=lambda: pytest.fail("GT leído antes del cierre"))

    assert run_campaign(tmp_path, **options) == {"finished": 400, "new": 391, "planned": 400}
    assert len(attempts) == 400 and set(attempts.values()) == {1}
    assert run_campaign(tmp_path, **options)["new"] == 0
    report = evaluate_campaign(tmp_path, catalog=catalog, load_references=lambda: fixture_references(cohort, catalog))
    assert len(report["rows"]) == 400
    assert len(report["summary"]) == 8
    failed_row, = [row for row in report["rows"] if row["status"] == "failed"]
    assert failed_row["recall"] == {"1": False, "5": False, "10": False}
    assert failed_row["minimum_error_m"]["10"] is None
    assert report["summary"]["D0-O0-V0"]["georecall"]["10"]["50"]["n"] == 50

    terminal = tmp_path / "runs/000/terminal.json"
    terminal.write_bytes(terminal.read_bytes().replace(b"Fallo simulado", b"Fallo alterado"))
    with pytest.raises(ValueError, match="Sello"):
        evaluate_campaign(tmp_path, catalog=catalog, load_references=lambda: pytest.fail("GT leído con datos alterados"))


def test_interruption_is_terminal_and_never_reexecuted(tmp_path):
    cohort, catalog = fixture()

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


def test_manifest_binds_description_and_rejects_reference_in_adapter(tmp_path):
    cohort, catalog = fixture()
    execute = fixture_adapter(catalog)

    def with_reference(job, text):
        return {**execute(job, text), "ground_truth_latitude": 40.0}

    options = dict(catalog=catalog, runtime={"fixture": "test/v1"}, execute=with_reference, maximum_new=1)
    run_campaign(tmp_path, cohort=cohort, **options)
    assert read(tmp_path / "runs/000/terminal.json")["status"] == "failed"
    changed = [{**cohort[0], "description": "Otra fixture"}, *cohort[1:]]
    with pytest.raises(ValueError, match="output existente diferente"):
        run_campaign(tmp_path, cohort=changed, **options)


def test_runtime_pause_preserves_start_and_records_coverage_on_resume(tmp_path):
    from src.tfg_phase0.factorial_execution import CampaignPaused, CampaignUnsuccessful

    cohort, catalog = fixture()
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
