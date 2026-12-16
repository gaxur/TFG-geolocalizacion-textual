#!/usr/bin/env python3
"""Empaqueta el mismo recorte PNOA 2023 con mayor detalle en PMTiles raster."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import math
from time import monotonic
from tempfile import TemporaryDirectory
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import mercantile
from PIL import Image
from pmtiles.tile import Compression, TileType, zxy_to_tileid
from pmtiles.writer import Writer

from .prepare_madrid_pnoa import BOUND, ENDPOINT, RADIUS, ROOT, mercator

FILENAME = "madrid-pnoa-2023-hd.pmtiles"
BLOCK_WIDTH = 3328
TILE_SIZE = 512
MIN_ZOOM = 14
MAX_ZOOM = 18
MAX_BLOCK_BYTES = 6 * 1024**2


def request_block(xmin, ymin, xmax, ymax, width, height):
    params = urlencode({
        "SERVICE": "WMS", "REQUEST": "GetMap", "VERSION": "1.3.0",
        "LAYERS": "PNOA2023", "STYLES": "", "CRS": "EPSG:3857",
        "BBOX": f"{xmin},{ymin},{xmax},{ymax}", "WIDTH": width, "HEIGHT": height,
        "FORMAT": "image/jpeg",
    })
    url = f"{ENDPOINT}?{params}"
    request = Request(url, headers={"Accept": "image/jpeg", "User-Agent": "TFG-Geolocalizacion/1.0 (visor cartografico personal)"})
    with urlopen(request, timeout=50) as response:
        image = response.read(MAX_BLOCK_BYTES + 1)
        if response.headers.get_content_type() != "image/jpeg" or len(image) > MAX_BLOCK_BYTES:
            raise ValueError("El WMS no entregó un JPEG dentro del presupuesto")
    with Image.open(BytesIO(image)) as block:
        if block.format != "JPEG" or block.size != (width, height):
            raise ValueError("El bloque PNOA tiene formato o dimensiones inesperadas")
        return block.convert("RGB"), url, len(image), sha256(image).hexdigest()


def build_archive(bounds, path, *, block_width):
    start = monotonic()
    west, south, east, north = bounds
    xmin, xmax = (RADIUS * math.radians(lon) for lon in (west, east))
    ymin, ymax = (mercator(lat) for lat in (south, north))
    width, height = xmax - xmin, ymax - ymin
    block_height = round(block_width * height / width)
    if not 1 <= block_width <= BLOCK_WIDTH or not 1 <= block_height <= 4096:
        raise ValueError("Dimensiones WMS fuera del presupuesto")
    manifest = path.with_suffix(".json")
    if path.exists() or manifest.exists():
        raise FileExistsError("El PMTiles de alta resolución ya existe")

    with Image.new("RGBA", (2 * block_width, 2 * block_height)) as mosaic:
        blocks = []
        for row in range(2):
            for col in range(2):
                x = xmin + col * width / 2
                y = ymax - row * height / 2
                block, url, size, digest = request_block(x, y - height / 2, x + width / 2, y, block_width, block_height)
                with block:
                    mosaic.paste(block, (col * block_width, row * block_height))
                blocks.append({"url": url, "bytes": size, "sha256": digest})
        tiles = sorted(
            (tile for zoom in range(MIN_ZOOM, MAX_ZOOM + 1) for tile in mercantile.tiles(*bounds, zoom)),
            key=lambda tile: zxy_to_tileid(tile.z, tile.x, tile.y),
        )
        header = {
            "tile_type": TileType.WEBP, "tile_compression": Compression.NONE,
            "min_lon_e7": round(west * 1e7), "min_lat_e7": round(south * 1e7),
            "max_lon_e7": round(east * 1e7), "max_lat_e7": round(north * 1e7),
            "center_lon_e7": round((west + east) * .5e7), "center_lat_e7": round((south + north) * .5e7),
            "center_zoom": 16,
        }
        metadata = {"name": "Ortofoto PNOA Madrid 2023", "format": "webp",
                    "attribution": "Obra derivada de PNOA 2023 CC BY 4.0 scne.es"}
        with TemporaryDirectory(dir=path.parent, prefix=".pnoa-hd-") as stage:
            archive = Path(stage) / path.name
            with archive.open("xb") as sink:
                writer = Writer(sink)
                for tile in tiles:
                    left, bottom, right, top = mercantile.xy_bounds(tile)
                    pixel_extent = (
                        (left - xmin) / width * mosaic.width, (ymax - top) / height * mosaic.height,
                        (right - xmin) / width * mosaic.width, (ymax - bottom) / height * mosaic.height,
                    )
                    with mosaic.transform((TILE_SIZE, TILE_SIZE), Image.Transform.EXTENT, pixel_extent,
                                          Image.Resampling.BICUBIC, fillcolor=(0, 0, 0, 0)) as image:
                        buffer = BytesIO()
                        image.save(buffer, "WEBP", quality=88)
                        writer.write_tile(zxy_to_tileid(tile.z, tile.x, tile.y), buffer.getvalue())
                writer.finalize(header, metadata)
            if archive.stat().st_size > 60 * 1024**2:
                raise ValueError("El PMTiles regional de PNOA excede 60 MiB")
            record = {
                "archive": path.name, "year": 2023, "license": "CC BY 4.0",
                "bounds": bounds, "pixel_size_m": round(width * math.cos(math.radians((south + north) / 2)) / mosaic.width, 3),
                "tile_size": TILE_SIZE, "tiles": len(tiles), "size_bytes": archive.stat().st_size,
                "sha256": sha256(archive.read_bytes()).hexdigest(), "sources": blocks,
                "build_seconds": round(monotonic() - start, 3),
            }
            staged_manifest = Path(stage) / manifest.name
            staged_manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            archive.rename(path)
            staged_manifest.rename(manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--staging-manifest", type=Path)
    modes.add_argument("--retiro-este", action="store_true", help="Prepara la ortofoto del parque y su entorno oriental.")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    if args.retiro_este:
        target = args.output_dir or ROOT / "data/processed/map-assets"
        target.mkdir(parents=True, exist_ok=True)
        build_archive((-3.6906, 40.405, -3.658, 40.424), target / "madrid-retiro-este-pnoa-2023-hd.pmtiles",
                      block_width=3000)
        return
    if not args.staging_manifest and not args.output_dir:
        build_archive(BOUND, ROOT / "data/processed/map-assets" / FILENAME, block_width=BLOCK_WIDTH)
        return
    if not args.staging_manifest or not args.output_dir:
        parser.error("Indica --staging-manifest y --output-dir para generar la ampliación")
    document = json.loads(args.staging_manifest.read_bytes())
    regions = {entry["region"]: entry["bounds"] for entry in document["regions"]}
    if document["contract_version"] != "madrid-expansion-staging/v1" or regions.keys() != {"centro", "retiro"}:
        parser.error("Se requiere el manifiesto de staging de Centro y Retiro")
    args.output_dir.mkdir(mode=0o700)
    for name, bbox in sorted(regions.items()):
        bounds = tuple(bbox[key] for key in ("west", "south", "east", "north"))
        west, south, east, north = bounds
        width_m = RADIUS * math.radians(east - west) * math.cos(math.radians((south + north) / 2))
        path = args.output_dir / f"madrid-{name}-pnoa-2023-hd.pmtiles"
        build_archive(bounds, path, block_width=math.ceil(width_m / (2 * 0.331)))


if __name__ == "__main__":
    main()
