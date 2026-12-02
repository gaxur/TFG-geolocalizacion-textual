#!/usr/bin/env python3
"""Ejecuta H28/E0 V8 una vez, con tres modelos secuenciales y cero retries."""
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
from scripts.dq_dev622_environment import IMAGE, IMAGE_ID, environment_arguments, tmpfs_arguments
from scripts.run_dq_dev622_visual_campaign import atomic, dependency_mounts, tree_sha
from scripts.run_dq_dev66_visual_docker import gpu_snapshot
from src.tfg_phase0.dialogue_freetext_v1 import build_freetext_prompt, render_literal_transcript
from src.tfg_phase0.question_policy import normalize_visual_v10_result
from src.tfg_phase0.visual_question_runtime_v8 import VisualContextBuilderV8, canonical, sha

PLAN_SHA256 = "838ba5448271cfae1f3695159b9c9d23dd8e668dd13f020b49ccb084b5a4afa9"
RUNTIME_PROFILE_SHA256 = "308b1c3e8f36f231081b93774ffaee01b170a59b1faf911d487bf2a0fc7d3bb7"


def now_ms() -> float:
    return time.time() * 1000


def run_command(command: list[str], *, timeout: int) -> tuple[subprocess.CompletedProcess, float, list]:
    started = time.perf_counter(); process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True); snapshots = []
    while process.poll() is None:
        snapshots.append({"elapsed_ms": (time.perf_counter() - started) * 1000, "processes": gpu_snapshot()})
        if time.perf_counter() - started > timeout:
            process.kill(); stdout, stderr = process.communicate(); return subprocess.CompletedProcess(command, -9, stdout, stderr + "\ntimeout"), (time.perf_counter() - started) * 1000, snapshots
        time.sleep(1)
    stdout, stderr = process.communicate(); return subprocess.CompletedProcess(command, process.returncode, stdout, stderr), (time.perf_counter() - started) * 1000, snapshots


def base_docker() -> list[str]:
    return ["docker", "run", "--rm", "--gpus", "all", "--network", "none", "--read-only", "--cap-drop", "ALL"]


def qwen_command(args, request: Path, output: Path) -> list[str]:
    return [*base_docker(), "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=4g", "-e", "HOME=/tmp/qwen-home", "-e", "HF_HOME=/tmp/qwen-hf", "-e", "HF_HUB_OFFLINE=1", "-e", "TRANSFORMERS_OFFLINE=1", "-e", "PYTHONPATH=/workspace/integrated", "-v", f"{ROOT.resolve()}:/workspace/integrated:ro", "-v", f"{args.qwen_model.resolve()}:/model:ro", "-v", f"{request.parent.resolve()}:/run-output:rw", "-w", "/workspace/integrated", "--entrypoint", "python", IMAGE, "/workspace/integrated/scripts/run_dialogue_freetext_worker.py", "--request", f"/run-output/{request.name}", "--model", "/model", "--output", f"/run-output/{output.name}"]


def ct2l_command(args, request: Path, output: Path) -> list[str]:
    return [*base_docker(), "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=4g", "-e", "HOME=/tmp/ct2l-home", "-e", "HF_HOME=/tmp/ct2l-hf", "-e", "PYTHONPATH=/workspace/integrated", "-e", "GIT_CONFIG_COUNT=1", "-e", "GIT_CONFIG_KEY_0=safe.directory", "-e", "GIT_CONFIG_VALUE_0=/workspace/integrated/external/CVG-Text", "-v", f"{ROOT.resolve()}:/workspace/integrated:ro", "-v", f"{(args.project_resources / 'data').resolve()}:/workspace/integrated/data:ro", "-v", f"{(args.project_resources / 'checkpoints').resolve()}:/workspace/integrated/checkpoints:ro", "-v", f"{(args.project_resources / 'external').resolve()}:/workspace/integrated/external:ro", "-v", f"{args.clip_weights.resolve()}:/clip/ViT-L-14-336px.pt:ro", "-v", f"{request.parent.resolve()}:/run-output:rw", "-w", "/workspace/integrated", "--entrypoint", "python", IMAGE, "/workspace/integrated/scripts/run_mvp_dialogue_worker.py", "ct2l", "--request", f"/run-output/{request.name}", "--runtime-config", "/workspace/integrated/config/madrid_f46_retriever.json", "--region-config", "/workspace/integrated/config/madrid.yaml", "--clip", "/clip/ViT-L-14-336px.pt", "--cvg-utils-sha256", "18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597", "--output", f"/run-output/{output.name}"]


