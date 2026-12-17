#!/usr/bin/env python3
from __future__ import annotations

from importlib import import_module
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


from src.tfg_phase0.f4_evaluation import haversine_m

canonical_bytes = import_module("fases.04_integracion_ia.Modulos_comunes.topn_reserve").canonical_bytes


REQUESTED_KS = (1, 5, 10, 20, 50, 100, 200, 500)
THRESHOLDS = (50, 100)


from typing import Mapping

TopNPromotionError = import_module("fases.04_integracion_ia.Modulos_comunes.topn_promotion").TopNPromotionError


def evaluate_promotion(document: Mapping, *, reference_latitude: float, reference_longitude: float, reference_candidate_id: str | None=None, threshold_m: float=50) -> dict:
    if document.get('protocol', {}).get('ground_truth_used') is not False or not document.get('audit', {}).get('candidate_set_invariant_topn'):
        raise TopNPromotionError('artefacto no evaluable')
    baseline = document['baseline_results']
    by = {r['candidate_id']: r for r in baseline}
    base_ids = [r['candidate_id'] for r in baseline[:10]]
    final_ids = document['final_top10_candidate_ids']
    if len(final_ids) != 10 or not set(final_ids) <= {r['candidate_id'] for r in baseline}:
        raise TopNPromotionError('Top-10 final inválido')

    def metrics(ids):
        distances = [haversine_m(reference_latitude, reference_longitude, by[x]['latitude'], by[x]['longitude']) for x in ids]
        return {'top1_distance_m': distances[0], 'minimum_distance': {str(k): min(distances[:k]) for k in (1, 5, 10)}, 'geo_recall': {str(k): min(distances[:k]) <= threshold_m for k in (1, 5, 10)}, 'exact_recall': {str(k): reference_candidate_id in ids[:k] if reference_candidate_id else None for k in (1, 5, 10)}}
    base, final = (metrics(base_ids), metrics(final_ids))
    promoted = set(final_ids) - set(base_ids)
    displaced = set(base_ids) - set(final_ids)
    return {'baseline': base, 'experimental': final, 'transition': {'top1_distance_delta_m': final['top1_distance_m'] - base['top1_distance_m'], 'improved': final['top1_distance_m'] < base['top1_distance_m'], 'regressed': final['top1_distance_m'] > base['top1_distance_m'], 'promoted_candidate_ids': sorted(promoted), 'displaced_candidate_ids': sorted(displaced), 'relevant_promoted': reference_candidate_id in promoted if reference_candidate_id else None, 'relevant_displaced': reference_candidate_id in displaced if reference_candidate_id else None}, 'limitations': ['evaluation_only', 'parameters_not_selected_here']}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def recall(hits: int, total: int) -> dict:
    return {"hits": hits, "total": total, "value": hits / total if total else None}


def main() -> int:
    parser = argparse.ArgumentParser(description="Evalúa techo geográfico después del freeze.")
    parser.add_argument("--rankings", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rankings = json.loads(args.rankings.read_text(encoding="utf-8"))
    dataset = json.loads(args.dataset.read_text(encoding="utf-8"))
    references = {row["query_id"]: row["reference"] for row in dataset["observations"]}
    available_k = int(rankings["top_k"])
    ks = tuple(value for value in REQUESTED_KS if value <= available_k)
    rows = []
    for ranking in rankings["rows"]:
        reference = references[ranking["query_id"]]
        assignment = reference["assignments"][ranking["gallery_id"]]
        candidates = [
            {**candidate, "distance_m": haversine_m(reference["latitude"], reference["longitude"], candidate["latitude"], candidate["longitude"])}
            for candidate in ranking["results"]
        ]
        exact_rank = next((candidate["rank"] for candidate in candidates if assignment.get("status") == "assigned" and candidate["candidate_id"] == assignment.get("candidate_id")), None)
        metrics = {}
        for value in ks:
            subset = candidates[:value]
            minimum = min(candidate["distance_m"] for candidate in subset)
            metrics[str(value)] = {
                "minimum_distance_m": minimum,
                "exact_recall": exact_rank is not None and exact_rank <= value if assignment.get("status") == "assigned" else None,
                **{f"geo_{threshold}": minimum <= threshold for threshold in THRESHOLDS},
            }
        rows.append({"query_id": ranking["query_id"], "kind": ranking["kind"], "gallery_id": ranking["gallery_id"], "assignment_status": assignment.get("status"), "exact_rank": exact_rank, "metrics": metrics, "top1_distance_m": candidates[0]["distance_m"], "nearest_available_rank": min(candidates, key=lambda candidate: candidate["distance_m"])["rank"]})
    aggregates = []
    for gallery in ("madrid-25m", "madrid-50m"):
        for kind in ("es_original", "en_cartographic"):
            selected = [row for row in rows if row["gallery_id"] == gallery and row["kind"] == kind]
            exact = [row for row in selected if row["assignment_status"] == "assigned"]
            aggregates.append({
                "gallery_id": gallery,
                "kind": kind,
                "count": len(selected),
                "exact_count": len(exact),
                "exact_recall": {
                    str(value): recall(sum(row["metrics"][str(value)]["exact_recall"] for row in exact), len(exact))
                    for value in ks
                },
                "geo_recall": {
                    str(value): {
                        str(threshold): recall(
                            sum(row["metrics"][str(value)][f"geo_{threshold}"] for row in selected), len(selected)
                        )
                        for threshold in THRESHOLDS
                    }
                    for value in ks
                },
            })
    document = {
        "schema_version": "1.1",
        "contract_version": "h11-h25-topn-geographic-ceiling-v1",
        "inputs": {"rankings_sha256": sha256_file(args.rankings), "dataset_sha256": sha256_file(args.dataset)},
        "protocol": {"reference_kind": "google_link_coordinate_unknown_uncertainty", "official_f54_evaluation": False, "reference_loaded_only_by_evaluator": True, "rankings_frozen_before_reference": True, "available_top_k": available_k, "ks": list(ks), "unavailable_requested_ks": [value for value in REQUESTED_KS if value > available_k], "thresholds_m": list(THRESHOLDS)},
        "aggregates": aggregates,
        "rows": rows,
        "limitations": ["development_queries", "unknown_reference_uncertainty", "not_official_ground_truth", "ceiling_not_reranking_result", "cannot_infer_metrics_beyond_frozen_ranking_depth"],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(canonical_bytes(document) + b"\n")
    print(json.dumps({"rows": len(rows), "available_ks": ks, "aggregates": aggregates}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
