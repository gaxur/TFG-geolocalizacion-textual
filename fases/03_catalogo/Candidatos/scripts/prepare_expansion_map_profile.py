#!/usr/bin/env python3
"""Publica un perfil cartográfico separado con referencias de sesión verificables."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path


GALLERY = "madrid-centro-retiro-50m"
REGION = "madrid_centro_retiro"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write(path, value):
    raw = (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
    with path.open("xb") as output:
        output.write(raw)
    return sha256(raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("staging", "preparation", "map-assets", "f3", "output"):
        parser.add_argument(f"--{key}", required=True, type=Path)
    parser.add_argument("--ranking", type=Path)
    for key in ("f2", "raster-packet", "embedding-packet"):
        parser.add_argument(f"--{key}", type=Path)
    args = parser.parse_args()
    pipelines = (args.f2, args.raster_packet, args.embedding_packet)
    if any(pipelines) and (not all(pipelines) or args.ranking is None):
        parser.error("El perfil de activación requiere F2, Carto, embeddings y un ranking validado")
    catalog_path = args.staging / "f1/combined-search-manifest.json"
    catalog = read(catalog_path)
    prepared = read(args.preparation / "assets.json")
    cells_path = args.preparation / "catalog-verified/cells-50m.geojson"
    sealed_assets = {Path(name).resolve(): asset for name, asset in prepared["assets"].items()}
    if sealed_assets[cells_path.resolve()]["sha256"] != digest(cells_path):
        raise ValueError("El catálogo GeoJSON no coincide con el staging sellado")
    cells = read(cells_path)
    actual = [x["properties"]["candidate_id"] for x in cells["features"]]
    if actual != catalog["candidate_order"] or len(set(actual)) != 1671:
        raise ValueError("El perfil no conserva el orden del catálogo completo")
    groups = {row["region"]: row for row in catalog["regions"]}
    subregions = [{"id": name, "bbox": group["bounds"]} for name, group in groups.items()]
    bbox = {key: reducer(area["bbox"][key] for area in subregions)
            for key, reducer in (("west", min), ("east", max), ("south", min), ("north", max))}
    identity = {"catalog_manifest_sha256": digest(catalog_path), "gallery_id": GALLERY,
                "candidate_count": len(actual), "parts": {}}
    pipeline = {"catalog": {"path": catalog_path.as_posix(), "sha256": identity["catalog_manifest_sha256"]},
                "regions": {}, "reserve_size": 50, "dialogue_size": 10, "output_size": 10}
    for name, group in groups.items():
        f3 = args.f3 / name / "provenance.json"
        f3_document = read(f3)
        if f3_document["f1_manifest_sha256"] != group["manifest_sha256"] or not f3_document["index_verified"]:
            raise ValueError("El perfil y el índice F3 regional pertenecen a distintos catálogos")
        identity["parts"][name] = {"f1_sha256": group["manifest_sha256"], "f3_sha256": digest(f3),
                                   "f2_snapshot_id": f3_document["f2_snapshot_id"]}
        if all(pipelines):
            f2 = args.f2 / f3_document["f2_snapshot_id"] / "provenance.json"
            xml = f2.with_name("source.osm")
            f2_document = read(f2)
            f1 = args.staging / "f1" / group["manifest"]
            config = args.staging / "f1" / group["config"]
            selection = args.staging / "f1" / f"{name}-f4-full-selection.json"
            if (digest(f2) != f3_document["f2_provenance_sha256"] or digest(xml) != f2_document["raw_sha256"]
                    or digest(f1) != group["manifest_sha256"]):
                raise ValueError("El perfil operativo no corresponde a los F1/F2 sellados")
            for filename, member in f3_document["outputs"].items():
                if digest(f3.parent / filename) != member["sha256"]:
                    raise ValueError(f"Índice o datos F3 divergentes: {name}/{filename}")
            pipeline["regions"][name] = {"f1": f1.as_posix(), "config": config.as_posix(),
                "f4_selection": selection.as_posix(), "f2": f2.as_posix(), "f3": f3.as_posix()}
    if args.ranking:
        ranking = read(args.ranking)
        if ranking["gallery_id"] != GALLERY or ranking["candidate_count"] != 1671:
            raise ValueError("La comprobación de ranking no corresponde al perfil")
        if set(actual) != {row["candidate_id"] for row in ranking["ranking"]}:
            raise ValueError("El ranking exhaustivo no conserva los IDs del perfil")
        for lineage in ranking["region_manifests"]:
            group = identity["parts"][lineage["region"]]
            if lineage["catalog_sha256"] != group["f1_sha256"]:
                raise ValueError("El ranking y el perfil usan manifiestos F1 distintos")
            group.update(visual_sha256=lineage["visual_sha256"], embedding_sha256=lineage["embedding_sha256"])
            if all(pipelines):
                raster = args.raster_packet / "out/raster" / lineage["visual_dataset_id"] / "manifest.json"
                embedding = args.embedding_packet / "out/embeddings" / lineage["embedding_dataset_id"] / "manifest.json"
                if digest(raster) != lineage["visual_sha256"] or digest(embedding) != lineage["embedding_sha256"]:
                    raise ValueError("Los bundles F4 divergen del ranking conjunto")
                pipeline["regions"][lineage["region"]].update(visual=raster.as_posix(), embedding=embedding.as_posix())
        identity["verified_development_ranking_sha256"] = digest(args.ranking)
    for feature in cells["features"]:
        properties = feature["properties"]
        candidate_key = f"{GALLERY}:{properties['candidate_id']}"
        feature["id"] = candidate_key
        properties.update(gallery_id=GALLERY, cell_size_m=50, candidate_key=candidate_key)
    args.output.mkdir(mode=0o700)
    filename = "cells-centro-retiro-50m.geojson"
    cells_sha = write(args.output / filename, cells)
    basemap = args.map_assets / "madrid-context.pmtiles"
    basemap_provenance = basemap.with_suffix(".pmtiles.provenance.json")
    if read(basemap_provenance)["pmtiles"]["sha256"] != digest(basemap):
        raise ValueError("El mapa base no coincide con su procedencia")
    files = {"map-assets-expansion.json": args.output / "map-assets-expansion.json",
             filename: args.output / filename, basemap.name: basemap, basemap_provenance.name: basemap_provenance}
    for name in ("madrid-vegetation.pmtiles", "madrid-vegetation.json"):
        if (args.map_assets / name).is_file():
            files[name] = args.map_assets / name
    for name, item in prepared["map"]["orthophoto"].items():
        path, manifest = Path(item["file"]), Path(item["manifest"])
        info = read(manifest)
        box = groups[name]["bounds"]
        if (info["sha256"] != digest(path) or info["bounds"] != [box[k] for k in ("west", "south", "east", "north")]
                or info["size_bytes"] != path.stat().st_size):
            raise ValueError("La ortofoto no corresponde a su cobertura aprobada")
        files.update({path.name: path, manifest.name: manifest})
    search_area = {"region_id": REGION, "bbox": bbox, "subregions": subregions, "catalog_identity": identity}
    asset = {"schema_version": "1.0", "contract_version": "madrid-map-assets-v1", "region_id": REGION,
             "region_bbox_wgs84": bbox, "subregions": subregions,
             "basemap": {"file": basemap.name, "expected_tile_schema": "madrid-osm-explicit-height-v1",
                         "expected_source_layers": ["building", "transportation", "landuse", "water"], "offline_only": True},
             "galleries": {GALLERY: {"cell_size_m": 50, "candidate_count": 1671, "geojson_file": filename,
                                     "geojson_sha256": cells_sha, "manifest_sha256": identity["catalog_manifest_sha256"],
                                     "expected_f4_manifest_sha256": identity["catalog_manifest_sha256"]}}}
    write(args.output / "map-assets-expansion.json", asset)
    write(args.output / "profile.json", {"contract_version": "madrid-expansion-reversible-profile/v1",
             "status": "staging_only", "active_profile": "D004", "port": 8080,
             "session_search_area": search_area, "activation_requires_authorization": True,
             **({"pipeline": pipeline} if all(pipelines) else {}),
             "files": {name: {"path": path.as_posix(), "sha256": digest(path)} for name, path in files.items()}})


if __name__ == "__main__":
    main()
