#!/usr/bin/env python3
"""Worker genérico DQ-Pilot one-shot; validate-only no importa Torch/CUDA."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dq_pilot_gb10_runtime_v1 import (  # noqa: E402
    DQPilotRuntime,
    DQPilotRuntimeError,
    LinuxGB10ResourceProbe,
    RuntimePolicy,
    TransformersGB10Backend,
    load_and_validate_request,
    validate_authorization,
)
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--configuration", type=Path, required=True)
    parser.add_argument("--panel", type=Path, required=True)
    parser.add_argument("--ranking", type=Path, required=True)
    parser.add_argument("--preflight", type=Path, required=True)
    parser.add_argument("--checkpoint-root", type=Path, required=True)
    parser.add_argument("--outcome-schema", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--validate-only", action="store_true")
    args = parser.parse_args()

    request, request_sha = load_and_validate_request(args.request)
    if args.runtime.read_bytes() != args.configuration.read_bytes():
        raise SystemExit("runtime/configuration no son byte-idénticos")
    runtime_spec = load_runtime_manifest(args.runtime)
    authorization = json.loads(args.authorization.read_text(encoding="utf-8"))
    identities = {
        "runtime_sha256": sha(args.runtime),
        "runtime_implementation_sha256": sha(ROOT / "research/dq_pilot_gb10_runtime_v1.py"),
        "checkpoint_manifest_sha256": sha(args.checkpoint_root / "atlas-checkpoint-manifest.json"),
        "worker_sha256": sha(Path(__file__)),
        "execution_supervisor_sha256": authorization.get("execution_supervisor_sha256"),
        "panel_artifact_sha256": sha(args.panel),
        "ranking_artifact_sha256": sha(args.ranking),
        "configuration_sha256": sha(args.configuration),
        "preflight_sha256": sha(args.preflight),
    }
    validate_authorization(
        authorization,
        request_sha256=request_sha,
        runtime_sha256=identities["runtime_sha256"],
        runtime_implementation_sha256=identities["runtime_implementation_sha256"],
        checkpoint_manifest_sha256=identities["checkpoint_manifest_sha256"],
        worker_sha256=identities["worker_sha256"],
        execution_supervisor_sha256=identities["execution_supervisor_sha256"],
        panel_artifact_sha256=identities["panel_artifact_sha256"],
        ranking_artifact_sha256=identities["ranking_artifact_sha256"],
        configuration_sha256=identities["configuration_sha256"],
        preflight_sha256=identities["preflight_sha256"],
        source_panel_sha256=request["source_panel_sha256"],
        source_ranking_sha256=request["source_ranking_sha256"],
        output_root=str(args.output_root),
        mode="one_shot",
        require_approved=not args.validate_only,
    )
    if args.output_root.exists():
        raise SystemExit("output-root preexistente")
    if args.validate_only:
        print(json.dumps({"status": "DQ_PILOT14_STATIC_VALIDATION_PASS", "query_id": request["query_id"], "round_index": request["round_index"], "model_loads": 0, "generate_calls": 0, "gpu_used": False, "inferences": 0}, sort_keys=True))
        return 0

    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    outcome_schema = json.loads(args.outcome_schema.read_text(encoding="utf-8"))
    backend = TransformersGB10Backend(model_root=args.checkpoint_root, runtime_manifest=runtime_spec)
    runtime = DQPilotRuntime(backend=backend, probe=LinuxGB10ResourceProbe(disk_path=args.output_root.parent), policy=RuntimePolicy(mode="one_shot"), outcome_schema=outcome_schema)
    try:
        runtime.execute(request_path=args.request, authorization=authorization, operation_root=args.output_root, identities=identities)
    except DQPilotRuntimeError as error:
        print(json.dumps({"status": "DQ_PILOT14_WORKER_FAILED", "code": error.code, "stage": error.stage}, sort_keys=True), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
