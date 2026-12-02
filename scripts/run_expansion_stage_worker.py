#!/usr/bin/env python3
"""Trabajo del contenedor de ampliación. El supervisor arma y limita la operación."""

from hashlib import sha256
import io
import json
import os
from pathlib import Path
import resource
import shlex
import shutil
import subprocess
import sys
from threading import Event, Thread
from time import monotonic


ROOT = Path(__file__).resolve().parents[1]
OUT = Path("/run-output")
REGIONS = ("centro", "retiro")


def read(path):
    return json.loads(path.read_bytes())


def publish(name, document):
    with (OUT / name).open("x", encoding="utf-8") as stream:
        json.dump(document, stream, ensure_ascii=False, allow_nan=False, indent=2)
        stream.write("\n")


def used(path):
    stat = os.statvfs(path)
    return (stat.f_blocks - stat.f_bfree) * stat.f_frsize


def local_size(root):
    size = 0
    for path in root.rglob("*"):
        try:
            if path.is_file():
                size += path.stat().st_size
        except FileNotFoundError:
            continue
    return size


def monitor(stop, peaks, disk_scratch):
    while True:
        db = Path("/var/lib/postgresql")
        db_bytes = local_size(db) if disk_scratch else used(db) if (db / "16/expansion").exists() else 0
        tmp = Path("/tmp")
        tmp_bytes = local_size(tmp) if disk_scratch else used(tmp)
        output_bytes = local_size(OUT)
        for key, value in (("postgis_scratch_bytes", db_bytes), ("tmp_scratch_bytes", tmp_bytes),
                           ("output_bytes", output_bytes), ("total_bytes", db_bytes + tmp_bytes + output_bytes)):
            peaks[key] = max(peaks.get(key, 0), value)
        if stop.wait(2):
            return


def identify_bundles(path, parent_key):
    result = {}
    for manifest in path.glob("*/manifest.json"):
        document = read(manifest)
        result[document[parent_key]["manifest_sha256"]] = manifest.parent
    return result


def embed(args):
    staging, raster, image, utils_sha = args
    f1 = Path(staging) / "f1"
    bundles = identify_bundles(Path(raster) / "raster", "catalog")
    clip = "/models/ViT-L-14-336px.pt"
    checkpoint = ROOT / "checkpoints/CrossText2Loc/long_model_NewYork-mixed_1e-05_128_osm_epoch30_59.08.pth"
    for region in REGIONS:
        catalog = f1 / f"{region}-f1-50m.json"
        visual = bundles[sha256(catalog.read_bytes()).hexdigest()]
        subprocess.run([sys.executable, str(ROOT / "scripts/run_f4_crosstext2loc.py"), "embed",
                        "--visual-bundle", str(visual), "--catalog-manifest", str(catalog),
                        "--region-config", str(f1 / f"{region}-region.json"),
                        "--selection", str(f1 / f"{region}-f4-full-selection.json"),
                        "--checkpoint", str(checkpoint), "--clip-weights", clip,
                        "--cvg-text-root", str(ROOT / "external/CVG-Text"), "--cvg-utils-sha256", utils_sha,
                        "--container-image-id", image, "--device", "cuda", "--output-root", str(OUT / "embeddings")],
                       check=True)


