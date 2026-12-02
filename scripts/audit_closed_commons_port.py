#!/usr/bin/env python3
"""Coteja cobertura y persistencia del puerto ordinario sobre un corpus público."""

import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from shapely.geometry import shape

from backend.atlas_api.dialogue_panel import ADAPTIVE_PROFILE, InsufficientPanel, ProfileBPanel
from backend.atlas_api.dialogue_sessions import DialogueSessions
from src.tfg_phase0.closed_commons import ClosedCommons
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.dialogue_text_blocks import canonical_bytes, digest
from src.tfg_phase0.expansion_profile import ExpansionProfile, checksum
from src.tfg_phase0.interactive_mapillary import photo_options
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--manifest-canonical-sha256", required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--profile-sha256", required=True)
    parser.add_argument("--witness-exclusion", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    profile = ExpansionProfile(ROOT, args.profile, args.profile_sha256)
    corpus = ClosedCommons(args.manifest, file_sha256=args.manifest_sha256,
                           canonical_sha256=args.manifest_canonical_sha256, profile_sha256=profile.seal)
    exclusion = PhotoExclusion.load(args.witness_exclusion, corpus.witness_exclusion_sha256)
    corpus.verify_witness_exclusion(exclusion)
    acquisition = corpus.port(profile.cells, exclusions=exclusion)
    points, utm, coverage = {}, {}, {}
    for cid in profile.ids:
        center = shape(profile.cells[cid]).centroid
        point = {"candidate_id": cid, "lat": center.y, "lon": center.x, "rank": 1}
        points[cid] = point
        utm[cid] = wgs84_to_epsg25830(center.y, center.x)
        coverage[cid] = photo_options([point], corpus.assets)[cid]

    def rows(ids):
        return [{**points[cid], "rank": rank} for rank, cid in enumerate(ids, 1)]

    def measure(groups):
        hist = Counter()
        reuse = []
        previous = set()
        for index, ids in enumerate(groups):
            reference = f"offline:{index}"
            selected, report = acquisition.acquire(rows(ids), reference=reference)
            acquisition.cache.release(reference)
            if report["image_metadata_requests"] or report["downloads"] or report["local_pages"]:
                raise ValueError("El puerto cerrado utilizó red")
            visible = {view["global_record_id"] for view in selected.values()}
            hist[len(selected)] += 1
            if index:
                reuse.append(len(visible & previous))
            previous = visible
        return {"panels": len(groups), "count_by_available": dict(sorted(hist.items())),
                "valid_panels": hist[9] + hist[10], "successive_photo_overlap": dict(sorted(Counter(reuse).items()))}

    rng = Random(20261130)
    anchors = rng.sample(profile.ids, 72)
    local_groups = []
    for anchor in anchors:
        x, y = utm[anchor]
        local_groups.append(sorted(utm, key=lambda cid: ((utm[cid][0] - x)**2 + (utm[cid][1] - y)**2, cid))[:10])
    dispersed_groups = [rng.sample(profile.ids, 10) for _ in anchors]

    positive = []
    for cid, options in coverage.items():
        if any(view["classification"] == "camera_inside_candidate" for view in options):
            positive.append(cid)
    with TemporaryDirectory() as output:
        panel = ProfileBPanel({"images": []}, None, Path(output), exclusions=exclusion)
        candidate_rows = rows(positive[:10])
        payload = {"candidates": candidate_rows, "ranking_sha256": digest(candidate_rows),
                   "visual_profile": ADAPTIVE_PROFILE, "minimum_images": 9}
        views, _ = acquisition.acquire(candidate_rows, reference="positive")
        content = panel(payload, selected_views=views)
        DialogueSessions.validate_panel(content, candidate_rows, "supervised", profile=ADAPTIVE_PROFILE, minimum=9)
        for image in content["images"]:
            path = Path(content["media_directory"]) / image["logical_path"]
            if checksum(path) != image["sha256"] or image["source"] != "commons":
                raise ValueError("Panel Commons sin identidad verificable")
        acquisition.cache.release("positive")
        views, _ = acquisition.acquire(candidate_rows, reference="positive-reload")
        if panel(payload, selected_views=views) != content:
            raise ValueError("La selección cerrada cambió al repetir los mismos candidatos")
        acquisition.cache.release("positive-reload")
        missing = rows([cid for cid, options in coverage.items() if not options][:10])
        views, _ = acquisition.acquire(missing, reference="shortage")
        try:
            panel({**payload, "candidates": missing}, selected_views=views)
        except InsufficientPanel as error:
            shortage = error.available
        else:
            raise ValueError("El selector admitió un panel por debajo del mínimo")

    regional = {}
    manifest = json.loads(profile.catalog.read_bytes())
    for region in manifest["regions"]:
        ids = [row["candidate_id"] for row in json.loads(profile.manifests[region["region"]]["f1"].read_bytes())["candidates"]]
        regional[region["region"]] = {"cells": len(ids), "covered": sum(bool(coverage[cid]) for cid in ids)}
    report = {
        "corpus_sha256": corpus.seal, "corpus_file_sha256": args.manifest_sha256,
        "photo_count": len(corpus.assets),
        "orientations_declared": sum(row["orientation_degrees"] is not None for row in corpus.assets.values()),
        "single_cell_coverage": sum(map(bool, coverage.values())), "catalog_cells": len(coverage),
        "available_views_per_cell": dict(sorted(Counter(len(options) for options in coverage.values()).items())),
        "covered_by_inside": len(positive), "regions": regional,
        "licenses": Counter(row["license"] for row in corpus.assets.values()),
        "tiles_with_photos": len({tuple(row["discovery_tile"]) for row in corpus.assets.values()}),
        "local_top10_proxy": measure(local_groups), "dispersed_top10_proxy": measure(dispersed_groups),
        "sampling_seed": 20261130, "actual_rankings_used": False, "ground_truth_used": False,
        "positive_control_photos": content["image_count"], "positive_control_persistence_passed": True,
        "negative_control_photos_available": shortage, "witness_exclusion_sha256": exclusion.seal,
        "operational_isolation_accredited": False, "model_inferences": 0,
    }
    with args.out.open("xb") as stream:
        stream.write(canonical_bytes(report))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
