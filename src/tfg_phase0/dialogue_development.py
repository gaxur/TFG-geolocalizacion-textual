"""Preparación y evaluación de la cohorte development DialogueVPR."""
from __future__ import annotations

import hashlib
import json
import os
import statistics
from pathlib import Path
from typing import Any, Mapping, Sequence

from .dialogue_multiquery import DialogueMultiqueryError, canonical
from .f4_evaluation import haversine_m

COHORT_CONTRACT = "dialogue-development-cohort-v1"
TURN_CONTRACT = "dialogue-development-turn-package-v1"
RESPONSE_CONTRACT = "dialogue-development-turn-response-v1"
AUTH_CONTRACT = "dialogue-development-execution-authorization-v1"
EVALUATION_CONTRACT = "dialogue-development-evaluation-v1"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def content_id(prefix: str, value: Mapping[str, Any], omitted: str) -> str:
    return prefix + hashlib.sha256(canonical({k: v for k, v in value.items() if k != omitted})).hexdigest()


def build_cohort(selection: Mapping[str, Any], annotations: Mapping[str, Any], assets: Mapping[str, Any]) -> dict[str, Any]:
    if selection.get("contract_version") != "dialogue-development-cohort-selection-v1":
        raise DialogueMultiqueryError("selección development incompatible")
    ids = selection["selected_query_ids"]
    if len(ids) != len(set(ids)) or not ids or any(not q.startswith("H") or not 1 <= int(q[1:]) <= 37 for q in ids):
        raise DialogueMultiqueryError("IDs fuera de H01-H37")
    if selection["selection_policy"] != {**selection["selection_policy"], "ground_truth_used": False, "ct2l_rankings_used": False, "vlm_outputs_used": False}:
        raise DialogueMultiqueryError("selección contaminada")
    by_query = {row["query_id"]: row for row in annotations["observations"]}
    asset_by_id = {row["image_id"]: row for row in assets["assets"] if row.get("role") == "reference_annotation_only"}
    rows = []
    for query_id in ids:
        source = by_query.get(query_id)
        if not source or source.get("lifecycle_status") != "frozen":
            raise DialogueMultiqueryError(f"anotación no congelada: {query_id}")
        image = source["reference_asset"]
        download = image["download"]
        asset = asset_by_id.get(image["image_id"])
        if not asset or asset.get("sha256") != download.get("sha256") or asset.get("status") != "downloaded":
            raise DialogueMultiqueryError(f"imagen no disponible o hash divergente: {query_id}")
        description = source["description"]["text_es"]
        rows.append({
            "query_id": query_id,
            "scene_stratum": selection["scene_strata"][query_id],
            "description_es": description,
            "description_sha256": hashlib.sha256(description.encode()).hexdigest(),
            "reference_image": {
                "image_id": image["image_id"],
                "logical_path": os.path.normpath(str(Path(selection["source_asset_manifest"]).parent / asset["logical_path"])),
                "sha256": asset["sha256"],
                "media_type": asset["media_type"],
                "source_page_url": asset["source_page_url"],
                "attribution": asset["attribution"],
                "license": asset["license"]
            }
        })
    document = {
        "schema_version": "1.0", "contract_version": COHORT_CONTRACT, "cohort_id": "", "status": "prepared_for_human_dialogue",
        "partition": "development", "query_order": ids, "queries": rows,
        "policy": {"maximum_questions": selection["maximum_questions"], "gallery_id": selection["gallery_id"], "future_questions_visible": False, "reviews_a_b_required": False},
        "provenance": {"selection_sha256": hashlib.sha256(canonical(selection)).hexdigest(), "annotations_sha256": hashlib.sha256(canonical(annotations)).hexdigest(), "asset_manifest_sha256": hashlib.sha256(canonical(assets)).hexdigest(), "rankings_used_for_selection": False, "ground_truth_used_for_selection": False, "h38_h61_opened": False}
    }
    document["cohort_id"] = content_id("dialogue-development-cohort-sha256-", document, "cohort_id")
    return document


def make_turn_package(cohort: Mapping[str, Any], session: Mapping[str, Any]) -> dict[str, Any]:
    query = next((row for row in cohort["queries"] if row["query_id"] == session["query_id"]), None)
    if query is None or session.get("status") != "awaiting_answer":
        raise DialogueMultiqueryError("sesión no espera una respuesta de esta cohorte")
    unanswered = [row for row in session["turns"] if row.get("answer") is None]
    if len(unanswered) != 1 or unanswered[0] is not session["turns"][-1]:
        raise DialogueMultiqueryError("debe existir exactamente una pregunta actual")
    turn = unanswered[0]
    package = {
        "schema_version": "1.0", "contract_version": TURN_CONTRACT, "package_id": "", "status": "awaiting_human_response",
        "cohort_id": cohort["cohort_id"], "query_id": query["query_id"], "turn_index": turn["index"],
        "description_es": query["description_es"], "description_sha256": query["description_sha256"],
        "reference_image": query["reference_image"],
        "question": turn["question"]["question"], "question_sha256": turn["question"]["question_sha256"],
        "intent_family": turn["question"]["feature"], "label": turn["question"]["label"],
        "input_ranking_sha256": turn["input_ranking_sha256"],
        "blinding": {"rankings_visible": False, "ground_truth_visible": False, "future_questions_visible": False, "coordinates_visible": False},
        "provenance": {"session_run_id": session["run_id"], "session_sha256": hashlib.sha256(canonical(session)).hexdigest()}
    }
    package["package_id"] = content_id("dialogue-development-turn-sha256-", package, "package_id")
    return package


