"""Contratos D111 para revisión bifásica y simulación CPU de evidencias."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Mapping


class D111ReviewError(ValueError):
    pass


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: Any) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def file_sha256(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def phase1_commitment(review: Mapping[str, Any]) -> str:
    payload = {key: value for key, value in review.items() if key != "phase1_commitment"}
    return "sha256:" + digest(payload)


def validate_phase1_review(review: Mapping[str, Any], fixture: Mapping[str, Any]) -> None:
    if review.get("contract_version") != "d111-mapillary-phase1-human-review-v1":
        raise D111ReviewError("contrato fase 1 inválido")
    if review.get("fixture_id") != fixture.get("fixture_id"):
        raise D111ReviewError("review fase 1 no corresponde al fixture")
    if review.get("status") != "locked" or not review.get("reviewer_pseudonym") or not review.get("locked_at_utc"):
        raise D111ReviewError("fase 1 no bloqueada por humano")
    forbidden = {"candidate_id", "image_id", "query_id", "rank", "quality_score", "latitude", "longitude", "distance", "heading", "sequence_id", "geometry"}
    if any(key in json.dumps(review, ensure_ascii=False).casefold() for key in forbidden):
        raise D111ReviewError("fase 1 contiene metadatos prohibidos")
    expected = {row["candidate_ref"]: {view["view_ref"] for view in row["views"]} for row in fixture["candidates"]}
    rows = review.get("records", [])
    if len(rows) != len(expected) or {row.get("candidate_ref") for row in rows} != set(expected):
        raise D111ReviewError("fase 1 no cubre los 18 candidatos")
    for row in rows:
        views = row.get("views", [])
        if {view.get("view_ref") for view in views} != expected[row["candidate_ref"]] or len(views) != len(expected[row["candidate_ref"]]):
            raise D111ReviewError("fase 1 no cubre exactamente las vistas")
        for view in views:
            if view.get("technical_quality") not in {"acceptable", "limited", "reject", "uncertain"}:
                raise D111ReviewError("calidad fase 1 pendiente")
            if view.get("relevance") not in {"relevant_stable_environment", "generic_but_usable", "irrelevant", "unverifiable"}:
                raise D111ReviewError("relevancia fase 1 pendiente")
            if view.get("representativeness") not in {"representative", "partially_representative", "not_representative", "unverifiable"}:
                raise D111ReviewError("representatividad fase 1 pendiente")
            if view.get("decision") not in {"accept", "reject", "review"}:
                raise D111ReviewError("decisión fase 1 pendiente")
            if view["decision"] in {"reject", "review"} and not view.get("reason_codes"):
                raise D111ReviewError("rechazo/review sin motivo")
        comparisons = row.get("complementarity", [])
        expected_pairs = max(0, len(views) - 1)
        if len(comparisons) != expected_pairs or any(item.get("assessment") not in {"adds_information", "redundant", "conflicts", "unverifiable"} for item in comparisons):
            raise D111ReviewError("complementariedad incompleta")
    if review.get("phase1_commitment") != phase1_commitment(review):
        raise D111ReviewError("compromiso fase 1 inválido")


def validate_phase2_review(review: Mapping[str, Any], fixture: Mapping[str, Any], phase1: Mapping[str, Any]) -> None:
    if review.get("contract_version") != "d111-mapillary-phase2-human-review-v1" or review.get("fixture_id") != fixture.get("fixture_id"):
        raise D111ReviewError("contrato/fixture fase 2 inválido")
    validate_phase1_review(phase1, fixture["phase1_fixture"])
    if review.get("phase1_commitment") != phase1["phase1_commitment"]:
        raise D111ReviewError("fase 2 no enlaza fase 1")
    if review.get("status") != "reviewed" or not review.get("reviewer_pseudonym") or not review.get("reviewed_at_utc"):
        raise D111ReviewError("fase 2 incompleta")
    expected = {row["candidate_ref"]: {view["view_ref"] for view in row["views"]} for row in fixture["candidates"]}
    phase1_by_view = {(row["candidate_ref"], view["view_ref"]): view for row in phase1["records"] for view in row["views"]}
    rows = review.get("records", [])
    if len(rows) != len(expected) or {row.get("candidate_ref") for row in rows} != set(expected):
        raise D111ReviewError("fase 2 no cubre candidatos")
    for row in rows:
        if {view.get("view_ref") for view in row.get("views", [])} != expected[row["candidate_ref"]]:
            raise D111ReviewError("fase 2 no cubre vistas")
        for view in row["views"]:
            if view.get("geometry_compatibility") not in {"supported", "limited", "unsupported", "unverifiable"}:
                raise D111ReviewError("geometría fase 2 pendiente")
            if view.get("final_decision") not in {"accept", "reject", "review"}:
                raise D111ReviewError("decisión final pendiente")
            if view.get("changed_after_geometry") and not view.get("change_justification_es"):
                raise D111ReviewError("cambio post-geometría sin justificación")
            changed = phase1_by_view[(row["candidate_ref"], view["view_ref"])]["decision"] != view["final_decision"]
            if view.get("changed_after_geometry") is not changed:
                raise D111ReviewError("flag de cambio post-geometría incoherente")
        if row.get("coverage_status") not in {"accepted_single_view", "accepted_multiview", "insufficient_visual_evidence"}:
            raise D111ReviewError("cobertura final pendiente")
        accepted = sum(view["final_decision"] == "accept" for view in row["views"])
        expected_status = "insufficient_visual_evidence" if accepted == 0 else "accepted_single_view" if accepted == 1 else "accepted_multiview"
        if row["coverage_status"] != expected_status:
            raise D111ReviewError(f"coverage_status incoherente para {row['candidate_ref']}: {accepted} vistas aceptadas requieren {expected_status}")


def simulate(package: Mapping[str, Any], phase2: Mapping[str, Any] | None = None) -> dict[str, Any]:
    human = phase2 is not None
    decisions = {}
    if human:
        for row in phase2["records"]:
            decisions[row["candidate_ref"]] = {view["view_ref"]: view["final_decision"] for view in row["views"]}
    rows = []
    for candidate in package["candidates"]:
        views = candidate["views"]
        original = next(view for view in views if view["role"] == "d109_original")
        eligible = [view for view in views if view["role"] == "alternative" and view["mechanical_eligible"]]
        if human:
            accepted = [view for view in views if decisions[candidate["candidate_ref"]][view["view_ref"]] == "accept"]
        else:
            accepted = eligible
        strategies = {
            "S0": {"selected_view_refs": [original["view_ref"]], "coverage_status": "historical_original"},
            "S1": {"selected_view_refs": [view["view_ref"] for view in accepted if view["strict_interior"]][:1]},
            "S2": {"selected_view_refs": [view["view_ref"] for view in accepted][:1]},
            "S3": {"selected_view_refs": [view["view_ref"] for view in accepted][:2]},
        }
        for name in ("S1", "S2", "S3"):
            strategies[name]["coverage_status"] = "accepted" if strategies[name]["selected_view_refs"] else "insufficient_visual_evidence"
        rows.append({"candidate_ref": candidate["candidate_ref"], "strategies": strategies})
    summary = {}
    for name in ("S0", "S1", "S2", "S3"):
        counts = [len(row["strategies"][name]["selected_view_refs"]) for row in rows]
        summary[name] = {
            "candidates_with_evidence": sum(value > 0 for value in counts),
            "candidates_insufficient": sum(value == 0 for value in counts),
            "selected_views": sum(counts),
            "estimated_visual_tokens_per_four_candidate_panel": 2816 if name in {"S0", "S1", "S2"} else 5632,
        }
    return {
        "schema_version": "1.0",
        "contract_version": "d111-selector-simulation-v1",
        "status": "human_reviewed" if human else "provisional_mechanical_no_human_acceptance",
        "human_review_used": human,
        "strategies": {
            "S0": "frozen_d109_original",
            "S1": "strict_interior_only",
            "S2": "strict_interior_else_unique_exterior_compatible",
            "S3": "up_to_two_complementary_views"
        },
        "summary": summary,
        "records": rows,
        "limitations": ["mechanical_results_are_not_human_acceptance"] if not human else [],
    }
