"""Contrasta en lectura los activos regionales con la selección de CT2L y el montaje web."""
from hashlib import file_digest
import json
from pathlib import Path
import argparse


def load(path):
    return json.loads(path.read_bytes())


def check(ok, label):
    if not ok:
        raise ValueError(f"No coincide la evidencia de {label}")


def ct2l_mounts(root, files):
    """Lista mínima de datos de solo lectura para una entrega que incluye el perfil."""
    relative = "fases/03_catalogo/perfil-madrid-20261014.json"
    profile = load(root / relative)
    paths = {profile["pipeline"]["catalog"]["path"], *(x["path"] for x in profile["files"].values())}
    for parts in profile["pipeline"]["regions"].values():
        paths.update(parts.values())
        folder = Path(parts["embedding"]).parent / "embeddings"
        paths.update(str(folder / name) for name in ("candidate_ids.jsonl", "image_embeddings.npy"))
    check(len(paths) == 29 and paths <= files.keys(), "montajes CT2L")
    bindings = []
    for name in sorted(paths):
        path = Path(name)
        check(path.is_relative_to("data/processed") and ".." not in path.parts
              and files[name]["compared"], "archivo de fase sin contraste")
        bindings.append(dict(source=name, target=name, type="file", sha256=files[name]["sha256"]))
    return dict(profile=relative, bindings=bindings, access="bind_file_ro")


def verify_profile(root, index, profile, original=None):
    """Verifica el sucesor sin depender del almacén histórico en una restauración local."""
    path = root / "fases/03_catalogo/perfil-madrid-20261014.json"
    with path.open("rb") as stream:
        check(path.resolve(strict=True) == path and file_digest(stream, "sha256").hexdigest()
              == "e8a4f2cf4cb879883755910bc884b3c4eeadff874921494ea341723aa13602ab", "perfil Madrid")
    check(load(path) == profile and profile["activation_requires_authorization"]
          and profile["status"] == "staging_only", "contrato reversible")
    dest = {x["destino"]: x["sha256"] for x in index.values()}
    links = [profile["pipeline"]["catalog"], *profile["files"].values()]
    paths = {x["path"] for x in links}
    for item in links:
        check(dest[item["path"]] == item["sha256"], item["path"])
    for region in profile["pipeline"]["regions"].values():
        paths.update(region.values())
    check(len(paths) == 25, "rutas del perfil")
    for item in paths:
        location = root / item
        check(item.startswith("data/processed/") and item in dest
              and location.resolve(strict=True) == location, item)
        with location.open("rb") as stream:
            check(file_digest(stream, "sha256").hexdigest() == dest[item], item)
    if original is not None:
        def compare(before, after):
            if isinstance(before, dict):
                check(before.keys() == after.keys(), "claves del perfil")
                return sum(compare(value, after[key]) for key, value in before.items())
            if before == after:
                return 0
            source = str((root / before).resolve(strict=True).relative_to(root))
            check(after in paths and index[source]["destino"] == after
                  and index[source]["sha256"] == dest[after], source)
            return 1
        check(compare(original, profile) == 21, "cambios cartográficos")
    return {"paths": len(paths), "compared_changes": 21 if original is not None else None}


