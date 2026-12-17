from importlib import import_module
from types import SimpleNamespace

import pytest

from src.tfg_phase0.osm_candidate_scoring import score_verification

osm_development_pilot = import_module("fases.05_experimentos.Verificador_OSM.osm_development_pilot")
manual_evidence = osm_development_pilot.manual_evidence
run_pilot = osm_development_pilot.run_pilot
from src.tfg_phase0.osm_f53_adapter import evidence_context_sha256
from src.tfg_phase0.osm_geometry_verifier import (
    CandidateVerification, Evidence, RefinementResult, VerificationResult,
)


def test_review_binding_and_signed_calibration_are_conservative():
    ids = tuple(f"c{i}" for i in range(50))
    prior = {"results": [{"candidate_id": cid, "cosine_similarity": 0.8 - index / 50}
                         for index, cid in enumerate(ids)]}
    text = "Estoy dentro de un parque. No veo una calle."
    refinement = RefinementResult(text, text, (), "E0", prior, ids)
    annotation = {"source_kind": "manual_development", "context_sha256": evidence_context_sha256(refinement),
                  "annotation_id": "synthetic-fixture", "claims": [
        {"id": "park", "turn": 0, "span": [0, 25], "text": text[:25], "status": "eligible",
         "reason": "fixture", "geometry": {"relation": "inside", "target": {"osm_ref": "way/10"}}},
        {"id": "street", "turn": 0, "span": [27, len(text)], "text": text[27:], "status": "unverifiable",
         "reason": "lack of visibility", "geometry": {"relation": "intersects", "negated": True}},
    ]}
    prepared = manual_evidence(refinement, annotation)
    park, street = prepared.claims
    candidates = tuple(CandidateVerification(
        row["candidate_id"], row["cosine_similarity"], None,
        (Evidence(park, "contradicted" if i == 0 else "unverifiable", "fixture", "possible_observer", ()),
         Evidence(street, "unverifiable", "fixture", "candidate_cell", ())),
    ) for i, row in enumerate(prior["results"]))
    verified = VerificationResult(refinement, "fixture", candidates, ids, "catalogue", "test")

    def refine(handoff, policy, *, evidence):
        assert evidence is prepared
        return SimpleNamespace(scored=score_verification(verified, policy),
                               dialogue_provenance={"session_id": "fixture"}, cartography={})

    adapter = SimpleNamespace(refine_dialogue_handoff=refine)
    result = run_pilot(adapter, {}, prepared, beta=0.3, minimum_coverage=0.5,
                       contradiction_strength=1, explicit_contradiction_ids=("park",))
    assert result["evidence_status"] == {"contradicted": 1, "unverifiable": 99}
    assert result["arms"]["ct2l"]["order"] == result["arms"]["osm-positive"]["order"] == ids
    signed = result["arms"]["osm-explicit-contradictions"]
    assert set(signed["order"]) == set(ids) and signed["order"][0] == ids[1]
    assert signed["scores"][0].osm_adjustment < 0
    assert signed["scores"][1].osm_adjustment == 0
    annotation["claims"][0]["span"] = [1, 25]
    with pytest.raises(ValueError, match="observación literal"):
        manual_evidence(refinement, annotation)
