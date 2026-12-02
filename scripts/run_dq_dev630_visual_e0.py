#!/usr/bin/env python3
"""Supervisor futuro H28/E0; DQ-DEV.6.30 solo permite validar el plan."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("validate-plan-only", "execute"), required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--resource-preflight", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    plan, authorization, preflight = (json.loads(path.read_text()) for path in (args.plan, args.authorization, args.resource_preflight))
    if plan.get("contract_version") != "dq-dev630-freetext-v8-e0-plan-v1" or authorization.get("plan_sha256") != sha(args.plan) or preflight.get("status") != "PASS" or preflight.get("gate", {}).get("passed") is not True or preflight.get("compute_processes_before") != []:
        raise SystemExit("plan/autorización/preflight DQ-DEV.6.30 incompatible")
    if args.output_root.exists(): raise SystemExit("output E0 ya existe")
    if args.mode == "execute":
        required = {"status": "OPERATOR_AUTHORIZED", "approved": True, "gpu_authorized": True, "query_id": "H28", "stage": "E0", "maximum_calls": 3, "maximum_model_loads": 3, "automatic_retries": 0, "fallback_permitted": False, "human_answers_permitted": False, "e1_permitted": False}
        if any(authorization.get(key) != value for key, value in required.items()): raise SystemExit("DQ-DEV.6.30 no contiene autorización efectiva de ejecución")
        raise SystemExit("ejecución requiere supervisor autorizado posterior ligado a esta identidad; DQ-DEV.6.30 no la implementa")
    if authorization.get("approved") is not False or authorization.get("gpu_authorized") is not False or authorization.get("maximum_calls") != 0 or authorization.get("maximum_model_loads") != 0:
        raise SystemExit("validate-plan requiere autorización pending de presupuesto cero")
    print(json.dumps({"status": "DQ_DEV630_PLAN_VALIDATION_PASS", "query_id": plan["query_id"], "stage": plan["stage"], "subprocess_started": False, "models_loaded": 0, "physical_inferences": 0, "authorization_consumed": False, "output_created": False}, sort_keys=True))
    return 0


if __name__ == "__main__": raise SystemExit(main())
