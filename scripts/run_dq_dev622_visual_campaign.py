#!/usr/bin/env python3
"""Runner V7 corregido; DQ-DEV.6.22 solo permite preflight validate-only."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.dq_dev622_environment import IMAGE, IMAGE_ID, POLICY, environment_arguments, sha256, tmpfs_arguments

CONTAINER = ROOT / "scripts/run_dq_dev622_visual_container.py"
WORKER = ROOT / "scripts/qwen3_vl_visual_question_worker_v9.py"
WORKER_SUPPORT = ROOT / "research/dialoguevpr_visual_worker_v9.py"
POLICY_V7 = ROOT / "research/dialoguevpr_visual_answerability_v7.py"
PROTOCOL_SHA256 = "d841651d7bfe236b37b73b29f9e3214549b29ab835ddb77e570102f9eeeacdf9"
COHORT_SHA256 = "57fecb72a9074c5ec5454cbb7d032f0011daff09f27b20358d441e22599c84bc"
RANKINGS_SHA256 = "94324000e452e0a7c60bf8edae6097fb2e7eea2eccbb53c9c6b80c4e45acfdb9"
HISTORICAL_AUTHORIZATIONS = {
    "10490ddfc467f73ddb3e927ebba24c409eb2d587b489df744d86fbc9ea4e432b",
    "b19c3e9dbdfc5f41f471bffbb711b891d614719075702af7386edc1fe596c553",
    "1f9cd1c2098c841101333f56a9adb6f169d711a53da22113e0e1b03eb18ee970",
}


def tree_sha(path: Path) -> str:
    rows = [{"path": item.relative_to(path).as_posix(), "sha256": sha256(item)} for item in sorted(candidate for candidate in path.rglob("*") if candidate.is_file())]
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def atomic(path: Path, document: dict) -> None:
    payload = (json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if path.exists():
        if path.read_bytes() != payload:
            raise SystemExit(f"artefacto existente divergente: {path}")
        return
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with temporary.open("xb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


def dependency_mounts(xgrammar_site: Path) -> list[str]:
    result = []
    for name in ("xgrammar", "xgrammar-0.2.1.dist-info", "tvm_ffi", "apache_tvm_ffi-0.1.9.dist-info"):
        result.extend(("-v", f"{(xgrammar_site / name).resolve()}:/opt/dq622-deps/{name}:ro"))
    return result


def docker_command(*, mode: str, campaign_root: Path, pilot: Path, authorization: Path, images: Path, model: Path, xgrammar_site: Path, run_root: Path, cohort_root: Path) -> list[str]:
    if mode not in {"validate", "execute"}:
        raise ValueError("modo DQ-DEV.6.22 desconocido")
    command = ["docker", "run", "--rm"]
    if mode == "execute":
        command.extend(("--gpus", "all"))
    command.extend(("--network", "none", "--read-only", "--cap-drop", "ALL"))
    command.extend(tmpfs_arguments())
    command.extend(environment_arguments())
    command.extend(("-v", f"{ROOT.resolve()}:/workspace/integrated:ro", "-v", f"{pilot.resolve()}:/pilot:ro", "-v", f"{campaign_root.resolve()}:/campaign:ro", "-v", f"{cohort_root.resolve()}:/cohort:ro", "-v", f"{authorization.resolve()}:/authorization/authorization.json:ro", "-v", f"{images.resolve()}:/authorized-images:ro", "-v", f"{model.resolve()}:/model:ro"))
    command.extend(dependency_mounts(xgrammar_site))
    command.extend(("-v", f"{run_root.resolve()}:/run-output:rw", "-w", "/workspace/integrated", "--entrypoint", "python", IMAGE, "/workspace/integrated/scripts/run_dq_dev622_visual_container.py", "--cache-policy", "/workspace/integrated/config/dq_dev66_triton_cache_policy.json", "--runtime-output-parent", "/run-output", "--campaign-manifest", "/campaign/manifest.json", "--visual-protocol", "/cohort/visual-protocol.json", "--cohort", "/cohort/cohort.json", "--rankings-manifest", "/cohort/rankings-manifest.json", "--profile", "/pilot/profile.json", "--authorization", "/authorization/authorization.json", "--root", "/pilot", "--authorized-images", "/authorized-images", "--model-root", "/model", "--output-root", "/run-output/worker"))
    return command


def validate_authorization(document: dict | None, *, mode: str, authorization_sha256: str | None = None) -> None:
    if mode == "validate":
        if document is None:
            raise ValueError("solicitud de autorización ausente")
        expected = {"status": "PENDING_NEW_EXPLICIT_AUTHORIZATION", "approved": False, "gpu_authorized": False}
        if any(document.get(key) != value for key, value in expected.items()):
            raise ValueError("preflight requiere solicitud pendiente no aprobada")
        if authorization_sha256 in HISTORICAL_AUTHORIZATIONS or document.get("authorization_consumed") is True:
            raise ValueError("autorización histórica o consumida")
        return
    if document is None:
        raise ValueError("autorización explícita ausente")
    expected = {"status": "OPERATOR_AUTHORIZED", "approved": True, "gpu_authorized": True, "runner_sha256": sha256(Path(__file__))}
    if any(document.get(key) != value for key, value in expected.items()) or authorization_sha256 in HISTORICAL_AUTHORIZATIONS or document.get("authorization_consumed") is True:
        raise ValueError("autorización de ejecución incompatible o consumida")


def validate_host(*, mode: str, campaign_root: Path, pilot: Path, authorization: Path, images: Path, model: Path, xgrammar_site: Path, run_root: Path, cohort_root: Path) -> dict:
    if run_root.exists():
        raise ValueError("output de preflight/ejecución ya existe")
    for path, label in ((campaign_root, "campaña"), (pilot, "paquete"), (images, "imágenes"), (model, "modelo"), (xgrammar_site, "dependencias"), (cohort_root, "cohorte")):
        if not path.is_dir() or path.is_symlink():
            raise ValueError(f"{label} ausente o inseguro")
    if not authorization.is_file() or authorization.is_symlink():
        raise ValueError("solicitud/autorización ausente o insegura")
    auth = json.loads(authorization.read_text())
    validate_authorization(auth, mode=mode, authorization_sha256=sha256(authorization))
    observed = subprocess.run(("docker", "image", "inspect", IMAGE, "--format", "{{.Id}}"), capture_output=True, text=True, check=True, timeout=15).stdout.strip()
    if observed != IMAGE_ID:
        raise ValueError("identidad Docker F511 divergente")
    manifest = json.loads((campaign_root / "manifest.json").read_text())
    expected = {"runner_sha256": sha256(Path(__file__)), "container_sha256": sha256(CONTAINER), "worker_sha256": sha256(WORKER), "worker_support_sha256": sha256(WORKER_SUPPORT), "policy_sha256": sha256(POLICY_V7), "protocol_sha256": sha256(cohort_root / "visual-protocol.json"), "cohort_sha256": sha256(cohort_root / "cohort.json"), "rankings_manifest_sha256": sha256(cohort_root / "rankings-manifest.json")}
    if any(manifest.get(key) != value for key, value in expected.items()):
        raise ValueError("identidad del runner o artefactos congelados divergente")
    if expected["protocol_sha256"] != PROTOCOL_SHA256 or expected["cohort_sha256"] != COHORT_SHA256 or expected["rankings_manifest_sha256"] != RANKINGS_SHA256:
        raise ValueError("protocolo/cohorte/rankings históricos divergentes")
    dependency_names = ("xgrammar", "xgrammar-0.2.1.dist-info", "tvm_ffi", "apache_tvm_ffi-0.1.9.dist-info")
    dependencies = {}
    for name in dependency_names:
        path = xgrammar_site / name
        if not path.is_dir() or path.is_symlink():
            raise ValueError(f"dependencia ausente o insegura: {name}")
        dependencies[name] = tree_sha(path)
    return {**expected, "image": IMAGE, "image_id": IMAGE_ID, "cache_policy_sha256": sha256(POLICY), "dependencies": dependencies, "authorization_request_sha256": sha256(authorization)}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("validate", "execute"), required=True)
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--pilot-root", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--authorized-images", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--xgrammar-site", type=Path, required=True)
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--cohort-root", type=Path, required=True)
    args = parser.parse_args()
    if args.mode != "validate":
        raise SystemExit("DQ-DEV.6.22 no autoriza execute; requiere supervisor y autorización futuros")
    identity = validate_host(mode=args.mode, campaign_root=args.campaign_root, pilot=args.pilot_root, authorization=args.authorization, images=args.authorized_images, model=args.model_root, xgrammar_site=args.xgrammar_site, run_root=args.run_root, cohort_root=args.cohort_root)
    args.run_root.mkdir(parents=True)
    args.run_root.chmod(0o777)
    command = docker_command(mode=args.mode, campaign_root=args.campaign_root, pilot=args.pilot_root, authorization=args.authorization, images=args.authorized_images, model=args.model_root, xgrammar_site=args.xgrammar_site, run_root=args.run_root, cohort_root=args.cohort_root)
    before = subprocess.run(("nvidia-smi", "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader,nounits"), capture_output=True, text=True).stdout.splitlines()
    started = time.perf_counter()
    process = subprocess.run(command, capture_output=True, text=True, timeout=120)
    after = subprocess.run(("nvidia-smi", "--query-compute-apps=pid,process_name,used_memory", "--format=csv,noheader,nounits"), capture_output=True, text=True).stdout.splitlines()
    pass_marker = "DQ_DEV622_EQUIVALENT_PREFLIGHT_PASS" in process.stdout and '"status": "VALIDATION_PASS"' in process.stdout and "DQ_DEV622_POST_WORKER_PASS" in process.stdout
    report = {"schema_version": "1.0", "contract_version": "dq-dev622-equivalent-preflight-v1", "status": "PASS" if process.returncode == 0 and pass_marker and not before and not after else "FAIL", "identity": identity, "command": command, "returncode": process.returncode, "duration_ms": (time.perf_counter() - started) * 1000, "stdout": process.stdout[-65536:], "stderr": process.stderr[-65536:], "authorization_consumed": False, "attempt_created": False, "gpu_requested": False, "compute_processes_before": before, "compute_processes_after": after, "cuda_initialized": False, "model_loads": 0, "physical_inferences": 0, "generated_tokens": 0}
    atomic(args.run_root / "preflight.json", report)
    print(json.dumps({"status": report["status"], "preflight_sha256": sha256(args.run_root / "preflight.json")}, sort_keys=True))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
