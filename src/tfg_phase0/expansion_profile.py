"""Identidad y comprobación de los recursos del catálogo conjunto de Madrid."""

from hashlib import file_digest, sha256
import json
from pathlib import Path

from .crosstext2loc_runtime import EXPECTED_CHECKPOINT_SHA256


GALLERY = "madrid-centro-retiro-50m"
REGIONS = {"centro": 1120, "retiro": 551}
SIZE = sum(REGIONS.values())
MADRID_PROFILE_SHA256 = "e8a4f2cf4cb879883755910bc884b3c4eeadff874921494ea341723aa13602ab"
PARK_AUDIT_SHA256 = "883cf9f7112def6be02c41375e2ee4a06f40ad2c0ecc025066177e0944385404"
OSM_PHASE = Path("data/processed/02_cartografia_osm/madrid-20261014")


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


class ExpansionProfile:
    def madrid_park_exports(self):
        """Carga el suplemento solo para la rama OSM del perfil de octubre."""
        if self.seal != MADRID_PROFILE_SHA256 or checksum(self.path) != self.seal:
            raise ValueError("El suplemento de parques requiere el perfil Madrid verificado")
        base = self.root / OSM_PHASE / "madrid-expansion-final/multipolygons"
        audit = base / "audit.json"
        if audit.resolve(strict=True) != audit or sha256(data := audit.read_bytes()).hexdigest() != PARK_AUDIT_SHA256:
            raise ValueError("Auditoría de parques divergente")
        regions = json.loads(data)
        if regions.keys() != REGIONS.keys() or self.manifests.keys() != regions.keys():
            raise ValueError("Regiones de parques divergentes")
        exports = {}
        for region, entry in regions.items():
            path = base / (region + ".geojsonseq")
            if (path.resolve(strict=True) != path or entry["unparsed_rows"] != []
                    or checksum(path) != entry["sha256"]):
                raise ValueError(f"Polígonos de {region} divergentes")
            exports[region] = path, entry["sha256"]
        return exports

    def __init__(self, root: Path, path: Path, seal: str):
        self.root = root.resolve(strict=True)
        self.path = path.resolve(strict=True)
        if not self.path.is_relative_to(root) or checksum(self.path) != seal:
            raise ValueError("El sello del perfil ampliado no coincide")
        self.seal = seal
        self.seed_directory = (self.root / OSM_PHASE / "madrid-expansion-staging/osm"
                               if seal == MADRID_PROFILE_SHA256 else None)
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
        self.candidate_regions = {row["properties"]["candidate_id"]: row["properties"]["region"] for row in geojson}
        if len(self.ids) != SIZE or len(geojson) != SIZE or set(self.ids) != self.cells.keys():
            raise ValueError("Las geometrías no corresponden a los candidatos sellados")
        self.manifests = {}
        for item in logical["regions"]:
            region = item["region"]
            parts = {name: resolve(value) for name, value in pipeline["regions"][region].items()}
            binding = identity["parts"][region]
            for name in ("f1", "f3", "visual", "embedding"):
                checked(parts[name], binding[f"{name}_sha256"])
            region_candidates = {row["candidate_id"] for row in read(parts["f1"])["candidates"]}
            if (len(region_candidates) != REGIONS[region]
                    or region_candidates != {cid for cid, label in self.candidate_regions.items() if label == region}):
                raise ValueError(f"El mapa conjunto diverge del catálogo regional en {region}")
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
