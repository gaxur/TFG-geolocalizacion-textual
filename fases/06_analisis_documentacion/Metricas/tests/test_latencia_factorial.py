"""Una única escena simulada de desarrollo, sin observador, modelos ni referencias."""
from importlib import import_module
import json

import pytest

from scripts.run_factorial_fixture import fixture_adapter
from src.tfg_phase0 import factorial_execution as fx

latency = import_module("fases.06_analisis_documentacion.latencia_factorial")


def block(path, *, shared=False, failed=False):
    catalog = [f"cell-{i}" for i in range(60)]
    case = dict(location_id="H31", region="centro", description_length="short",
                description="Fixture de software para tiempos.")
    runtime = {"fixture": "timings", **({"prefix_reuse": fx.PREFIX_REUSE} if shared else {})}
    manifest, _ = fx.plan_campaign([case], catalog, runtime, development=True)

    def simulate(job, text):
        active = job["modules"]
        if failed and job["variant"] == "D1-O1-V1":
            raise fx.CampaignUnsuccessful("failed", "SIMULATION", {})
        result = fixture_adapter(catalog)(job, text)
        dt = 10 + 3*active["dialogue"] + 2*active["osm"] + 7*active["vlm"]
        result["runtime"] = {"outcome": "succeeded" if active["osm"] else "valid_without_refinement",
                             "elapsed_seconds": dt, "execution_window_wait_seconds": 1}
        if shared and (active["osm"] or active["vlm"]):
            result["runtime"]["prefix_reuse"] = {"campaign_sha256": manifest["sha256"], "contract": fx.PREFIX_REUSE}
        return result

    fx.run_campaign(path, cohort=[case], catalog=catalog, runtime=runtime, execute=simulate, development=True)


def test_paired_costs(tmp_path):
    block(tmp_path)
    report = latency.analyze(tmp_path)
    fx.verify(report)
    accounting = report["complete_block_accounting"]
    assert accounting["untraced_blocks"] == 1 and not accounting["all_blocks_traced"]
    assert not accounting["owned"] and not accounting["answers"]
    assert report["locations"] == 1
    assert len(report["variants"]) == 8 and len(report["paired_complete"]) == 28
    assert report["paired_complete"]["V03-V02"]["observed_s"]["mean"] == 5
    assert report["variants"]["V03"]["all"]["refinement_fallback"] == 1
    assert report["variants"]["V01"]["all"]["window_wait_s"]["mean"] == 1
    assert "vlm" not in report["variants"]["V01"]["all"]["stage_s"]
    assert {k: v["effect"] for k, v in report["effects_complete_s"].items()} == {
        "dialogue": 3, "osm": 2, "vlm": 7, "dialogue*osm": 0, "dialogue*vlm": 0,
        "osm*vlm": 0, "dialogue*osm*vlm": 0}
    assert "H31" not in json.dumps(report)


def test_costs_separate_reuse_and_missing(tmp_path):
    block(tmp_path, shared=True, failed=True)
    data = latency.analyze(tmp_path)
    accounting = data["complete_block_accounting"]
    assert accounting["incomplete_blocks"] == 1 and not accounting["all_blocks_traced"]
    assert accounting["traced_blocks"] == accounting["untraced_blocks"] == 0
    assert data["variants"]["V08"]["all"]["missing_elapsed"] == 1
    assert data["variants"]["V08"]["all"]["top10_s"]["median"] is None
    assert data["variants"]["V04"]["shared_prefix"]["rows"] == 1
    assert data["paired_complete"]["V08-V01"]["observed_s"]["n"] == 0
    assert data["paired_complete"]["V04-V01"]["no_shared_prefix_s"]["n"] == 0
    assert data["paired_complete"]["V05-V01"]["no_shared_prefix_s"]["n"] == 1
    assert data["effects_complete_s"]["dialogue"] == {"effect": None, "n": 0}


