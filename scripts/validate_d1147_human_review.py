#!/usr/bin/env python3
"""Valida submission ciega D114.7 y materializa revisión D114.6 con SHA custodial."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--submission", type=Path, required=True)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--delivery-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("output D114.7 ya existe")
    root = Path(__file__).resolve().parents[1]
    submission_schema = json.loads((root / "schemas/d1147_visual_diagnostic_submission.schema.json").read_text())
    final_schema = json.loads((root / "schemas/d1146_visual_diagnostic_review.schema.json").read_text())
    submission = json.loads(args.submission.read_text())
    ledger = json.loads(args.ledger.read_text())
    Draft202012Validator(submission_schema, format_checker=FormatChecker()).validate(submission)
    if submission["fixture_id"] != ledger["fixture_id"]:
        raise ValueError("submission y ledger no coinciden")
    by_id = {row["review_id"]: row for row in ledger["records"]}
    actual = [row["review_id"] for row in submission["records"]]
    if len(actual) != len(set(actual)) or set(actual) != set(by_id):
        raise ValueError("submission no cubre los 26 IDs exactos")
    for review_id, record in by_id.items():
        image = args.delivery_root / "media" / f"{review_id}.jpg"
        if not image.is_file() or image.is_symlink() or sha(image) != record["image_sha256"] or image.stat().st_size != record["size_bytes"]:
            raise ValueError(f"imagen de entrega inválida: {review_id}")
    records = []
    for row in submission["records"]:
        records.append({"image_sha256": by_id[row["review_id"]]["image_sha256"], **{key: value for key, value in row.items() if key not in {"review_id", "image_rendered", "review_status"}}})
    final = {"schema_version": "1.0", "contract_version": "d1146-visual-diagnostic-review-v1", "status": "human_reviewed", "reviewer_pseudonym": submission["reviewer_pseudonym"], "records": records}
    Draft202012Validator(final_schema).validate(final)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(final, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"records": 26, "output_sha256": sha(args.output), "source_submission_sha256": sha(args.submission)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
