#!/usr/bin/env python3
"""Materializa fixture ciega D115.1 de 50 imágenes y 27 interiores; no usa labels."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value: object) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--package-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise ValueError("fixture D115.1 ya existe")
    package_path = args.package_root / "package.json"
    package = json.loads(package_path.read_text())
    media = args.output_root / "media"
    media.mkdir(parents=True)
    views = []
    for candidate in package["candidates"]:
        for view in candidate["views"]:
            source = args.package_root / "phase-2-geometry" / view["path"]
            if sha(source) != view["sha256"] or source.stat().st_size != view["size_bytes"]:
                raise ValueError("imagen D115.1 corrupta")
            image_ref = "I" + hashlib.sha256(("d1151-image|" + view["sha256"]).encode()).hexdigest()[:12].upper()
            candidate_ref = "C" + hashlib.sha256(("d1151-candidate|" + candidate["candidate_id"]).encode()).hexdigest()[:12].upper()
            association_ref = "A" + hashlib.sha256(("d1151-association|" + candidate["candidate_id"] + "|" + view["sha256"]).encode()).hexdigest()[:12].upper()
            destination = media / f"{image_ref}.jpg"
            shutil.copyfile(source, destination)
            context = {"association_ref": association_ref, "association_mode": "STRICT_INTERIOR" if view["strict_interior"] else "PROXY_EXTERIOR", "geometry_gate": "SUPPORTED" if view["strict_interior"] else "LIMITED", "ambiguity_gate": "UNIQUE" if view["ambiguity_status"] == "spatially_unique" else "NOT_UNIQUE_OR_UNKNOWN", "geometry_source_sha256": sha(package_path)}
            views.append({"candidate_ref": candidate_ref, "image_ref": image_ref, "image_sha256": view["sha256"], "logical_path": f"media/{image_ref}.jpg", "size_bytes": view["size_bytes"], "association_context": context})
    views.sort(key=lambda row: row["image_sha256"])
    fixture = {"schema_version": "1.0", "contract_version": "d1151-semantic-blind-fixture-v1", "fixture_id": "", "view_count": len(views), "strict_interior_count": sum(row["association_context"]["association_mode"] == "STRICT_INTERIOR" for row in views), "privacy": {"human_labels_present": False, "ground_truth_present": False, "query_text_present": False, "location_identity_present": False, "coordinates_present": False, "rankings_present": False, "scores_present": False}, "views": views}
    fixture["fixture_id"] = "d1151-fixture-sha256-" + digest({key: value for key, value in fixture.items() if key != "fixture_id"})
    (args.output_root / "fixture.json").write_bytes(canonical_bytes(fixture) + b"\n")
    checksums = [f"{sha(path)}  {path.relative_to(args.output_root)}" for path in sorted(args.output_root.rglob("*")) if path.is_file() and path.name != "CHECKSUMS.sha256"]
    (args.output_root / "CHECKSUMS.sha256").write_text("\n".join(checksums) + "\n")
    print(json.dumps({"fixture_id": fixture["fixture_id"], "views": len(views), "strict_interiors": fixture["strict_interior_count"], "fixture_sha256": sha(args.output_root / "fixture.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
