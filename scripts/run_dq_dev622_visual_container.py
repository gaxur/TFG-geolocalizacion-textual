#!/usr/bin/env python3
"""Preflight explícito V7/V9 en F511 hasta la frontera previa a model load."""
from __future__ import annotations

import argparse
import ctypes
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

ROOT = Path("/workspace/integrated")
sys.path.insert(0, str(ROOT))
from scripts.dq_dev622_environment import effective_environment, load_contract, sha256, validate_effective_environment

WORKER = ROOT / "scripts/qwen3_vl_visual_question_worker_v9.py"
WORKER_SHA256 = "5c9a561e3ec45ff4a769c9d6eebf0ffbbc020e9cc464a4ae65909621d4036eb7"
WORKER_SUPPORT_SHA256 = "b05fc7315b2d4f678810d3b60fa6e842c9a025783267ed30fe75f86389c8bbd7"
POLICY_V7_SHA256 = "8446dae2d77d3e62c7d7b9788b8e165d918090fbddccc4ec5d58ed7f75fb1b52"
MODEL_ID = "Qwen/Qwen3-VL-8B-Instruct"
MODEL_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
MODEL_SNAPSHOT_SHA256 = "c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe"
EXPECTED_XGRAMMAR = {"version": "0.2.1", "tvm_ffi": "0.1.9", "bindings": "d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231", "hf": "f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17"}


def mount_for(path: Path) -> dict:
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
            best = {"mount_point": str(mount_point), "mount_options": fields[5].split(","), "filesystem": tail[0], "super_options": tail[2].split(",")}
    if best is None:
        raise SystemExit(f"mount ausente para {path}")
    return best


def writable_probe(path: Path) -> dict:
    path.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=".dq622-probe-", dir=path)
    payload = b"dq-dev622-read-write-fsync-v1"
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        probe = Path(name)
        if probe.read_bytes() != payload:
            raise SystemExit("readback de preflight divergente")
        mode = oct(stat.S_IMODE(probe.stat().st_mode))
    finally:
        Path(name).unlink(missing_ok=True)
    return {"readback": True, "fsync": True, "deleted": not Path(name).exists(), "mode": mode}


def executable_probe(cache: Path) -> dict:
    source = next((path for path in (Path("/lib/aarch64-linux-gnu/libdl.so.2"), Path("/lib/aarch64-linux-gnu/libc.so.6")) if path.is_file()), None)
    if source is None:
        raise SystemExit("biblioteca compartida de probe ausente")
    target = cache / "dq622-exec-probe.so"
    shutil.copyfile(source, target)
    os.chmod(target, 0o700)
    try:
        ctypes.CDLL(str(target))
        return {"loaded_with_ctypes": True, "sha256": sha256(target)}
    finally:
        target.unlink(missing_ok=True)


