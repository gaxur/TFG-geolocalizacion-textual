#!/usr/bin/env python3
"""Supervisor secuencial one-shot de la campaña visual V7 DQ-DEV.6.23."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.dq_dev622_environment import IMAGE_ID, sha256
from scripts.run_dq_dev622_visual_campaign import atomic, docker_command
from scripts.run_dq_dev66_visual_docker import gpu_snapshot

IDS = ["H28", "H29", "H31", "H33", "H36", "H37"]
MANIFEST_SHA256 = "dbbe36467581be120ebd55463b5c23886b74202242e07461e8ddcbff67e5be48"
ENTRYPOINT = ROOT / "scripts/run_dq_dev623_visual_container.py"


def execution_command(**kwargs) -> list[str]:
    command = docker_command(mode="execute", **kwargs)
    index = command.index("/workspace/integrated/scripts/run_dq_dev622_visual_container.py")
    command[index] = "/workspace/integrated/scripts/run_dq_dev623_visual_container.py"
    return command


def validate_entrypoint_command(**kwargs) -> list[str]:
    command = docker_command(mode="validate", **kwargs)
    index = command.index("/workspace/integrated/scripts/run_dq_dev622_visual_container.py")
    command[index] = "/workspace/integrated/scripts/run_dq_dev623_visual_container.py"
    command.append("--dq623-validate-only")
    return command


def validate_campaign(args: argparse.Namespace) -> tuple[dict, dict]:
    manifest_path = args.campaign_root / "manifest.json"
    authorization_path = args.authorization_root / "authorization.approved.json"
    if sha256(manifest_path) != MANIFEST_SHA256:
        raise SystemExit("manifest v4 divergente")
    manifest = json.loads(manifest_path.read_text())
    authorization = json.loads(authorization_path.read_text())
    preflight = json.loads(args.resource_preflight.read_text())
    equivalent = json.loads((args.equivalent_preflight_root / "preflight.json").read_text())
    required = {
        "contract_version": "dq-dev623-v7-campaign-continuation-authorization-v2",
        "status": "OPERATOR_AUTHORIZED",
        "approved": True,
        "gpu_authorized": True,
        "manifest_sha256": MANIFEST_SHA256,
        "execution_supervisor_sha256": sha256(Path(__file__)),
        "container_entrypoint_sha256": sha256(ENTRYPOINT),
        "ordered_query_ids": IDS[1:],
        "maximum_calls": 5,
        "maximum_model_loads": 5,
        "maximum_new_tokens": 512,
        "automatic_retries": 0,
        "fallback_permitted": False,
        "batching": False,
        "ground_truth_permitted": False,
    }
    if any(authorization.get(key) != value for key, value in required.items()):
        raise SystemExit("autorización DQ-DEV.6.23 incompatible")
    if manifest.get("ordered_query_ids") != IDS or preflight.get("status") != "PASS" or preflight.get("gate", {}).get("passed") is not True or preflight.get("compute_processes_before") != []:
        raise SystemExit("preflight de recursos incompatible")
    if equivalent.get("status") != "PASS" or equivalent.get("gpu_requested") is not False or equivalent.get("authorization_consumed") is not False or equivalent.get("compute_processes_before") != [] or equivalent.get("compute_processes_after") != []:
        raise SystemExit("preflight equivalente actual incompatible")
    observed = subprocess.run(("docker", "image", "inspect", "crosstext2loc-gb10:f511", "--format", "{{.Id}}"), capture_output=True, text=True, check=True, timeout=15).stdout.strip()
    if observed != IMAGE_ID:
        raise SystemExit("Docker F511 divergente")
    return manifest, authorization


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--authorization-root", type=Path, required=True)
    parser.add_argument("--resource-preflight", type=Path, required=True)
    parser.add_argument("--equivalent-preflight-root", type=Path, required=True)
    parser.add_argument("--authorized-images", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--xgrammar-site", type=Path, required=True)
    parser.add_argument("--cohort-root", type=Path, required=True)
    args = parser.parse_args()
    manifest, campaign_authorization = validate_campaign(args)
    run_parent = Path(manifest["records"][0]["output_root"]).parent
    existing_summary = run_parent / "H28/supervisor.json"
    results = [{"query_id": "H28", "call_id": campaign_authorization["records"][0]["call_id"], "status": "SUCCEEDED", "duration_ms": json.loads(existing_summary.read_text())["duration_ms"], "run_root": str(run_parent / "H28"), "supervisor_sha256": sha256(existing_summary)}] if existing_summary.is_file() else []
    for row in manifest["records"]:
        query_id = row["query_id"]
        if query_id == "H28" and existing_summary.is_file():
            continue
        run_root = Path(row["output_root"])
        authorization_path = args.authorization_root / f"{query_id}.authorization.approved.json"
        call_authorization = json.loads(authorization_path.read_text())
        expected = {"contract_version": "dq-dev623-v7-call-authorization-v1", "query_id": query_id, "call_id": next(item["call_id"] for item in campaign_authorization["records"] if item["query_id"] == query_id), "profile_sha256": row["profile_sha256"], "request_sha256": row["request_sha256"], "output_root": str(run_root / "worker"), "maximum_calls": 1, "maximum_model_loads": 1, "automatic_retries": 0, "authorization_consumed": False}
        if any(call_authorization.get(key) != value for key, value in expected.items()) or run_root.exists():
            raise SystemExit(f"autorización/output one-shot incompatible: {query_id}")
        if gpu_snapshot():
            raise SystemExit(f"compute incompatible antes de {query_id}")
        run_root.mkdir(parents=True)
        run_root.chmod(0o777)
        command = execution_command(campaign_root=args.campaign_root, pilot=args.campaign_root / query_id, authorization=authorization_path, images=args.authorized_images, model=args.model_root, xgrammar_site=args.xgrammar_site, run_root=run_root, cohort_root=args.cohort_root)
        attempt = {"schema_version": "1.0", "contract_version": "dq-dev623-v7-attempt-v1", "query_id": query_id, "call_id": call_authorization["call_id"], "campaign_authorization_sha256": sha256(args.authorization_root / "authorization.approved.json"), "call_authorization_sha256": sha256(authorization_path), "resource_preflight_sha256": sha256(args.resource_preflight), "equivalent_preflight_sha256": sha256(args.equivalent_preflight_root / "preflight.json"), "command": command, "authorization_consumed": True, "automatic_retries": 0, "fallback": False, "batching": False}
        atomic(run_root / "attempt.json", attempt)
        started = time.perf_counter()
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        snapshots, timed_out = [], False
        while process.poll() is None:
            snapshots.append({"elapsed_ms": (time.perf_counter() - started) * 1000, "processes": gpu_snapshot()})
            if time.perf_counter() - started > 300:
                process.kill()
                timed_out = True
                break
            time.sleep(1)
        stdout, stderr = process.communicate()
        worker = run_root / "worker"
        committed = (worker / "commit.json").is_file()
        failed = (worker / "failure.json").is_file()
        raw = (worker / "raw-output.json").is_file()
        status = "SUCCEEDED" if committed and process.returncode == 0 else "REJECTED" if failed and raw else "TECHNICAL_FAILED"
        observed = [item for sample in snapshots for item in sample["processes"]]
        telemetry = json.loads((worker / "telemetry.json").read_text()) if (worker / "telemetry.json").is_file() else {}
        generated = telemetry.get("generation", {}).get("generated_tokens_observed")
        supervisor = {"schema_version": "1.0", "contract_version": "dq-dev623-v7-supervisor-v1", "query_id": query_id, "call_id": call_authorization["call_id"], "status": status, "duration_ms": (time.perf_counter() - started) * 1000, "returncode": process.returncode, "timed_out": timed_out, "stdout": stdout[-65536:], "stderr": stderr[-65536:], "worker_commit": committed, "worker_failure": failed, "raw_output_preserved": raw, "automatic_retries": 0, "fallback": False, "physical_inferences": 1 if raw else 0, "model_loads": 1 if telemetry else 0, "generated_tokens": generated, "gpu_monitor": {"sample_count": len(snapshots), "compute_process_observations": len(observed), "maximum_reported_memory_mib": max((int(item["used_memory_mib"]) for item in observed if item["used_memory_mib"].isdigit()), default=None), "snapshots": snapshots}}
        atomic(run_root / "supervisor.json", supervisor)
        results.append({"query_id": query_id, "call_id": call_authorization["call_id"], "status": status, "duration_ms": supervisor["duration_ms"], "run_root": str(run_root), "supervisor_sha256": sha256(run_root / "supervisor.json")})
    summary = {"schema_version": "1.0", "contract_version": "dq-dev623-v7-campaign-run-v1", "status": "COMPLETED", "records": results, "denominator": 6, "automatic_retries": 0, "calls_started": len(results), "technical_failures": sum(row["status"] == "TECHNICAL_FAILED" for row in results), "h28_retried": False}
    atomic(Path(manifest["records"][0]["output_root"]).parent / "campaign-run.json", summary)
    print(json.dumps({"status": summary["status"], "calls_started": len(results), "technical_failures": summary["technical_failures"]}, sort_keys=True))
    return 0 if summary["technical_failures"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
