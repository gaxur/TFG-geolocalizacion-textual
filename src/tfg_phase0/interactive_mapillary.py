"""Adquisición acotada de vistas para el panel y el refinamiento."""

from collections import defaultdict
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from time import monotonic, sleep

from PIL import Image, ImageOps, ImageStat
from shapely.geometry import shape

from .camera_candidate_spatial import annotate_ambiguity, classify_camera_candidate
from .crs import wgs84_to_epsg25830
from .mapillary_cache import MapillaryCacheError
from .mapillary_coverage import MapillaryCoverageError, expand_bbox_projected
from .private_photo_exclusion import excludes_photo


RADIUS_M = 100
VARIANT = "thumb_1024_url"
MAX_VIEWS = 12
MAX_BYTES = 600_000
MAX_METADATA = 10
PANEL_CANDIDATES = 10
REFINEMENT_CANDIDATES = 50


@lru_cache(maxsize=4096)
def _camera_cell_geometry(latitude, longitude, heading, camera_type, accuracy, x, y):
    camera = {"latitude": latitude, "longitude": longitude, "orientation_degrees": heading,
              "camera_type": camera_type, "horizontal_accuracy_m": accuracy}
    return classify_camera_candidate(camera, {"center_easting_m": x, "center_northing_m": y},
                                     round_radius_m=RADIUS_M)


def photo_options(candidates, inventory, *, rejected=None):
    pairs = []
    cache_geometry = len(candidates) <= PANEL_CANDIDATES
    for row in candidates:
        lat, lon = row["lat"], row["lon"]
        x, y = wgs84_to_epsg25830(lat, lon)
        for camera in inventory.values():
            if abs(camera["latitude"] - lat) > .002 or abs(camera["longitude"] - lon) > .003:
                continue
            if cache_geometry:
                spatial = _camera_cell_geometry(camera["latitude"], camera["longitude"],
                                                camera.get("orientation_degrees"), camera.get("camera_type"),
                                                camera.get("horizontal_accuracy_m"), x, y)
            else:
                spatial = classify_camera_candidate(camera, {"center_easting_m": x, "center_northing_m": y},
                                                    round_radius_m=RADIUS_M)
            if spatial["within_round"]:
                pairs.append({**(deepcopy(spatial) if cache_geometry else spatial),
                              "camera": camera, "global_record_id": str(camera["image_id"]),
                              "candidate_id": row["candidate_id"], "rank": row["rank"]})
            elif rejected is not None:
                rejected[row["candidate_id"]] += 1
    options = defaultdict(list)
    for pair in annotate_ambiguity(pairs):
        if (pair["classification"] in ("camera_inside_candidate", "camera_outside_view_compatible")
                and pair["ambiguity_status"] != "spatially_ambiguous"):
            options[pair["candidate_id"]].append(pair)
        elif rejected is not None:
            rejected[pair["candidate_id"]] += 1
    for rows in options.values():
        rows.sort(key=lambda row: (row["classification"] != "camera_inside_candidate",
                                   row["surface_distance_m"], -(row["camera"]["quality_score"] or 0),
                                   row["center_distance_m"], row["global_record_id"]))
    return options


def image_quality(raw):
    with Image.open(BytesIO(raw)) as source:
        if source.format != "JPEG" or min(source.size) < 224 or max(source.size) > 1024:
            raise ValueError("resolución o formato rechazados")
        image = ImageOps.exif_transpose(source).convert("RGB")
    with image:
        spread = ImageStat.Stat(ImageOps.grayscale(image)).stddev[0]
        if spread < 8:
            raise ValueError("contraste insuficiente")
        return {"dimensions": list(image.size), "pixel_sha256": sha256(image.tobytes()).hexdigest(),
                "luminance_stddev": round(spread, 2)}