def audit(root, *, local=False):
    root = root.resolve(strict=True)
    records = {}
    folders = ("02_cartografia_osm", "03_catalogo")
    f2, f3_index = [load(root / "fases" / folder / "madrid-20261014.json") for folder in folders]
    check(f2["catalogo"] == f3_index["catalogo"], "índices de fase")
    index = {x["origen"]: x for doc in (f2, f3_index) for x in doc["manifiestos_y_datos"]}

    def record(path, phase, role, expected=None):
        check(path.is_relative_to(root) and path.resolve(strict=True) == path and path.is_file(), path)
        key = str(path.relative_to(root))
        with path.open("rb") as stream:
            actual = file_digest(stream, "sha256").hexdigest()
        if expected is not None:
            check(actual == expected, key)
        records[key] = dict(phase=phase, role=role, bytes=path.stat().st_size,
                            sha256=actual, compared=expected is not None)
        return actual

    base = root / ".runtime"
    final = base / "madrid-expansion-final.QfBK57hW"
    stage = base / "madrid-expansion-staging.thUqch5y"
    prep = base / "madrid-expansion-preparation.EaJ8Sk8i"
    if local:
        # El contrato offline solo contiene datos. No emite ni activa un perfil.
        for doc in (f2, f3_index):
            for entry in doc["manifiestos_y_datos"]:
                dest = root / entry["destino"]
                check(dest.is_relative_to(root / "data") and dest.resolve(strict=True) == dest, dest)
                if entry["destino"] not in records:
                    record(dest, doc["fase"], entry["role"], entry["sha256"])
                check(dest.stat().st_size == entry["bytes"], dest)
        return verify_order(root, index, records, f3_index, record, local=True)

    candidate = base / "mvp-general-development/ventana-1400-1312/candidato.json"
    record(candidate, 6, "candidato", "dac68622689eddf8f36b349c3436cc2f761d886aefbfc80f59419d0ddc48eb0f")
    selected = load(candidate)["ct2l"]
    profile = final / "activation-profile/profile.json"
    record(profile, 4, "activación", f3_index["perfil_origen"])
    active = load(profile)
    catalog = active["session_search_area"]["catalog_identity"]
    check(catalog == selected["catalog"] and catalog["candidate_count"] == 1671, "identidad de sesión")
    for key, link in active["files"].items():
        check(Path(key).name == key, key)
        stamp = selected["map_files"][key]
        check(link["sha256"] == stamp, key)
        record(root / link["path"], 3, "perfil MapLibre", stamp)
        record(root / "data/processed/map-assets" / key, 3, "montaje MapLibre", stamp)
    check(set(active["files"]) == set(selected["map_files"]), "capas")
    pbf = root / "data/raw/osm/f4_sources/madrid-geofabrik-20261014/source.osm.pbf"
    original = record(pbf, 2, "Geofabrik", "9ef85f5c728a26995712a835a68f0cb30e01a32af6d2a7facd6744f3a3840db8")
    record(pbf.with_name("provenance.json"), 2, "procedencia Geofabrik",
           "dff044685808f284a69b2dc37337037d514dedcacd126d9ac7ec070e1d3b936d")
    # La vista personal intenta primero esta cobertura. Es independiente del ranking.
    maps = root / "data/processed/map-assets"
    east = maps / "madrid-retiro-este.pmtiles.provenance.json"
    ortho = maps / "madrid-retiro-este-pnoa-2023-hd.json"
    for meta in (east, ortho):
        record(meta, 3, "procedencia de Retiro Este", index[str(meta.relative_to(root))]["sha256"])
    check(load(east)["source"]["source_pbf_sha256"] == original, "PBF de Retiro Este")
    for filename, metadata in (("madrid-retiro-este.pmtiles", load(east)["pmtiles"]),
                               ("madrid-retiro-este-pnoa-2023-hd.pmtiles", load(ortho))):
        record(maps / filename, 3, "capa personal de Retiro Este", metadata["sha256"])
        check((maps / filename).stat().st_size == metadata["size_bytes"], filename)
    config = stage / "activation-assets.json"
    record(config, 3, "preparación", index[str(config.relative_to(root))]["sha256"])
    multi = final / "multipolygons/audit.json"
    record(multi, 2, "control de polígonos", index[str(multi.relative_to(root))]["sha256"])
    results = {}
    all_ids = set()
    for part, size in selected["regions"].items():
        pin = catalog["parts"][part]
        detail = load(config)["regions"][part]
        for field in ("osm_pbf", "osm_semantics", "raster_selection"):
            record(stage / detail[field], 3 if field == "raster_selection" else 2, field, detail[field+"_sha256"])
        ref = stage / "f1" / f"{part}-f1-50m.json"
        record(ref, 3, "F1", pin["f1_sha256"])
        ids = [row["candidate_id"] for row in load(ref)["candidates"]]
        check(len(ids) == len(set(ids)) == size and all_ids.isdisjoint(ids), part)
        all_ids.update(ids)
        folder = final / "f2-geometry" / pin["f2_snapshot_id"]
        provenance = folder / "provenance.json"
        stamp = record(provenance, 2, "procedencia F2", index[str(provenance.relative_to(root))]["sha256"])
        osm = load(folder / "provenance.json")
        check(osm["source_pbf_sha256"] == original and osm["osm_snapshot_id"] == folder.name
              and osm["raw_sha256"] == folder.name[-64:], "snapshot "+part)
        record(folder / "source.osm", 2, "F2 regional", osm["raw_sha256"])
        record(folder / "sha256.txt", 2, "huella F2")
        record(final / "multipolygons" / (part+".geojsonseq"), 2, "geometría", load(multi)[part]["sha256"])
        f3 = final / "f3" / part
        record(f3 / "provenance.json", 3, "procedencia F3", pin["f3_sha256"])
        assoc = load(f3 / "provenance.json")
        check(assoc["f2_provenance_sha256"] == stamp and assoc["f1_manifest_sha256"] == pin["f1_sha256"]
              and assoc["cells_validated"] == size and assoc["index_verified"], "asociaciones "+part)
        for key, link in assoc["outputs"].items():
            record(f3 / key, 3, "asociación e índice", link["sha256"])
        carto = "carto-render" if part == "centro" else "carto-retiro-resume"
        raster, = (final / carto / "out/raster").glob("f4-madrid-visual-*/manifest.json") if part == "centro" else [
            x for x in (final / carto / "out/raster").glob("f4-madrid-visual-*/manifest.json") if not x.parent.is_symlink()]
        record(raster, 3, "F4 visual", pin["visual_sha256"])
        images = load(raster)["images"]
        check([x["candidate_id"] for x in images] == ids, "orden de representaciones "+part)
        emb, = [f for f in (final / "embed-visual-only/out/embeddings").glob("*/manifest.json")
                if load(f)["visual_dataset"]["manifest_sha256"] == pin["visual_sha256"]]
        record(emb, 3, "F4 embeddings", pin["embedding_sha256"])
        matrix = load(emb)["embedding"]
        check((matrix["count"],matrix["dimension"],matrix["dtype"]) == (size,768,"float32"), part)
        for name in ("matrix","candidate_ids"):
            record(emb.parent / matrix[name+"_path"], 3, name, matrix[name+"_sha256"])
        order = emb.parent / matrix["candidate_ids_path"]
        check([json.loads(line)["candidate_id"] for line in order.read_bytes().splitlines()] == ids, "orden CT2L")
        results[part] = dict(cells=size, time=timestamp(osm), license=osm["license"], bbox=osm["bbox"],
                             osm=listing(osm), unresolved_members=assoc["f3_counts"]["unresolved_relation_members"])
    for collection in [prep,stage]:
        path = collection / "photos/audit.json"
        record(path, 3, "auditoría Mapillary previa", f3_index["mapillary_preparacion"][str(path.relative_to(root))])
        for img in load(path)["sample"]:
            photo = path.parent / (str(img["image_id"])+".jpg")
            record(photo, 3, "muestra de preparación", img["sha256"])
    check(results == f3_index["regiones"] and catalog["catalog_manifest_sha256"] == f3_index["catalogo"],
          "regiones y manifiesto activos")
    for key, entry in index.items():
        if entry["role"] in ("delimitación", "catálogo conjunto"):
            record(root / key, 3, entry["role"], entry["sha256"])
    return verify_order(root, index, records, f3_index, record, local=False)