def test_only_verified_closures(tmp_path):
    block(tmp_path)
    path = tmp_path / "operations.json"
    data = fx.verify(fx.read(path))
    data["rows"][0]["elapsed_seconds"] = 0
    path.write_text(json.dumps(fx.sealed(data)))
    with pytest.raises(ValueError, match="divergente"):
        latency.analyze(tmp_path)
    path.unlink()
    with pytest.raises(FileNotFoundError):
        latency.analyze(tmp_path)


def test_no_equating_projection_and_service(tmp_path):
    block(tmp_path, shared=True)
    data = latency.analyze(tmp_path)
    assert data["effects_complete_s"]["vlm"]["n"] == 1
    assert data["effects_complete_no_shared_prefix_s"]["vlm"]["n"] == 0
    assert latency.stats([None, 0, 2, 4, 6]) == {"n": 4, "mean": 3, "median": 3, "p95": 6}
    assert latency.stats([None])["n"] == 0


@pytest.mark.parametrize("invalid", [True, float("inf"), float("nan"), -1])
def test_bad_clock(invalid):
    with pytest.raises(ValueError):
        latency.seconds(invalid)


def test_summary_private_strata_and_recovery(tmp_path):
    from scripts.run_factorial_fixture import fixture, fixture_references
    summary = import_module("fases.06_analisis_documentacion.resumen_factorial")
    cohort, catalog = fixture()
    run = tmp_path / "synthetic"
    run.mkdir()
    args = dict(cohort=cohort, catalog=catalog, runtime={"fixture": "summary"}, execute=fixture_adapter(catalog))
    fx.run_campaign(run, maximum_new=17, **args)
    partial = latency.progress(run)
    assert partial["timed_blocks"] == 2 and partial["finished"] == 17 and not partial["closed"]
    assert partial["remaining_service_seconds"] > 0
    assert fx.run_campaign(run, **args)["new"] == 383
    complete = latency.progress(run)
    assert complete["closed"] and complete["remaining_service_seconds"] == 0
    evaluation = fx.evaluate_campaign(run, catalog=catalog, load_references=lambda: fixture_references(cohort, catalog))
    data = tmp_path / "evaluation.json"
    data.write_text(json.dumps(evaluation))
    ops = fx.read(run / "operations.json")
    sample = dict(terminal_sha256=ops["rows"][0]["terminal_sha256"], peak_bytes=16384, cpu_seconds=0.1)
    resources = tmp_path / "resources.json"
    def record(items):
        resources.write_text(json.dumps(fx.sealed(dict(contract="factorial-resources/v1",
                            completion_sha256=ops["completion_sha256"], rows=items))))
    record([sample])
    out = tmp_path / "analysis"
    report = summary.export(run, data, out, resources)
    fx.verify(report)
    assert len(report["groups"]) == 48
    assert len(report["effects"]) == 6 * 15 * (28 + 7)
    assert sorted(x["n"] for x in report["groups"] if x["variant"] == "V01") == [16, 16, 18, 25, 25, 50]
    assert sum(r["resource_n"] for r in report["groups"]) == 3
    assert report["groups"][0]["peak_bytes"] == 16384
    assert report["groups"][1]["peak_bytes"] is None
    assert report["groups"][2]["fallback"] == 50
    distances = sorted(row["minimum_error_m"]["1"] for row in evaluation["rows"] if row["variant"] == "D0-O0-V0")
    assert distances[0] == 0 < distances[-1]
    assert report["groups"][0]["top1_median_m"] == (distances[24] + distances[25]) / 2
    assert "Prueba sintética" in (out / "recall.svg").read_text()
    assert not any("fixture-" in f.read_text() for f in out.iterdir())
    with pytest.raises(ValueError):
        summary.export(run, data, out)
    record([sample, sample])
    with pytest.raises(ValueError, match="duplicados"):
        summary.summarize(run, data, resources)
    evaluation["rows"].reverse()
    evaluation.pop("sha256")
    data.write_text(json.dumps(fx.sealed(evaluation)))
    with pytest.raises(ValueError, match="desalineada"):
        summary.summarize(run, data)
