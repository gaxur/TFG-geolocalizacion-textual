"""Señales CPU D115 y orquestación S2-A aditiva sobre D112 inmutable."""
from __future__ import annotations

from importlib import import_module
import hashlib
import json
from collections import Counter, defaultdict
from typing import Any, Mapping, Sequence

mapillary_evidence_selector_v2 = import_module("fases.03_catalogo.Mapillary.mapillary_evidence_selector_v2")
digest = mapillary_evidence_selector_v2.digest
reject_forbidden = mapillary_evidence_selector_v2.reject_forbidden
select_mapillary_evidence_v2 = mapillary_evidence_selector_v2.select_mapillary_evidence_v2


DECISIONS = {"PASS", "FAIL", "ABSTAIN", "ERROR", "NOT_IMPLEMENTED"}
REQUIRED_DIMENSIONS = ("technical_quality", "stable_urban_relevance", "cell_representativeness")
HEX64 = set("0123456789abcdef")


class D115SignalError(ValueError):
    pass


def valid_sha256(value: Any) -> bool:
    return isinstance(value, str) and len(value) == 64 and set(value) <= HEX64


def validate_policy(policy: Mapping[str, Any]) -> None:
    if policy.get("contract_version") != "d115-mapillary-visual-signals-s2a-policy-v1" or policy.get("status") != "implemented_cpu_development_not_integrated":
        raise D115SignalError("policy D115 incompatible")
    if policy.get("required_dimensions") != list(REQUIRED_DIMENSIONS):
        raise D115SignalError("dimensiones D115 incompatibles")
    capability = policy.get("metadata_capability", {})
    if capability.get("stable_urban_relevance") != "NOT_IMPLEMENTED" or capability.get("cell_representativeness") != "NOT_IMPLEMENTED" or capability.get("geometry_can_produce_representativeness_pass") is not False:
        raise D115SignalError("metadata podría inventar semántica visual")
    projection = policy.get("projection", {})
    if projection.get("automatic_projection_enabled") is not False or projection.get("d112_core_modified") is not False:
        raise D115SignalError("proyección automática o modificación D112 prohibida")
    if any(value is not False for value in policy.get("constraints", {}).values()):
        raise D115SignalError("policy D115 habilita capacidad prohibida")


def metadata_relevance_prediction(*, candidate_id: str, image_id: str, image_sha256: str, policy_sha256: str) -> dict[str, Any]:
    if not candidate_id or not image_id or not valid_sha256(image_sha256) or not valid_sha256(policy_sha256):
        raise D115SignalError("identidad de relevance inválida")
    value = {"dimension": "stable_urban_relevance", "decision": "NOT_IMPLEMENTED", "predicted_label": None, "abstention_reason": "dimension_not_implemented", "error_code": None, "candidate_id": candidate_id, "image_id": image_id, "image_sha256": image_sha256, "source": "metadata_only_no_semantic_pass", "policy_sha256": policy_sha256}
    value["prediction_id"] = "d115-relevance-prediction-sha256-" + digest(value)
    return value


def association_representativeness_prediction(*, candidate_id: str, image_id: str, image_sha256: str, geometry_source_sha256: str, policy_sha256: str) -> dict[str, Any]:
    if not candidate_id or not image_id or not all(valid_sha256(value) for value in (image_sha256, geometry_source_sha256, policy_sha256)):
        raise D115SignalError("identidad association-aware inválida")
    task_payload = {"contract_version": "d115-association-task-v1", "candidate_id": candidate_id, "image_sha256": image_sha256, "geometry_source_sha256": geometry_source_sha256, "dimension": "cell_representativeness", "policy_sha256": policy_sha256}
    document = {"schema_version": "1.0", "contract_version": "d115-association-visual-signal-prediction-v1", "prediction_id": "", "task_id": "d115-association-task-sha256-" + digest(task_payload), "candidate_id": candidate_id, "image_id": image_id, "image_sha256": image_sha256, "geometry_source_sha256": geometry_source_sha256, "dimension": "cell_representativeness", "decision": "NOT_IMPLEMENTED", "predicted_label": None, "abstention_reason": "dimension_not_implemented", "error_code": None, "evaluator_id": "d115-metadata-representativeness", "evaluator_version": "1.0.0", "policy_sha256": policy_sha256, "candidate_context_used": True, "geometry_used": True, "ground_truth_used": False, "query_text_used": False, "rankings_used": False}
    document["prediction_id"] = "d115-association-prediction-sha256-" + digest({key: value for key, value in document.items() if key != "prediction_id"})
    return document


def hamming_hex(left: str, right: str) -> int:
    try:
        return (int(left, 16) ^ int(right, 16)).bit_count()
    except (TypeError, ValueError) as error:
        raise D115SignalError("perceptual hash inválido") from error


