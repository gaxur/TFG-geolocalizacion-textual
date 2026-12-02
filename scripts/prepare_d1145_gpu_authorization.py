#!/usr/bin/env python3
"""Crea autorización D114.5 separada desde request D114.4; no ejecuta GPU."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--cache-preflight", type=Path, required=True)
    parser.add_argument("--cache-policy", type=Path, required=True)
    parser.add_argument("--base-worker", type=Path, required=True)
    parser.add_argument("--cache-wrapper", type=Path, required=True)
    parser.add_argument("--supervisor", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("autorización D114.5 ya existe")
    root = Path(__file__).resolve().parents[1]
    request = json.loads(args.request.read_text())
    fixture = json.loads(args.fixture.read_text())
    preflight = json.loads(args.cache_preflight.read_text())
    if request["status"] != "pending_explicit_authorization" or request["approved"] or request["gpu_authorized"]:
        raise ValueError("request D114.4 no está pendiente e inmutable")
    expected = request["identity"]
    checks = {
        "d1143_fixture_sha256": sha(args.fixture),
        "d1143_base_worker_sha256": sha(args.base_worker),
        "d1144_cache_policy_sha256": sha(args.cache_policy),
        "d1144_cache_preflight_sha256": sha(args.cache_preflight),
        "d1144_wrapper_sha256": sha(args.cache_wrapper),
        "d114_contract_sha256": sha(root / "research/automatic_quality_contract_d114.py"),
        "d114_schema_sha256": sha(root / "schemas/automatic_quality_observation_d114.schema.json"),
        "d114_policy_sha256": sha(root / "config/automatic_quality_gate_d114_v1.json"),
    }
    if any(expected[key] != value for key, value in checks.items()) or preflight["preflight_id"] != expected["d1144_cache_preflight_id"]:
        raise ValueError("identidad D114.4 incompatible")
    if fixture["view_count"] != 62 or len(fixture["views"]) != 62 or any(fixture["privacy"].values()):
        raise ValueError("fixture 62 incompatible")
    components = {
        "request_sha256": sha(args.request),
        "sample_manifest_sha256": request["sample"]["sample_manifest_sha256"],
        "human_commit_sha256": request["sample"]["human_commit_sha256"],
        "policy_sha256": checks["d114_policy_sha256"],
        "schema_sha256": checks["d114_schema_sha256"],
        "contract_sha256": checks["d114_contract_sha256"],
        "worker_core_sha256": sha(root / "research/automatic_quality_worker_d114.py"),
        "worker_sha256": checks["d1143_base_worker_sha256"],
        "wrapper_sha256": checks["d1144_wrapper_sha256"],
        "xgrammar_sha256": sha(root / "src/tfg_phase0/xgrammar_guidance.py"),
        "fixture_sha256": checks["d1143_fixture_sha256"],
        "d1142_run_sha256": sha(Path("/tmp/opencode/d1142-quality-gpu-execution-v1/run/run.json")),
        "d1142_commit_sha256": sha(Path("/tmp/opencode/d1142-quality-gpu-execution-v1/run/commit.json")),
    }
    authorization = {
        "schema_version": "1.0",
        "contract_version": "d1145-quality-gpu-authorization-v1",
        "authorization_id": "",
        "status": "OPERATOR_AUTHORIZED",
        "approved": True,
        "gpu_authorized": True,
        "authorization_origin": "explicit_user_message_d1145_62_inferences",
        "request_sha256": sha(args.request),
        "request_remains_unmodified_pending": True,
        "supervisor_sha256": sha(args.supervisor),
        "components": components,
        "runtime_overlays": {
            "request_source_sha256": sha(args.request),
            "request_target": "/workspace/config/d1143_quality_validation_gpu.request.json",
            "wrapper_source_sha256": sha(args.cache_wrapper),
            "wrapper_target": "/workspace/scripts/run_d1143_xgrammar_quality_gpu_worker.py",
            "read_only": True
        },
        "cache_runtime": request["cache_runtime"],
        "cache_preflight_id": preflight["preflight_id"],
        "cache_preflight_sha256": sha(args.cache_preflight),
        "model": {"model_id": expected["model_id"], "revision": expected["revision"], "dtype": "bfloat16", "attention": "sdpa", "local_files_only": True},
        "generation": {"engine": "xgrammar", "do_sample": False, "maximum_new_tokens": 96, "maximum_model_loads": 1, "maximum_inferences": 62, "maximum_calls_per_image": 1, "retries": 0},
        "limits": {"maximum_model_loads": 1, "maximum_inferences": 62, "maximum_calls_per_image": 1, "retries": 0, "maximum_wall_seconds": 600, "stop_after_more_than_errors_in_first_five": 2},
        "constraints": request["constraints"],
        "output_root_must_not_exist": True,
    }
    authorization["authorization_id"] = "d1145-authorization-sha256-" + hashlib.sha256(canonical({key: value for key, value in authorization.items() if key != "authorization_id"})).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(json.dumps(authorization, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n")
    print(json.dumps({"authorization_id": authorization["authorization_id"], "authorization_sha256": sha(args.output), "fixture_views": 62}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
