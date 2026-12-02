#!/usr/bin/env python3
"""Supervisor one-shot DQ-DEV.6.47 para la campaña NDEV-SYN-V1."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

from scripts.dq_dev622_environment import environment_arguments, tmpfs_arguments
from scripts.run_dq_dev622_visual_campaign import atomic

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "qwen3-vl-dialogue-worker:xgrammar-0.2.1-d1141-v1"
IMAGE_ID = "sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gpu_processes() -> list[dict[str, str]]:
    result = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True)
    rows = []
    for line in result.stdout.splitlines():
        fields = [item.strip() for item in line.split(",")]
        if len(fields) == 3 and fields[0]:
            rows.append({"pid": fields[0], "process_name": fields[1], "used_memory_mib": fields[2]})
    return rows


def command(args) -> list[str]:
    cmd = ["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "--gpus", "all", "--network", "none", "--read-only", "--cap-drop", "ALL"]
    cmd.extend(tmpfs_arguments()); cmd.extend(environment_arguments())
    cmd += ["-e", "PYTHONPATH=/workspace/code", "-v", f"{ROOT.resolve()}:/workspace/code:ro", "-v", f"{args.campaign_root.resolve()}:/campaign:ro", "-v", f"{args.assets.resolve()}:/inputs/assets.json:ro", "-v", f"{args.authorization.resolve()}:/authorization/authorization.json:ro", "-v", f"{args.images.resolve()}:/authorized-images:ro", "-v", f"{args.model.resolve()}:/model:ro", "-v", f"{args.output_root.resolve()}:/run-output:rw", "-w", "/workspace/code", "--entrypoint", "python", IMAGE, "/workspace/code/scripts/qwen3_vl_ndev_syn_description_worker.py", "--campaign-root", "/campaign", "--assets", "/inputs/assets.json", "--authorization", "/authorization/authorization.json", "--authorized-images", "/authorized-images", "--model-root", "/model", "--output-root", "/run-output/worker"]
    return cmd


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--assets", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--preflight", type=Path, required=True)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--mode", choices=("dry-run", "execute"), required=True)
    args = parser.parse_args()
    auth = json.loads(args.authorization.read_text()); preflight = json.loads(args.preflight.read_text())
    if auth.get("status") != "OPERATOR_AUTHORIZED" or auth.get("approved") is not True or auth.get("gpu_authorized") is not True or auth.get("authorization_consumed") is not False or auth.get("preflight_sha256") != sha(args.preflight) or auth.get("campaign_sha256") != sha(args.campaign_root / "manifest.json") or auth.get("worker_sha256") != sha(ROOT / "scripts/qwen3_vl_ndev_syn_description_worker.py") or auth.get("policy_sha256") != sha(ROOT / "research/ndev_syn_visual_annotation_v1.py") or auth.get("docker_image_id") != IMAGE_ID:
        raise SystemExit("autorización DQ-DEV.6.47 incompatible")
    if preflight.get("status") != "PASS" or gpu_processes():
        raise SystemExit("recursos DQ-DEV.6.47 cambiaron")
    if args.output_root.exists():
        raise SystemExit("output DQ-DEV.6.47 preexistente")
    args.output_root.mkdir(parents=True)
    cmd = command(args)
    if args.mode == "dry-run":
        args.output_root.rmdir()
        print(json.dumps({"status": "DQ_DEV647_DRY_RUN_PASS", "command": cmd, "authorization_consumed": False, "subprocess_started": False}, sort_keys=True)); return 0
    atomic(args.output_root / "attempt.json", {"schema_version": "1.0", "contract_version": "dq-dev647-attempt-v1", "authorization_sha256": sha(args.authorization), "authorization_id": auth["authorization_id"], "campaign_sha256": auth["campaign_sha256"], "preflight_sha256": sha(args.preflight), "authorization_consumed": True, "maximum_model_loads": 1, "maximum_inferences": 6, "automatic_retries": 0})
    started = time.perf_counter(); process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True); snapshots = []
    while process.poll() is None:
        snapshots.append({"elapsed_ms": (time.perf_counter() - started) * 1000, "processes": gpu_processes()})
        if time.perf_counter() - started > 600:
            process.kill(); break
        time.sleep(1)
    stdout, stderr = process.communicate(); duration = (time.perf_counter() - started) * 1000
    telemetry_path = args.output_root / "worker/telemetry.json"; telemetry = json.loads(telemetry_path.read_text()) if telemetry_path.is_file() else None
    observed = [row for snapshot in snapshots for row in snapshot["processes"]]
    completed = len(telemetry.get("inferences", [])) if telemetry else 0; expected = int(auth["limits"]["maximum_inferences"])
    supervisor = {"schema_version": "1.0", "contract_version": "dq-dev647-supervisor-v1", "status": "COMPLETED" if process.returncode == 0 and completed == expected else "FAILED_NO_RETRY", "returncode": process.returncode, "duration_ms": duration, "stdout": stdout[-8192:], "stderr": stderr[-8192:], "telemetry_sha256": sha(telemetry_path) if telemetry else None, "inferences_expected": expected, "inferences_observed": completed, "model_loads_observed": telemetry.get("model_loads", 0) if telemetry else 0, "gpu_monitor": {"sample_count": len(snapshots), "maximum_reported_memory_mib": max((int(row["used_memory_mib"]) for row in observed if row["used_memory_mib"].isdigit()), default=None), "snapshots": snapshots}, "automatic_retries": 0, "fallback": False, "ct2l_calls": 0, "dialoguevpr_calls": 0, "ground_truth_used": False}
    atomic(args.output_root / "supervisor.json", supervisor)
    print(json.dumps({"status": supervisor["status"], "inferences": completed, "supervisor_sha256": sha(args.output_root / "supervisor.json")}, sort_keys=True))
    return 0 if supervisor["status"] == "COMPLETED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
