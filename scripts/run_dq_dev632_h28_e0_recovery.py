#!/usr/bin/env python3
"""Supervisor prospectivo con UID/GID alineados; ejecución no autorizada."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import run_dq_dev631_h28_e0 as previous
from src.tfg_phase0.atomic_output_runtime import validate_owner_mode


def with_user(command: list[str], uid: int, gid: int) -> list[str]:
    if command[:3] != ["docker", "run", "--rm"]:
        raise ValueError("comando Docker inesperado")
    return [*command[:3], "--user", f"{uid}:{gid}", *command[3:]]


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--mode", choices=("dry-run", "execute"), required=True); parser.add_argument("--plan", type=Path, required=True); parser.add_argument("--authorization-request", type=Path, required=True); parser.add_argument("--output-root", type=Path, required=True); parser.add_argument("--qwen-model", type=Path, required=True); parser.add_argument("--visual-model", type=Path, required=True); parser.add_argument("--project-resources", type=Path, required=True); parser.add_argument("--clip-weights", type=Path, required=True); parser.add_argument("--cache-root", type=Path, required=True); parser.add_argument("--xgrammar-site", type=Path, required=True); args = parser.parse_args()
    authorization = json.loads(args.authorization_request.read_text()); plan = json.loads(args.plan.read_text())
    if args.mode == "execute":
        raise SystemExit("DQ-DEV.6.32 no autoriza inferencias; requiere autorización posterior")
    if authorization.get("approved") is not False or authorization.get("gpu_authorized") is not False or authorization.get("maximum_calls") != 0 or authorization.get("maximum_model_loads") != 0:
        raise SystemExit("solicitud recovery no permanece pending")
    uid, gid = plan["correction"]["owner_uid"], plan["correction"]["owner_gid"]
    validate_owner_mode(args.output_root, uid=uid, gid=gid, mode=0o750)
    for relative in ("qwen-text", "ct2l", "visual", "supervisor", "blind-review"):
        validate_owner_mode(args.output_root / relative, uid=uid, gid=gid, mode=0o750)
    proxy = type("Args", (), vars(args))()
    qwen = with_user(previous.qwen_command(proxy, args.output_root / "qwen-text/request.json", args.output_root / "qwen-text/compiled-query.json"), uid, gid)
    ct2l = with_user(previous.ct2l_command(proxy, args.output_root / "ct2l/request.json", args.output_root / "ct2l/ranking.json"), uid, gid)
    visual = with_user(previous.visual_command(proxy, args.output_root / "visual/package", args.output_root / "visual/authorization.approved.json", args.output_root / "visual"), uid, gid)
    print(json.dumps({"status": "DQ_DEV632_RECOVERY_DRY_RUN_PASS", "uid": uid, "gid": gid, "directory_mode": "0o750", "commands": {"qwen": qwen, "ct2l": ct2l, "visual": visual}, "authorization_consumed": False, "subprocess_started": False, "models_loaded": 0, "physical_inferences": 0}, sort_keys=True)); return 0


if __name__ == "__main__": raise SystemExit(main())
