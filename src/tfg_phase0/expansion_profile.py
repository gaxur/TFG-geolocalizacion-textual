"""Identidad y comprobación de los recursos del catálogo conjunto de Madrid."""

from hashlib import file_digest
import json
from pathlib import Path

from .crosstext2loc_runtime import EXPECTED_CHECKPOINT_SHA256


GALLERY = "madrid-centro-retiro-50m"
REGIONS = {"centro": 1120, "retiro": 551}
SIZE = sum(REGIONS.values())


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


class ExpansionProfile:
    def __init__(self, root: Path, path: Path, seal: str):
        self.path = path.resolve(strict=True)
        if not self.path.is_relative_to(root) or checksum(self.path) != seal:
            raise ValueError("El sello del perfil ampliado no coincide")
        self.seal = seal
        document = read(self.path)
        self.area = document["session_search_area"]
        identity = self.area["catalog_identity"]
        pipeline = document["pipeline"]
        if (document["contract_version"] != "madrid-expansion-reversible-profile/v1"
                or document["port"] != 8080 or document["active_profile"] != "D004"
                or identity["gallery_id"] != GALLERY or identity["candidate_count"] != SIZE
                or set(pipeline["regions"]) != REGIONS.keys()
                or (pipeline["reserve_size"], pipeline["dialogue_size"], pipeline["output_size"]) != (50, 10, 10)):
            raise ValueError("Configuración ampliada incompatible")

        def resolve(relative):
            target = (root / relative).resolve(strict=True)
            if not target.is_relative_to(root) or not target.is_file():
                raise ValueError(f"Recurso del perfil fuera del proyecto: {relative}")
            return target

        def checked(path, expected):
            if checksum(path) != expected:
                raise ValueError(f"Recurso del perfil divergente: {path.name}")
            return path

        self.maps = {name: checked(resolve(item["path"]), item["sha256"])
                     for name, item in document["files"].items()}
        self.catalog = checked(resolve(pipeline["catalog"]["path"]), identity["catalog_manifest_sha256"])
        if pipeline["catalog"]["sha256"] != identity["catalog_manifest_sha256"]:
            raise ValueError("El manifiesto lógico tiene dos identidades")
        logical = read(self.catalog)
        if ((logical["spacing_m"], logical["projected_crs"], logical["reserve"], logical["k_dialogue"],
             logical["k_output"], logical["candidate_count"]) != (50, "EPSG:25830", 50, 10, 10, SIZE)
                or {item["region"]: item["cells"] for item in logical["regions"]} != REGIONS):
            raise ValueError("Universo lógico de búsqueda incompatible")
        self.ids = tuple(logical["candidate_order"])
        geojson = read(self.maps["cells-centro-retiro-50m.geojson"])["features"]
        self.cells = {row["properties"]["candidate_id"]: row["geometry"] for row in geojson}
        if len(self.ids) != SIZE or len(geojson) != SIZE or set(self.ids) != self.cells.keys():
            raise ValueError("Las geometrías no corresponden a los candidatos sellados")
        self.manifests = {}
        for item in logical["regions"]:
            region = item["region"]
            parts = {name: resolve(value) for name, value in pipeline["regions"][region].items()}
            binding = identity["parts"][region]
            for name in ("f1", "f3", "visual", "embedding"):
                checked(parts[name], binding[f"{name}_sha256"])
            f2, f3 = read(parts["f2"]), read(parts["f3"])
            embedding = read(parts["embedding"])
            if (parts["f1"] != self.catalog.parent / item["manifest"]
                    or parts["config"] != self.catalog.parent / item["config"]
                    or parts["f4_selection"] != self.catalog.parent / f"{region}-f4-full-selection.json"
                    or f2["osm_snapshot_id"] != binding["f2_snapshot_id"]
                    or f3["f2_provenance_sha256"] != checksum(parts["f2"])
                    or f3["f1_manifest_sha256"] != binding["f1_sha256"]
                    or f3["metric_crs"] != "EPSG:25830" or not f3["index_verified"]
                    or embedding["checkpoint"]["sha256"] != EXPECTED_CHECKPOINT_SHA256):
                raise ValueError(f"Linaje cartográfico divergente en {region}")
            self.manifests[region] = parts
        self.area = {**self.area, "crs": "EPSG:4326", "profile_sha256": seal}