def verify_osm_sources(root, records, paths):
    """Vincula las dos exportaciones con el PBF original, su procedencia y sus semillas."""
    check(len(paths.get("Geofabrik", [])) == len(paths.get("procedencia Geofabrik", [])) == 1,
          "PBF y procedencia de Geofabrik")
    pbf, = paths["Geofabrik"]
    provenance, = paths["procedencia Geofabrik"]
    source = load(provenance)
    original = records[str(pbf.relative_to(root))]
    stamp = records[str(provenance.relative_to(root))]["sha256"]
    check(provenance == pbf.with_name("provenance.json") and source["raw_format"] == "osmpbf"
          and source["raw_sha256"] == original["sha256"] and source["raw_size_bytes"] == original["bytes"],
          "procedencia del PBF de Geofabrik")
    xml = paths.get("F2 regional", [])
    stamps = paths.get("huella F2", [])
    check(len(xml) == len(stamps) == 2 and set(stamps) == {p.with_name("sha256.txt") for p in xml},
          "huellas de los dos XML regionales")
    check(len(paths.get("procedencia F2", [])) == 2
          and set(paths["procedencia F2"]) == {p.with_name("provenance.json") for p in xml},
          "procedencias regionales")
    seeds = {p.name: records[str(p.relative_to(root))]["sha256"] for p in paths.get("osm_pbf", [])}
    check(len(paths.get("osm_pbf", [])) == 2 and set(seeds) == {"centro-source.osm.pbf", "retiro-source.osm.pbf"},
          "semillas regionales")
    for path in xml:
        expected = records[str(path.relative_to(root))]["sha256"]
        regional = load(path.with_name("provenance.json"))
        name = regional["region_id"].removeprefix("madrid_expansion_") + "-source.osm.pbf"
        check(name in seeds and seeds.pop(name) == regional["source_seed_sha256"], "origen del recorte regional")
        check(path.with_name("sha256.txt").read_bytes() == (expected + "\n").encode("ascii")
              and regional["raw_sha256"] == expected and regional["source_id"] == source["source_id"]
              and regional["source_pbf_sha256"] == original["sha256"]
              and regional["source_provenance_sha256"] == stamp, path)


