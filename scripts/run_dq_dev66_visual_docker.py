#!/usr/bin/env python3
"""Launcher DQ-DEV.6.6 con caché Triton ejecutable, privada y efímera."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

IMAGE = "crosstext2loc-gb10:f511"
IMAGE_ID = "sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72"
ROOT = Path(__file__).resolve().parents[1]
CONTAINER = ROOT / "scripts/run_dq_dev66_visual_container.py"
POLICY = ROOT / "config/dq_dev66_triton_cache_policy.json"
CONSUMED = {
    "1d45f0791088e41957b48d6e962fcaba76334e62b4f1fb051ec469d9ae2d359c",
    "1e0d865beff959d593656303c79b6cce91376215fe3013d3dd1433bda9b6832e",
}


def now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_sha(path: Path) -> str:
    rows = [{"path": item.relative_to(path).as_posix(), "sha256": sha(item)}
            for item in sorted(candidate for candidate in path.rglob("*") if candidate.is_file())]
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def atomic(path: Path, document: dict) -> None:
    payload = (json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if path.exists():
        if path.read_bytes() != payload:
            raise SystemExit(f"artefacto existente divergente: {path}")
        return
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temporary.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def docker_command(*, mode: str, pilot: Path, authorization: Path, images: Path, model: Path,
                   xgrammar_site: Path, run_root: Path) -> list[str]:
    command = ["docker", "run", "--rm"]
    if mode == "execute":
        command += ["--gpus", "all"]
    command += [
        "--network", "none", "--read-only", "--cap-drop", "ALL",
        "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=4g",
        "--tmpfs", "/run/dq66-triton:rw,exec,nosuid,nodev,size=256m",
        "-e", "HOME=/tmp/dq66-home", "-e", "HF_HOME=/tmp/dq66-huggingface",
        "-e", "TORCHINDUCTOR_CACHE_DIR=/tmp/dq66-torchinductor",
        "-e", "TRITON_CACHE_DIR=/run/dq66-triton/cache",
        "-e", "HF_HUB_OFFLINE=1", "-e", "TRANSFORMERS_OFFLINE=1",
        "-e", "PYTHONPATH=/workspace/integrated:/opt/dq66-deps",
        "-v", f"{ROOT.resolve()}:/workspace/integrated:ro",
        "-v", f"{pilot.resolve()}:/pilot:ro",
        "-v", f"{authorization.resolve()}:/authorization/authorization.json:ro",
        "-v", f"{images.resolve()}:/authorized-images:ro",
        "-v", f"{model.resolve()}:/model:ro",
        "-v", f"{(xgrammar_site / 'xgrammar').resolve()}:/opt/dq66-deps/xgrammar:ro",
        "-v", f"{(xgrammar_site / 'xgrammar-0.2.1.dist-info').resolve()}:/opt/dq66-deps/xgrammar-0.2.1.dist-info:ro",
        "-v", f"{(xgrammar_site / 'tvm_ffi').resolve()}:/opt/dq66-deps/tvm_ffi:ro",
        "-v", f"{(xgrammar_site / 'apache_tvm_ffi-0.1.9.dist-info').resolve()}:/opt/dq66-deps/apache_tvm_ffi-0.1.9.dist-info:ro",
        "-v", f"{run_root.resolve()}:/run-output:rw",
        "-w", "/workspace/integrated", "--entrypoint", "python", IMAGE,
        "/workspace/integrated/scripts/run_dq_dev66_visual_container.py",
        "--mode", mode, "--cache-policy", "/workspace/integrated/config/dq_dev66_triton_cache_policy.json",
        "--runtime-output-parent", "/run-output", "--profile", "/pilot/profile.json",
        "--authorization", "/authorization/authorization.json", "--root", "/pilot",
        "--authorized-images", "/authorized-images", "--model-root", "/model",
        "--output-root", "/run-output/worker",
    ]
    return command


def validate_identity(*, mode: str, pilot: Path, authorization: Path, images: Path, model: Path,
                      xgrammar_site: Path, run_root: Path) -> dict:
    for path, label in ((pilot, "pilot"), (images, "images"), (model, "model")):
        if not path.is_dir() or path.is_symlink():
            raise SystemExit(f"{label} ausente o inseguro")
    profile = json.loads((pilot / "profile.json").read_text())
    auth = json.loads(authorization.read_text())
    observed = subprocess.run(["docker", "image", "inspect", IMAGE, "--format", "{{.Id}}"],
                              capture_output=True, text=True, check=True, timeout=15).stdout.strip()
    expected_runtime = {"image": IMAGE, "image_id": IMAGE_ID, "network": False, "root_read_only": True,
                        "resources_read_only": True, "output_writable": True, "capabilities_dropped": "ALL"}
    if observed != IMAGE_ID or profile.get("runtime") != expected_runtime:
        raise SystemExit("identidad Docker F511 divergente")
    expected = {"launcher_sha256": sha(Path(__file__)), "container_supervisor_sha256": sha(CONTAINER),
                "cache_policy_sha256": sha(POLICY),
                "worker_sha256": sha(ROOT / "scripts/qwen3_vl_visual_question_worker_v1.py")}
    if any(profile.get(key) != value for key, value in expected.items()):
        raise SystemExit("identidad launcher/supervisor/cache/worker divergente")
    dependency_paths = ("xgrammar", "xgrammar-0.2.1.dist-info", "tvm_ffi", "apache_tvm_ffi-0.1.9.dist-info")
    if any(not (xgrammar_site / name).is_dir() or (xgrammar_site / name).is_symlink() for name in dependency_paths):
        raise SystemExit("dependencias XGrammar ausentes o inseguras")
    if profile.get("xgrammar_read_only_mounts") != {name: tree_sha(xgrammar_site / name) for name in dependency_paths}:
        raise SystemExit("dependencias XGrammar divergentes")
    if mode == "execute":
        required = {"contract_version": "dq-dev66-visual-pilot-authorization-v1", "status": "OPERATOR_AUTHORIZED",
                    "approved": True, "gpu_authorized": True, "profile_sha256": sha(pilot / "profile.json"),
                    "plan_sha256": sha(pilot / "plan.json"), "launcher_sha256": expected["launcher_sha256"],
                    "container_supervisor_sha256": expected["container_supervisor_sha256"],
                    "cache_policy_sha256": expected["cache_policy_sha256"], "maximum_calls": 1,
                    "automatic_retries": 0, "network_permitted": False, "fallback_permitted": False,
                    "ground_truth_permitted": False, "h38_h61_permitted": False,
                    "output_root": str(run_root / "worker")}
        if any(auth.get(key) != value for key, value in required.items()):
            raise SystemExit("autorización DQ-DEV.6.6 incompatible")
        if sha(authorization) in CONSUMED or auth.get("authorization_sha256") in CONSUMED:
            raise SystemExit("autorización consumida no reutilizable")
    return {"profile_sha256": sha(pilot / "profile.json"), "authorization_sha256": sha(authorization), **expected}


def gpu_snapshot() -> list[dict[str, str]]:
    result = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory",
                             "--format=csv,noheader,nounits"], capture_output=True, text=True)
    rows = []
    for line in result.stdout.splitlines():
        values = [value.strip() for value in line.split(",", 2)]
        if len(values) == 3:
            rows.append({"pid": values[0], "process_name": values[1], "used_memory_mib": values[2]})
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("validate", "execute"), required=True)
    parser.add_argument("--pilot-root", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--authorized-images", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--xgrammar-site", type=Path, required=True)
    parser.add_argument("--run-root", type=Path, required=True)
    args = parser.parse_args()
    if args.run_root.exists():
        raise SystemExit("run root ya existe; autorización consumida o ruta insegura")
    identity = validate_identity(mode=args.mode, pilot=args.pilot_root, authorization=args.authorization,
                                 images=args.authorized_images, model=args.model_root, xgrammar_site=args.xgrammar_site,
                                 run_root=args.run_root)
    args.run_root.mkdir(parents=True)
    args.run_root.chmod(0o777)
    command = docker_command(mode=args.mode, pilot=args.pilot_root, authorization=args.authorization,
                             images=args.authorized_images, model=args.model_root, xgrammar_site=args.xgrammar_site,
                             run_root=args.run_root)
    attempt = {"schema_version": "1.0", "contract_version": "dq-dev66-visual-attempt-v1", "mode": args.mode,
               "started_at_utc": now(), "identity": identity, "command": command, "automatic_retries": 0,
               "authorization_consumed": args.mode == "execute", "physical_inferences_authorized": 1 if args.mode == "execute" else 0}
    atomic(args.run_root / "attempt.json", attempt)
    started = time.perf_counter()
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    snapshots = []
    timed_out = False
    while process.poll() is None:
        if args.mode == "execute":
            snapshots.append({"elapsed_ms": (time.perf_counter() - started) * 1000, "processes": gpu_snapshot()})
        if time.perf_counter() - started > 420:
            process.kill()
            timed_out = True
            break
        time.sleep(1)
    stdout, stderr = process.communicate()
    returncode = process.returncode
    worker = args.run_root / "worker"
    committed, failed = (worker / "commit.json").is_file(), (worker / "failure.json").is_file()
    status = "VALIDATION_PASS" if args.mode == "validate" and returncode == 0 else "SUCCEEDED" if committed and returncode == 0 else "FAILED"
    observed = [row for sample in snapshots for row in sample["processes"]]
    supervisor = {"schema_version": "1.0", "contract_version": "dq-dev66-visual-docker-supervisor-v1",
                  "status": status, "mode": args.mode, "finished_at_utc": now(),
                  "duration_ms": (time.perf_counter() - started) * 1000, "returncode": returncode,
                  "timed_out": timed_out, "stdout": stdout[-65536:], "stderr": stderr[-65536:],
                  "worker_commit": committed, "worker_failure": failed, "automatic_retries": 0,
                  "physical_inferences": 1 if args.mode == "execute" and (committed or failed) else 0,
                  "model_loads": 1 if args.mode == "execute" and (committed or failed) else 0,
                  "gpu_monitor": {"sample_count": len(snapshots), "compute_process_observations": len(observed),
                                  "maximum_reported_memory_mib": max((int(row["used_memory_mib"]) for row in observed if row["used_memory_mib"].isdigit()), default=None),
                                  "snapshots": snapshots}}
    atomic(args.run_root / "supervisor.json", supervisor)
    print(json.dumps({"status": status, "supervisor_sha256": sha(args.run_root / "supervisor.json")}, sort_keys=True))
    return 0 if status in ("VALIDATION_PASS", "SUCCEEDED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
