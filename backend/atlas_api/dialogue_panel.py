"""Selector perfil B parametrizado a partir de select-e0.py del expediente Flexible."""
from collections import OrderedDict
from hashlib import sha256
from io import BytesIO
from math import isqrt
from pathlib import Path
import re
from threading import Lock
from time import monotonic

from src.tfg_phase0.camera_candidate_spatial import annotate_ambiguity, classify_camera_candidate
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.dialogue_text_blocks import digest
from src.tfg_phase0.private_photo_exclusion import excludes_photo

from .dialogue_workers import PANEL_SIZE

ADAPTIVE_PROFILE = "B_adaptive"
MISSING_REASON = "NO_ELIGIBLE_LOCAL_IMAGE"
PERSONAL_VISUAL_TOKEN_BUDGET = 2_000
QWEN_VISUAL_PATCH = 28


def validate_visual_policy(profile, minimum):
    if (profile not in ("B", ADAPTIVE_PROFILE)
            or type(minimum) is not int or not 0 <= minimum <= PANEL_SIZE
            or profile == "B" and minimum != PANEL_SIZE):
        raise ValueError("Política de cobertura visual inválida")


class InsufficientPanel(ValueError):
    def __init__(self, profile, available, minimum):
        super().__init__(f"Perfil {profile} incompleto: {available} de {PANEL_SIZE} candidatos con evidencia local")
        self.available = available
        self.minimum = minimum
        self.technical_acquisition = None


def review_outdoor_panel(panel, directory, cancelled, publish, *, timeout=180):
    """Exige un dictamen ligado a los píxeles antes de entregar un panel de acreditación."""
    import json

    if not panel['images']:
        return panel
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    source = Path(panel['media_directory'])
    photos = {row['logical_path']: row['sha256'] for row in panel['images']}
    request = {'directory': str(source), 'photos': photos, 'ranking_sha256': panel['ranking_sha256']}
    key = digest(request)
    publish(directory / f'{key}.request.json', request)
    receipt = directory / f'{key}.decision.json'
    deadline = monotonic() + timeout
    while not receipt.is_file():
        if cancelled.wait(.25):
            raise InterruptedError('Cotejo exterior cancelado')
        if monotonic() >= deadline:
            raise ValueError('Panel sin cotejo exterior a tiempo')
    if cancelled.is_set():
        raise InterruptedError('Cotejo exterior cancelado')
    verdict = json.loads(receipt.read_bytes())
    if (set(verdict) != {'request_sha256', 'photos'} or verdict['request_sha256'] != key
            or set(verdict['photos']) != set(photos) or any(type(value) is not bool for value in verdict['photos'].values())):
        raise ValueError('Dictamen exterior ajeno al panel')
    approved = {name for name, value in verdict['photos'].items() if value}
    images = [row for row in panel['images'] if row['logical_path'] in approved]
    if len(images) < panel['minimum_images']:
        raise InsufficientPanel(panel['profile'], len(images), panel['minimum_images'])
    destination = source.parent / digest({'request': key, 'outdoors': sorted(approved)})
    destination.mkdir(mode=0o700, exist_ok=True)
    for name in approved:
        content = (source / name).read_bytes()
        if sha256(content).hexdigest() != photos[name]:
            raise ValueError('La vista exterior cambió tras el cotejo')
        target = destination / name
        try:
            with target.open('xb') as handle:
                handle.write(content)
        except FileExistsError:
            if target.read_bytes() != content:
                raise ValueError('La vista exterior aprobada difiere de su copia')
    coverage = [({**row, 'visual_status': 'unavailable', 'image_ref': None,
                  'missing_reason': 'NO_ELIGIBLE_LOCAL_IMAGE', 'association': None}
                 if row['image_ref'] and row['image_ref'] + '.jpg' not in approved else row)
                for row in panel['candidates']]
    return {**panel, 'media_directory': str(destination), 'images': images,
            'image_count': len(images), 'candidates': coverage}


class ProfileBPanel:
    def __init__(self, inventory: dict, cache: Path, output: Path, *, exclusions=None):
        self.inventory = inventory["images"]
        self.cache = cache
        self.output = output
        self.exclusions = exclusions
        self._derivatives = OrderedDict()
        self._derivatives_lock = Lock()

    def _prepare_jpeg(self, content, source_sha, edge):
        from PIL import Image

        key = (source_sha, edge)
        with self._derivatives_lock:
            cached = self._derivatives.get(key)
            if cached is not None:
                self._derivatives.move_to_end(key)
                return cached
        with Image.open(BytesIO(content)) as image:
            if image.format != "JPEG" or min(image.size) < 224:
                return None
            rgb = image.convert("RGB")
        with rgb:
            rgb.thumbnail((edge, edge), Image.Resampling.LANCZOS)
            width, height = rgb.size
            blob = BytesIO()
            rgb.save(blob, format="JPEG", quality=95, subsampling=0)
        media = blob.getvalue()
        prepared = (media, sha256(media).hexdigest(), width, height)
        with self._derivatives_lock:
            self._derivatives[key] = prepared
            self._derivatives.move_to_end(key)
            if len(self._derivatives) > 2 * PANEL_SIZE:
                self._derivatives.popitem(last=False)
        return prepared

    def __call__(self, payload: dict, *, selected_views=None) -> dict:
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
        edge = 560
        if payload.get("visual_token_budget") == PERSONAL_VISUAL_TOKEN_BUDGET and profile == ADAPTIVE_PROFILE:
            eligible_ranks = {
                row["rank"] for row in options
                if row["classification"] in ("camera_inside_candidate", "camera_outside_view_compatible")
                and row["ambiguity_status"] != "spatially_ambiguous"
            }
            if eligible_ranks:
                # Qwen alinea ambos lados a 28 píxeles. Limitar el lado por el
                # número de vistas conserva candidatos y acota el peor caso cuadrado.
                edge = min(edge, QWEN_VISUAL_PATCH * isqrt(PERSONAL_VISUAL_TOKEN_BUDGET // len(eligible_ranks)))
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
                if any(
                        info.get("is_indoor") is True or info.get("capture_environment") in {"indoor", "underground"}
                        for info in (row["camera"], provenance)):
                    continue
                if self.exclusions and excludes_photo(
                        self.exclusions, provenance, image_id=row["global_record_id"],
                        sequence_id=row["camera"].get("sequence_id"), hashes=(source_sha,), content=content):
                    continue
                if source_sha in source_hashes:
                    continue
                prepared = self._prepare_jpeg(content, source_sha, edge)
            except (OSError, ValueError):
                continue
            if prepared is None:
                continue
            media, image_sha, width, height = prepared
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