def compare_carto(centro):
    sys.path.insert(0, str(ROOT))
    from PIL import Image
    from scripts.render_f4_osm_images import render_mosaic

    manifest = read(centro / "manifest.json")
    rows = manifest["images"]
    checks = []
    for index in range(8):
        row = rows[index * (len(rows) - 1) // 7]
        geometry = row["geometry"]
        style = ROOT / "external/openstreetmap-carto-v5.9.0/project.xml"
        mosaic = Path("/tmp/carto-golden-mosaic.png")
        render_mosaic(style, geometry, mosaic)
        x, y = (geometry[key] for key in ("crop_left_px", "crop_top_px"))
        with Image.open(mosaic) as source:
            crop = source.transform((256, 256), Image.Transform.EXTENT, (x, y, x + 256, y + 256),
                                    resample=Image.Resampling.BICUBIC)
            final = crop.resize((512, 512), Image.Resampling.BICUBIC).convert("RGB")
        encoded = io.BytesIO()
        final.save(encoded, format="PNG", optimize=False, compress_level=9)
        if sha256(encoded.getvalue()).hexdigest() != row["image_sha256"]:
            raise ValueError(f"El filtro Carto cambia el raster de control {row['candidate_id']}")
        checks.append({"candidate_id": row["candidate_id"], "sha256": row["image_sha256"]})
    mosaic.unlink()
    publish("carto-regional-equivalence.json", {"sample_centro_identical_bytes": checks})


def continue_retiro(command, disk_scratch, regional_aux, previous_pg):
    original = Path(command[1]).read_text(encoding="utf-8")
    loop = "for region in centro retiro; do"
    if original.count(loop) != 1:
        raise ValueError("No se pudo aislar el bucle de Carto para Retiro")
    centro = Path(command[-1])
    f1 = ROOT / command[2] / "f1"
    sys.path.insert(0, str(ROOT))
    from src.tfg_phase0.config import load_region_config
    from src.tfg_phase0.f4_preflight import load_verified_selection
    from src.tfg_phase0.f4_validation import load_verified_f1_catalog, validate_visual_bundle, verify_visual_image_files

    catalog = load_verified_f1_catalog(f1 / "centro-f1-50m.json", load_region_config(f1 / "centro-region.json"))
    selection, selection_sha = load_verified_selection(f1 / "centro-f4-full-selection.json", catalog)
    manifest = read(centro / "manifest.json")
    validate_visual_bundle(manifest, catalog, selection=selection, selection_sha256=selection_sha,
                           dataset_root=centro, project_root=ROOT)
    verify_visual_image_files(manifest, centro)
    narrowed = original.replace(loop, "for region in retiro; do")
    if disk_scratch:
        narrowed = narrowed.replace("--cache 2048", "--cache 768").replace(
            "-c jit=off", "-c jit=off -c shared_buffers=64MB -c max_wal_size=4GB")
    if previous_pg is not None:
        start = narrowed.index('test ! -e "$db"')
        stop = narrowed.index("python3 scripts/import_carto_auxiliaries.py")
        recover = '''test "$(cat "$db/PG_VERSION")" = 16
install -d -o postgres -g postgres /var/run/postgresql
runuser -u postgres -- /usr/lib/postgresql/16/bin/pg_ctl -D "$db" -o "-c listen_addresses='' -c jit=off -c shared_buffers=64MB -c max_wal_size=4GB" -w start
trap 'runuser -u postgres -- /usr/lib/postgresql/16/bin/pg_ctl -D "$db" -m fast -w stop' EXIT
psql -At -v ON_ERROR_STOP=1 -c "
  SELECT count(*) FROM pg_tables WHERE schemaname = 'public'
    AND tablename IN ('planet_osm_point','planet_osm_line','planet_osm_polygon','planet_osm_roads')
" | grep -qx '4'
'''
        narrowed = narrowed[:start] + recover + narrowed[stop:]
        publish("carto-resumed-postgis.json", {"source_packet": str(Path(previous_pg).relative_to(ROOT)),
                "source_tables_check": "point_line_polygon_roads", "source_pbf_reimported": False})
    env = os.environ.copy()
    if regional_aux:
        from src.tfg_phase0.f4_geometry import bbox_wgs84_to_epsg3857

        source = ROOT / "data/raw/osm/f4_sources/madrid-geofabrik-20261014/provenance.json"
        bounds = bbox_wgs84_to_epsg3857(read(source)["bbox"])
        bbox = [bounds.min_x - 20_000, bounds.min_y - 20_000, bounds.max_x + 20_000, bounds.max_y + 20_000]
        prefix = Path("/tmp/carto-regional-gdal")
        prefix.mkdir()
        executable = shutil.which("ogr2ogr")
        wrapper = prefix / "ogr2ogr"
        filter_args = " ".join(f"{coordinate:.3f}" for coordinate in bbox)
        wrapper.write_text(f'#!/bin/sh\nexec {shlex.quote(executable)} -spat {filter_args} -spat_srs EPSG:3857 "$@"\n')
        wrapper.chmod(0o700)
        env["PATH"] = f"{prefix}:{env['PATH']}"
        compare = shlex.join([sys.executable, str(Path(__file__).resolve()), "--compare-carto", str(centro)])
        narrowed = narrowed.replace("for region in retiro; do", compare + "\nfor region in retiro; do")
        narrowed = narrowed.replace("--operation-script scripts/import_carto_auxiliaries.py",
                                    "--operation-script scripts/import_carto_auxiliaries.py "
                                    "--operation-script scripts/run_expansion_stage_worker.py")
        publish("carto-regional-aux.json", {"spatial_filter_crs": "EPSG:3857", "bounds": bbox,
                "margin_on_pbf_bounds_m": 20_000, "geometry_clipping": False})
    with (OUT / "carto-worker.log").open("x", encoding="utf-8") as log:
        subprocess.run(["bash", "-s", *command[2:-2]], input=narrowed, stdout=log,
                       stderr=subprocess.STDOUT, text=True, check=True, env=env)
    parent = ROOT / command[4] / "raster"
    (parent / centro.name).symlink_to(os.path.relpath(centro, parent), target_is_directory=True)


def main():
    stage, *command = sys.argv[1:]
    if stage == "--compare-carto":
        compare_carto(Path(command[0]))
        return
    previous_pg = None
    if stage == "carto" and command[-2] == "--resume-pg":
        _, previous_pg = command[-2:]
        del command[-2:]
    regional_aux = stage == "carto" and command[-1] == "--regional-aux"
    if regional_aux:
        command.pop()
    disk_scratch = stage == "carto" and command[-1] == "--disk-scratch"
    if disk_scratch:
        command.pop()
    stop, peaks = Event(), {}
    watcher = Thread(target=monitor, args=(stop, peaks, disk_scratch), daemon=True)
    watcher.start()
    start = monotonic()
    try:
        if stage == "carto" and command[-2] == "--continue-retiro":
            continue_retiro(command, disk_scratch, regional_aux, previous_pg)
        elif stage == "carto":
            subprocess.run(command, check=True)
        elif stage == "embed":
            embed(command)
        else:
            sys.path.insert(0, str(ROOT))
            from scripts.validate_expansion_gallery import rank_in_worker

            rank_in_worker(*command, output=OUT / "expanded-ranking.json")
    finally:
        stop.set()
        watcher.join()
        group_peak = Path("/sys/fs/cgroup/memory.peak")
        publish("worker-resources.json", {"elapsed_seconds": monotonic() - start, "sampled_storage_peaks": peaks,
                "scratch_backend": "disk" if disk_scratch else "tmpfs",
                "cgroup_memory_peak_bytes": int(group_peak.read_text()) if group_peak.is_file() else None,
                "child_max_rss_kib": resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss})


if __name__ == "__main__":
    main()
