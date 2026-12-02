#!/usr/bin/env python3
"""Valida el recorrido OSM sobre un E0 derivado y un terminal de extracción sellado."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.tfg_phase0.compact_osm_extraction import COMPACT_FORMAT
from src.tfg_phase0.dialogue_osm_extraction import finalize_extraction, prepare_extraction
from src.tfg_phase0.f3_inputs import load_verified_f3_inputs
from src.tfg_phase0.osm_candidate_scoring import EvidenceWeight, ScoringPolicy
from src.tfg_phase0.osm_f53_adapter import PreparedEvidence
from src.tfg_phase0.osm_refinement_adapter import OSMRefinementAdapter, load_cartographic_provenance
from src.tfg_phase0.refinement_pipeline import OptionalStage, RefinementModules, run_refinements


def read(path):
    return json.loads(path.read_bytes())


def canonical_sha256(document):
    encoded = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return sha256(encoded.encode()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("packet", "stage-lease", "catalog", "snapshot", "region", "rules", "selection", "visual",
                "embedding", "output"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    parser.add_argument("--compare-hybrid", action="store_true", help="Compara las tres fuentes sin inferencia")
    args = parser.parse_args()
    handoff_bytes = (args.packet / "handoff.json").read_bytes()
    handoff = json.loads(handoff_bytes)
    provenance = handoff["provenance"]
    pending = read(args.packet / "pending.json")
    expected = pending["expected"]
    plan = pending["plan"]
    operation_sha = canonical_sha256(expected)
    terminal = read(args.packet / "inbox" / "terminals" / f"{expected['operation_id']}.json")
    receipt = read(args.stage_lease / f"{operation_sha}.release.json")
    if (plan["operation_sha256"] != operation_sha
            or plan["files"]["handoff"] != sha256(handoff_bytes).hexdigest()
            or terminal["operation_sha256"] != operation_sha
            or terminal["ground_truth_used"] is not False
            or receipt["terminal_sha256"] != canonical_sha256(terminal)
            or receipt["lease"]["operation_sha256"] != operation_sha
            or expected["input"]["session_id"] != provenance["session_id"]):
        raise ValueError("El terminal de extracción y su recibo pertenecen a otro expediente")

    start = monotonic()
    inputs = load_verified_f3_inputs(manifest_path=args.catalog, snapshot_dir=args.snapshot,
                                     config_path=args.region, rules_path=args.rules)
    cartography = load_cartographic_provenance(
        inputs, gallery_id=provenance["gallery_id"], selection_path=args.selection,
        visual_manifest_path=args.visual, embedding_manifest_path=args.embedding,
    )
    adapter = OSMRefinementAdapter(inputs, cartography)
    index_latency = monotonic() - start
    hybrid_report = {}

    def geom(document):
        refinement = adapter.prepare_dialogue_handoff(document)
        extraction = prepare_extraction(refinement, provenance["session_id"],
                                        compact=expected["input"].get("native_format") == COMPACT_FORMAT,
                                        compact_version=expected["input"]["prompt_version"])
        if any(expected["input"][key] != value for key, value in extraction.items()):
            raise ValueError("El plan de extracción diverge de E0")
        if terminal["status"] == "SUCCEEDED":
            native = terminal["result"]
            if (terminal["output_sha256"] != canonical_sha256(native)
                    or native["prompt_sha256"] != extraction["prompt_sha256"]):
                raise ValueError("La salida F5.3 diverge de su solicitud")
            if "execution_timeout_seconds" in expected["input"]:
                proof = read(args.packet / "execution" / "worker-cpu.json")
                if (terminal["evidence"]["worker_release_sha256"] != canonical_sha256(proof)
                        or proof["operation_sha256"] != operation_sha or proof["stop_reason"] != "eos"
                        or not 0 < proof["output_tokens"] <= extraction["generation"]["max_new_tokens"]):
                    raise ValueError("La salida F5.3 carece de terminación nativa acreditada")
            validation = finalize_extraction(refinement, extraction, native["raw_output"])
            evidence = validation["evidence"]
            contract = validation["validation"]
            fallback = (validation["fallback"] if contract["structurally_valid"] and contract["semantically_valid"]
                        else "extraction_invalid_contract")
            if args.compare_hybrid:
                from src.tfg_phase0.hybrid_osm_extraction import finalize_hybrid_extraction

                started = monotonic()
                comparison = finalize_hybrid_extraction(refinement, extraction, native["raw_output"])
                hybrid_report["extraction_with_rules_seconds"] = monotonic() - started
                started = monotonic()
                finalize_extraction(refinement, extraction, native["raw_output"])
                hybrid_report["extraction_qwen_replay_seconds"] = monotonic() - started
                hybrid_report["deterministic_provenance"] = comparison["deterministic_provenance"]
                for name, prepared in (("qwen", evidence), ("deterministic", comparison["deterministic"]),
                                       ("hybrid", comparison["evidence"])):
                    stage = score(document, refinement, prepared, validation=None, fallback=None)
                    statuses = [row.status for cell in stage.evidence["geometry"].candidates
                                for row in cell.evidence]
                    hybrid_report[name] = {
                        "supported_pairs": statuses.count("supported"),
                        "indeterminate_pairs": statuses.count("unverifiable"),
                        "admitted_claims": sum(row.status == "eligible" for row in prepared.decisions),
                        "recovered_relations": [(row.claim.relation, row.claim.text)
                                                for row in prepared.decisions if row.status == "eligible"],
                        "rank_changes": sum(a != b for a, b in zip(stage.candidate_order, refinement.reserve_top_n,
                                                                  strict=True)),
                        "top10_new_entries": len(set(stage.candidate_order[:10]) - set(refinement.reserve_top_n[:10])),
                        "final_order": stage.candidate_order,
                        "fallback": stage.fallback,
                    }
        else:
            if args.compare_hybrid:
                raise ValueError("La comparación requiere un resultado compacto anterior con terminal válido")
            fallback = f"extraction_{terminal['status'].lower()}"
            evidence = PreparedEvidence(extraction["context_sha256"], "qwen_f53", (), (fallback,))
            validation = None
        return score(document, refinement, evidence, validation, fallback)

    def score(document, refinement, evidence, validation, fallback):
        weights = {row.claim_id: EvidenceWeight(1.0) for row in evidence.decisions if row.status == "eligible"}
        pilot = ScoringPolicy("osm_positive_development_v1", weights, 0.1, minimum_coverage=0.5, mode="positive")
        result = adapter.refine_dialogue_handoff(document, pilot, evidence=evidence)
        scored = result.scored
        reserve = set(refinement.reserve_top_n)
        order = tuple(candidate_id for candidate_id in scored.candidate_order if candidate_id in reserve)
        scores = {row.candidate_id: row for row in scored.candidate_scores}
        measured = {
            "extraction_status": terminal["status"], "extraction_operation_sha256": operation_sha,
            "release_receipt_sha256": canonical_sha256(receipt),
            "index_build_seconds": index_latency, "positive_weights_provisional": True,
            "cartography": result.cartography, "geometry": scored.verification,
            "extraction": validation, "policy": pilot, "claim_decisions": evidence.decisions,
        }
        return OptionalStage(order, scores, measured, fallback or scored.fallback_reason)

    result = run_refinements(handoff, RefinementModules(osm=True), osm=geom)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(hybrid_report if args.compare_hybrid else result, stream, default=asdict,
                  ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
