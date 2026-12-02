#!/usr/bin/env python3
"""Wrapper fail-fast D115.1: reutiliza preflights D114.4 y D115.1."""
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


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mount_for(path: Path) -> dict[str, object]:
    target,best=path.resolve(strict=False),None
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        before,after=line.split(" - ",1);fields,tail=before.split(),after.split();mount=Path(fields[4].replace("\\040"," "))
        try:target.relative_to(mount)
        except ValueError:continue
        if best is None or len(mount.parts)>len(Path(best["mount_point"]).parts):best={"mount_point":str(mount),"mount_options":fields[5].split(","),"filesystem":tail[0]}
    if best is None:raise SystemExit("mount D115.1 ausente")
    return best


def durable_probe(path: Path) -> None:
    path.mkdir(parents=True,exist_ok=True);descriptor,name=tempfile.mkstemp(prefix=".d1151-probe-",dir=path);payload=b"d1151-semantic-cache-probe-v1"
    try:
        with os.fdopen(descriptor,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
        if Path(name).read_bytes()!=payload:raise SystemExit("readback D115.1 incompatible")
    finally:Path(name).unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--cache-preflight", type=Path, required=True)
    parser.add_argument("--cache-preflight-sha256", required=True)
    parser.add_argument("--semantic-preflight", type=Path, required=True)
    parser.add_argument("--semantic-preflight-sha256", required=True)
    parser.add_argument("--cache-policy", type=Path, required=True)
    parser.add_argument("--cache-policy-sha256", required=True)
    parser.add_argument("--runtime-check-only", action="store_true")
    args, remaining = parser.parse_known_args()
    if "torch" in sys.modules:
        raise SystemExit("Torch importado antes del wrapper D115.1")
    cache = json.loads(args.cache_preflight.read_text())
    semantic = json.loads(args.semantic_preflight.read_text())
    policy=json.loads(args.cache_policy.read_text())
    if sha(args.cache_policy)!=args.cache_policy_sha256 or cache.get("inputs",{}).get("policy_sha256")!=args.cache_policy_sha256:raise SystemExit("policy cache D115.1 incompatible")
    if sha(args.cache_preflight) != args.cache_preflight_sha256 or cache.get("status") != "PASS" or cache.get("guards", {}).get("cuda_initialized") is not False:
        raise SystemExit("preflight cache D115.1 incompatible")
    if sha(args.semantic_preflight) != args.semantic_preflight_sha256 or semantic.get("status") != "PASS" or semantic.get("protocol", {}).get("cuda_initialized") is not False or semantic.get("relevance", {}).get("xgrammar_completed") != 192 or semantic.get("suitability", {}).get("xgrammar_completed") != 64 or semantic.get("suitability", {}).get("proxy_exterior_passes") != 0:
        raise SystemExit("preflight contratos D115.1 incompatible")
    if any(os.environ.get(key)!=value for key,value in cache["environment"].items()):raise SystemExit("entorno cache D115.1 cambió")
    triton_root=Path(policy["triton_mount"]["path"]);mount=mount_for(triton_root)
    if mount["mount_point"]!=str(triton_root) or mount["filesystem"]!="tmpfs" or "rw" not in mount["mount_options"]:raise SystemExit("mount Triton D115.1 incompatible")
    durable_probe(Path(os.environ["TRITON_CACHE_DIR"]));[durable_probe(Path(os.environ[key])) for key in ("HOME","HF_HOME","TORCHINDUCTOR_CACHE_DIR")]
    import xgrammar
    xroot=Path(xgrammar.__file__).parent;actual={"xgrammar":importlib.metadata.version("xgrammar"),"apache-tvm-ffi":importlib.metadata.version("apache-tvm-ffi"),"bindings":sha(xroot/"libxgrammar_bindings.so"),"hf":sha(xroot/"contrib/hf.py")};expected={"xgrammar":"0.2.1","apache-tvm-ffi":"0.1.9","bindings":"d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231","hf":"f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17"}
    if actual!=expected or sys.modules["torch"].cuda.is_initialized():raise SystemExit("XGrammar/CUDA D115.1 incompatible")
    if args.runtime_check_only:
        print(json.dumps({"status":"PASS","cache_probe":True,"xgrammar":actual["xgrammar"],"cuda_initialized":False,"model_weights_loaded":False},sort_keys=True));return 0
    worker = Path(__file__).with_name("run_d1151_semantic_gpu_worker.py")
    sys.argv = [str(worker), *remaining]
    runpy.run_path(str(worker), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
