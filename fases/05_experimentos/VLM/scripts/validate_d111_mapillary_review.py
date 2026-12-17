#!/usr/bin/env python3
"""Valida paquete D111 y revisiones humanas; no genera decisiones."""

from __future__ import annotations

from importlib import import_module
import argparse
import json
from pathlib import Path

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[4]

mapillary_evidence_review_d111 = import_module("fases.03_catalogo.Mapillary.mapillary_evidence_review_d111")
file_sha256 = mapillary_evidence_review_d111.file_sha256
validate_phase1_review = mapillary_evidence_review_d111.validate_phase1_review
validate_phase2_review = mapillary_evidence_review_d111.validate_phase2_review


SENSITIVE_TERMS = ("candidate_id", "image_id", "query_id", "ct2l", "quality_score", "latitude", "longitude", "sequence_id", "surface_distance", "center_distance", "classification", "ambiguity", "d109_original", '"role"')


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def verify_checksums(root):
    expected = {}
    for line in (root / "CHECKSUMS.sha256").read_text(encoding="utf-8").splitlines():
        sha, logical = line.split("  ", 1); expected[logical] = sha
    actual = {path.relative_to(root).as_posix(): file_sha256(path) for path in root.rglob("*") if path.is_file() and path.name != "CHECKSUMS.sha256"}
    if actual != expected: raise ValueError(f"checksums divergentes: {root}")


def validate_package(root):
    package = load(root / "package.json"); phase1 = load(root / "phase-1-blind/fixture.json"); phase2 = load(root / "phase-2-geometry/fixture.json")
    if package.get("status") != "pending_human_review" or package.get("summary", {}).get("human_reviews") != 0: raise ValueError("paquete contiene resultados humanos")
    if package["summary"]["candidates"] != 18 or package["summary"]["originals"] != 18 or package["summary"]["views"] != 50: raise ValueError("cardinalidad D111 inesperada")
    if len(package["candidates"]) != 18 or len({row["candidate_id"] for row in package["candidates"]}) != 18: raise ValueError("candidatos privados inválidos")
    image_ids = [view["image_id"] for row in package["candidates"] for view in row["views"]]
    if len(image_ids) != len(set(image_ids)): raise ValueError("imágenes compartidas en paquete D111")
    if phase2.get("phase1_fixture") != phase1: raise ValueError("fase 2 no enlaza fixture ciego exacto")
    if len(phase1["candidates"]) != 18 or sum(len(row["views"]) for row in phase1["candidates"]) != 50: raise ValueError("fixture ciego incompleto")
    for folder in (root / "phase-1-blind", root / "phase-2-geometry", root): verify_checksums(folder)
    blind_bytes = b"".join(path.read_bytes().lower() for path in sorted((root / "phase-1-blind").rglob("*")) if path.is_file())
    leaks = [term for term in SENSITIVE_TERMS if term.encode() in blind_bytes]
    if leaks: raise ValueError("fuga en fase ciega: " + ",".join(leaks))
    return {"package_id": package["package_id"], "candidates": 18, "views": 50, "human_reviews": 0, "privacy_leaks": 0}


def main():
    p = argparse.ArgumentParser(); p.add_argument("--package-root", type=Path, required=True); p.add_argument("--phase1-review", type=Path); p.add_argument("--phase2-review", type=Path); a = p.parse_args()
    result = validate_package(a.package_root)
    schema = load(ROOT / "schemas/mapillary_evidence_review_d111.schema.json")
    phase1_fixture = load(a.package_root / "phase-1-blind/fixture.json")
    if a.phase1_review:
        phase1 = load(a.phase1_review); Draft202012Validator(schema).validate(phase1); validate_phase1_review(phase1, phase1_fixture); result["phase1"] = "valid_locked"
    if a.phase2_review:
        if not a.phase1_review: raise ValueError("fase 2 requiere fase 1")
        phase2 = load(a.phase2_review); Draft202012Validator(schema).validate(phase2); validate_phase2_review(phase2, load(a.package_root / "phase-2-geometry/fixture.json"), phase1); result["phase2"] = "valid_reviewed"
    print(json.dumps(result, ensure_ascii=False, sort_keys=True)); return 0


if __name__ == "__main__": raise SystemExit(main())