def validate_frozen_identities(args: argparse.Namespace) -> dict:
    campaign = json.loads(args.campaign_manifest.read_text())
    protocol = json.loads(args.visual_protocol.read_text())
    cohort = json.loads(args.cohort.read_text())
    rankings = json.loads(args.rankings_manifest.read_text())
    profile = json.loads(args.profile.read_text())
    required = {
        "protocol_sha256": sha256(args.visual_protocol),
        "cohort_sha256": sha256(args.cohort),
        "rankings_manifest_sha256": sha256(args.rankings_manifest),
        "worker_sha256": sha256(WORKER),
        "worker_support_sha256": sha256(ROOT / "research/dialoguevpr_visual_worker_v9.py"),
        "policy_sha256": sha256(ROOT / "research/dialoguevpr_visual_answerability_v7.py"),
    }
    if required != {key: campaign.get(key) for key in required}:
        raise SystemExit("identidades congeladas de campaña divergentes")
    if required["worker_sha256"] != WORKER_SHA256 or required["worker_support_sha256"] != WORKER_SUPPORT_SHA256 or required["policy_sha256"] != POLICY_V7_SHA256:
        raise SystemExit("identidad V7/V9 divergente")
    if protocol.get("cohort_sha256") != required["cohort_sha256"] or protocol.get("rankings_manifest_sha256") != required["rankings_manifest_sha256"]:
        raise SystemExit("lineage protocolo/cohorte/rankings divergente")
    if cohort.get("denominator_query_ids") != campaign.get("ordered_query_ids") or rankings.get("records") is None:
        raise SystemExit("cohorte o rankings incompatibles")
    expected_model = {"id": MODEL_ID, "revision": MODEL_REVISION, "snapshot_sha256": MODEL_SNAPSHOT_SHA256}
    if campaign.get("model") != expected_model or profile.get("model") != {"model_id": MODEL_ID, "revision": MODEL_REVISION, "snapshot_sha256": MODEL_SNAPSHOT_SHA256}:
        raise SystemExit("identidad de modelo divergente")
    return required


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache-policy", type=Path, required=True)
    parser.add_argument("--runtime-output-parent", type=Path, required=True)
    parser.add_argument("--campaign-manifest", type=Path, required=True)
    parser.add_argument("--visual-protocol", type=Path, required=True)
    parser.add_argument("--cohort", type=Path, required=True)
    parser.add_argument("--rankings-manifest", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    args, remaining = parser.parse_known_args()
    policy = load_contract(args.cache_policy)
    expected_env = validate_effective_environment(dict(os.environ), args.cache_policy)
    cache_root, cache = Path(policy["triton_mount"]["path"]), Path(expected_env["TRITON_CACHE_DIR"])
    triton_mount, tmp_mount = mount_for(cache_root), mount_for(Path("/tmp"))
    triton_options = set(triton_mount["mount_options"]) | set(triton_mount["super_options"])
    tmp_options = set(tmp_mount["mount_options"]) | set(tmp_mount["super_options"])
    if triton_mount["mount_point"] != str(cache_root) or triton_mount["filesystem"] != "tmpfs" or not {"rw", "nosuid", "nodev"} <= triton_options or "noexec" in triton_options:
        raise SystemExit("mount Triton no cumple DQ-DEV.6.7")
    if tmp_mount["mount_point"] != "/tmp" or tmp_mount["filesystem"] != "tmpfs" or not {"rw", "noexec", "nosuid", "nodev"} <= tmp_options:
        raise SystemExit("mount /tmp no cumple DQ-DEV.6.7")
    if not args.runtime_output_parent.is_dir() or args.runtime_output_parent.is_symlink():
        raise SystemExit("output temporal inseguro")
    identities = validate_frozen_identities(args)
    probes = {key: writable_probe(Path(expected_env[key])) for key in ("HOME", "HF_HOME", "TORCHINDUCTOR_CACHE_DIR")}
    probes["TRITON_CACHE_DIR"] = writable_probe(cache)
    probes["triton_executable"] = executable_probe(cache)
    probes["output"] = writable_probe(args.runtime_output_parent)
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
    actual_xgrammar = {"version": versions["xgrammar"], "tvm_ffi": versions["tvm_ffi"], "bindings": sha256(xroot / "libxgrammar_bindings.so"), "hf": sha256(xroot / "contrib/hf.py")}
    if actual_xgrammar != EXPECTED_XGRAMMAR:
        raise SystemExit("identidad XGrammar/tvm-ffi incompatible")
    pre_worker_modules = set(sys.modules)
    torch = importlib.import_module("torch")
    if torch.cuda.is_initialized():
        raise SystemExit("CUDA inicializada durante preflight")
    report = {"status": "DQ_DEV622_EQUIVALENT_PREFLIGHT_PASS", "effective_environment": expected_env, "mounts": {"triton": triton_mount, "tmp": tmp_mount}, "probes": probes, "dependencies": versions, "identities": identities, "cuda_initialized": torch.cuda.is_initialized(), "cuda_imported_before_worker": any(name.startswith("torch.cuda") for name in pre_worker_modules), "model_loaded": False, "physical_inferences": 0, "generated_tokens": 0, "authorization_consumed": False, "attempt_created": False, "boundary": "immediately_before_model_load"}
    print(json.dumps(report, sort_keys=True), flush=True)
    sys.argv = [str(WORKER), "--profile", str(args.profile), *remaining, "--validate-only"]
    try:
        runpy.run_path(str(WORKER), run_name="__main__")
    except SystemExit as error:
        if error.code not in (None, 0):
            raise
    if torch.cuda.is_initialized():
        raise SystemExit("CUDA inicializada por Worker V9 validate-only")
    print(json.dumps({"status": "DQ_DEV622_POST_WORKER_PASS", "cuda_initialized": False, "model_loaded": False, "physical_inferences": 0, "generated_tokens": 0}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
