"""Corpus Commons cerrado detrás del puerto ordinario de adquisición."""

from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
import re
from urllib.parse import urlsplit

from .dialogue_text_blocks import digest
from .interactive_mapillary import InteractiveMapillary, MAX_BYTES, VARIANT, image_quality
from .private_photo_exclusion import HEX64, excludes_photo


LICENSE = re.compile(r"cc-by(?:-sa)?-(?:2\.0|2\.5|3\.0|4\.0)")


def https_url(url, hosts, prefix):
    parsed = urlsplit(url)
    return (parsed.scheme == "https" and parsed.netloc in hosts and parsed.path.startswith(prefix)
            and parsed.path != prefix)


class ClosedCommons:
    """Inventario y blobs de solo lectura. El selector y la geometría son los ordinarios."""

    def __init__(self, path, *, file_sha256, canonical_sha256, profile_sha256):
        path = Path(path).resolve(strict=True)
        self.root = path.parent
        raw = path.read_bytes()
        manifest = json.loads(raw)
        if (sha256(raw).hexdigest() != file_sha256 or digest(manifest) != canonical_sha256
                or manifest["contract"] != "atlas-public-commons-candidate-corpus/v1"
                or manifest["profile_sha256"] != profile_sha256 or manifest["catalog_size"] != 1671
                or manifest["guarantees"]["candidate_list_selected"] is not False):
            raise ValueError("Identidad del corpus Commons divergente")
        self.seal = canonical_sha256
        self.witness_exclusion_sha256 = manifest["excluded_witness_sha256"]
        self.assets = {}
        content_hashes, pixel_hashes = set(), set()
        for row in manifest["assets"]:
            image_id, checksum = row["image_id"], row["sha256"]
            license_match = LICENSE.fullmatch(row["license"])
            heading = row["orientation_degrees"]
            license_name, version = row["license"].removeprefix("cc-").rsplit("-", 1)
            if (row["source"] != "commons" or not re.fullmatch(r"[1-9][0-9]*", image_id)
                    or image_id in self.assets or type(row["revision_id"]) is not int or row["revision_id"] <= 0
                    or row["sequence_id"] is not None
                    or not isfinite(row["latitude"]) or not -90 <= row["latitude"] <= 90
                    or not isfinite(row["longitude"]) or not -180 <= row["longitude"] <= 180
                    or not (heading is None or 0 <= heading < 360)
                    or row["position_source"] != "Commons Location camera template"
                    or row["orientation_source"] != (None if heading is None else "Commons heading")
                    or not HEX64.fullmatch(checksum) or checksum in content_hashes
                    or row["path"] != f"jpg/{checksum}.jpg" or not 0 < row["size_bytes"] <= MAX_BYTES
                    or not row["attribution"].strip() or not row["name"].strip() or not license_match
                    or row["license_url"].removesuffix("/") != f"https://creativecommons.org/licenses/{license_name}/{version}"
                    or not https_url(row["page_url"], {"commons.wikimedia.org"}, "/wiki/File:")
                    or not https_url(row["original_url"], {"upload.wikimedia.org"}, "/wikipedia/commons/")
                    or not https_url(row["asset_url"], {"upload.wikimedia.org", "thumb.wikimedia.org"},
                                     "/wikipedia/commons/")):
                raise ValueError(f"Procedencia Commons inválida: {image_id}")
            metadata = {**row, "author": row["attribution"], "original": row["page_url"],
                        "corpus_sha256": self.seal}
            quality = image_quality(self.content(metadata).read_bytes())
            if (any(quality[key] != row[key] for key in quality)
                    or quality["pixel_sha256"] in pixel_hashes):
                raise ValueError(f"Calidad o contenido Commons divergente: {image_id}")
            self.assets[image_id] = metadata
            content_hashes.add(checksum)
            pixel_hashes.add(quality["pixel_sha256"])
        if not self.assets:
            raise ValueError("Corpus Commons vacío")

    def content(self, metadata):
        path = self.root / metadata["path"]
        if (path != path.resolve(strict=True) or not path.is_file()
                or path.stat().st_size != metadata["size_bytes"]
                or sha256(path.read_bytes()).hexdigest() != metadata["sha256"]):
            raise ValueError(f"Blob Commons divergente: {metadata['image_id']}")
        return path

    def inventory(self, variant):
        return dict(self.assets) if variant == VARIANT else {}

    def acquire(self, image_id, variant, *, reference):
        row = self.assets.get(image_id) if variant == VARIANT else None
        return (self.content(row), {"metadata": row}) if row is not None else None

    def release(self, reference):
        """Los blobs sellados tienen vida útil independiente de cada ronda."""

    def port(self, cells, *, exclusions):
        if exclusions is None:
            raise ValueError("El corpus Commons requiere exclusión fotográfica")
        return InteractiveMapillary(None, self, {}, cells, exclusions=exclusions)

    def verify_witness_exclusion(self, exclusions):
        if exclusions.seal != self.witness_exclusion_sha256:
            raise ValueError("Sello divergente de la exclusión del testigo")
        if any(excludes_photo(exclusions, row, image_id=row["image_id"], hashes=(row["sha256"],),
                              content=self.content(row).read_bytes()) for row in self.assets.values()):
            raise ValueError("El corpus contiene una imagen excluida del testigo")
