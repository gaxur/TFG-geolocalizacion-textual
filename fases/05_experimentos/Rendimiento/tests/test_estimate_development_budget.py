"""Presupuesto con ocho brazos sintéticos, sin catálogo ni expedientes."""
import pytest
import importlib.util
from pathlib import Path

_spec=importlib.util.spec_from_file_location('measured_budget',Path(__file__).resolve().parents[4]/
    'fases/05_experimentos/Evaluacion_factorial/estimate_development_budget.py')
budget=importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(budget)


def test_planning_separates_model_calls_from_transfers():
    plan = budget.planning()
    assert plan["included_quota_percent"] is None and not plan["launch_authorized"]
    cases = plan["scenarios"]["central"]["policies"]
    for key, pairs, answers, hours in (("separate", 1000, 600, 128.25), ("controls_only", 850, 600, 121.35),
                                       ("dialogue_only", 400, 150, 46.59), ("both", 250, 150, 39.70)):
        row = cases[key]
        events = row["events_for_50_blocks"]
        assert events["qwen"] == events["ct2l"] == pairs
        assert events["observer"] == events["panels"] == answers
        assert events["osm"] == events["vlm"] == 200
        assert events["transfer"] + pairs - answers == 400
        assert round(row["total_hours"], 2) == hours
    arms = cases["both"]["incremental_seconds_by_arm"]
    assert arms["V04"] == arms["V08"] == pytest.approx(5 + sum(plan["development_seconds"][k] for k in ("osm", "vlm")))


def test_protected_plan_counts_new_exchanges_once_and_keeps_visual_batches():
    plan = budget.planning()
    observed = plan["protected_development"]
    assert not observed["launch_authorized"] and not observed["prefix_equivalence_confirmed"]
    assert observed["quota_wait_hours"] is None
    separate = observed["policies"]["separate"]
    shared = observed["policies"]["both_if_verified"]
    assert (separate["maximum_new_answers"], shared["maximum_new_answers"]) == (600, 150)
    own = separate["incremental_seconds_by_arm"]
    parts = shared["incremental_seconds_by_arm"]
    assert own["V01"] == parts["V01"] == 154.376477
    assert own["V05"] == parts["V05"] == pytest.approx(1791.395077 + 11.249031336 - 0.011549914)
    cost = sum(observed["physical_exchange_seconds"])
    batches = observed["observed_visual_seconds"]
    mean_batch = sum(batches.values()) / len(batches)
    assert observed["observed_without_batch"] == ["V08"]
    assert observed["assumed_visual_batches"] == 200 and "V08" not in batches
    for arm, cached in observed["cached_exchange_seconds"].items():
        if arm != "V05":
            assert len(cached) == 3
            added_batch = mean_batch if arm == "V08" else 0
            assert own[arm] == pytest.approx(observed["observed_seconds"][arm] + cost - sum(cached) + added_batch)
    assert own["V03"] == pytest.approx(307.696003)
    assert parts["V03"] == pytest.approx(5 + 153.251487)
    assert own["V06"] == pytest.approx(1721.276282 + cost - 0.031871497)
    assert parts["V06"] == pytest.approx(5 + plan["development_seconds"]["osm"])
    assert set(own) == set(observed["observed_seconds"]) | set(observed["extrapolated_arms"])
    visual_arms = {"V03", "V04", "V07", "V08"}
    assert set(batches) == (visual_arms & set(observed["observed_seconds"])) - {"V08"}
    assert set(observed["extrapolated_arms"]).isdisjoint(observed["observed_seconds"])
    for name in sorted(visual_arms):
        osm = plan["development_seconds"]["osm"] if name in {"V04", "V08"} else 0
        visual = batches.get(name, mean_batch)
        assert visual > 0
        assert parts[name] == pytest.approx(5 + osm + visual)
        if name in batches:
            assert visual < observed["observed_seconds"][name]
        elif name in observed["extrapolated_arms"]:
            base = "V05" if name == "V07" else "V01"
            assert own[name] == pytest.approx(own[base] + osm + mean_batch)
    for policy in (separate, shared):
        total_s = sum(policy["incremental_seconds_by_arm"].values()) * 50
        assert policy["total_hours"] == pytest.approx(1.15 * total_s / 3600)
        assert policy["total_hours_if_observed_fallback_repeats"] == pytest.approx(
            1.15 * (total_s - 50 * mean_batch) / 3600)


def fixture():
    records={}
    for mask in range(8):
        costs=dict(text=5,retrieval=4,queued=1)
        if mask&4:costs.update(question=15,awaiting_answer=3)
        if mask&1:costs.update(osm=2)
        if mask&2:costs.update(vlm=8)
        records[f'V{mask+1:02d}']=dict(seconds=costs,scene='b' if mask&4 else 'a',
              material={'description':str(mask&4)},local_answer_count=3 if mask&4 else 0)
    return records


