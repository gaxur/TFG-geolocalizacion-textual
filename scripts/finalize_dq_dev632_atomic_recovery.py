#!/usr/bin/env python3
"""Consolida la recuperación de publicación sin autorizar inferencias."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.atomic_output_runtime import validate_owner_mode
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--artifact-root", type=Path, required=True); parser.add_argument("--run-root", type=Path, required=True); parser.add_argument("--historical-run", type=Path, required=True); parser.add_argument("--historical-result", type=Path, required=True); args = parser.parse_args()
    output = args.artifact_root / "final-manifest.json"
    if output.exists(): raise SystemExit("manifest DQ-DEV.6.32 existente")
    plan = json.loads((args.artifact_root / "plan.json").read_text()); authorization = json.loads((args.artifact_root / "authorization.request.json").read_text())
    uid, gid = plan["correction"]["owner_uid"], plan["correction"]["owner_gid"]
    paths = [args.run_root, *[args.run_root / name for name in ("qwen-text", "ct2l", "visual", "visual/package", "visual/worker", "supervisor", "blind-review", "seam-evidence")]]
    permissions = [validate_owner_mode(path, uid=uid, gid=gid, mode=0o750) for path in paths]
    seam_files = sorted((args.run_root / "seam-evidence").glob("*.probe.json"))
    seam_records = []
    original_directories = {"qwen-text": args.run_root / "qwen-text", "ct2l": args.run_root / "ct2l", "visual": args.run_root / "visual", "visual__worker": args.run_root / "visual/worker", "supervisor": args.run_root / "supervisor", "blind-review": args.run_root / "blind-review"}
    for path in seam_files:
        document = json.loads(path.read_text())
        prefix = path.name.split("__", 1)[0] if not path.name.startswith("visual__worker") else "visual__worker"
        directory = original_directories[prefix]
        temporaries = sorted(item.name for item in directory.iterdir() if item.name.startswith("."))
        if document.get("contract_version") != "dq-dev632-atomic-publication-probe-v1" or document.get("uid") != uid or document.get("gid") != gid or document.get("payload") != "create-write-fsync-rename-read-cleanup" or temporaries:
            raise SystemExit(f"seam divergente: {path.name}")
        seam_records.append({"path": path.name, "sha256": sha(path), "source_directory": str(directory), "directory_mode": oct(directory.stat().st_mode & 0o777), "readback_verified": True, "temporaries_after": temporaries})
    if len(seam_records) != 6:
        raise SystemExit("número de seams divergente")
    historical_after = {"attempt_sha256": sha(args.historical_run / "attempt.json"), "supervisor_sha256": sha(args.historical_run / "supervisor.json"), "result_sha256": sha(args.historical_result / "result.json"), "manifest_sha256": sha(args.historical_result / "manifest.json"), "root_mode": oct(args.historical_run.stat().st_mode & 0o777), "qwen_dir_mode": oct((args.historical_run / "qwen-text").stat().st_mode & 0o777)}
    if historical_after != plan["historical_before"]:
        raise SystemExit("artefactos históricos modificados")
    execution_destinations = {name: {"path": str(args.run_root / name), "entries": sorted(path.name for path in (args.run_root / name).iterdir() if path.name != "package" and path.name != "worker")} for name in ("qwen-text", "ct2l", "visual", "supervisor", "blind-review")}
    if any(value["entries"] for value in execution_destinations.values()) or (args.run_root / "attempt.json").exists():
        raise SystemExit("raíz recovery contiene outputs de ejecución")
    if authorization.get("approved") is not False or authorization.get("gpu_authorized") is not False or authorization.get("maximum_calls") != 0 or authorization.get("maximum_model_loads") != 0:
        raise SystemExit("solicitud recovery no permanece pending")
    manifest = {"schema_version": "1.0", "contract_version": "dq-dev632-qwen-publication-recovery-final-v1", "decision": "QWEN_TEXT_PUBLICATION_RECOVERY_READY_FOR_AUTHORIZATION", "plan_sha256": sha(args.artifact_root / "plan.json"), "authorization_request_sha256": sha(args.artifact_root / "authorization.request.json"), "atomic_runtime_sha256": sha(ROOT / "src/tfg_phase0/atomic_output_runtime.py"), "probe_sha256": sha(ROOT / "scripts/probe_dq_dev632_atomic_output.py"), "recovery_supervisor_sha256": sha(ROOT / "scripts/run_dq_dev632_h28_e0_recovery.py"), "permissions": permissions, "docker_seams": seam_records, "execution_destinations": execution_destinations, "historical_after": historical_after, "historical_unchanged": True, "container_user": f"{uid}:{gid}", "directory_mode": "0o750", "world_writable": False, "approved": False, "gpu_authorized": False, "maximum_calls": 0, "maximum_model_loads": 0, "previous_qwen_call_consumed": True, "previous_authorization_sha256": plan["consumed_authorization_sha256"], "attempt_created": False, "subprocess_started_for_models": False, "models_loaded": 0, "physical_inferences": 0, "ct2l_calls": 0, "qwen3_vl_calls": 0, "human_answers": 0, "e1_executed": False, "ground_truth_used": False, "h38_h61_opened": False, "next_action_requires_explicit_independent_authorization": True}
    finalize_public_json_atomic(output_path=output, document=manifest)
    print(json.dumps({"decision": manifest["decision"], "manifest_sha256": sha(output), "seams": len(seam_records)}, sort_keys=True)); return 0


if __name__ == "__main__": raise SystemExit(main())
