"""Materializa solo el pool aprobado y coteja los JPEG entregados por el selector v11."""
from hashlib import sha256
import os
from pathlib import Path
import re

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.interactive_mapillary import VARIANT
from src.tfg_phase0.interactive_photo_cache import InteractivePhotoCache
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, must, valid_sha
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion, excludes_photo


def closed_cache(pool, seal, exclusion, blobs, cache_root):
    """Copia solo objetos autorizados a la caché privada de una sesión sin red."""
    must("MAPILLARY_ACCESS_TOKEN" not in os.environ and sha256(pool).hexdigest() == seal,
         "PGX_PHOTO_POOL_DIVERGENT")
    data = decode(pool)
    policy = PhotoExclusion.load(exclusion, data["exclusion_sha256"])
    photos = data["photos"]
    expected = {p["image_id"]: p["metadata"] for p in photos}
    must(data["contract"] == "development-local-photo-pool/v1" and data["network"] is False
         and data["exact_and_perceptual_recheck_passed"] is True
         and len(expected) == len(photos) == len(blobs) > 0
         and set(blobs) == {p["sha256"] for p in photos}, "PGX_PHOTO_POOL_DIVERGENT")
    cache = InteractivePhotoCache(cache_root)
    reference = "closed-pgx-" + seal
    for item in photos:
        meta, key, fingerprint = item["metadata"], item["image_id"], item["sha256"]
        path = blobs[fingerprint]
        must(path.resolve(strict=True) == path and path.is_file() and item["variant"] == VARIANT
             and meta["image_id"] == key and meta["source"] == "mapillary"
             and path.stat().st_size == item["size_bytes"], "PGX_PHOTO_POOL_DIVERGENT")
        content = path.read_bytes()
        must(sha256(content).hexdigest() == fingerprint and not excludes_photo(
             policy, meta, image_id=key, sequence_id=meta.get("sequence_id"), hashes=(fingerprint,), content=content),
             "PGX_PHOTO_EXCLUDED")
        must(cache.store(key, VARIANT, content, meta, reference=reference) == item, "PGX_PHOTO_POOL_DIVERGENT")
    must(cache.inventory(VARIANT) == expected, "PGX_PHOTO_POOL_DIVERGENT")
    return cache, reference


def decide_panel(request_path, *, media, ranking_sha256, catalogue, runner_uid):
    """Responde al buzón exterior sin clasificar vistas por proximidad o por semejanza."""
    from scripts.personal_8080_case import EXTERIOR_SHA256, verified_exteriors

    approved = verified_exteriors(catalogue, EXTERIOR_SHA256)
    folder = request_path.parent
    must(folder.resolve(strict=True) == folder and folder.stat().st_uid == runner_uid
         and not folder.stat().st_mode & 0o077 and os.geteuid() == runner_uid, "PGX_UNTRUSTED_ARTIFACT")
    request = decode(bounded_file(request_path, runner_uid))
    key = digest(request)
    source = Path(request["directory"])
    photos = request["photos"]
    must(request_path.name == key + ".request.json" and valid_sha(ranking_sha256)
         and request.keys() == {"directory", "ranking_sha256", "photos"}
         and request["ranking_sha256"] == ranking_sha256 and source.parent == media
         and valid_sha(source.name) and source.resolve(strict=True) == source
         and source.stat().st_uid == runner_uid and not source.stat().st_mode & 0o077
         and isinstance(photos, dict) and 1 <= len(photos) <= 10
         and len(set(photos.values())) == len(photos), "PGX_PANEL_DIVERGENT")
    receipts = {}
    for name, fingerprint in photos.items():
        must(re.fullmatch(r"I(?:[1-9]|10)\.jpg", name) and valid_sha(fingerprint)
             and sha256(bounded_file(source/name, runner_uid, limit=2**21)).hexdigest() == fingerprint,
             "PGX_PANEL_DIVERGENT")
        receipts[name] = approved.get(fingerprint, [])
    evidence = dict(request_sha256=key, catalog_sha256=EXTERIOR_SHA256, receipts=receipts,
                    unverified=sorted(name for name, refs in receipts.items() if not refs))
    verdict = dict(request_sha256=key, photos={name: bool(refs) for name, refs in receipts.items()})
    for suffix, document in (("evidence", evidence), ("decision", verdict)):
        fixed_file(folder / f"{key}.{suffix}.json", canonical_bytes(document) + b"\n")
    return dict(checked=len(photos), verified=sum(verdict["photos"].values()), unverified=len(evidence["unverified"]))
