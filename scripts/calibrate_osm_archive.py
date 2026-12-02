#!/usr/bin/env python3
"""Fase 5. Repondera evidencias OSM de desarrollo con rankings sellados."""

import argparse
from collections import Counter
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from src.tfg_phase0.factorial_execution import read, score_order, sealed, verify
from src.tfg_phase0.mapillary_visual_pilot import reject_ground_truth
from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy, score_verification
from src.tfg_phase0.osm_geometry_verifier import (
    CandidateVerification, Claim, Evidence, OSMSelector, RefinementResult, VerificationResult,
)
from src.tfg_phase0.osm_observer_compatibility import JointCompatibility

BETAS = (0.025, 0.05, 0.1, 0.2)
EXPLICIT_CONTRADICTIONS = {"incompatible_with_bound_geometry", "mapped_ways_share_no_node"}


def load_verified(source):
    path = Path(source["path"])
    if sha256(path.read_bytes()).hexdigest() != source["sha256"]:
        raise ValueError(f"Artefacto OSM divergente: {path.name}")
    return read(path)


def archived_verification(raw):
    if raw["contract_version"] != "osm_geometry_verification/v1" or raw["projected_crs"] != "EPSG:25830":
        raise ValueError("Contrato geométrico o CRS incompatible")
    original = raw["refinement_result"]
    if original["contract_version"] != "refinement_result/v1":
        raise ValueError("Handoff incompatible")
    source = RefinementResult(**{
        **{key: value for key, value in original.items() if key != "contract_version"},
        "reserve_top_n": tuple(original["reserve_top_n"]),
    })

    def evidence(row):
        atom = dict(row["claim"])
        for name in ("target", "subject", "second_target"):
            selector = atom[name]
            if selector is not None:
                atom[name] = OSMSelector(**{**selector, "any_tags": tuple(map(tuple, selector["any_tags"]))})
        for key in ("distance_range_m", "expected_tag", "source_span"):
            if atom[key] is not None:
                atom[key] = tuple(atom[key])
        # La ponderación consume el predicado, el estado y las distancias selladas.
        return Evidence(**{**row, "claim": Claim(**atom)})

    candidates = tuple(CandidateVerification(
        **{**row, "evidence": tuple(map(evidence, row["evidence"])),
           "joint": JointCompatibility(**row["joint"]) if row["joint"] else None},
    ) for row in raw["candidates"])
    reserve = source.reserve_top_n
    ranked = tuple(row["candidate_id"] for row in source.last_valid_ranking["results"])
    if (len(reserve) != 50 or len(set(ranked)) != len(ranked) or reserve != ranked[:50]
            or len(candidates) != 50 or {row.candidate_id for row in candidates} != set(reserve)):
        raise ValueError("La verificación debe cubrir el mismo Top-50 CT2L, sin duplicados")
    return VerificationResult(**{
        **{key: value for key, value in raw.items() if key != "contract_version"},
        "refinement_result": source, "candidates": candidates,
    })


def compare(verification, positive_weights, contradiction_weights):
    reserve = verification.refinement_result.reserve_top_n
    positions = {cid: i for i, cid in enumerate(reserve, 1)}
    selected = set(contradiction_weights) & set(positive_weights)
    if set(contradiction_weights) != selected:
        raise ValueError("Contradicciones sin autorización explícita por claim")
    signed_weights = {
        cid: replace(weight, contradiction_strength=contradiction_weights.get(cid, 0))
        for cid, weight in positive_weights.items()
    }
    for candidate in verification.candidates:
        for item in candidate.evidence:
            if (item.claim.claim_id in selected and item.status == "contradicted"
                    and (item.reason not in EXPLICIT_CONTRADICTIONS or item.claim.uncertain
                         or item.claim.negated or item.claim.reference_frame != "none")):
                raise ValueError("Contradicción sin geometría explícita admisible")
    policies = [ScoringPolicy("ct2l", positive_weights, 0, mode="positive")]
    policies.extend(ScoringPolicy(f"{mode}-{beta:g}", weights, beta, 0.5, mode=mode)
                    for mode, weights in (("positive", positive_weights), ("signed", signed_weights))
                    for beta in BETAS)
    output = {}
    for policy in policies:
        scored = score_verification(verification, policy)
        order = scored.candidate_order[:50]
        if set(order) != set(reserve) or scored.fallback_reason and order != reserve:
            raise ValueError("La puntuación cambió la reserva o el fallback")
        deltas = {cid: positions[cid] - index for index, cid in enumerate(order, 1)}
        output[policy.policy_id] = {
            "beta": policy.beta_osm, "fallback": scored.fallback_reason, "order": order,
            "moved": sum(delta != 0 for delta in deltas.values()),
            "promoted": sum(delta > 0 for delta in deltas.values()),
            "degraded": sum(delta < 0 for delta in deltas.values()),
            "entered_top10": [cid for cid in order[:10] if positions[cid] > 10],
            "left_top10": [cid for cid in reserve[:10] if cid not in order[:10]],
            "positive_adjustments": sum(row.osm_adjustment > 0 for row in scored.candidate_scores),
            "negative_adjustments": sum(row.osm_adjustment < 0 for row in scored.candidate_scores),
            "duplicates_suppressed": sum(
                item.reason == "duplicate_or_correlated_evidence"
                for row in scored.candidate_scores for item in row.contributions),
        }
    return output


