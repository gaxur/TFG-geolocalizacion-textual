#!/usr/bin/env python3
"""Materializa fixture ciega y autorización D114.3; no importa Torch ni ejecuta modelos."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value: object) -> str:
    return hashlib.sha256(canonical(value)).hexdigest()


def sha(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def write(path: Path, value: object) -> None:
    path.write_bytes(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode() + b"\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample-manifest", type=Path, required=True)
    parser.add_argument("--private-ledger", type=Path, required=True)
    parser.add_argument("--d111-package-root", type=Path, required=True)
    parser.add_argument("--human-commit", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--worker", type=Path, required=True)
    parser.add_argument("--wrapper", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise ValueError("output de preparación D114.3 ya existe")
    root = Path(__file__).resolve().parents[4]
    sample = json.loads(args.sample_manifest.read_text())
    ledger = json.loads(args.private_ledger.read_text())
    human_commit = json.loads(args.human_commit.read_text())
    request = json.loads(args.request.read_text())
    if sha(args.sample_manifest) != request["sample"]["sample_manifest_sha256"]:
        raise ValueError("sample manifest no coincide con request D114.3")
    if human_commit["status"] != "committed_before_new_model_outputs" or human_commit["contaminated"]:
        raise ValueError("anotación humana ausente o contaminada")
    pending = [row for row in sample["views"] if row["inference_status"] == "PHYSICAL_INFERENCE_REQUIRED"]
    if len(pending) != 62 or len({row["image_sha256"] for row in pending}) != 62:
        raise ValueError("la muestra no contiene exactamente 62 inferencias pendientes únicas")
    d111_sources = {}
    package = json.loads((args.d111_package_root / "package.json").read_text())
    for candidate in package["candidates"]:
        for view in candidate["views"]:
            d111_sources[view["sha256"]] = args.d111_package_root / "phase-2-geometry" / view["path"]
    cache_sources = {row["image_sha256"]: Path(row["source_path"]) for row in ledger["records"]}
    media = args.output_root / "media"
    media.mkdir(parents=True)
    views = []
    for row in pending:
        image_sha = row["image_sha256"]
        source = d111_sources.get(image_sha) or cache_sources.get(image_sha)
        if source is None or not source.is_file() or source.is_symlink() or sha(source) != image_sha:
            raise ValueError(f"imagen pendiente ausente o corrupta {image_sha}")
        view_ref = "N" + hashlib.sha256(f"D114.3|gpu-v1|{image_sha}".encode()).hexdigest()[:12].upper()
        destination = media / f"{view_ref}.jpg"
        shutil.copyfile(source, destination)
        views.append({"view_ref": view_ref, "logical_path": f"media/{view_ref}.jpg", "image_sha256": image_sha, "size_bytes": destination.stat().st_size})
    fixture = {
        "schema_version": "1.0",
        "contract_version": "d1143-blind-quality-fixture-v1",
        "fixture_id": "",
        "sample_id": sample["sample_id"],
        "view_count": 62,
        "privacy": {
            "human_labels_present": False,
            "candidate_ids_present": False,
            "query_text_present": False,
            "geometry_present": False,
            "rankings_present": False,
            "scores_present": False,
            "ground_truth_present": False,
            "relevance_present": False,
            "representativeness_present": False
        },
        "views": views,
    }
    fixture["fixture_id"] = "d1143-fixture-sha256-" + digest({key: value for key, value in fixture.items() if key != "fixture_id"})
    write(args.output_root / "fixture.json", fixture)
    components = {
        "request_sha256": sha(args.request),
        "sample_manifest_sha256": sha(args.sample_manifest),
        "human_commit_sha256": sha(args.human_commit),
        "policy_sha256": sha(root / "config/automatic_quality_gate_d114_v1.json"),
        "schema_sha256": sha(root / "schemas/automatic_quality_observation_d114.schema.json"),
        "contract_sha256": sha(root / "research/automatic_quality_contract_d114.py"),
        "worker_core_sha256": sha(root / "research/automatic_quality_worker_d114.py"),
        "worker_sha256": sha(args.worker),
        "wrapper_sha256": sha(args.wrapper),
        "xgrammar_sha256": sha(root / "src/tfg_phase0/xgrammar_guidance.py"),
        "fixture_sha256": sha(args.output_root / "fixture.json"),
        "d1142_run_sha256": sha(Path("/tmp/opencode/d1142-quality-gpu-execution-v1/run/run.json")),
        "d1142_commit_sha256": sha(Path("/tmp/opencode/d1142-quality-gpu-execution-v1/run/commit.json")),
    }
    authorization = {
        "schema_version": "1.0",
        "contract_version": "d1143-quality-gpu-authorization-v1",
        "authorization_id": "",
        "status": "OPERATOR_AUTHORIZED",
        "approved": True,
        "gpu_authorized": True,
        "authorization_origin": "explicit_user_message_d1143_62_inferences",
        "components": components,
        "model": {
            "model_id": "Qwen/Qwen3-VL-8B-Instruct",
            "revision": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
            "dtype": "bfloat16",
            "attention": "sdpa",
            "local_files_only": True
        },
        "generation": {"engine": "xgrammar", "do_sample": False, "maximum_new_tokens": 96, "maximum_model_loads": 1, "maximum_inferences": 62, "maximum_calls_per_image": 1, "retries": 0},
        "limits": {"maximum_model_loads": 1, "maximum_inferences": 62, "maximum_calls_per_image": 1, "retries": 0, "maximum_wall_seconds": 600, "stop_after_more_than_errors_in_first_five": 2},
        "constraints": dict(request["constraints"]),
        "output_root_must_not_exist": True,
    }
    authorization["authorization_id"] = "d1143-authorization-sha256-" + digest({key: value for key, value in authorization.items() if key != "authorization_id"})
    write(args.output_root / "authorization.json", authorization)
    checksums = []
    for path in sorted(args.output_root.rglob("*")):
        if path.is_file() and path.name != "CHECKSUMS.sha256":
            checksums.append(f"{sha(path)}  {path.relative_to(args.output_root)}")
    (args.output_root / "CHECKSUMS.sha256").write_text("\n".join(checksums) + "\n")
    print(json.dumps({"fixture_id": fixture["fixture_id"], "authorization_id": authorization["authorization_id"], "views": 62, "fixture_sha256": components["fixture_sha256"], "authorization_sha256": sha(args.output_root / "authorization.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
