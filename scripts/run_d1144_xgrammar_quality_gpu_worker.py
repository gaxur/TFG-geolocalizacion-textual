#!/usr/bin/env python3
"""Wrapper D114.4: valida cachés y D114.1 antes de delegar, sin fallback."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import runpy
import sys
import tempfile
from pathlib import Path

EXPECTED = {"xgrammar": "0.2.1", "apache-tvm-ffi": "0.1.9", "bindings": "d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231", "hf": "f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17"}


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
            best = {"mount_point": str(mount_point), "mount_options": fields[5].split(","), "filesystem": tail[0]}
    if best is None:
        raise SystemExit("mount de caché D114.4 ausente")
    return best


def durable_probe(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=".d1144-wrapper-probe-", dir=path)
    payload = b"d1144-wrapper-runtime-write-read-fsync-v1"
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if Path(name).read_bytes() != payload:
            raise SystemExit("readback de caché D114.4 incompatible")
    finally:
        Path(name).unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--cache-preflight", type=Path, required=True)
    parser.add_argument("--cache-preflight-sha256", required=True)
    parser.add_argument("--cache-policy", type=Path, required=True)
    parser.add_argument("--cache-policy-sha256", required=True)
    parser.add_argument("--cache-runtime-check-only", action="store_true")
    args, remaining = parser.parse_known_args()
    if "torch" in sys.modules:
        raise SystemExit("Torch importado antes del wrapper D114.4")
    preflight = json.loads(args.cache_preflight.read_text())
    policy = json.loads(args.cache_policy.read_text())
    if sha(args.cache_policy) != args.cache_policy_sha256 or preflight.get("inputs", {}).get("policy_sha256") != args.cache_policy_sha256:
        raise SystemExit("policy de caché D114.4 incompatible")
    if sha(args.cache_preflight) != args.cache_preflight_sha256 or preflight.get("status") != "PASS" or preflight.get("guards", {}).get("torch_imported") is not False or preflight.get("guards", {}).get("cuda_initialized") is not False:
        raise SystemExit("preflight de caché D114.4 incompatible")
    if any(os.environ.get(key) != value for key, value in preflight["environment"].items()):
        raise SystemExit("entorno de caché cambió tras preflight D114.4")
    cache = Path(os.environ["TRITON_CACHE_DIR"])
    triton_root = Path(policy["triton_mount"]["path"])
    triton_mount = mount_for(triton_root)
    if triton_mount["mount_point"] != str(triton_root) or triton_mount["filesystem"] != "tmpfs" or "rw" not in triton_mount["mount_options"]:
        raise SystemExit("mount Triton D114.4 no es tmpfs RW dedicado")
    if cache.parent != triton_root or not os.access(triton_root, os.W_OK) or Path("/root/.triton").exists():
        raise SystemExit("caché Triton D114.4 no escribible o fallback presente")
    durable_probe(cache)
    for key in ("HOME", "HF_HOME", "TORCHINDUCTOR_CACHE_DIR"):
        durable_probe(Path(os.environ[key]))
    import xgrammar

    root = Path(xgrammar.__file__).parent
    actual = {"xgrammar": importlib.metadata.version("xgrammar"), "apache-tvm-ffi": importlib.metadata.version("apache-tvm-ffi"), "bindings": sha(root / "libxgrammar_bindings.so"), "hf": sha(root / "contrib/hf.py")}
    if actual != EXPECTED:
        raise SystemExit("XGrammar D114.4 incompatible")
    torch_module = sys.modules.get("torch")
    if torch_module is None or torch_module.cuda.is_initialized():
        raise SystemExit("estado Torch/CUDA inesperado tras verificar XGrammar D114.4")
    if args.cache_runtime_check_only:
        print(json.dumps({"status": "PASS", "runtime_cache_probe": True, "torch_absent_during_write_probe": True, "torch_imported_by_xgrammar": True, "cuda_initialized": False, "model_weights_loaded": False, "triton_cache_dir": str(cache)}, sort_keys=True))
        return 0
    worker = Path(__file__).with_name("run_d1143_quality_gpu_worker.py")
    sys.argv = [str(worker), *remaining]
    runpy.run_path(str(worker), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