class InteractiveMapillary:
    def __init__(self, client, cache, inventory, cells, *, exclusions=None):
        self.client, self.cache, self.inventory, self.cells = client, cache, inventory, cells
        self.exclusions = exclusions

    def acquire(self, candidates, *, reference, allow_network=True, cancelled=None, refinement=False,
                views_per_candidate=1):
        if views_per_candidate not in (1, 2) or (views_per_candidate == 2 and not refinement):
            raise ValueError("La segunda vista está reservada al refinamiento visual")
        limit = REFINEMENT_CANDIDATES if refinement else PANEL_CANDIDATES
        if len(candidates) > limit or len({row["candidate_id"] for row in candidates}) != len(candidates):
            raise ValueError(f"La adquisición exige candidatos distintos del Top-{limit}")
        network_candidates = candidates[:PANEL_CANDIDATES]
        network_ids = {row["candidate_id"] for row in network_candidates}
        start = monotonic()
        def allowed(camera):
            return self.exclusions is None or not excludes_photo(
                self.exclusions, camera, image_id=camera["image_id"], sequence_id=camera.get("sequence_id"),
            )

        inventory = {**self.inventory, **self.cache.inventory(VARIANT)}
        excluded = {key for key, camera in inventory.items() if not allowed(camera)}
        inventory = {key: camera for key, camera in inventory.items() if key not in excluded}
        inventory_size = len(inventory)
        geometry_rejections = defaultdict(int)
        before = photo_options(candidates, inventory, rejected=geometry_rejections)
        pages, views, downloads, hits, downloaded_bytes = {}, 0, 0, 0, 0
        selected, seen, pixel_hashes, attempted = {}, set(), set(), {}
        can_query = allow_network and self.client is not None
        next_request = start

        def ensure_live():
            if cancelled is not None and cancelled.is_set():
                raise InterruptedError("Adquisición fotográfica cancelada")

        def pace():
            nonlocal next_request
            sleep(max(0, next_request - monotonic()))
            ensure_live()
            next_request = monotonic() + self.client.config.request_interval_seconds

        if can_query:
            for candidate in network_candidates:
                key = candidate["candidate_id"]
                if before.get(key) or len(pages) >= MAX_METADATA:
                    continue
                west, south, east, north = shape(self.cells[key]).bounds
                bbox = expand_bbox_projected(dict(west=west, south=south, east=east, north=north),
                                             RADIUS_M)["query_bbox_wgs84"]
                try:
                    pace()
                    rows, more = self.client.local_page(bbox)
                    for row in rows:
                        if allowed(row):
                            inventory.setdefault(row["image_id"], row)
                        else:
                            excluded.add(row["image_id"])
                    pages[key] = {"status": "partial" if more else "complete", "bbox": bbox, "rows": len(rows)}
                except MapillaryCoverageError as error:
                    pages[key] = {"status": "error", "bbox": bbox, "error": str(error)}
                    if any(mark in str(error) for mark in ("HTTP 429", "HTTP 401", "HTTP 403")):
                        can_query = False
                        break
        options = before
        if len(inventory) != inventory_size:
            geometry_rejections = defaultdict(int)
            options = photo_options(candidates, inventory, rejected=geometry_rejections)
        details = []
        for candidate in candidates:
            ensure_live()
            key = candidate["candidate_id"]
            detail = {"candidate_id": key, "rank": candidate["rank"], "initial_compatible": len(before[key]),
                      "compatible": len(options[key]), "geometry_rejections": geometry_rejections[key],
                      "available": False, "attempts": []}
            details.append(detail)
            attached = 0
            for pair in options[key]:
                image_id, camera = pair["global_record_id"], pair["camera"]
                if image_id in seen:
                    continue
                if image_id not in attempted:
                    try:
                        cached = self.cache.acquire(image_id, VARIANT, reference=reference)
                        if cached is not None:
                            path, record = cached
                            metadata = record["metadata"]
                            hits += 1
                            if self.exclusions and excludes_photo(
                                    self.exclusions, metadata, image_id=image_id,
                                    sequence_id=metadata.get("sequence_id"), content=path.read_bytes()):
                                attempted[image_id] = ("private_exclusion", None)
                                excluded.add(image_id)
                        elif can_query and key in network_ids and views < MAX_VIEWS:
                            views += 1
                            pace()
                            info = self.client.image_metadata(image_id, ("id", "creator", VARIANT))
                            if str(info.get("id")) != image_id or not info.get(VARIANT):
                                raise MapillaryCoverageError("miniatura no disponible")
                            ensure_live()
                            raw, _ = self.client.download_bytes(info[VARIANT], max_bytes=MAX_BYTES)
                            downloads += 1
                            downloaded_bytes += len(raw)
                            if self.exclusions and excludes_photo(self.exclusions, camera, image_id=image_id,
                                    sequence_id=camera.get("sequence_id"), content=raw):
                                attempted[image_id] = ("private_exclusion", None)
                                detail["attempts"].append({"status": "private_exclusion"})
                                excluded.add(image_id)
                                continue
                            try:
                                quality = image_quality(raw)
                            except (Image.DecompressionBombError, OSError, ValueError) as error:
                                attempted[image_id] = ("quality_rejected", str(error))
                                detail["attempts"].append({"image_id": image_id, "status": "quality_rejected"})
                                continue
                            creator = info.get("creator")
                            author = creator.get("username") if isinstance(creator, dict) else None
                            if not author:
                                raise MapillaryCoverageError("atribución de autor no disponible")
                            metadata = {**camera, **quality, "author": author,
                                        "license": "CC BY-SA 4.0", "original": f"https://www.mapillary.com/app/?pKey={image_id}"}
                            self.cache.store(image_id, VARIANT, raw, metadata, reference=reference)
                            path, _ = self.cache.acquire(image_id, VARIANT, reference=reference)
                        else:
                            status = "cache_miss" if not allow_network else "acquisition_unavailable"
                            attempted[image_id] = (status, None)
                        if image_id not in attempted:
                            attempted[image_id] = ("available", (path, metadata))
                    except InterruptedError:
                        raise
                    except (MapillaryCoverageError, MapillaryCacheError, OSError, ValueError) as error:
                        if any(mark in str(error) for mark in ("HTTP 429", "HTTP 401", "HTTP 403")):
                            can_query = False
                        attempted[image_id] = ("acquisition_error", str(error))
                status, item = attempted[image_id]
                detail["attempts"].append({"status": status} if status == "private_exclusion"
                                          else {"image_id": image_id, "status": status})
                if status != "available":
                    continue
                path, metadata = item
                pixels = metadata["pixel_sha256"]
                if pixels in pixel_hashes:
                    detail["attempts"][-1]["status"] = "duplicate_content"
                    continue
                view_key = key if views_per_candidate == 1 else image_id
                selected[view_key] = {**pair, "path": path, "provenance": metadata}
                detail["available"] = True
                if attached == 0:
                    detail["image_id"] = image_id
                if views_per_candidate > 1:
                    detail.setdefault("image_ids", []).append(image_id)
                seen.add(image_id)
                pixel_hashes.add(pixels)
                attached += 1
                if attached == views_per_candidate:
                    break
            if not options[key]:
                state = pages.get(key, {}).get("status")
                detail["coverage_status"] = ("no_compatible_in_local_query" if state == "complete"
                                             else "metadata_query_error" if state == "error" else "coverage_unverified")
                detail["availability_reason"] = ("acquisition_error" if state == "error"
                    else "geometry_rejected" if geometry_rejections[key]
                    else "no_coverage" if state == "complete" else "coverage_unverified")
            elif detail["available"]:
                detail["availability_reason"] = "available"
            else:
                statuses = {attempt["status"] for attempt in detail["attempts"]}
                detail["availability_reason"] = ("acquisition_error" if "acquisition_error" in statuses
                    else "quality_rejected" if "quality_rejected" in statuses else "no_usable_cached_view")
        return selected, {"candidates": details, "local_pages": pages, "image_metadata_requests": views,
                          "downloads": downloads, "cache_hits": hits, "downloaded_bytes": downloaded_bytes,
                          "elapsed_seconds": monotonic() - start, "panel_size": len(selected),
                          **({"photo_exclusion_sha256": self.exclusions.seal, "excluded_assets": len(excluded)}
                             if self.exclusions else {})}
