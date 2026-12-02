#!/usr/bin/env python3
"""Congela perfil, catálogo y autorización pending del runtime visual V8."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.run_dq_dev66_visual_docker import tree_sha
from src.tfg_phase0.interactive_dialogue import F3EvidenceIndex
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

MODEL = {"model_id": "Qwen/Qwen3-VL-8B-Instruct", "revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b", "snapshot_sha256": "c6546ea337ab3695b5401aadbeaef9f73fb03010681bb2f3ac7c7ea67bef7abe"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def canonical(value) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def write(path: Path, document: dict) -> None:
    finalize_public_json_atomic(output_path=path, document=document)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cohort-root", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--f3-bundle", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--xgrammar-site", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output DQ-DEV.6.29 existente")
    cohort_path = args.cohort_root / "cohort.json"
    if sha(cohort_path) != "57fecb72a9074c5ec5454cbb7d032f0011daff09f27b20358d441e22599c84bc":
        raise SystemExit("cohorte visual histórica divergente")
    cohort = json.loads(cohort_path.read_text())
    f3 = F3EvidenceIndex.load_bundle(args.f3_bundle)
    args.output_root.mkdir(parents=True)
    by_candidate = {}
    coverage_by_query = []
    for query in cohort["records"]:
        candidate_ids = []
        for evidence in query["eligible_evidence"]:
            candidate_id = evidence["candidate_id"]
            candidate_ids.append(candidate_id)
            image_path = args.cache_root / "images" / f"{evidence['image_id']}.jpg"
            metadata_path = args.cache_root / "metadata" / f"{evidence['image_id']}.json"
            if not image_path.is_file() or not metadata_path.is_file() or sha(image_path) != evidence["image_sha256"]:
                raise SystemExit(f"cache visual divergente: {evidence['image_id']}")
            metadata = json.loads(metadata_path.read_text())
            candidate = {"candidate_id": candidate_id, "image_id": evidence["image_id"], "logical_path": f"images/{evidence['image_id']}.jpg", "image_sha256": evidence["image_sha256"], "size_bytes": image_path.stat().st_size, "sequence_id": evidence.get("sequence_id"), "geometry_status": evidence["association"], "ambiguity_status": "spatially_unique", "quality_score": evidence.get("quality_score"), "license": metadata.get("license"), "attribution": metadata.get("attribution"), "source_query_ids": [query["query_id"]]}
            previous = by_candidate.get(candidate_id)
            if previous is None:
                by_candidate[candidate_id] = candidate
            elif previous["image_sha256"] == candidate["image_sha256"]:
                previous["source_query_ids"] = sorted(set(previous["source_query_ids"] + [query["query_id"]]))
            else:
                choices = sorted((previous, candidate), key=lambda row: (-float(row.get("quality_score") or 0), row["image_sha256"], row["image_id"]))
                by_candidate[candidate_id] = {**choices[0], "source_query_ids": sorted(set(previous["source_query_ids"] + [query["query_id"]]))}
        coverage_by_query.append({"query_id": query["query_id"], "eligible_cached_proxies": len(candidate_ids), "distinct_candidates": len(set(candidate_ids)), "ranking_sha256": query["ranking_sha256"], "role": "development_integration_only_not_independent_confirmation"})
    records = sorted(by_candidate.values(), key=lambda row: row["candidate_id"])
    catalogue = {"schema_version": "1.0", "contract_version": "dq-dev629-visual-evidence-catalogue-v1", "catalogue_id": "", "status": "FROZEN_DEVELOPMENT_RUNTIME_INPUT", "records": records, "record_count": len(records), "source_cohort_sha256": sha(cohort_path), "source_f3_bundle_sha256": tree_sha(args.f3_bundle), "cache_root_identity": "local_mapillary_cache_not_redistributable", "selection_inputs": ["current_ct2l_rank_order", "candidate_id", "frozen_candidate_proxy_catalogue", "cache_integrity", "geometry_status", "distinct_image_sha256", "distinct_sequence_id"], "selection_prohibitions": ["ground_truth", "reference_coordinates", "historical_panel_reuse", "ranking_replacement", "candidate_removal_from_full_ranking", "vlm_outputs", "pixels_for_selection"], "ground_truth_used": False, "h38_h61_opened": False}
    catalogue["catalogue_id"] = "dq-dev629-visual-catalogue-sha256-" + digest({key: value for key, value in catalogue.items() if key != "catalogue_id"})
    catalogue["catalogue_sha256"] = digest({key: value for key, value in catalogue.items() if key != "catalogue_sha256"})
    write(args.output_root / "evidence-catalogue.json", catalogue)
    f3_features = {candidate_id: [{"feature": feature.feature, "source_refs": list(feature.source_refs), "ambiguous": feature.ambiguous} for feature in f3.features(candidate_id)] for candidate_id in sorted(by_candidate)}
    write(args.output_root / "f3-features.json", {"schema_version": "1.0", "contract_version": "dq-dev629-f3-feature-projection-v1", "source_bundle_sha256": tree_sha(args.f3_bundle), "features_by_candidate": f3_features})
    worker_profile_template = {"schema_version": "1.0", "contract_version": "dialoguevpr-qwen3-vl-visual-profile-v10", "status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_inference_permitted": False, "policy_id": "dialoguevpr_qwen3_vl_visual_grounding_v8", "policy_version": "8.0.0", "model": MODEL, "generation": {"do_sample": False, "max_new_tokens": 512, "automatic_retries": 0, "attention": "sdpa", "dtype": "bfloat16"}, "contract_policy_sha256": sha(ROOT / "research/dialoguevpr_visual_contract_v6.py"), "grounding_policy_sha256": sha(ROOT / "research/dialoguevpr_visual_grounding_v8.py"), "worker_support_sha256": sha(ROOT / "research/dialoguevpr_visual_worker_v10.py"), "worker_sha256": sha(ROOT / "scripts/qwen3_vl_visual_question_worker_v10.py"), "policy_module_sha256": sha(ROOT / "research/dialoguevpr_qwen3_vl_visual_questions_v1.py"), "evidence_module_sha256": sha(ROOT / "research/dialoguevpr_visual_evidence_v1.py"), "question_policy_port_sha256": sha(ROOT / "src/tfg_phase0/question_policy.py"), "freetext_core_sha256": sha(ROOT / "src/tfg_phase0/dialogue_freetext_v1.py"), "visual_runtime_sha256": sha(ROOT / "src/tfg_phase0/visual_question_runtime_v8.py"), "cache_policy_sha256": sha(ROOT / "config/dq_dev66_triton_cache_policy.json"), "runtime": {"image": "crosstext2loc-gb10:f511", "image_id": "sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72", "network": False, "root_read_only": True, "resources_read_only": True, "output_writable": True, "capabilities_dropped": "ALL"}, "constraints": {"network_permitted": False, "ground_truth_permitted": False, "h38_h61_permitted": False, "automatic_retries": 0, "fallback_permitted": False, "host_question_rewrite_permitted": False}}
    profile = {"schema_version": "1.0", "contract_version": "freetext-v1-visual-v8-runtime-profile-v1", "profile_id": "dq-dev629-freetext-v1-visual-v8-runtime", "status": "CPU_VALIDATE_ONLY_PENDING_AUTHORIZATION", "enabled_by_default": False, "policy": {"id": "dialoguevpr_qwen3_vl_visual_grounding_v8", "version": "8.0.0", "sha256": worker_profile_template["grounding_policy_sha256"]}, "support": {"id": "dialoguevpr_visual_worker_v10", "sha256": worker_profile_template["worker_support_sha256"]}, "worker": {"id": "qwen3_vl_visual_question_worker_v10", "sha256": worker_profile_template["worker_sha256"]}, "question_policy_port_sha256": worker_profile_template["question_policy_port_sha256"], "model": MODEL, "generation": {"do_sample": False, "max_new_tokens": 512, "automatic_retries": 0}, "structured_decoding": {"engine": "xgrammar", "version": "0.2.1", "schema_contract": "dialoguevpr-visual-question-minimal-v6"}, "prompt_version": "dialoguevpr-qwen3-vl-visual-grounding-v8", "selection_policy": {"id": "current_ranking_order_first_distinct_covered_candidates_v1", "maximum_candidates": 4, "full_ranking_modified": False, "panel_rebuilt_each_round": True, "missing_coverage_discards_candidate_from_ranking": False}, "evidence": {"source": "Mapillary local cache with frozen candidate proxy catalogue", "catalogue_sha256": sha(args.output_root / "evidence-catalogue.json"), "f3_projection_sha256": sha(args.output_root / "f3-features.json"), "cache_root": str(args.cache_root), "ground_truth_used": False}, "environment": {"cache_policy_sha256": worker_profile_template["cache_policy_sha256"], "docker_image": worker_profile_template["runtime"]["image"], "docker_image_id": worker_profile_template["runtime"]["image_id"], "python_executable": sys.executable, "xgrammar_read_only_mounts": {name: tree_sha(args.xgrammar_site / name) for name in ("xgrammar", "xgrammar-0.2.1.dist-info", "tvm_ffi", "apache_tvm_ffi-0.1.9.dist-info")}}, "python_executable": sys.executable, "model_root": str(args.model_root), "worker_profile_template": worker_profile_template, "raw_destination_template": "/tmp/opencode/dq-dev629-future-runs/{session_id}/{stage}/worker", "review_procedure": "independent_blind_perceptual_review_before_human_dialogue", "legacy_selector_remains_default": True}
    write(args.output_root / "runtime-profile.json", profile)
    coverage = {"schema_version": "1.0", "contract_version": "dq-dev629-development-coverage-v1", "query_ids": cohort["eligible_query_ids"], "records": coverage_by_query, "catalogue_candidates": len(records), "independent_confirmation": False, "limitations": ["H28_H37_informed_V8_design", "candidate_proxy_catalogue_is_sparse_relative_to_253", "visual_coverage_does_not_remove_candidates", "H38_H61_sealed"]}
    write(args.output_root / "coverage.json", coverage)
    authorization = {"schema_version": "1.0", "contract_version": "dq-dev629-visual-v8-runtime-authorization-request-v1", "status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False, "runtime_profile_sha256": sha(args.output_root / "runtime-profile.json"), "evidence_catalogue_sha256": sha(args.output_root / "evidence-catalogue.json"), "coverage_sha256": sha(args.output_root / "coverage.json"), "eligible_development_query_ids": cohort["eligible_query_ids"], "maximum_calls": 0, "maximum_model_loads": 0, "automatic_retries": 0, "fallback_permitted": False, "batching": False, "future_requested_budget_not_authorized": {"maximum_visual_calls_per_session": 3, "maximum_visual_model_loads_per_session": 3, "maximum_qwen_text_calls_per_session": 4, "maximum_ct2l_calls_per_session": 4, "maximum_new_tokens_per_visual_call": 512}, "resource_estimate_not_authorization": {"source": "DQ-DEV.6.23 observed F511 runs", "visual_gpu_memory_mib_observed_range_excluding_missing_H28": [17884, 18468], "visual_model_load_ms_observed_range": [92994.53, 99339.58]}, "stop_criteria": ["model_STOP", "model_ABSTAIN", "technical_ERROR", "maximum_three_questions", "insufficient_visual_coverage", "authorization_or_identity_mismatch"], "raw_destination_template": profile["raw_destination_template"], "review_procedure": profile["review_procedure"], "cohort_restrictions": ["development_only_H28_H37", "not_independent_confirmation", "H26_H27_preserved", "H38_H61_sealed", "no_ground_truth", "no_E1_without_separate_authorization"], "historical_authorizations_reused": False, "runtime_activation_permitted": False}
    write(args.output_root / "authorization.request.json", authorization)
    manifest = {"schema_version": "1.0", "contract_version": "dq-dev629-visual-v8-runtime-preparation-v1", "decision": "VISUAL_V8_RUNTIME_READY_FOR_AUTHORIZATION", "artifacts": {name: sha(args.output_root / name) for name in ("runtime-profile.json", "evidence-catalogue.json", "f3-features.json", "coverage.json", "authorization.request.json")}, "gpu_inferences": 0, "qwen_text_real_calls": 0, "ct2l_real_calls": 0, "model_loads": 0, "runtime_activated": False, "legacy_selector_remains_default": True, "h38_h61_opened": False, "ground_truth_used": False, "e1_executed": False}
    write(args.output_root / "manifest.json", manifest)
    print(json.dumps({"decision": manifest["decision"], "manifest_sha256": sha(args.output_root / "manifest.json"), "catalogue_candidates": len(records), "queries": len(cohort["eligible_query_ids"])}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
