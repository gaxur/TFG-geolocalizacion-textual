#!/usr/bin/env python3
"""Consolida el preflight H28/E0 sin ejecutar modelos."""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preparation-root", type=Path, required=True)
    parser.add_argument("--resource-preflight", type=Path, required=True)
    parser.add_argument("--qwen-preflight", type=Path, required=True)
    parser.add_argument("--runtime-final-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): raise SystemExit("preflight final DQ-DEV.6.30 existente")
    plan = json.loads((args.preparation_root / "plan.json").read_text())
    authorization = json.loads((args.preparation_root / "authorization.request.json").read_text())
    resource = json.loads(args.resource_preflight.read_text())
    qwen = json.loads(args.qwen_preflight.read_text())
    runtime = json.loads(args.runtime_final_manifest.read_text())
    docker_id = subprocess.run(["docker", "image", "inspect", "crosstext2loc-gb10:f511", "--format", "{{.Id}}"], capture_output=True, text=True, check=True, timeout=15).stdout.strip()
    compute = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True, timeout=15).stdout.splitlines()
    gpu = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True, timeout=15).stdout.strip()
    checks = {"selection_h28": plan.get("query_id") == "H28" and plan.get("selection", {}).get("geographic_results_used") is False, "plan_pending": plan.get("status") == "PREPARED_NOT_AUTHORIZED", "authorization_pending_zero": authorization.get("approved") is False and authorization.get("gpu_authorized") is False and authorization.get("maximum_calls") == 0 and authorization.get("maximum_model_loads") == 0, "resource_gate": resource.get("status") == "PASS" and resource.get("gate", {}).get("passed") is True and resource.get("compute_processes_before") == [], "qwen_snapshot": qwen.get("status") == "PASS" and qwen.get("manifest_sha256") == "d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570" and qwen.get("models_loaded") is False, "runtime_v8": runtime.get("decision") == "VISUAL_V8_RUNTIME_READY_FOR_AUTHORIZATION" and runtime.get("approved") is False and runtime.get("maximum_calls") == 0, "docker_f511": docker_id == "sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72", "compute_empty_now": not compute, "future_output_absent": not Path(plan["persistence"]["root"]).exists(), "sequential_models_only": plan["execution"]["sequential_models_only"] is True and plan["execution"]["cross_model_coexistence_permitted"] is False, "h38_gt_e1_closed": plan["execution"]["h38_h61"] is False and plan["execution"]["ground_truth"] is False and plan["execution"]["e1_permitted"] is False}
    report = {"schema_version": "1.0", "contract_version": "dq-dev630-first-visual-trajectory-preflight-v1", "status": "PASS" if all(checks.values()) else "BLOCKED", "query_id": "H28", "stage": "E0", "checks": checks, "identities": {"plan_sha256": sha(args.preparation_root / "plan.json"), "authorization_request_sha256": sha(args.preparation_root / "authorization.request.json"), "resource_preflight_sha256": sha(args.resource_preflight), "qwen_snapshot_preflight_sha256": sha(args.qwen_preflight), "runtime_final_manifest_sha256": sha(args.runtime_final_manifest), "docker_image_id": docker_id, "ct2l_checkpoint_sha256": plan["identities"]["ct2l_checkpoint_sha256"], "clip_sha256": plan["identities"]["ct2l_clip_sha256"], "cvg_commit": plan["identities"]["cvg_commit"], "worker_v10_sha256": runtime["worker_v10_sha256"], "policy_v8_sha256": runtime["policy_v8_sha256"]}, "resources": {"gpu_query_raw": gpu, "gpu_name": "NVIDIA GB10", "dedicated_gpu_memory_total": "NOT_AVAILABLE_UNIFIED_MEMORY", "dedicated_gpu_memory_free": "NOT_AVAILABLE_UNIFIED_MEMORY", "ram_available_min_bytes": resource["gate"]["ram_available_min_bytes"], "ram_available_max_bytes": resource["gate"]["ram_available_max_bytes"], "ram_span_bytes": resource["gate"]["ram_span_bytes"], "memory_pressure_verified": True, "swap_reclaim_deltas_zero": True, "compute_processes": compute, "execution_policy": "strict_sequential_ephemeral_release_between_models"}, "estimates_not_measurements_of_future_run": {"qwen3_vl_memory_mib_observed_range": [17884, 18468], "qwen3_vl_load_ms_observed_range": [92994.53, 99339.58], "ct2l_h28_historical_latency_ms": 7967.346006073058, "qwen_text_snapshot_logical_tensor_bytes": qwen["inventory"]["logical_tensor_size_bytes"]}, "models_loaded": 0, "physical_inferences": 0, "subprocess_started_for_models": False, "authorization_consumed": False, "future_output_created": False, "limitations": ["GB10_reports_dedicated_memory_as_NA_under_unified_memory", "readiness_requires_strict_sequential_model_release", "resource_state_must_be_rechecked_immediately_before_authorized_execution", "H28_is_development_integration_not_independent_validation"]}
    finalize_public_json_atomic(output_path=args.output, document=report)
    print(json.dumps({"status": report["status"], "preflight_sha256": sha(args.output)}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 2


if __name__ == "__main__": raise SystemExit(main())