def calibrate(source_manifest):
    reject_ground_truth(source_manifest)
    if source_manifest["partition"] != "authorized_development":
        raise ValueError("Solo se admite desarrollo autorizado")
    cases = {}
    for item in source_manifest["archives"]:
        doc = load_verified(item)
        reject_ground_truth(doc)
        if (doc["ground_truth_used"] is not False or doc["provenance"]["ground_truth_used"] is not False
                or doc["contract_version"] != "osm_development_pilot/v1"):
            raise ValueError("Expediente de calibración incompatible")
        geom = archived_verification(doc["geometry"])
        cartography = doc["cartography"]
        if (geom.catalog_manifest_id != cartography["f1_manifest_id"]
                or geom.osm_snapshot_id != cartography["f2_snapshot_id"]):
            raise ValueError("Catálogo o snapshot de la evidencia archivada divergente")
        positive = {key: EvidenceWeight(**value)
                    for key, value in doc["arms"]["osm-positive"]["policy"]["weights"].items()}
        contradiction = {key: value["contradiction_strength"]
                         for key, value in doc["arms"]["osm-explicit-contradictions"]["policy"]["weights"].items()
                         if value["contradiction_strength"] > 0}
        ranking = geom.refinement_result.last_valid_ranking["results"]
        if item["alias"] in cases:
            raise ValueError("Alias de desarrollo repetido")
        deduplication = None
        if item.get("combined_receipt"):
            combined_source = item["combined_receipt"]
            composition = load_verified(combined_source)
            plan = composition["vlm"]["evidence"]["visual_plan"]
            if (composition["refinement_result"] != doc["geometry"]["refinement_result"]
                    or composition["provenance"]["ground_truth_used"] is not False
                    or plan["osm_order"] != doc["arms"]["osm-positive"]["order"]
                    or not set(plan["osm_duplicate_claim_ids"]).isdisjoint(
                        claim["claim_id"] for claim in plan["claims"])):
                raise ValueError("La deduplicación archivada corresponde a otro expediente")
            deduplication = {"source_sha256": combined_source["sha256"],
                             "osm_vlm_suppressed": len(plan["osm_duplicate_claim_ids"]),
                             "visual_fallback_exact": composition["fallback_exact"]}
        cases[item["alias"]] = {
            "location_family": item["location_family"], "scope": item["scope"],
            "source_sha256": item["sha256"], "osm_snapshot_id": geom.osm_snapshot_id,
            "catalog_manifest_id": geom.catalog_manifest_id,
            "evidence_status": dict(Counter(row.status for c in geom.candidates for row in c.evidence)),
            "explicit_contradiction_claims": sorted(contradiction),
            "archived_osm_vlm_deduplication": deduplication,
            "centers": {r["candidate_id"]: [r["latitude"], r["longitude"]] for r in ranking},
            "arms": compare(geom, positive, contradiction),
        }
    return sealed({"contract": "osm-calibration-orders/v1", "source_manifest": source_manifest,
                   "ground_truth_used": False, "cases": cases})


def evaluate(orders, sidecar):
    verify(orders)
    if (orders["contract"] != "osm-calibration-orders/v1"
            or sidecar["partition"] != "authorized_development"
            or sidecar["orders_sha256"] != orders["sha256"]):
        raise ValueError("Referencias de desarrollo incompatibles con los órdenes sellados")
    output = {}
    for alias, reference in sidecar["references"].items():
        case = orders["cases"][alias]
        if reference["catalog_manifest_id"] != case["catalog_manifest_id"] or reference["source_sha256"] != case["source_sha256"]:
            raise ValueError("La referencia no pertenece al texto y catálogo sellados")
        output[alias] = {
            name: score_order(arm["order"], reference, case["centers"])
            for name, arm in case["arms"].items()
        }
    return sealed({"contract": "osm-calibration-metrics/v1", "orders_sha256": orders["sha256"],
                   "evaluated_cases": len(output), "metrics": output})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    run = subparsers.add_parser("orders")
    run.add_argument("--sources", type=Path, required=True)
    measure = subparsers.add_parser("evaluate")
    measure.add_argument("--orders", type=Path, required=True)
    measure.add_argument("--references", type=Path, required=True)
    for command in (run, measure):
        command.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "orders":
        report = calibrate(read(args.sources))
    else:
        orders = read(args.orders)
        verify(orders)
        report = evaluate(orders, read(args.references))
    finalize_json_atomic(output_path=args.output, document=report)


if __name__ == "__main__":
    main()