def validate_response(package: Mapping[str, Any], response: Mapping[str, Any]) -> str:
    required = {"schema_version", "contract_version", "status", "package_id", "query_id", "turn_index", "respondent_pseudonym", "answer_literal", "answer_sha256", "answer_kind", "human_attested", "external_context_used", "submitted_at_utc"}
    if set(response) != required or response.get("contract_version") != RESPONSE_CONTRACT or response.get("status") != "submitted":
        raise DialogueMultiqueryError("respuesta development incompatible")
    answer = response["answer_literal"]
    expected = (package["package_id"], package["query_id"], package["turn_index"])
    actual = (response["package_id"], response["query_id"], response["turn_index"])
    if actual != expected or not response["respondent_pseudonym"].strip() or not answer.strip() or hashlib.sha256(answer.encode()).hexdigest() != response["answer_sha256"]:
        raise DialogueMultiqueryError("respuesta no corresponde al turno o hash divergente")
    if response["answer_kind"] not in {"affirmation", "negation", "unknown", "unobservable", "ambiguous", "stop"} or response["human_attested"] is not True or response["external_context_used"] is not False:
        raise DialogueMultiqueryError("respuesta no atestada o usa contexto externo")
    return answer


def validate_authorization(document: Mapping[str, Any], *, stage: str, plan_path: Path, runner_path: Path, output_root: Path, project_root: Path | None = None, query_id: str | None = None, action: str | None = None) -> None:
    if document.get("contract_version") != AUTH_CONTRACT or document.get("status") != "OPERATOR_AUTHORIZED" or document.get("approved") is not True or document.get("stage") != stage:
        raise DialogueMultiqueryError(f"autorización {stage} ausente o no aprobada")
    authorized_output = Path(document.get("output_root", ""))
    if not authorized_output.is_absolute():
        authorized_output = (project_root or Path.cwd()) / authorized_output
    if document.get("plan_sha256") != sha256_file(plan_path) or document.get("runner_sha256") != sha256_file(runner_path) or authorized_output.resolve() != output_root.resolve():
        raise DialogueMultiqueryError(f"autorización {stage} no corresponde al plan/runner/output")
    if document.get("h38_h61_permitted") is not False or document.get("vlm_permitted") is not False or document.get("automatic_retries") != 0:
        raise DialogueMultiqueryError(f"límites de autorización {stage} incompatibles")
    if query_id is not None and document.get("query_id") != query_id:
        raise DialogueMultiqueryError(f"autorización {stage} no corresponde a {query_id}")
    if action is not None and document.get("action") != action:
        raise DialogueMultiqueryError(f"autorización {stage} no corresponde a la acción {action}")
    if query_id is not None:
        expected = {
            "qwen3_8b": ("Qwen/Qwen3-8B", "b968826d9c46dd6066d109eabc6255188de91218", "d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570"),
            "ct2l": ("CrossText2Loc/NewYork-mixed-OSM", "6910d2747a94fbe985309bde60cd4732bcbbf50f", "d0c2f684ec838fa22dc7e607f0f1dc790468aef6df050cf472720756c26da47d"),
        }
        model_id, revision, artifact_sha256 = expected[stage]
        actual = (document.get("model_id"), document.get("model_revision"), document.get("model_artifact_sha256"))
        if actual != (model_id, revision, artifact_sha256) or document.get("maximum_model_loads") != 1 or document.get("maximum_calls") != 1:
            raise DialogueMultiqueryError(f"identidad o presupuesto {stage} incompatible")
        plan = __import__("json").loads(plan_path.read_text())
        worker_key = "qwen_worker_sha256" if stage == "qwen3_8b" else "ct2l_worker_sha256"
        if document.get("worker_sha256") != plan.get("runtime", {}).get(worker_key) or document.get("boundary_sha256") != plan.get("runtime", {}).get("boundary_sha256") or document.get("container_image_id") != plan.get("runtime", {}).get("container_image_id"):
            raise DialogueMultiqueryError(f"runtime autorizado {stage} divergente")
        if document.get("ground_truth_permitted") is not False or document.get("references_permitted") is not False or document.get("coordinates_permitted") is not False:
            raise DialogueMultiqueryError(f"autorización {stage} permite información de evaluación")
        if document.get("memory_policy") != plan.get("gates", {}).get("memory_policy") or document.get("memory_policy") != "stable-swap-v2":
            raise DialogueMultiqueryError(f"política de memoria {stage} incompatible")


