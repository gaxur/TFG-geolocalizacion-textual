"""Selector Mapillary S2 offline, candidato-céntrico y sin efecto sobre CT2L."""

from __future__ import annotations

import hashlib
import heapq
import json
import math
from typing import Any, Mapping, Sequence


POLICY_CONTRACT = "mapillary-evidence-selector-v2-policy-v1"
RESULT_CONTRACT = "mapillary-evidence-selector-v2-result-v1"
FORBIDDEN_KEYS = {
    "rank", "ct2l_rank", "score", "ct2l_score", "cosine_similarity",
    "ground_truth", "reference_latitude", "reference_longitude", "query_text",
    "description", "description_es",
}


class MapillaryEvidenceSelectorV2Error(ValueError):
    pass


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def reject_forbidden(value: Any, path: str = "input") -> None:
    if isinstance(value, Mapping):
        for key, item in value.items():
            if str(key).casefold() in FORBIDDEN_KEYS:
                raise MapillaryEvidenceSelectorV2Error(f"campo prohibido en {path}: {key}")
            reject_forbidden(item, f"{path}.{key}")
    elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        for index, item in enumerate(value):
            reject_forbidden(item, f"{path}[{index}]")


def validate_policy(policy: Mapping[str, Any]) -> None:
    if policy.get("contract_version") != POLICY_CONTRACT or policy.get("status") != "frozen_offline_development_not_integrated":
        raise MapillaryEvidenceSelectorV2Error("policy D112 incompatible")
    if policy.get("enabled") is not True:
        raise MapillaryEvidenceSelectorV2Error("policy D112 deshabilitada")
    scope, primary = policy.get("scope", {}), policy.get("primary", {})
    if scope.get("cell_size_m") != 50.0 or not 0 < scope.get("inventory_maximum_surface_distance_m", 0) <= 100:
        raise MapillaryEvidenceSelectorV2Error("scope geométrico inválido")
    guard = primary.get("exterior_maximum_surface_distance_m")
    if not isinstance(guard, (int, float)) or not math.isfinite(guard) or not 0 < guard <= scope["inventory_maximum_surface_distance_m"]:
        raise MapillaryEvidenceSelectorV2Error("development guard inválido")
    if "development_guard" not in primary.get("exterior_guard_status", ""):
        raise MapillaryEvidenceSelectorV2Error("guard exterior no identificado como development")
    required_primary = {
        "strict_interior_first": True, "boundary_is_interior": False,
        "exterior_fallback_enabled": True, "exterior_requires_spatially_unique": True,
        "exterior_requires_heading_or_panoramic": True,
        "exterior_requires_zero_automatic_warnings": True,
    }
    if any(primary.get(key) is not expected for key, expected in required_primary.items()):
        raise MapillaryEvidenceSelectorV2Error("jerarquía S2 incompatible")
    signals = policy.get("verified_signals", {})
    if signals.get("technical_quality_required") != "acceptable" or signals.get("representativeness_required") != "representative" or signals.get("final_decision_required") != "accept" or signals.get("missing_signal") != "ineligible":
        raise MapillaryEvidenceSelectorV2Error("gates verificados inválidos")
    if policy.get("global_assignment") != {"image_capacity": 1, "physical_identity": "image_sha256", "objective": "maximum_coverage_then_minimum_aggregate_priority_v1"}:
        raise MapillaryEvidenceSelectorV2Error("matching global inválido")
    second = policy.get("second_view", {})
    if second.get("enabled") is not False or second.get("maximum_views_per_candidate") != 2:
        raise MapillaryEvidenceSelectorV2Error("segunda vista debe permanecer deshabilitada")
    if policy.get("ranking") != {"rank_input_allowed": False, "score_input_allowed": False, "modification_allowed": False}:
        raise MapillaryEvidenceSelectorV2Error("policy puede afectar ranking")
    execution = policy.get("execution", {})
    if execution.get("offline_only") is not True or any(execution.get(key) is not False for key in ("network_allowed", "downloads_allowed", "ground_truth_allowed", "query_text_allowed", "models_allowed", "pixels_opened_by_selector")):
        raise MapillaryEvidenceSelectorV2Error("ejecución D112 no es offline segura")


