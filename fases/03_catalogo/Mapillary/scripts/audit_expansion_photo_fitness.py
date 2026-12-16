#!/usr/bin/env python3
"""Auditoría acotada de metadatos, cámara–celda y miniaturas para staging."""

import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageOps, ImageStat
from shapely.geometry import Point
from shapely.strtree import STRtree

from .audit_madrid_mapillary_metadata import quadrants, sample_page, token_from_env
from ...Candidatos.scripts.stage_madrid_expansion import projected_cell, write_json
from src.tfg_phase0.camera_candidate_spatial import classify_camera_candidate
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.mapillary_coverage import MapillaryClient, MapillaryClientConfig, MapillaryCoverageError, expand_bbox_projected
from src.tfg_phase0.mapillary_visual_pilot import image_dimensions

PAGE_LIMIT = 1000
ASSET_BYTES = 600_000
EDGE_M = 3
STRATA = ("interior", "edge", "exterior_compatible")


def evaluate_region(client, entry, staging, cached_inventory=None):
    rows = json.loads((staging / entry["manifest"]).read_bytes())["candidates"]
    inventory, pages, row_count = {}, [], 0
    if cached_inventory is not None:
        rows_cached = json.loads(cached_inventory.read_bytes())
        inventory = {row["image_id"]: row for row in rows_cached}
        row_count = len(rows_cached)
    else:
        bbox = expand_bbox_projected(entry["bounds"], 100)["query_bbox_wgs84"]
        for quadrant in quadrants(bbox):
            try:
                images, more = sample_page(client, quadrant)
            except MapillaryCoverageError as error:
                pages.append({"bbox": quadrant, "status": "failed", "error": str(error)})
                continue
            for row in images:
                inventory.setdefault(row["image_id"], row)
            row_count += len(images)
            pages.append({"bbox": quadrant, "status": "received", "rows": len(images),
                          "next": more, "at_limit": len(images) == PAGE_LIMIT})
    polygons = [projected_cell(row) for row in rows]
    index = STRtree(polygons)
    cells = [{"candidate_id": row["candidate_id"], "nearest_polygon_m": None, "near_100m": 0,
              "interior": 0, "edge": 0, "exterior_compatible": 0, "geometrically_compatible": 0,
              "compatible_sequences": set()} for row in rows]
    options = {name: [] for name in STRATA}
    angles = Counter()
    for photo in inventory.values():
        heading = photo["orientation_degrees"]
        angles["unknown" if heading is None else str(int(heading // 45) % 8)] += 1
        camera = Point(*wgs84_to_epsg25830(photo["latitude"], photo["longitude"]))
        for idx in index.query(camera, predicate="dwithin", distance=100):
            pair = cells[idx]
            polygon = polygons[idx]
            metrics = classify_camera_candidate(photo, rows[idx])
            distance = metrics["surface_distance_m"]
            pair["near_100m"] += 1
            is_inside = metrics["inside_closed"]
            on_edge = polygon.boundary.distance(camera) <= EDGE_M
            cone_stable = all(value == "positive_area" for value in metrics["fov_sensitivity"].values())
            outside_ok = metrics["base_category"] == "camera_outside_view_compatible" and cone_stable
            if is_inside or on_edge:
                stratum = "edge" if on_edge else "interior"
            elif outside_ok:
                stratum = "exterior_compatible"
            else:
                continue
            pair[stratum] += 1
            if not (is_inside or outside_ok):
                continue
            pair["geometrically_compatible"] += 1
            pair["compatible_sequences"].add(photo["sequence_id"] or f'image:{photo["image_id"]}')
            if photo["camera_type"] == "perspective" and (stratum != "exterior_compatible" or distance <= 25):
                photo_key = sha256(f'{entry["region"]}/{stratum}/{photo["image_id"]}/{pair["candidate_id"]}'.encode()).hexdigest()
                options[stratum].append((photo_key, photo["image_id"], pair["candidate_id"], distance))
    if inventory:
        points = STRtree([Point(*wgs84_to_epsg25830(p["latitude"], p["longitude"])) for p in inventory.values()])
        (cell_indices, _), distances = points.query_nearest(polygons, all_matches=False, return_distance=True)
        for i, distance in zip(cell_indices, distances, strict=True):
            cells[i]["nearest_polygon_m"] = round(float(distance), 3)
    for cell in cells:
        cell["compatible_sequences"] = len(cell["compatible_sequences"])
    summary = {"pages": pages, "metadata_unique": len(inventory), "duplicates_by_id": row_count - len(inventory),
               "cached_inventory_sha256": sha256(cached_inventory.read_bytes()).hexdigest() if cached_inventory else None,
               "pagination_apparent_complete": (all(p["status"] == "received" and not p["next"] and not p["at_limit"]
                                                    for p in pages) if pages else None),
               "camera_types": dict(Counter(photo["camera_type"] for photo in inventory.values())),
               "heading_45_degree_bins": dict(angles),
               "resolution_reported": sum(bool(row["width_px"] and row["height_px"]) for row in inventory.values()),
               "cells": len(rows), "cells_with_any_photo_near_100m": sum(cell["near_100m"] > 0 for cell in cells),
               "cells_with_compatible_photo": sum(cell["geometrically_compatible"] > 0 for cell in cells),
               "cells_with_two_compatible_sequences": sum(cell["compatible_sequences"] >= 2 for cell in cells)}
    return summary, inventory, options, cells


def inspect_image(raw):
    media_type, width, height = image_dimensions(raw)
    with Image.open(BytesIO(raw)) as source:
        photo = ImageOps.exif_transpose(source).convert("RGB")
        histogram = ImageStat.Stat(photo.convert("L"))
        small = ImageOps.grayscale(photo).resize((9, 8))
        bits = [small.getpixel((x, y)) > small.getpixel((x + 1, y)) for y in range(8) for x in range(8)]
        dhash = f'{int("".join(str(int(bit)) for bit in bits), 2):016x}'
        return {"format": media_type, "width": width, "height": height, "sha256": sha256(raw).hexdigest(),
                "pixel_sha256": sha256(photo.tobytes()).hexdigest(), "dhash64": dhash,
                "luminance_stddev": round(histogram.stddev[0], 2), "size_bytes": len(raw)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("staging", "token-env-file", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--cached-inventory", type=Path)
    parser.add_argument("--views-per-stratum", type=int, choices=(1, 2, 3), default=1)
    args = parser.parse_args()
    client = MapillaryClient(token=token_from_env(args.token_env_file), config=MapillaryClientConfig(
        page_limit=PAGE_LIMIT, max_pages=1, max_retries=0, timeout_seconds=15,
    ))
    client._require_token()
    args.output.mkdir(mode=0o700)
    staged = json.loads((args.staging / "combined-search-manifest.json").read_bytes())
    maximum_photos = args.views_per_stratum * len(staged["regions"]) * len(STRATA)
    metadata_calls = 0 if args.cached_inventory else 4 * len(staged["regions"])
    budget = {"graph_requests": metadata_calls + maximum_photos, "metadata_quadrants": metadata_calls,
              "max_photo_requests": maximum_photos, "download_byte_limit": maximum_photos * ASSET_BYTES,
              "retries": 0, "selection": "Por región y estrato, secuencias distintas y orden SHA-256. Sin ranking ni GT.",
              "edge_band_m": EDGE_M, "download_variant": "thumb_1024_url"}
    write_json(args.output / "budget.json", budget)
    summary, sample, seen, all_photos = {}, [], set(), set()
    previous = {}
    if args.cached_inventory:
        previous = {row["image_id"]: row for row in json.loads((args.cached_inventory / "audit.json").read_bytes())["sample"]
                    if row["status"] == "decoded"}
    for region in staged["regions"]:
        name = region["region"]
        cached = args.cached_inventory / f"{name}-metadata.json" if args.cached_inventory else None
        result, inventory, options, cells = evaluate_region(client, region, args.staging, cached)
        summary[name] = result
        all_photos.update(inventory)
        write_json(args.output / f"{name}-cells.json", cells)
        write_json(args.output / f"{name}-metadata.json", list(inventory.values()))
        used_sequences = set()
        prior_sequences = {row["sequence_id"] for row in previous.values() if row["region"] == name}
        for stratum in STRATA:
            selected = 0
            old_pairs = {(row["image_id"], row["candidate_id"]) for row in previous.values()
                         if row["region"] == name and row["stratum"] == stratum}
            ordered = sorted(options[stratum], key=lambda row: (row[1:3] not in old_pairs, row))
            for _, image_id, candidate, distance in ordered:
                if image_id in previous and (image_id, candidate) not in old_pairs:
                    continue
                sequence = inventory[image_id]["sequence_id"] or f"photo:{image_id}"
                if image_id not in previous and sequence in prior_sequences:
                    continue
                if image_id not in seen and sequence not in used_sequences:
                    photo = inventory[image_id]
                    sample.append({"region": name, "stratum": stratum, "image_id": image_id,
                                   "candidate_id": candidate, "sequence_id": sequence, "surface_distance_m": distance,
                                   "orientation_degrees": photo["orientation_degrees"],
                                   "provider_resolution": [photo["width_px"], photo["height_px"]],
                                   "provider_quality_score": photo["quality_score"]})
                    seen.add(image_id)
                    used_sequences.add(sequence)
                    selected += 1
                    if selected == args.views_per_stratum:
                        break
    write_json(args.output / "sample-plan.json", sample)
    downloaded = []
    for row in sample:
        image_id = row["image_id"]
        if image_id in previous:
            original = previous[image_id]
            raw = (args.cached_inventory / original["file"]).read_bytes()
            if sha256(raw).hexdigest() != original["sha256"]:
                raise ValueError("Miniatura de staging divergente")
            with (args.output / original["file"]).open("xb") as stream:
                stream.write(raw)
            downloaded.append({**original, **row, "reused": True})
            continue
        try:
            metadata = client.image_metadata(image_id, ("id", "creator", "thumb_1024_url"))
            if str(metadata.get("id")) != image_id or not metadata.get("thumb_1024_url"):
                raise MapillaryCoverageError("Variante fotográfica no disponible")
            raw, _ = client.download_bytes(metadata["thumb_1024_url"], max_bytes=ASSET_BYTES)
            measured = inspect_image(raw)
        except (MapillaryCoverageError, OSError, ValueError) as error:
            downloaded.append({**row, "status": "unavailable", "reason": type(error).__name__})
            continue
        suffix = ".jpg" if measured["format"] == "image/jpeg" else ".png"
        name = f"{image_id}{suffix}"
        with (args.output / name).open("xb") as stream:
            stream.write(raw)
        creator = metadata.get("creator") or {}
        downloaded.append({**row, **measured, "status": "decoded", "file": name,
                           "image_page": f"https://www.mapillary.com/app/?pKey={image_id}",
                           "creator": creator.get("username"), "license": "CC-BY-SA-4.0"})
    valid = [row for row in downloaded if row["status"] == "decoded"]
    near_duplicates = [
        [left["image_id"], right["image_id"]]
        for i, left in enumerate(valid) for right in valid[i + 1:]
        if (int(left["dhash64"], 16) ^ int(right["dhash64"], 16)).bit_count() <= 5
    ]
    write_json(args.output / "audit.json", {
        "contract_version": "madrid-photo-fitness-audit/v1",
        "metadata_total_unique": len(all_photos), "regions": summary, "sample": downloaded,
        "decoded_photos": len(valid), "sample_bytes": sum(row["size_bytes"] for row in valid),
        "reused_photos": sum(row.get("reused", False) for row in valid),
        "sample_downloaded_bytes": sum(row["size_bytes"] for row in valid if not row.get("reused")),
        "sample_exact_pixel_duplicates": len(valid) - len({row["pixel_sha256"] for row in valid}),
        "sample_near_duplicate_pairs_dhash_le_5": near_duplicates, "ground_truth_used": False,
        "limitations": ["La banda de borde de 3 m es de diagnóstico. No estima precisión GPS.",
                        "La geometría de cono no determina visibilidad, oclusión ni escena interior de edificios.",
                        "La aptitud visual se revisa por separado y la muestra no estima aceptación global."],
    })


if __name__ == "__main__":
    main()
