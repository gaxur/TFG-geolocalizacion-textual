#!/usr/bin/env python3
"""Importa de forma fail-closed las revisiones perceptuales externas DQ-DEV.6.26."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic

ZIP_SHA256 = "5492d4788e7ee4a0e8a74f1fd197956abed165d441cca4ff82b926db172b0d5c"
ORIGINAL_ZIP_SHA256 = "9784fccd37cfa86d9b13e3c0bd451f7e35853017daaefbb037bdab7ff47adb47"
LINKAGE_SHA256 = "0ba2c4844fcae02f900f76940adc495415427350a2719ebcf838f00962686d2c"
SCHEMA_SHA256 = "46d29d13281121de268dff521d13d555c76fcffdd15c21e245c8941caa670900"
EXPECTED_NAMES = tuple(f"CASE-{index:02d}.evaluation.json" for index in range(1, 6))
VALUES = ("PASS", "PARTIAL", "FAIL", "UNCERTAIN")
DIMENSIONS = ("comprensibilidad", "grounding_fotografico", "contestabilidad_in_situ", "observabilidad", "seguridad_presuposiciones", "estabilidad_temporal", "utilidad_discriminativa_potencial", "seguridad_relaciones_espaciales")


def sha_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def canonical(document: dict) -> bytes:
    return (json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def write_bytes(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temporary.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def write_json(path: Path, document: dict) -> None:
    finalize_public_json_atomic(output_path=path, document=document)


def validate_all(args: argparse.Namespace) -> list[dict]:
    if sha(args.completed_zip) != ZIP_SHA256 or sha(args.original_zip) != ORIGINAL_ZIP_SHA256 or sha(args.private_linkage) != LINKAGE_SHA256:
        raise SystemExit("identidad ZIP/linkage divergente")
    linkage = json.loads(args.private_linkage.read_text())
    links = {record["blind_case_id"]: record for record in linkage["records"]}
    with zipfile.ZipFile(args.original_zip) as original, zipfile.ZipFile(args.completed_zip) as completed:
        if original.testzip() is not None or completed.testzip() is not None or tuple(completed.namelist()) != EXPECTED_NAMES:
            raise SystemExit("inventario o integridad ZIP divergente")
        schema_bytes = original.read("evaluation.schema.json")
        manifest = json.loads(original.read("manifest.json"))
        if sha_bytes(schema_bytes) != SCHEMA_SHA256 or manifest.get("evaluation_schema_sha256") != SCHEMA_SHA256:
            raise SystemExit("schema original DQ-DEV.6.25 divergente")
        validator = Draft202012Validator(json.loads(schema_bytes))
        validated = []
        for name in EXPECTED_NAMES:
            payload = completed.read(name)
            document = json.loads(payload)
            case_id = name.removesuffix(".evaluation.json")
            template = json.loads(original.read(f"cases/{case_id}/evaluation.template.json"))
            link = links.get(case_id)
            errors = sorted(validator.iter_errors(document), key=lambda error: list(error.path))
            if errors:
                raise SystemExit(f"schema inválido {case_id}: {errors[0].message}")
            if link is None or document.get("blind_case_id") != case_id or document.get("question") != template.get("question") or document.get("published_question_sha256") != template.get("published_question_sha256") or document.get("published_question_sha256") != link.get("published_question_sha256"):
                raise SystemExit(f"identidad pregunta/caso divergente: {case_id}")
            expected_images = [(row["view_id"], row["image_sha256"]) for row in template["inspected_images"]]
            actual_images = [(row["view_id"], row["image_sha256"]) for row in document["inspected_images"]]
            if actual_images != expected_images or not all(row["pixel_inspection_performed"] is True for row in document["inspected_images"]):
                raise SystemExit(f"identidad/inspección de imágenes divergente: {case_id}")
            attestation = document["reviewer_attestation"]
            if not all(attestation.get(key) is True for key in ("direct_pixel_inspection", "no_geolocation_attempt", "question_not_answered_as_user", "question_not_rewritten", "completed")):
                raise SystemExit(f"atestación incompleta: {case_id}")
            if set(document["dimensions"]) != set(DIMENSIONS) or any(document["dimensions"][dimension]["value"] not in VALUES or not document["dimensions"][dimension]["justification"] for dimension in DIMENSIONS) or document.get("overall_result") is None:
                raise SystemExit(f"rúbrica incompleta: {case_id}")
            validated.append({"name": name, "payload": payload, "document": document, "link": link, "template_sha256": sha_bytes(original.read(f"cases/{case_id}/evaluation.template.json"))})
    if len({row["link"]["source_query_ref"] for row in validated}) != 5:
        raise SystemExit("asociación privada no biyectiva")
    return validated


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--completed-zip", type=Path, required=True)
    parser.add_argument("--original-zip", type=Path, required=True)
    parser.add_argument("--private-linkage", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output DQ-DEV.6.26 existente")
    validated = validate_all(args)
    args.output_root.mkdir(parents=True)
    original_root = args.output_root / "external-originals"
    records = []
    dimension_counts = {dimension: {value: 0 for value in VALUES} for dimension in DIMENSIONS}
    overall_counts = {"QUESTION_APPROVED_FOR_HUMAN_DIALOGUE": 0, "QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW": 0, "QUESTION_REVIEW_INCONCLUSIVE": 0}
    for row in validated:
        document, link = row["document"], row["link"]
        original_path = original_root / row["name"]
        write_bytes(original_path, row["payload"])
        for dimension in DIMENSIONS:
            dimension_counts[dimension][document["dimensions"][dimension]["value"]] += 1
        overall_counts[document["overall_result"]] += 1
        provenance = {
            "schema_version": "1.0",
            "contract_version": "dq-dev626-external-review-provenance-v1",
            "source": "external_chatgpt_perceptual_review",
            "completed_zip_sha256": ZIP_SHA256,
            "original_payload_path": f"external-originals/{row['name']}",
            "original_payload_sha256": sha(original_path),
            "blind_case_id": document["blind_case_id"],
            "source_query_ref": link["source_query_ref"],
            "published_question_sha256": document["published_question_sha256"],
            "source_review_template_sha256": link["source_review_template_sha256"],
            "schema_sha256": SCHEMA_SHA256,
            "private_linkage_sha256": LINKAGE_SHA256,
            "ground_truth_used": False,
            "coordinates_used": False,
            "rankings_used": False,
            "model_inference_executed": False,
            "e1_executed": False,
        }
        write_json(args.output_root / "provenance" / f"{document['blind_case_id']}.provenance.json", provenance)
        records.append({
            "query_id": link["source_query_ref"],
            "blind_case_id": document["blind_case_id"],
            "external_original_sha256": sha(original_path),
            "provenance_sha256": sha(args.output_root / "provenance" / f"{document['blind_case_id']}.provenance.json"),
            "overall_result": document["overall_result"],
            "dimensions": {dimension: document["dimensions"][dimension]["value"] for dimension in DIMENSIONS},
            "limitations": document["limitations"],
        })
    metrics = {
        "schema_version": "1.0",
        "contract_version": "dq-dev626-v7-perceptual-review-metrics-v1",
        "denominator": 6,
        "ask_raw": 6,
        "ask_accepted_automatic": 5,
        "ask_rejected_automatic": 1,
        "perceptually_reviewed": 5,
        "approved_for_human_dialogue": overall_counts["QUESTION_APPROVED_FOR_HUMAN_DIALOGUE"],
        "rejected_by_perceptual_review": overall_counts["QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW"],
        "inconclusive": overall_counts["QUESTION_REVIEW_INCONCLUSIVE"],
        "not_reviewed": 0,
        "automatic_rejection_outside_review": 1,
        "total_rejected_including_h37": overall_counts["QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW"] + 1,
        "dimension_counts": dimension_counts,
        "grounding_failures": dimension_counts["grounding_fotografico"]["FAIL"],
        "contestability_failures": dimension_counts["contestabilidad_in_situ"]["FAIL"],
        "observability_failures": dimension_counts["observabilidad"]["FAIL"],
        "presupposition_safety_failures": dimension_counts["seguridad_presuposiciones"]["FAIL"],
        "temporal_stability_failures": dimension_counts["estabilidad_temporal"]["FAIL"],
        "discriminative_utility_failures": dimension_counts["utilidad_discriminativa_potencial"]["FAIL"],
        "spatial_relation_safety_failures": dimension_counts["seguridad_relaciones_espaciales"]["FAIL"],
        "h37": {"status": "AUTOMATIC_REJECTION_OUTSIDE_PERCEPTUAL_REVIEW", "reason": "question:spatial_relation_requires_separate_evidence_contract"},
        "records": records,
        "statistical_extrapolation": False,
        "recall_claimed": False,
    }
    write_json(args.output_root / "metrics.json", metrics)
    manifest = {
        "schema_version": "1.0",
        "contract_version": "dq-dev626-v7-perceptual-review-import-v1",
        "decision": "VISUAL_V7_PERCEPTUAL_REVIEW_COMPLETED",
        "completed_zip_path": str(args.completed_zip.resolve()),
        "completed_zip_sha256": ZIP_SHA256,
        "original_package_zip_sha256": ORIGINAL_ZIP_SHA256,
        "schema_sha256": SCHEMA_SHA256,
        "private_linkage_sha256": LINKAGE_SHA256,
        "imported_evaluations": 5,
        "original_payloads_preserved": True,
        "records": [{"query_id": row["query_id"], "blind_case_id": row["blind_case_id"], "external_original_sha256": row["external_original_sha256"], "provenance_sha256": row["provenance_sha256"], "overall_result": row["overall_result"]} for row in records],
        "metrics_sha256": sha(args.output_root / "metrics.json"),
        "ground_truth_used": False,
        "model_inferences": 0,
        "e1_executed": False,
    }
    write_json(args.output_root / "manifest.json", manifest)
    print(json.dumps({"decision": manifest["decision"], "manifest_sha256": sha(args.output_root / "manifest.json"), "metrics_sha256": manifest["metrics_sha256"], "imported": 5, "approved": metrics["approved_for_human_dialogue"], "rejected": metrics["rejected_by_perceptual_review"], "inconclusive": metrics["inconclusive"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
