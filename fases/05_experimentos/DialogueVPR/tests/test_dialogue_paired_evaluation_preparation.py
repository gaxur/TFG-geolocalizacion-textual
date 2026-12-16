import json
from pathlib import Path

import pytest

from importlib import import_module

analysis = import_module("fases.05_experimentos.DialogueVPR.Analisis.dialogue_paired_evaluation_preparation")
DialoguePairedPreparationError = analysis.DialoguePairedPreparationError
audit_readiness = analysis.audit_readiness
evaluate_paired_arms = analysis.evaluate_paired_arms
validate_protocol = analysis.validate_protocol


ROOT = Path(__file__).resolve().parents[4]
PROTOCOL = json.loads((ROOT / "fases/05_experimentos/DialogueVPR/config/dq_pilot_dialogue_evaluation_protocol.json").read_text())


def test_protocol_is_causal_sealed_and_not_authorized():
    validate_protocol(PROTOCOL)
    assert set(PROTOCOL["arms"]) == {"A0", "A1", "A2", "A3"}
    assert PROTOCOL["metrics"]["primary"] == "geo_recall_at_10_100m"
    assert PROTOCOL["visual_evidence"]["automatic_s2a_permitted"] is False
    assert PROTOCOL["dq_pilot_official"]["implemented_locally"] is False


def test_readiness_blocks_missing_arms_and_answers():
    cases = [{"query_id": "H26", "human_answer_count": 3, "same_human_answers_for_A2_A3": True, "arms": {"A3": {"rankings_frozen_before_reference_access": True}}}]
    audit = audit_readiness(PROTOCOL, cases)
    assert audit["summary"] == {"queries": 8, "ready": 0, "blocked": 8}
    assert "missing_frozen_A0_A1_A2_A3" in audit["records"][0]["reason_codes"]


def test_only_all_four_frozen_shared_answer_case_is_ready():
    arms = {name: {"rankings_frozen_before_reference_access": True} for name in ("A0", "A1", "A2", "A3")}
    cases = [{"query_id": qid, "human_answer_count": 1, "same_human_answers_for_A2_A3": True, "arms": arms} for qid in PROTOCOL["query_ids"]]
    audit = audit_readiness(PROTOCOL, cases)
    assert audit["status"] == "ready_for_postfreeze_evaluation" and audit["summary"]["ready"] == 8


def test_h38_or_execution_authorization_is_rejected():
    bad = json.loads(json.dumps(PROTOCOL)); bad["sealed_data"]["opening_permitted"] = True
    with pytest.raises(DialoguePairedPreparationError):
        validate_protocol(bad)


def test_automatic_s2a_and_d1152_are_forbidden():
    assert PROTOCOL["visual_evidence"]["automatic_s2a_permitted"] is False
    assert PROTOCOL["visual_evidence"]["d1152_suitability_permitted"] is False
    assert PROTOCOL["visual_evidence"]["missing_evidence"] == "insufficient_visual_evidence"


def _ranking(offset=0):
    rows=[]
    for index in range(253):
        value=(index+offset)%253;rows.append({"rank":index+1,"candidate_id":f"c{value:03d}","latitude":40+value/10000,"longitude":-3-value/10000,"cosine_similarity":1-index/300})
    return {"results":rows}


def test_paired_evaluator_requires_freeze_same_universe_and_reports_transitions():
    queries=[]
    for qid in PROTOCOL["query_ids"]:
        arms={}
        for arm,offset in (("A0",0),("A1",1),("A2",2),("A3",3)):
            ranking=_ranking(offset);arms[arm]={"final_ranking":ranking,"ranking_sha256":__import__('hashlib').sha256(__import__('json').dumps(ranking,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
        queries.append({"query_id":qid,"shared_answer_sha256_A2_A3":"a"*64,"arms":arms})
    bundle={"contract_version":"dq-dev1-paired-arm-cohort-v1","rankings_frozen_before_reference_access":True,"references_accessed":False,"queries":queries};refs={qid:{"latitude":40,"longitude":-3,"candidate_id":"c000"} for qid in PROTOCOL["query_ids"]};report=evaluate_paired_arms(PROTOCOL,bundle,refs)
    assert report["queries"]==8 and set(report["comparisons"])=={"A0_vs_A2","A1_vs_A3","A0_vs_A1","A2_vs_A3"}
    assert all(value["count"]==8 for value in report["comparisons"].values())


def test_paired_evaluator_rejects_reference_opened_before_freeze():
    with pytest.raises(DialoguePairedPreparationError):evaluate_paired_arms(PROTOCOL,{"contract_version":"dq-dev1-paired-arm-cohort-v1","rankings_frozen_before_reference_access":False,"references_accessed":True,"queries":[]},{})
