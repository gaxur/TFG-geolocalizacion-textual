"""Project already validated F5.3 observations onto the offline verifier."""

from dataclasses import asdict, dataclass, replace
from math import isfinite
import re
from typing import Any, Mapping

from .f5_geographic_extraction import (
    canonical_bytes, sha256_text, validate_extraction_semantics, validate_extraction_structure,
)
from .osm_candidate_scoring import claim_signature
from .literal_observer_location import SOURCE as OBSERVER_RULE_SOURCE, observer_clause
from .osm_geometry_verifier import Claim, OSMSelector, RefinementResult
from .structured_osm_reranking import normalize_text


@dataclass(frozen=True)
class F53Claims:
    source: str
    extraction: Mapping[str, Any]
    claims: tuple[Claim, ...]
    review_required: tuple[str, ...]


def observations_text(refinement: RefinementResult) -> str:
    return "\n".join((refinement.original_description, *refinement.human_answers))


def adapt_f53(
    refinement: RefinementResult, *, text: str, language: str,
    extraction: Mapping[str, Any], source: str,
    selectors: Mapping[str, OSMSelector], approved_dialogue_relations: frozenset[str] = frozenset(),
    protected_toponyms: tuple[str, ...] = (),
    distance_ranges_m: Mapping[str, tuple[float, float]] | None = None,
    between_widths_m: Mapping[str, float] | None = None,
    allow_literal_metric: bool = False,
) -> F53Claims:
    """Accept original or observations-only text, preserving literal spans and ambiguities."""
    if text not in {refinement.original_description, observations_text(refinement)}:
        raise ValueError("F5.3 source text differs from the authorized human observations")
    issues = validate_extraction_structure(extraction)
    if not any(issue["severity"] == "error" for issue in issues):
        issues.extend(validate_extraction_semantics(
            text, language, protected_toponyms, extraction, allow_literal_metric=allow_literal_metric,
        ))
    errors = [issue["code"] for issue in issues if issue["severity"] == "error"]
    if errors:
        raise ValueError("invalid F5.3 extraction: " + ", ".join(errors))

    entities = {row["entity_id"]: row for row in extraction["entities"]}
    ambiguous_relations = {ref for row in extraction["ambiguities"] for ref in row["relation_ids"]}
    ambiguous_entities = {ref for row in extraction["ambiguities"] for ref in row["entity_ids"]}
    unscoped_ambiguity = any(not row["entity_ids"] and not row["relation_ids"]
                             for row in extraction["ambiguities"])
    claims = []
    needs_review = []
    for relation in extraction["relations"]:
        claim_id = relation["relation_id"]
        subject = None if relation["subject"] == "observer" else relation["subject"]
        target, *extra = relation["object_ids"]
        second = extra[0] if extra else None
        participants = [key for key in (subject, target, second) if key is not None]
        evidence = relation["evidence"]
        uncertain = (
            unscoped_ambiguity or claim_id in ambiguous_relations
            or any(key in ambiguous_entities or key not in selectors or key not in entities
                   for key in participants)
            or evidence["support"] != "explicit"
            or (bool(refinement.human_answers) and (
                text == refinement.original_description or claim_id not in approved_dialogue_relations))
        )
        if uncertain:
            needs_review.append(claim_id)
        claims.append(Claim(
            claim_id=claim_id, text=evidence["text"], source=source, relation=relation["predicate"],
            target=selectors.get(target), subject=selectors.get(subject),
            second_target=selectors.get(second), target_entity=target, subject_entity=subject,
            second_entity=second, reference_frame=relation["reference_frame"],
            distance_range_m=(distance_ranges_m or {}).get(claim_id),
            tolerance_m=(between_widths_m or {}).get(claim_id), uncertain=uncertain,
            negated=relation["negated"] or any(entities[key]["negated"] for key in participants if key in entities),
            source_span=(evidence["span"]["start"], evidence["span"]["end"]),
        ))
    return F53Claims(source, extraction, tuple(claims), tuple(needs_review))


@dataclass(frozen=True)
class F53Review:
    reviewer: str
    payload_sha256: str
    accepted_ids: tuple[str, ...]
    replaces: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class ClaimDecision:
    claim_id: str
    status: str
    reason: str
    turn: int | None
    claim: Claim | None = None


