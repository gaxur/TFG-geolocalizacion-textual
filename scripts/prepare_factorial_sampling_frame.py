"""Fase 5. Prepara el orden de visita desde los snapshots OSM activos."""

import argparse
from hashlib import file_digest, sha256
import json
from math import dist
from pathlib import Path
import sys
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, finalize_json_atomic
from src.tfg_phase0.crs import wgs84_to_epsg25830

HIGHWAYS = {"pedestrian", "footway", "path", "steps", "living_street"}
ACCESS = {None, "yes", "designated", "permissive", "public"}
REGIONS = ("centro", "retiro")
STRATA = {"short": 8, "medium": 9, "long": 8}
SEED = 20261129
MINIMUM_M = 100


def tags(element):
    return {item.attrib["k"]: item.attrib["v"] for item in element.findall("tag")}


def pedestrian(values):
    return values.get("foot", values.get("access")) in ACCESS and values.get("indoor") != "yes"


def read_eligible(snapshot, bbox):
    nodes, pedestrian_way_nodes = {}, set()
    for _, element in ElementTree.iterparse(snapshot, events=("end",)):
        if element.tag == "node":
            lat, lon = float(element.attrib["lat"]), float(element.attrib["lon"])
            if bbox["south"] <= lat <= bbox["north"] and bbox["west"] <= lon <= bbox["east"]:
                node_tags = tags(element)
                if pedestrian(node_tags):
                    nodes[element.attrib["id"]] = (lat, lon, node_tags.get("highway") == "crossing")
            element.clear()
        elif element.tag == "way":
            values = tags(element)
            if values.get("highway") in HIGHWAYS and pedestrian(values):
                pedestrian_way_nodes.update(item.attrib["ref"] for item in element.findall("nd"))
            element.clear()
        elif element.tag == "relation":
            element.clear()
    return {key: (lat, lon) for key, (lat, lon, crossing) in nodes.items()
            if crossing or key in pedestrian_way_nodes}


def region_frame(name, snapshot, config_path):
    with snapshot.open("rb") as stream:
        fingerprint = file_digest(stream, "sha256").hexdigest()
    if snapshot.parent.name != f"osm-madrid-expansion-{name}-osmxml-sha256-{fingerprint}":
        raise ValueError("Snapshot ajeno a la identidad del catálogo regional")
    config = json.loads(config_path.read_bytes())
    if config["region"]["name"] != f"madrid_expansion_{name}" or config["region"]["crs"] != "EPSG:4326":
        raise ValueError("Configuración regional divergente")
    points = read_eligible(snapshot, config["region"]["bbox"])
    order = sorted(points, key=lambda key: sha256(f"{SEED}:{name}:{key}".encode()).hexdigest())
    positions = {key: wgs84_to_epsg25830(*coordinate) for key, coordinate in points.items()}
    proposals = []
    for key in order:
        if all(dist(positions[key], positions[prior]) >= MINIMUM_M for prior in proposals):
            proposals.append(key)
    if len(proposals) <= sum(STRATA.values()):
        raise ValueError("La criba peatonal no deja reservas que cumplan 100 m")
    return {
        "snapshot_sha256": fingerprint,
        "region_config_sha256": sha256(config_path.read_bytes()).hexdigest(),
        "walkable_osm_nodes": [{"osm_node_id": key, "latitude": points[key][0], "longitude": points[key][1]}
                               for key in order],
        "spacing_preview": proposals,
        "planned_slots": [{"planned_query_id": f"eval-{name}-{length}-{ordinal:02d}", "description_length": length}
                          for length, count in STRATA.items() for ordinal in range(1, count + 1)],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for region in REGIONS:
        parser.add_argument(f"--{region}-osm", type=Path, required=True)
        parser.add_argument(f"--{region}-config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    document = {
        "contract": "factorial-osm-sampling-frame/v1", "seed": SEED, "minimum_distance_m": MINIMUM_M,
        "survey_pending": True, "development_exclusions_pending": True,
        "regions": {name: region_frame(name, getattr(args, f"{name}_osm"), getattr(args, f"{name}_config"))
                    for name in REGIONS},
    }
    fingerprint = sha256(canonical_bytes(document)).hexdigest()
    finalize_json_atomic(output_path=args.output, document={**document, "sha256": fingerprint})
    print(json.dumps({name: {"walkable_osm_nodes": len(row["walkable_osm_nodes"]),
                             "spacing_preview": len(row["spacing_preview"]), "planned_slots": len(row["planned_slots"])}
                      for name, row in document["regions"].items()}, ensure_ascii=False))
    print(fingerprint)


if __name__ == "__main__":
    main()
