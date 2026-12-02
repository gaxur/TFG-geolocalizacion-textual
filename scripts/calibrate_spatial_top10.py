#!/usr/bin/env python3
"""Fase 5. Barrido descriptivo sobre expedientes Centro–Retiro autorizados."""

import argparse
from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, finalize_json_atomic
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.spatial_top10 import spatial_top10_summary

RADII_M = (0, 10, 25, 50)
MINIMUM_SIZES = (2, 3, 4)


def load_verified(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Archivo de desarrollo divergente: {path.name}")
    return json.loads(raw)


def inspect_ranking(rows, cells):
    ranked = rows[:10]
    if len(ranked) != 10:
        raise ValueError("Se requiere un Top-10 completo")
    ids = [row["candidate_id"] for row in ranked]
    if len(set(ids)) != 10 or any(cid not in cells for cid in ids):
        raise ValueError("El Top-10 no corresponde al catálogo")
    from shapely.geometry import shape
    from shapely.ops import transform

    polygons = {
        cid: transform(lambda lon, lat: wgs84_to_epsg25830(lat, lon), shape(cells[cid]))
        for cid in ids
    }
    pairs = [(a, b, polygons[a].distance(polygons[b])) for a, b in combinations(ids, 2)]
    zero_distance = [(a, b) for a, b, distance in pairs if distance <= 1e-6]
    scenarios = []
    for radius in RADII_M:
        summary = spatial_top10_summary(ranked, radius_m=radius, cell_geometries=cells)
        components = [item["properties"] for item in summary["features"]]
        isolates = summary["summary"]["isolated_candidate_ids"]
        for minimum in MINIMUM_SIZES:
            groups = [component for component in components if component["candidate_count"] >= minimum]
            smaller = [component for component in components if component["candidate_count"] < minimum]
            scenarios.append({
                "radius_m": radius, "minimum_size": minimum,
                "links": sum(distance <= radius + 1e-6 for _, _, distance in pairs),
                "component_sizes": sorted([component["candidate_count"] for component in components]
                                          + [1] * len(isolates), reverse=True),
                "groups": groups, "isolated_candidates": isolates,
                "below_minimum": [cid for component in smaller for cid in component["candidate_ids"]],
                "consensus": "none" if not groups else "single" if len(groups) == 1 else "multiple",
                "includes_top1": any(item["includes_top1"] for item in groups),
                "maximum_intercell_gap_m": summary["summary"]["maximum_intercell_gap_m"],
            })
    return {"top10": ids, "top10_sha256": sha256(canonical_bytes(ranked)).hexdigest(),
            "pair_distances_m": [{"left": a, "right": b, "distance_m": round(d, 6)} for a, b, d in pairs],
            "touch_or_intersect_pairs": len(zero_distance), "scenarios": scenarios}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    raw = args.sources.read_bytes()
    manifest = json.loads(raw)
    if manifest["partition"] != "authorized_development":
        raise ValueError("Se requiere un expediente de desarrollo autorizado")
    profile = load_verified(Path(manifest["profile"]["path"]), manifest["profile"]["sha256"])
    identity = profile["session_search_area"]["catalog_identity"]
    asset = profile["files"]["cells-centro-retiro-50m.geojson"]
    features = load_verified(Path(asset["path"]), asset["sha256"])["features"]
    cells = {row["properties"]["candidate_id"]: row["geometry"] for row in features}
    if len(features) != len(cells) or len(cells) != identity["candidate_count"]:
        raise ValueError("Catálogo espacial ambiguo")
    def inspect(ranking):
        native = ranking["native_ranking"]
        results = ranking["results"]
        if (native["ground_truth_used"] is not False
                or native["profile_sha256"] != manifest["profile"]["sha256"]
                or ranking["gallery_id"] != identity["gallery_id"] or ranking["exhaustive"] is not True
                or len(results) != len(cells) or {row["candidate_id"] for row in results} != cells.keys()):
            raise ValueError("Ranking exhaustivo incompatible con el catálogo de desarrollo")
        return inspect_ranking(results, cells)

    reports = {}
    for item in manifest["sessions"]:
        doc = load_verified(Path(item["path"]), item["sha256"])
        if (doc["status"] != "completed" or doc["source"] not in manifest["allowed_source_kinds"]
                or doc["search_area"]["catalog_identity"] != identity):
            raise ValueError("Sesión fuera de la selección de desarrollo o del catálogo")
        [entry] = doc["rankings"]
        if entry["catalog_identity"] != identity or item["alias"] in reports:
            raise ValueError("Identidad de ranking o alias divergente")
        reports[item["alias"]] = {"ct2l": inspect(entry["ranking"])}
        if doc.get("final_ranking"):
            reports[item["alias"]]["final"] = inspect_ranking(doc["final_ranking"]["results"], cells)
    for item in manifest.get("released_retrievals", []):
        doc = load_verified(Path(item["path"]), item["sha256"])
        terminal = doc["terminal"]
        if terminal["status"] != "SUCCEEDED" or terminal["released"] is not True or item["alias"] in reports:
            raise ValueError("Recuperación archivada sin liberación o alias divergente")
        reports[item["alias"]] = {"ct2l": inspect(terminal["result"])}
    aggregate = []
    for index, (radius, minimum) in enumerate((r, m) for r in RADII_M for m in MINIMUM_SIZES):
        # Una fila por consulta para el agregado. Las salidas finales se conservan como pares.
        outcomes = [report.get("final", report["ct2l"])["scenarios"][index] for report in reports.values()]
        aggregate.append({"radius_m": radius, "minimum_size": minimum, "n": len(outcomes),
                          "consensus": dict(Counter(row["consensus"] for row in outcomes)),
                          "top1_in_group": sum(row["includes_top1"] for row in outcomes),
                          "isolated_candidates": sum(len(row["isolated_candidates"]) for row in outcomes)})
    finalize_json_atomic(output_path=args.output, document={
        "contract": "spatial-top10-calibration/v1", "crs": "EPSG:25830",
        "source_manifest_sha256": sha256(raw).hexdigest(), "catalog_sha256": identity["catalog_manifest_sha256"],
        "catalog_geometry_sha256": asset["sha256"], "ground_truth_used": False,
        "profiles": reports, "aggregate": aggregate,
    })


if __name__ == "__main__":
    main()
