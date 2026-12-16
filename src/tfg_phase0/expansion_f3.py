"""Carga F2 regional verificada para los algoritmos vigentes de F3."""

from hashlib import sha256
import json
from pathlib import Path

from .config import load_region_config
from .f3_inputs import (
    F3InputError, SnapshotInput, VerifiedF3Inputs, f3_config_input, load_d049_rules,
    load_verified_catalog, parse_osm_inventory,
)
from .osm_snapshot import validate_osm_xml
from .provenance import sha256_json


def load_expansion_f3_inputs(staging: Path, snapshot: Path, source: Path, rules: Path, *,
                             region: str, seed_directory: Path | None = None):
    if region not in {"centro", "retiro"}:
        raise F3InputError("Región ampliada desconocida")
    config_path = staging / "f1" / f"{region}-region.json"
    config = load_region_config(config_path)
    catalog = load_verified_catalog(staging / "f1" / f"{region}-f1-50m.json", config)
    provenance = json.loads((snapshot / "provenance.json").read_bytes())
    source_provenance = source / "provenance.json"
    pinned = json.loads(source_provenance.read_bytes())
    seed = (staging / "osm" if seed_directory is None else seed_directory) / f"{region}-source.osm.pbf"
    if seed_directory is not None and seed.resolve(strict=True) != seed.absolute():
        raise F3InputError("La semilla regional debe estar en el directorio OSM verificado")
    raw_path = snapshot / "source.osm"
    raw = raw_path.read_bytes()
    raw_hash = sha256(raw).hexdigest()
    expected_id = f"osm-madrid-expansion-{region}-osmxml-sha256-{raw_hash}"
    if (provenance["contract_version"] != "f2-geofabrik-expansion-osmxml-v1"
            or provenance["provider"] != "geofabrik"
            or provenance["source_id"] != pinned["source_id"]
            or provenance["data_timestamp_utc"] != pinned["data_timestamp_utc"]
            or provenance["source_pbf_sha256"] != pinned["raw_sha256"]
            or provenance["source_provenance_sha256"] != sha256(source_provenance.read_bytes()).hexdigest()
            or provenance["source_seed_sha256"] != sha256(seed.read_bytes()).hexdigest()
            or provenance["raw_size_bytes"] != len(raw) or provenance["raw_sha256"] != raw_hash
            or snapshot.name != expected_id or provenance["osm_snapshot_id"] != expected_id
            or (snapshot / "sha256.txt").read_text(encoding="ascii").strip() != raw_hash
            or provenance["region_id"] != catalog.region_id or provenance["bbox"] != dict(catalog.region_bbox_wgs84)
            or provenance["metric_crs"] != "EPSG:25830" or provenance["osm_crs"] != "EPSG:4326"):
        raise F3InputError("La procedencia F2 regional no corresponde al catálogo, XML y fuente Geofabrik")
    counts = validate_osm_xml(raw, config["osm_acquisition"]["max_raw_bytes"], provenance["bbox"])
    if provenance["counts"] != {k: counts[k] for k in ("node", "way", "relation")}:
        raise F3InputError("El inventario F2 no coincide con la procedencia regional")
    inventory = parse_osm_inventory(raw, provenance["bbox"], allow_context_nodes=True)
    unresolved = {
        f"r{item.osm_id}": {f"{member.member_type[0]}{member.ref}" for member in item.members if not member.present}
        for item in inventory.relations if any(not member.present for member in item.members)
    }
    if unresolved != {row["owner"]: set(row["references"]) for row in provenance["unresolved_owners"]}:
        raise F3InputError("El inventario de referencias sin resolver no coincide con el XML F2")
    verified_snapshot = SnapshotInput(snapshot, raw_path, snapshot / "provenance.json", expected_id, raw_hash,
                                      len(raw), raw, provenance)
    return VerifiedF3Inputs(catalog=catalog, snapshot=verified_snapshot, inventory=inventory,
                            rules=load_d049_rules(rules), config_sha256=sha256(config_path.read_bytes()).hexdigest(),
                            config_canonical_sha256=sha256_json(config), config_path=config_path,
                            config_effective_sha256=sha256_json(f3_config_input(config)))
