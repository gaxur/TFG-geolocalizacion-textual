#!/usr/bin/env python3
"""Crea y valida un ZIP ciego autocontenido para revisión perceptual externa."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import zipfile
from pathlib import Path

from jsonschema import Draft202012Validator

SOURCE_MANIFEST_SHA256 = "aeb792d3fa3a9236858b2d8a0c1a74f362a851166d4b076d664ba24f64aeda26"
SOURCE_METRICS_SHA256 = "fe1a3b15389316ed80bcc052862fead3a86c80ae95bb1ac857dd93417421e4bb"
SOURCE_IDS = ("H28", "H29", "H31", "H33", "H36")
BLIND_IDS = ("CASE-01", "CASE-02", "CASE-03", "CASE-04", "CASE-05")
DIMENSIONS = ("comprensibilidad", "grounding_fotografico", "contestabilidad_in_situ", "observabilidad", "seguridad_presuposiciones", "estabilidad_temporal", "utilidad_discriminativa_potencial", "seguridad_relaciones_espaciales")
VALUES = ("PASS", "PARTIAL", "FAIL", "UNCERTAIN")
RESULTS = ("QUESTION_APPROVED_FOR_HUMAN_DIALOGUE", "QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW", "QUESTION_REVIEW_INCONCLUSIVE")
FIXED_TIME = (2026, 11, 18, 0, 0, 0)


def canonical(document: dict) -> bytes:
    return (json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def sha(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(payload)


def schema() -> dict:
    dimension = {"type": "object", "additionalProperties": False, "required": ["value", "justification"], "properties": {"value": {"type": ["string", "null"], "enum": [*VALUES, None]}, "justification": {"type": ["string", "null"], "minLength": 1}}}
    completed_dimension = {"type": "object", "properties": {"value": {"type": "string", "enum": list(VALUES)}, "justification": {"type": "string", "minLength": 1}}}
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "dq-dev625-external-perceptual-evaluation-v1",
        "type": "object",
        "additionalProperties": False,
        "required": ["schema_version", "contract_version", "blind_case_id", "question", "published_question_sha256", "inspected_images", "dimensions", "limitations", "overall_result", "reviewer_attestation"],
        "properties": {
            "schema_version": {"const": "1.0"},
            "contract_version": {"const": "dq-dev625-external-perceptual-evaluation-v1"},
            "blind_case_id": {"type": "string", "pattern": "^CASE-0[1-5]$"},
            "question": {"type": "string", "minLength": 1},
            "published_question_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
            "inspected_images": {"type": "array", "minItems": 2, "maxItems": 2, "uniqueItems": True, "items": {"type": "object", "additionalProperties": False, "required": ["view_id", "image_sha256", "pixel_inspection_performed"], "properties": {"view_id": {"enum": ["VIEW-01", "VIEW-02"]}, "image_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"}, "pixel_inspection_performed": {"type": "boolean"}}}},
            "dimensions": {"type": "object", "additionalProperties": False, "required": list(DIMENSIONS), "properties": {name: dimension for name in DIMENSIONS}},
            "limitations": {"type": "array", "items": {"type": "string", "minLength": 1}},
            "overall_result": {"type": ["string", "null"], "enum": [*RESULTS, None]},
            "reviewer_attestation": {"type": "object", "additionalProperties": False, "required": ["direct_pixel_inspection", "no_geolocation_attempt", "question_not_answered_as_user", "question_not_rewritten", "completed"], "properties": {"direct_pixel_inspection": {"type": "boolean"}, "no_geolocation_attempt": {"type": "boolean"}, "question_not_answered_as_user": {"type": "boolean"}, "question_not_rewritten": {"type": "boolean"}, "completed": {"type": "boolean"}}},
        },
        "allOf": [{
            "if": {"properties": {"reviewer_attestation": {"properties": {"completed": {"const": True}}}}},
            "then": {"properties": {
                "overall_result": {"type": "string", "enum": list(RESULTS)},
                "inspected_images": {"items": {"properties": {"pixel_inspection_performed": {"const": True}}}},
                "dimensions": {"properties": {name: completed_dimension for name in DIMENSIONS}},
                "reviewer_attestation": {"properties": {
                    "direct_pixel_inspection": {"const": True},
                    "no_geolocation_attempt": {"const": True},
                    "question_not_answered_as_user": {"const": True},
                    "question_not_rewritten": {"const": True},
                }},
            }},
        }],
    }


def instructions() -> bytes:
    text = """# Revisión perceptual externa V7

Inspecciona directamente las dos imágenes de cada caso. Evalúa solo lo visible.
No intentes geolocalizar las imágenes, inferir ground truth, identificar el lugar,
responder la pregunta como usuario ni reformularla. No uses información externa.

