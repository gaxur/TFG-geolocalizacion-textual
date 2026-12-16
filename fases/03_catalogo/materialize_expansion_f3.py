#!/usr/bin/env python3
"""Aplica F3 a los F2 regionales, materializa índices y verifica el linaje."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import resource
import sys
from time import monotonic

from shapely import to_wkb, from_wkb
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.tfg_phase0.expansion_f3 import load_expansion_f3_inputs
from src.tfg_phase0.f3_associations import associate_candidates_with_index, build_candidate_cell, build_osm_spatial_index
from src.tfg_phase0.f3_geometry import normalize_osm_geometries
from src.tfg_phase0.f3_identity import build_f3_counts
from src.tfg_phase0.f3_relations import build_relation_context
from src.tfg_phase0.f3_serialization import serialize_associations, serialize_osm_objects, serialize_relation_context


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("staging", "f2", "source", "rules", "output"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700)
    for region in ("centro", "retiro"):
        start = monotonic()
        snapshot, = args.f2.glob(f"osm-madrid-expansion-{region}-osmxml-sha256-*")
        inputs = load_expansion_f3_inputs(args.staging, snapshot, args.source, args.rules, region=region)
        normalized = normalize_osm_geometries(inputs)
        index = build_osm_spatial_index(normalized)
        associations = associate_candidates_with_index(inputs.catalog, index)
        relations = build_relation_context(inputs, normalized, associations)
        target = args.output / region
        target.mkdir(mode=0o700)
        for name, content in (("osm_objects.jsonl", serialize_osm_objects(normalized)),
                              ("candidate_osm_associations.jsonl", serialize_associations(associations)),
                              ("relation_context.jsonl", serialize_relation_context(relations))):
            with (target / name).open("xb") as stream:
                stream.write(content)
        index_rows = [{"osm_ref": row.osm_ref, "wkb_hex": to_wkb(row.geometry, hex=True, byte_order=1)}
                      for row in index.objects]
        restored = STRtree(from_wkb([row["wkb_hex"] for row in index_rows]))
        for candidate in inputs.catalog.candidates:
            cell = build_candidate_cell(candidate, inputs.catalog.cell_size_m)
            observed = set(map(int, restored.query(cell.geometry, predicate="intersects")))
            expected = set(map(int, index.tree.query(cell.geometry, predicate="intersects")))
            if observed != expected:
                raise ValueError("El índice WKB reconstruido no conserva las intersecciones F3")
        with (target / "index-source.jsonl").open("x", encoding="utf-8") as stream:
            for row in index_rows:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        counts = build_f3_counts(inputs, normalized, associations, relations)
        document = {"contract_version": "f3-expansion-staging/v1", "region": region, "metric_crs": "EPSG:25830",
                    "f1_manifest_sha256": inputs.catalog.sha256, "f2_snapshot_id": snapshot.name,
                    "f2_provenance_sha256": digest(snapshot / "provenance.json"), "D049_rules_sha256": inputs.rules.sha256,
                    "f3_counts": counts, "indexed_geometries": len(index_rows), "cells_validated": len(inputs.catalog.candidates),
                    "index_verified": True, "relation_policy": "present_associated_members_one_hop",
                    "multipolygon_geometry_policy": "separate_geometry_audit",
                    "outputs": {p.name: {"sha256": digest(p), "bytes": p.stat().st_size} for p in target.iterdir()},
                    "elapsed_seconds": monotonic() - start, "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
        with (target / "provenance.json").open("x", encoding="utf-8") as stream:
            json.dump(document, stream, ensure_ascii=False, allow_nan=False, indent=2)
            stream.write("\n")
        print(region, len(inputs.catalog.candidates), len(index_rows), counts["associations"], flush=True)


if __name__ == "__main__":
    main()
