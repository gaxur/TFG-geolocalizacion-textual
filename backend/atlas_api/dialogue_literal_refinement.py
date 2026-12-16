"""Adaptación del testimonio literal a los verificadores regional y visual."""
from dataclasses import asdict, replace
from time import monotonic

from src.tfg_phase0.literal_refinement_evidence import (
    INVENTORY_POLICY, POLICY, additional_visible_objects, denied_referents, is_refuted, observation_clauses,
    visual_review, witness_inventory,
)
from src.tfg_phase0.osm_candidate_scoring import claim_signature
from src.tfg_phase0.osm_geometry_verifier import Claim, OSMSelector
from src.tfg_phase0.refinement_pipeline import OptionalStage
from src.tfg_phase0.witness_spatial import normalize

from .dialogue_refinement_conditioned import admit_conditioned_extraction
from .dialogue_sessions import atomic


def literal_osm_decisions(source, session_id):
    """Admite cada cláusula completa con el contrato F5.3 y remapea sus citas."""
    clauses = tuple(observation_clauses(source))
    denials = denied_referents(clauses, location=True)
    decisions, coverage = [], []
    signatures = set()
    observations = witness_inventory(source, clauses)
    for clause in clauses:
        start = clause.offset + clause.start
        reason = clause.reason
        if not reason and is_refuted(clause.mentions, denials):
            reason = "contradictory_reference"
        row = {"turn": clause.turn, "span": [start, clause.offset + clause.end], "turn_span": [clause.start, clause.end],
               "literal": clause.text, "observations": [fact for fact in observations if fact["turn"] == clause.turn
                   and clause.start <= fact["span"][0] < fact["span"][1] <= clause.end]}
        if reason:
            coverage.append({**row, "status": "excluded", "reason": reason})
            continue
        # La gramática local recibe el fragmento original. El handoff completo
        # sigue conservando los turnos, su contexto y el ranking de CT2L.
        local = replace(source, original_description=clause.text, accumulated_description=clause.text,
                        final_stage="E0", human_answers=(), human_questions=(),
                        cartographic_description=None, reviewed_text_blocks=None)
        report = admit_conditioned_extraction(local, session_id)
        if report["status"] == "invalid_evidence":
            validation = report["audit"]["qwen"]["validation"]
            coverage.append({**row, "status": "excluded", "reason": "literal_admission_rejected",
                             "issues": [item["code"] for item in validation["issues"]]})
            continue
        if report["status"] != "admitted":
            coverage.append({**row, "status": "unresolved", "reason": report["status"]})
            continue
        coverage.append({**row, "status": "resolved"})
        for decision in report["decisions"]:
            claim = decision.claim
            if claim is None:
                continue
            claim_id = f"{clause.turn}.{clause.start}.{claim.claim_id}"
            span = tuple(start + p for p in claim.source_span)
            claim = replace(claim, claim_id=claim_id, source_span=span, source_turn=clause.turn)
            accepted = replace(decision, claim_id=claim_id, turn=clause.turn, claim=claim)
            if decision.status == "eligible":
                signature = claim_signature(claim)
                if signature in signatures:
                    accepted = replace(accepted, status="duplicate", reason="same_active_constraint")
                signatures.add(signature)
            decisions.append(accepted)
    return tuple(decisions), coverage


def named_attribute_claims(coverage):
    """Un nombre y una propiedad deben identificar la misma mención del testigo."""
    identity_tags = {"hotel": ("tourism", "hotel"), "iglesia": ("building", "church")}
    material = {"ladrillo":"brick", "piedra":"stone", "madera":"wood", "metal":"metal", "hormigon":"concrete"}
    colours = {"blanco":"white","blanca":"white","rojo":"red","roja":"red","azul":"blue",
               "verde":"green","gris":"grey","negro":"black","negra":"black"}
    facts = [fact for clause in coverage for fact in clause["observations"] if "OSM" in fact["verifiers"]]
    names = {}
    for fact in facts:
        if fact["property"]=="topónimo":
            names.setdefault(fact["source"],set()).add(fact["value"])
    claims = []
    seen = set()
    for clause in coverage:
        for fact in clause["observations"]:
            subject, prop = fact["source"], fact["property"]
            if ("OSM" not in fact["verifiers"] or prop not in {"color","material"} or
                    fact["subject_type"] not in identity_tags or len(names.get(subject,())) != 1):
                continue
            value = normalize(fact["value"])
            tag = (("building:colour",colours.get(value)) if prop == "color" else
                   ("building:material",material.get(value.split()[0])))
            if not tag[1] or (subject,tag) in seen:
                continue
            seen.add((subject,tag))
            name, = names[subject]
            selector = OSMSelector(name=name, any_tags=(identity_tags[fact["subject_type"]],))
            start,end = fact["span"]
            # La cobertura usa índices acumulados, el inventario índices locales al turno.
            offset = clause["span"][0] - clause["turn_span"][0]
            claim = Claim(f"atributo-{fact['turn']}-{start}-{end}-{prop}",fact["literal"],INVENTORY_POLICY,
                          "attribute_equals",selector,kind="semantic",target_entity=subject,expected_tag=tag,
                          source_span=(offset+start,offset+end),source_turn=fact["turn"])
            claims.append(claim)
    return tuple(claims)


def score_literal_osm(refiner, source, operation, directory, cancelled):
    started = monotonic()
    decisions, coverage = literal_osm_decisions(source, operation["session_id"])
    f53_claims = tuple(row.claim for row in decisions if row.status == "eligible")
    bound_attributes = named_attribute_claims(coverage)
    claims = (*f53_claims, *bound_attributes)
    extraction_seconds = monotonic() - started
    started = monotonic()
    verified, policy, scored = refiner.score_osm(source, claims, cancelled)
    evidence = {"source_policy": POLICY, "inventory_policy": INVENTORY_POLICY, "f53_status": "admitted",
                "coverage": {"complete": bool(coverage) and all(row["status"] == "resolved" for row in coverage),
                             "clauses": coverage},
                "coverage_accredited": bool(f53_claims), "selection_sha256": None, "policy": asdict(policy),
                "named_attribute_claims": [asdict(claim) for claim in bound_attributes],
                "decisions": [asdict(row) for row in decisions],
                "candidates": [asdict(row) for row in verified.candidates]}
    if getattr(refiner,"park_exports",None):
        evidence["geometry_policy"] = verified.geometry_policy
        evidence["park_exports"] = {region:binding[1] for region,binding in refiner.park_exports.items()}
    # La comprobación de custodia repite el cálculo sin publicar archivos en el runner.
    if directory is not None:
        atomic(directory / "extraction-admission.json", evidence)
    scores = {row.candidate_id: asdict(row) for row in scored.candidate_scores}
    order = tuple(cid for cid in scored.candidate_order if cid in scores)
    return OptionalStage(order, scores, evidence, scored.fallback_reason), {
        "f53_model_calls": 0, "extraction_wall_seconds": extraction_seconds,
        "geometry_and_scoring_seconds": monotonic() - started,
    }


def literal_visual_review(source):
    return visual_review(source, tuple(observation_clauses(source)))


def literal_visual_extraction(source):
    clauses = tuple(observation_clauses(source))
    observations = witness_inventory(source, clauses)
    reviewed, rejected, details = visual_review(source, clauses, observations=observations)
    reviewed = [*reviewed, *additional_visible_objects(source, observations, reviewed)]
    audit = {"source_policy": POLICY, "inventory_policy": INVENTORY_POLICY,
             "literal_exclusions": rejected, "observations": observations}
    return reviewed, details, audit
