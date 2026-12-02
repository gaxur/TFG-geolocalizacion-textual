"""Selector perfil B parametrizado a partir de select-e0.py del expediente Flexible."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

from src.tfg_phase0.camera_candidate_spatial import annotate_ambiguity, classify_camera_candidate
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.dialogue_text_blocks import digest
from src.tfg_phase0.private_photo_exclusion import excludes_photo

from .dialogue_workers import PANEL_SIZE

ADAPTIVE_PROFILE = "B_adaptive"
MISSING_REASON = "NO_ELIGIBLE_LOCAL_IMAGE"


def validate_visual_policy(profile, minimum):
    if (profile not in ("B", ADAPTIVE_PROFILE)
            or type(minimum) is not int or minimum not in (9, PANEL_SIZE)
            or profile == "B" and minimum != PANEL_SIZE):
        raise ValueError("Política de cobertura visual inválida")


class InsufficientPanel(ValueError):
    def __init__(self, profile, available, minimum):
        super().__init__(f"Perfil {profile} incompleto: {available} de {PANEL_SIZE} candidatos con evidencia local")
        self.available = available
        self.minimum = minimum
        self.technical_acquisition = None


class ProfileBPanel:
    def __init__(self, inventory: dict, cache: Path, output: Path, *, exclusions=None):
        self.inventory = inventory["images"]
        self.cache = cache
        self.output = output
        self.exclusions = exclusions

    def __call__(self, payload: dict, *, selected_views=None) -> dict:
        from PIL import Image

        profile = payload.get("visual_profile", "B")
        minimum = payload.get("minimum_images", 9 if profile == ADAPTIVE_PROFILE else PANEL_SIZE)
        validate_visual_policy(profile, minimum)
        candidates = payload["candidates"]
        rows = []
        for candidate in candidates if selected_views is None else ():
            lat, lon = candidate["lat"], candidate["lon"]
            x, y = wgs84_to_epsg25830(lat, lon)
            for camera in self.inventory:
                image_id = str(camera["image_id"])
                if self.exclusions and self.exclusions.excludes(
                        source="mapillary", image_id=image_id, sequence_id=camera.get("sequence_id"),
                        url=camera.get("original", f"https://www.mapillary.com/app/?pKey={image_id}")):
                    continue
                if not re.fullmatch(r"[0-9]+", image_id):
                    continue
                if abs(camera["latitude"] - lat) > .002 or abs(camera["longitude"] - lon) > .003:
                    continue
                path = self.cache / f"{image_id}.jpg"
                if not path.is_file() or path.is_symlink():
                    continue
                spatial = classify_camera_candidate(camera, {"center_easting_m": x, "center_northing_m": y})
                if spatial["within_round"]:
                    rows.append({**spatial, "global_record_id": image_id, "candidate_id": candidate["candidate_id"],
                                 "rank": candidate["rank"], "camera": camera, "path": path})
        options = annotate_ambiguity(rows) if selected_views is None else list(selected_views.values())
        options.sort(key=lambda row: (
            row["rank"], row["classification"] != "camera_inside_candidate", row["surface_distance_m"],
            -(row["camera"]["quality_score"] or 0), row["center_distance_m"], row["global_record_id"],
        ))
        selected = {}
        source_hashes = set()
        derivatives = {}
        for row in options:
            rank, path = row["rank"], row["path"]
            if (rank in selected or row["classification"] not in ("camera_inside_candidate", "camera_outside_view_compatible")
                    or row["ambiguity_status"] == "spatially_ambiguous"):
                continue
            try:
                content = path.read_bytes()
                source_sha = sha256(content).hexdigest()
                provenance = row.get("provenance", row["camera"])
                if provenance.get("source", "mapillary") != "mapillary":
                    continue
                if self.exclusions and excludes_photo(
                        self.exclusions, provenance, image_id=row["global_record_id"],
                        sequence_id=row["camera"].get("sequence_id"), hashes=(source_sha,), content=content):
                    continue
                if source_sha in source_hashes:
                    continue
                with Image.open(BytesIO(content)) as image:
                    if image.format != "JPEG" or min(image.size) < 224:
                        continue
                    rgb = image.convert("RGB")
                with rgb:
                    rgb.thumbnail((560, 560), Image.Resampling.LANCZOS)
                    width, height = rgb.size
                    blob = BytesIO()
                    rgb.save(blob, format="JPEG", quality=95, subsampling=0)
            except (OSError, ValueError):
                continue
            media = blob.getvalue()
            image_sha = sha256(media).hexdigest()
            if self.exclusions and image_sha in self.exclusions.hashes:
                continue
            if image_sha in derivatives:
                continue
            selected[rank] = {
                "rank": rank, "candidate_id": row["candidate_id"], "image_id": row["global_record_id"],
                "source": "mapillary", "source_sha256": source_sha, "sha256": image_sha,
                "width": width, "height": height, "size_bytes": len(media),
                "sequence_id": row["camera"]["sequence_id"], "association": row["classification"],
                "surface_distance_m": row["surface_distance_m"], "logical_path": f"I{rank}.jpg",
            }
            if "provenance" in row:
                selected[rank]["provenance"] = row["provenance"]
            source_hashes.add(source_sha)
            derivatives[image_sha] = media
        if len(selected) < minimum:
            raise InsufficientPanel(profile, len(selected), minimum)
        identity = {"payload": payload, "exclusion_sha256": self.exclusions.seal} if self.exclusions else payload
        directory = self.output / digest(identity)
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        images = list(selected.values())
        for row in images:
            path = directory / row["logical_path"]
            try:
                with path.open("xb") as handle:
                    handle.write(derivatives[row["sha256"]])
            except FileExistsError:
                if sha256(path.read_bytes()).hexdigest() != row["sha256"]:
                    raise ValueError("JPEG existente con identidad divergente")
        panel = {"profile": profile, "ranking_sha256": payload["ranking_sha256"],
                 "media_directory": str(directory), "images": images}
        if profile == ADAPTIVE_PROFILE:
            coverage = []
            for candidate in candidates:
                rank = candidate["rank"]
                image = selected.get(rank)
                coverage.append({
                    "rank": rank, "candidate_id": candidate["candidate_id"],
                    "visual_status": "available" if image else "unavailable",
                    "image_ref": f"I{rank}" if image else None,
                    "missing_reason": None if image else MISSING_REASON,
                    "association": image["association"] if image else None,
                })
            panel.update(candidates=coverage, candidate_count=len(candidates), image_count=len(images),
                         minimum_images=minimum)
        return panel

