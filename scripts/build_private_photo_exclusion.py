#!/usr/bin/env python3
"""Prepara el borrador de exclusión a partir de un inventario revisado en custodia."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.dialogue_text_blocks import digest
from src.tfg_phase0.private_photo_exclusion import CONTRACT, PhotoExclusion, photo_fingerprints


def build_draft(inventory: Path, output: Path) -> dict:
    root = inventory.parent.resolve(strict=True)
    owner = root.stat()
    if owner.st_uid != os.geteuid() or owner.st_mode & 0o077:
        raise ValueError("Ejecutar desde la cuenta de custodia con un directorio privado propio")
    if (inventory.is_symlink() or not inventory.is_file() or output.parent.resolve() != root
            or output.is_symlink() or output.exists()):
        raise ValueError("Se requieren un inventario y una ruta nueva de salida en custodia")
    document = json.loads(inventory.read_bytes())
    fields = {"photos", "asset_ids", "sequence_ids", "source_urls"}
    if (not isinstance(document, dict) or set(document) != fields
            or any(not isinstance(document[key], list) for key in fields) or not document["photos"]):
        raise ValueError("Se requiere un inventario no vacío con los cuatro campos documentados")

    projection = {"contract": CONTRACT}
    for key in ("asset_ids", "sequence_ids"):
        rows = document[key]
        if any(not isinstance(row, list) or len(row) != 2
               or any(not isinstance(value, str) for value in row) for row in rows):
            raise ValueError(f"Los pares de {key} deben contener dos cadenas")
        projection[key] = sorted({tuple(row) for row in rows})
    urls = document["source_urls"]
    if any(not isinstance(url, str) for url in urls):
        raise ValueError("Las URLs de origen deben ser cadenas")
    for url in urls:
        match = urlsplit(url)
        if match.scheme != "https" or not match.hostname or match.username or match.password or match.fragment:
            raise ValueError("URL de origen incompatible con la proyección")
    projection["source_urls"] = sorted(set(urls))

    hashes, fingerprints = set(), set()
    without_fingerprints = 0
    files = set()
    for name in document["photos"]:
        if not isinstance(name, str) or not name or Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("Las fotografías deben declararse con rutas relativas en custodia")
        path = root / name
        if path.resolve(strict=True) != path or not path.is_file():
            raise ValueError("Una fotografía del inventario no es un archivo regular en custodia")
        if path in files:
            continue
        files.add(path)
        content = path.read_bytes()
        hashes.add(sha256(content).hexdigest())
        values = photo_fingerprints(content)
        fingerprints.update(values)
        without_fingerprints += not values
    projection.update(sha256=sorted(hashes), fingerprints=sorted(fingerprints))

    canonical_sha = digest(projection)
    content = canonical_bytes(projection) + b"\n"
    with TemporaryDirectory(dir=root) as staging:
        candidate = Path(staging) / "exclusion.json"
        with os.fdopen(os.open(candidate, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        PhotoExclusion.load(candidate, canonical_sha)
        os.link(candidate, output, follow_symlinks=False)
    return {
        "status": "draft",
        "canonical_sha256": canonical_sha,
        "file_sha256": sha256(content).hexdigest(),
        "counts": {key: len(values) for key, values in projection.items() if key != "contract"},
        "files_without_perceptual_fingerprints": without_fingerprints,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path, help="Inventario de fotografías revisado por el custodio")
    parser.add_argument("output", type=Path, help="Ruta nueva del borrador en el mismo directorio privado")
    args = parser.parse_args()
    try:
        print(json.dumps(build_draft(args.inventory, args.output), ensure_ascii=False))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Generación vetada en custodia ({type(error).__name__}). Revise el inventario y la salida.\n")


if __name__ == "__main__":
    main()
