#!/usr/bin/env python3
"""Instala el cierre de dependencias del recuperador textual CT2L con material local."""

import argparse
from base64 import urlsafe_b64decode, urlsafe_b64encode
import csv
import hashlib
from importlib.metadata import distributions
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from packaging.utils import canonicalize_name


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit_model_python_dependencies import closure, wheel_identities


LOCK = ROOT / "config/ct2l-aarch64-wheel-candidate.lock.txt"
CLIP_WHEEL = "clip-1.0-py3-none-any.whl"
CLIP_SHA = "0bff1fbe8a932e6d6eba3a310b882c7c3a2be8a28c78b41dd7f8134ab9e1a82c"
ROOT_PACKAGES = ("torch", "torchvision", "clip", "numpy", "pillow")
SITE = Path("lib/python3.12/site-packages")
CLEAN_ENV = {"PATH": "/usr/bin:/bin", "CUDA_VISIBLE_DEVICES": "", "PIP_CONFIG_FILE": "/dev/null"}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def package_index(site):
    packages = list(distributions(path=[str(site)]))
    result = {canonicalize_name(dist.metadata["Name"]): dist for dist in packages}
    if len(result) != len(packages):
        raise ValueError(f"Distribuciones duplicadas en {site}")
    return result


def record_rows(dist, site, *, hash_file=sha):
    for relative, checksum, size in csv.reader(dist.read_text("RECORD").splitlines()):
        path = site / relative
        if not path.resolve().is_relative_to(site):
            if not relative.startswith("../../../bin/") and not relative.startswith("../../../share/"):
                raise ValueError(f"Ruta exterior inesperada en RECORD: {relative}")
            continue
        if not checksum and (relative.endswith(".pyc") or relative.endswith(".dist-info/RECORD")):
            continue
        if ".." in Path(relative).parts or path.is_symlink() or not checksum.startswith("sha256="):
            raise ValueError(f"Entrada de RECORD sin integridad verificable: {relative}")
        if path.stat().st_size != int(size) or hash_file(path) != urlsafe_b64decode(checksum[7:] + "=").hex():
            raise ValueError(f"Contenido divergente de RECORD: {relative}")
        yield relative, checksum, size


def restore_distribution(dist, source, target):
    rows = list(record_rows(dist, source))
    record = next(path for path in dist.files if path.as_posix().endswith(".dist-info/RECORD"))
    installer = record.with_name("INSTALLER").as_posix()
    for relative, _, _ in rows:
        destination = target / relative
        if destination.exists():
            raise ValueError(f"Solapamiento entre distribuciones: {relative}")
        destination.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(source / relative, destination)
    installer_bytes = b"ct2l-offline-restore\n"
    (target / installer).write_bytes(installer_bytes)
    installer_hash = urlsafe_b64encode(hashlib.sha256(installer_bytes).digest()).decode().rstrip("=")
    with (target / record).open("x", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerows(row for row in rows if row[0] != installer)
        writer.writerow((installer, f"sha256={installer_hash}", len(installer_bytes)))
        writer.writerow((record, "", ""))


def install(source, wheels, clip_wheel, prior_audit, target):
    source_site = source / SITE
    installed = package_index(source_site)
    packages, edges, gaps = closure(installed, ROOT_PACKAGES)
    if gaps:
        raise ValueError(f"Dependencias sin resolver: {gaps}")
    if (platform.machine() != "aarch64" or platform.python_version() != "3.12.3"
            or clip_wheel.name != CLIP_WHEEL or sha(clip_wheel) != CLIP_SHA):
        raise ValueError("ABI AArch64, Python 3.12.3 o rueda CLIP divergente")
    known = wheel_identities(LOCK)
    known[("clip", "1.0")] = {"filename": CLIP_WHEEL, "sha256": CLIP_SHA}
    published = json.loads(prior_audit.read_bytes())["ct2l"]["installed_metadata"]
    inventory, wheel_requirements = {}, []
    for name in sorted(packages):
        dist = installed[name]
        artifact = known[(name, dist.version)]
        wheel = clip_wheel if name == "clip" else wheels / artifact["filename"]
        metadata = {field.lower() + "_sha256": hashlib.sha256(dist.read_text(field).encode()).hexdigest()
                    for field in ("METADATA", "RECORD")}
        if wheel.is_file():
            if sha(wheel) != artifact["sha256"]:
                raise ValueError(f"SHA-256 divergente de la rueda {wheel.name}")
            wheel_requirements.append(f"{name} @ {wheel.as_uri()} --hash=sha256:{artifact['sha256']}")
            origin = "local_wheel_sha256"
        else:
            previous = published[name]
            if dist.version != previous["version"] or any(previous[k] != v for k, v in metadata.items()):
                raise ValueError(f"Distribución de origen divergente de la auditoría anterior: {name}")
            origin = "audited_installation_record"
        inventory[name] = {"version": dist.version, "origin": origin, "lock_wheel": artifact,
                           "source_installation": metadata}

    target.mkdir(mode=0o700)
    python = target / "venv/bin/python"
    target_site = target / "venv" / SITE
    subprocess.run(["/usr/bin/python3", "-IBm", "venv", str(target / "venv")], env=CLEAN_ENV, check=True)
    wheel_lock = target / "verified-local-wheels.lock"
    wheel_lock.write_text("\n".join(wheel_requirements) + "\n")
    subprocess.run([str(python), "-IBm", "pip", "--isolated", "--disable-pip-version-check", "install",
                    "--no-index", "--no-deps", "--no-compile", "--require-hashes", "-r", str(wheel_lock)],
                   env=CLEAN_ENV, check=True)
    for name, binding in inventory.items():
        if binding["origin"] == "audited_installation_record":
            restore_distribution(installed[name], source_site, target_site)
    restored = package_index(target_site)
    if set(restored) != packages | {"pip"}:
        raise ValueError("El entorno contiene distribuciones ajenas al cierre de dependencias")
    for name, dist in restored.items():
        binding = inventory.setdefault(name, {"version": dist.version, "origin": "system_ensurepip"})
        if binding["version"] != dist.version:
            raise ValueError(f"Versión instalada divergente: {name}")
        binding["verified_payload_files"] = sum(1 for _ in record_rows(dist, target_site))
        binding["installed_record_sha256"] = hashlib.sha256(dist.read_text("RECORD").encode()).hexdigest()
    check = subprocess.run([str(python), "-IBm", "pip", "--isolated", "--disable-pip-version-check", "check"],
                           env=CLEAN_ENV, check=True, capture_output=True, text=True)
    report = {"contract": "ct2l-text-python-offline/v1", "python": platform.python_version(),
              "python_binary_sha256": sha(python), "architecture": platform.machine(), "pip_check": check.stdout.strip(),
              "lock_sha256": sha(LOCK), "prior_dependency_audit_sha256": sha(prior_audit), "roots": ROOT_PACKAGES,
              "dependencies": edges, "distributions": inventory, "unused_from_candidate_lock": sorted(
                  {name for name, _ in known} - packages), "downloads": 0}
    (target / "installation.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(f"{python}: {len(packages)} paquetes CT2L, {check.stdout.strip()}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("source", "wheels", "clip-wheel", "prior-audit", "target"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    args = parser.parse_args()
    install(args.source.resolve(), args.wheels.resolve(), args.clip_wheel.resolve(),
            args.prior_audit.resolve(), args.target.resolve())