def test_transfer_only_removes_shared_prefix_and_answers():
    obj=fixture()
    out=budget.estimate(obj)
    full=out['separate']
    shared=out['two_prefixes_if_verified']
    assert sum(full['seconds_by_arm'].values())==80+4*18+4*2+4*8
    assert sum(shared['seconds_by_arm'].values())==8+2*9+18+4*2+4*8
    assert shared['events_for_50_blocks']==dict(prefixes=100,answers=150,transfers=300,vlm=200,osm=200)
    assert full['events_for_50_blocks']==dict(prefixes=400,answers=600,vlm=200,osm=200)
    other=budget.estimate(obj,seconds_per_answer=30,seconds_per_transfer=5)
    assert other['separate']['hours_for_50_blocks']-full['hours_for_50_blocks']==pytest.approx(29*600/3600)
    assert other['two_prefixes_if_verified']['hours_for_50_blocks']-shared['hours_for_50_blocks']==pytest.approx(
        (29*150+300*5)/3600)
    assert obj==fixture() and not budget.report(obj)['launch_authorized']


@pytest.mark.parametrize('bad',[-1,None,False,'3',float('inf'),float('nan')])
def test_bad_delays(bad):
    with pytest.raises(ValueError):budget.estimate(fixture(),seconds_per_transfer=bad)
    if bad is not None:
        with pytest.raises(ValueError):budget.estimate(fixture(),seconds_per_answer=bad)


@pytest.mark.parametrize('changed',['description','rankings','units','panels','turns','policy','text'])
def test_change_invalidates_pooling(changed):
    obj=fixture()
    obj["V07"]['material'][changed]='diferente'
    with pytest.raises(ValueError):budget.estimate(obj)


def test_absent_or_partial():
    obj=fixture()
    del obj['V08']
    with pytest.raises(ValueError):budget.estimate(obj)
    with pytest.raises(ValueError):budget.elapsed([{'status':'queued'},{'status':'stopped'}])


@pytest.mark.parametrize('value',['2026-01-01T10:00:00+00:00','2026-01-01T11:00:01'])
def test_clocks(value):
    with pytest.raises(ValueError):budget.elapsed([dict(status='queued',at="2026-01-01T11:00:00+00:00"),
                                                   dict(status='completed',at=value)])


def test_sensitivity_only_adds_external_cost_per_materialized_prefix():
    scenarios = budget.sensitivity(fixture())
    for arm, prefixes in (("separate", 400), ("two_prefixes_if_verified", 100)):
        values = [x["scenarios"][arm] for x in scenarios.values()]
        assert values[0]["total_hours"] < values[1]["total_hours"] < values[2]["total_hours"]
        central = values[1]
        assert central["total_days"] == pytest.approx((central["hours_for_50_blocks"] +
                                                      65*prefixes/3600)*1.15/24)


def interactive_fixture():
    from uuid import uuid4

    def operation(name):
        return dict(operacion=uuid4().hex, componente=name, estado="SUCCEEDED",
                    cgroup_retirado=True, cuda_propia_liberada=True)

    def session(i):
        rounds = 4 if i > 4 else 1
        return dict(uuid=str(uuid4()), variante=f"V{i:02d}", estado="completed",
                    perfil="exterior-interactivo-nativo-v9", descripcion="literal privado",
                    total_s=60, admision_s=3, segundos_estado={"awaiting_answer": (rounds-1)*2},
                    recursos=[operation(name) for _ in range(rounds) for name in ("qwen","crosstext2loc")],
                    recuperaciones_fisicas=rounds, turnos=[{}] * (rounds-1), generadas=rounds-1,
                    elegidas=0, resultado="partial", top10="ranking privado", reserva50="reserva privada")
    return {i:session(i) for i in range(1,9)}


def test_browser_estimate_weights_variants_and_reports_failures_separately():
    from uuid import uuid4

    rows = interactive_fixture()
    rows[9] = dict(rows[1], uuid=str(uuid4()), estado="stopped", recursos=[], total_s=120)
    rows[10] = dict(interactive_fixture()[2], total_s=120)
    result = budget.interactive_budget(rows)
    assert result["variants"]["V01"]["delivered"] == 1
    assert result["variants"]["V02"]["mean_s"] == 90
    estimate = result["sequential_50_blocks"]
    assert estimate["mean_h"] == pytest.approx((8*60+30)*50/3600)
    assert estimate["failed_attempts_extra_h"] == pytest.approx(120*50/3600)
    assert estimate["mean_h_if_30s_per_answer"] == pytest.approx(estimate["mean_h"] + 600*28/3600)
    assert "privad" not in repr(result)
    assert not result["launch_authorized"]


