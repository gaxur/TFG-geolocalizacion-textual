"""Pruebas aritméticas sobre recibos en memoria, sin despachos."""
from importlib import import_module
import pytest

audit_development_latency = import_module("fases.05_experimentos.Rendimiento.scripts.audit_development_latency")
check_memory_fallback = audit_development_latency.check_memory_fallback
check_reserve = audit_development_latency.check_reserve
eligible_recovery = audit_development_latency.eligible_recovery
intervals = audit_development_latency.intervals
observations = audit_development_latency.observations
summary = audit_development_latency.summary


def trace():
    run = dict(arm="V05", fixture="C1", status="completed", registration_to_chromium_top10_seconds=800,
               ct2l=[dict(exact=False) for _ in range(4)], questions=[1, 2, 3], exact_dq=[],
               stage_wall_seconds={"question": 300, "awaiting_question_review": 30},
               events=[dict(stage="question", elapsed_seconds=300),
                       dict(stage="awaiting_question_review", elapsed_seconds=30)], dispatches=[])
    occupancy = dict(case="C1", status="completed", total=800, exclusive_renewals_allowed=0, claims=[])
    for k, stage, index, start in (("x", "dq_pilot", 0, 10), ("y", "dq_pilot", 0, 100),
                                    ("z", "review", 0, 130), ("a", "dq_pilot", 1, 180)):
        occupancy["claims"].append(dict(key=k, component=stage, round=index, guard=[],
                                        start=start*10**9, end=(start+20)*10**9, seconds=20))
        if stage != "review":
            run["dispatches"].append(dict(operation=k, claimed=True, released=True, held=20, stage=stage,
                                          round=index, native_status="SUCCEEDED", inference_seconds=6))
    return run, occupancy


def test_span_is_never_an_observation():
    run, occupation = trace()
    result = intervals(run, occupation)
    assert result["registration_to_top10_s"] == 800
    assert result["optimistic_seconds"] == 84
    assert result["hypothetical_same_round_s"] == 716
    assert result["hypothetical_free_dq_and_review_s"] == 470
    assert result["seconds_over_600"] == 200
    assert len(result["consecutive_successes"]) == 1


@pytest.mark.parametrize("reason", ["round", "guard", "failure", "missing_inference"])
def test_residency_exclusions(reason):
    run, occupation = trace()
    if reason == "round":
        run["dispatches"][1]["round"] = occupation["claims"][1]["round"] = 1
    elif reason == "guard":
        occupation["claims"][0]["guard"] = ["STOP"]
    elif reason == "failure":
        run["dispatches"][1]["native_status"] = "STOPPED_MEMORY"
    else:
        run["dispatches"][1]["inference_seconds"] = None
    assert intervals(run, occupation)["consecutive_successes"] == []


@pytest.mark.parametrize("fault", ["reuse", "repeated", "overlap", "release", "clock", "total", "negative", "nan"])
def test_inconsistent_inputs_are_rejected(fault):
    run, occupancy = trace()
    if fault == "reuse":
        run["ct2l"][0]["exact"] = True
    if fault == "repeated":
        occupancy["claims"][1]["key"] = "x"
    if fault == "overlap":
        occupancy["claims"][1].update(start=11*10**9, end=31*10**9)
    if fault == "release":
        run["dispatches"][1]["released"] = False
    if fault == "clock":
        run["events"][0]["elapsed_seconds"] = 100
    if fault == "total":
        run["registration_to_chromium_top10_seconds"] = None
    if fault == "negative":
        run["dispatches"][0]["held"] = -20
    if fault == "nan":
        run["dispatches"][1]["inference_seconds"] = float("nan")
    with pytest.raises(ValueError):
        intervals(run, occupancy)


def test_stopped_has_no_latency_to_top10():
    run, occupancy = trace()
    run.update(status="stopped", registration_to_chromium_top10_seconds=None)
    occupancy.update(status="stopped", total=None)
    result = intervals(run, occupancy)
    assert result["hypothetical_same_round_s"] is None
    assert result["hypothetical_free_dq_and_review_s"] is None
    assert result["seconds_over_600"] is None


@pytest.mark.parametrize("change", [{"id": "y"}, {"status": "completed"}, {"turns": [1]}, {"ct2l": [1]},
                                    {"stop_code": "CANCELLED"}, {"description_sha256": "z"}, {"marks": [{"ms": 4}]}])
def test_original_cannot_be_replaced(change):
    original = dict(fixture="C1", id="x", description_sha256="hash", status="stopped",
                    stop_code="STOPPED_MEMORY", questions=[], turns=[], ct2l=[], marks=[dict(ms=1)],
                    events=[dict(stage="text", round=0, next="stopped")])
    recovery = dict(fixture="C1", id="y", description_sha256="hash", marks=[dict(ms=2)])
    eligible_recovery(original, recovery)
    with pytest.raises(ValueError):
        eligible_recovery({**original, **change}, recovery)