def _validate_inputs(candidates: Sequence[Mapping[str, Any]], opportunities: Sequence[Mapping[str, Any]], annotations: Sequence[Mapping[str, Any]]) -> tuple[list[str], dict[tuple[str, str], Mapping[str, Any]]]:
    reject_forbidden(candidates, "candidates"); reject_forbidden(opportunities, "opportunities"); reject_forbidden(annotations, "annotations")
    candidate_ids = sorted(str(row.get("candidate_id", "")) for row in candidates)
    if not candidate_ids or any(not value for value in candidate_ids) or len(candidate_ids) != len(set(candidate_ids)):
        raise MapillaryEvidenceSelectorV2Error("candidatos vacíos o duplicados")
    candidate_set = set(candidate_ids); opportunity_keys = []
    for row in opportunities:
        required = {"candidate_id", "image_id", "image_sha256", "inside_interior", "on_boundary", "position_relation", "classification", "ambiguity_status", "surface_distance_m", "center_distance_m", "fov_basis", "circular_difference_degrees", "automatic_warnings", "quality_score", "source_pixels", "sequence_id"}
        if not required <= set(row) or row["candidate_id"] not in candidate_set or not isinstance(row["image_id"], str) or len(row["image_sha256"]) != 64:
            raise MapillaryEvidenceSelectorV2Error("oportunidad incompleta")
        if any(not isinstance(row[key], (int, float)) or not math.isfinite(row[key]) or row[key] < 0 for key in ("surface_distance_m", "center_distance_m", "source_pixels")):
            raise MapillaryEvidenceSelectorV2Error("métrica de oportunidad inválida")
        opportunity_keys.append((row["candidate_id"], row["image_id"]))
    if len(opportunity_keys) != len(set(opportunity_keys)):
        raise MapillaryEvidenceSelectorV2Error("oportunidad duplicada")
    annotations_by_key = {}
    for row in annotations:
        key = (row.get("candidate_id"), row.get("image_id"))
        required = {"candidate_id", "image_id", "image_sha256", "technical_quality", "relevance", "representativeness", "geometry_compatibility", "final_decision", "signal_source", "source_sha256"}
        if not required <= set(row) or key in annotations_by_key or row.get("candidate_id") not in candidate_set or len(str(row.get("source_sha256", ""))) != 64:
            raise MapillaryEvidenceSelectorV2Error("anotación inválida o duplicada")
        annotations_by_key[key] = row
    sha_by_image = {}
    for row in opportunities:
        previous = sha_by_image.setdefault(row["image_id"], row["image_sha256"])
        if previous != row["image_sha256"]:
            raise MapillaryEvidenceSelectorV2Error("mismo image_id con hashes divergentes")
        annotation = annotations_by_key.get((row["candidate_id"], row["image_id"]))
        if annotation and annotation["image_sha256"] != row["image_sha256"]:
            raise MapillaryEvidenceSelectorV2Error("anotación no corresponde a bytes de imagen")
    return candidate_ids, annotations_by_key


def _eligibility(row: Mapping[str, Any], annotation: Mapping[str, Any] | None, policy: Mapping[str, Any]) -> tuple[bool, str | None, list[str]]:
    reasons = []
    if annotation is None:
        return False, None, ["missing_required_annotation"]
    signals = policy["verified_signals"]
    if annotation["final_decision"] != signals["final_decision_required"]: reasons.append("final_decision_not_accept")
    if annotation["technical_quality"] != signals["technical_quality_required"]: reasons.append("technical_quality_not_accepted")
    if annotation["relevance"] not in signals["relevance_priority"]: reasons.append("relevance_not_accepted")
    if annotation["representativeness"] != signals["representativeness_required"]: reasons.append("representativeness_not_accepted")
    if annotation["geometry_compatibility"] not in signals["geometry_compatibility_priority"]: reasons.append("geometry_compatibility_not_accepted")
    if not annotation.get("signal_source") or len(annotation.get("source_sha256", "")) != 64: reasons.append("signal_provenance_missing")
    if reasons: return False, None, sorted(set(reasons))
    if row["inside_interior"] is True and row["on_boundary"] is False:
        return True, "strict_interior", []
    if row["on_boundary"]:
        return False, None, ["only_boundary_view"]
    primary = policy["primary"]
    if row["position_relation"] != "outside" or row["classification"] != "camera_outside_view_compatible": reasons.append("exterior_geometry_incompatible")
    if primary["exterior_requires_spatially_unique"] and row["ambiguity_status"] != "spatially_unique": reasons.append("only_ambiguous_exterior_view")
    if row["surface_distance_m"] > primary["exterior_maximum_surface_distance_m"]: reasons.append("exterior_distance_guard_failed")
    panoramic = row["fov_basis"] == "omnidirectional_camera_type"
    angle = row.get("circular_difference_degrees")
    if primary["exterior_requires_heading_or_panoramic"] and not panoramic and angle is None: reasons.append("exterior_orientation_missing")
    if not panoramic and angle is not None and angle > primary["exterior_maximum_angular_difference_degrees"]: reasons.append("exterior_orientation_failed")
    if primary["exterior_requires_zero_automatic_warnings"] and row["automatic_warnings"]: reasons.append("exterior_technical_warning")
    return (False, None, sorted(set(reasons))) if reasons else (True, "proxy_external", [])


