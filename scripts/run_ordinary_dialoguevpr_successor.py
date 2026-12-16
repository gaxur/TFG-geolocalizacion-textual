#!/usr/bin/env python3
"""Abre el alcance sucesor con su bootstrap sellado y autorización propia."""

import argparse
from hashlib import file_digest
import importlib.util
import os
from pathlib import Path
import stat
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import scripts
from scripts.run_ordinary_dialoguevpr import approval, bound, load_scope, run
from src.tfg_phase0.dialogue_text_blocks import digest
from src.tfg_phase0.pgx_supervisor_dispatch import decode, must
from src.tfg_phase0.pgx_trajectory_scope import validate_budget


def directory_files(path):
    root = Path(path)
    must(root.is_dir() and root.resolve(strict=True) == root, "Directorio auxiliar divergente")
    files = []
    for item in (root, *root.rglob("*")):
        info = item.lstat()
        must(info.st_uid == os.geteuid() and not info.st_mode & 0o022
             and (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)),
             "Archivo auxiliar no confiable")
        if stat.S_ISREG(info.st_mode):
            files.append(str(item))
    return sorted(files)


def read(asset):
    return decode(bound(asset).read_bytes())


def verify(path, fingerprint):
    scope = load_scope(path, fingerprint)
    previous_scope = scope["successor"]["previous_scope"]
    previous = load_scope(bound(previous_scope), previous_scope["sha256"])
    must(scope["authorization"] is None and scope["launch_authority"] is False
         and scope["workspace"] != previous["workspace"] and path.parent == Path(scope["workspace"]),
         "El sucesor debe usar su propia custodia")
    for key in ("budget", "round_prompts", "reference_token_budget", "acceptance", "photo_count", "photo_pool"):
        must(scope[key] == previous[key], f"El sucesor cambió {key}")
    for key in ("limits", "operation_types", "stage_order", "session_id"):
        must(scope["coordinator"][key] == previous["coordinator"][key], f"Coordinador divergente: {key}")
    validate_budget(scope["coordinator"])
    historic, current = read(previous["e0_packet"]), read(scope["e0_packet"])
    op = scope["e0_operation"]["operation_id"]
    must(op != previous["e0_operation"]["operation_id"]
         and current["expected"] == {**historic["expected"], "operation_id": op}
         and scope["e0_operation"] == {**previous["e0_operation"], "operation_id": op}
         and current["plan"] == {**historic["plan"], "operation_id": op,
                                 "operation_sha256": digest(current["expected"])},
         "El paquete E0 cambió fuera de su nueva identidad")
    fixed = scope["coordinator"]["fixed_inputs"]
    must(fixed == {**previous["coordinator"]["fixed_inputs"], "native_scope": scope["e0_packet"]["sha256"],
                   "e0_native_plan": digest(current["plan"]), "custody_receipt": scope["local_custody"]["sha256"]},
         "Vínculos de E0 divergentes")
    settings = read(scope["mount_configuration"])
    must(settings["bootstrap_sha256"] == scope["successor"]["bootstrap"]["sha256"]
         and Path(settings["packets"]).parent == path.parent,
         "Bootstrap o paquetes divergentes")
    receipts = scope["successor"]["import_receipts"]
    must(set(receipts) == set(settings["profiles"]), "Falta una sonda del montaje sucesor")
    for profile, asset in receipts.items():
        probe = read(asset)
        facts = decode(probe["stdout"])
        must(probe["profile"] == profile and probe["exit_code"] == 0
             and probe["isolated_mount_released"] is True and probe["model_calls"] == 0
             and facts["cuda_initialized"] is False and facts["no_weights"] is True
             and facts["cache_mode"] == "0700", "Sonda de importación divergente")
    for data in scope["successor"]["auxiliary_directories"].values():
        must(directory_files(data["path"]) == sorted(asset["path"] for asset in data["files"]),
             "Clausura de dependencias Python divergente")
        for asset in data["files"]:
            bound(asset)
    for file, expected_sha256 in current["plan"]["files"].items():
        with Path(file).resolve(strict=True).open("rb") as stream:
            must(file_digest(stream, "sha256").hexdigest() == expected_sha256, f"Activo E0 divergente: {Path(file).name}")
    for asset in scope["ct2l_assets"].values():
        bound(asset)
    return scope


def wire(scope):
    bootstrap = bound(scope["successor"]["bootstrap"])
    name = "scripts.pgx_mount_worker"
    must(name not in sys.modules, "El bootstrap se importó antes de verificar el sucesor")
    spec = importlib.util.spec_from_file_location(name, bootstrap)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    scripts.pgx_mount_worker = module
    site = Path(scope["successor"]["auxiliary_directories"]["operator_geo"]["path"])
    sys.path.append(str(site))
    sys.path.append(scope["operator_site"])
    import shapely
    from src.tfg_phase0.interactive_mapillary import photo_options

    must(Path(shapely.__file__).resolve().is_relative_to(site)
         and callable(photo_options), "Selector fotográfico fuera del entorno sellado")


def verify_photo_inventory(scope):
    from scripts.prepare_ordinary_dialoguevpr import pool_checks

    expected = scope["photo_blobs"], scope["exclusion"], scope["photo_exclusion_sha256"]
    must(pool_checks(scope["photo_pool"]) == expected, "Inventario cerrado de fotos divergente")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=lambda p: Path(p).resolve(strict=True))
    parser.add_argument("sha256")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--authorization", type=lambda p: Path(p).resolve(strict=True))
    args = parser.parse_args()
    os.umask(0o077)
    scope = verify(args.scope, args.sha256)
    if args.check:
        wire(scope)
        print(args.sha256)
        return 0
    permission = approval(args.authorization, scope, args.sha256)
    wire(scope)
    verify_photo_inventory(scope)
    return run(scope, permission)


if __name__ == "__main__":
    raise SystemExit(main())
