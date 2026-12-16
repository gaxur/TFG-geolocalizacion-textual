"""Validación CPU del protocolo pareado A0/A1/A2/A3, sin abrir referencias."""
from __future__ import annotations

import hashlib
import json
import statistics
from typing import Any, Mapping, Sequence

from src.tfg_phase0.f4_evaluation import haversine_m


class DialoguePairedPreparationError(ValueError):
    pass


def canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def validate_protocol(protocol: Mapping[str, Any]) -> None:
    if protocol.get("contract_version") != "dq-pilot-dialogue-evaluation-preparation-v1" or protocol.get("status") != "frozen_preparation_blocked_pending_trajectories_and_human_answers":
        raise DialoguePairedPreparationError("protocolo de diálogo incompatible")
    if protocol.get("query_ids") != ["H26", "H27", "H28", "H29", "H31", "H33", "H36", "H37"]:
        raise DialoguePairedPreparationError("cohorte development divergente")
    if set(protocol.get("arms", {})) != {"A0", "A1", "A2", "A3"}:
        raise DialoguePairedPreparationError("brazos causales incompletos")
    if protocol["metrics"]["primary"] != "geo_recall_at_10_100m" or protocol["reference_policy"]["opened_only_after_all_arm_rankings_frozen"] is not True:
        raise DialoguePairedPreparationError("métrica primaria o freeze inválidos")
    if protocol["visual_evidence"]["automatic_s2a_permitted"] is not False or protocol["visual_evidence"]["d1152_suitability_permitted"] is not False:
        raise DialoguePairedPreparationError("protocolo habilita S2-A no autorizado")
    if protocol["sealed_data"] != {"h38_h61_opened": False, "opening_permitted": False}:
        raise DialoguePairedPreparationError("H38-H61 no permanece sellado")
    if any(protocol["execution"].values()):
        raise DialoguePairedPreparationError("protocolo de preparación autoriza ejecución")


