#!/usr/bin/env python3
"""Proyecta los entornos Python sellados como entradas exactas de solo lectura."""

import argparse
from base64 import urlsafe_b64encode
import csv
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import stat
import sys

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes, finalize_json_atomic


ADMIN_SCOPE = PROJECT / "config/pgx_custody_administrative_scope.json"
LIMIT = 4096
PROJECTED = {"qwen-text/dq-question": ("transformers", "sympy", "pygments"), "ct2l-text": ()}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").digest()


def record_inventory(rows):
    records = {Path(row["source"]): row for row in rows if Path(row["source"]).name == "RECORD"}
    sites = {path.parent.parent for path in records}
    require(len(sites) == 1, "RECORD dispersos entre entornos")
    site = sites.pop()
    require(site.parts[-3:] == ("lib", "python3.12", "site-packages"), "Entorno Python no previsto")
    prefix = site.parents[2]
    indexed = {}
    for path, row in sorted(records.items()):
        raw = path.read_bytes()
        require(path.resolve(strict=True) == path == Path(row["resolved_source"])
                and sha256(raw).hexdigest() == row["sha256"], f"RECORD divergente: {path}")
        for relative, expected, size in csv.reader(raw.decode().splitlines()):
            target = Path(os.path.normpath(site / relative))
            require(relative and not Path(relative).is_absolute() and target.is_relative_to(prefix)
                    and (target.is_relative_to(site)
                         or target.relative_to(prefix).parts[0] in {"bin", "share"}),
                    f"Ruta inesperada en RECORD: {relative}")
            entry = (expected, size)
            require(target not in indexed or indexed[target] == entry, f"RECORD duplicado: {target}")
            indexed[target] = entry

    hashes = {}
    for path, (expected, size) in sorted(indexed.items()):
        require(path.resolve(strict=True) == path and path.is_file(), f"Archivo registrado ausente: {path}")
        found = checksum(path)
        if expected:
            encoded = urlsafe_b64encode(found).decode().rstrip("=")
            require(expected == f"sha256={encoded}" and int(size) == path.stat().st_size,
                    f"Contenido divergente de RECORD: {path}")
        else:
            require(path in records or path.suffix == ".pyc", f"Archivo sin huella esperada: {path}")
        hashes[path] = found.hex()
    return site, hashes


def binding(source, target, kind):
    return {"source": str(source), "target": str(target), "type": kind}


def bindings_for_site(site, allowed, projections):
    def visit(directory):
        found, bindings = set(), []
        for entry in sorted(directory.iterdir()):
            if entry.is_dir() and not entry.is_symlink():
                children, closed = visit(entry)
                found.update(children)
                bindings.extend(closed)
            else:
                found.add(entry)
                if entry in allowed:
                    bindings.append(binding(entry, entry, "file"))
        if directory in projections:
            return found, [binding(projections[directory], directory, "tree")]
        if found and found <= allowed and not any(root.is_relative_to(directory) for root in projections):
            return found, [binding(directory, directory, "tree")]
        return found, bindings

    contents, result = visit(site)
    require(not {path for path in allowed if path.is_relative_to(site)} - contents,
            "La vista omite archivos del entorno sellado")
    return result


def project_tree(source, destination, hashes):
    for path, expected in hashes.items():
        if path.is_relative_to(source):
            target = destination / path.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            raw = path.read_bytes()
            require(sha256(raw).hexdigest() == expected, f"Cambió el archivo proyectado: {path}")
            with target.open("xb") as stream:
                os.fchmod(stream.fileno(), stat.S_IMODE(path.stat().st_mode) & 0o755)
                stream.write(raw)


def prepare(rows, name, destination):
    site, hashes = record_inventory(rows)
    projections = {site / directory: destination / directory for directory in PROJECTED[name]}
    for source, target in projections.items():
        project_tree(source, target, hashes)
    bindings = bindings_for_site(site, hashes.keys(), projections)
    bindings.extend(binding(path, path, "file") for path in hashes if not path.is_relative_to(site))
    for row in rows:
        if Path(row["source"]).name == "RECORD":
            continue
        physical, logical = Path(row["resolved_source"]), Path(row["destination"])
        require(logical.resolve(strict=True) == physical and physical.resolve(strict=True) == physical
                and logical not in hashes and checksum(physical).hex() == row["sha256"],
                f"Intérprete o configuración divergente: {logical}")
        bindings.append(binding(physical, logical, "file"))
        hashes[logical] = row["sha256"]
    require(len(bindings) < LIMIT, f"{name} agota el presupuesto de montaje")
    covered = set()
    for item in bindings:
        source, target = Path(item["source"]), Path(item["target"])
        if item["type"] == "file":
            require(covered.isdisjoint((target,)), f"Destino repetido: {target}")
            covered.add(target)
            continue
        visible = {target / path.relative_to(source) for path in source.rglob("*")
                   if not path.is_dir() or path.is_symlink()}
        require(visible <= hashes.keys() and covered.isdisjoint(visible), f"Árbol con archivos ajenos: {target}")
        covered.update(visible)
    require(covered == hashes.keys(), f"Cierre de rutas divergente: {name}")
    closure = {str(path): value for path, value in hashes.items()}
    return {"bindings": bindings, "files": len(closure), "closure_sha256": sha256(canonical_bytes(closure)).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--administrative-sha256", required=True)
    parser.add_argument("--destination", required=True, type=Path)
    args = parser.parse_args()
    raw = ADMIN_SCOPE.read_bytes()
    require(sha256(raw).hexdigest() == args.administrative_sha256, "Manifiesto administrativo divergente")
    scope = json.loads(raw)
    inventory = PROJECT / scope["inventory"]
    raw = inventory.read_bytes()
    require(sha256(raw).hexdigest() == scope["code_sha256"][scope["inventory"]], "Inventario divergente")
    indices = json.loads(raw)["installed_runtime_file_indices"]
    destination = args.destination.absolute()
    require(destination.resolve() == destination and destination.is_relative_to(PROJECT / ".runtime"),
            "La entrega debe residir en el árbol privado del proyecto")
    destination.mkdir(mode=0o700)
    result = {name: prepare(indices[name], name, destination / name.replace("/", "-")) for name in PROJECTED}
    finalize_json_atomic(output_path=destination / "bindings.json", document={
        "administrative_sha256": args.administrative_sha256, "bootstrap_binding_limit": LIMIT,
        "runtime_profiles": result,
    })
    print(json.dumps({name: {"bindings": len(value["bindings"]), "files": value["files"],
                             "closure_sha256": value["closure_sha256"]} for name, value in result.items()},
                     sort_keys=True))


if __name__ == "__main__":
    main()