def visual_command(args, package: Path, auth: Path, output_parent: Path) -> list[str]:
    command = base_docker(); command.extend(tmpfs_arguments()); command.extend(environment_arguments()); command.extend(["-v", f"{ROOT.resolve()}:/workspace/integrated:ro", "-v", f"{package.resolve()}:/pilot:ro", "-v", f"{auth.resolve()}:/authorization/authorization.json:ro", "-v", f"{args.cache_root.resolve()}:/authorized-images:ro", "-v", f"{args.visual_model.resolve()}:/model:ro"]); command.extend(dependency_mounts(args.xgrammar_site)); command.extend(["-v", f"{output_parent.resolve()}:/run-output:rw", "-w", "/workspace/integrated", "--entrypoint", "python", IMAGE, "/workspace/integrated/scripts/run_dq_dev631_visual_container.py", "--profile", "/pilot/profile.json", "--authorization", "/authorization/authorization.json", "--root", "/pilot", "--authorized-images", "/authorized-images", "--model-root", "/model", "--output-root", "/run-output/worker"]); return command


def validate(args):
    plan, auth, preflight = (json.loads(path.read_text()) for path in (args.plan, args.authorization, args.resource_preflight))
    required = {"contract_version": "dq-dev631-h28-e0-authorization-v1", "status": "OPERATOR_AUTHORIZED", "approved": True, "gpu_authorized": True, "plan_sha256": PLAN_SHA256, "preflight_sha256": sha(args.resource_preflight), "execution_supervisor_sha256": sha(Path(__file__)), "query_id": "H28", "stage": "E0", "maximum_calls": 3, "maximum_model_loads": 3, "qwen_text_calls": 1, "ct2l_calls": 1, "qwen3_vl_calls": 1, "automatic_retries": 0, "fallback_permitted": False, "batching": False, "human_answers_permitted": False, "e1_permitted": False}
    if sha(args.plan) != PLAN_SHA256 or any(auth.get(key) != value for key, value in required.items()): raise SystemExit("identidad/autorización DQ-DEV.6.31 incompatible")
    if preflight.get("status") != "PASS" or preflight.get("resources", {}).get("compute_processes") != [] or args.output_root.exists(): raise SystemExit("preflight/output DQ-DEV.6.31 incompatible")
    runtime_profile = json.loads((args.runtime_root / "runtime-profile.json").read_text())
    if sha(args.runtime_root / "runtime-profile.json") != RUNTIME_PROFILE_SHA256: raise SystemExit("runtime profile divergente")
    observed = subprocess.run(["docker", "image", "inspect", IMAGE, "--format", "{{.Id}}"], capture_output=True, text=True, check=True).stdout.strip()
    if observed != IMAGE_ID or gpu_snapshot(): raise SystemExit("F511/compute incompatible")
    return plan, auth, runtime_profile


