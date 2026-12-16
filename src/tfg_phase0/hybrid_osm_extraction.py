"""Composición experimental de F5.3 compacto con evidencia posicional literal."""

from dataclasses import replace
from hashlib import sha256
import json

from .compact_osm_extraction import COMPACT_FORMAT, expand_compact_output
from .dialogue_osm_extraction import finalize_extraction
from .f5_geographic_extraction import parse_resolve_and_validate_extraction
from .literal_observer_location import AREA_TAGS, SOURCE, original_observer_clause
from .osm_candidate_scoring import claim_signature
from .osm_f53_adapter import (
    F53Review, PreparedEvidence, evidence_context_sha256, observations_text,
    prepare_reviewed_f53, review_payload_sha256,
)
from .osm_geometry_verifier import OSMSelector
from .structured_osm_reranking import normalize_text


def _literal_evidence(refinement, schema):
    context = evidence_context_sha256(refinement)
    empty = PreparedEvidence(context, SOURCE, ())
    text = observations_text(refinement)
    match = original_observer_clause(
        refinement.original_description, refinement.human_answers, questions=refinement.human_questions,
    )
    if match is None or text.count(match[0]) != 1 or text.count(match["entity"]) != 1:
        return empty, {}, None
    area, tag = AREA_TAGS[match["entity"].casefold().split()[-1]]
    predicate = "near" if match["position"].casefold().startswith("cerca") else "inside"
    native = {
        "e": [{"t": area, "q": match["entity"]}],
        "r": [{"p": predicate, "s": 0, "o": [1], "q": match[0]}],
    }
    expanded = expand_compact_output(json.dumps(native, ensure_ascii=False), schema)
    extraction, validation = parse_resolve_and_validate_extraction(
        text, "es", (), json.dumps(expanded, ensure_ascii=False),
    )
    if not validation["structurally_valid"] or not validation["semantically_valid"]:
        return empty, {}, validation
    selectors = {"e1": OSMSelector(any_tags=(tag,))}
    payload = review_payload_sha256(refinement, text, "es", extraction, selectors)
    rules = prepare_reviewed_f53(
        refinement, text=text, language="es", extraction=extraction, source=SOURCE,
        selectors=selectors, review=F53Review(SOURCE, payload, ("r1",)),
    )
    row, = rules.decisions
    claim = replace(row.claim, claim_id=f"{SOURCE}#r1")
    rules = replace(rules, decisions=(replace(row, claim_id=claim.claim_id, claim=claim),))
    unit = {
        "source": SOURCE, "turn": 0,
        "literal_unit_id": "original-sha256:" + sha256(refinement.original_description.encode()).hexdigest(),
        "relation_id": "r1", "source_span": claim.source_span, "evidence": claim.text,
        "entity_span": extraction["entities"][0]["evidence"]["span"],
    }
    return rules, {claim.claim_id: unit}, validation


def _same_literal(model, rule, model_extraction, rule_extraction):
    if model.claim is None or not model.claim.source_span or model.turn != rule.turn:
        return False
    if model.claim.relation != rule.claim.relation or model.claim.negated or model.claim.subject_entity is not None:
        return False
    if model.status == "eligible":
        return claim_signature(model.claim) == claim_signature(rule.claim)
    entity = next((row for row in model_extraction["entities"]
                   if row["entity_id"] == model.claim.target_entity), None)
    if entity is None or entity["type"] != rule_extraction["entities"][0]["type"]:
        return False
    left, right = rule.claim.source_span
    span = entity["evidence"]["span"]
    return (left <= span["start"] < span["end"] <= right
            and max(left, model.claim.source_span[0]) < min(right, model.claim.source_span[1]))


def _equivalent_selector(row, rule, model, rules):
    """Compara el mismo referente literal antes de resolver su geometría."""
    claim, reference = row.claim, rule.claim
    if (row.status != "eligible" or row.turn != rule.turn
            or claim.source_span != reference.source_span or claim.text != reference.text):
        return False
    entity = next((item for item in model.extraction["entities"]
                   if item["entity_id"] == claim.target_entity), None)
    expected, = rules.extraction["entities"]
    if (entity is None or entity["type"] != expected["type"]
            or entity["evidence"] != expected["evidence"]):
        return False
    if claim_signature(claim) == claim_signature(reference):
        return True
    target = claim.target
    if target is None or not target.name or target.osm_ref:
        return False
    noun = normalize_text(expected["evidence"]["text"]).split()[-1]
    if normalize_text(target.name) != noun:
        return False
    # Un nombre de clase sobre la misma mención indefinida no es un topónimo.
    geographic = replace(claim, target=replace(target, name=None))
    return claim_signature(geographic) == claim_signature(reference)


def _independent_evidence(model, rules):
    if not rules.decisions:
        return model, {}
    rule, = rules.decisions
    if rule.status != "eligible":
        return replace(model, decisions=(*model.decisions, rule)), {}
    duplicates = tuple(row for row in model.decisions if _equivalent_selector(row, rule, model, rules))
    ids = {row.claim_id for row in duplicates}
    rows = tuple(replace(row, status="duplicate", reason="same_literal_and_spatial_constraint")
                 if row.claim_id in ids else row for row in model.decisions)
    sources = {
        rule.claim_id: [{"claim_id": row.claim_id, "producer": producer, "admission": row.claim.source,
                         "turn": row.turn, "source_span": row.claim.source_span,
                         "evidence": row.claim.text, "selector": row.claim.target}
                        for producer, row in [("deterministic", rule), *(("qwen", item) for item in duplicates)]],
    }
    return replace(model, source="f53-independent-sources/v1", decisions=(*rows, rule)), sources


def finalize_hybrid_extraction(refinement, plan, raw_output, *, independent_literal=False):
    """Devuelve las dos fuentes y una vista combinada para el mismo verificador."""
    if plan.get("native_format") != COMPACT_FORMAT:
        raise ValueError("El piloto híbrido requiere el formato compacto F5.3")
    qwen = finalize_extraction(refinement, plan, raw_output)
    rules, provenance, validation = _literal_evidence(refinement, plan["native_schema"])
    model = qwen["evidence"]
    combined = model
    sources = {}
    if independent_literal:
        if qwen["validation"]["semantically_valid"]:
            combined, sources = _independent_evidence(model, rules)
        else:
            combined = rules
    elif rules.decisions and qwen["validation"]["semantically_valid"]:
        rule, = rules.decisions
        model_rows = list(model.decisions)
        matches = [i for i, row in enumerate(model_rows)
                   if _same_literal(row, rule, model.extraction, rules.extraction)]
        if any(model_rows[i].status == "eligible" for i in matches):
            rule = replace(rule, status="duplicate", reason="same_constraint_already_admitted_by_qwen")
        else:
            for i in matches:
                model_rows[i] = replace(model_rows[i], status="duplicate", reason="same_literal_observer_relation")
        combined = replace(model, source="f53-hybrid-observer-experiment/v1", decisions=(*model_rows, rule))
    return {
        "qwen": qwen, "deterministic": rules, "deterministic_provenance": provenance,
        "deterministic_validation": validation, "evidence": combined, "equivalent_sources": sources,
        "fallback": None if any(row.status == "eligible" for row in combined.decisions) else qwen["fallback"],
    }