def _ranking_metrics(ranking: Mapping[str, Any], reference: Mapping[str, Any], thresholds: Sequence[float]) -> dict[str, Any]:
    results = ranking["results"]
    distances = [haversine_m(reference["latitude"], reference["longitude"], row["latitude"], row["longitude"]) for row in results]
    candidate = reference.get("candidate_id")
    exact_rank = next((index for index, row in enumerate(results, 1) if candidate and row["candidate_id"] == candidate), None)
    return {
        "exact_rank": exact_rank,
        "recall_at_k": {str(k): (exact_rank <= k if exact_rank is not None else None) for k in (1, 5, 10)},
        "geo_recall_at_k": {str(k): {str(value): min(distances[:k]) <= value for value in thresholds} for k in (1, 5, 10)},
        "top1_distance_m": distances[0],
        "minimum_distance_at_k_m": {str(k): min(distances[:k]) for k in (1, 5, 10)},
        "reference_role": reference["reference_role"]
    }


def evaluate_frozen_trajectories(trajectories: Sequence[Mapping[str, Any]], references: Mapping[str, Mapping[str, Any]], *, thresholds: Sequence[float] = (50, 100)) -> dict[str, Any]:
    rows = []
    for trajectory in trajectories:
        if trajectory.get("status") != "completed" or trajectory.get("rankings_frozen_before_reference_access") is not True:
            raise DialogueMultiqueryError("trayectoria no congelada antes de abrir referencia")
        query_id = trajectory["query_id"]
        reference = references[query_id]
        previous = None
        for round_row in trajectory["rounds"]:
            metrics = _ranking_metrics(round_row["ranking"], reference, thresholds)
            ids = [item["candidate_id"] for item in round_row["ranking"]["results"][:10]]
            metrics.update({"query_id": query_id, "round": round_row["round"], "variant": round_row.get("variant", "en_cartographic"), "ranking_sha256": round_row["ranking_sha256"]})
            if previous is None:
                metrics["change_from_previous"] = None
                metrics["jaccard_at_10_from_previous"] = None
            else:
                left = set(previous["ids"]); right = set(ids)
                delta = metrics["top1_distance_m"] - previous["top1_distance_m"]
                metrics["change_from_previous"] = "improved" if delta < 0 else "worsened" if delta > 0 else "tied"
                metrics["jaccard_at_10_from_previous"] = len(left & right) / len(left | right)
                metrics["top1_distance_delta_m"] = delta
                metrics["reference_rank_delta"] = None if metrics["exact_rank"] is None or previous["exact_rank"] is None else metrics["exact_rank"] - previous["exact_rank"]
            rows.append(metrics)
            previous = {**metrics, "ids": ids}
    final_round = {query_id: max(row["round"] for row in rows if row["query_id"] == query_id) for query_id in {row["query_id"] for row in rows}}
    finals = [row for row in rows if row["round"] == final_round[row["query_id"]]]
    changes = [row for row in rows if row["change_from_previous"]]
    by_round = {}
    for round_index in sorted({row["round"] for row in rows}):
        selected = [row for row in rows if row["round"] == round_index]
        by_round[str(round_index)] = {
            "count": len(selected),
            "top1_distance_m_mean": statistics.fmean(row["top1_distance_m"] for row in selected),
            "minimum_top10_distance_m_mean": statistics.fmean(row["minimum_distance_at_k_m"]["10"] for row in selected),
            "recall_at_k": {str(k): (statistics.fmean(row["recall_at_k"][str(k)] for row in selected if row["recall_at_k"][str(k)] is not None) if any(row["recall_at_k"][str(k)] is not None for row in selected) else None) for k in (1, 5, 10)},
            "geo_recall_at_k": {str(k): {str(value): statistics.fmean(row["geo_recall_at_k"][str(k)][str(value)] for row in selected) for value in thresholds} for k in (1, 5, 10)}
        }
    aggregate = {
        "query_count": len({row["query_id"] for row in rows}), "final_round_count": len(finals),
        "by_round": by_round,
        "top1_distance_m": {"mean": statistics.fmean(row["top1_distance_m"] for row in finals) if finals else None, "median": statistics.median(row["top1_distance_m"] for row in finals) if finals else None},
        "round_transitions": {kind: sum(row["change_from_previous"] == kind for row in changes) for kind in ("improved", "worsened", "tied")},
        "mean_jaccard_at_10": statistics.fmean(row["jaccard_at_10_from_previous"] for row in changes) if changes else None
    }
    document = {"schema_version": "1.0", "contract_version": EVALUATION_CONTRACT, "evaluation_id": "", "status": "development_evaluated", "selection_rule": "all_predeclared_rounds_reported_no_gt_best_round_selection", "thresholds_m": list(thresholds), "per_query_round": rows, "aggregate": aggregate, "limitations": ["development_cohort", "mapillary_camera_proxy_unknown_accuracy", "not_independent_test"]}
    document["evaluation_id"] = content_id("dialogue-development-evaluation-sha256-", document, "evaluation_id")
    return document
