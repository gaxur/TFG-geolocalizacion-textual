#!/usr/bin/env python3
"""Valida E0 FreeText-v1 hasta Worker V10 validate-only, sin modelos reales."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.dialogue_freetext_v1 import FreeTextDialogueExecutor
from src.tfg_phase0.question_policy import VisualV8QuestionPolicyAdapter
from src.tfg_phase0.visual_question_runtime_v8 import VisualContextBuilderV8, WorkerV10Invoker, canonical, sha
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic


class FixtureQwen:
    def __init__(self): self.calls = []
    def transform(self, *, stage, transcript, prompt):
        self.calls.append({"stage": stage, "transcript_sha256": hashlib.sha256(transcript.encode()).hexdigest(), "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()})
        text = f"fixture en_cartographic {stage}"
        return {"text": text, "text_sha256": hashlib.sha256(text.encode()).hexdigest(), "raw_output": text, "real_model_inference": False, "fixture": True}


class FrozenRankingRetriever:
    def __init__(self, ranking): self.ranking, self.calls = ranking, []
    def retrieve(self, *, stage, query_id, text):
        self.calls.append({"stage": stage, "query_id": query_id, "text_sha256": hashlib.sha256(text.encode()).hexdigest()})
        return json.loads(json.dumps(self.ranking))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-root", type=Path, required=True)
    parser.add_argument("--ranking", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists(): raise SystemExit("output validate-only DQ-DEV.6.29 existente")
    args.output_root.mkdir(parents=True)
    profile = json.loads((args.runtime_root / "runtime-profile.json").read_text())
    catalogue = json.loads((args.runtime_root / "evidence-catalogue.json").read_text())
    features = json.loads((args.runtime_root / "f3-features.json").read_text())["features_by_candidate"]
    ranking = json.loads(args.ranking.read_text())
    ranking["query_id"] = "H28-integration-fixture"
    qwen, retriever = FixtureQwen(), FrozenRankingRetriever(ranking)
    builder = VisualContextBuilderV8(evidence_catalogue=catalogue, cache_root=args.cache_root, f3_features=features, maximum_candidates=profile["selection_policy"]["maximum_candidates"])
    invoker = WorkerV10Invoker(runtime_profile=profile, worker=ROOT / "scripts/qwen3_vl_visual_question_worker_v10.py", authorized_images=args.cache_root, model_root=args.model_root, package_root=args.output_root / "rounds")
    policy = VisualV8QuestionPolicyAdapter(identity={"policy_id": profile["policy"]["id"], "policy_sha256": profile["policy"]["sha256"], "worker_id": profile["worker"]["id"], "worker_sha256": profile["worker"]["sha256"], "runtime_profile_sha256": sha(args.runtime_root / "runtime-profile.json")}, context_builder=builder, invoke=invoker)
    state = FreeTextDialogueExecutor(qwen=qwen, retriever=retriever, question_policy=policy).start(query_id="H28-integration-fixture", description="Fixture técnica DQ-DEV.6.29; no es una evaluación ni una inferencia real.")
    decision = state["question_policy_decisions"][0]
    if state["status"] != "completed" or decision["action"] != "ABSTAIN" or decision["reason"] != "VALIDATE_ONLY_NO_MODEL_DECISION" or len(state["stages"][0]["ranking"]["results"]) != 253:
        raise SystemExit("validate-only FreeText/V8 divergente")
    package = args.output_root / "rounds/E0"
    if (package / "worker-output-must-not-exist").exists(): raise SystemExit("validate-only creó output de worker")
    report = {"schema_version": "1.0", "contract_version": "dq-dev629-visual-v8-runtime-validation-v1", "status": "PASS", "scope": "E0_freetext_fixture_to_real_worker_v10_validate_only", "runtime_profile_sha256": sha(args.runtime_root / "runtime-profile.json"), "ranking_fixture_sha256": sha(args.ranking), "state_sha256": hashlib.sha256(canonical(state)).hexdigest(), "qwen_fixture_calls": len(qwen.calls), "ct2l_fixture_calls": len(retriever.calls), "visual_validate_calls": 1, "question_policy_action": decision["action"], "question_policy_reason": decision["reason"], "full_ranking_candidates": len(state["stages"][0]["ranking"]["results"]), "selected_visual_candidates": json.loads((package / "selection-audit.json").read_text())["coverage"]["selected"], "missing_visual_coverage": json.loads((package / "selection-audit.json").read_text())["coverage"]["missing_visual_coverage"], "worker_profile_sha256": sha(package / "profile.json"), "worker_request_sha256": sha(package / "request.json"), "selection_audit_sha256": sha(package / "selection-audit.json"), "authorization_request_sha256": sha(package / "authorization.request.json"), "gpu_used": False, "models_loaded": 0, "physical_inferences": 0, "generated_tokens": 0, "output_created": False, "authorization_consumed": False, "limitations": ["H28_ranking_reused_as_integration_fixture_only", "qwen_text_is_fixture", "ct2l_is_frozen_fixture", "validate_only_has_no_model_decision", "E0_E3_full_loop_covered_separately_by_CPU_fake_tests"]}
    finalize_public_json_atomic(output_path=args.output_root / "validation.json", document=report)
    print(json.dumps({"status": report["status"], "validation_sha256": sha(args.output_root / "validation.json")}, sort_keys=True))
    return 0


if __name__ == "__main__": raise SystemExit(main())
