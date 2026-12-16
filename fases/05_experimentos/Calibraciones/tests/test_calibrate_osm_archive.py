from importlib import import_module
from dataclasses import replace

import pytest

from src.tfg_phase0.factorial_execution import sealed
from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight
from src.tfg_phase0.osm_geometry_verifier import (
    CandidateVerification, Claim, Evidence, OSMSelector, RefinementResult, VerificationResult,
)

archive = import_module("fases.05_experimentos.Verificador_OSM.calibrate_osm_archive")
compare, evaluate = archive.compare, archive.evaluate


def test_signed_osm_deduplicates_and_keeps_indeterminate_neutral():
    ids = tuple(f"c{i}" for i in range(50))
    rows = [{"candidate_id": cid, "cosine_similarity": .9 - index / 1000}
            for index, cid in enumerate(ids)]
    refinement = RefinementResult("Veo la plaza.", "Veo la plaza.", (), "E0", {"results": rows}, ids)
    claim = Claim("primary", "en la plaza", "fixture", "inside", target=OSMSelector(name="Plaza"))
    duplicate = replace(claim, claim_id="duplicate")
    candidates = []
    for index, row in enumerate(rows):
        status, reason = {
            0: ("contradicted", "incompatible_with_bound_geometry"),
            11: ("supported", "bound_geometry"),
        }.get(index, ("unverifiable", "absence_of_closed_world"))
        evidence = tuple(Evidence(atom, status, reason, "fixture", ()) for atom in (claim, duplicate))
        candidates.append(CandidateVerification(row["candidate_id"], row["cosine_similarity"], None, evidence))
    geometry = VerificationResult(refinement, "snapshot", tuple(candidates), ids, "catalog", "fixture")
    weights = {atom.claim_id: EvidenceWeight(1) for atom in (claim, duplicate)}
    arms = compare(geometry, weights, {"primary": 1, "duplicate": 1})
    assert arms["ct2l"]["order"] == ids
    assert arms["positive-0.2"]["negative_adjustments"] == 0
    assert arms["signed-0.2"]["positive_adjustments"] == arms["signed-0.2"]["negative_adjustments"] == 1
    assert arms["signed-0.2"]["duplicates_suppressed"] == 2
    assert arms["signed-0.2"]["entered_top10"] == ["c11"]

    cases = {"only": {"catalog_manifest_id": "catalog", "source_sha256": "source-seal",
                      "arms": arms, "centers": {cid: (40.4, -3.7 + index / 1000)
                                               for index, cid in enumerate(ids)}}}
    orders = sealed({"contract": "osm-calibration-orders/v1", "cases": cases})
    sidecar = {
        "partition": "authorized_development", "orders_sha256": orders["sha256"],
        "references": {"only": {"catalog_manifest_id": "catalog", "source_sha256": "source-seal",
                                 "assignment_status": "assigned", "candidate_id": "c11",
                                 "latitude": 40.4, "longitude": -3.689}},
    }
    metrics = evaluate(orders, sidecar)["metrics"]["only"]
    assert metrics["ct2l"]["recall"]["10"] is False
    assert metrics["signed-0.2"]["recall"]["10"] is True
    assert metrics["signed-0.2"]["georecall"]["10"]["25"] is True

    invalid = replace(candidates[0], evidence=(replace(candidates[0].evidence[0], reason="missing_osm"),))
    with pytest.raises(ValueError, match="Contradicción"):
        compare(replace(geometry, candidates=(invalid, *candidates[1:])), weights, {"primary": 1})