def verify_order(root, index, records, definition, record, *, local):
    """Coteja el orden conjunto, las celdas y las representaciones sin leer GT ni ejecutar modelos."""
    paths = {}
    for key, entry in index.items():
        path = entry["destino"] if local else key
        check(records[path]["sha256"] == entry["sha256"], path)
        paths.setdefault(entry["role"], []).append(root / path)
    verify_osm_sources(root, records, paths)
    combined, = paths["catálogo conjunto"]
    catalog = load(combined)
    check(records[str(combined.relative_to(root))]["sha256"] == definition["catalogo"], "catálogo")
    check([catalog[k] for k in ("spacing_m", "reserve", "k_dialogue", "k_output",
                                "candidate_count", "projected_crs")] ==
          [50, 50, 10, 10, 1671, "EPSG:25830"], "perfil de recuperación")
    features = load(root / "data/processed/map-assets/cells-centro-retiro-50m.geojson")["features"]
    cells = {f["properties"]["candidate_id"]: f for f in features}
    order = []
    check([row["region"] for row in catalog["regions"]] == ["centro", "retiro"], "partes")
    for row in catalog["regions"]:
        name = row["region"]
        check(row["config"] == name+"-region.json" and row["manifest"] == name+"-f1-50m.json", name)
        config = load(combined.parent / row["config"])
        check(config["region"]["crs"] == "EPSG:4326" and config["catalog"]["projected_crs"] == "EPSG:25830"
              and config["region"]["bbox"] == row["bounds"] == definition["regiones"][name]["bbox"], name)
        candidates = load(combined.parent / row["manifest"])["candidates"]
        check(len(candidates) == row["cells"] == {"centro": 1120, "retiro": 551}[name], name)
        for item in candidates:
            cid = item["candidate_id"]
            check(cells[cid]["properties"]["region"] == name and
                  cells[cid]["geometry"] == item["cell_geometry"], cid)
            order.append(cid)
    check(len(cells) == len(features) == len(set(order)) == 1671 and order == catalog["candidate_order"],
          "orden global")
    for manifest in paths["F4 visual"]:
        for item in load(manifest)["images"]:
            path = manifest.parent / item["image_path"]
            check(path.parent == manifest.parent / "images" and path.resolve(strict=True) == path, path)
            key = str(path.relative_to(root))
            check(key not in records, key)
            record(path, 3, "raster", item["image_sha256"])
    check(sum(v["role"] == "raster" for v in records.values()) == 1671, "raster")
    profile = load(root / "fases/03_catalogo/perfil-madrid-20261014.json")
    original = None if local else load(root / ".runtime/madrid-expansion-final.QfBK57hW/activation-profile/profile.json")
    verified = verify_profile(root, index, profile, original)
    return dict(profile=verified, catalog=definition["catalogo"], regions=definition["regiones"], files=records,
                local=local, released_for_migration=False, checks_only=True)


def timestamp(data):
    return data["data_timestamp_utc"]


def listing(data):
    return {"counts": data["counts"], "missing_geometry_references":len(data["missing_geometry_references"])}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("--local", action="store_true", help="Solo índices de fase y data/, sin .runtime")
    parser.add_argument("--montajes-ct2l", action="store_true",
                        help="Exportar las rutas relativas de lectura para el trabajador CPU desde data/")
    args = parser.parse_args()
    result = audit(args.root, local=args.local or args.montajes_ct2l)
    if args.montajes_ct2l:
        result = ct2l_mounts(args.root, result["files"])
    print(json.dumps(result, indent=2, ensure_ascii=False))
