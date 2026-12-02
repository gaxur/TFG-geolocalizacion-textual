#!/usr/bin/env python3
"""Amplía el lote público por cuadrícula a partir de metadatos de Commons archivados."""

import argparse
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
import sys
from time import sleep
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.tfg_phase0.closed_commons import LICENSE, https_url
from src.tfg_phase0.dialogue_text_blocks import canonical_bytes, digest
from src.tfg_phase0.expansion_profile import ExpansionProfile
from src.tfg_phase0.interactive_mapillary import MAX_BYTES, image_quality
from src.tfg_phase0.private_photo_exclusion import MAX_DISTANCE, PhotoExclusion, excludes_photo, photo_fingerprints

HOST = "commons.wikimedia.org"
USER_AGENT = "Atlas-TFG/1.0 (https://github.com/gaxur/TFG-geolocalizacion-textual)"
CAMERA = re.compile(r"\{\{Location(?:[ _]dec)?\s*\|\s*([+-]?[\d.]+)\s*\|\s*([+-]?[\d.]+)([^}]*)\}\}", re.I)
HEADING = re.compile(r"\bheading\s*[:=]\s*([\d.]+)", re.I)


def fetch(url, hosts, limit):
    def allowed(value):
        parsed = urlsplit(value)
        return parsed.scheme == "https" and parsed.netloc in hosts

    if not allowed(url):
        raise ValueError("URL ajena al proveedor Commons")
    with urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=14) as response:
        if not allowed(response.geturl()):
            raise ValueError("Redirección ajena al proveedor Commons")
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Límite de bytes excedido")
    return data


def discover(path, tile, limit, radius):
    if path.exists():
        return json.loads(path.read_bytes())["query"]["pages"], "archived"
    if not tile["error"]:
        raise ValueError("Falta una página de metadatos previamente archivada")
    lat, lon = tile["center"]
    query = {"action": "query", "format": "json", "formatversion": 2, "generator": "geosearch",
             "ggscoord": f"{lat}|{lon}", "ggsradius": radius, "ggsnamespace": 6, "ggslimit": limit,
             "prop": "coordinates|imageinfo|revisions", "rvprop": "ids|content", "rvslots": "main",
             "iiprop": "extmetadata|url|mime|size|metadata|timestamp|sha1", "iiurlwidth": 960, "maxlag": 5}
    response = fetch(f"https://{HOST}/w/api.php?" + urlencode(query), {HOST}, 4_000_000)
    document = json.loads(response)
    if "error" in document:
        raise ValueError(document["error"]["code"])
    with path.open("xb") as stream:
        stream.write(response)
    return document.get("query", {}).get("pages", []), "fresh"


