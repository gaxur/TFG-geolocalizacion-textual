"""Cotejo post-freeze de las siete referencias development autorizadas."""

import argparse
from hashlib import file_digest, sha256
import json
from math import isfinite
from pathlib import Path
import sys

from shapely.geometry import Point, shape
from shapely.ops import transform
from shapely.strtree import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.tfg_phase0.crs import wgs84_to_epsg25830


QUERY_IDS = ("H27", "H28", "H29", "H31", "H33", "H36", "H37")


def file_sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def verify(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path, expected=None):
    blob = path.read_bytes()
    if expected is not None:
        verify(sha256(blob).hexdigest() == expected, f"hash divergente: {path.name}")
    return json.loads(blob)


def select(rows):
    selected = [row for row in rows if row.get("query_id") in QUERY_IDS]
    verify(len(selected) == len(QUERY_IDS) and {row["query_id"] for row in selected} == set(QUERY_IDS),
           "faltan referencias autorizadas o existen duplicados")
    return {row["query_id"]: row for row in selected}


def audit(campaign, cohort_path, profile_path, spatial_path):
    annotations = campaign / "remote-campaign-annotations.frozen.json"
    asset_manifest = campaign / "assets-hashed.json"
    ranking_path = campaign / "ct2l-top100.json"
    source = select(read(annotations)["observations"])
    cohort_doc = read(cohort_path)
    cohort = select(cohort_doc["queries"])
    assets = select(row for row in read(asset_manifest)["assets"] if row["role"] == "reference_annotation_only")
    historic = read(ranking_path)
    verify(historic["inputs"]["coordinates_used_for_retrieval"] is False
           and historic["inputs"]["ground_truth_used"] is False and cohort_doc["partition"] == "development",
           "expediente histórico no aislado")
    historical = {
        q["query_id"]: (q, rank)
        for q, rank in zip(historic["queries"], historic["rankings"], strict=True) if q["query_id"] in QUERY_IDS
    }
    profile = read(profile_path)
    catalog = profile["session_search_area"]["catalog_identity"]
    layer_path = profile_path.parent / "cells-centro-retiro-50m.geojson"
    layer = read(layer_path, profile["files"][layer_path.name]["sha256"])
    attrs = [feature["properties"] for feature in layer["features"]]
    verify(len(attrs) == catalog["candidate_count"] == 1671
           and len({row["candidate_id"] for row in attrs}) == 1671
           and {row["region"] for row in attrs} == {"centro", "retiro"}
           and {row["cell_size_m"] for row in attrs} == {50},
           "galería activa incompatible")
    def project(longitude, latitude):
        return wgs84_to_epsg25830(latitude, longitude)

    cells = [transform(project, shape(feature["geometry"])) for feature in layer["features"]]
    grid = STRtree(cells)
    spatial = read(spatial_path)
    qualified_rankings = {}
    for entry in spatial["sessions"]:
        state = read(Path(entry["path"]), entry["sha256"])
        identity = state["rankings"][0]["catalog_identity"]
        if identity == catalog:
            qualified_rankings[sha256(state["description"].encode()).hexdigest()] = entry["sha256"]
    for entry in spatial["released_retrievals"]:
        # El histórico sintético no incluye vínculo a ID de observación ni al texto original.
        read(Path(entry["path"]), entry["sha256"])

    records = []
    for query_id in QUERY_IDS:
        row, frozen, asset = source[query_id], cohort[query_id], assets[query_id]
        original, reference = row["description"], row["reference_asset"]
        text = original["text_es"]
        text_sha = sha256(text.encode()).hexdigest()
        query, ranking = historical[query_id]
        verify(row["partition"] == "development" and row["lifecycle_status"] == "frozen"
               and row["freeze"]["edited_after_freeze"] is False and original["human_reviewed"] is True
               and row["human_review"]["status"] == "approved" and row["human_review"]["rankings_seen"] is False
               and frozen["description_es"] == query["text"] == text
               and frozen["description_sha256"] == query["text_sha256"] == text_sha
               and query["annotation_sha256"] == row["freeze"]["canonical_sha256"],
               f"identidad o descripción divergente: {query_id}")
        verify(reference["role"] == "reference_only_not_vlm_input" and reference["source"]["provider"] == "Mapillary"
               and reference["image_id"] == frozen["reference_image"]["image_id"] == asset["image_id"]
               and reference["download"]["sha256"] == frozen["reference_image"]["sha256"] == asset["sha256"]
               and asset["status"] == "downloaded" and bool(asset["attribution"]) and bool(asset["license"]),
               f"referencia documental divergente: {query_id}")
        image_path = campaign / asset["logical_path"]
        verify(image_path.is_file() and image_path.stat().st_size == asset["size_bytes"]
               and file_sha(image_path) == asset["sha256"], f"imagen archivada divergente: {query_id}")
        position = reference["position"]
        verify(position["crs"] == "EPSG:4326" and position["observer_position_estimate"] == "reference_camera_coordinate",
               f"tipo de coordenada inesperado: {query_id}")
        longitude, latitude = position["reported_longitude"], position["reported_latitude"]
        verify(isfinite(latitude) and isfinite(longitude) and -90 <= latitude <= 90 and -180 <= longitude <= 180,
               f"coordenada inválida: {query_id}")
        point = Point(*project(longitude, latitude))
        covered = grid.query(point, predicate="covered_by")
        nearest = int(grid.nearest(point))
        expansion_rank_sha = qualified_rankings.get(text_sha)
        blockers = ["camera_proxy_without_verified_observer_position"]
        if position["accuracy_status"] == "unknown" or position["reported_accuracy_m"] is None:
            blockers.append("accuracy_unknown")
        if expansion_rank_sha is None:
            blockers.append("no_matching_expanded_ranking")
        records.append(dict(
            query_id=query_id, description_sha256=text_sha, reference_sha256=asset["sha256"],
            annotation_sha256=query["annotation_sha256"], reference_provider="mapillary",
            position_source=position["coordinate_source"], reported_accuracy_m=position["reported_accuracy_m"],
            precision_status=position["accuracy_status"], historical_gallery=ranking["gallery_id"],
            historical_candidate_count=ranking["gallery_count"], expanded_ranking_sha256=expansion_rank_sha,
            nominal_cells=[{key: attrs[int(i)][key] for key in ("candidate_id", "region")}
                           for i in sorted(covered)],
            distance_to_catalog_m=round(point.distance(cells[nearest]), 2),
            distance_to_nearest_cell_boundary_m=round(point.distance(cells[nearest].boundary), 2),
            eligible_recall=False, eligible_georecall=False, exclusions=blockers,
        ))
    return dict(contract_version="expanded-development-reference-audit-v1", partition="development",
                catalog=catalog, records=records, geographic_metrics=None,
                reference_used_in_inference=False,
                inputs={p.name: file_sha(p) for p in (annotations, asset_manifest, ranking_path, cohort_path,
                                                       profile_path, layer_path, spatial_path)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("campaign", "cohort", "profile", "spatial", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    report = audit(args.campaign, args.cohort, args.profile, args.spatial)
    args.output.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps({"checked": len(report["records"]), "geographic_metrics": report["geographic_metrics"]}))


if __name__ == "__main__":
    main()
