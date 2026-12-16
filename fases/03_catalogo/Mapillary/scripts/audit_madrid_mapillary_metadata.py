#!/usr/bin/env python3
"""Audita una página de metadatos por cuadrante, sin adquirir fotografías."""

import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from urllib.parse import urlencode

from shapely.geometry import Point
from shapely.strtree import STRtree

from ...Candidatos.scripts.audit_madrid_expansion_offline import PROVISIONAL_REGIONS, mapillary_footprint
from src.tfg_phase0.catalog import build_catalog
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.mapillary_coverage import (
    FIELDS, MAPILLARY_API_ROOT, MapillaryClient, MapillaryClientConfig, MapillaryCoverageError,
    expand_bbox_projected, normalize_image_metadata,
)


def quadrants(bbox):
    middle_lat = (bbox["south"] + bbox["north"]) / 2
    middle_lon = (bbox["west"] + bbox["east"]) / 2
    for south, north in ((bbox["south"], middle_lat), (middle_lat, bbox["north"])):
        for west, east in ((bbox["west"], middle_lon), (middle_lon, bbox["east"])):
            yield {"west": west, "south": south, "east": east, "north": north}


def sample_page(client, bbox):
    query = {
        "bbox": ",".join(str(bbox[key]) for key in ("west", "south", "east", "north")),
        "fields": ",".join(FIELDS), "limit": str(client.config.page_limit),
    }
    result = client._get_json(f"{MAPILLARY_API_ROOT}/images?{urlencode(query)}")
    if not isinstance(result.get("data"), list) or len(result["data"]) > client.config.page_limit:
        raise MapillaryCoverageError("Página de metadatos fuera del límite sellado")
    return [normalize_image_metadata(row) for row in result["data"]], bool((result.get("paging") or {}).get("next"))


def token_from_env(path):
    token = os.environ.get("MAPILLARY_ACCESS_TOKEN")
    if not token and path is not None:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("MAPILLARY_ACCESS_TOKEN="):
                return line.partition("=")[2].strip().strip("'\"")
    return token


def audit_region(client, config, name, bbox):
    query_bbox = expand_bbox_projected(bbox, 100)["query_bbox_wgs84"]
    cfg = deepcopy(config)
    cfg["region"].update(bbox=bbox, name=f"provisional_{name}")
    candidates = build_catalog(cfg, spacing_m=50)["candidates"]
    samples, records = [], {}
    page_rows = 0
    for part in quadrants(query_bbox):
        try:
            images, more = sample_page(client, part)
        except MapillaryCoverageError as error:
            samples.append({"bbox": part, "error": str(error)})
            continue
        for image in images:
            records.setdefault(image["image_id"], image)
        page_rows += len(images)
        samples.append({"bbox": part, "count": len(images), "additional_pages": more})
    images = list(records.values())
    photos = [Point(*wgs84_to_epsg25830(row["latitude"], row["longitude"])) for row in images]
    covered = mapillary_footprint(candidates, query_bbox, STRtree(photos))
    del covered["centres_inside_inventory_bbox"]
    orientations = [row for row in images if row["orientation_degrees"] is not None]
    oriented = STRtree([Point(*wgs84_to_epsg25830(row["latitude"], row["longitude"])) for row in orientations])
    oriented_coverage = mapillary_footprint(candidates, query_bbox, oriented)
    quality = sorted(row["quality_score"] for row in images if row["quality_score"] is not None)
    return {
        "samples": samples, "candidates_50m": len(candidates), "sampled_unique_photos": len(images),
        "duplicate_image_ids": page_rows - len(images),
        "sequence_count": len({row["sequence_id"] for row in images if row["sequence_id"]}),
        "camera_types": dict(Counter(row["camera_type"] or "unknown" for row in images)),
        "orientation_rows": len(orientations),
        "quality_score_rows": len(quality), "quality_score_range": [quality[0], quality[-1]] if quality else None,
        "coverage_lower_bound": covered,
        "centres_with_oriented_photo_within_100m": oriented_coverage["centres_with_observed_image_within_100m"],
        "storage_projection_raw_bytes_at_133k_per_photo": len(images) * 133_000,
        "coverage_scope": "locations and metadata only",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--token-env-file", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    token = token_from_env(args.token_env_file)
    client = MapillaryClient(token=token, config=MapillaryClientConfig(
        page_limit=250, max_pages=1, max_retries=0, timeout_seconds=15,
    ))
    client._require_token()
    config = json.loads(args.config.read_bytes())
    report = {
        "contract_version": "madrid-expansion-mapillary-sample/v1",
        "acquired_at_utc": datetime.now(timezone.utc).isoformat(),
        "maximum_http_requests": 8, "maximum_rows_per_request": 250, "retries": 0,
        "ground_truth_used": False, "images_downloaded": 0,
        "regions": {name: audit_region(client, config, name, bbox) for name, bbox in PROVISIONAL_REGIONS.items()},
        "limitations": [
            "Las primeras páginas son cotas inferiores, con posible sesgo de orden, densidad y secuencia.",
            "Metadatos insuficientes para interior/exterior, duplicados perceptuales, vista hacia la celda o calidad de píxeles.",
            "Un vecino orientado permite planificar muestreo de DialogueVPR y VLM. La aptitud efectiva requiere sus respectivos gates.",
        ],
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
