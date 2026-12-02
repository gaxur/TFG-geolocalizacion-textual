#!/usr/bin/env python3
"""Materializa integración CPU V8 y protocolo futuro bloqueado por cohorte."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.dialoguevpr_visual_grounding_v8 import POLICY_ID, POLICY_VERSION, PROMPT_VERSION, build_prompt_v8
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

COPY = ("context.json", "aliases.json", "decision-schema.json", "cache-manifest.json")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, document: dict) -> None:
    finalize_public_json_atomic(output_path=path, document=document)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output DQ-DEV.6.27 existente")
    args.output_root.mkdir(parents=True)
    for name in COPY:
        shutil.copyfile(args.source_root / name, args.output_root / name)
    context = json.loads((args.output_root / "context.json").read_text())
    aliases = json.loads((args.output_root / "aliases.json").read_text())
    source_request = json.loads((args.source_root / "request.json").read_text())
    prompt = build_prompt_v8(context, aliases)
    request = {**source_request, "contract_version": "dialoguevpr-qwen3-vl-question-request-v8", "policy_id": POLICY_ID, "policy_version": POLICY_VERSION, "prompt_version": PROMPT_VERSION, "prompt": prompt, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()}
    request["request_id"] = "dialoguevpr-visual-v8-integration-sha256-" + hashlib.sha256(json.dumps({key: value for key, value in request.items() if key != "request_id"}, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    write(args.output_root / "request.json", request)
    source_profile = json.loads((args.source_root / "profile.json").read_text())
    profile = {
        **source_profile,
        "contract_version": "dialoguevpr-qwen3-vl-visual-profile-v10",
        "profile_id": "dq-dev627-v8-integration-only-h28",
        "policy_id": POLICY_ID,
        "policy_version": POLICY_VERSION,
        "request_sha256": sha(args.output_root / "request.json"),
        "context_sha256": sha(args.output_root / "context.json"),
        "aliases_sha256": sha(args.output_root / "aliases.json"),
        "schema_sha256": sha(args.output_root / "decision-schema.json"),
        "cache_manifest_sha256": sha(args.output_root / "cache-manifest.json"),
        "worker_sha256": sha(ROOT / "scripts/qwen3_vl_visual_question_worker_v10.py"),
        "worker_support_sha256": sha(ROOT / "research/dialoguevpr_visual_worker_v10.py"),
        "grounding_policy_sha256": sha(ROOT / "research/dialoguevpr_visual_grounding_v8.py"),
        "contract_policy_sha256": sha(ROOT / "research/dialoguevpr_visual_contract_v6.py"),
        "policy_module_sha256": sha(ROOT / "research/dialoguevpr_qwen3_vl_visual_questions_v1.py"),
        "evidence_module_sha256": sha(ROOT / "research/dialoguevpr_visual_evidence_v1.py"),
        "approved": False,
        "gpu_inference_permitted": False,
        "integration_only_not_evaluation": True,
    }
    profile.pop("answerability_policy_sha256", None)
    write(args.output_root / "profile.json", profile)
    authorization = {"schema_version": "1.0", "contract_version": "dq-dev627-v8-authorization-request-v1", "status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False, "profile_sha256": sha(args.output_root / "profile.json"), "request_sha256": sha(args.output_root / "request.json"), "maximum_calls": 0, "maximum_model_loads": 0, "automatic_retries": 0, "fallback_permitted": False, "integration_only_not_evaluation": True}
    write(args.output_root / "authorization.request.json", authorization)
    protocol = {
        "schema_version": "1.0",
        "contract_version": "dq-dev627-v8-independent-evaluation-protocol-v1",
        "status": "BLOCKED_NO_UNUSED_DEVELOPMENT_COHORT",
        "policy_sha256": profile["grounding_policy_sha256"],
        "worker_sha256": profile["worker_sha256"],
        "worker_support_sha256": profile["worker_support_sha256"],
        "contract_policy_sha256": profile["contract_policy_sha256"],
        "selection_must_precede_inference": True,
        "selection_criteria": ["new_development_query_not_H26_H37", "frozen_exhaustive_ranking_without_gt", "at_least_two_distinct_cached_proxy_images", "eligible_geometry_and_distinct_sequences", "selection_without_pixels_or_model_outputs", "no_prior_use_for_v8_rule_design"],
        "required_metrics": ["ask", "stop", "abstain", "technical_failure", "automatic_rejection", "perceptual_approval", "perceptual_rejection", "grounding", "observability", "contestability", "discriminative_utility", "temporal_stability", "spatial_relation_safety"],
        "required_blind_review": True,
        "budget": {"calls_per_query": 1, "automatic_retries": 0, "fallback": False, "batching": False, "maximum_new_tokens": 512},
        "prohibited_sets": ["H26", "H27", "H28_H37", "H38_H61"],
        "prohibitions": ["ground_truth", "reference_images", "E1", "DQ_Pilot", "qwen_text", "prompt_tuning_after_results", "automatic_retry"],
        "available_independent_query_ids": [],
        "decision_required": "acquire_or_authorize_new_development_material_without_opening_H38_H61",
        "inferences_executed": 0,
    }
    write(args.output_root / "future-evaluation-protocol.json", protocol)
    manifest = {"schema_version": "1.0", "contract_version": "dq-dev627-v8-integration-manifest-v1", "decision": "VISUAL_V8_BLOCKED_BY_COHORT", "integration_fixture": "H28_REUSED_FOR_VALIDATE_ONLY_NOT_EVALUATION", "source_profile_sha256": sha(args.source_root / "profile.json"), "prompt_v8_sha256": request["prompt_sha256"], "artifacts": {name: sha(args.output_root / name) for name in (*COPY, "request.json", "profile.json", "authorization.request.json", "future-evaluation-protocol.json")}, "historical_artifacts_modified": False, "gpu_inferences": 0, "ct2l_calls": 0, "qwen_text_calls": 0, "e1_executed": False}
    write(args.output_root / "manifest.json", manifest)
    print(json.dumps({"decision": manifest["decision"], "manifest_sha256": sha(args.output_root / "manifest.json"), "profile_sha256": sha(args.output_root / "profile.json"), "request_sha256": sha(args.output_root / "request.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
