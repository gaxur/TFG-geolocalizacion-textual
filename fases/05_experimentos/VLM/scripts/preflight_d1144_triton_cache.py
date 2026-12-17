#!/usr/bin/env python3
"""Preflight D114.4 de cachés escribibles; no importa Torch ni carga pesos."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import stat
import sys
import tempfile
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def mount_for(path: Path) -> dict[str, object]:
    target = path.resolve(strict=False)
    best = None
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        before, after = line.split(" - ", 1)
        fields, tail = before.split(), after.split()
        mount_point = Path(fields[4].replace("\\040", " "))
        try:
            target.relative_to(mount_point)
        except ValueError:
            continue
        if best is None or len(mount_point.parts) > len(Path(best["mount_point"]).parts):
            best = {"mount_point": str(mount_point), "mount_options": fields[5].split(","), "filesystem": tail[0], "source": tail[1], "super_options": tail[2].split(",")}
    if best is None:
        raise ValueError(f"sin mount para {path}")
    return best


def durable_probe(directory: Path) -> dict[str, object]:
    directory.mkdir(parents=True, exist_ok=True)
    descriptor, name = tempfile.mkstemp(prefix=".d1144-probe-", dir=directory)
    payload = b"d1144-triton-cache-write-read-fsync-v1"
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        observed = Path(name).read_bytes()
        if observed != payload:
            raise ValueError("probe de caché no coincide")
        mode = stat.S_IMODE(Path(name).stat().st_mode)
    finally:
        Path(name).unlink(missing_ok=True)
    if Path(name).exists():
        raise ValueError("probe no eliminado")
    return {"bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest(), "mode": oct(mode), "fsync": True, "readback": True, "deleted": True}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", type=Path, required=True)
    parser.add_argument("--d1141-preflight", type=Path, required=True)
    parser.add_argument("--d1141-preflight-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("output preflight D114.4 ya existe")
    if "torch" in sys.modules:
        raise ValueError("Torch importado antes del preflight D114.4")
    policy = json.loads(args.policy.read_text())
    previous = json.loads(args.d1141_preflight.read_text())
    expected_env = policy["environment"]
    actual_env = {key: os.environ.get(key) for key in expected_env}
    if actual_env != expected_env:
        raise ValueError(f"variables de caché incompatibles: {actual_env}")
    leaked = {key: os.environ.get(key) for key in policy["forbidden_environment"] if os.environ.get(key) not in {None, "", "0"}}
    if leaked:
        raise ValueError(f"variables Triton prohibidas: {sorted(leaked)}")
    if os.geteuid() != policy["effective_user"]["uid"] or os.getegid() != policy["effective_user"]["gid"]:
        raise ValueError("usuario efectivo incompatible")
    triton_root = Path(policy["triton_mount"]["path"])
    triton_cache = Path(expected_env["TRITON_CACHE_DIR"])
    if not triton_cache.is_absolute() or triton_cache.parent != triton_root or str(triton_cache).startswith("/root/"):
        raise ValueError("ruta Triton no aislada")
    triton_mount = mount_for(triton_root)
    if triton_mount["mount_point"] != str(triton_root) or triton_mount["filesystem"] != "tmpfs" or "rw" not in triton_mount["mount_options"]:
        raise ValueError("mount Triton no es tmpfs RW dedicado")
    if "nosuid" not in triton_mount["mount_options"] or "nodev" not in triton_mount["mount_options"]:
        raise ValueError("mount Triton carece de nosuid/nodev")
    if Path("/root/.triton").exists():
        raise ValueError("fallback /root/.triton presente")
    tmp_mount = mount_for(Path(policy["general_tmp_mount"]["path"]))
    if tmp_mount["mount_point"] != policy["general_tmp_mount"]["path"] or tmp_mount["filesystem"] != "tmpfs" or "rw" not in tmp_mount["mount_options"]:
        raise ValueError("/tmp no es tmpfs RW dedicado")
    probes = {"triton": durable_probe(triton_cache)}
    for key in ("HOME", "HF_HOME", "TORCHINDUCTOR_CACHE_DIR"):
        path = Path(expected_env[key])
        if not path.is_absolute() or not str(path).startswith("/tmp/d1144-"):
            raise ValueError(f"caché auxiliar no aislada: {key}")
        probes[key] = durable_probe(path)
    root_negative = False
    root_probe_created = False
    root_probe = Path("/root/.d1144-write-negative")
    try:
        root_probe.write_bytes(b"forbidden")
        root_probe_created = True
    except OSError:
        root_negative = True
    finally:
        if root_probe_created:
            root_probe.unlink()
    if not root_negative:
        raise ValueError("root filesystem no está read-only")
    if sha(args.d1141_preflight) != args.d1141_preflight_sha256 or previous.get("status") != "PASS" or previous.get("summary", {}).get("xgrammar_completed") != 985 or previous.get("summary", {}).get("cuda_initialized") is not False or previous.get("protocol", {}).get("model_weights_loaded") is not False:
        raise ValueError("preflight D114.1 incompatible")
    if "torch" in sys.modules:
        raise ValueError("Torch fue importado durante preflight D114.4")
    document = {
        "schema_version": "1.0",
        "contract_version": "d1144-triton-cache-preflight-v1",
        "preflight_id": "",
        "status": "PASS",
        "identity": {"uid": os.geteuid(), "gid": os.getegid(), "python": platform.python_version(), "machine": platform.machine()},
        "inputs": {"policy_sha256": sha(args.policy), "d1141_preflight_sha256": sha(args.d1141_preflight), "preflight_script_sha256": sha(Path(__file__))},
        "environment": actual_env,
        "forbidden_environment_present": {},
        "mounts": {"triton": triton_mount, "tmp": tmp_mount},
        "probes": probes,
        "guards": {"root_filesystem_read_only": root_negative, "root_triton_absent": True, "torch_imported": False, "cuda_initialized": False, "model_weights_loaded": False, "network_used": False},
        "inherited_d1141": {"xgrammar_completed": 985, "tokenizer_vocab": previous["expected"]["vocab_size"], "eos_token_ids": previous["expected"]["eos_token_ids"], "schema_sha256": previous["inputs"]["schema_sha256"]},
    }
    document["preflight_id"] = "d1144-preflight-sha256-" + hashlib.sha256(canonical({key: value for key, value in document.items() if key != "preflight_id"})).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(json.dumps(document, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n")
    print(json.dumps({"status": document["status"], "preflight_id": document["preflight_id"], "output_sha256": sha(args.output)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