@dataclass(frozen=True)
class PreparedEvidence:
    context_sha256: str
    source: str
    decisions: tuple[ClaimDecision, ...]
    issues: tuple[str, ...] = ()
    extraction: Mapping[str, Any] | None = None
    review: F53Review | None = None

    @property
    def claims(self) -> tuple[Claim, ...]:
        return tuple(
            row.claim if row.status == "eligible"
            else replace(row.claim, uncertain=True, distance_range_m=None, tolerance_m=None)
            for row in self.decisions
            if row.claim is not None and row.status in {"eligible", "unverifiable"}
        )


def _digest(value: Any) -> str:
    return sha256_text(canonical_bytes(value).decode("utf-8"))


def evidence_context_sha256(refinement: RefinementResult) -> str:
    return _digest((refinement.final_stage, refinement.original_description,
                    refinement.human_questions, refinement.human_answers,
                    refinement.reviewed_text_blocks))


def review_payload_sha256(
    refinement: RefinementResult, text: str, language: str, extraction: Mapping[str, Any],
    selectors: Mapping[str, OSMSelector], *,
    distance_ranges_m: Mapping[str, tuple[float, float]] | None = None,
    between_widths_m: Mapping[str, float] | None = None,
    protected_toponyms: tuple[str, ...] = (),
) -> str:
    return _digest({
        "context": evidence_context_sha256(refinement), "text": text,
        "language": language, "extraction": extraction,
        "selectors": {key: asdict(selector) for key, selector in selectors.items()},
        "distances": distance_ranges_m or {}, "between": between_widths_m or {},
        "toponyms": protected_toponyms,
    })


def _turn_spans(refinement: RefinementResult, text: str):
    blocks = (refinement.original_description,)
    if text != refinement.original_description:
        blocks += refinement.human_answers
    start = 0
    for turn, block in enumerate(blocks):
        end = start + len(block)
        yield turn, start, end, block
        start = end + 1


def _scope(span, blocks):
    start, end = span
    for turn, left, right, block in blocks:
        if left <= start < end <= right:
            # Keep cues in the same sentence and avoid splitting a decimal point.
            sentences = tuple(re.finditer(r"(?:[^.!?\n]|\.(?=\d))+[.!?]?", block))
            sentence = next((part.group() for part in sentences
                             if part.start() <= start - left < end - left <= part.end()), block)
            return turn, normalize_text(sentence)
    return None, ""


_CUES = {
    "near": r"cerca|proxim[oa]|near|close",
    "next_to": r"junto|al lado|next to|beside|adjacent",
    "inside": r"dentro|en el interior|inside|within",
    "between": r"entre|between",
    "intersects": r"interseccion|intersecta|cruza|intersects|crosses",
}
_UNCERTAIN = re.compile(r"\b(?:creo|parece|quiza|quizas|podria|tal vez|no se si|no puedo|no veo|no lo veo|"
                        r"think|seems|perhaps|maybe|could|might|cannot|not sure|can t|don t see)\b")
_CORRECTION = re.compile(r"\b(?:me corrijo|corrijo|rectifico|quise decir|antes dije|en realidad|no .+ sino|"
                         r"i correct|i meant|i previously said|not .+ but)\b")
_NEGATED = re.compile(r"\b(?:no|sin|nunca|ningun[oa]?|not|without|never|none)\b")
_METRIC = re.compile(r"\b(\d+(?:[.,]\d+)?)\s*(m|metros?|km|kil[oó]metros?|meters?|metres?)\b")
_RULE = re.compile(r"Estoy (?P<relation>dentro de|fuera de|cerca de) un (?P<object>parque|jardín)\.?",
                   flags=re.IGNORECASE)
_RULE_PREDICATES = {"dentro de": "inside", "fuera de": "outside", "cerca de": "near"}


