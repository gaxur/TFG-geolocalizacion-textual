#!/usr/bin/env python3
"""Auditoría CPU D110 de cobertura Mapillary; no selecciona ni reemplaza imágenes."""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from pathlib import Path
from typing import Any

from PIL import Image, ImageFilter, ImageStat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dialogue_visual_generative_v1 import load_cache_manifest
from src.tfg_phase0.camera_candidate_spatial import annotate_ambiguity, classify_camera_candidate


def canonical_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def file_sha256(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def dhash(path: Path) -> str:
    with Image.open(path) as image:
        pixels = list(image.convert("L").resize((9, 8)).getdata())
    value = 0
    for row in range(8):
        for column in range(8):
            value = (value << 1) | (pixels[row * 9 + column] > pixels[row * 9 + column + 1])
    return f"{value:016x}"


def technical_metrics(path: Path) -> dict[str, Any]:
    with Image.open(path) as image:
        image.load()
        gray = image.convert("L")
        stat = ImageStat.Stat(gray)
        histogram = gray.histogram()
        pixels = gray.width * gray.height
        dark = sum(histogram[:16]) / pixels
        bright = sum(histogram[240:]) / pixels
        edge_variance = float(ImageStat.Stat(gray.filter(ImageFilter.FIND_EDGES)).var[0])
        width, height = image.size
    warnings = []
    if dark >= 0.8:
        warnings.append("extreme_dark_fraction")
    if bright >= 0.8:
        warnings.append("extreme_bright_fraction")
    if float(stat.stddev[0]) < 12:
        warnings.append("very_low_global_contrast")
    if edge_variance < 20:
        warnings.append("very_low_edge_variance_possible_blur_or_uniformity")
    if min(width, height) < 480:
        warnings.append("small_downloaded_dimensions")
    return {
        "width_px": width,
        "height_px": height,
        "grayscale_mean": float(stat.mean[0]),
        "grayscale_stddev": float(stat.stddev[0]),
        "dark_fraction_0_15": dark,
        "bright_fraction_240_255": bright,
        "edge_variance": edge_variance,
        "automatic_warnings": warnings,
        "automatic_metrics_are_not_human_quality_decisions": True,
        "perceptual_hash": dhash(path),
        "perceptual_hash_algorithm": "dhash-9x8-grayscale-v1",
    }


def orientation_band(row: dict[str, Any]) -> str:
    if row["fov_basis"] == "omnidirectional_camera_type":
        return "panoramic"
    difference = row.get("circular_difference_degrees")
    if difference is None:
        return "unknown"
    if difference <= 45:
        return "toward_center_le45"
    if difference <= 90:
        return "toward_center_le90"
    return "away_gt90"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--d109-package", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    package = json.loads(args.d109_package.read_text(encoding="utf-8"))
    if package.get("outputs_present") != 0 or package.get("status") != "prepared_awaiting_authorization_and_outputs":
        raise ValueError("D109 no está en estado congelado sin outputs")
    catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
    inventory = json.loads(args.inventory.read_text(encoding="utf-8"))
    catalog_by_id = {row["candidate_id"]: row for row in catalog["candidates"]}
    inventory_images = [dict(row) for row in inventory["images"]]
    inventory_by_id = {str(row["image_id"]): row for row in inventory_images}
    cached = load_cache_manifest(args.cache_root)

    selected_by_slot = {}
    slots = []
    panels = {}
    for panel in package["panels"]:
        candidates = {row["candidate_ref"]: row for row in panel["candidates"]}
        panels[panel["query_id"]] = [row["candidate_id"] for row in panel["candidates"]]
        for image in panel["images"]:
            candidate = candidates[image["candidate_ref"]]
            slot_id = f"{panel['query_id']}:{image['candidate_ref']}"
            selected_by_slot[slot_id] = image["image_id"]
            slots.append({"slot_id": slot_id, "query_id": panel["query_id"], **candidate})

    technical_by_image = {}
    for image_id, metadata in cached.items():
        technical_by_image[image_id] = technical_metrics(Path(metadata["cache_path"]))

    records = []
    all_associations_by_panel = {}
    for query_id, candidate_ids in panels.items():
        panel_associations = []
        for candidate_id in candidate_ids:
            geometry = catalog_by_id[candidate_id]
            for image in inventory_images:
                spatial = classify_camera_candidate(image, geometry, cell_size_m=50.0, round_radius_m=100.0)
                if spatial["within_round"]:
                    panel_associations.append({
                        "global_record_id": str(image["image_id"]),
                        "image_id": str(image["image_id"]),
                        "candidate_id": candidate_id,
                        "sequence_id": image.get("sequence_id"),
                        "quality_score": image.get("quality_score"),
                        "width_px": image.get("width_px"),
                        "height_px": image.get("height_px"),
                        **spatial,
                    })
        all_associations_by_panel[query_id] = annotate_ambiguity(panel_associations)

    for slot in slots:
        rows = [row for row in all_associations_by_panel[slot["query_id"]] if row["candidate_id"] == slot["candidate_id"]]
        selected_id = selected_by_slot[slot["slot_id"]]
        alternatives = []
        for row in rows:
            image_id = row["image_id"]
            source = inventory_by_id[image_id]
            cached_row = cached.get(image_id)
            alternatives.append({
                "image_id": image_id,
                "selected_in_d109": image_id == selected_id,
                "cache_status": "cached_verified" if cached_row else "inventory_only_requires_authorized_download",
                "classification": row["classification"],
                "position_relation": row["position_relation"],
                "inside_interior": row["inside_interior"],
                "on_boundary": row["on_boundary"],
                "surface_distance_m": round(row["surface_distance_m"], 6),
                "center_distance_m": round(row["center_distance_m"], 6),
                "ambiguity_status": row["ambiguity_status"],
                "competing_candidate_count": row["competing_candidate_count"],
                "fov_basis": row["fov_basis"],
                "orientation_band": orientation_band(row),
                "heading_degrees": row.get("heading_degrees"),
                "center_bearing_degrees": row.get("center_bearing_degrees"),
                "circular_difference_degrees": row.get("circular_difference_degrees"),
                "sequence_id": source.get("sequence_id"),
                "quality_score": source.get("quality_score"),
                "source_width_px": source.get("width_px"),
                "source_height_px": source.get("height_px"),
                "technical_quality": technical_by_image.get(image_id),
                "human_quality_status": "not_reviewed_for_d110",
                "relevance_status": "not_reviewed",
                "representativeness_status": "not_reviewed",
            })
        cached_rows = [row for row in alternatives if row["cache_status"] == "cached_verified"]
        eligible_cached = [row for row in cached_rows if row["classification"] in {"camera_inside_candidate", "camera_outside_view_compatible"}]
        warning_free = [row for row in eligible_cached if not row["technical_quality"]["automatic_warnings"]]
        distinct_sequences = {row["sequence_id"] or f"image:{row['image_id']}" for row in warning_free}
        distinct_bands = {row["orientation_band"] for row in warning_free}
        selected = next(row for row in alternatives if row["selected_in_d109"])
        records.append({
            **slot,
            "selected_image": selected,
            "availability": {
                "inventory_within_surface_100m": len(alternatives),
                "inventory_strict_interior": sum(row["inside_interior"] for row in alternatives),
                "inventory_boundary": sum(row["on_boundary"] for row in alternatives),
                "inventory_exterior_view_compatible": sum(row["classification"] == "camera_outside_view_compatible" for row in alternatives),
                "inventory_ambiguous": sum(row["ambiguity_status"] == "spatially_ambiguous" for row in alternatives),
                "inventory_orientation_insufficient": sum(row["classification"] == "insufficient_orientation_metadata" for row in alternatives),
                "inventory_orientation_incompatible": sum(row["classification"] == "orientation_incompatible" for row in alternatives),
                "cached_within_surface_100m": len(cached_rows),
                "cached_strict_interior": sum(row["inside_interior"] for row in cached_rows),
                "cached_exterior_view_compatible": sum(row["classification"] == "camera_outside_view_compatible" for row in cached_rows),
                "cached_eligible_geometry": len(eligible_cached),
                "cached_eligible_warning_free": len(warning_free),
                "cached_warning_images": sum(bool(row["technical_quality"]["automatic_warnings"]) for row in cached_rows),
                "cached_distinct_sequences_warning_free": len(distinct_sequences),
                "cached_distinct_orientation_bands_warning_free": len(distinct_bands),
                "estimated_capacity_1_view": len(warning_free) >= 1,
                "estimated_capacity_2_complementary_views": len(distinct_sequences) >= 2,
                "estimated_capacity_3_complementary_views": len(distinct_sequences) >= 3,
                "capacity_is_metadata_and_cpu_estimate_not_human_acceptance": True,
            },
            "alternatives": sorted(alternatives, key=lambda row: (not row["inside_interior"], row["classification"] != "camera_inside_candidate", row["surface_distance_m"], row["center_distance_m"], row["image_id"])),
        })

    unique_selected = {row["selected_image"]["image_id"] for row in records}
    selected_reuse = {
        image_id: sum(row["selected_image"]["image_id"] == image_id for row in records)
        for image_id in sorted(unique_selected)
    }
    selected_technical = {image_id: technical_by_image[image_id] for image_id in unique_selected}
    selected_near_duplicate_pairs = []
    selected_ids = sorted(unique_selected)
    for index, left_id in enumerate(selected_ids):
        for right_id in selected_ids[index + 1:]:
            left = int(selected_technical[left_id]["perceptual_hash"], 16)
            right = int(selected_technical[right_id]["perceptual_hash"], 16)
            distance = (left ^ right).bit_count()
            if distance <= 6:
                selected_near_duplicate_pairs.append({"left_image_id": left_id, "right_image_id": right_id, "hamming_distance": distance})
    by_candidate = {}
    for row in records:
        by_candidate.setdefault(row["candidate_id"], []).append(row)
    candidate_summary = []
    for candidate_id, candidate_rows in sorted(by_candidate.items()):
        availability = candidate_rows[0]["availability"]
        candidate_summary.append({
            "candidate_id": candidate_id,
            "d109_slot_ids": [row["slot_id"] for row in candidate_rows],
            "d109_selected_image_ids": sorted({row["selected_image"]["image_id"] for row in candidate_rows}),
            "inventory_strict_interior": availability["inventory_strict_interior"],
            "cached_strict_interior": availability["cached_strict_interior"],
            "cached_eligible_geometry_min_across_panels": min(row["availability"]["cached_eligible_geometry"] for row in candidate_rows),
            "cached_eligible_geometry_max_across_panels": max(row["availability"]["cached_eligible_geometry"] for row in candidate_rows),
            "estimated_capacity_1_view_all_panel_contexts": all(row["availability"]["estimated_capacity_1_view"] for row in candidate_rows),
            "estimated_capacity_2_views_all_panel_contexts": all(row["availability"]["estimated_capacity_2_complementary_views"] for row in candidate_rows),
            "estimated_capacity_3_views_all_panel_contexts": all(row["availability"]["estimated_capacity_3_complementary_views"] for row in candidate_rows),
        })
    summary = {
        "slots": len(records),
        "unique_candidate_ids": len({row["candidate_id"] for row in records}),
        "selected_unique_images": len(unique_selected),
        "selected_reused_images": sum(count > 1 for count in selected_reuse.values()),
        "selected_slots_with_automatic_warnings": sum(bool(row["selected_image"]["technical_quality"]["automatic_warnings"]) for row in records),
        "slots_with_cached_strict_interior": sum(row["availability"]["cached_strict_interior"] > 0 for row in records),
        "slots_without_cached_strict_interior": sum(row["availability"]["cached_strict_interior"] == 0 for row in records),
        "slots_estimated_capacity_1_view": sum(row["availability"]["estimated_capacity_1_view"] for row in records),
        "slots_estimated_capacity_2_views": sum(row["availability"]["estimated_capacity_2_complementary_views"] for row in records),
        "slots_estimated_capacity_3_views": sum(row["availability"]["estimated_capacity_3_complementary_views"] for row in records),
        "inventory_associations": sum(row["availability"]["inventory_within_surface_100m"] for row in records),
        "cached_associations": sum(row["availability"]["cached_within_surface_100m"] for row in records),
        "selected_quality_score_min": min(row["selected_image"]["quality_score"] for row in records),
        "selected_quality_score_max": max(row["selected_image"]["quality_score"] for row in records),
        "selected_quality_score_mean": statistics.fmean(row["selected_image"]["quality_score"] for row in records),
        "selected_near_duplicate_pairs_hamming_le6": len(selected_near_duplicate_pairs),
        "cached_unique_images_audited": len(technical_by_image),
        "cached_unique_images_with_automatic_warnings": sum(bool(row["automatic_warnings"]) for row in technical_by_image.values()),
        "unique_candidates_with_cached_strict_interior": sum(row["cached_strict_interior"] > 0 for row in candidate_summary),
        "unique_candidates_without_cached_strict_interior": sum(row["cached_strict_interior"] == 0 for row in candidate_summary),
    }
    document = {
        "schema_version": "1.0",
        "contract_version": "d110-mapillary-cell-coverage-audit-v1",
        "audit_id": "",
        "status": "cpu_audit_no_selection_no_replacement",
        "protocol": {
            "cpu_only": True,
            "pixels_used_for_descriptive_quality_metrics": True,
            "pixels_used_to_modify_d109": False,
            "ground_truth_used": False,
            "reference_images_used": False,
            "vlm_used": False,
            "network_used": False,
            "downloads_performed": False,
            "h38_h61_used": False,
            "automatic_metrics_are_not_human_quality_or_relevance": True,
            "d109_artifacts_modified": False,
        },
        "inputs": {
            "d109_package_sha256": file_sha256(args.d109_package),
            "catalog_sha256": file_sha256(args.catalog),
            "inventory_sha256": file_sha256(args.inventory),
            "cache_root_role": "existing_local_cache_read_only",
        },
        "summary": summary,
        "selected_image_reuse": selected_reuse,
        "selected_near_duplicate_review_queue": selected_near_duplicate_pairs,
        "candidate_summary": candidate_summary,
        "records": records,
        "limitations": [
            "quality_score_semantics_not_defined_locally",
            "cpu_quality_warnings_are_screening_only",
            "dhash_is_not_semantic_similarity",
            "orientation_compatibility_is_not_visibility",
            "relevance_representativeness_and_complementarity_require_human_review",
            "inventory_only_images_require_separate_download_authorization",
        ],
    }
    document["audit_id"] = "d110-audit-sha256-" + hashlib.sha256(canonical_bytes({key: value for key, value in document.items() if key != "audit_id"})).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2).encode() + b"\n")
    print(json.dumps({"audit_id": document["audit_id"], **summary}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
