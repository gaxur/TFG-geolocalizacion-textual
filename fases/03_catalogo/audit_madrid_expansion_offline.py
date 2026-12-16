#!/usr/bin/env python3
"""Estima la ampliación de Madrid con metadatos locales y catálogos en memoria."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

from shapely.geometry import Point, Polygon
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.tfg_phase0.catalog import build_catalog
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.mapillary_coverage import expand_bbox_projected, validate_inventory

PROVISIONAL_REGIONS = {
    "centro": {"north": 40.4230, "south": 40.4065, "east": -3.6990, "west": -3.7185},
    "retiro": {"north": 40.4212, "south": 40.4075, "east": -3.6787, "west": -3.6906},
}

# D004, valores observados en PHASE_MADRID_EXPANSION_PROPOSAL.md.
D004 = {
    25: {"count": 1115, "png_bytes": 231490000, "embedding_bytes": 3520000,
         "render_seconds": 989.67, "embedding_seconds": 46.88},
    50: {"count": 253, "png_bytes": 52220000, "embedding_bytes": 800000,
         "render_seconds": 355.39, "embedding_seconds": 16.52},
}


def covers(outer, inner):
    return all((
        outer["west"] <= inner["west"], inner["east"] <= outer["east"],
        outer["south"] <= inner["south"], inner["north"] <= outer["north"],
    ))


def area_km2(bbox):
    corners = (("south", "west"), ("south", "east"), ("north", "east"), ("north", "west"))
    return Polygon([wgs84_to_epsg25830(bbox[lat], bbox[lon]) for lat, lon in corners]).area / 1e6


def mapillary_footprint(candidates, inventory_bbox, index):
    centres = [Point(*wgs84_to_epsg25830(row["latitude"], row["longitude"])) for row in candidates]
    _, distances = index.query_nearest(centres, all_matches=False, max_distance=100, return_distance=True)
    return {
        "centres_inside_inventory_bbox": sum(
            inventory_bbox["south"] <= row["latitude"] <= inventory_bbox["north"]
            and inventory_bbox["west"] <= row["longitude"] <= inventory_bbox["east"]
            for row in candidates
        ),
        "centres_with_observed_image_within_50m": int((distances <= 50).sum()),
        "centres_with_observed_image_within_100m": len(distances),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("base-config", "f2-provenance", "f4-provenance", "mapillary-inventory"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    args = parser.parse_args()
    paths = vars(args)
    raw = {key: path.read_bytes() for key, path in paths.items()}
    source = {key: json.loads(content) for key, content in raw.items()}
    baseline = source["base_config"]
    snapshot = source["f2_provenance"]
    pbf = source["f4_provenance"]
    inventory = source["mapillary_inventory"]
    validate_inventory(inventory)
    inventory_bbox = inventory["query"]["bbox_wgs84"]
    index = STRtree([
        Point(*wgs84_to_epsg25830(row["latitude"], row["longitude"])) for row in inventory["images"]
    ])
    regions = {}
    for name, bbox in PROVISIONAL_REGIONS.items():
        cfg = deepcopy(baseline)
        cfg["region"].update(name=f"provisional_{name}", bbox=bbox)
        expanded = expand_bbox_projected(bbox, 100)["query_bbox_wgs84"]
        area = area_km2(bbox)
        row = {
            "bbox_wgs84": bbox, "area_km2": round(area, 5),
            "f2_snapshot_covers": covers(snapshot["bbox"], bbox),
            "f4_declared_pbf_extent_covers": covers(pbf["bbox"], expanded),
            "f2_xml_bytes_area_projection": round(snapshot["raw_size_bytes"] * area / area_km2(snapshot["bbox"])),
            "mapillary_required_bbox_with_100m_margin": expanded,
            "mapillary_inventory_covers_required_bbox": covers(inventory_bbox, expanded),
            "grids": {},
        }
        for spacing, measurement in D004.items():
            candidates = build_catalog(cfg, spacing_m=spacing, cell_size_m=spacing)["candidates"]
            count = len(candidates)
            row["grids"][f"{spacing}m"] = {
                "candidates": count,
                "estimate_from_d004": {
                    key: round(value * count / measurement["count"])
                    for key, value in measurement.items() if key != "count"
                },
                "mapillary_inventory_lower_bound": mapillary_footprint(candidates, inventory_bbox, index),
            }
        regions[name] = row
    print(json.dumps({
        "status": "provisional_offline", "regions": regions, "mapillary_metadata_count": inventory["image_count"],
        "source_sha256": {key: sha256(content).hexdigest() for key, content in raw.items()},
        "limits": "Cobertura del PBF por extensión declarada. Mapillary mide presencia en el inventario D004. "
                  "Las dos regiones requieren auditoría propia de cobertura, densidad, secuencias y calidad.",
    }, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