def prepare_literal_evidence(refinement: RefinementResult) -> PreparedEvidence:
    """Zero-inference baseline for a deliberately literal, single E0 observation."""
    source = "deterministic-es/v1"
    text = refinement.original_description
    match = _RULE.fullmatch(text.strip()) if refinement.final_stage == "E0" and not refinement.human_answers else None
    decisions = ()
    if match:
        relation = _RULE_PREDICATES[match["relation"].casefold()]
        target = OSMSelector(any_tags=(("leisure", "park" if match["object"].casefold() == "parque" else "garden"),))
        claim = Claim("literal-r1", text.strip(), source, relation, target, target_entity="literal-e1",
                      source_span=(len(text) - len(text.lstrip()), len(text.rstrip())), source_turn=0)
        reason = {"near": "distance_requires_calibrated_policy", "outside": "explicit_osm_identity_required"}.get(
            relation, "literal_rule")
        status = "eligible" if relation == "inside" else "unverifiable"
        decisions = (ClaimDecision(claim.claim_id, status, reason, 0, claim),)
    return PreparedEvidence(evidence_context_sha256(refinement), source, decisions)


def prepare_reviewed_f53(
    refinement: RefinementResult, *, text: str, language: str,
    extraction: Mapping[str, Any], source: str, selectors: Mapping[str, OSMSelector],
    review: F53Review | None = None, protected_toponyms: tuple[str, ...] = (),
    distance_ranges_m: Mapping[str, tuple[float, float]] | None = None,
    between_widths_m: Mapping[str, float] | None = None,
) -> PreparedEvidence:
    """Keep rejected or superseded claims in the audit, outside geometry and scoring."""
    context = evidence_context_sha256(refinement)
    try:
        payload = review_payload_sha256(
            refinement, text, language, extraction, selectors, distance_ranges_m=distance_ranges_m,
            between_widths_m=between_widths_m, protected_toponyms=protected_toponyms,
        )
    except (ValueError, TypeError):
        return PreparedEvidence(context, source, (), ("non_serializable_f53_payload",))
    if review is not None and (not review.reviewer.strip() or review.payload_sha256 != payload):
        return PreparedEvidence(context, source, (), ("review_payload_mismatch",), extraction, review)
    accepted = frozenset(review.accepted_ids) if review else frozenset()
    try:
        adapted = adapt_f53(
            refinement, text=text, language=language, extraction=extraction, source=source,
            selectors=selectors, approved_dialogue_relations=accepted, protected_toponyms=protected_toponyms,
            distance_ranges_m=distance_ranges_m, between_widths_m=between_widths_m,
            allow_literal_metric=True,
        )
    except (ValueError, TypeError, KeyError) as error:
        return PreparedEvidence(context, source, (), (f"invalid_f53: {error}",), extraction, review)
    blocks = tuple(_turn_spans(refinement, text))
    entities = {row["entity_id"]: row for row in extraction["entities"]}
    decisions = {}
    for claim in adapted.claims:
        turn, sentence = _scope(claim.source_span, blocks)
        claim = replace(claim, source_turn=turn)
        refs = (claim.subject_entity, claim.target_entity, claim.second_entity)
        names_grounded = all(
            not entities[key]["name"]
            or f' {normalize_text(entities[key]["name"])} ' in
               f' {normalize_text(entities[key]["evidence"]["text"])} '
            for key in refs if key in entities
        )
        entity_scopes = tuple(_scope((row["evidence"]["span"]["start"], row["evidence"]["span"]["end"]), blocks)
                              for key in refs if (row := entities.get(key)) is not None)
        cue = _CUES.get(claim.relation)
        status, reason = "eligible", "reviewed_literal_claim"
        if turn is None or any(other is None for other, _ in entity_scopes) or not names_grounded:
            status, reason = "invalid", "ungrounded_literal_or_reference"
        elif claim.claim_id not in accepted or (refinement.human_answers and text != observations_text(refinement)):
            status, reason = "unverifiable", "semantic_review_required"
        elif claim.uncertain or any(_UNCERTAIN.search(scope) for scope in (sentence, *(v for _, v in entity_scopes))):
            status, reason = "unverifiable", "uncertainty_or_ambiguous_reference"
        elif claim.negated or any(_NEGATED.search(scope) for scope in (sentence, *(v for _, v in entity_scopes))):
            status, reason = "unverifiable", "negative_or_inability_kept_neutral"
        elif cue is None:
            status, reason = "unverifiable", "predicate_or_reference_frame_not_available"
        elif not (re.search(rf"\b(?:{cue})\b", normalize_text(claim.text))
                  or (source == OBSERVER_RULE_SOURCE and claim.relation == "inside" and observer_clause(claim.text))
                  or (claim.relation == "near" and _METRIC.search(claim.text.casefold()))):
            status, reason = "invalid", "relation_not_grounded_in_literal"
        elif claim.reference_frame in {"none", "unknown"}:
            claim = replace(claim, reference_frame="none")
            status, reason, claim = _metric_gate(claim, status, reason)
        else:
            status, reason = "unverifiable", "predicate_or_reference_frame_not_available"
        if status == "unverifiable":
            claim = replace(claim, uncertain=True)
        decisions[claim.claim_id] = ClaimDecision(claim.claim_id, status, reason, turn, claim)

    correction_turns = {turn for turn, _, _, block in blocks if turn and _CORRECTION.search(normalize_text(block))}
    # A literal denial of the same relation can be a correction without "me corrijo".
    for later in decisions.values():
        if (later.turn is None or not later.claim.negated or later.status == "invalid"
                or later.reason == "uncertainty_or_ambiguous_reference"):
            continue
        later_key = (later.claim.relation, later.claim.subject_entity, later.claim.target_entity,
                     later.claim.second_entity)
        for earlier in decisions.values():
            if earlier.turn is None or earlier.turn >= later.turn or earlier.claim.negated:
                continue
            earlier_key = (earlier.claim.relation, earlier.claim.subject_entity, earlier.claim.target_entity,
                           earlier.claim.second_entity)
            if earlier_key == later_key:
                correction_turns.add(later.turn)
                break
    replacements = review.replaces if review else ()
    invalid_replacement = bool(accepted - decisions.keys())
    replaced, handled = set(), set()
    for current_id, prior_id in replacements:
        current, prior = decisions.get(current_id), decisions.get(prior_id)
        if (current is None or prior is None or current_id not in accepted or current.turn not in correction_turns
                or prior.turn is None or current.turn <= prior.turn
                or current.status == "invalid" or prior_id in replaced):
            invalid_replacement = True
            break
        replaced.add(prior_id)
        handled.add(current.turn)
    if invalid_replacement or correction_turns - handled:
        decisions = {key: replace(row, status="unverifiable", reason="unresolved_correction_or_review",
                                  claim=replace(row.claim, uncertain=True))
                     if row.status == "eligible" else row for key, row in decisions.items()}
    else:
        for key in replaced:
            decisions[key] = replace(decisions[key], status="superseded", reason="reviewed_later_correction")

    signatures = set()
    for row in sorted(decisions.values(), key=lambda row: (
        row.turn if row.turn is not None else 4, row.claim.source_span[0],
    )):
        if row.status != "eligible":
            continue
        signature = claim_signature(row.claim)
        if signature in signatures:
            decisions[row.claim_id] = replace(row, status="duplicate", reason="same_active_constraint")
        signatures.add(signature)
    return PreparedEvidence(context, source, tuple(decisions.values()), extraction=extraction, review=review)