def duplicate_diversity_screen(opportunities: Sequence[Mapping[str, Any]], *, maximum_hamming: int = 6) -> list[dict[str, Any]]:
    reject_forbidden(opportunities, "d115.opportunities")
    rows = sorted(opportunities, key=lambda row: (str(row["candidate_id"]), str(row["image_id"])))
    result = []
    prior_by_candidate: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in rows:
        candidate_id = str(row["candidate_id"])
        exact = next((other for other in prior_by_candidate[candidate_id] if other["image_sha256"] == row["image_sha256"]), None)
        near = None if exact else next((other for other in prior_by_candidate[candidate_id] if row.get("perceptual_hash") and other.get("perceptual_hash") and hamming_hex(str(row["perceptual_hash"]), str(other["perceptual_hash"])) <= maximum_hamming), None)
        if exact:
            decision, label, reason = "FAIL", "exact_duplicate", "duplicate_of:" + str(exact["image_id"])
        elif near:
            decision, label, reason = "ABSTAIN", None, "near_duplicate_review:" + str(near["image_id"])
        else:
            decision, label, reason = "PASS", "distinct_screen", None
        result.append({"candidate_id": candidate_id, "image_id": row["image_id"], "image_sha256": row["image_sha256"], "dimension": "duplicate_diversity", "decision": decision, "predicted_label": label, "abstention_reason": reason})
        prior_by_candidate[candidate_id].append(row)
    return result


def _geometry_role(row: Mapping[str, Any]) -> str:
    if row.get("inside_interior") is True and row.get("on_boundary") is False:
        return "strict_interior"
    if row.get("classification") == "camera_outside_view_compatible":
        return "proxy_external"
    return "ineligible_geometry"