def test_no_authorship_from_fallback_or_selection():
    turn = dict(question="¿Qué forma tiene la calle?", answer="La calle es recta.")
    run = dict(status="stopped", turns=[turn], questions=[dict(n=1, wait=10)],
               marks=[dict(marca=v, turno=i, ms=t) for v, i, t in
                      [("inicio", 0, 1), ("pregunta_visible", 1, 10001), ("respuesta", 1, 10002)]])
    items = [dict(round=1, **turn, entity="calle", prop="forma", attempts=[],
                  origin="deterministic_fallback", cause="memory")]
    items.extend(dict(round=n, attempts=[], origin=None, cause=None, question=None, answer=None) for n in (2, 3))
    audit = dict(status="stopped", steps=[])
    rows = observations(run, items, audit)
    assert summary(rows)["published"] == 1 and summary(rows)["authored"] == 0
    items[0].update(origin="dq_selected", cause=None)
    attempt = dict(key="k", level="B", projected=turn["question"], literal=turn["question"],
                   origin="dq_selected", review={"status": "ACCEPTED"})
    items[0]["attempts"].append(attempt)
    proof = dict(round=1, selected=True, release="k", level="B", question=turn["question"], origin="dq_selected",
                 proof=True, supplied=True, templates=False, issue=None)
    audit["steps"].append(proof)
    assert summary(observations(run, items, audit))["authored"] == 0
    items[0]["origin"] = attempt["origin"] = proof["origin"] = "dq_generated_guided"
    with pytest.raises(ValueError, match="autoría"):
        observations(run, items, audit)
    proof["supplied"] = False
    assert summary(observations(run, items, audit))["authored"] == 1
    run["questions"][0]["wait"] = 8
    with pytest.raises(ValueError, match="Chromium"):
        observations(run, items, audit)


@pytest.mark.parametrize("defect", ["session", "missing", "order", "reopened", "stopped", "duplicate"])
def test_ranking_provenance(defect):
    run = dict(id="x", status="completed", turns=[1, 2, 3], stop_code="MAX_ROUNDS",
               dispatches=[dict(stage="crosstext2loc", native_status="SUCCEEDED", round=i) for i in range(4)])
    report = dict(id="x", status="completed", stop="MAX_ROUNDS", reopened=True, round=3,
                  reserves=[list(range(50)) for _ in range(4)],
                  final=dict(results=[dict(candidate_id=i) for i in range(10)]))
    assert check_reserve(run, report) == 4
    if defect == "session":
        report["id"] = "y"
    if defect == "missing":
        report["reserves"][1].pop()
    if defect == "order":
        report["final"]["results"].reverse()
    if defect == "reopened":
        report["reopened"] = False
    if defect == "stopped":
        run["dispatches"][-1]["native_status"] = "STOPPED_MEMORY"
    if defect == "duplicate":
        report["reserves"][2][0] = 1
    with pytest.raises(ValueError):
        check_reserve(run, report)


@pytest.mark.parametrize("defect", ["review", "guard", "stage", "receipt", "model", "extra", "level", "sha", "answer"])
def test_fallback_is_not_a_protected_review(defect):
    question = "¿Qué forma tiene la calle?"
    run = dict(fixture="C1")
    veto = dict(status="STOPPED_MEMORY", key="x", literal=None, review=None)
    item = dict(round=1, cause="memory", attempts=[veto], question=question,
                answer="La calle es recta.", entity="calle", prop="forma")
    allowed = dict(nonredundant=True, grounded_options_or_neutral=True,
                   same_visual_referent=True, human_answerable=True)
    choice = dict(referent="calle", property="forma", model_calls=0, level="B", reasons=[], checks=allowed,
                  reviewer="observable-templates/v1", question=question)
    proof = dict(case="C1", turn=1, choice=choice, trigger=veto["status"], answer=item["answer"], ranked=True,
                 next_steps=[["text", "SUCCEEDED"], ["retrieval", "SUCCEEDED"]],
                 proof_sha256="a"*64, release_sha256="f"*64)
    claims = [dict(key="x", component="dq_pilot", round=0, guard=["STOP"], generation_s=None),
              dict(key="y", component="qwen", round=1), dict(key="z", component="crosstext2loc", round=1)]
    assert check_memory_fallback(run, item, proof, claims)["protected_review"] is False
    if defect == "review":
        allowed["same_visual_referent"] = False
    if defect == "guard":
        claims[0]["guard"] = []
    if defect == "stage":
        claims.reverse()
    if defect == "receipt":
        proof["ranked"] = False
    if defect == "model":
        claims[0]["generation_s"] = 6
    if defect == "extra":
        item["attempts"].append(veto)
    if defect == "level":
        choice["level"] = "C"
    if defect == "sha":
        proof["release_sha256"] = "no_verificable"
    if defect == "answer":
        item["answer"] = ""
    with pytest.raises(ValueError):
        check_memory_fallback(run, item, proof, claims)
