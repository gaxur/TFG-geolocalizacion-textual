#!/usr/bin/env python3
"""Prepara H27/V9d con contrato perceptual v2, sin ejecutar GPU."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_ID, MODEL_REVISION, MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_v9d import POLICY_ID, POLICY_VERSION, PROMPT_VERSION, generation_schema, perception_prompt_v9d, perception_schema_v9d
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

ROOT = Path(__file__).resolve().parents[4]


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, document: dict) -> None:
    finalize_public_json_atomic(output_path=path, document=document)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--v9c-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output H27/V9d preexistente")
    source = json.loads((args.v9c_root / "manifest.json").read_text())
    host = json.loads((args.v9c_root / "host-associations.json").read_text())
    if source.get("status") != "PREPARED_NOT_AUTHORIZED" or source.get("query_id") != "H27" or source.get("candidate_count") != source.get("image_count") != 2 or source.get("effective_authorized_budget") != {"model_loads": 0, "perception_inferences": 0}:
        raise SystemExit("source V9c incompatible")
    args.output_root.mkdir(parents=True)
    perception = []
    for alias in ("I1", "I2"):
        source_request = json.loads((args.v9c_root / f"{alias}.request.json").read_text())
        prompt = perception_prompt_v9d(alias)
        document = {**source_request, "contract_version": "dialoguevpr-v9d-perception-request-v2", "prompt": prompt, "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "schema": perception_schema_v9d(), "generation": {"do_sample": False, "max_new_tokens": 384, "automatic_retries": 0}}
        path = args.output_root / f"{alias}.request.json"
        write(path, document)
        perception.append({"image_alias": alias, "request_sha256": sha(path), "maximum_new_tokens": 384, "output_relative_path": f"perception/{alias}"})
    generation_template = {"schema_version": "1.0", "contract_version": "dialoguevpr-v9d-generation-template-v1", "status": "PENDING_VALIDATED_PERCEPTIONS", "policy_id": POLICY_ID, "policy_version": POLICY_VERSION, "prompt_version": PROMPT_VERSION, "model": {"model_id": MODEL_ID, "revision": MODEL_REVISION, "snapshot_sha256": MODEL_SNAPSHOT_SHA256}, "candidate_aliases": ["C1", "C2"], "schema": generation_schema(["C1", "C2"]), "generation": {"do_sample": False, "max_new_tokens": 384, "automatic_retries": 0}, "materialization": {"builder": "research.dialoguevpr_visual_v9d.build_generation_request", "requires_two_valid_perceptions": True, "requires_reliable_novel_observations_from_two_candidates": True, "host_may_stop_before_generation": True, "question_templates_used": False, "model_selects_feature_groups_alternatives_wording": True}, "forbidden_inputs": ["ground_truth", "coordinates", "candidate_ids", "image_pixels", "osm", "raw_ranking", "scores"]}
    write(args.output_root / "generation-template.json", generation_template)
    host_copy = {**host, "contract_version": "dialoguevpr-v9d-host-associations-v1", "v9d_policy_id": POLICY_ID, "generation_receives_candidate_aliases_only": True, "generation_receives_scores": False, "generation_receives_image_pixels": False}
    write(args.output_root / "host-associations.json", host_copy)
    identities = {"v9c_policy_sha256": sha(ROOT / "research/dialoguevpr_visual_v9c.py"), "v9d_policy_sha256": sha(ROOT / "research/dialoguevpr_visual_v9d.py"), "v9d_adapter_sha256": sha(ROOT / "fases/05_experimentos/DialogueVPR/question_policy_v9d.py"), "v9c_builder_sha256": sha(ROOT / "fases/05_experimentos/DialogueVPR/visual_question_runtime_v9c.py"), "v8_sha256": sha(ROOT / "research/dialoguevpr_visual_grounding_v8.py"), "v9a_sha256": sha(ROOT / "research/dialoguevpr_visual_v9a.py"), "v9b_sha256": sha(ROOT / "research/dialoguevpr_visual_v9b.py"), "worker_v10_sha256": sha(ROOT / "scripts/qwen3_vl_visual_question_worker_v10.py"), "worker_v11_sha256": sha(ROOT / "scripts/qwen3_vl_visual_question_worker_v11.py"), "worker_v12_sha256": sha(ROOT / "scripts/qwen3_vl_visual_question_worker_v12.py")}
    budget = {"maximum_model_loads": 1, "maximum_physical_inferences": 3, "maximum_perception_inferences": 2, "maximum_generation_inferences": 1, "maximum_perception_tokens_each": 384, "maximum_generation_tokens": 384, "maximum_total_new_tokens": 1152, "automatic_retries": 0, "fallback": False, "batching": False}
    manifest = {"schema_version": "1.0", "contract_version": "dq-dev655-h27-v9d-campaign-preparation-v2", "status": "PREPARED_NOT_AUTHORIZED", "query_id": "H27", "scientific_classification": "historical_development_exploratory", "source_v9c_manifest_sha256": sha(args.v9c_root / "manifest.json"), "host_associations_sha256": sha(args.output_root / "host-associations.json"), "perception_requests": perception, "generation_template_sha256": sha(args.output_root / "generation-template.json"), "model": generation_template["model"], "policy": {"policy_id": POLICY_ID, "version": POLICY_VERSION, "prompt_version": PROMPT_VERSION, "perception_contract": "v9d-perception-v2"}, "execution_order": ["perception:I1", "perception:I2", "host:filter_compare", "generation:question_if_eligible"], "budget": budget, "effective_authorized_budget": {"model_loads": 0, "physical_inferences": 0}, "host_stop_before_generation_permitted": True, "question_generation": {"owner": "Qwen3-VL-8B", "templates_permitted": False, "host_validation_required": True, "perceptual_review_required": True}, "integration": {"question_policy_port": "VisualV9dQuestionPolicyAdapter", "default_enabled": False, "ct2l_full_reserve": 253, "human_answers_simulated": False}, "identities": identities, "ground_truth_used": False, "h28_used": False, "h38_h61_opened": False, "i01_i20_used": False}
    write(args.output_root / "manifest.json", manifest)
    authorization = {"schema_version": "1.0", "contract_version": "dq-dev655-h27-v9d-gpu-request-v1", "status": "PENDING_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False, "manifest_sha256": sha(args.output_root / "manifest.json"), "query_id": "H27", "effective_budget": {"model_loads": 0, "physical_inferences": 0}, "proposed_budget_not_authorized": budget, "constraints": {"ground_truth_permitted": False, "h28_permitted": False, "h38_h61_permitted": False, "i01_i20_permitted": False, "ct2l_permitted": False, "human_answers_permitted": False, "reranker_permitted": False, "network_permitted": False, "downloads_permitted": False}}
    write(args.output_root / "authorization.request.json", authorization)
    print(json.dumps({"status": manifest["status"], "sha256": sha(args.output_root / "manifest.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