def _priority(row: Mapping[str, Any], annotation: Mapping[str, Any], role: str, policy: Mapping[str, Any]) -> tuple[Any, ...]:
    relevance = policy["verified_signals"]["relevance_priority"].index(annotation["relevance"])
    geometry = policy["verified_signals"]["geometry_compatibility_priority"].index(annotation["geometry_compatibility"])
    quality_score = row["quality_score"] if isinstance(row["quality_score"], (int, float)) and math.isfinite(row["quality_score"]) else -1.0
    return (
        0 if role == "strict_interior" else 1,
        relevance,
        geometry,
        len(row["automatic_warnings"]),
        round(row["surface_distance_m"], 6),
        round(row["center_distance_m"], 6),
        -int(row["source_pixels"]),
        -quality_score,
        row["image_id"],
    )


class _FlowEdge:
    __slots__ = ("to", "rev", "capacity", "cost", "payload")
    def __init__(self, to: int, rev: int, capacity: int, cost: int, payload: Any = None):
        self.to, self.rev, self.capacity, self.cost, self.payload = to, rev, capacity, cost, payload


def _add_edge(graph: list[list[_FlowEdge]], left: int, right: int, capacity: int, cost: int, payload: Any = None) -> None:
    graph[left].append(_FlowEdge(right, len(graph[right]), capacity, cost, payload))
    graph[right].append(_FlowEdge(left, len(graph[left]) - 1, 0, -cost, None))


