#!/usr/bin/env python3
"""Cierra las referencias de los recortes mediante el PBF Geofabrik original."""

import argparse
from collections import Counter
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import subprocess
from time import monotonic
import xml.etree.ElementTree as ET


KINDS = ("node", "way", "relation")
REGIONS = ("centro", "retiro")


def file_sha(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def records(command, *, requested=None):
    with subprocess.Popen(command, stdout=subprocess.PIPE) as process:
        events = ET.iterparse(process.stdout, events=("start", "end"))
        _, root = next(events)
        if root.tag != "osm" or root.attrib.get("version") != "0.6":
            raise ValueError("El conversor debe entregar un documento OSM 0.6")
        for event, element in events:
            if event == "end" and element.tag in KINDS:
                key = (element.tag[0], int(element.attrib["id"]))
                if requested is None or key in requested:
                    yield key, element
                root.remove(element)
        if process.wait(timeout=60) != 0:
            raise ValueError("No se obtuvo una salida válida de osmium")


def references(element):
    if element.tag == "way":
        return {("n", int(node.attrib["ref"])) for node in element.findall("nd")}
    if element.tag == "relation":
        return {(member.attrib["type"][0], int(member.attrib["ref"])) for member in element.findall("member")}
    return ()


def count_types(values):
    counts = Counter(kind for kind, _ in values)
    return {kind: counts[kind[0]] for kind in KINDS}


def geometry_references(elements, roots):
    """Cierra anillos y vías. Las relaciones de contexto conservan sus miembros declarados."""
    pending = list(roots)
    seen, required = set(), set()
    while pending:
        key = pending.pop()
        if key in seen:
            continue
        seen.add(key)
        element = elements.get(key)
        if element is None:
            required.add(key)
        elif key[0] == "w":
            required.update(references(element))
        elif key[0] == "r":
            pending.extend((m.attrib["type"][0], int(m.attrib["ref"])) for m in element.findall("member")
                           if m.attrib["type"] in {"way", "relation"} and m.attrib["role"] in {"outer", "inner", ""})
    return required


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "staging", "output"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    args = parser.parse_args()
    source, stage, output = (path.resolve() for path in (args.source, args.staging, args.output))
    output.mkdir(mode=0o700)
    manifest = json.loads((source / "provenance.json").read_bytes())
    pbf = source / "source.osm.pbf"
    if manifest["raw_sha256"] != file_sha(pbf) or manifest["raw_size_bytes"] != pbf.stat().st_size:
        raise ValueError("El PBF Geofabrik no corresponde a su procedencia")
    image = (stage / "osm/runtime-image.txt").read_text().strip()
    base = ["docker", "run", "--rm", "--pull", "never", "--network", "none", "--read-only",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--cpus", "1",
            "--memory", "512m", "--memory-swap", "512m", "--user", f"{os.getuid()}:{os.getgid()}",
            "-v", f"{source}:/source:ro", "-v", f"{stage / 'osm'}:/seeds:ro",
            "--entrypoint", "/usr/bin/timeout", image, "120s", "osmium"]
    for region in REGIONS:
        start = monotonic()
        seed = stage / "osm" / f"{region}-source.osm.pbf"
        initial = dict(records([*base, "cat", f"/seeds/{seed.name}", "-f", "osm"]))
        closed = dict(initial)
        absent = set()
        passes = []
        geometry_roots = {key for key, row in initial.items() if key[0] == "w" or
                          key[0] == "r" and any(tag.attrib["k"] == "type" and tag.attrib["v"] in {"multipolygon", "boundary"}
                                                 for tag in row.findall("tag"))}
        wanted = geometry_references(closed, geometry_roots) - closed.keys()
        while wanted:
            added = dict(records([*base, "cat", "/source/source.osm.pbf", "-f", "osm"], requested=wanted))
            if not added.keys() <= wanted:
                raise ValueError("El recorte devolvió objetos ajenos a sus referencias")
            absent.update(wanted - added.keys())
            closed.update(added)
            passes.append({"requested": count_types(wanted), "recovered": count_types(added)})
            wanted = geometry_references(closed, geometry_roots) - closed.keys() - absent
            print(region, f"clausura geométrica, pasada {len(passes)}", passes[-1], flush=True)

        references_missing = {ref for row in closed.values() for ref in references(row)} - closed.keys()
        if not absent <= references_missing:
            raise ValueError("Los miembros geométricos ausentes divergen del inventario")
        context_missing = references_missing - absent
        context_available = {key for key, _ in records(
            [*base, "cat", "/source/source.osm.pbf", "-f", "osm"], requested=context_missing)}
        unresolved = []
        for key, row in closed.items():
            missing = references(row) & references_missing if row.tag != "node" else ()
            if missing:
                tags = {tag.attrib["k"]: tag.attrib["v"] for tag in row.findall("tag")}
                unresolved.append({"owner": f"{key[0]}{key[1]}", "type": tags.get("type"),
                                   "references": [f"{kind}{identifier}" for kind, identifier in sorted(missing)]})
        f1_config = json.loads((stage / "f1" / f"{region}-region.json").read_bytes())
        prefix = f"osm-madrid-expansion-{region}-osmxml-sha256-"
        raw = bytearray(b"<osm version=\"0.6\" generator=\"tfg-geofabrik-membership-closure-v1\">\n")
        maximum = f1_config["osm_acquisition"]["max_raw_bytes"]
        for kind in ("n", "w", "r"):
            for key in sorted(key for key in closed if key[0] == kind):
                raw.extend(ET.tostring(closed[key], encoding="utf-8").rstrip() + b"\n")
                if len(raw) > maximum:
                    raise ValueError(f"El XML {region} supera el presupuesto F2 de {maximum} bytes")
        raw.extend(b"</osm>\n")
        digest = sha256(raw).hexdigest()
        destination = output / (prefix + digest)
        destination.mkdir(mode=0o700)
        (destination / "source.osm").write_bytes(raw)
        (destination / "sha256.txt").write_text(digest + "\n", encoding="ascii")
        metadata = {"schema_version": "1.0", "contract_version": "f2-geofabrik-expansion-osmxml-v1",
                    "osm_snapshot_id": destination.name, "provider": "geofabrik",
                    "region_id": f1_config["region"]["name"], "bbox": f1_config["region"]["bbox"],
                    "source_id": manifest["source_id"], "source_url": manifest["source_url"],
                    "source_pbf_sha256": manifest["raw_sha256"], "source_provenance_sha256": file_sha(source / "provenance.json"),
                    "data_timestamp_utc": manifest["data_timestamp_utc"], "source_seed_sha256": file_sha(seed),
                    "raw_sha256": digest, "raw_size_bytes": len(raw), "counts": count_types(closed),
                    "seed_counts": count_types(initial), "closure_passes": passes,
                    "unresolved_unique": count_types(references_missing), "unresolved_owners": unresolved,
                    "missing_geometry_references": [f"{kind}{identifier}" for kind, identifier in sorted(absent)],
                    "context_references_in_source": count_types(context_available),
                    "context_references_absent_from_source": count_types(context_missing - context_available),
                    "selection": {"nodes": "buffered_seed_and_references", "ways": "complete_seed_and_references",
                                  "relations": "direct_seed_parents_and_recursive_geometry_members"},
                    "closure": {"ways": "all_referenced_nodes", "relations": "geometry_closure_with_pinned_source"},
                    "license": manifest["license"], "attribution": manifest["attribution"], "osm_crs": "EPSG:4326",
                    "metric_crs": "EPSG:25830", "osmium_image": image, "seconds": monotonic() - start}
        with (destination / "provenance.json").open("x", encoding="utf-8") as stream:
            json.dump(metadata, stream, ensure_ascii=False, allow_nan=False, indent=2)
            stream.write("\n")
        print(region, f"pasadas={len(passes)}", metadata["counts"], metadata["unresolved_unique"],
              len(raw), destination, flush=True)


if __name__ == "__main__":
    main()
