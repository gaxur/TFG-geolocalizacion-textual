#!/usr/bin/env python3
"""Elimina solo imágenes browser-check DQ-PILOT.4 expresamente autorizadas."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

CONTRACT = "dq-pilot4-docker-image-removal-authorization-v1"


def docker_json(*arguments: str):
    return json.loads(subprocess.check_output(["docker", *arguments], text=True))


def container_references(image_id: str) -> list[str]:
    output = subprocess.check_output(
        ["docker", "ps", "-a", "--no-trunc", "--filter", f"ancestor={image_id}", "--format", "{{.ID}}"],
        text=True,
    )
    return [line for line in output.splitlines() if line]


def inspect_candidate(image_id: str, expected_labels: dict[str, str]) -> dict:
    document = docker_json("image", "inspect", image_id)[0]
    actual_id = document["Id"]
    labels = document.get("Config", {}).get("Labels") or {}
    references = container_references(actual_id)
    reasons = []
    if actual_id != image_id:
        reasons.append("image_id_mismatch")
    if document.get("RepoTags"):
        reasons.append("image_has_tags")
    if document.get("RepoDigests"):
        reasons.append("image_has_digests")
    if labels != expected_labels:
        reasons.append("labels_mismatch")
    if references:
        reasons.append("container_references_present")
    if document.get("Architecture") != "arm64" or document.get("Os") != "linux":
        reasons.append("platform_mismatch")
    return {
        "image_id": actual_id,
        "created": document.get("Created"),
        "labels": labels,
        "container_references": references,
        "eligible": not reasons,
        "reasons": reasons,
    }


def load_authorization(path: Path) -> dict:
    document = json.loads(path.read_text(encoding="utf-8"))
    if (
        document.get("contract_version") != CONTRACT
        or document.get("approved") is not True
        or document.get("force_removal_permitted") is not False
        or document.get("containers_permitted") is not False
        or document.get("volumes_permitted") is not False
        or document.get("build_cache_permitted") is not False
        or document.get("other_images_permitted") is not False
        or document.get("one_shot") is not True
        or document.get("reusable") is not False
        or document.get("authorization_consumed") is not False
        or not document.get("allowed_image_ids")
    ):
        raise SystemExit("autorización Docker ausente o incompatible; no se eliminó nada")
    return document


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    authorization = json.loads(args.authorization.read_text(encoding="utf-8"))
    if authorization.get("contract_version") != CONTRACT:
        raise SystemExit("contrato de autorización Docker incompatible")
    image_ids = authorization.get("allowed_image_ids", [])
    labels = authorization.get("expected_labels", {})
    inspected = []
    for image_id in image_ids:
        try:
            inspected.append(inspect_candidate(image_id, labels))
        except subprocess.CalledProcessError:
            inspected.append({"image_id": image_id, "eligible": False, "reasons": ["image_missing_or_uninspectable"]})
    free_before = shutil.disk_usage("/").free
    report = {
        "status": "PREFLIGHT_PASS" if all(row["eligible"] for row in inspected) else "PREFLIGHT_BLOCKED",
        "free_bytes": free_before,
        "target_available_bytes": authorization.get("target_available_bytes"),
        "candidate_count": len(image_ids),
        "inspected": inspected,
        "resources_modified": False,
    }
    if args.preflight_only:
        print(json.dumps(report, sort_keys=True))
        return 0 if report["status"] == "PREFLIGHT_PASS" else 2
    if not args.execute:
        raise SystemExit("use --preflight-only o --execute; no se eliminó nada")
    load_authorization(args.authorization)
    if report["status"] != "PREFLIGHT_PASS":
        raise SystemExit("preflight Docker bloqueado; no se eliminó nada")

    removed = []
    target = int(authorization["target_available_bytes"])
    for image_id in image_ids:
        free_now = shutil.disk_usage("/").free
        if free_now >= target:
            break
        current = inspect_candidate(image_id, labels)
        if not current["eligible"]:
            raise SystemExit(f"estado cambió antes de eliminar {image_id}; ejecución detenida")
        result = subprocess.run(
            ["docker", "image", "rm", image_id],
            check=True,
            capture_output=True,
            text=True,
        )
        free_after_image = shutil.disk_usage("/").free
        removed.append({
            "image_id": image_id,
            "free_bytes_before": free_now,
            "free_bytes_after": free_after_image,
            "physical_bytes_recovered": max(0, free_after_image - free_now),
            "docker_stdout": result.stdout.strip().splitlines(),
            "docker_stderr": result.stderr.strip().splitlines(),
            "docker_returncode": result.returncode,
        })
    free_after = shutil.disk_usage("/").free
    print(json.dumps({"status": "TARGET_REACHED" if free_after >= target else "AUTHORIZED_LIST_EXHAUSTED_TARGET_NOT_REACHED", "free_bytes_before": free_before, "free_bytes_after": free_after, "target_available_bytes": target, "removed": removed, "build_cache_modified": False, "containers_modified": False, "volumes_modified": False}, sort_keys=True))
    return 0 if free_after >= target else 3


if __name__ == "__main__":
    raise SystemExit(main())
