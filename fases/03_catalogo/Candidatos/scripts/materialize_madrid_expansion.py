#!/usr/bin/env python3
"""Verifica F1/F4 y sella el catálogo, geometrías e índices de staging."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import monotonic

from shapely import from_wkb, to_wkb
from shapely.geometry import Polygon, box, mapping, shape
from shapely.ops import transform
from shapely.strtree import STRtree

from .stage_madrid_expansion import write_json
from src.tfg_phase0.config import load_region_config
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.f4_preflight import load_verified_selection
from src.tfg_phase0.f4_validation import load_verified_f1_50m


def checked(path, digest):
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"SHA-256 divergente: {path}")
    return path


def project(geometry):
    return transform(lambda lon, lat: wgs84_to_epsg25830(lat, lon), geometry)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("staging", "output", "d004-manifest", "map-dir", "pmtiles-audit"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    start = monotonic()
    output = args.output
    output.mkdir(mode=0o700)
    staging = args.staging
    assets_path = staging / "activation-assets.json"
    assets = json.loads(assets_path.read_bytes())
    combined_path = checked(staging / "f1/combined-search-manifest.json", assets["f1_combined_manifest_sha256"])
    combined = json.loads(combined_path.read_bytes())
    checked(args.d004_manifest, combined["d004_manifest_sha256"])
    if (combined["active_region_changed"] or combined["projected_crs"] != "EPSG:25830"
            or (combined["spacing_m"], combined["reserve"], combined["k_dialogue"], combined["k_output"]) != (50, 50, 10, 10)):
        raise ValueError("Invariantes del catálogo lógico divergentes")

    pmtiles = json.loads(args.pmtiles_audit.read_bytes())["assets"]
    basemap, = [row for row in pmtiles if row["name"] == "madrid-context.pmtiles"]
    if (not {"building", "transportation", "landuse", "water"} <= set(basemap["source_layers"])
            or any(not value["bbox_covers"] or any(r["present"] != r["required"] for r in value["tile_coverage"])
                   for value in basemap["regions"].values())):
        raise ValueError("El mapa base no supera la validación de capas y cobertura")
    basemap_path = args.map_dir / basemap["name"]
    basemap_provenance = basemap_path.with_suffix(".pmtiles.provenance.json")
    base_source = json.loads(basemap_provenance.read_bytes())
    checked(basemap_path, base_source["pmtiles"]["sha256"])
    if base_source["source"]["source_id"] != assets["osm"]["source_id"]:
        raise ValueError("El mapa base y la geometría OSM tienen distinto origen")

    features, reports, source_paths = [], {}, [combined_path, assets_path, args.d004_manifest,
                                              args.pmtiles_audit, basemap_path, basemap_provenance]
    for entry in combined["regions"]:
        region = entry["region"]
        region_assets = assets["regions"][region]
        config = staging / "f1" / entry["config"]
        manifest = checked(staging / "f1" / entry["manifest"], entry["manifest_sha256"])
        selection = checked(staging / region_assets["raster_selection"], region_assets["raster_selection_sha256"])
        pbf = checked(staging / region_assets["osm_pbf"], region_assets["osm_pbf_sha256"])
        semantics = checked(staging / region_assets["osm_semantics"], region_assets["osm_semantics_sha256"])
        source_paths.extend((config, manifest, selection, pbf, semantics))
        catalog = load_verified_f1_50m(manifest, load_region_config(config))
        load_verified_selection(selection, catalog)
        geometries = []
        for number, line in enumerate(semantics.read_text().splitlines(), 1):
            feature = json.loads(line)
            geometry = project(shape(feature["geometry"]))
            if geometry.is_empty or not geometry.is_valid:
                raise ValueError(f"Geometría OSM inválida en {region}, fila {number}")
            geometries.append(to_wkb(geometry, hex=True, byte_order=1))
        if len(geometries) != region_assets["index_audit"]["indexed_geometries"]:
            raise ValueError(f"Cambió el inventario OSM de {region}")
        projected = from_wkb(geometries)
        index = STRtree(projected)
        counts = []
        for candidate in catalog.candidates:
            geom = Polygon(candidate.cell_ring_wgs84)
            if not geom.is_valid or geom.is_empty:
                raise ValueError(f"Geometría candidata inválida: {candidate.candidate_id}")
            features.append({"type": "Feature", "id": candidate.candidate_id, "geometry": mapping(geom),
                             "properties": {"candidate_id": candidate.candidate_id, "region": region}})
            easting, northing = candidate.center_easting_m, candidate.center_northing_m
            counts.append(len(index.query(box(easting - 25, northing - 25, easting + 25, northing + 25),
                                          predicate="intersects")))
        index_path = output / f"{region}-osm-index-source.json"
        write_json(index_path, {"contract_version": "madrid-expansion-osm-index-source/v1", "crs": "EPSG:25830",
                                "semantic_sha256": region_assets["osm_semantics_sha256"], "geometry_wkb_hex": geometries})
        bounds = catalog.region_bbox_wgs84
        area = project(box(*(bounds[key] for key in ("west", "south", "east", "north")))).area
        reports[region] = {"candidates": len(catalog.candidates), "bbox_area_km2": round(area / 1e6, 4),
                           "cell_area_km2": len(catalog.candidates) * 0.0025,
                           "osm_geometries": len(index), "cells_with_osm_intersections": sum(n > 0 for n in counts),
                           "index_source": index_path.name}

    ids = [row["id"] for row in features]
    if ids != combined["candidate_order"] or len(set(ids)) != combined["candidate_count"]:
        raise ValueError("El catálogo lógico difiere de sus dos F1")
    write_json(output / "cells-50m.geojson", {"type": "FeatureCollection", "features": features})
    write_json(output / "catalog-verification.json", {"status": "staging", "active_region": "D004",
               "count": len(ids), "regions": reports, "n": 50, "k_dialogue": 10, "k_output": 10,
               "map_base": str(basemap_path), "wall_seconds": round(monotonic() - start, 3),
               "f2_f3_runtime": "pending", "raster_pending": True, "embedding_pending": True})
    with (output / "SHA256SUMS").open("x", encoding="utf-8") as stream:
        for path in sorted([*source_paths, *output.iterdir()]):
            if path.name != "SHA256SUMS":
                stream.write(f"{sha256(path.read_bytes()).hexdigest()}  {path}\n")


if __name__ == "__main__":
    main()
