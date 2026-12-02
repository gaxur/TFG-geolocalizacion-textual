#!/usr/bin/env python3
"""Materializa PANO, ATLAS_4 y MULTI_4 desde los artefactos DQ-DEV.6.70."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dialoguevpr_visual_direct_v3 import build_request, review_schema  # noqa: E402
from research.dialoguevpr_visual_input_v3 import CONFIGURATIONS, select_views  # noqa: E402
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic  # noqa: E402


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, document: dict) -> None:
    finalize_public_json_atomic(output_path=path, document=document)


def build_atlas(paths: list[Path], output: Path) -> None:
    atlas = Image.new("RGB", (2048, 2048), "black")
    draw = ImageDraw.Draw(atlas)
    for index, (yaw, path) in enumerate(zip((0, 90, 180, 270), paths, strict=True)):
        with Image.open(path) as source:
            if source.size != (1024, 1024):
                raise ValueError("perspectiva histórica incompatible")
            tile = source.convert("RGB")
        x = (index % 2) * 1024
        y = (index // 2) * 1024
        atlas.paste(tile, (x, y))
        draw.rectangle((x + 12, y + 12, x + 148, y + 58), fill="black")
        draw.text((x + 24, y + 24), f"YAW {yaw:03d}", fill="white")
    atlas.save(output, format="JPEG", quality=95, subsampling=0, optimize=False, progressive=False)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output DQ-DEV.6.71 preexistente")
    package = json.loads((args.source_root / "blind/package.json").read_text(encoding="utf-8"))
    if package.get("contract_version") != "dq-dev670-blind-perspective-comparison-v1":
        raise SystemExit("package DQ-DEV.6.70 incompatible")
    media = args.output_root / "blind/media"
    media.mkdir(parents=True)
    records = []
    for candidate_group, view in zip(("A", "B"), package["views"], strict=True):
        panorama_source = args.source_root / "blind" / view["original"]["logical_path"]
        panorama_target = media / f"GROUP-{candidate_group}-PANO.jpg"
        if sha256(panorama_source) != view["original"]["sha256"]:
            raise SystemExit("hash panorámico incompatible")
        shutil.copyfile(panorama_source, panorama_target)
        records.append(
            {
                "candidate_group": candidate_group,
                "image_alias": f"{candidate_group}-PANO",
                "role": "panorama",
                "yaw_deg": None,
                "logical_path": f"media/{panorama_target.name}",
                "sha256": sha256(panorama_target),
                "resolution": [1024, 512],
            }
        )
        perspective_paths = []
        for perspective in view["perspectives"]:
            yaw = int(perspective["parameters"]["yaw_deg"])
            source = args.source_root / "blind" / perspective["logical_path"]
            target = media / f"GROUP-{candidate_group}-YAW-{yaw:03d}.jpg"
            if sha256(source) != perspective["sha256"]:
                raise SystemExit("hash de perspectiva incompatible")
            shutil.copyfile(source, target)
            perspective_paths.append(target)
            records.append(
                {
                    "candidate_group": candidate_group,
                    "image_alias": f"{candidate_group}-YAW-{yaw:03d}",
                    "role": "rectilinear_perspective",
                    "yaw_deg": yaw,
                    "logical_path": f"media/{target.name}",
                    "sha256": sha256(target),
                    "resolution": [1024, 1024],
                }
            )
        atlas = media / f"GROUP-{candidate_group}-ATLAS-4.jpg"
        build_atlas(perspective_paths, atlas)
        records.append(
            {
                "candidate_group": candidate_group,
                "image_alias": f"{candidate_group}-ATLAS-4",
                "role": "rectilinear_atlas_4",
                "yaw_deg": None,
                "logical_path": f"media/{atlas.name}",
                "sha256": sha256(atlas),
                "resolution": [2048, 2048],
                "constituent_yaws_deg": [0, 90, 180, 270],
            }
        )
    requests = {}
    selections = {}
    for configuration in CONFIGURATIONS:
        selected = select_views(records, configuration)
        selections[configuration] = selected
        request_groups = {
            group: [
                {"image_alias": row["image_alias"], "role": row["role"], "yaw_deg": row["yaw_deg"]}
                for row in selected[group]
            ]
            for group in ("A", "B")
        }
        request = build_request(image_groups=request_groups, configuration=configuration)
        request["images"] = [row for group in ("A", "B") for row in selected[group]]
        request["input_resolution_class"] = "1024-cache-derived"
        write(args.output_root / f"request-{configuration.casefold()}.json", request)
        requests[configuration] = {
            "logical_path": f"request-{configuration.casefold()}.json",
            "sha256": sha256(args.output_root / f"request-{configuration.casefold()}.json"),
            "images_per_candidate": len(selected["A"]),
        }
    blind = {
        "schema_version": "1.0",
        "contract_version": "dq-dev671-blind-visual-input-package-v1",
        "status": "CPU_INPUTS_PREPARED_GPU_NOT_AUTHORIZED",
        "records": records,
        "selections": selections,
        "candidate_identity_hidden": True,
        "ground_truth_used": False,
        "rankings_used": False,
        "automatic_view_preference": False,
    }
    write(args.output_root / "blind/package.json", blind)
    review = {
        "schema_version": "1.0",
        "contract_version": "dq-dev671-blind-visual-input-review-v1",
        "reviewer": None,
        "reviewed_at_utc": None,
        "comparisons": {
            configuration: {
                "geometry_less_distorted": None,
                "architectural_detail_improved": None,
                "critical_context_lost": None,
                "candidate_comparability_preserved": None,
                "bilateral_permanent_difference_identified": None,
                "notes_es": None,
            }
            for configuration in ("PANO", "ATLAS_4")
        },
        "preferred_first_pilot": None,
        "automatic_promotion": False,
        "generation_output_review_schema": review_schema(),
    }
    write(args.output_root / "blind/review.template.json", review)
    experiment = {
        "schema_version": "1.0",
        "contract_version": "dq-dev671-controlled-experiment-v1",
        "status": "PENDING_GPU_AUTHORIZATION",
        "first_pilot": ["PANO", "ATLAS_4"],
        "first_pilot_factor": "projection_representation_with_constant_one_image_per_candidate",
        "deferred_ablations": ["ATLAS_4_vs_MULTI_4_for_image_count", "1024_vs_2048_within_same_representation"],
        "constants": ["model", "prompt", "schema", "candidates", "validators", "generation_budget"],
        "measurements_required": ["input_tokens", "effective_pixel_resize", "latency_ms", "peak_cuda_bytes", "output_tokens"],
        "requests": requests,
        "inferences_first_pilot": 2,
        "model_loads_first_pilot": 1,
        "automatic_retries": 0,
        "scientific_improvement_claimed": False,
    }
    write(args.output_root / "experiment.json", experiment)
    manifest = {
        "schema_version": "1.0",
        "contract_version": "dq-dev671-visual-input-preparation-v1",
        "status": "VISUAL_INPUTS_PREPARED_WITH_1024_ASSETS_2048_BLOCKED",
        "source_manifest_sha256": sha256(args.source_root / "manifest.json"),
        "blind_package_sha256": sha256(args.output_root / "blind/package.json"),
        "review_template_sha256": sha256(args.output_root / "blind/review.template.json"),
        "experiment_sha256": sha256(args.output_root / "experiment.json"),
        "records": len(records),
        "gpu_used": False,
        "models_used": False,
        "originals_modified": False,
        "high_resolution_acquisition_status": "BLOCKED_PENDING_EXPLICIT_2048_AUTHORIZATION",
    }
    write(args.output_root / "manifest.json", manifest)
    print(json.dumps({"status": manifest["status"], "sha256": sha256(args.output_root / "manifest.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
