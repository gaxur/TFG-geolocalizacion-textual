#!/usr/bin/env python3
"""Audita la vegetación del PBF local y tesela símbolos en las posiciones OSM."""
from importlib import import_module
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
FILENAME = "madrid-vegetation.pmtiles"
TREE_TAGS = ("height", "diameter_crown", "species", "leaf_type", "leaf_cycle", "genus", "circumference")
AREA_TAGS = (
    ("natural", "wood"), ("landuse", "forest"), ("landuse", "grass"),
    ("leisure", "park"), ("leisure", "garden"), ("natural", "grassland"), ("natural", "scrub"),
)
SYMBOLIC_HEIGHT_M = 7
SYMBOLIC_DIAMETER_M = 4.5
MIN_ZOOM, MAX_ZOOM = 16, 17


def geometry_records(source, context, cart, project):
    import osmium
    from shapely import from_wkb
    from shapely.geometry import Point
    from shapely.ops import transform
    from shapely.prepared import prep

    bounds = context["map_bounds_wgs84"]
    coverage = context["coverage_utm"]
    inside = prep(coverage)
    features, retiro = [], []
    attributes, areas, counts = Counter(), Counter(), Counter()
    area_m2 = Counter()
    wkb = osmium.geom.WKBFactory()

    def project_shape(x, y):
        coordinates = [project(lat, lon) for lon, lat in zip(x, y)]
        return tuple(zip(*coordinates))

    def feature(kind, osm_id, layer, geometry, properties):
        if not geometry.is_empty:
            features.append({"layer": layer, "geometry": geometry, "source_type": kind, "osm_id": osm_id,
                             "properties": {"osm_id": osm_id, **properties}})

    class Vegetation(osmium.SimpleHandler):
        def node(self, node):
            if node.tags.get("natural") != "tree" or not node.location.valid():
                return
            lon, lat = node.location.lon, node.location.lat
            if not (bounds["west"] <= lon <= bounds["east"] and bounds["south"] <= lat <= bounds["north"]):
                return
            point = Point(project(lat, lon))
            if not inside.covers(point):
                return
            counts["trees"] += 1
            properties = {}
            for key in TREE_TAGS:
                raw = node.tags.get(key)
                if raw:
                    attributes[key] += 1
                    properties[key] = raw
            height = cart.parse_explicit_height_m(properties.get("height"))
            diameter = cart.parse_explicit_height_m(properties.get("diameter_crown"))
            known_height = height is not None and 1 <= height <= 65
            known_diameter = diameter is not None and .3 <= diameter <= 45
            counts["height_explicit"] += known_height
            counts["diameter_explicit"] += known_diameter
            counts["both_explicit"] += known_height and known_diameter
            height = height if known_height else SYMBOLIC_HEIGHT_M
            diameter = diameter if known_diameter else SYMBOLIC_DIAMETER_M
            properties.update(height_m=height, diameter_m=diameter, height_osm=known_height, diameter_osm=known_diameter)
            feature("node", node.id, "tree_point", point, properties)
            for part, radius, floor, top in (
                ("trunk", max(.16, min(.5, diameter * .065)), 0, .38),
                ("crown", diameter / 2, .35, .79),
                ("top", diameter * .34, .79, 1),
            ):
                geometry = point.buffer(radius, quad_segs=2)
                if not inside.covers(geometry):
                    geometry = geometry.intersection(coverage)
                feature("node", node.id, "tree_volume", geometry,
                        {"part": part, "base": round(height * floor, 3), "top": round(height * top, 3)})

        def way(self, way):
            if way.tags.get("natural") != "tree_row":
                return
            try:
                geometry = transform(project_shape, from_wkb(wkb.create_linestring(way)))
            except (ValueError, RuntimeError):
                return
            if inside.intersects(geometry):
                line = geometry.intersection(coverage)
                if line.length > 0:
                    counts["tree_rows"] += 1
                    feature("way", way.id, "tree_row", line, {})

        def area(self, area):
            matches = [f"{key}={value}" for key, value in AREA_TAGS if area.tags.get(key) == value]
            if not matches:
                return
            try:
                geometry = from_wkb(wkb.create_multipolygon(area))
            except (ValueError, RuntimeError):
                return
            west, south, east, north = geometry.bounds
            if west > bounds["east"] or east < bounds["west"] or south > bounds["north"] or north < bounds["south"]:
                return
            geometry = transform(project_shape, geometry)
            if not geometry.is_valid or not inside.intersects(geometry):
                return
            clipped_area = geometry.intersection(coverage).area
            if clipped_area <= 0:
                return
            for match in matches:
                areas[match] += 1
                area_m2[match] += clipped_area
            if area.tags.get("leisure") == "park" and "retiro" in (area.tags.get("name") or "").lower():
                retiro.append((area.orig_id(), area.tags.get("name"), geometry))

    Vegetation().apply_file(str(source), locations=True, idx="flex_mem")
    # El nombre y el límite se toman de la geometría OSM, con prioridad para el recinto mayor.
    park = None
    if retiro:
        osm_id, name, geometry = max(retiro, key=lambda row: row[2].area)
        park_trees = sum(geometry.covers(item["geometry"]) for item in features if item["layer"] == "tree_point")
        park = {"osm_id": osm_id, "name": name, "area_m2": round(geometry.area),
                "area_in_context_m2": round(geometry.intersection(coverage).area), "trees_in_context": park_trees}
    return features, {
        "counts": dict(counts), "tree_tags": {key: attributes[key] for key in TREE_TAGS},
        "area_counts": {f"{key}={value}": areas[f"{key}={value}"] for key, value in AREA_TAGS},
        "area_m2_by_tag": {key: round(value) for key, value in area_m2.items()},
        "retiro": park, "symbolic_height_m": SYMBOLIC_HEIGHT_M, "symbolic_crown_diameter_m": SYMBOLIC_DIAMETER_M,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generator-root", type=Path, default=ROOT.with_name(ROOT.name + "-maplibre-pgx"))
    args = parser.parse_args()
    sys.path.insert(0, str(args.generator_root.resolve()))
    from pmtiles.tile import Compression, TileType, zxy_to_tileid
    from pmtiles.writer import Writer
    from src.tfg_phase0.crs import wgs84_to_epsg25830
    cart = import_module("fases.02_cartografia_osm.Preparacion.madrid_osm_cartography")

    output = ROOT / "data/processed/map-assets" / FILENAME
    manifest = output.with_suffix(".json")
    if output.exists() or manifest.exists():
        raise FileExistsError("El archivo de vegetación ya existe")
    verified = cart.verify_f4_source(ROOT / cart.F4_SOURCE_RELATIVE, ROOT / "config/madrid.yaml")
    context = cart.build_study_context(verified["catalog_bbox_wgs84"], margin_m=2000)
    features, audit = geometry_records(verified["path"], context, cart, wgs84_to_epsg25830)
    tiles, stats = cart.build_mvt_tiles(features, context, min_zoom=MIN_ZOOM, max_zoom=MAX_ZOOM)
    bounds = context["map_bounds_wgs84"]
    west, south, east, north = (bounds[key] for key in ("west", "south", "east", "north"))
    header = {
        "tile_type": TileType.MVT, "tile_compression": Compression.GZIP,
        "min_lon_e7": round(west * 1e7), "min_lat_e7": round(south * 1e7),
        "max_lon_e7": round(east * 1e7), "max_lat_e7": round(north * 1e7),
        "center_lon_e7": round((west + east) * .5e7), "center_lat_e7": round((south + north) * .5e7),
        "center_zoom": MIN_ZOOM,
    }
    metadata = {
        "name": "Vegetación OSM · Madrid", "format": "pbf",
        "vector_layers": cart.vector_layer_metadata(features, min_zoom=MIN_ZOOM, max_zoom=MAX_ZOOM),
    }
    with TemporaryDirectory(dir=output.parent, prefix=".madrid-vegetation-") as temp:
        archive = Path(temp) / output.name
        with archive.open("xb") as sink:
            writer = Writer(sink)
            for zoom, x, y, data in sorted(tiles, key=lambda tile: zxy_to_tileid(*tile[:3])):
                writer.write_tile(zxy_to_tileid(zoom, x, y), data)
            writer.finalize(header, metadata)
        document = {
            "archive": output.name, "source_sha256": verified["sha256"], "license": "ODbL-1.0",
            "bounds": bounds, "min_zoom": MIN_ZOOM, "max_zoom": MAX_ZOOM, "size_bytes": archive.stat().st_size,
            "sha256": sha256(archive.read_bytes()).hexdigest(), "audit": audit, "tile_generation": stats,
        }
        staged_manifest = Path(temp) / manifest.name
        staged_manifest.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        archive.rename(output)
        staged_manifest.rename(manifest)
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
