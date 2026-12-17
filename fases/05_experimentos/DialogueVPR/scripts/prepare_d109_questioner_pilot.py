#!/usr/bin/env python3
"""Prepara paneles D109 desde fuentes development congeladas, sin GT ni modelos."""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from research.dialogue_visual_compact_d105 import build_alias_map
from research.dialogue_visual_generative_v1 import build_cached_visual_context
from research.dialogue_visual_pilot_d109 import (
    PROTOCOL_ID,
    V1_PROMPT_VERSION,
    build_v1_prompt,
    canonical_bytes,
    digest,
    file_sha256,
    validate_prepared_package,
    validate_protocol,
)
from research.dialogue_visual_uncertainty_d106 import build_prompt as build_v0_prompt


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--cohort", type=Path, required=True)
    parser.add_argument("--rankings", type=Path, required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    config = load(args.config)
    validate_protocol(config)
    cohort = load(args.cohort)
    rankings = load(args.rankings)
    catalog = load(args.catalog)
    inventory = load(args.inventory)
    cohort_rows = {row["query_id"]: row for row in cohort["queries"]}
    source_hashes = {
        "config_sha256": file_sha256(args.config),
        "builder_sha256": file_sha256(Path(__file__)),
        "policy_module_sha256": file_sha256(ROOT / "research/dialogue_visual_pilot_d109.py"),
        "cohort_sha256": file_sha256(args.cohort),
        "rankings_sha256": file_sha256(args.rankings),
        "catalog_sha256": file_sha256(args.catalog),
        "inventory_sha256": file_sha256(args.inventory),
    }
    if source_hashes["catalog_sha256"] != "ad35d5cb3b602a9ce313e06e10f913f169430d62a948c0f5e77b396bc810f2aa":
        raise ValueError("catálogo 50 m inesperado")
    if source_hashes["inventory_sha256"] != "366e5d93a27348b168fbe8983d1d4eb2ff1c7bdfbe39a0dc463cbe782dabf626":
        raise ValueError("inventario Mapillary inesperado")

    inventory_by_id = {str(row["image_id"]): row for row in inventory["images"]}
    panels = []
    for query_id in config["panel_policy"]["query_ids"]:
        cohort_row = cohort_rows[query_id]
        baseline = rankings["queries"][query_id]["baseline_results"]
        if len(baseline) < 20:
            raise ValueError(f"ranking baseline insuficiente: {query_id}")
        ranking = {
            "gallery_id": "madrid-50m",
            "results": copy.deepcopy(baseline),
        }
        context = build_cached_visual_context(
            session_id=f"d109-{query_id.lower()}-development",
            iteration=0,
            description_original=cohort_row["description_es"],
            description_effective=cohort_row["description_es"],
            history=[],
            ranking=ranking,
            catalog=catalog,
            inventory=inventory,
            cache_root=args.cache_root,
            reserve_size=20,
            panel_candidates=4,
            protected_count=3,
            maximum_images=4,
            maximum_images_per_candidate=1,
            maximum_radius_m=100.0,
        )
        if context["coverage_summary"] != {
            "requested_candidates": 4,
            "covered_candidates": 4,
            "selected_images": 4,
            "evidence_sufficient_for_vlm": True,
        }:
            raise ValueError(f"cobertura no simétrica: {query_id}")
        aliases = build_alias_map(context)
        association_by_image = {row["image_id"]: row for row in context["associations"]}
        image_to_candidate = {
            image_id: candidate
            for candidate in context["candidates"]
            for image_id in candidate["selected_image_ids"]
        }
        candidates = []
        images = []
        for index, candidate in enumerate(context["candidates"], 1):
            candidates.append({
                "candidate_ref": f"S{index}",
                "candidate_id": candidate["candidate_id"],
                "ct2l_rank": candidate["ct2l_rank"],
                "ct2l_score": candidate["ct2l_score"],
                "protected_top3": candidate["protected_top3"],
            })
        candidate_ref = {row["candidate_id"]: row["candidate_ref"] for row in candidates}
        for index, image in enumerate(context["images"], 1):
            association = association_by_image[image["image_id"]]
            source = inventory_by_id[image["image_id"]]
            cache_metadata = load(args.cache_root / "metadata" / f"{image['image_id']}.json")
            cache_image = args.cache_root / cache_metadata["logical_path"]
            if file_sha256(cache_image) != image["sha256"]:
                raise ValueError(f"hash de imagen divergente: {image['image_id']}")
            images.append({
                "media_ref": f"M{index}",
                "candidate_ref": candidate_ref[image_to_candidate[image["image_id"]]["candidate_id"]],
                "image_id": image["image_id"],
                "sha256": image["sha256"],
                "size_bytes": image["size_bytes"],
                "media_type": image["media_type"],
                "license": image["license"],
                "attribution": image["attribution"],
                "downloaded_resolution": cache_metadata.get("downloaded_resolution"),
                "sequence_id": source.get("sequence_id"),
                "captured_at_epoch_ms": source.get("captured_at_epoch_ms"),
                "camera_type": source.get("camera_type"),
                "quality_score": source.get("quality_score"),
                "source_width_px": source.get("width_px"),
                "source_height_px": source.get("height_px"),
                "association": association,
                "visual_quality_status": "metadata_only_not_human_reviewed",
                "visual_diversity_status": "not_measured_without_pixel_review",
            })
        v0_prompt = build_v0_prompt(context, aliases)
        v1_prompt = build_v1_prompt(context, aliases)
        panel_core = {
            "query_id": query_id,
            "description_es": cohort_row["description_es"],
            "description_sha256": cohort_row["description_sha256"],
            "scene_stratum": cohort_row.get("scene_stratum"),
            "ranking_canonical_sha256": digest(ranking),
            "context_id": context["context_id"],
            "candidates": candidates,
            "images": images,
            "prompt_commitments": {
                "V0": {"version": "visual-question-uncertainty-host-v1", "sha256": digest(v0_prompt)},
                "V1": {"version": V1_PROMPT_VERSION, "sha256": digest(v1_prompt)},
            },
            "outputs": [],
        }
        panel_core["panel_id"] = f"d109-panel-sha256-{digest(panel_core)}"
        panels.append(panel_core)

    package = {
        "schema_version": "1.0",
        "contract_version": "dialogue-visual-questioner-pilot-package-d109-v1",
        "package_id": "",
        "protocol_id": PROTOCOL_ID,
        "status": "prepared_awaiting_authorization_and_outputs",
        "ground_truth_used": False,
        "reference_images_used": False,
        "reserved_sets_used": False,
        "vlm_outputs_used_for_selection": False,
        "evaluation_metrics_used_for_selection": False,
        "source_hashes": source_hashes,
        "panels": panels,
        "planned_outputs": len(panels) * 2,
        "outputs_present": 0,
    }
    package["package_id"] = f"d109-package-sha256-{digest(package)}"
    validate_prepared_package(package)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(json.dumps(package, ensure_ascii=False, indent=2, sort_keys=True).encode() + b"\n")
    print(json.dumps({"package_id": package["package_id"], "panels": len(panels), "outputs": 0}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
