#!/usr/bin/env python3
"""Valida la caché Triton ejecutable y delega al worker visual congelado."""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import importlib
import importlib.metadata
import json
import os
import runpy
import shutil
import stat
import sys
import tempfile
from pathlib import Path

EXPECTED_XGRAMMAR = {
    "version": "0.2.1",
    "tvm_ffi": "0.1.9",
    "bindings": "d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231",
    "hf": "f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17",
}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mount_for(path: Path) -> dict[str, object]:
    target, best = path.resolve(strict=False), None
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        before, after = line.split(" - ", 1)
        fields, tail = before.split(), after.split()
        mount_point = Path(fields[4].replace("\\040", " "))
        try:
            target.relative_to(mount_point)
        except ValueError:
            continue
        if best is None or len(mount_point.parts) > len(Path(best["mount_point"]).parts):
            best = {"mount_point": str(mount_point), "mount_options": fields[5].split(","),
                    "filesystem": tail[0], "super_options": tail[2].split(",")}
    if best is None:
        raise SystemExit(f"mount ausente para {path}")
    return best


def durable_probe(path: Path) -> dict[str, object]:
    path.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=".dq66-probe-", dir=path)
    payload = b"dq-dev66-write-read-fsync-v1"
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        probe = Path(name)
        if probe.read_bytes() != payload:
            raise SystemExit("readback de caché incompatible")
        mode = stat.S_IMODE(probe.stat().st_mode)
    finally:
        Path(name).unlink(missing_ok=True)
    return {"bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest(), "mode": oct(mode),
            "fsync": True, "readback": True, "deleted": not Path(name).exists()}


def shared_object_probe(cache: Path) -> dict[str, object]:
    source = Path("/lib/aarch64-linux-gnu/libdl.so.2")
    if not source.is_file():
        source = Path("/lib/aarch64-linux-gnu/libc.so.6")
    if not source.is_file():
        raise SystemExit("biblioteca compartida de probe ausente")
    target = cache / "dq66-exec-probe.so"
    shutil.copyfile(source, target)
    os.chmod(target, 0o700)
    try:
        ctypes.CDLL(str(target))
        return {"source": str(source), "source_sha256": sha(source), "copied_sha256": sha(target),
                "loaded_with_ctypes": True, "mode": oct(stat.S_IMODE(target.stat().st_mode))}
    finally:
        target.unlink(missing_ok=True)


def publish_permissions(output: Path) -> None:
    if not output.is_dir():
        return
    for path in output.glob("*.json"):
        if path.is_file() and not path.is_symlink():
            path.chmod(0o644)


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--mode", choices=("validate", "execute"), required=True)
    parser.add_argument("--cache-policy", type=Path, required=True)
    parser.add_argument("--runtime-output-parent", type=Path, required=True)
    args, remaining = parser.parse_known_args()
    policy = json.loads(args.cache_policy.read_text())
    expected_env = policy["environment"]
    if {key: os.environ.get(key) for key in expected_env} != expected_env:
        raise SystemExit("entorno de caché DQ-DEV.6.6 divergente")
    cache_root = Path(policy["triton_mount"]["path"])
    cache = Path(expected_env["TRITON_CACHE_DIR"])
    if cache.parent != cache_root or cache_root == Path("/tmp") or str(cache).startswith("/tmp/"):
        raise SystemExit("caché Triton no está aislada")
    triton_mount = mount_for(cache_root)
    tmp_mount = mount_for(Path("/tmp"))
    triton_options = set(triton_mount["mount_options"]) | set(triton_mount["super_options"])
    tmp_options = set(tmp_mount["mount_options"]) | set(tmp_mount["super_options"])
    if triton_mount["mount_point"] != str(cache_root) or triton_mount["filesystem"] != "tmpfs" or not {"rw", "nosuid", "nodev"} <= triton_options or "noexec" in triton_options:
        raise SystemExit("caché Triton no es tmpfs RW ejecutable aislada")
    if tmp_mount["mount_point"] != "/tmp" or tmp_mount["filesystem"] != "tmpfs" or "rw" not in tmp_options or "noexec" not in tmp_options:
        raise SystemExit("/tmp no conserva tmpfs noexec")
    if not args.runtime_output_parent.is_dir() or args.runtime_output_parent.is_symlink():
        raise SystemExit("parent de output ausente o inseguro")
    probes = {"triton_write": durable_probe(cache), "shared_object": shared_object_probe(cache),
              "output": durable_probe(args.runtime_output_parent)}
    for key in ("HOME", "HF_HOME", "TORCHINDUCTOR_CACHE_DIR"):
        probes[key] = durable_probe(Path(expected_env[key]))
    versions = {}
    for module in ("torch", "transformers", "PIL", "jsonschema", "xgrammar", "tvm_ffi"):
        loaded = importlib.import_module(module)
        distribution = "apache-tvm-ffi" if module == "tvm_ffi" else module
        try:
            versions[module] = importlib.metadata.version(distribution)
        except importlib.metadata.PackageNotFoundError:
            versions[module] = getattr(loaded, "__version__", "available")
    xgrammar = importlib.import_module("xgrammar")
    xroot = Path(xgrammar.__file__).parent
    actual_xgrammar = {"version": versions["xgrammar"], "tvm_ffi": versions["tvm_ffi"],
                       "bindings": sha(xroot / "libxgrammar_bindings.so"), "hf": sha(xroot / "contrib/hf.py")}
    if actual_xgrammar != EXPECTED_XGRAMMAR:
        raise SystemExit("identidad XGrammar/tvm-ffi incompatible")
    for module in ("research.dialoguevpr_qwen3_vl_visual_questions_v1",
                   "research.visual_question_telemetry_v1", "src.tfg_phase0.xgrammar_guidance"):
        importlib.import_module(module)
    free_bytes = shutil.disk_usage(cache_root).free
    if free_bytes < 128 * 1024 * 1024:
        raise SystemExit("espacio de caché Triton insuficiente")
    print(json.dumps({"status": "DQ_DEV66_CONTAINER_PREFLIGHT_PASS", "python_executable": sys.executable,
                      "dependencies": versions, "mounts": {"triton": triton_mount, "tmp": tmp_mount},
                      "triton_cache_dir": str(cache), "triton_free_bytes": free_bytes, "probes": probes,
                      "cuda_initialized": False, "model_loaded": False, "physical_inferences": 0}, sort_keys=True), flush=True)
    worker = Path("/workspace/integrated/scripts/qwen3_vl_visual_question_worker_v1.py")
    if not worker.is_file():
        raise SystemExit("worker visual ausente dentro del contenedor")
    sys.argv = [str(worker), *remaining]
    if args.mode == "validate":
        sys.argv.append("--validate-only")
    try:
        runpy.run_path(str(worker), run_name="__main__")
    finally:
        publish_permissions(args.runtime_output_parent / "worker")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
