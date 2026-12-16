#!/usr/bin/env python3
"""Materializa un catálogo dual de 50 m en staging sin publicar activos."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from shapely.geometry import box
from shapely.strtree import STRtree

from .audit_madrid_expansion_offline import PROVISIONAL_REGIONS
from src.tfg_phase0.catalog import build_catalog, write_manifest


def projected_cell(row):
    position = row["generation"]
    east, north = position["center_easting_m"], position["center_northing_m"]
    return box(east - 25, north - 25, east + 25, north + 25)


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def hash_path(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("base-config", "d004-manifest", "coverage-audit", "output"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    args = parser.parse_args()
    original = json.loads(args.base_config.read_bytes())
    baseline = json.loads(args.d004_manifest.read_bytes())
    coverage = json.loads(args.coverage_audit.read_bytes())
    if baseline["generation"]["cell_size_m"] != 50:
        raise ValueError("Se requiere el manifiesto D004 de 50 m")
    old_footprints = {projected_cell(candidate).wkb for candidate in baseline["candidates"]}
    args.output.mkdir(parents=True)
    entries, candidate_ids, geometries = [], [], []
    for name, bounds in PROVISIONAL_REGIONS.items():
        if coverage["regions"][name]["bbox_wgs84"] != bounds:
            raise ValueError("Delimitación distinta de la auditada")
        config = deepcopy(original)
        config["region"].update(name=f"madrid_expansion_{name}", bbox=bounds)
        config["catalog"]["catalog_version"] = f"madrid-expansion-staging-{name}-v1"
        config_path = args.output / f"{name}-region.json"
        write_json(config_path, config)
        manifest = build_catalog(config, spacing_m=50, config_source=config_path.name)
        manifest_path = args.output / f"{name}-f1-50m.json"
        write_manifest(manifest, manifest_path)
        rows = manifest["candidates"]
        footprints = [projected_cell(row) for row in rows]
        entries.append({"region": name, "bounds": bounds, "config": config_path.name,
                        "manifest": manifest_path.name, "manifest_sha256": hash_path(manifest_path),
                        "cells": len(rows), "exact_footprints_in_d004": sum(poly.wkb in old_footprints for poly in footprints)})
        geometries.extend(footprints)
        candidate_ids.extend(row["candidate_id"] for row in rows)
    if len(candidate_ids) != len(set(candidate_ids)):
        raise ValueError("IDs duplicados entre regiones")
    tree = STRtree(geometries)
    for index, shape in enumerate(geometries):
        if any(shape.intersection(geometries[other]).area > .01 for other in tree.query(shape) if index < other):
            raise ValueError("Solapamiento entre celdas del catálogo lógico")
    write_json(args.output / "combined-search-manifest.json", {
        "contract_version": "madrid-expansion-staging/v1", "status": "staging", "active_region_changed": False,
        "spacing_m": 50, "projected_crs": "EPSG:25830", "spatial_index": "STRtree reconstruido a partir de las celdas F1",
        "reserve": 50, "k_dialogue": 10, "k_output": 10, "regions": entries,
        "candidate_order": candidate_ids, "candidate_count": len(candidate_ids),
        "d004_manifest_sha256": hash_path(args.d004_manifest), "coverage_audit_sha256": hash_path(args.coverage_audit),
        "runtime_assets": {"osm_f2_f3": "pending", "ct2l_rasters": "pending", "ct2l_embeddings": "pending",
                           "base_pmtiles": "pending", "hd_orthophoto": "pending"},
    })


if __name__ == "__main__":
    main()
