#!/usr/bin/env python3
"""Sella los recursos de staging y las entradas de construcción para la ampliación."""

import argparse
from collections import Counter
import json
from pathlib import Path

from shapely.geometry import shape
from shapely.ops import transform
from shapely.strtree import STRtree

from .stage_madrid_expansion import hash_path, projected_cell, write_json
from src.tfg_phase0.crs import wgs84_to_epsg25830


def inspect_semantics(path, candidates):
    objects, categories, invalid = [], [], 0
    with path.open() as stream:
        for line in stream:
            row = json.loads(line)
            geom = shape(row["geometry"])
            if not geom.is_valid or geom.is_empty:
                invalid += 1
                continue
            objects.append(transform(lambda lon, lat: wgs84_to_epsg25830(lat, lon), geom))
            tags = row["properties"]
            categories.append("area" if geom.geom_type in {"Polygon", "MultiPolygon"} else
                              "street" if "highway" in tags else "other")
    idx = STRtree(objects)
    coverage = Counter()
    for candidate in candidates:
        values = {categories[i] for i in idx.query(projected_cell(candidate), predicate="intersects")}
        coverage.update(values)
    return {"indexed_geometries": len(objects), "invalid_excluded": invalid,
            "cells_intersecting_geometries_by_type": dict(coverage), "crs": "EPSG:25830"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("staging", "pbf-provenance", "pmtiles-audit", "context-provenance", "orthophoto",
                "cost-audit"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    args = parser.parse_args()
    staging = args.staging
    f1 = staging / "f1"
    osm = staging / "osm"
    staged = json.loads((f1 / "combined-search-manifest.json").read_bytes())
    pbf = json.loads(args.pbf_provenance.read_bytes())
    context = json.loads(args.context_provenance.read_bytes())["source"]
    if pbf["data_timestamp_utc"] != context["data_timestamp_utc"] or pbf["source_id"] != context["source_id"]:
        raise ValueError("Linaje OSM del mapa de contexto divergente")
    orthophoto = json.loads(args.orthophoto.read_bytes())
    costs = json.loads(args.cost_audit.read_bytes())
    pmtiles = json.loads(args.pmtiles_audit.read_bytes())
    assets = {}
    estimate = Counter()
    for entry in staged["regions"]:
        name = entry["region"]
        manifest = json.loads((f1 / entry["manifest"]).read_bytes())
        if entry["manifest_sha256"] != hash_path(f1 / entry["manifest"]):
            raise ValueError("Hash F1 divergente")
        selection_path = f1 / f"{name}-f4-full-selection.json"
        write_json(selection_path, {
            "schema_version": "2.0", "selection_id": f"expansion-staging-{name}-50m",
            "selection_policy": "full_verified_catalog_order_v1", "source_manifest_id": manifest["manifest_id"],
            "source_manifest_sha256": entry["manifest_sha256"], "evaluation_use": False,
            "text_or_ground_truth_used": False, "candidate_count": entry["cells"], "order": "catalog_manifest_order",
        })
        geometry = osm / f"{name}-osm-semantic.geojsonl"
        source = osm / f"{name}-source.osm.pbf"
        index_audit = inspect_semantics(geometry, manifest["candidates"])
        assets[name] = {
            "raster_selection": str(selection_path.relative_to(staging)),
            "raster_selection_sha256": hash_path(selection_path),
            "osm_pbf": str(source.relative_to(staging)), "osm_pbf_sha256": hash_path(source),
            "osm_semantics": str(geometry.relative_to(staging)), "osm_semantics_sha256": hash_path(geometry),
            "index_audit": index_audit, "preexisting_embeddings_compatible": entry["exact_footprints_in_d004"],
        }
        estimate.update(costs["regions"][name]["grids"]["50m"]["estimate_from_d004"])
    write_json(staging / "activation-assets.json", {
        "status": "staging", "candidate_count": staged["candidate_count"], "regions": assets,
        "f1_combined_manifest_sha256": hash_path(f1 / "combined-search-manifest.json"),
        "osm": {"source_id": pbf["source_id"], "date_utc": pbf["data_timestamp_utc"],
                "snapshot_contract_publication_pending": True},
        "orthophoto": {"year": orthophoto["year"], "purpose": "basemap", "full_coverage_pending": True},
        "pmtiles": pmtiles["assets"], "forecast_50m": dict(estimate),
        "pending": ["Render raster CrossText2Loc y embeddings de las nuevas huellas",
                    "Validación F2/F3 y mosaico de mapa base y ortofoto HD según las dos delimitaciones",
                    "Calibración de aptitud fotográfica y del agrupamiento en desarrollo",
                    "Montaje y pruebas en staging antes de activar"],
    })


if __name__ == "__main__":
    main()
