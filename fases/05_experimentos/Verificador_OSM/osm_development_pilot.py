"""Piloto geométrico de desarrollo sobre una proyección del MVP."""
from collections import Counter
from dataclasses import replace
from time import monotonic

from src.tfg_phase0.mapillary_visual_pilot import reject_ground_truth
from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy, score_verification
from src.tfg_phase0.osm_f53_adapter import ClaimDecision, PreparedEvidence, evidence_context_sha256
from src.tfg_phase0.osm_geometry_verifier import Claim, OSMSelector


def manual_evidence(refinement, annotation):
    """Verifica la vinculación literal de las anotaciones de desarrollo."""
    reject_ground_truth(annotation)
    if (annotation["source_kind"] != "manual_development"
            or annotation["context_sha256"] != evidence_context_sha256(refinement)):
        raise ValueError("La anotación manual corresponde a otro contexto")
    source = annotation["annotation_id"]
    observations = (refinement.original_description, *refinement.human_answers)
    decisions = []
    for row in annotation["claims"]:
        turn, start, end = row["turn"], *row["span"]
        literal = row["text"]
        if (type(turn) is not int or not 0 <= turn < len(observations)
                or not 0 <= start < end <= len(observations[turn])
                or observations[turn][start:end] != literal):
            raise ValueError("La afirmación no coincide con la observación literal")
        offset = sum(len(observation) + 1 for observation in observations[:turn])
        parameters = dict(row["geometry"])
        for key in ("target", "subject", "second_target"):
            if key in parameters:
                selector = dict(parameters[key])
                selector["any_tags"] = tuple(tuple(pair) for pair in selector.get("any_tags", ()))
                parameters[key] = OSMSelector(**selector)
        status = row["status"]
        if status not in ("eligible", "unverifiable"):
            raise ValueError("Estado de anotación manual inválido")
        claim = Claim(row["id"], literal, source, source_turn=turn,
                      source_span=(offset + start, offset + end), **parameters)
        if status == "eligible" and (claim.negated or claim.uncertain or claim.reference_frame != "none"):
            raise ValueError("Una afirmación ambigua o negativa debe permanecer neutral")
        decisions.append(ClaimDecision(claim.claim_id, status, row["reason"], turn, claim))
    return PreparedEvidence(evidence_context_sha256(refinement), source, tuple(decisions),
                            extraction=annotation)


def run_pilot(adapter, handoff, evidence, *, beta, minimum_coverage, contradiction_strength,
              explicit_contradiction_ids=()):
    """Construye la evidencia una vez y compara tres políticas sobre el mismo Top-50."""
    reject_ground_truth(handoff)
    if not 0 < beta <= 1 or not 0 < minimum_coverage <= 1 or not 0 <= contradiction_strength <= 1:
        raise ValueError("Parámetros de calibración OSM fuera de rango")
    weights = {row.claim_id: EvidenceWeight(1) for row in evidence.decisions if row.status == "eligible"}
    signed = dict(weights)
    if set(explicit_contradiction_ids) - signed.keys():
        raise ValueError("Las contradicciones deben vincularse a afirmaciones elegibles")
    for claim_id in explicit_contradiction_ids:
        signed[claim_id] = replace(weights[claim_id], contradiction_strength=contradiction_strength)
    policies = (
        ScoringPolicy("ct2l", weights, 0),
        ScoringPolicy("osm-positive", weights, beta, minimum_coverage, mode="positive"),
        ScoringPolicy("osm-explicit-contradictions", signed, beta, minimum_coverage),
    )
    start = monotonic()
    result = adapter.refine_dialogue_handoff(handoff, policies[0], evidence=evidence)
    verification = result.scored.verification
    verification_seconds = monotonic() - start
    baseline = verification.refinement_result.reserve_top_n
    candidates = {}
    for policy in policies:
        scored = result.scored if policy.beta_osm == 0 else score_verification(verification, policy)
        order = tuple(candidate_id for candidate_id in scored.candidate_order if candidate_id in baseline)
        candidates[policy.policy_id] = {
            "policy": policy, "order": order, "scores": scored.candidate_scores,
            "fallback": scored.fallback_reason,
            "promoted_into_top10": tuple(cid for cid in order[:10] if cid not in baseline[:10]),
            "dropped_from_top10": tuple(cid for cid in baseline[:10] if cid not in order[:10]),
        }
    return {
        "contract_version": "osm_development_pilot/v1", "provenance": result.dialogue_provenance,
        "cartography": result.cartography, "ground_truth_used": False, "geometry": verification,
        "evidence": evidence, "verification_seconds": verification_seconds,
        "evidence_status": dict(Counter(item.status for row in verification.candidates for item in row.evidence)),
        "arms": candidates,
    }
