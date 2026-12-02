#!/usr/bin/env python3
"""Prueba el verificador OSM vigente con candidatos y geometrías de staging."""

import argparse
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import tfg_phase0
from src.tfg_phase0.expansion_f3 import load_expansion_f3_inputs
from src.tfg_phase0.f3_associations import build_candidate_cell


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("staging", "f2", "f3", "source", "rules", "verifier-checkout", "output"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    parser.add_argument("--ranking", type=Path)
    args = parser.parse_args()
    module_path = args.verifier_checkout.resolve() / "src/tfg_phase0"
    tfg_phase0.__path__.append(str(module_path))
    from src.tfg_phase0.osm_geometry_verifier import Claim, OSMGeometryVerifier, OSMSelector, RefinementResult

    ranking = read(args.ranking) if args.ranking else None
    reports = {}
    for region, highway in (("centro", "residential"), ("retiro", "footway")):
        started = perf_counter()
        (snapshot,) = args.f2.glob(f"osm-madrid-expansion-{region}-osmxml-sha256-*")
        inputs = load_expansion_f3_inputs(args.staging, snapshot, args.source, args.rules, region=region)
        f3 = read(args.f3 / region / "provenance.json")
        if inputs.catalog.sha256 != f3["f1_manifest_sha256"] or inputs.snapshot.osm_snapshot_id != f3["f2_snapshot_id"]:
            raise ValueError("F3 de staging divergente")
        verifier = OSMGeometryVerifier.from_f3_inputs(inputs)
        if len(verifier._index.objects) != f3["indexed_geometries"]:
            raise ValueError("El verificador no reconstruye el índice F3 de staging")
        selector = OSMSelector(any_tags=(("highway", highway),))
        example = None
        for candidate in inputs.catalog.candidates:
            cell = build_candidate_cell(candidate, inputs.catalog.cell_size_m)
            for pos in verifier._index.tree.query(cell.geometry, predicate="intersects"):
                item = verifier._index.objects[pos]
                if selector.matches(item):
                    example = cell.candidate_id, item.osm_ref
                    break
            if example:
                break
        if example is None:
            raise ValueError(f"No hay intersección de control en {region}")
        candidate_id, osm_ref = example
        synthetic = ({"candidate_id": candidate_id, "rank": 1, "cosine_similarity": 1.0},)
        test_claim = Claim(f"geometria-{region}", "La celda intersecta una vía OSM.", "development_geometric_control",
                           "intersects", OSMSelector(osm_ref=osm_ref))
        control = RefinementResult("Control sintético", "Control sintético", (), "E0",
                                   {"results": synthetic}, (candidate_id,))
        verification = verifier.verify_catalog(control, (test_claim,), inputs.catalog)
        evidence, = verification.candidates[0].evidence
        if evidence.status != "supported" or evidence.target.osm_ref != osm_ref:
            raise ValueError("La intersección conocida no produce evidencia geométrica")
        result = {"control_candidate": candidate_id, "osm_ref": osm_ref, "control_status": evidence.status,
                  "snapshot": inputs.snapshot.osm_snapshot_id, "index_geometries": len(verifier._index.objects)}
        if ranking:
            reserve = tuple(ranking["reserve_top50"])
            rows = [row for row in ranking["ranking"][:len(reserve)] if row["region"] == region]
            ids = tuple(row["candidate_id"] for row in rows)
            refinement = RefinementResult("Consulta de comprobación", "Consulta de comprobación", (), "E0",
                                          {"results": ranking["ranking"]}, ids)
            claim = Claim(f"contexto-{region}", "La celda intersecta una vía del tipo de control.",
                          "development_geometric_control", "intersects", selector)
            evaluated = verifier.verify_catalog(refinement, (claim,), inputs.catalog)
            if (tuple(item.candidate_id for item in evaluated.candidates) != ids
                    or evaluated.proposed_candidate_order != tuple(row["candidate_id"] for row in ranking["ranking"])):
                raise ValueError("El verificador altera la identidad o el ranking base")
            result.update(reserve_ids=list(ids), evidence_status=dict(Counter(
                item.evidence[0].status for item in evaluated.candidates if item.evidence)))
        result["elapsed_seconds"] = perf_counter() - started
        reports[region] = result
    if ranking and (len(ranking["reserve_top50"]) != 50 or
                    set(ranking["reserve_top50"]) != {key for row in reports.values() for key in row["reserve_ids"]}):
        raise ValueError("Falta cobertura estructural de alguna celda de la reserva conjunta")
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump({"status": "PASS", "metric_crs": "EPSG:25830", "regions": reports,
                   "verifier_sha256": sha(module_path / "osm_geometry_verifier.py"),
                   "ranking_sha256": sha(args.ranking) if args.ranking else None,
                   "ground_truth_used": False, "scoring_applied": False}, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
