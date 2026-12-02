"""Cotejo por identidad de la recuperación exhaustiva y del vector textual."""

from collections import Counter
import math
from numbers import Real


CRITERIA = {
    "score_max_abs": 3e-6,
    "score_mean_abs": 5e-7,
    "relative_score_floor": 1e-3,
    "text_unit_norm_atol": 1e-6,
    "reconstructed_text_max_abs": 2e-5,
    "reconstructed_text_l2_error": 2e-4,
    "rank_max_displacement": 2,
    "rank_max_inverted_reference_gap": 1e-6,
    "ordered_top": [1, 10, 50],
}


def ranking(rows, ids):
    scores = {}
    order = []
    for index, row in enumerate(rows, 1):
        candidate, score = row["candidate_id"], row["cosine_similarity"]
        if (row["rank"] != index or candidate in scores or isinstance(score, bool)
                or not isinstance(score, Real) or not math.isfinite(score) or abs(score) > 1):
            raise ValueError(f"Fila de ranking inválida: {index}")
        scores[candidate] = score
        order.append(candidate)
    if set(scores) != set(ids) or order != sorted(ids, key=lambda key: (-scores[key], key)):
        raise ValueError("Universo, orden exhaustivo o desempate por ID divergente")
    return scores, order


def recover_reference(matrix, ids, historical):
    """Estima el vector de cosenos a partir de la matriz visual y los scores FP32."""
    import numpy as np

    scores, _ = ranking(historical, ids)
    visual = matrix.astype(np.float64)
    observed = np.asarray([scores[key] for key in ids], dtype=np.float64)
    vector, _, rank, singular_values = np.linalg.lstsq(visual, observed, rcond=None)
    residual = visual @ vector - observed
    unit_roundoff = np.finfo(np.float32).eps / 2
    gamma = visual.shape[1] * unit_roundoff / (1 - visual.shape[1] * unit_roundoff)
    if rank != visual.shape[1] or not np.isfinite(vector).all():
        raise ValueError("El vector histórico no es identificable en la galería sellada")
    norm = float(np.linalg.norm(vector))
    if abs(norm - 1) > CRITERIA["text_unit_norm_atol"] or np.max(np.abs(residual)) > 1e-7:
        raise ValueError("La proyección histórica no satisface el diagnóstico FP32")
    return {"method": "least_squares_fp64_from_archived_fp32_cosines", "direct_vector_available": False,
            "vector": vector.tolist(), "l2_norm": norm, "rank": int(rank),
            "condition_number": float(singular_values[0] / singular_values[-1]),
            "residual_max_abs": float(np.max(np.abs(residual))),
            "residual_mean_abs": float(np.mean(np.abs(residual))),
            "worst_case_fp32_dot_error_bound_l2": float(
                gamma * np.linalg.norm(np.linalg.norm(visual, axis=1)) / singular_values[-1])}


def compare(historical, candidate, ids, estimate, vector, criteria):
    import numpy as np

    before, before_order = ranking(historical, ids)
    after, after_order = ranking(candidate, ids)
    if not ids:
        raise ValueError("La galería está vacía")
    old_pos = {key: i for i, key in enumerate(before_order, 1)}
    new_pos = {key: i for i, key in enumerate(after_order, 1)}
    diffs = [abs(after[key] - before[key]) for key in ids]
    relative = [abs(after[key] - before[key]) / abs(before[key]) for key in ids
                if abs(before[key]) >= criteria["relative_score_floor"]]
    changes = [{"candidate_id": key, "historical_rank": old_pos[key], "candidate_rank": new_pos[key],
                "historical_score": before[key], "candidate_score": after[key],
                "score_abs_error": abs(after[key] - before[key])} for key in before_order]
    promoted = [row for row in changes if row["candidate_rank"] < row["historical_rank"]]
    degraded = [row for row in changes if row["candidate_rank"] > row["historical_rank"]]
    inversions, largest_gap = 0, 0.0
    for i, lower in enumerate(before_order):
        for higher in before_order[:i]:
            if new_pos[higher] > new_pos[lower]:
                inversions += 1
                largest_gap = max(largest_gap, before[higher] - before[lower])
    top = {}
    for k in criteria["ordered_top"]:
        left, right = before_order[:k], after_order[:k]
        shared = set(left) & set(right)
        top[str(k)] = {"ordered_equal": left == right, "jaccard": len(shared) / len(set(left) | set(right)),
                       "entered": [key for key in right if key not in shared],
                       "left": [key for key in left if key not in shared]}
    proposed = np.asarray(vector, dtype=np.float32)
    reconstructed = np.asarray(estimate["vector"], dtype=np.float64)
    if proposed.shape != (768,) or reconstructed.shape != (768,) or not np.isfinite(proposed).all():
        raise ValueError("Forma o componentes del vector textual incompatibles")
    delta = proposed.astype(np.float64) - reconstructed
    l2_norm = float(np.linalg.norm(proposed.astype(np.float64)))
    vector_error = {"candidate_l2_norm": l2_norm, "historical_estimate_l2_norm": estimate["l2_norm"],
                    "norm_abs_difference": abs(l2_norm - estimate["l2_norm"]),
                    "max_abs_difference": float(np.max(np.abs(delta))),
                    "l2_error": float(np.linalg.norm(delta)), "historical_exact_equality": None}
    max_shift = max(abs(new_pos[key] - old_pos[key]) for key in ids)
    mean_abs = math.fsum(diffs) / len(ids)
    conditions = {
        "all_candidates": len(changes) == len(ids),
        "score_max_abs": max(diffs) <= criteria["score_max_abs"],
        "score_mean_abs": mean_abs <= criteria["score_mean_abs"],
        "top_order": all(row["ordered_equal"] for row in top.values()),
        "full_order_displacement": max_shift <= criteria["rank_max_displacement"],
        "full_order_inversion_margin": largest_gap <= criteria["rank_max_inverted_reference_gap"],
        "text_unit_norm": abs(l2_norm - 1) <= criteria["text_unit_norm_atol"],
        "reconstructed_text_max_abs": vector_error["max_abs_difference"] <= criteria["reconstructed_text_max_abs"],
        "reconstructed_text_l2_error": vector_error["l2_error"] <= criteria["reconstructed_text_l2_error"],
    }
    historical_fp32 = np.asarray([before[key] for key in ids], dtype="<f4")
    candidate_fp32 = np.asarray([after[key] for key in ids], dtype="<f4")
    return {"status": "EQUIVALENT" if all(conditions.values()) else "DIVERGENT",
            "conditions": conditions, "candidate_count": len(ids), "top": top, "text_embedding": vector_error,
            "scores": {"exact_fp32": historical_fp32.tobytes() == candidate_fp32.tobytes(),
                       "max_abs": max(diffs), "mean_abs": mean_abs, "relative_count": len(relative),
                       "max_relative": max(relative, default=None),
                       "mean_relative": math.fsum(relative) / len(relative) if relative else None},
            "full_order": {"exact": before_order == after_order, "inversions": inversions,
                           "max_displacement": max_shift, "max_inverted_reference_gap": largest_gap,
                           "promoted": promoted, "degraded": degraded},
            "ties": {"policy": "candidate_id_ascending", "historical_groups": sum(
                         count > 1 for count in Counter(before.values()).values()),
                     "candidate_groups": sum(count > 1 for count in Counter(after.values()).values())},
            "candidate_comparison": changes}
