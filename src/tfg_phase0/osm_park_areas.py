"""Vincula multipolígonos de parque a los miembros y coordenadas del inventario F2."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from shapely.geometry import MultiPolygon, Polygon

from .crs import wgs84_to_epsg25830
from .f3_geometry import MetricBBox, NormalizedOSMObject
from .f3_inputs import VerifiedF3Inputs


def _edges(coordinates):
    return Counter(tuple(sorted((a, b))) for a, b in zip(coordinates, coordinates[1:]))


def verified_park_areas(inputs: VerifiedF3Inputs, export: Path, expected_sha256: str):
    """Un anillo debe reproducir los segmentos del XML, incluidos sus papeles exterior e interior."""
    data = export.read_bytes()
    if sha256(data).hexdigest() != expected_sha256:
        raise ValueError("La exportación de polígonos no coincide con su huella")
    nodes = {n.osm_id: (n.longitude, n.latitude) for n in inputs.inventory.nodes}
    ways = {w.osm_id: w.ordered_node_refs for w in inputs.inventory.ways}
    relations = {r.osm_id: r for r in inputs.inventory.relations
                 if dict(r.tags).get("type") == "multipolygon" and dict(r.tags).get("leisure") == "park"}
    areas = {}
    for line in data.splitlines():
        if not (line := line.strip(b"\x1e\r\n ")):
            continue
        feature = json.loads(line)
        tags = feature["properties"]
        if tags.get("@type") != "relation" or tags.get("leisure") != "park":
            continue
        rid = tags["@id"]
        relation = relations.get(rid)
        if relation is None or feature["id"] != f"a{rid * 2 + 1}":
            continue
        if any(dict(relation.tags).get(k) != v for k,v in tags.items() if not k.startswith("@")):
            continue
        members = relation.members
        if not members or any(m.member_type != "way" or m.role not in {"outer","inner"} or
                              not m.present or m.ref not in ways for m in members):
            continue
        if any(len(ways[m.ref]) < 2 or any(n not in nodes for n in ways[m.ref]) for m in members):
            continue
        by_role = {"outer":Counter(), "inner":Counter()}
        for member in members:
            by_role[member.role].update(_edges([nodes[n] for n in ways[member.ref]]))
        geo = feature["geometry"]
        if geo["type"] != "MultiPolygon":
            continue
        actual = {"outer":Counter(), "inner":Counter()}
        polygons = []
        for polygon in geo["coordinates"]:
            projected = []
            for i, ring in enumerate(polygon):
                if len(ring) < 4 or ring[0] != ring[-1]:
                    raise ValueError("Anillo incompleto en la exportación auditada")
                coords = [tuple(xy) for xy in ring]
                actual["inner" if i else "outer"].update(_edges(coords))
                projected.append([wgs84_to_epsg25830(lat, lon) for lon, lat in coords])
            if projected:
                polygons.append(Polygon(projected[0], projected[1:]))
        if not polygons or actual != by_role:
            continue
        geometry = MultiPolygon(polygons)
        if not geometry.is_valid or geometry.is_empty or geometry.area <= 0:
            continue
        if rid in areas:
            raise ValueError("Identidad de relación repetida en la exportación")
        areas[rid] = NormalizedOSMObject(
            "relation",rid,f"relation/{rid}",relation.tags,"verified_relation_members","area","valid",
            None,None,True,MetricBBox(*geometry.bounds),geometry)
    return tuple(sorted(areas.values(), key=lambda item:item.osm_ref))
