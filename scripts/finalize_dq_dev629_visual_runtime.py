#!/usr/bin/env python3
"""Cierra DQ-DEV.6.29 enlazando perfil y validate-only sin autorizar ejecución."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--validation-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): raise SystemExit("cierre DQ-DEV.6.29 existente")
    preparation = json.loads((args.runtime_root / "manifest.json").read_text())
    validation = json.loads((args.validation_root / "validation.json").read_text())
    authorization = json.loads((args.runtime_root / "authorization.request.json").read_text())
    if preparation.get("decision") != "VISUAL_V8_RUNTIME_READY_FOR_AUTHORIZATION" or validation.get("status") != "PASS": raise SystemExit("preparación/validación DQ-DEV.6.29 incompatible")
    if authorization.get("approved") is not False or authorization.get("gpu_authorized") is not False or authorization.get("maximum_calls") != 0 or authorization.get("maximum_model_loads") != 0: raise SystemExit("solicitud DQ-DEV.6.29 no permanece pending")
    document = {"schema_version": "1.0", "contract_version": "dq-dev629-visual-v8-runtime-final-manifest-v2", "decision": "VISUAL_V8_RUNTIME_READY_FOR_AUTHORIZATION", "preparation_manifest_sha256": sha(args.runtime_root / "manifest.json"), "runtime_profile_sha256": sha(args.runtime_root / "runtime-profile.json"), "evidence_catalogue_sha256": sha(args.runtime_root / "evidence-catalogue.json"), "coverage_sha256": sha(args.runtime_root / "coverage.json"), "authorization_request_sha256": sha(args.runtime_root / "authorization.request.json"), "validation_sha256": sha(args.validation_root / "validation.json"), "builder_invoker_sha256": sha(ROOT / "src/tfg_phase0/visual_question_runtime_v8.py"), "question_policy_port_sha256": sha(ROOT / "src/tfg_phase0/question_policy.py"), "freetext_core_sha256": sha(ROOT / "src/tfg_phase0/dialogue_freetext_v1.py"), "worker_v10_sha256": sha(ROOT / "scripts/qwen3_vl_visual_question_worker_v10.py"), "support_v10_sha256": sha(ROOT / "research/dialoguevpr_visual_worker_v10.py"), "policy_v8_sha256": sha(ROOT / "research/dialoguevpr_visual_grounding_v8.py"), "approved": False, "gpu_authorized": False, "maximum_calls": 0, "maximum_model_loads": 0, "runtime_activated": False, "legacy_selector_remains_default": True, "gpu_inferences": 0, "qwen_text_real_calls": 0, "ct2l_real_calls": 0, "ground_truth_used": False, "h38_h61_opened": False, "e1_executed": False, "next_action_requires_explicit_authorization": True}
    finalize_public_json_atomic(output_path=args.output, document=document)
    print(json.dumps({"decision": document["decision"], "manifest_sha256": sha(args.output)}, sort_keys=True))
    return 0


if __name__ == "__main__": raise SystemExit(main())