def _global_match(candidate_ids: list[str], edges: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    physical_ids = sorted({row["image_sha256"] for row in edges})
    c_index, i_index = {value: index for index, value in enumerate(candidate_ids)}, {value: index for index, value in enumerate(physical_ids)}
    source, c_start, i_start, sink = 0, 1, 1 + len(candidate_ids), 1 + len(candidate_ids) + len(physical_ids)
    graph = [[] for _ in range(sink + 1)]
    for cid in candidate_ids: _add_edge(graph, source, c_start + c_index[cid], 1, 0)
    for iid in physical_ids: _add_edge(graph, i_start + i_index[iid], sink, 1, 0)
    ordered = sorted(edges, key=lambda row: (row["priority"], row["candidate_id"], row["image_id"]))
    for rank, row in enumerate(ordered):
        _add_edge(graph, c_start + c_index[row["candidate_id"]], i_start + i_index[row["image_sha256"]], 1, rank, row)
    potential = [0] * len(graph)
    while True:
        distance = [10**18] * len(graph); parent = [None] * len(graph); distance[source] = 0; queue = [(0, source)]
        while queue:
            current, node = heapq.heappop(queue)
            if current != distance[node]: continue
            for index, edge in enumerate(graph[node]):
                if edge.capacity <= 0: continue
                proposal = current + edge.cost + potential[node] - potential[edge.to]
                if proposal < distance[edge.to]: distance[edge.to], parent[edge.to] = proposal, (node, index); heapq.heappush(queue, (proposal, edge.to))
        if parent[sink] is None: break
        for index, value in enumerate(distance):
            if value < 10**18: potential[index] += value
        node = sink
        while node != source:
            previous, edge_index = parent[node]; edge = graph[previous][edge_index]
            edge.capacity -= 1; graph[node][edge.rev].capacity += 1; node = previous
    matched = {}
    for candidate_id in candidate_ids:
        node = c_start + c_index[candidate_id]
        selected = [edge.payload for edge in graph[node] if edge.payload is not None and edge.capacity == 0]
        if len(selected) > 1:
            raise MapillaryEvidenceSelectorV2Error("matching asignó varias primarias")
        if selected:
            matched[candidate_id] = selected[0]
    return matched


def select_mapillary_evidence_v2(*, candidates: Sequence[Mapping[str, Any]], opportunities: Sequence[Mapping[str, Any]], annotations: Sequence[Mapping[str, Any]], policy: Mapping[str, Any], input_hashes: Mapping[str, str]) -> dict[str, Any]:
    validate_policy(policy); candidate_ids, annotations_by_key = _validate_inputs(candidates, opportunities, annotations)
    if set(input_hashes) != {"candidate_scope_sha256", "opportunities_sha256", "annotations_sha256", "policy_sha256"} or any(len(value) != 64 for value in input_hashes.values()):
        raise MapillaryEvidenceSelectorV2Error("hashes de entrada incompletos")
    considered, eligible = [], []
    for row in sorted(opportunities, key=lambda item: (item["candidate_id"], item["image_id"])):
        annotation = annotations_by_key.get((row["candidate_id"], row["image_id"]))
        accepted, role, reasons = _eligibility(row, annotation, policy)
        record = {
            "candidate_id": row["candidate_id"], "image_id": row["image_id"], "image_sha256": row["image_sha256"],
            "geometry": {key: row[key] for key in ("inside_interior", "on_boundary", "position_relation", "classification", "ambiguity_status", "surface_distance_m", "center_distance_m", "fov_basis", "circular_difference_degrees")},
            "technical_screen": {"automatic_warnings": list(row["automatic_warnings"])},
            "verified_signals": None if annotation is None else {key: annotation[key] for key in ("technical_quality", "relevance", "representativeness", "geometry_compatibility", "final_decision", "signal_source", "source_sha256")},
            "eligible": accepted, "evidence_role": role, "reason_codes": reasons,
        }
        considered.append(record)
        if accepted:
            eligible.append({**dict(row), "annotation": annotation, "evidence_role": role, "priority": _priority(row, annotation, role, policy)})
    matched = _global_match(candidate_ids, eligible); records = []
    for candidate_id in candidate_ids:
        selected = matched.get(candidate_id); candidate_considered = [row for row in considered if row["candidate_id"] == candidate_id]
        if selected:
            records.append({"candidate_id": candidate_id, "status": "selected", "primary": {"image_id": selected["image_id"], "image_sha256": selected["image_sha256"], "evidence_role": selected["evidence_role"], "selection_reason": "global_s2_primary"}, "secondary": None, "reason_codes": [], "considered": candidate_considered, "ranking_effect": "none"})
        else:
            reasons = sorted({reason for row in candidate_considered for reason in row["reason_codes"]}) or ["no_candidate_views"]
            if any(row["eligible"] for row in candidate_considered): reasons = ["global_image_conflict"]
            records.append({"candidate_id": candidate_id, "status": "insufficient_visual_evidence", "primary": None, "secondary": None, "reason_codes": reasons, "considered": candidate_considered, "ranking_effect": "none"})
    selected_rows = [row for row in records if row["status"] == "selected"]
    document = {
        "schema_version": "1.0", "contract_version": RESULT_CONTRACT, "selector_run_id": "",
        "policy": {"policy_id": policy["policy_id"], "version": policy["version"], "policy_sha256": input_hashes["policy_sha256"], "exterior_development_guard_m": policy["primary"]["exterior_maximum_surface_distance_m"], "second_view_enabled": False},
        "inputs": dict(input_hashes),
        "protocol": {"offline": True, "ground_truth_used": False, "query_text_used": False, "rank_input_used": False, "ranking_score_used": False, "ranking_modified": False, "pixels_opened": False, "models_run": False, "network_used": False, "downloads": 0, "second_view_enabled": False},
        "records": records,
        "summary": {"candidates": len(records), "selected": len(selected_rows), "insufficient": len(records) - len(selected_rows), "strict_interior": sum(row["primary"]["evidence_role"] == "strict_interior" for row in selected_rows), "proxy_external": sum(row["primary"]["evidence_role"] == "proxy_external" for row in selected_rows), "secondary_views": 0},
        "limitations": ["verified_signals_are_external_not_automatically_inferred", "development_guard_not_universal", "geometric_compatibility_not_visibility", "second_view_disabled"],
    }
    document["selector_run_id"] = "mapillary-selector-v2-sha256-" + digest({key: value for key, value in document.items() if key != "selector_run_id"})
    return document
