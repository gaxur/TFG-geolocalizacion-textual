"""Exclusión global de activos, sin referencias geográficas ni IDs de consultas."""

from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

from .dialogue_text_blocks import digest


CONTRACT = "atlas-global-photo-exclusion/v1"
HEX64 = re.compile(r"[0-9a-f]{64}")
PHASH_PATTERN = re.compile(r"[0-9a-f]{32}")
MAX_DISTANCE = 6


def photo_fingerprints(content):
    """Diferencias de luminancia en ambas direcciones, incluyendo recortes fijos."""
    from PIL import Image, ImageOps

    with Image.open(BytesIO(content)) as source:
        image = ImageOps.exif_transpose(source).convert("L")
    with image:
        width, height = image.size
        x, y = width // 8, height // 8
        rectangles = [(0, 0, width, height), (x, y, width - x, height - y),
                      (0, 0, width - 2 * x, height - 2 * y), (2 * x, 0, width, height - 2 * y),
                      (0, 2 * y, width - 2 * x, height), (2 * x, 2 * y, width, height)]
        hashes = set()
        for box in rectangles:
            with image.crop(box) as crop, crop.resize((9, 9), Image.Resampling.LANCZOS) as small:
                pixels = small.tobytes()
                value = 0
                for row in range(8):
                    for column in range(8):
                        i = row * 9 + column
                        value = (value << 1) | (pixels[i] > pixels[i + 1])
                        value = (value << 1) | (pixels[i] > pixels[i + 9])
                # Flat or nearly uniform crops offer little discrimination.
                if 12 <= value.bit_count() <= 116:
                    hashes.add(f"{value:032x}")
        return frozenset(hashes)


@dataclass(frozen=True)
class PhotoExclusion:
    seal: str
    asset_ids: frozenset[tuple[str, str]]
    sequence_ids: frozenset[tuple[str, str]]
    source_urls: frozenset[str]
    hashes: frozenset[str]
    fingerprints: tuple[int, ...]

    @classmethod
    def load(cls, path, expected_sha256):
        doc = json.loads(Path(path).read_bytes())
        fields = {"contract", "asset_ids", "sequence_ids", "source_urls", "sha256", "fingerprints"}
        if (not isinstance(doc, dict) or set(doc) != fields or doc["contract"] != CONTRACT
                or not isinstance(expected_sha256, str) or not HEX64.fullmatch(expected_sha256)
                or digest(doc) != expected_sha256 or any(not isinstance(doc[key], list) for key in fields - {"contract"})):
            raise ValueError("Exclusión global de fotografías divergente")

        def identifiers(key):
            values = doc[key]
            if any(not isinstance(row, list) or len(row) != 2
                   or any(not isinstance(item, str) or not item.strip() or item != item.strip() for item in row)
                   or row[0] != row[0].casefold() for row in values):
                raise ValueError("Identificadores de exclusión inválidos")
            return frozenset(map(tuple, values))

        for key, valid in (("source_urls", lambda value: value.startswith("https://") and value == value.strip()),
                           ("sha256", HEX64.fullmatch), ("fingerprints", PHASH_PATTERN.fullmatch)):
            if any(not isinstance(value, str) or not valid(value) for value in doc[key]):
                raise ValueError("Huellas o procedencia de exclusión inválidas")
        return cls(expected_sha256, identifiers("asset_ids"), identifiers("sequence_ids"),
                   frozenset(doc["source_urls"]), frozenset(doc["sha256"]),
                   tuple(sorted({int(value, 16) for value in doc["fingerprints"]})))

    def excludes(self, *, source, image_id, sequence_id=None, url=None, hashes=(), content=None):
        if ((source, str(image_id)) in self.asset_ids or (source, str(sequence_id)) in self.sequence_ids
                or url in self.source_urls or self.hashes.intersection(hashes)):
            return True
        if content is None:
            return False
        if sha256(content).hexdigest() in self.hashes:
            return True
        if not self.fingerprints:
            return False
        variants = {int(value, 16) for value in photo_fingerprints(content)}
        return any((variant ^ excluded).bit_count() <= MAX_DISTANCE
                   for variant in variants for excluded in self.fingerprints)


def excludes_photo(exclusions, metadata, *, image_id, sequence_id=None, hashes=(), content=None):
    """Aplica identificadores y URL propios del proveedor además de las huellas."""
    source = metadata.get("source", "mapillary")
    variants = [metadata.get("original")]
    if source == "commons":
        variants.extend(metadata.get(key) for key in ("page_url", "original_url", "asset_url"))
        if metadata.get("name"):
            if exclusions.excludes(source=source, image_id=metadata["name"]):
                return True
    elif not variants[0]:
        variants = [f"https://www.mapillary.com/app/?pKey={image_id}"]
    if any(exclusions.excludes(source=source, image_id=image_id, sequence_id=sequence_id, url=url)
           for url in dict.fromkeys(variants)):
        return True
    return exclusions.excludes(source=source, image_id=image_id, sequence_id=sequence_id,
                               hashes=hashes, content=content)
