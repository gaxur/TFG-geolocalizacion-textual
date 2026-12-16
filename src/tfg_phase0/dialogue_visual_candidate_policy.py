"""Gate experimental de evidencias genéricas sobre la agregación congelada."""


def require_distinctive_support(aggregate, claims):
    """Conserva el resultado original y neutraliza el apoyo meramente genérico."""
    specificity = {claim["claim_id"]: claim["specificity"] for claim in claims}
    rows = []
    suppressed = []
    for candidate in aggregate["candidates"]:
        supported = [item["claim_id"] for item in candidate["claims"] if item["state"] == "supported"]
        if candidate["positive_evidence"] and not any(specificity[key] == "distinctive" for key in supported):
            suppressed.append({"candidate_id": candidate["candidate_id"], "supporting_claim_ids": supported,
                               "positive_evidence_before": candidate["positive_evidence"]})
            candidate = {**candidate, "positive_evidence": 0.0}
        rows.append(candidate)
    return {**aggregate, "candidates": rows}, suppressed
