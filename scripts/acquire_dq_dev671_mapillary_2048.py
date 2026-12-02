#!/usr/bin/env python3
"""Descarga dos thumb_2048_url solo bajo autorización DQ-DEV.6.72 aprobada."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.tfg_phase0.mapillary_coverage import MapillaryClient, MapillaryClientConfig  # noqa: E402
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic  # noqa: E402

IMAGE_IDS = ("164032475645528", "1103156960095151")


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def dotenv_token(path: Path) -> str | None:
    for line in path.read_text(encoding="utf-8").splitlines() if path.is_file() else ():
        value = line.strip()
        if value and not value.startswith("#") and "=" in value:
            key, raw = value.split("=", 1)
            if key.strip() == "MAPILLARY_ACCESS_TOKEN":
                token = raw.strip().strip('"').strip("'")
                return token or None
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--preflight-only", action="store_true")
    args = parser.parse_args()
    authorization = json.loads(args.authorization.read_text(encoding="utf-8"))
    if (
        authorization.get("contract_version") != "dq-dev672-mapillary-2048-authorization-v1"
        or authorization.get("status") != "OPERATOR_AUTHORIZED"
        or authorization.get("approved") is not True
        or authorization.get("terms_reviewed_for_resolution_extension") is not True
        or tuple(authorization.get("image_ids", ())) != IMAGE_IDS
        or authorization.get("requested_field") != "thumb_2048_url"
        or authorization.get("maximum_downloads") != 2
        or authorization.get("maximum_resolution_px") != 2048
        or authorization.get("output_root") != str(args.output_root)
        or authorization.get("one_shot") is not True
        or authorization.get("reusable") is not False
        or authorization.get("authorization_consumed") is not False
        or authorization.get("constraints", {}).get("automatic_retries") != 0
        or authorization.get("constraints", {}).get("alternative_endpoints_permitted") is not False
        or authorization.get("constraints", {}).get("temporary_url_persistence_permitted") is not False
    ):
        raise SystemExit("autorización 2048 ausente o incompatible; no se abrió red")
    token = os.environ.get("MAPILLARY_ACCESS_TOKEN") or dotenv_token(args.env_file) if args.env_file else os.environ.get("MAPILLARY_ACCESS_TOKEN")
    if not token:
        raise SystemExit("MAPILLARY_ACCESS_TOKEN ausente; no se abrió red")
    if args.output_root.exists():
        raise SystemExit("output-root ya existe")
    if args.output_root.parent != Path("/tmp/opencode"):
        raise SystemExit("output-root fuera de la caché experimental autorizada")
    if args.preflight_only:
        print(json.dumps({"status": "PREFLIGHT_PASS_NO_NETWORK", "image_ids": list(IMAGE_IDS), "downloads": 0, "output_exists": False}, sort_keys=True))
        return 0

    client = MapillaryClient(
        token,
        config=MapillaryClientConfig(max_retries=0, request_interval_seconds=0),
    )
    records = []
    payloads: list[tuple[Path, bytes]] = []
    for image_id in IMAGE_IDS:
        metadata = client.image_metadata(
            image_id,
            ("id", "creator", "camera_type", "width", "height", "thumb_2048_url"),
        )
        if str(metadata.get("id")) != image_id or metadata.get("camera_type") != "equirectangular":
            raise SystemExit("metadata Mapillary incompatible")
        url = metadata.get("thumb_2048_url")
        if not isinstance(url, str) or not url:
            raise SystemExit("thumb_2048_url no disponible")
        raw, media_type = client.download_bytes(url, max_bytes=16_000_000)
        from io import BytesIO

        with Image.open(BytesIO(raw)) as image:
            image.verify()
        with Image.open(BytesIO(raw)) as image:
            width, height = image.size
            image_format = image.format
        if width > 2048 or height > 2048 or width != 2 * height:
            raise SystemExit("resolución thumb_2048 inesperada")
        suffix = ".jpg" if image_format == "JPEG" else ".png" if image_format == "PNG" else None
        if suffix is None:
            raise SystemExit("formato de imagen no permitido")
        logical_path = Path("images") / f"{image_id}{suffix}"
        payloads.append((logical_path, raw))
        creator = metadata.get("creator") if isinstance(metadata.get("creator"), dict) else {}
        records.append(
            {
                "image_id": image_id,
                "logical_path": logical_path.as_posix(),
                "sha256": sha256_bytes(raw),
                "size_bytes": len(raw),
                "media_type": media_type,
                "format": image_format,
                "downloaded_resolution": [width, height],
                "source_resolution_reported": [metadata.get("width"), metadata.get("height")],
                "camera_type": metadata.get("camera_type"),
                "creator": creator,
                "provider": "Mapillary",
                "download_mechanism": "official thumb_2048_url returned by image metadata; URL not persisted",
                "acquired_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            }
        )
    args.output_root.mkdir(parents=True)
    for relative, payload in payloads:
        path = args.output_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
    manifest = {
        "schema_version": "1.0",
        "contract_version": "dq-dev672-mapillary-2048-cache-v1",
        "status": "MAPILLARY_2048_ACQUIRED",
        "authorization_sha256": hashlib.sha256(args.authorization.read_bytes()).hexdigest(),
        "records": records,
        "ground_truth_used": False,
        "rankings_used": False,
        "models_used": False,
        "automatic_retries": 0,
    }
    finalize_public_json_atomic(output_path=args.output_root / "manifest.json", document=manifest)
    print(json.dumps({"status": manifest["status"], "downloaded": len(records)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
