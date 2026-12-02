"""Opt-in experimental scoring over a verified, preserved Top-N."""

from dataclasses import dataclass
from math import fsum, isfinite
from typing import Any, Literal, Mapping

from .osm_geometry_verifier import Claim, Evidence, VerificationResult, VLMInput, _ranking_rows
from .structured_osm_reranking import normalize_text


@dataclass(frozen=True)
class EvidenceWeight:
    weight: float
    relevance: float = 1.0
    specificity: float = 1.0
    extraction_reliability: float = 1.0
    osm_reliability: float = 1.0
    discriminativeness: float = 1.0
    contradiction_strength: float = 0.0
    group: str | None = None
    preferred_distance_m: float | None = None
    decay_scale_m: float | None = None

    def __post_init__(self):
        for value in (self.weight, self.relevance, self.specificity, self.extraction_reliability,
                      self.osm_reliability, self.discriminativeness, self.contradiction_strength):
            if not isfinite(value) or not 0 <= value <= 1:
                raise ValueError("evidence factors must be in [0, 1]")
        ideal, scale = self.preferred_distance_m, self.decay_scale_m
        if (ideal is None) != (scale is None) or (
            ideal is not None and (not isfinite(ideal) or ideal < 0 or not isfinite(scale) or scale <= 0)
        ):
            raise ValueError("continuous support requires a non-negative distance and positive scale")

    @property
    def mass(self) -> float:
        return (self.weight * self.relevance * self.specificity * self.extraction_reliability
                * self.osm_reliability * self.discriminativeness)


@dataclass(frozen=True)
class ScoringPolicy:
    policy_id: str
    weights: Mapping[str, EvidenceWeight]
    beta_osm: float
    minimum_coverage: float = 0.0
    joint_weight: EvidenceWeight | None = None
    mode: Literal["positive", "signed"] = "signed"

    def __post_init__(self):
        if (not self.policy_id or not isfinite(self.beta_osm) or self.beta_osm < 0
                or not isfinite(self.minimum_coverage) or not 0 <= self.minimum_coverage <= 1
                or self.mode not in {"positive", "signed"}):
            raise ValueError("invalid OSM scoring policy")


@dataclass(frozen=True)
class Contribution:
    claim_id: str
    group: str
    status: str
    weight: float
    compatibility: float
    raw_value: float
    normalized_value: float
    reason: str


@dataclass(frozen=True)
class CandidateScore:
    candidate_id: str
    ct2l_original_score: float | None
    ct2l_original_rank: int | None
    dialogue_score: float | None
    dialogue_rank: int | None
    ct2l_normalized: float | None
    osm_score: float | None
    osm_support_score: float | None
    osm_contradiction_score: float | None
    osm_evidence_coverage: float | None
    contributions: tuple[Contribution, ...]
    combined_score: float | None
    reranked_position: int | None
    rank_delta: int | None
    osm_adjustment: float | None
    scoring_reason: str


@dataclass(frozen=True)
class ScoredVerification:
    verification: VerificationResult
    policy: ScoringPolicy
    candidate_scores: tuple[CandidateScore, ...]
    candidate_order: tuple[str, ...]
    denominator: float
    fallback_reason: str | None

    def to_vlm_input(
        self, visual_policy_ref: str,
        mapillary_evidence_by_candidate: Mapping[str, tuple[Mapping[str, Any], ...]],
    ) -> VLMInput:
        return VLMInput(
            self.verification, visual_policy_ref, mapillary_evidence_by_candidate,
            osm_candidate_order=self.candidate_order,
            osm_candidate_scores=self.candidate_scores,
            osm_scoring_policy=self.policy,
            osm_fallback_reason=self.fallback_reason,
            osm_score_denominator=self.denominator,
        )


def claim_signature(claim: Claim) -> str:
    subject, target, second = claim.subject, claim.target, claim.second_target
    def selector_key(selector):
        if selector is None:
            return None
        return selector.osm_ref, normalize_text(selector.name) if selector.name else None, tuple(sorted(set(selector.any_tags)))
    return repr((claim.kind, claim.relation, selector_key(subject), selector_key(target),
                 selector_key(second), claim.reference_frame, claim.negated, claim.uncertain,
                 claim.distance_range_m, claim.tolerance_m, claim.context_radius_m,
                 claim.minimum_streets, claim.expected_tag, claim.minimum_surroundings,
                 claim.maximum_angular_gap_deg))


def _support_strength(item: Evidence, rule: EvidenceWeight) -> float:
    ideal = rule.preferred_distance_m
    minimum = item.minimum_distance_m
    if ideal is None or minimum is None:
        return 1.0
    attained = item.distance_sample_max_m if item.distance_sample_max_m is not None else minimum
    if item.claim.distance_range_m is not None:
        low, high = item.claim.distance_range_m
        minimum, attained = max(minimum, low), min(attained, high)
        if minimum > attained:
            return 0.0
    residual = max(minimum - ideal, ideal - attained, 0.0)
    return max(0.0, 1.0 - residual / rule.decay_scale_m)


def _value(status, rule, mode, strength):
    if status == "supported":
        return rule.mass * strength
    if status == "contradicted" and mode == "signed":
        return -rule.mass * rule.contradiction_strength
    return 0.0


