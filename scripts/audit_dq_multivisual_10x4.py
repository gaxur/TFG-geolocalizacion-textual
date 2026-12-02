"""Auditoría Mapillary cache-only de Top-10 CT2L y processor DQ-Pilot, sin inferencia."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from functools import lru_cache
from itertools import combinations
from math import prod
import os
from pathlib import Path
from time import perf_counter

from PIL import Image, ImageDraw, ImageOps
from research.dq_pilot_flexible_v1 import CONCISE_SYSTEM_PROMPT
from research.dq_pilot_real_adapters_v1 import native_dialogue_history
from scripts.audit_d110_mapillary_cell_coverage import technical_metrics
from scripts.check_dq_pilot53_processor import check_checkpoint_files
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from src.tfg_phase0.camera_candidate_spatial import (
    annotate_ambiguity, circular_difference_degrees, classify_camera_candidate, square_metrics, wgs84_to_epsg25830,
)

ELIGIBLE = ("camera_inside_candidate", "camera_outside_view_compatible")
MAX_PHOTOS = 4
MIN_DHASH_DISTANCE = 7


def local_inventory(inventory, cache):
    metadata = {}
    for path in sorted((cache/"metadata").glob("*.json")):
        row = read(path)
        if (row.get("status") == "downloaded"
                and datetime.fromisoformat(row["retention_deadline_utc"]) > datetime.now(timezone.utc)):
            logical = Path(row["logical_path"])
            source = cache/logical
            if not logical.is_absolute() and ".." not in logical.parts and source.is_file() and not source.is_symlink():
                metadata[str(row["image_id"])] = {**row, "path":source}
    return [(row, metadata.get(str(row["image_id"]))) for row in inventory["images"]]


def associations(candidates, inventory):
    rows = []
    projected = [(photo, asset, wgs84_to_epsg25830(photo["latitude"], photo["longitude"]))
                 for photo, asset in inventory]
    for candidate in candidates:
        x, y = wgs84_to_epsg25830(candidate["latitude"], candidate["longitude"])
        for photo, asset, (camera_x, camera_y) in projected:
            if square_metrics(camera_x, camera_y, x, y)["surface_distance_m"] > 100:
                continue
            geometry = classify_camera_candidate(photo, dict(center_easting_m=x, center_northing_m=y))
            rows.append({**geometry, "candidate_id":candidate["candidate_id"], "photo":photo,
                         "global_record_id":str(photo["image_id"]), "asset":asset})
    return annotate_ambiguity(rows)


def priority(row, selected):
    photo, geom = row["photo"], row
    sequences = {other["photo"]["sequence_id"] for other in selected}
    heading = photo["orientation_degrees"]
    angles = [circular_difference_degrees(heading, other["photo"]["orientation_degrees"])
              for other in selected if heading is not None and other["photo"]["orientation_degrees"] is not None]
    direction_gain = min(angles, default=0)
    score = photo["quality_score"]
    return (ELIGIBLE.index(geom["classification"]),
            photo["sequence_id"] is None or photo["sequence_id"] in sequences, -direction_gain,
            geom["surface_distance_m"], -(score if score is not None else -1),
            geom["center_distance_m"], str(photo["image_id"]))


@lru_cache(maxsize=None)
def observe_file(path, size, sha256):
    if path.stat().st_size != size or file_digest(path.read_bytes()) != sha256:
        return None
    try:
        return technical_metrics(path)
    except (OSError, ValueError):
        return None


def select(candidates, rows):
    choices, selected, coverage = [], [], []
    for index, candidate in enumerate(candidates, start=1):
        candidates_rows = [row for row in rows if row["candidate_id"] == candidate["candidate_id"]]
        eligible = [row for row in candidates_rows if row["classification"] in ELIGIBLE]
        available, screened = [row for row in eligible if row["asset"]], []
        for row in available:
            asset = row["asset"]
            metrics = observe_file(asset["path"], asset["size_bytes"], asset["sha256"])
            if metrics and not metrics["automatic_warnings"]:
                screened.append({**row, "metrics":metrics})
        choices.append(screened)
        selected.append([])
        coverage.append(dict(candidate_ref=f"C{index:02}", candidate_id=candidate["candidate_id"],
                             rank=candidate["rank"], eligible_inventory=len(eligible),
                             eligible_with_local_file=len(available), eligible_technical=len(screened),
                             interior_technical=sum(r["classification"]==ELIGIBLE[0] for r in screened)))
    used_ids, used_hashes, hashes = set(), set(), []
    for _ in range(MAX_PHOTOS):
        for local, pool in zip(selected, choices, strict=True):
            for row in sorted(pool, key=lambda r:priority(r, local)):
                asset, photo = row["asset"], row["photo"]
                dhash = int(row["metrics"]["perceptual_hash"], 16)
                identifier = str(photo["image_id"])
                if (identifier in used_ids or asset["sha256"] in used_hashes
                        or any((dhash ^ other).bit_count() < MIN_DHASH_DISTANCE for other in hashes)):
                    continue
                local.append(row)
                used_ids.add(identifier)
                used_hashes.add(asset["sha256"])
                hashes.append(dhash)
                break
    return selected, coverage


def photo_record(row, *, label):
    photo, asset = row["photo"], row["asset"]
    return dict(ref=label, mapillary_id=str(photo["image_id"]),
                sha256=asset["sha256"], logical_path=asset["logical_path"],
                sequence_id=photo["sequence_id"], orientation_degrees=photo["orientation_degrees"],
                camera_type=photo["camera_type"], quality_score=photo["quality_score"],
                association=row["classification"], position_relation=row["position_relation"],
                surface_distance_m=row["surface_distance_m"], technical=row["metrics"],
                attribution=asset["attribution"], license=asset["license"], source_page_url=asset["source_page_url"])


def resized(path, edge=None):
    with Image.open(path) as input_image:
        image = input_image.convert("RGB")
    if edge:
        image.thumbnail((edge, edge), Image.Resampling.LANCZOS)
    return image


def montage(selected, output):
    sheet = Image.new("RGB", (920, 10*140), "#f4f4f4")
    pen = ImageDraw.Draw(sheet)
    for idx, group in enumerate(selected):
        pen.text((8, idx*140+8), f"C{idx+1:02}", fill="black")
        for slot, row in enumerate(group):
            with resized(row["asset"]["path"], 202) as image:
                image.thumbnail((202, 110), Image.Resampling.LANCZOS)
                x, y = 64+212*slot, idx*140
                sheet.paste(image, (x, y))
                pen.text((x, y+113), f"F{slot+1} · {row['photo']['camera_type']}", fill="black")
    sheet.save(output/"panel-contact-sheet.jpg", quality=88)
    sheet.close()


def variant_messages(selected, history, *, edge=None, limit=MAX_PHOTOS, mosaic=False):
    content, opened = [], []
    for index, group in enumerate(selected, start=1):
        label = f"C{index:02}"
        group = group[:limit]
        photos = [f"{label}-F{n}" for n in range(1, len(group)+1)]
        content.append(dict(type="text", text=f"Candidate {label}: {len(group)} verified view(s).\n"))
        if mosaic and group:
            composite = Image.new("RGB", (672, 672), "#808080")
            for position, row in enumerate(group):
                with resized(row["asset"]["path"], 336) as image:
                    x = 336*(position % 2) + (336-image.width)//2
                    y = 336*(position//2) + (336-image.height)//2
                    composite.paste(image, (x,y))
            content.append(dict(type="text", text=f"{', '.join(photos)}, tiles in row-major order. Gray is padding.\n"))
            content.append(dict(type="image", image=composite))
            opened.append(composite)
        else:
            for photo_label, row in zip(photos,group,strict=True):
                image = resized(row["asset"]["path"], edge)
                content.extend((dict(type="text", text=f"View {photo_label}:\n"), dict(type="image", image=image)))
                opened.append(image)
    content.append(dict(type="text", text=f"\nDialogue History:\n{history}"))
    return [
        dict(role="system", content=CONCISE_SYSTEM_PROMPT),
        dict(role="user", content=content),
    ], opened


def measure(processor, selected, history, ids, merge_size, kv_token_bytes, weights_bytes, settings):
    messages, images = variant_messages(selected, history, **settings)
    try:
        started = perf_counter()
        arr = processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                            return_dict=True, return_tensors="pt")
        seconds = perf_counter()-started
        require(all(t.device.type == "cpu" for t in arr.values()), "precálculo fuera de CPU")
        grids = arr.image_grid_thw.tolist()
        count = sum(prod(shape)//merge_size**2 for shape in grids)
        require(count == int((arr.input_ids==ids).sum()), "marcadores visuales divergentes")
        total = arr.input_ids.shape[1]
        raw_pixels = arr.pixel_values.numel()*arr.pixel_values.element_size()
        kv = int(total+1024)*kv_token_bytes
        return dict(images=len(images), input_tokens=total, visual_tokens=count, text_and_control_tokens=total-count,
                    input_with_generation_cap=total+1024, image_grid_thw=grids,
                    visual_tokens_per_image=[prod(shape)//merge_size**2 for shape in grids],
                    processor_tensor_bytes=raw_pixels, kv_full_bf16_bytes=kv, weights_bf16_bytes=weights_bytes,
                    accounted_subset_bytes=raw_pixels+kv+weights_bytes, processor_seconds=seconds)
    finally:
        for image in images:
            image.close()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for field in ("context","inventory","cache","checkpoint","output"):
        ap.add_argument("--"+field, type=Path, required=True)
    args=ap.parse_args()
    require(os.environ.get("CUDA_VISIBLE_DEVICES") == "" and os.environ.get("HF_HUB_OFFLINE") == "1"
            and os.environ.get("TRANSFORMERS_OFFLINE") == "1", "usar solo CPU y modo offline")
    check_checkpoint_files(args.checkpoint)
    context = read(args.context)
    ranking = context["ranking"]
    require(digest(ranking) == context["ranking_sha256"] and ranking["ground_truth_used"] is False,
            "ranking E1 divergente")
    candidates = ranking["results"][:10]
    require([r["rank"] for r in candidates] == list(range(1,11)), "top-10 incompleto")
    inventory = local_inventory(read(args.inventory), args.cache.resolve(strict=True))
    selected, coverage = select(candidates, associations(candidates, inventory))
    for row, group in zip(coverage, selected, strict=True):
        row["selected"] = [photo_record(entry, label=f"{row['candidate_ref']}-F{i}")
                           for i, entry in enumerate(group,1)]
        row["distinct_known_sequences"] = len({p["sequence_id"] for p in row["selected"] if p["sequence_id"]})
    require(sum(map(len, selected)) > 0, "sin fotos seleccionadas")

    from transformers import AutoProcessor
    processor = AutoProcessor.from_pretrained(args.checkpoint, local_files_only=True, trust_remote_code=False)
    tokenizer = processor.tokenizer
    config = read(args.checkpoint/"config.json")["text_config"]
    manifest = read(args.checkpoint/"atlas-checkpoint-manifest.json")
    weights = sum(row["size_bytes"] for row in manifest["shards"])
    kv_token_bytes = 2*config["num_hidden_layers"]*config["num_key_value_heads"]*(
        config["hidden_size"]//config["num_attention_heads"])*2
    history = native_dialogue_history(context["original_description"], [
        dict(index=row["index"], question_original=row["question_original"], answer_literal=row["answer"]["literal"])
        for row in context["turns"]])
    settings = {
        "native_cache": {}, "edge_560": {"edge":560}, "edge_448":{"edge":448},
        "one_per_candidate_560": {"edge":560,"limit":1}, "two_per_candidate_560": {"edge":560,"limit":2},
        "mosaic_672": {"mosaic":True},
    }
    measures = {name:measure(processor, selected, history, tokenizer.convert_tokens_to_ids("<|image_pad|>"),
                             processor.image_processor.merge_size, kv_token_bytes, weights, policy)
                for name, policy in settings.items()}
    flat = [photo for row in coverage for photo in row["selected"]]
    distances = [(int(a["technical"]["perceptual_hash"],16)^int(b["technical"]["perceptual_hash"],16)).bit_count()
                 for a,b in combinations(flat,2)]
    evidence = dict(experiment="DQ-FLEX-MULTIVISUAL-10X4", stage=context["stage"],
                    source_ranking_sha256=context["ranking_sha256"], inventory_sha256=file_digest(args.inventory.read_bytes()),
                    history_sha256=file_digest(history.encode()), candidates=coverage, maximum_photos=MAX_PHOTOS,
                    selected_photos=len(flat), exact_unique=len({p["sha256"] for p in flat}),
                    min_selected_pair_dhash_distance=min(distances, default=None),
                    settings=settings, processor_measured=measures, checkpoint_revision=manifest["revision"],
                    text_context_limit=config["max_position_embeddings"], kv_token_bytes=kv_token_bytes,
                    ground_truth_used=False, downloads=0, weights_loaded=False, inferences=0,
                    geometric_association_requires_perceptual_review=True)
    args.output.mkdir(mode=0o700)
    publish(args.output/"audit.json", native_bytes(evidence))
    montage(selected,args.output)


if __name__ == "__main__":
    main()
