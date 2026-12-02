#!/usr/bin/env python3
"""Prueba permisos de lectura por rol con Landlock en procesos descartables."""

import argparse
import ctypes
import errno
import json
import os
from pathlib import Path
import platform
import subprocess
import sys


READ_FILE = 1 << 2
READ_DIR = 1 << 3


class Ruleset(ctypes.Structure):
    _fields_ = [("handled_access_fs", ctypes.c_uint64)]


class PathBeneath(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("allowed_access", ctypes.c_uint64), ("parent_fd", ctypes.c_int32)]


def restrict(allowed_dir):
    if platform.machine() not in ("aarch64", "x86_64"):
        raise ValueError("Arquitectura de Landlock sin constantes verificadas")
    libc = ctypes.CDLL(None, use_errno=True)

    def call(function, *args):
        result = function(*args)
        if result < 0:
            failure = ctypes.get_errno()
            raise OSError(failure, os.strerror(failure))
        return result

    abi = call(libc.syscall, 444, 0, 0, 1)
    rules = Ruleset(READ_FILE | READ_DIR)
    descriptor = call(libc.syscall, 444, ctypes.byref(rules), ctypes.sizeof(rules), 0)
    try:
        anchor = os.open(allowed_dir, os.O_DIRECTORY | os.O_PATH | os.O_NOFOLLOW)
        try:
            path = PathBeneath(READ_FILE | READ_DIR, anchor)
            call(libc.syscall, 445, descriptor, 1, ctypes.byref(path), 0)
        finally:
            os.close(anchor)
        call(libc.prctl, 38, 1, 0, 0, 0)
        call(libc.syscall, 446, descriptor, 0)
    finally:
        os.close(descriptor)
    return abi


def trial():
    request = json.load(sys.stdin)
    abi = restrict(request["root"])
    for name in request["allows"]:
        with open(name, "rb") as stream:
            if not stream.read(1):
                raise ValueError("Sonda positiva vacía")
    for name in request["denies"]:
        try:
            with open(name, "rb"):
                raise ValueError("La sonda accedió a un archivo de otro rol")
        except OSError as error:
            if error.errno != errno.EACCES:
                raise
    print(json.dumps({"abi": abi, "allowed": len(request["allows"]), "denied_eacces": len(request["denies"])}))


def read(path):
    return json.loads(path.read_bytes())


def audit(root, destination):
    cases = read(root / "preparation.json")["cases"]
    by_role = {
        "pipeline": [root / "pipeline/input" / f'{case["query_id"]}.json' for case in cases],
        "observer": [root / "observer/views" / f'{case["query_id"]}.jpg' for case in cases],
        "evaluator": [root / "evaluator/references" / f'{case["query_id"]}.json' for case in cases],
        "custody": [root / "custody/provenance" / f'{case["query_id"]}.json' for case in cases],
    }
    by_role["pipeline"].extend(root / "pipeline/photos/blobs" / path.name for path in
                               sorted((root / "pipeline/photos/blobs").iterdir())[:2])
    by_role["pipeline"].extend(root / "pipeline" / f'{case["query_id"]}-qwen-e0.scope.json' for case in cases)
    sources = [Path(row["reference_original"]["path"]) for row in map(read, by_role["custody"])]
    results = {}
    for role, files in by_role.items():
        denied = [path for group, items in by_role.items() if group != role for path in items]
        if role != "custody":
            denied.extend(sources)
        # Comprobar el caso negativo sobre archivos existentes que el parent puede leer.
        for path in denied:
            if not path.is_file() or not os.access(path, os.R_OK):
                raise ValueError("La sonda negativa requiere un archivo real y legible fuera del sandbox")
        context = {"root": str(root / role), "allows": list(map(str, files)), "denies": list(map(str, denied))}
        result = subprocess.run([sys.executable, "-IB", str(Path(__file__)), "--trial"], input=json.dumps(context),
                                capture_output=True, text=True, timeout=15, check=True)
        results[role] = json.loads(result.stdout)
    with destination.open("x", encoding="utf-8") as file:
        json.dump({"contract": "development-role-landlock-proof/v1", "role_results": results,
                   "actual_model_worker_sandbox_verified": False, "scientific_isolation_certified": False,
                   "files_only_no_services_started": True}, file, ensure_ascii=False, indent=2)
        file.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trial", action="store_true")
    parser.add_argument("--root", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.trial:
        trial()
    else:
        audit(args.root.resolve(strict=True), args.output)
