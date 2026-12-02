#!/usr/bin/env python3
"""Valida y congela una anotación D114.3 contra los artefactos custodiales exactos."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


EXPECTED_SAMPLE_SHA256 = "3209300bf67facb570e08c8dbcea6a2667d040b612a7171b7cbc3d65cfa2c3af"
EXPECTED_SAMPLE_ID = "d1143-sample-sha256-fb12667af9082fac0f3f7c8223617cf6e72221e22df22c3b3e5594fca9245728"
EXPECTED_FIXTURE_SHA256 = "905ae07e127a291490be90fe1391c27c3ee45480ec46c0f658e9b01475b5022c"
EXPECTED_FIXTURE_ID = "d1143-annotation-fixture-sha256-bfe4269e69091962e4a5a074b545df3242078cdd0b4a06da06e7a05a5182af38"


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha(path: Path) -> str:
    return sha_bytes(path.read_bytes())


def atomic_write(path: Path, value: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        Path(temporary).unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--custodial-root", type=Path, required=True)
    parser.add_argument("--annotation", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise ValueError("output de anotación D114.3 ya existe")
    root = Path(__file__).resolve().parents[1]
    fixture_path = args.custodial_root / "blind-annotation" / "fixture.json"
    sample_path = args.custodial_root / "sample-manifest.json"
    instructions_path = args.custodial_root / "blind-annotation" / "INSTRUCTIONS_ES.md"
    annotation_schema_path = root / "schemas/mapillary_quality_human_annotation_d1143.schema.json"
    commit_schema_path = root / "schemas/mapillary_quality_human_annotation_commit_d1143.schema.json"
    if sha(sample_path) != EXPECTED_SAMPLE_SHA256 or sha(fixture_path) != EXPECTED_FIXTURE_SHA256:
        raise ValueError("identidad custodial D114.3 inesperada")
    sample = json.loads(sample_path.read_text())
    fixture = json.loads(fixture_path.read_text())
    if sample["sample_id"] != EXPECTED_SAMPLE_ID or fixture["fixture_id"] != EXPECTED_FIXTURE_ID:
        raise ValueError("ID custodial D114.3 inesperado")
    expected_ids, image_rows = [], []
    blind_root = args.custodial_root / "blind-annotation"
    for row in fixture["views"]:
        logical = Path(row["logical_path"])
        if logical.is_absolute() or ".." in logical.parts:
            raise ValueError("ruta de imagen ciega insegura")
        image = blind_root / logical
        if image.is_symlink() or not image.is_file() or sha(image) != row["image_sha256"] or image.stat().st_size != row["size_bytes"]:
            raise ValueError(f"imagen ciega inválida {row['blind_view_id']}")
        expected_ids.append(row["blind_view_id"])
        image_rows.append({"blind_view_id": row["blind_view_id"], "image_sha256": row["image_sha256"], "size_bytes": row["size_bytes"]})
    if len(expected_ids) != 24 or len(set(expected_ids)) != 24 or len({row["image_sha256"] for row in image_rows}) != 24:
        raise ValueError("fixture ciego no contiene 24 vistas únicas")
    raw = args.annotation.read_bytes()
    annotation = json.loads(raw)
    annotation_schema = json.loads(annotation_schema_path.read_text())
    Draft202012Validator(annotation_schema, format_checker=FormatChecker()).validate(annotation)
    actual = [row["blind_view_id"] for row in annotation["records"]]
    if annotation["fixture_id"] != fixture["fixture_id"] or len(actual) != len(set(actual)) or set(actual) != set(expected_ids):
        raise ValueError("anotación no cubre exactamente el fixture ciego")
    contaminated = any(annotation["blinding_attestation"].values())
    commit = {
        "schema_version": "1.0",
        "contract_version": "d1143-mapillary-quality-human-annotation-commit-v1",
        "status": "committed_before_new_model_outputs",
        "sample_id": sample["sample_id"],
        "sample_manifest_sha256": sha(sample_path),
        "fixture_id": fixture["fixture_id"],
        "fixture_sha256": sha(fixture_path),
        "instructions_sha256": sha(instructions_path),
        "annotation_schema_sha256": sha(annotation_schema_path),
        "validator_sha256": sha(Path(__file__)),
        "source_annotation_sha256": sha_bytes(raw),
        "annotation_commitment": "sha256:" + sha_bytes(canonical(annotation)),
        "record_count": len(actual),
        "image_set_commitment": "sha256:" + sha_bytes(canonical(sorted(image_rows, key=lambda row: row["blind_view_id"]))),
        "contaminated": contaminated,
        "annotation": annotation,
    }
    commit_schema = json.loads(commit_schema_path.read_text())
    # Resolve the single local reference explicitly to avoid network schema resolution.
    inline_schema = json.loads(json.dumps(commit_schema))
    inline_schema["properties"]["annotation"] = annotation_schema
    Draft202012Validator(inline_schema, format_checker=FormatChecker()).validate(commit)
    args.output_root.mkdir(parents=True)
    commit_path = args.output_root / "human-annotation-commit.json"
    atomic_write(commit_path, json.dumps(commit, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False).encode() + b"\n")
    checksums = f"{sha(commit_path)}  human-annotation-commit.json\n"
    atomic_write(args.output_root / "CHECKSUMS.sha256", checksums.encode())
    print(json.dumps({"status": commit["status"], "records": len(actual), "contaminated": contaminated, "annotation_commitment": commit["annotation_commitment"], "commit_sha256": sha(commit_path)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
