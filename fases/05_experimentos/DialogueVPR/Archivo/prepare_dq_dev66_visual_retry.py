#!/usr/bin/env python3
"""Materializa DQ-DEV.6.6 conservando byte-exactos los inputs científicos."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SEMANTIC = ("aliases.json", "cache-manifest.json", "context.json", "decision-schema.json", "panel.json", "request.json")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_sha(path: Path) -> str:
    rows = [{"path": item.relative_to(path).as_posix(), "sha256": sha(item)}
            for item in sorted(candidate for candidate in path.rglob("*") if candidate.is_file())]
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def write(path: Path, document: dict) -> None:
    path.write_text(json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--xgrammar-site", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output de preparación ya existe")
    args.output_root.mkdir(parents=True)
    for name in SEMANTIC:
        shutil.copyfile(args.source_root / name, args.output_root / name)
    old = json.loads((args.source_root / "profile.json").read_text())
    profile = {**old, "profile_id": "dq-dev66-h26-visual-triton-cache-v1",
               "launcher_sha256": sha(ROOT / "scripts/run_dq_dev66_visual_docker.py"),
               "container_supervisor_sha256": sha(ROOT / "scripts/run_dq_dev66_visual_container.py"),
               "cache_policy_sha256": sha(ROOT / "config/dq_dev66_triton_cache_policy.json"),
               "xgrammar_read_only_mounts": {name: tree_sha(args.xgrammar_site / name) for name in
                                              ("xgrammar", "xgrammar-0.2.1.dist-info", "tvm_ffi", "apache_tvm_ffi-0.1.9.dist-info")},
               "runtime": {"image": "crosstext2loc-gb10:f511", "image_id": "sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72",
                           "network": False, "root_read_only": True, "resources_read_only": True,
                           "output_writable": True, "capabilities_dropped": "ALL"}}
    write(args.output_root / "profile.json", profile)
    request = {"schema_version": "1.0", "contract_version": "dq-dev66-visual-pilot-authorization-request-v1",
               "status": "PENDING_OPERATOR_AUTHORIZATION", "approved": False, "gpu_authorized": False,
               "profile_sha256": sha(args.output_root / "profile.json"), "request_sha256": sha(args.output_root / "request.json"),
               "launcher_sha256": profile["launcher_sha256"], "container_supervisor_sha256": profile["container_supervisor_sha256"],
               "cache_policy_sha256": profile["cache_policy_sha256"], "maximum_calls": 1, "automatic_retries": 0}
    write(args.output_root / "authorization.request.json", request)
    source_plan = json.loads((args.source_root / "plan.json").read_text())
    plan = {**source_plan, "contract_version": "dq-dev66-h26-visual-triton-cache-plan-v1",
            "status": "PREPARED_NOT_AUTHORIZED", "inferences_executed": 0,
            "runtime_correction": {"cause": "triton_shared_object_blocked_by_noexec_tmp",
                                   "launcher_sha256": profile["launcher_sha256"],
                                   "container_supervisor_sha256": profile["container_supervisor_sha256"],
                                   "cache_policy_sha256": profile["cache_policy_sha256"]},
            "artifacts": {name: sha(args.output_root / name) for name in (*SEMANTIC, "profile.json", "authorization.request.json")}}
    write(args.output_root / "plan.json", plan)
    print(json.dumps({"status": "PREPARED_NOT_AUTHORIZED", "plan_sha256": sha(args.output_root / "plan.json"),
                      "profile_sha256": sha(args.output_root / "profile.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