def _metric_gate(claim: Claim, status: str, reason: str) -> tuple[str, str, Claim]:
    metrics = tuple(_METRIC.finditer(claim.text.casefold()))
    limits = claim.distance_range_m
    if limits is not None:
        if (not isinstance(limits, (tuple, list)) or len(limits) != 2
                or not all(type(value) in (int, float) and isfinite(value) for value in limits)):
            return "invalid", "invalid_reviewed_distance_interval", claim
        low, high = limits
        if not 0 <= low <= high:
            return "invalid", "invalid_reviewed_distance_interval", claim
    if metrics:
        if len(metrics) != 1 or claim.relation not in {"near", "next_to"} or limits is None:
            return "unverifiable", "numeric_distance_requires_reviewed_interval", claim
        value = float(metrics[0][1].replace(",", "."))
        if metrics[0][2].startswith(("km", "kil")):
            value *= 1000
        if not low <= value <= high:
            return "invalid", "reviewed_interval_excludes_literal_distance", claim
        return status, reason, replace(claim, relation="approximate_distance")
    if claim.relation in {"near", "next_to"}:
        if limits is None:
            return "unverifiable", "distance_requires_calibrated_policy", claim
        if limits[0] != 0:
            return "invalid", "generic_proximity_requires_zero_lower_bound", claim
    if claim.relation == "between" and (
        type(claim.tolerance_m) not in (int, float) or not isfinite(claim.tolerance_m) or claim.tolerance_m <= 0
    ):
        return "unverifiable", "between_requires_reviewed_corridor", replace(claim, tolerance_m=None)
    return status, reason, claim
