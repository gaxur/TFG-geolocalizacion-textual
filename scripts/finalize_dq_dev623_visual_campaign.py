#!/usr/bin/env python3
"""Agrega DQ-DEV.6.23 y prepara revisión ciega sin juicio perceptual."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from research.dialoguevpr_visual_answerability_v7 import validate_answerability_v7
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

IDS = ("H28", "H29", "H31", "H33", "H36", "H37")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, document: dict) -> None:
    finalize_public_json_atomic(output_path=path, document=document)


def corrected_campaign_run(run_root: Path) -> dict:
    records = []
    for query_id in IDS:
        root = run_root / query_id
        attempt = json.loads((root / "attempt.json").read_text())
        supervisor = json.loads((root / "supervisor.json").read_text())
        records.append({"query_id": query_id, "call_id": attempt["call_id"], "status": supervisor["status"], "duration_ms": supervisor["duration_ms"], "run_root": str(root), "supervisor_sha256": sha(root / "supervisor.json")})
    return {"schema_version": "1.0", "contract_version": "dq-dev623-v7-campaign-run-v2", "status": "COMPLETED", "records": records, "denominator": 6, "automatic_retries": 0, "calls_started": 6, "technical_failures": sum(row["status"] == "TECHNICAL_FAILED" for row in records), "h28_retried": False, "v1_preserved": True, "v1_correction": "H28 call_id reconstructed from consumed attempt rather than continuation authorization"}


def verify_commit(worker: Path) -> None:
    commit = json.loads((worker / "commit.json").read_text())
    expected = {"raw_output_sha256": sha(worker / "raw-output.json"), "response_sha256": sha(worker / "response.json"), "audit_sidecar_sha256": sha(worker / "audit-sidecar.json"), "telemetry_sha256": sha(worker / "telemetry.json")}
    if commit.get("status") != "committed" or any(commit.get(key) != value for key, value in expected.items()):
        raise SystemExit(f"commit divergente: {worker}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--authorization-v1", type=Path, required=True)
    parser.add_argument("--authorization-v2", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output final DQ-DEV.6.23 existente")
    args.output_root.mkdir(parents=True)
    blind_root = args.output_root / "blind-review"
    blind_root.mkdir()
    campaign_run = corrected_campaign_run(args.run_root)
    write(args.output_root / "campaign-run-v2.json", campaign_run)
    records = []
    for query_id in IDS:
        package_root = args.campaign_root / query_id
        run = args.run_root / query_id
        worker = run / "worker"
        attempt = json.loads((run / "attempt.json").read_text())
        supervisor = json.loads((run / "supervisor.json").read_text())
        telemetry = json.loads((worker / "telemetry.json").read_text())
        raw_document = json.loads((worker / "raw-output.json").read_text())
        raw_payload = json.loads(raw_document["raw_output"])
        decision = raw_payload.get("action")
        automatic = {"accepted": False, "reasons": [], "grounding": "not_published", "semantic_safety": "not_published", "lossless_materialization": False}
        question = raw_payload.get("question")
        package_sha = None
        if (worker / "commit.json").is_file():
            verify_commit(worker)
            response = json.loads((worker / "response.json").read_text())
            sidecar = json.loads((worker / "audit-sidecar.json").read_text())
            aliases = json.loads((package_root / "aliases.json").read_text())
            signal = validate_answerability_v7(raw_payload, aliases, [])
            automatic = {"accepted": True, "reasons": [], "grounding": sidecar["grounding_validation"], "semantic_safety": sidecar["semantic_safety_validation"], "lossless_materialization": response["decision"]["compatibility_projection"]["lossless"], "answerability_v7": signal}
            review = blind_root / query_id
            media = review / "media"
            media.mkdir(parents=True)
            cache = json.loads((package_root / "cache-manifest.json").read_text())
            views = []
            for index, evidence in enumerate(response["decision"]["selected_evidence"], 1):
                asset = cache["assets"][evidence["image_ref"]]
                source = args.cache_root / asset["logical_path"]
                target = media / f"V{index}.jpg"
                os.symlink(source, target)
                views.append({"view_ref": f"V{index}", "image_sha256": asset["sha256"], "osm_feature_categories": sorted({aliases["osm_descriptions"][ref]["feature"] for ref in evidence["osm_refs"]}), "proxy_evidence": True, "visibility_not_claimed": True})
            package = {"schema_version": "1.0", "contract_version": "dq-dev623-v7-blind-review-package-v1", "status": "PERCEPTUAL_REVIEW_PENDING", "query_ref": query_id, "question": response["decision"]["question"], "question_sha256": response["decision"]["question_sha256"], "views": views, "blindness": {"ground_truth_visible": False, "coordinates_visible": False, "candidate_ids_visible": False, "ranks_visible": False, "scores_visible": False, "historical_results_visible": False}, "rubric": ["photographic_grounding", "observability", "presupposition_safety", "discriminative_capacity", "temporal_stability"], "answer_question": False, "advance_e1": False, "response_sha256": sha(worker / "response.json"), "perceptual_review_performed": False}
            write(review / "package.json", package)
            package_sha = sha(review / "package.json")
        else:
            failure = json.loads((worker / "failure.json").read_text())
            automatic = {"accepted": False, "reasons": failure.get("reasons", [failure.get("error_message")]), "grounding": "rejected_before_publication", "semantic_safety": "not_published", "lossless_materialization": False}
        records.append({"query_id": query_id, "call_id": attempt["call_id"], "run_status": supervisor["status"], "decision": decision, "question": question, "raw_output_sha256": sha(worker / "raw-output.json"), "tokens": telemetry["generation"]["generated_tokens_observed"], "model_load_ms": telemetry["stages"]["model_load"]["duration_ms"], "generation_ms": telemetry["stages"]["generation"]["duration_ms"], "total_worker_ms": telemetry["elapsed_ms"], "supervisor_ms": supervisor["duration_ms"], "gpu_memory_mib": supervisor["gpu_monitor"].get("maximum_reported_memory_mib"), "automatic_validation": automatic, "blind_package_sha256": package_sha})
    counts = {"ask": sum(row["decision"] == "ASK" for row in records), "stop": sum(row["decision"] == "STOP" for row in records), "abstain": sum(row["decision"] == "ABSTAIN" for row in records), "ask_accepted_automatic": sum(row["decision"] == "ASK" and row["automatic_validation"]["accepted"] for row in records), "ask_rejected_automatic": sum(row["decision"] == "ASK" and not row["automatic_validation"]["accepted"] for row in records), "technical_failure": sum(row["run_status"] == "TECHNICAL_FAILED" for row in records), "not_executed": 0, "perceptual_review_pending": sum(row["blind_package_sha256"] is not None for row in records), "temporary_only": sum(bool(row["automatic_validation"].get("answerability_v7", {}).get("temporary_feature_is_sole_basis")) for row in records)}
    metrics = {"schema_version": "1.0", "contract_version": "dq-dev623-v7-campaign-metrics-v1", "denominator": 6, "counts": counts, "rates": {key: value / 6 for key, value in counts.items()}, "totals": {"generated_tokens": sum(row["tokens"] for row in records), "physical_inferences": 6, "model_loads": 6, "automatic_retries": 0}, "perceptually_verified": 0, "recall_claimed": False, "records": records}
    write(args.output_root / "metrics.json", metrics)
    decision = "VISUAL_V7_READY_FOR_PERCEPTUAL_REVIEW" if counts["technical_failure"] == 0 and counts["not_executed"] == 0 and counts["perceptual_review_pending"] > 0 else "VISUAL_V7_PARTIALLY_COMPLETED" if counts["ask_accepted_automatic"] else "VISUAL_V7_CAMPAIGN_FAILED"
    summary = {"schema_version": "1.0", "contract_version": "dq-dev623-v7-finalization-manifest-v1", "decision": decision, "campaign_manifest_sha256": sha(args.campaign_root / "manifest.json"), "authorization_v1_sha256": sha(args.authorization_v1), "authorization_v2_sha256": sha(args.authorization_v2), "campaign_run_v1_sha256": sha(args.run_root / "campaign-run.json"), "campaign_run_v2_sha256": sha(args.output_root / "campaign-run-v2.json"), "metrics_sha256": sha(args.output_root / "metrics.json"), "denominator": 6, "counts": counts, "gpu_inferences": 6, "human_answers": 0, "e1_executed": False, "h28_retried": False}
    write(args.output_root / "manifest.json", summary)
    print(json.dumps(summary, sort_keys=True))
    return 0 if decision != "VISUAL_V7_CAMPAIGN_FAILED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
