#!/usr/bin/env python3
"""Mide B_adaptive con el inventario existente y las miniaturas ya disponibles."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.atlas_api.dialogue_panel import ProfileBPanel
from src.tfg_phase0.camera_candidate_spatial import annotate_ambiguity, classify_camera_candidate
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.spatial_top10 import spatial_top10_summary


def read(path):
    return json.loads(path.read_bytes())


def options_for(candidates, inventory):
    rows = []
    for item in candidates:
        lat, lon = item["lat"], item["lon"]
        x, y = wgs84_to_epsg25830(lat, lon)
        for camera in inventory:
            if abs(camera["latitude"] - lat) > .002 or abs(camera["longitude"] - lon) > .003:
                continue
            if min(camera.get("width_px") or 0, camera.get("height_px") or 0) < 224:
                continue
            spatial = classify_camera_candidate(camera, {"center_easting_m": x, "center_northing_m": y})
            if spatial["within_round"]:
                rows.append({**spatial, "candidate_id": item["candidate_id"], "rank": item["rank"],
                             "camera": camera, "global_record_id": str(camera["image_id"])})
    pairs = [row for row in annotate_ambiguity(rows)
             if row["classification"] in {"camera_inside_candidate", "camera_outside_view_compatible"}
             and row["ambiguity_status"] != "spatially_ambiguous"]
    pairs.sort(key=lambda row: (row["rank"], row["classification"] != "camera_inside_candidate",
                               row["surface_distance_m"], -(row["camera"]["quality_score"] or 0),
                               row["center_distance_m"], row["global_record_id"]))
    seen_ids, selected = set(), []
    for row in pairs:
        if row["global_record_id"] not in seen_ids and all(x["rank"] != row["rank"] for x in selected):
            selected.append(row)
            seen_ids.add(row["global_record_id"])
    return selected, len(pairs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("staging", "photos", "output"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    parser.add_argument("--ranking", type=Path)
    args = parser.parse_args()
    args.output.mkdir(mode=0o700)
    inventory, regions, geometries = {}, {}, {}
    for region in ("centro", "retiro"):
        metadata = read(args.photos / f"{region}-metadata.json")
        for camera in metadata:
            inventory.setdefault(str(camera["image_id"]), camera)
        f1 = read(args.staging / "f1" / f"{region}-f1-50m.json")
        rows = f1["candidates"]
        regions[region] = rows
        geometries.update({row["candidate_id"]: row["cell_geometry"] for row in rows})
    cases = []
    for region, rows in regions.items():
        for fraction in (.15, .5, .85):
            center = rows[int((len(rows) - 1) * fraction)]["generation"]
            east, north = center["center_easting_m"], center["center_northing_m"]
            ordered = sorted(rows, key=lambda row: ((row["generation"]["center_easting_m"] - east)**2
                                                   + (row["generation"]["center_northing_m"] - north)**2, row["candidate_id"]))
            cases.append((f"{region}-{fraction}", "fixture_real_cells", ordered[:10]))
    if args.ranking:
        ranking = read(args.ranking)
        cases.append(("ct2l-smoke-e0", "real_expanded_ranking", ranking["ranking"][:10]))
    reports = []
    selector = ProfileBPanel({"images": list(inventory.values())}, args.photos, args.output / "local-panels")
    for name, scope, rows in cases:
        candidates = [{"candidate_id": row["candidate_id"], "rank": rank, "lat": row["latitude"],
                       "lon": row["longitude"]} for rank, row in enumerate(rows, 1)]
        selected, count = options_for(candidates, inventory.values())
        order = [row["candidate_id"] for row in rows]
        payload = {"visual_profile": "B_adaptive", "minimum_images": 9, "candidates": candidates,
                   "ranking_sha256": sha256(json.dumps(order, separators=(",", ":")).encode()).hexdigest()}
        try:
            panel = selector(payload)
        except ValueError as error:
            panel = {"status": "insufficient_local_photos", "reason": str(error)}
        reports.append({"case": name, "scope": scope, "candidate_order": order, "compatible_pairs": count,
                        "selected_metadata_options": len(selected), "possible_nine_under_metadata": len(selected) >= 9,
                        "possible_ten_under_metadata": len(selected) == 10,
                        "camera_classifications": dict(Counter(x["classification"] for x in selected)),
                        "local_panel": panel, "spatial_summary": spatial_top10_summary(rows, radius_m=0, cell_geometries=geometries)})
    with (args.output / "panel-audit.json").open("x", encoding="utf-8") as stream:
        json.dump({"contract_version": "madrid-expansion-panel-audit/v1", "inventory_unique": len(inventory),
                   "minimum_images": 9, "network_downloads": 0, "ground_truth_used": False,
                   "cases": reports, "limit": "La geometría y la resolución declarada no acreditan píxeles ni utilidad de todo el inventario."},
                  stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")
    print([(r["case"], r["selected_metadata_options"], r["local_panel"].get("image_count")) for r in reports])


if __name__ == "__main__":
    main()