def audit_readiness(protocol: Mapping[str, Any], cases: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    validate_protocol(protocol)
    by_query = {str(row.get("query_id")): row for row in cases}
    if len(by_query) != len(cases) or not set(by_query) <= set(protocol["query_ids"]):
        raise DialoguePairedPreparationError("casos duplicados o fuera de cohorte")
    records = []
    for query_id in protocol["query_ids"]:
        row = by_query.get(query_id, {})
        arms = row.get("arms", {})
        complete = all(arms.get(arm, {}).get("rankings_frozen_before_reference_access") is True for arm in ("A0", "A1", "A2", "A3"))
        shared = row.get("same_human_answers_for_A2_A3") is True
        answers = int(row.get("human_answer_count", 0))
        records.append({"query_id": query_id, "status": "ready" if complete and shared and answers > 0 else "blocked", "arms_present": sorted(arms), "all_rankings_frozen": complete, "shared_answers": shared, "human_answer_count": answers, "reason_codes": [] if complete and shared and answers > 0 else sorted([reason for condition, reason in ((not complete, "missing_frozen_A0_A1_A2_A3"), (not shared, "answers_not_shared_A2_A3"), (answers <= 0, "human_answers_missing")) if condition])})
    ready = sum(row["status"] == "ready" for row in records)
    document = {"schema_version": "1.0", "contract_version": "dq-pilot-dialogue-readiness-audit-v1", "audit_id": "", "status": "ready_for_postfreeze_evaluation" if ready == len(records) else "blocked", "protocol_id": protocol["protocol_id"], "records": records, "summary": {"queries": len(records), "ready": ready, "blocked": len(records) - ready}, "limitations": ["development_only", "no_reference_opened", "dq_pilot_official_not_implemented"]}
    document["audit_id"] = "dq-pilot-readiness-sha256-" + hashlib.sha256(canonical({key: value for key, value in document.items() if key != "audit_id"})).hexdigest()
    return document


def _ranking_metrics(ranking: Mapping[str, Any], reference: Mapping[str, Any]) -> dict[str, Any]:
    rows=ranking.get("results",[])
    if len(rows)!=253 or [row.get("rank") for row in rows]!=list(range(1,254)) or len({row.get("candidate_id") for row in rows})!=253:raise DialoguePairedPreparationError("ranking pareado no exhaustivo")
    distances=[haversine_m(reference["latitude"],reference["longitude"],row["latitude"],row["longitude"]) for row in rows];exact=reference.get("candidate_id");rank=next((row["rank"] for row in rows if exact and row["candidate_id"]==exact),None)
    return {"exact_rank":rank,"recall_at_k":{str(k):rank is not None and rank<=k for k in (1,5,10)},"geo_recall_at_k_100m":{str(k):min(distances[:k])<=100 for k in (1,5,10)},"top1_error_m":distances[0],"minimum_top10_error_m":min(distances[:10]),"top10_candidate_ids":[row["candidate_id"] for row in rows[:10]]}


def evaluate_paired_arms(protocol: Mapping[str, Any], bundle: Mapping[str, Any], references: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    validate_protocol(protocol)
    if bundle.get("contract_version")!="dq-dev1-paired-arm-cohort-v1" or bundle.get("rankings_frozen_before_reference_access") is not True or bundle.get("references_accessed") is not False:raise DialoguePairedPreparationError("bundle no está congelado antes de referencias")
    queries=bundle.get("queries",[])
    if [row.get("query_id") for row in queries]!=protocol["query_ids"] or set(references)!=set(protocol["query_ids"]):raise DialoguePairedPreparationError("queries/referencias no cubren cohorte")
    per_query=[];universe=None
    for query in queries:
        if set(query.get("arms",{}))!={"A0","A1","A2","A3"} or query.get("shared_answer_sha256_A2_A3") is None:raise DialoguePairedPreparationError("brazos/respuestas pareadas incompletos")
        row={"query_id":query["query_id"],"arms":{}}
        for arm in ("A0","A1","A2","A3"):
            ranking=query["arms"][arm]["final_ranking"]
            ids={item["candidate_id"] for item in ranking["results"]};universe=ids if universe is None else universe
            if ids!=universe or query["arms"][arm].get("ranking_sha256")!=hashlib.sha256(canonical(ranking)).hexdigest():raise DialoguePairedPreparationError("universo/hash de ranking divergente")
            row["arms"][arm]=_ranking_metrics(ranking,references[query["query_id"]])
        per_query.append(row)
    comparisons={}
    for name,left,right in (("A0_vs_A2","A0","A2"),("A1_vs_A3","A1","A3"),("A0_vs_A1","A0","A1"),("A2_vs_A3","A2","A3")):
        cases=[]
        for row in per_query:
            before=row["arms"][left];after=row["arms"][right];b=before["geo_recall_at_k_100m"]["10"];d=after["geo_recall_at_k_100m"]["10"]
            transition="improved" if not b and d else "degraded" if b and not d else "tied_hit" if b else "tied_miss";union=set(before["top10_candidate_ids"])|set(after["top10_candidate_ids"]);intersection=set(before["top10_candidate_ids"])&set(after["top10_candidate_ids"])
            cases.append({"query_id":row["query_id"],"transition":transition,"top1_error_delta_m":after["top1_error_m"]-before["top1_error_m"],"minimum_top10_delta_m":after["minimum_top10_error_m"]-before["minimum_top10_error_m"],"exact_rank_delta":None if before["exact_rank"] is None or after["exact_rank"] is None else after["exact_rank"]-before["exact_rank"],"jaccard_at_10":len(intersection)/len(union)})
        comparisons[name]={"left":left,"right":right,"count":len(cases),"improved":sum(x["transition"]=="improved" for x in cases),"degraded":sum(x["transition"]=="degraded" for x in cases),"tied_hit":sum(x["transition"]=="tied_hit" for x in cases),"tied_miss":sum(x["transition"]=="tied_miss" for x in cases),"net_improvement":sum(x["transition"]=="improved" for x in cases)-sum(x["transition"]=="degraded" for x in cases),"mean_top1_error_delta_m":statistics.fmean(x["top1_error_delta_m"] for x in cases),"mean_minimum_top10_delta_m":statistics.fmean(x["minimum_top10_delta_m"] for x in cases),"cases":cases}
    document={"schema_version":"1.0","contract_version":"dq-dev1-paired-evaluation-v1","evaluation_id":"","status":"development_evaluated_not_independent","primary_metric":"geo_recall_at_10_100m","queries":len(per_query),"per_query":per_query,"comparisons":comparisons,"limitations":["development_only","mapillary_camera_proxy_unknown_accuracy","gt_opened_postfreeze_only","A0_vs_A3_not_attributed_to_dialogue"]};document["evaluation_id"]="dq-dev1-paired-evaluation-sha256-"+hashlib.sha256(canonical({k:v for k,v in document.items() if k!="evaluation_id"})).hexdigest();return document