Para cada dimensión usa exclusivamente PASS, PARTIAL, FAIL o UNCERTAIN y escribe
una justificación concreta basada en píxeles. Considera perspectiva, oclusión,
resolución, posible antigüedad de la fotografía y diferencias entre la cámara
proxy y la mirada de una persona situada en el entorno.

Dimensiones congeladas:

1. comprensibilidad;
2. grounding fotográfico;
3. contestabilidad in situ;
4. observabilidad;
5. seguridad de presuposiciones;
6. estabilidad temporal;
7. utilidad discriminativa potencial;
8. seguridad de relaciones espaciales.

Compara las dos vistas: indica qué rasgos son visibles, compartidos o distintivos
y qué aportaría una respuesta afirmativa, negativa o incierta. Una respuesta
negativa no excluye automáticamente una vista por oclusión, perspectiva o tiempo.

Resultados globales permitidos:

- QUESTION_APPROVED_FOR_HUMAN_DIALOGUE
- QUESTION_REJECTED_BY_PERCEPTUAL_REVIEW
- QUESTION_REVIEW_INCONCLUSIVE

Completa cada `evaluation.template.json` sin cambiar pregunta, hashes, IDs ni
rúbrica. Marca las dos inspecciones de píxeles, rellena todas las justificaciones,
lista limitaciones y elige un resultado global. Devuelve los cinco JSON completos.
No respondas las preguntas y no inicies ninguna fase de diálogo.
"""
    return text.encode("utf-8")


def rubric() -> dict:
    return {"schema_version": "1.0", "contract_version": "dq-dev625-frozen-rubric-v1", "dimension_values": list(VALUES), "dimensions": list(DIMENSIONS), "overall_results": list(RESULTS), "approval_rule": "sufficient evidence for contestability, photographic grounding, observability and potential discriminative utility", "uncertainty_rule": "use UNCERTAIN when pixels, perspective or evidence are insufficient; do not invent features"}


def template(blind_id: str, question: str, question_sha: str, views: list[dict]) -> dict:
    return {"schema_version": "1.0", "contract_version": "dq-dev625-external-perceptual-evaluation-v1", "blind_case_id": blind_id, "question": question, "published_question_sha256": question_sha, "inspected_images": [{"view_id": view["view_id"], "image_sha256": view["image_sha256"], "pixel_inspection_performed": False} for view in views], "dimensions": {name: {"value": None, "justification": None} for name in DIMENSIONS}, "limitations": [], "overall_result": None, "reviewer_attestation": {"direct_pixel_inspection": False, "no_geolocation_attempt": False, "question_not_answered_as_user": False, "question_not_rewritten": False, "completed": False}}


def validate_template(document: dict, expected: dict) -> None:
    if document != expected:
        raise ValueError("plantilla divergente o no vacía")


def create_zip(bundle_root: Path, zip_path: Path) -> None:
    if zip_path.exists():
        raise SystemExit("ZIP DQ-DEV.6.25 ya existe")
    with zipfile.ZipFile(zip_path, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in sorted(item for item in bundle_root.rglob("*") if item.is_file()):
            relative = path.relative_to(bundle_root).as_posix()
            info = zipfile.ZipInfo(relative, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compresslevel=9)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--bundle-root", type=Path, required=True)
    parser.add_argument("--zip-path", type=Path, required=True)
    parser.add_argument("--private-linkage", type=Path, required=True)
    args = parser.parse_args()
    if args.bundle_root.exists() or args.private_linkage.exists():
        raise SystemExit("output DQ-DEV.6.25 existente")
    if sha(args.source_root / "manifest.json") != SOURCE_MANIFEST_SHA256 or sha(args.source_root / "metrics.json") != SOURCE_METRICS_SHA256:
        raise SystemExit("export DQ-DEV.6.24 divergente")
    args.bundle_root.mkdir(parents=True)
    write(args.bundle_root / "INSTRUCTIONS.md", instructions())
    schema_document = schema()
    Draft202012Validator.check_schema(schema_document)
    validator = Draft202012Validator(schema_document)
    rubric_document = rubric()
    write(args.bundle_root / "evaluation.schema.json", canonical(schema_document))
    write(args.bundle_root / "rubric.json", canonical(rubric_document))
    cases, linkage = [], []
    for source_id, blind_id in zip(SOURCE_IDS, BLIND_IDS, strict=True):
        source_review = json.loads((args.source_root / source_id / "review.template.json").read_text())
        question = source_review["question"]
        question_bytes = question.encode("utf-8")
        question_sha = sha_bytes(question_bytes)
        case_root = args.bundle_root / "cases" / blind_id
        write(case_root / "question.txt", question_bytes)
        views = []
        for index, source_view in enumerate(source_review["views"], 1):
            view_id = f"VIEW-{index:02d}"
            source_image = args.source_root / source_id / source_view["relative_path"]
            target_image = case_root / "images" / f"{view_id}.jpg"
            if sha(source_image) != source_view["image_sha256"]:
                raise SystemExit(f"imagen fuente divergente: {source_id}/{view_id}")
            target_image.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source_image, target_image)
            views.append({"view_id": view_id, "relative_path": f"cases/{blind_id}/images/{view_id}.jpg", "image_sha256": sha(target_image), "size_bytes": target_image.stat().st_size})
        evaluation = template(blind_id, question, question_sha, views)
        validate_template(evaluation, template(blind_id, question, question_sha, views))
        validator.validate(evaluation)
        write(case_root / "evaluation.template.json", canonical(evaluation))
        case_manifest = {"schema_version": "1.0", "contract_version": "dq-dev625-blind-case-v1", "blind_case_id": blind_id, "question_path": f"cases/{blind_id}/question.txt", "published_question_sha256": question_sha, "evaluation_template_path": f"cases/{blind_id}/evaluation.template.json", "evaluation_template_sha256": sha(case_root / "evaluation.template.json"), "views": views}
        write(case_root / "case.manifest.json", canonical(case_manifest))
        cases.append({"blind_case_id": blind_id, "case_manifest_path": f"cases/{blind_id}/case.manifest.json", "case_manifest_sha256": sha(case_root / "case.manifest.json")})
        linkage.append({"source_query_ref": source_id, "blind_case_id": blind_id, "source_review_template_sha256": sha(args.source_root / source_id / "review.template.json"), "published_question_sha256": question_sha})
    inventory_paths = sorted(path.relative_to(args.bundle_root).as_posix() for path in args.bundle_root.rglob("*") if path.is_file() and path.name != "manifest.json")
    manifest = {"schema_version": "1.0", "contract_version": "dq-dev625-chatgpt-blind-review-package-v1", "status": "VISUAL_V7_EXTERNAL_REVIEW_PACKAGE_READY", "case_count": 5, "image_count": 10, "template_count": 5, "blind_case_ids": list(BLIND_IDS), "instructions_sha256": sha(args.bundle_root / "INSTRUCTIONS.md"), "rubric_sha256": sha(args.bundle_root / "rubric.json"), "evaluation_schema_sha256": sha(args.bundle_root / "evaluation.schema.json"), "cases": cases, "inventory_without_manifest": [{"path": relative, "sha256": sha(args.bundle_root / relative), "size_bytes": (args.bundle_root / relative).stat().st_size} for relative in inventory_paths], "blindness": {"ground_truth_included": False, "coordinates_included": False, "correct_candidate_included": False, "rankings_included": False, "ct2l_similarities_included": False, "historical_results_included": False, "source_query_ids_included": False}, "questions_modified": False, "image_bytes_modified": False, "templates_completed": False}
    write(args.bundle_root / "manifest.json", canonical(manifest))
    linkage_document = {"schema_version": "1.0", "contract_version": "dq-dev625-private-linkage-v1", "not_in_zip": True, "zip_manifest_sha256": sha(args.bundle_root / "manifest.json"), "source_export_manifest_sha256": SOURCE_MANIFEST_SHA256, "records": linkage}
    write(args.private_linkage, canonical(linkage_document))
    create_zip(args.bundle_root, args.zip_path)
    with zipfile.ZipFile(args.zip_path) as archive:
        names = archive.namelist()
        expected_names = sorted(path.relative_to(args.bundle_root).as_posix() for path in args.bundle_root.rglob("*") if path.is_file())
        if names != expected_names or len(names) != 29 or any(name.startswith(".") or "/." in name for name in names):
            raise SystemExit("inventario ZIP divergente")
        for name in names:
            if sha_bytes(archive.read(name)) != sha(args.bundle_root / name):
                raise SystemExit(f"bytes ZIP divergentes: {name}")
        joined_names = "\n".join(names)
        if any(source_id in joined_names for source_id in SOURCE_IDS):
            raise SystemExit("ID fuente filtrado en nombres ZIP")
        zipped_manifest = json.loads(archive.read("manifest.json"))
        if zipped_manifest != manifest:
            raise SystemExit("manifest ZIP divergente")
    result = {"decision": "VISUAL_V7_EXTERNAL_REVIEW_PACKAGE_READY", "zip_path": str(args.zip_path.resolve()), "zip_size_bytes": args.zip_path.stat().st_size, "zip_sha256": sha(args.zip_path), "manifest_sha256": sha(args.bundle_root / "manifest.json"), "private_linkage_path": str(args.private_linkage.resolve()), "private_linkage_sha256": sha(args.private_linkage), "file_count": 29, "case_count": 5, "image_count": 10, "validation": "PASS"}
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