def main() -> int:
    p = argparse.ArgumentParser(); p.add_argument("--mode", choices=("dry-run", "execute"), required=True); p.add_argument("--plan", type=Path, required=True); p.add_argument("--authorization", type=Path, required=True); p.add_argument("--resource-preflight", type=Path, required=True); p.add_argument("--runtime-root", type=Path, required=True); p.add_argument("--qwen-model", type=Path, required=True); p.add_argument("--visual-model", type=Path, required=True); p.add_argument("--project-resources", type=Path, required=True); p.add_argument("--clip-weights", type=Path, required=True); p.add_argument("--cache-root", type=Path, required=True); p.add_argument("--xgrammar-site", type=Path, required=True); p.add_argument("--output-root", type=Path, required=True); args = p.parse_args()
    plan, auth, runtime_profile = validate(args)
    preview_root = args.output_root if args.mode == "execute" else args.output_root
    description = plan["description"]["literal"]; transcript = render_literal_transcript(description, []); prompt = build_freetext_prompt(transcript)
    qdir, cdir, vdir = preview_root / "qwen-text", preview_root / "ct2l", preview_root / "visual"
    qrequest, qoutput = qdir / "request.json", qdir / "compiled-query.json"; crequest, coutput = cdir / "request.json", cdir / "ranking.json"
    if args.mode == "dry-run":
        commands = {"qwen_text": qwen_command(args, qrequest, qoutput), "ct2l": ct2l_command(args, crequest, coutput), "visual_template": ["materialized_after_new_ranking", "docker", IMAGE, "worker_v10"]}
        print(json.dumps({"status": "DRY_RUN_PASS", "commands": commands, "authorization_consumed": False, "subprocess_started": False, "models_loaded": 0, "physical_inferences": 0}, sort_keys=True)); return 0
    args.output_root.mkdir(parents=True); qdir.mkdir(); cdir.mkdir(); vdir.mkdir()
    atomic(args.output_root / "description-original.json", {"literal": description, "sha256": hashlib.sha256(description.encode()).hexdigest()}); atomic(args.output_root / "literal-transcript-E0.json", {"literal": transcript, "sha256": hashlib.sha256(transcript.encode()).hexdigest()})
    atomic(qrequest, {"schema_version": "1.0", "contract_version": "atlas-dialogue-freetext-qwen-worker-request-v1", "stage": "E0", "transcript": transcript, "transcript_sha256": hashlib.sha256(transcript.encode()).hexdigest(), "prompt": prompt, "prompt_version": "dialogue-vpr-freetext-qwen-v1", "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest()})
    attempt = {"schema_version": "1.0", "contract_version": "dq-dev631-h28-e0-attempt-v1", "authorization_sha256": sha(args.authorization), "plan_sha256": sha(args.plan), "preflight_sha256": sha(args.resource_preflight), "authorization_consumed": True, "automatic_retries": 0, "started_at_ms": now_ms()}; atomic(args.output_root / "attempt.json", attempt)
    stages = []
    for name, command, output, timeout in (("qwen_text", qwen_command(args, qrequest, qoutput), qoutput, 360),):
        result, duration, snapshots = run_command(command, timeout=timeout); stages.append({"component": name, "returncode": result.returncode, "duration_ms": duration, "stdout": result.stdout[-8192:], "stderr": result.stderr[-8192:], "gpu_snapshots": snapshots, "output": str(output), "output_sha256": sha(output) if output.is_file() else None});
        if result.returncode != 0 or not output.is_file() or gpu_snapshot(): atomic(args.output_root / "supervisor.json", {"status": "FAILED", "stages": stages, "automatic_retries": 0}); return 2
    compiled = json.loads(qoutput.read_text()); atomic(qdir / "telemetry.json", {"component": "qwen_text", "model_loads": 1, "physical_inferences": 1, "duration_ms": stages[-1]["duration_ms"], "output_sha256": sha(qoutput)})
    atomic(crequest, {"schema_version": "1.0", "contract_version": "atlas-dialogue-ct2l-request-v1", "query_id": "H28", "round": 0, "text": compiled["text"], "text_sha256": compiled["text_sha256"], "language": "en", "automatic_retries": 0})
    result, duration, snapshots = run_command(ct2l_command(args, crequest, coutput), timeout=300); stages.append({"component": "ct2l", "returncode": result.returncode, "duration_ms": duration, "stdout": result.stdout[-8192:], "stderr": result.stderr[-8192:], "gpu_snapshots": snapshots, "output": str(coutput), "output_sha256": sha(coutput) if coutput.is_file() else None})
    if result.returncode != 0 or not coutput.is_file() or gpu_snapshot(): atomic(args.output_root / "supervisor.json", {"status": "FAILED", "stages": stages, "automatic_retries": 0}); return 2
    ranking = json.loads(coutput.read_text()); atomic(cdir / "telemetry.json", {"component": "ct2l", "model_loads": 1, "physical_inferences": 1, "duration_ms": duration, "candidate_count": len(ranking.get("results", [])), "output_sha256": sha(coutput)})
    catalogue = json.loads((args.runtime_root / "evidence-catalogue.json").read_text()); features = json.loads((args.runtime_root / "f3-features.json").read_text())["features_by_candidate"]; bundle = VisualContextBuilderV8(evidence_catalogue=catalogue, cache_root=args.cache_root, f3_features=features, maximum_candidates=4)(original_description=description, literal_history=[], ranking=ranking, stage="E0", remaining_questions=3)
    package = vdir / "package"; package.mkdir()
    for filename, document in (("context.json", bundle["context"]), ("aliases.json", bundle["aliases"]), ("decision-schema.json", bundle["schema"]), ("cache-manifest.json", bundle["cache_manifest"]), ("selection-audit.json", bundle["selection_audit"])): atomic(package / filename, document)
    request = {"schema_version": "1.0", "contract_version": "dialoguevpr-qwen3-vl-question-request-v8", "request_id": "dq-dev631-h28-e0", "policy_id": runtime_profile["policy"]["id"], "policy_version": runtime_profile["policy"]["version"], "context_id": bundle["context"]["context_id"], "ranking_sha256": bundle["context"]["ranking"]["ranking_sha256"], "prompt_version": runtime_profile["prompt_version"], "prompt": bundle["prompt"], "prompt_sha256": bundle["prompt_sha256"], "schema": bundle["schema"], "generation": runtime_profile["generation"], "model": runtime_profile["model"], "images": [{"image_alias": row["image_alias"], "sha256": row["sha256"], "size_bytes": row["size_bytes"]} for row in bundle["context"]["images"]], "protocol": {"ground_truth_used": False, "network_used": False, "history_literal": True}}; atomic(package / "request.json", request)
    profile = {**runtime_profile["worker_profile_template"], "profile_id": "dq-dev631-h28-e0-v8", "request_sha256": sha(package / "request.json"), "context_sha256": sha(package / "context.json"), "aliases_sha256": sha(package / "aliases.json"), "schema_sha256": sha(package / "decision-schema.json"), "cache_manifest_sha256": sha(package / "cache-manifest.json")}; atomic(package / "profile.json", profile)
    call_auth = {**auth, "contract_version": "dq-dev631-h28-e0-visual-call-authorization-v1", "profile_sha256": sha(package / "profile.json"), "request_sha256": sha(package / "request.json"), "maximum_calls": 1, "maximum_model_loads": 1, "output_root": str(vdir / "worker")}; atomic(vdir / "authorization.approved.json", call_auth)
    result, duration, snapshots = run_command(visual_command(args, package, vdir / "authorization.approved.json", vdir), timeout=300); worker = vdir / "worker"; stages.append({"component": "qwen3_vl", "returncode": result.returncode, "duration_ms": duration, "stdout": result.stdout[-8192:], "stderr": result.stderr[-8192:], "gpu_snapshots": snapshots, "raw_preserved": (worker / "raw-output.json").is_file(), "commit": (worker / "commit.json").is_file(), "failure": (worker / "failure.json").is_file()})
    if gpu_snapshot(): atomic(args.output_root / "supervisor.json", {"status": "FAILED", "stages": stages, "automatic_retries": 0}); return 2
    if (worker / "commit.json").is_file(): visual_output = {"decision": json.loads((worker / "response.json").read_text())["decision"], "raw": json.loads((worker / "raw-output.json").read_text()), "telemetry": json.loads((worker / "telemetry.json").read_text()), "response_sha256": sha(worker / "response.json"), "lineage": {"commit_sha256": sha(worker / "commit.json")}}
    elif (worker / "failure.json").is_file(): visual_output = {"status": "failed", "failure": json.loads((worker / "failure.json").read_text()), "raw": json.loads((worker / "raw-output.json").read_text()) if (worker / "raw-output.json").is_file() else None, "telemetry": json.loads((worker / "telemetry.json").read_text()) if (worker / "telemetry.json").is_file() else None}
    else: visual_output = {"status": "failed", "failure": {"error_type": "InfrastructureError", "returncode": result.returncode, "stderr": result.stderr[-4096:]}}
    common = normalize_visual_v10_result(visual_output); atomic(args.output_root / "question-policy-decision.json", common); atomic(args.output_root / "lineage.json", {"plan_sha256": sha(args.plan), "authorization_sha256": sha(args.authorization), "qwen_output_sha256": sha(qoutput), "ranking_sha256": sha(coutput), "visual_context_sha256": sha(package / "context.json"), "decision_sha256": sha(args.output_root / "question-policy-decision.json")})
    atomic(args.output_root / "supervisor.json", {"schema_version": "1.0", "contract_version": "dq-dev631-h28-e0-supervisor-v1", "status": "COMPLETED" if common["action"] in {"ASK", "STOP", "ABSTAIN"} else "FAILED", "action": common["action"], "stages": stages, "budget": {"qwen_text_calls": 1, "ct2l_calls": 1, "qwen3_vl_calls": 1, "model_loads": 3, "automatic_retries": 0}, "human_answers": 0, "e1_executed": False})
    print(json.dumps({"status": "H28_E0_COMPLETED", "action": common["action"], "supervisor_sha256": sha(args.output_root / "supervisor.json")}, sort_keys=True)); return 0 if common["action"] in {"ASK", "STOP", "ABSTAIN"} else 2


if __name__ == "__main__": raise SystemExit(main())