def reserve_order(opportunities: Sequence[Mapping[str, Any]], diversity: Sequence[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    diversity_by_key = {(row["candidate_id"], row["image_id"]): row for row in diversity}
    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in opportunities:
        grouped[str(row["candidate_id"])].append(row)
    result = {}
    for candidate_id, rows in sorted(grouped.items()):
        ordered = []
        for role in ("strict_interior", "proxy_external", "ineligible_geometry"):
            role_rows = [row for row in rows if _geometry_role(row) == role]
            role_rows.sort(key=lambda row: (0 if diversity_by_key[(candidate_id, row["image_id"])]["decision"] == "PASS" else 1, round(float(row["surface_distance_m"]), 6), round(float(row["center_distance_m"]), 6), str(row["image_id"])))
            sequences: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
            for row in role_rows:
                sequence = str(row.get("sequence_id") or "missing:" + str(row["image_id"]))
                sequences[sequence].append(row)
            sequence_keys = sorted(sequences, key=lambda key: (key.startswith("missing:"), key))
            while any(sequences.values()):
                for key in sequence_keys:
                    if sequences[key]:
                        ordered.append(sequences[key].pop(0))
        result[candidate_id] = [{"image_id": row["image_id"], "image_sha256": row["image_sha256"], "sequence_id": row.get("sequence_id"), "geometry_role": _geometry_role(row), "diversity_decision": diversity_by_key[(candidate_id, row["image_id"])]["decision"]} for row in ordered]
    return result


def _validate_signal(signal: Mapping[str, Any], dimension: str, candidate_id: str, image_id: str, image_sha256: str) -> None:
    if signal.get("dimension") != dimension or signal.get("decision") not in DECISIONS or signal.get("candidate_id") != candidate_id or signal.get("image_id") != image_id or signal.get("image_sha256") != image_sha256:
        raise D115SignalError("señal mezclada o inválida")


def run_s2a_offline(*, candidates: Sequence[Mapping[str, Any]], opportunities: Sequence[Mapping[str, Any]], quality_predictions: Sequence[Mapping[str, Any]], relevance_predictions: Sequence[Mapping[str, Any]], representativeness_predictions: Sequence[Mapping[str, Any]], d112_policy: Mapping[str, Any], d115_policy: Mapping[str, Any], input_hashes: Mapping[str, str], projection_enabled: bool = False) -> dict[str, Any]:
    validate_policy(d115_policy)
    reject_forbidden([candidates, opportunities, quality_predictions, relevance_predictions, representativeness_predictions], "d115")
    expected_hashes = {"candidate_scope_sha256", "opportunities_sha256", "quality_predictions_sha256", "relevance_predictions_sha256", "representativeness_predictions_sha256", "d112_policy_sha256", "d115_policy_sha256"}
    if set(input_hashes) != expected_hashes or not all(valid_sha256(value) for value in input_hashes.values()):
        raise D115SignalError("hashes D115 incompletos")
    canonical_inputs = {
        "candidate_scope_sha256": digest(sorted((dict(row) for row in candidates), key=lambda row: row["candidate_id"])),
        "opportunities_sha256": digest(sorted((dict(row) for row in opportunities), key=lambda row: (row["candidate_id"], row["image_id"]))),
        "quality_predictions_sha256": digest(sorted((dict(row) for row in quality_predictions), key=lambda row: (row["candidate_id"], row["image_id"]))),
        "relevance_predictions_sha256": digest(sorted((dict(row) for row in relevance_predictions), key=lambda row: (row["candidate_id"], row["image_id"]))),
        "representativeness_predictions_sha256": digest(sorted((dict(row) for row in representativeness_predictions), key=lambda row: (row["candidate_id"], row["image_id"]))),
    }
    if any(input_hashes[key] != value for key, value in canonical_inputs.items()):
        raise D115SignalError("hash de input D115 no canónico")
    signal_maps = []
    for rows in (quality_predictions, relevance_predictions, representativeness_predictions):
        current = {}
        for row in rows:
            key = (row.get("candidate_id"), row.get("image_id"))
            if key in current:
                raise D115SignalError("señal duplicada")
            current[key] = row
        signal_maps.append(current)
    quality_by, relevance_by, representativeness_by = signal_maps
    diversity = duplicate_diversity_screen(opportunities, maximum_hamming=d115_policy["diversity"]["near_duplicate_maximum_hamming"])
    reserves = reserve_order(opportunities, diversity)
    annotations, attempts = [], []
    geometry_source_sha = input_hashes["opportunities_sha256"]
    for row in sorted(opportunities, key=lambda item: (item["candidate_id"], item["image_id"])):
        key = (row["candidate_id"], row["image_id"]); signals = {"technical_quality": quality_by.get(key), "stable_urban_relevance": relevance_by.get(key), "cell_representativeness": representativeness_by.get(key)}
        reasons=[]
        for dimension, signal in signals.items():
            if signal is None:
                reasons.append(f"{dimension}:missing")
            else:
                _validate_signal(signal, dimension, row["candidate_id"], row["image_id"], row["image_sha256"])
                if signal["decision"] != "PASS": reasons.append(f"{dimension}:{signal['decision'].lower()}")
        diversity_row = next(item for item in diversity if item["candidate_id"] == row["candidate_id"] and item["image_id"] == row["image_id"])
        geometry_label = row.get("geometry_compatibility", "supported" if row.get("inside_interior") else "limited")
        if geometry_label not in {"supported", "limited"}: reasons.append("geometry:not_passing")
        complete = not reasons
        attempts.append({"candidate_id":row["candidate_id"],"image_id":row["image_id"],"image_sha256":row["image_sha256"],"quality":signals["technical_quality"],"relevance":signals["stable_urban_relevance"],"representativeness":signals["cell_representativeness"],"diversity":diversity_row,"geometry":{"label":geometry_label,"source_sha256":geometry_source_sha},"eligible_for_projection":complete,"reason_codes":sorted(reasons)})
        if complete and projection_enabled:
            annotations.append({"candidate_id":row["candidate_id"],"image_id":row["image_id"],"image_sha256":row["image_sha256"],"technical_quality":signals["technical_quality"]["predicted_label"],"relevance":signals["stable_urban_relevance"]["predicted_label"],"representativeness":signals["cell_representativeness"]["predicted_label"],"geometry_compatibility":geometry_label,"final_decision":"accept","signal_source":"d115-s2a-complete-bundle-v1","source_sha256":digest({"signals":signals,"geometry_source_sha256":geometry_source_sha})})
    annotations=sorted(annotations,key=lambda row:(row["candidate_id"],row["image_id"]));d112_hashes={"candidate_scope_sha256":input_hashes["candidate_scope_sha256"],"opportunities_sha256":input_hashes["opportunities_sha256"],"annotations_sha256":digest(annotations),"policy_sha256":input_hashes["d112_policy_sha256"]}
    d112_result=select_mapillary_evidence_v2(candidates=candidates,opportunities=opportunities,annotations=annotations,policy=d112_policy,input_hashes=d112_hashes)
    by_candidate=defaultdict(list)
    for row in attempts:by_candidate[row["candidate_id"]].append(row)
    document={"schema_version":"1.0","contract_version":"d115-mapillary-s2a-result-v1","run_id":"","status":"completed_offline_not_integrated","inputs":dict(input_hashes),"protocol":{"gpu_used":False,"models_run":False,"network_used":False,"ground_truth_used":False,"query_text_used":False,"rank_input_used":False,"score_input_used":False,"ranking_modified":False,"projection_enabled":projection_enabled,"d112_core_modified":False},"records":[{"candidate_id":row["candidate_id"],"status":row["status"],"primary":row["primary"],"reason_codes":row["reason_codes"],"reserve_order":reserves.get(row["candidate_id"],[]),"attempted_opportunities":by_candidate.get(row["candidate_id"],[]),"ranking_effect":"none"} for row in d112_result["records"]],"summary":{**d112_result["summary"],"complete_signal_associations":len(annotations),"not_implemented_relevance":sum(row.get("decision")=="NOT_IMPLEMENTED" for row in relevance_predictions),"not_implemented_representativeness":sum(row.get("decision")=="NOT_IMPLEMENTED" for row in representativeness_predictions)},"d112_result_id":d112_result["selector_run_id"],"limitations":["metadata_cannot_prove_semantic_relevance","geometry_cannot_prove_representativeness","development_data_not_independent","sequence_diversity_is_proxy_not_complementarity"]}
    document["run_id"]="d115-s2a-sha256-"+digest({key:value for key,value in document.items() if key!="run_id"});return document