def test_browser_estimate_does_not_impute_missing_variant():
    rows = interactive_fixture()
    rows[4]["estado"] = "stopped"
    result = budget.interactive_budget(rows)
    assert result["missing_delivery"] == ["V04"]
    assert result["sequential_50_blocks"] is None


@pytest.mark.parametrize("error", ["duplicate", "replay", "unreleased", "time", "round"])
def test_browser_estimate_rejects_unusable_evidence(error):
    rows = interactive_fixture()
    if error == "duplicate":
        rows[1]["uuid"] = rows[2]["uuid"]
    if error == "replay":
        rows[1]["recursos"][0] = rows[2]["recursos"][0]
    if error == "unreleased":
        rows[2]["recursos"][0]["cgroup_retirado"] = False
    if error == "time":
        rows[1]["total_s"] = float("nan")
    if error == "round":
        rows[6]["recuperaciones_fisicas"] = 3
    with pytest.raises(ValueError):
        budget.interactive_budget(rows)


def test_solo_proyecta_una_orden_exportada_con_doce_recuperaciones(tmp_path):
    import json
    from hashlib import sha256

    def write(path, obj, seal=False):
        data = dict(obj, sha256=budget.signature(obj)) if seal else obj
        raw = json.dumps(data).encode()
        path.write_bytes(raw)
        return sha256(raw).hexdigest()

    checkpoint = tmp_path / "origen" / "continuidad-1712.json"
    checkpoint.parent.mkdir()
    history = dict(pending=None, attempts=3, released=23, closed=[])
    rows = []
    for i in [7, 1, 2, 3, 4, 5, 6, 8]:
        variant = f"V{i:02d}"
        folder = tmp_path / f"v{i:02d}-{i:032x}"
        folder.mkdir()
        record = dict(v=variant, name=folder.name, run="f"*32)
        scope = dict(session_id=str(i), development_only=True, campaign_authorized=False,
                     fixed_inputs=dict(dialogue_profile="a"*64), variant=variant)
        if i == 5:
            del scope["variant"]
            scope["contract"] = "atlas-development-reviewed-trajectory/v3"
        record["scope.json"] = write(folder / "scope.json", scope)
        record["permission.json"] = write(folder / "permission.json",
                                          dict(session_id=str(i), manifest_sha256=budget.signature(scope)))
        answers = [dict(round=k, cached=True, generated=True, exchange_s=0.25, sha256=budget.signature([i,k]))
                   for k in range(1, 4)] if i >= 5 else []
        record["progress.json"] = write(folder / "progress.json", dict(runner_metrics=dict(receipts=answers)))
        close = dict(variant=variant, development_only=True, campaign_authorized=False, elapsed_s=i*100.,
                     released=i, top10_verified=True, recoveries=len(answers), new_inferences=0,
                     osm=i%2 == 0, visual_batch=i in (3, 4, 7))
        record["closure.json"] = write(folder / "closure.json", close, seal=True)
        history["closed"].append(record)
        stages = ["E0"] if i < 5 else ["E0","E1","E2","E3"]
        if i%2 == 0:
            stages.append("osm")
        if i in (3, 4, 7, 8):
            stages.append("vlm")
        rows.append(dict(variant=variant, stages=stages))
    summary = folder / "resumen-desarrollo.json"
    write(checkpoint, history, seal=True)
    with pytest.raises(ValueError):
        budget.protected_block(checkpoint)
    write(summary, dict(rows=rows, development_only=True, campaign_authorized=False,
                        runs=1, releases=36, recoveries=12), seal=True)
    result = budget.protected_block(checkpoint)
    assert result["measured_service_seconds"] == 3600.
    assert result["cached_exchange_seconds"] == 3. and result["missing_visual_batches"] == 1
    assert result["recoveries"] == 12 and result["maximum_new_answers"] == 600
    fresh = sum(budget.planning()["protected_development"]["physical_exchange_seconds"])
    assert result["estimated_seconds_with_fresh_answers"] == pytest.approx(3597 + fresh*4)
    assert result["hours_50_blocks_all_batches_with_margin"] == pytest.approx(
        (3597 + fresh*4 + 154.8403745)*50/3600*1.15)
    assert result["quota_wait_hours"] is None and not result["launch_authorized"]
    history["closed"][-1]["run"] = "e"*32
    write(checkpoint, history, seal=True)
    with pytest.raises(ValueError):
        budget.protected_block(checkpoint)
    history["closed"][-1]["run"] = "f"*32
    write(checkpoint, history, seal=True)
    (folder / "progress.json").write_text("{}")
    with pytest.raises(ValueError):
        budget.protected_block(checkpoint)
