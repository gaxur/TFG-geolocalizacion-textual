"""Contrato previo a referencias. Solo el material sintético existente de la prueba."""
from importlib import import_module
from copy import deepcopy
import json

import pytest

from src.tfg_phase0 import factorial_execution as fx
from src.tfg_phase0.append_jsonl_checkpoint import CheckpointError, checkpoint_writer_lock

examples = import_module("fases.05_experimentos.Evaluacion_factorial.run_factorial_fixture")


@pytest.fixture(scope="module")
def manifest():
    rows, catalog = examples.fixture()
    plan, _ = fx.plan_campaign(rows, catalog, {"fixture":"unit"})
    return plan, catalog


@pytest.mark.parametrize("item", ["literal","length","region","cloned","switch_qwen","switch_ct2l",
                                  "digest_format","overlap","changed_strata","changed_catalog","catalog_repeated",
                                  "false_protocol","unexpected_module","unexpected_field"])
def test_changed_pairing_cannot_reach_terminals_or_reference_loader(tmp_path, manifest, item, monkeypatch):
    plan, catalog = deepcopy(manifest)
    jobs = plan["jobs"]
    if item == "literal":
        jobs[0]["description_sha256"] = "1" * 64
    elif item == "length":
        jobs[1]["description_length"] = jobs[-1]["description_length"]
    elif item == "region":
        jobs[1]["region"] = jobs[-1]["region"]
    elif item == "cloned":
        for job in jobs[:8]:
            job["description_sha256"] = jobs[-1]["description_sha256"]
    elif item == "switch_qwen":
        jobs[0]["modules"]["qwen"] = 1
    elif item == "switch_ct2l":
        jobs[0]["modules"]["ct2l"] = False
    elif item == "digest_format":
        for job in jobs[:8]:
            job["description_sha256"] = "x" * 64
    elif item == "overlap":
        jobs[0]["variant"] = jobs[1]["variant"]
        jobs[0]["modules"] = jobs[1]["modules"]
    elif item == "changed_strata":
        for job in jobs[:8]:
            job["region"] = jobs[-1]["region"]
    elif item == "changed_catalog":
        plan["catalog_count"] -= 1
    elif item == "catalog_repeated":
        catalog[-1] = catalog[0]
        plan["catalog_sha256"] = fx.digest(catalog)
    elif item == "false_protocol":
        plan["protocol"] = {**plan["protocol"], "automatic_retries":False}
    elif item == "unexpected_module":
        jobs[4]["modules"]["aux"] = True
    else:
        jobs[0]["other"] = "irrelevant"
    plan.pop("sha256")
    plan = fx.sealed(plan)
    (tmp_path/"manifest.json").write_text(json.dumps(plan))
    (tmp_path/"completion.json").write_text(json.dumps(fx.sealed({"manifest_sha256":plan["sha256"]})))
    monkeypatch.setattr(fx, "_read_campaign_terminals", lambda *a: pytest.fail("Plan incoherente abrió terminales"))
    with pytest.raises(ValueError):
        fx.evaluate_campaign(tmp_path, catalog=catalog, load_references=lambda:pytest.fail("Se solicitaron referencias"))


def test_writer_excluded_during_private_load_and_replacement_detected(tmp_path):
    cohort, catalog = examples.fixture()
    fx.run_campaign(tmp_path, cohort=cohort, catalog=catalog, runtime={"fixture":"test"},
                    execute=examples.fixture_adapter(catalog))
    opened = []

    def loader():
        with pytest.raises(CheckpointError):
            with checkpoint_writer_lock(tmp_path / "campaign"):
                pytest.fail("Segundo escritor admitido durante apertura")
        opened.append("private")
        return examples.fixture_references(cohort, catalog)

    report = fx.evaluate_campaign(tmp_path, catalog=catalog, load_references=loader)
    assert len(report["rows"])==400 and opened==["private"]
    for filename in ("completion.json", "manifest.json"):
        path = tmp_path / filename
        saved = path.read_bytes()
        def replace_in_place():
            data = loader()
            path.write_bytes(b"{}")
            return data
        try:
            with pytest.raises(ValueError,match="cambió"):
                fx.evaluate_campaign(tmp_path,catalog=catalog,load_references=replace_in_place)
        finally:
            path.write_bytes(saved)
    assert len(opened)==3


@pytest.mark.parametrize("side", ["center","reference"])
@pytest.mark.parametrize("bad", [True,False,None,float("inf"),float("nan"),"40.0",91,-91])
def test_bad_coordinate_cannot_be_scored(side, bad):
    reference = dict(assignment_status="assigned",candidate_id="x",latitude=40.,longitude=-3.)
    centers={"x":(40.,-3.)}
    if side=="center":
        centers["x"]=(bad,-3.)
    else:
        reference["latitude"]=bad
    with pytest.raises(ValueError):
        fx.score_order(["x"],reference,centers)


@pytest.mark.parametrize("bad", [(True,), (1,1.), (0,), (-3,), (float("nan"),), ("500",), ()])
def test_non_physical_radius_stops_before_reading_any_campaign(tmp_path,bad):
    with pytest.raises(ValueError):
        fx.evaluate_campaign(tmp_path,catalog=[],load_references=lambda:pytest.fail(),thresholds=bad)