def _contributions(candidate, policy, groups, denominator):
    rows = []
    for item in candidate.evidence:
        claim_id = item.claim.claim_id
        rule = policy.weights.get(claim_id)
        if rule is None or rule.mass == 0:
            continue
        strength = _support_strength(item, rule) if item.status == "supported" else 0.0
        rows.append((claim_id, groups[claim_id], item.status, rule.mass, strength,
                     _value(item.status, rule, policy.mode, strength), item.reason))
    if policy.joint_weight is not None and policy.joint_weight.mass:
        rule = policy.joint_weight
        joint = candidate.joint
        status = joint.status if joint is not None else "unverifiable"
        rows.append(("@joint", ("joint",), status, rule.mass, float(status == "supported"),
                     _value(status, rule, policy.mode, 1.0), joint.reason if joint else "joint_unavailable"))

    by_group = {}
    for index, row in enumerate(rows):
        by_group.setdefault(row[1], []).append(index)
    winners, conflicting = set(), set()
    covered = 0.0
    for indices in by_group.values():
        determinate = [i for i in indices if rows[i][2] in {"supported", "contradicted"}]
        if len({rows[i][2] for i in determinate}) > 1:
            conflicting.update(determinate)
        elif determinate:
            covered += max(rows[i][3] for i in determinate)
            winners.add(max(determinate, key=lambda i: (abs(rows[i][5]), rows[i][3])))

    contributions = []
    for i, (claim_id, group, status, mass, strength, value, reason) in enumerate(rows):
        if i in conflicting:
            reason = "conflicting_signs_in_group"
        elif i not in winners and status != "unverifiable":
            reason = "duplicate_or_correlated_evidence"
        selected = value if i in winners else 0.0
        contributions.append(Contribution(claim_id, str(group[1] if len(group) > 1 else group[0]),
                                          status, mass, strength, selected,
                                          selected / denominator if denominator else 0.0, reason))
    return tuple(contributions), min(1.0, covered / denominator) if denominator else None


def score_verification(verification: VerificationResult, policy: ScoringPolicy) -> ScoredVerification:
    """Keep rankings immutable and propose a stable order within the prior reserve slots."""
    refinement = verification.refinement_result
    prior = _ranking_rows(refinement.last_valid_ranking)
    original = _ranking_rows(refinement.original_ct2l_ranking) if refinement.original_ct2l_ranking is not None else {}
    prior_positions = {key: rank for rank, key in enumerate(prior, 1)}
    original_positions = {key: rank for rank, key in enumerate(original, 1)}
    reserved = set(refinement.reserve_top_n)
    groups, masses = {}, {}
    # A group and normalization denominator are identical for the whole query.
    if verification.candidates:
        for item in verification.candidates[0].evidence:
            claim_id = item.claim.claim_id
            rule = policy.weights.get(claim_id)
            if rule is not None:
                group = ("explicit", rule.group) if rule.group else ("predicate", claim_signature(item.claim))
                groups[claim_id] = group
                masses[group] = max(masses.get(group, 0.0), rule.mass)
    if policy.joint_weight is not None:
        masses[("joint",)] = policy.joint_weight.mass
    denominator = fsum(masses.values())

    cosine = {key: row["cosine_similarity"] for key, row in prior.items() if key in reserved}
    lo, hi = (min(cosine.values()), max(cosine.values())) if cosine else (0, 0)
    normalized = {key: (value - lo) / (hi - lo) if hi != lo else 0.5 for key, value in cosine.items()}

    metrics = {}
    for candidate in verification.candidates:
        contributions, coverage = _contributions(candidate, policy, groups, denominator)
        support = fsum(max(0.0, row.normalized_value) for row in contributions)
        contradiction = fsum(min(0.0, row.normalized_value) for row in contributions)
        value = support + contradiction
        applied = value if coverage is not None and coverage >= policy.minimum_coverage else 0.0
        metrics[candidate.candidate_id] = (contributions, coverage, support, contradiction, value, applied)

    adjustments = {key: policy.beta_osm * metrics[key][-1] for key in cosine}
    combined = {key: normalized[key] + adjustments[key] for key in cosine}
    order = tuple(prior)
    if reserved - prior.keys():
        fallback = "reserve_scores_missing_from_dialogue_ranking"
    elif not any(adjustments.values()):
        fallback = "no_effective_osm_signal"
    elif len(set(adjustments.values())) == 1:
        fallback = "uniform_osm_signal"
    else:
        fallback = None
        movable = set(cosine)
        updated = iter(sorted((key for key in order if key in movable), key=combined.__getitem__, reverse=True))
        order = tuple(next(updated) if key in movable else key for key in order)
    final_positions = {key: rank for rank, key in enumerate(order, 1)}
    scores = []
    for key in refinement.reserve_top_n:
        contributions, coverage, support, contradiction, value, _ = metrics[key]
        has_score = denominator != 0
        previous, final = prior_positions.get(key), final_positions.get(key)
        if fallback is not None:
            reason = fallback
        elif adjustments.get(key):
            reason = "osm_geometry_and_dialogue_scores"
        elif coverage is not None and coverage < policy.minimum_coverage:
            reason = "insufficient_evidence_coverage"
        elif previous != final:
            reason = "relative_movement_from_other_candidates"
        else:
            reason = "neutral_osm_contribution"
        scores.append(CandidateScore(
            key, original.get(key, {}).get("cosine_similarity"), original_positions.get(key),
            cosine.get(key), previous, normalized.get(key), value if has_score else None,
            support if has_score else None, contradiction if has_score else None, coverage,
            contributions, combined.get(key), final, previous - final if previous is not None else None,
            adjustments.get(key), reason,
        ))
    return ScoredVerification(verification, policy, tuple(scores), order, denominator, fallback)
