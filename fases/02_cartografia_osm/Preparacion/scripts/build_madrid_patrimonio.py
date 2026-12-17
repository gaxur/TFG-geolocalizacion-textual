#!/usr/bin/env python3
"""Exporta cartografía de presentación con atributos del PBF, sin tocar las galerías F1."""
from importlib import import_module
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
FILENAME = "madrid-heritage.pmtiles"
BUILDING_TAGS = (
    "historic", "heritage", "heritage:operator", "building", "building:part", "height",
    "building:height", "min_height", "building:levels", "building:levels:aboveground",
    "building:min_level", "roof:height", "roof:levels", "roof:shape",
)
HISTORIC = {"building", "castle", "palace", "monument", "fort", "city_gate", "manor"}
HERITAGE_BUILDINGS = {"historic", "castle", "palace"}


def protected(tags):
    return (
        tags.get("historic") in HISTORIC
        or tags.get("building") in HERITAGE_BUILDINGS
        or any(tags.get(key, "").lower() not in {"", "no", "false", "0", "unknown"}
               for key in ("heritage", "heritage:operator"))
    )


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0


def lineage(properties):
    base = number(properties.get("min_height"))
    if properties.get("height_source") in {"height", "building:height"} and 0 <= base < number(properties.get("height")):
        return "osm_explicit"
    levels = number(properties.get("building:levels:aboveground"))
    if levels <= 0:
        levels = number(properties.get("building:levels"))
    return "osm_levels" if 0 < levels <= 60 and 0 <= base < 3 * levels else "unknown"


def audit(buildings):
    report = {}
    for kind in ("building", "building_part"):
        rows = [item["properties"] for item in buildings if item["properties"]["class"] == kind]
        report[kind] = {
            "total": len(rows), "patrimonial": sum(row.get("patrimonial") is True for row in rows),
            "altura": dict(Counter(row["height_provenance"] for row in rows)),
            "etiquetas_pbf": {tag: sum(f"tag:{tag}" in row for row in rows) for tag in BUILDING_TAGS},
            "nombres_patrimoniales": sorted({row["name"] for row in rows if row.get("patrimonial") and row.get("name")}),
        }
    return report


def enrich(features, source, context, project):
    import osmium
    from shapely.geometry import Point
    from shapely.strtree import STRtree

    buildings = [feature for feature in features if feature["layer"] == "building"]
    indexed = {(feature["source_type"], feature["osm_id"]): feature for feature in buildings}
    counts = Counter()

    class Tags(osmium.SimpleHandler):
        def building(self, kind, obj):
            feature = indexed.get((kind, obj.id))
            if feature is None:
                return
            properties = feature["properties"]
            tags = {tag: value for tag in BUILDING_TAGS if (value := obj.tags.get(tag))}
            for tag, value in tags.items():
                properties[f"tag:{tag}"] = value
            if protected(tags):
                properties.update(patrimonial=True, heritage_source="osm_explicit")

        def way(self, way):
            self.building("way", way)

        def relation(self, relation):
            self.building("relation", relation)

        def node(self, node):
            kind = "tree" if node.tags.get("natural") == "tree" else node.tags.get("amenity")
            if kind not in {"tree", "fountain"} or not node.location.valid():
                return
            lon, lat = node.location.lon, node.location.lat
            bounds = context["map_bounds_wgs84"]
            if not bounds["west"] <= lon <= bounds["east"] or not bounds["south"] <= lat <= bounds["north"]:
                return
            point = Point(project(lat, lon))
            if context["coverage_utm"].covers(point):
                counts[kind] += 1
                features.append({
                    "layer": "urban_detail", "source_type": "node", "osm_id": node.id,
                    "geometry": point, "properties": {"class": kind, "osm_id": node.id},
                })

    Tags().apply_file(str(source))
    heritage = STRtree([item["geometry"] for item in buildings if
                        item["properties"].get("patrimonial") and item["properties"]["class"] == "building"])
    for feature in buildings:
        properties = feature["properties"]
        if (not properties.get("patrimonial") and properties["class"] == "building_part"
                and len(heritage.query(feature["geometry"], predicate="covered_by"))):
            properties.update(patrimonial=True, heritage_source="contained_in_osm_heritage")
        properties["height_provenance"] = lineage(properties)
    return buildings, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generator-root", type=Path, default=ROOT.with_name(ROOT.name + "-maplibre-pgx"))
    args = parser.parse_args()
    sys.path.insert(0, str(args.generator_root.resolve()))
    from src.tfg_phase0.crs import wgs84_to_epsg25830
    cart = import_module("fases.02_cartografia_osm.Preparacion.madrid_osm_cartography")

    output = ROOT / "data/processed/map-assets" / FILENAME
    provenance = output.with_suffix(".pmtiles.provenance.json")
    if output.exists() or provenance.exists():
        raise FileExistsError("El archivo patrimonial ya existe")
    source = ROOT / cart.F4_SOURCE_RELATIVE
    config = ROOT / "config/madrid.yaml"
    verified = cart.verify_f4_source(source, config)
    bbox = verified["catalog_bbox_wgs84"]
    context = cart.build_study_context(bbox, 2000)
    features, stats = cart.audit_local_pbf(source, config, margin_m=2000)
    buildings, details = enrich(features, verified["path"], context, wgs84_to_epsg25830)
    previous_context = cart.build_study_context(bbox, 250)["coverage_utm"]
    stats["display_audit"] = {
        "context_2000m": audit(buildings),
        "context_250m": audit([item for item in buildings if item["geometry"].intersects(previous_context)]),
        "urban_details": dict(details),
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    stats["feature_count_for_map"] = len(features)
    tiles, stats["tile_generation"] = cart.build_mvt_tiles(features, context)
    metadata = cart.vector_layer_metadata(features, min_zoom=11, max_zoom=17)
    with TemporaryDirectory(dir=output.parent, prefix=".madrid-heritage-") as temp:
        archive = Path(temp) / output.name
        cart.write_pmtiles(archive, tiles, context, source_id=stats["source"]["source_id"],
                           source_sha256=stats["source"]["sha256"],
                           feature_stats={"audit": stats, "vector_layers": metadata, "toolchain": stats["toolchain"]})
        manifest = archive.with_suffix(".pmtiles.provenance.json")
        record = json.loads(manifest.read_text())
        record["pmtiles"]["validation"] = cart.validate_pmtiles_archive(archive, context["map_bounds_wgs84"])
        record["display_audit"] = stats["display_audit"]
        manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n")
        archive.rename(output)
        manifest.rename(provenance)
    print(json.dumps(stats["display_audit"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