def metadata(page, tile, bbox):
    info, = page["imageinfo"]
    revision = page["revisions"][0]
    ext = info["extmetadata"]

    def field(name):
        return ext.get(name, {}).get("value", "")

    position = CAMERA.search(revision["slots"]["main"]["content"])
    author = unescape(re.sub(r"<[^>]+>", "", field("Artist"))).strip()
    license = field("License")
    license_url = field("LicenseUrl")
    if (position is None or info["mime"] != "image/jpeg"
            or min(info.get("thumbwidth", 0), info.get("thumbheight", 0)) < 224
            or not author or not LICENSE.fullmatch(license) or field("Restrictions")):
        return None
    kind, version = license.removeprefix("cc-").rsplit("-", 1)
    if license_url.removesuffix("/") != f"https://creativecommons.org/licenses/{kind}/{version}":
        return None
    lat, lon = map(float, position.group(1, 2))
    if (not bbox["south"] <= lat <= bbox["north"] or not bbox["west"] <= lon <= bbox["east"]
            or not any(abs(lat - loc["lat"]) < .00001 and abs(lon - loc["lon"]) < .00001
                       for loc in page.get("coordinates", []))):
        return None
    heading_match = HEADING.search(position.group(3))
    heading = float(heading_match[1]) if heading_match else None
    if heading is not None and not 0 <= heading < 360:
        return None
    if (not https_url(info["descriptionurl"], {HOST}, "/wiki/File:")
            or not https_url(info["url"], {"upload.wikimedia.org"}, "/wikipedia/commons/")
            or not https_url(info["thumburl"], {"upload.wikimedia.org", "thumb.wikimedia.org"}, "/wikipedia/commons/")):
        return None
    return {"source": "commons", "image_id": str(page["pageid"]), "revision_id": revision["revid"],
            "name": page["title"].removeprefix("File:").replace(" ", "_"),
            "latitude": lat, "longitude": lon, "position_source": "Commons Location camera template",
            "orientation_degrees": heading, "orientation_source": "Commons heading" if heading_match else None,
            "sequence_id": None, "license": license, "license_url": license_url, "attribution": author,
            "page_url": info["descriptionurl"], "original_url": info["url"], "asset_url": info["thumburl"],
            "commons_original_sha1": info["sha1"], "asset_timestamp": info["timestamp"],
            "original_size_bytes": info["size"], "quality_score": None, "discovery_tile": tile}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--previous", required=True, type=Path)
    parser.add_argument("--previous-sha256", required=True)
    parser.add_argument("--profile", required=True, type=Path)
    parser.add_argument("--witness-exclusion", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    base = args.previous.resolve(strict=True).parent
    original = args.previous.read_bytes()
    if sha256(original).hexdigest() != args.previous_sha256:
        raise ValueError("Manifiesto previo divergente")
    old = json.loads(original)
    profile = ExpansionProfile(ROOT, args.profile, old["profile_sha256"])
    exclusions = PhotoExclusion.load(args.witness_exclusion, old["excluded_witness_sha256"])
    if args.out.resolve().parent != base:
        raise ValueError("El sucesor debe conservar los blobs ya archivados")
    with args.out.open("xb"):
        pass

    assets = list(old["assets"])
    attempted = {row["image_id"] for row in assets + old["rejected"]}
    recognized = {row[key] for row in assets for key in ("sha256", "pixel_sha256")}
    fingerprints = {int(value, 16) for row in assets for value in row["fingerprints"]}
    logs, rejected = [], []
    for tile in old["tiles"]:
        point = tile["center"]
        archived = base / ("grid-" + "_".join(map(str, point)) + ".json")
        log = {"center": point, "candidate_attempts": []}
        logs.append(log)
        try:
            pages, status = discover(archived, tile, old["query_limit"], old["radius_m"])
            log["metadata"] = status
        except (OSError, ValueError, KeyError) as error:
            log["metadata"] = str(error)
            continue
        options = []
        for page in pages:
            try:
                row = metadata(page, point, profile.area["bbox"])
            except (TypeError, KeyError, ValueError):
                continue
            if row and row["image_id"] not in attempted and not excludes_photo(exclusions, row, image_id=row["image_id"]):
                options.append(row)
        options.sort(key=lambda row: (row["orientation_degrees"] is None,
                                      (row["latitude"] - point[0])**2 + (row["longitude"] - point[1])**2,
                                      int(row["image_id"])))
        for row in options[:2]:
            identifier = row["image_id"]
            attempted.add(identifier)
            log["candidate_attempts"].append(identifier)
            try:
                sleep(.4)
                data = fetch(row["asset_url"], {"upload.wikimedia.org", "thumb.wikimedia.org"}, MAX_BYTES)
                quality = image_quality(data)
                sha = sha256(data).hexdigest()
                variants = photo_fingerprints(data)
                hashes = {int(value, 16) for value in variants}
                if (not hashes or sha in recognized or quality["pixel_sha256"] in recognized
                        or any((earlier ^ value).bit_count() <= MAX_DISTANCE
                               for earlier in fingerprints for value in hashes)
                        or excludes_photo(exclusions, row, image_id=identifier, hashes=(sha,), content=data)):
                    raise ValueError("Duplicado, huella insuficiente o exclusión")
                path = Path("jpg") / f"{sha}.jpg"
                with (base / path).open("xb") as stream:
                    stream.write(data)
                assets.append({**row, **quality, "size_bytes": len(data), "sha256": sha,
                               "fingerprints": sorted(variants), "path": str(path)})
                recognized.update((sha, quality["pixel_sha256"]))
                fingerprints.update(hashes)
            except (OSError, ValueError) as error:
                rejected.append({"image_id": identifier, "reason": str(error)})
    successor = {**old, "assets": assets, "rejected": [*old["rejected"], *rejected],
                 "covered_cells_single_candidate": None,
                 "extension": {"previous_file_sha256": args.previous_sha256, "per_tile_attempt_limit": 2,
                               "tile_log": logs, "accepted": len(assets) - len(old["assets"])}}
    args.out.write_bytes(canonical_bytes(successor))
    print(json.dumps({"assets": len(assets), "extension": successor["extension"]["accepted"],
                      "attempts": sum(len(log["candidate_attempts"]) for log in logs),
                      "file_sha256": sha256(args.out.read_bytes()).hexdigest(),
                      "canonical_sha256": digest(successor)}))


if __name__ == "__main__":
    main()
