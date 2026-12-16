#!/usr/bin/env python3
"""Recorta una ortofoto PNOA 2023 de Madrid mediante una petición WMS acotada."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[4]
ENDPOINT = "https://www.ign.es/wms/pnoa-historico"
BOUND = (-3.717, 40.407, -3.691, 40.425)
RADIUS = 6378137
PIXELS = (3072, 2790)
IMAGE = "madrid-pnoa-2023.jpg"
LIMIT = 4 * 1024**2


def mercator(lat):
    return RADIUS * math.asinh(math.tan(math.radians(lat)))


def main():
    west, south, east, north = BOUND
    xmin, xmax = (RADIUS * math.radians(lon) for lon in (west, east))
    ymin, ymax = (mercator(lat) for lat in (south, north))
    query = urlencode({
        "SERVICE": "WMS", "REQUEST": "GetMap", "VERSION": "1.3.0",
        "LAYERS": "PNOA2023", "STYLES": "", "CRS": "EPSG:3857",
        "BBOX": f"{xmin},{ymin},{xmax},{ymax}", "WIDTH": PIXELS[0],
        "HEIGHT": PIXELS[1], "FORMAT": "image/jpeg",
    })
    url = f"{ENDPOINT}?{query}"
    directory = ROOT / "data/processed/map-assets"
    image, manifest = directory / IMAGE, directory / "madrid-pnoa-2023.json"
    if image.exists() or manifest.exists():
        raise FileExistsError("El recorte PNOA de la demo ya existe")
    with urlopen(url, timeout=45) as response:
        data = response.read(LIMIT + 1)
        if response.headers.get_content_type() != "image/jpeg" or not data.startswith(b"\xff\xd8") or len(data) > LIMIT:
            raise ValueError("El WMS no entregó un JPEG dentro del presupuesto")
    metadata = {
        "image": IMAGE, "coordinates": [[west, north], [east, north], [east, south], [west, south]],
        "width": PIXELS[0], "height": PIXELS[1], "year": 2023, "license": "CC BY 4.0",
        "attribution": "Obra derivada de PNOA 2023 CC BY 4.0 scne.es",
        "source": url, "size_bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
    }
    with image.open("xb") as target:
        target.write(data)
    with manifest.open("x", encoding="utf-8") as target:
        json.dump(metadata, target, ensure_ascii=False, indent=2)
        target.write("\n")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    main()
