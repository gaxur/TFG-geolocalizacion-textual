#!/usr/bin/env python3
"""Prepara export ciego DQ-DEV.6.24 sin emitir juicios perceptuales."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

IDS = ("H28", "H29", "H31", "H33", "H36")
DIMENSIONS = ("comprensibilidad", "grounding_fotografico", "contestabilidad_in_situ", "observabilidad", "seguridad_presuposiciones", "estabilidad_temporal", "utilidad_discriminativa_potencial", "seguridad_relaciones_espaciales")
PACKAGE_HASHES = {
    "H28": "6c26b825f0222e0925c6c44627bf852db5a45f6e8dcf2ca16733f715c4668330",
    "H29": "e5436104be49bd7f357216dcc5f5ccca16fdafe56f29196ae2cee83314b7980b",
    "H31": "8277ff0e984aa5a54159a93f07f896331d8a84f943e44efb9197c9e344eea642",
    "H33": "767934827818b389ffad83e08c7ee67323915a43265da70c07cc9f9866594193",
    "H36": "fa33f511edc76e589c1faf3714b2f3e2e48ee69b5c2e3f4581e9a95872ab0a41",
}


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
        raise SystemExit("export DQ-DEV.6.24 ya existe")
    args.output_root.mkdir(parents=True)
    records = []
    for query_id in IDS:
        source = args.source_root / query_id
        package_path = source / "package.json"
        if sha(package_path) != PACKAGE_HASHES[query_id]:
            raise SystemExit(f"paquete ciego divergente: {query_id}")
        package = json.loads(package_path.read_text())
        if package.get("query_ref") != query_id or package.get("perceptual_review_performed") is not False or any(package["blindness"].values()):
            raise SystemExit(f"contrato de cegamiento divergente: {query_id}")
        target = args.output_root / query_id
        media = target / "media"
        media.mkdir(parents=True)
        views = []
        for view in package["views"]:
            source_image = source / "media" / f"{view['view_ref']}.jpg"
            target_image = media / source_image.name
            if sha(source_image) != view["image_sha256"]:
                raise SystemExit(f"imagen divergente: {query_id}/{view['view_ref']}")
            shutil.copyfile(source_image, target_image)
            views.append({"view_ref": view["view_ref"], "relative_path": f"media/{target_image.name}", "image_sha256": sha(target_image), "proxy_evidence": True})
        review = {
            "schema_version": "1.0",
            "contract_version": "dq-dev624-independent-perceptual-review-template-v1",
            "query_ref": query_id,
            "source_package_sha256": PACKAGE_HASHES[query_id],
            "status": "NOT_REVIEWED_CAPABILITY_BLOCKED",
            "question": package["question"],
            "question_sha256": package["question_sha256"],
            "views": views,
            "rubric_frozen": list(DIMENSIONS),
            "allowed_dimension_values": ["PASS", "PARTIAL", "FAIL", "UNCERTAIN"],
            "dimensions": {dimension: {"value": None, "justification": None} for dimension in DIMENSIONS},
            "individual_result": None,
            "allowed_individual_results": ["QUESTION_APPROVED_FOR_HUMAN_DIALOGUE", "QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW", "QUESTION_REVIEW_INCONCLUSIVE"],
            "reviewer": None,
            "reviewed_at_utc": None,
            "pixel_inspection_performed": False,
            "blindness": dict(package["blindness"]),
            "prohibitions": ["ground_truth", "coordinates", "candidate_identity", "rankings", "scores", "historical_results", "question_rewrite", "model_inference", "answer_question", "advance_e1"],
        }
        write(target / "review.template.json", review)
        records.append({"query_ref": query_id, "source_package_sha256": PACKAGE_HASHES[query_id], "review_template_sha256": sha(target / "review.template.json"), "view_count": len(views), "status": review["status"]})
    manifest = {
        "schema_version": "1.0",
        "contract_version": "dq-dev624-independent-perceptual-review-export-v1",
        "status": "READY_FOR_SEPARATE_HUMAN_PIXEL_REVIEW",
        "decision": "VISUAL_V7_PERCEPTUAL_REVIEW_BLOCKED",
        "blocker": "current_model_does_not_support_image_input",
        "source_results_manifest_sha256": "133f86b030509bf2ab58dc2f5d164d3f674bcf5e0d4c6c74af5efd15d863f025",
        "source_metrics_sha256": "d4ffa120f74662dec7a7a174130da3cc0f23526671c4612c528958a912daae6e",
        "records": records,
        "pixel_inspections": 0,
        "model_inferences": 0,
        "human_answers_requested": 0,
        "e1_executed": False,
    }
    write(args.output_root / "manifest.json", manifest)
    metrics = {
        "schema_version": "1.0",
        "contract_version": "dq-dev624-perceptual-review-metrics-v1",
        "denominator": 6,
        "ask_raw": 6,
        "ask_accepted_automatic": 5,
        "ask_rejected_automatic": 1,
        "perceptually_reviewed": 0,
        "approved": 0,
        "rejected_by_perceptual_review": 0,
        "inconclusive_after_perceptual_review": 0,
        "not_reviewed": 5,
        "automatic_rejection_outside_review": 1,
        "grounding_failures_observed": 0,
        "contestability_failures_observed": 0,
        "observability_failures_observed": 0,
        "discrimination_failures_observed": 0,
        "temporal_dependency_observed": 0,
        "failure_counts_are_zero_due_to_no_pixel_review": True,
        "statistical_extrapolation": False,
    }
    write(args.output_root / "metrics.json", metrics)
    print(json.dumps({"decision": manifest["decision"], "manifest_sha256": sha(args.output_root / "manifest.json"), "metrics_sha256": sha(args.output_root / "metrics.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
