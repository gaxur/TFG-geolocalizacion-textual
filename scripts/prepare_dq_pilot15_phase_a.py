#!/usr/bin/env python3
"""Materializa y audita la réplica técnica H27 para DQ-PILOT.15, sin CUDA."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dq_pilot_gb10_runtime_v1 import (  # noqa: E402
    AUTHORIZATION_CONTRACT,
    GENERATION,
    LinuxGB10ResourceProbe,
    RuntimePolicy,
    evaluate_resource_guard,
    load_and_validate_request,
    validate_authorization,
)
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa: E402

SOURCE = Path("/tmp/opencode/dq-pilot2-h27-v1")
SOURCE_RANKING = Path("/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/pending/H27/A0-R0/run/ranking.json")
MODEL = Path("/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce")
RUNTIME = ROOT / "config/dq_pilot14_gb10_runtime.json"
WORKER = ROOT / "scripts/run_dq_pilot14_generic_worker.py"
SUPERVISOR = ROOT / "scripts/run_dq_pilot15_phase_a_supervisor.py"
OUTCOME_SCHEMA = ROOT / "schemas/dq_pilot_host_outcome_v1.schema.json"
EXPECTED_SOURCE = {
    "request.json": "9f3dbe76a54acaaa51c2b505c9e62184d2e4c2167f636cc8f3683d301aed9017",
    "blind/package.json": "db118bd4f3977aa1f67b9aa1eb6a965e06a5bda7234206159375a0d664d4df60",
    "private-lineage.json": "876f287f4ba0d1aa3b3d475baaf9c0701cfe81abab991ad6a04c722e2df2c34b",
    "manifest.json": "54ddcc002222b0b9363086b52e08cfd6faa5121f9c979651d1f5f825002a8418",
}
EXPECTED_RANKING = "ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic(path: Path, document: dict, *, mode=0o600) -> None:
    payload = canonical(document) + b"\n"
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload);stream.flush();os.fsync(stream.fileno())
        os.replace(temporary, path);os.chmod(path, mode)
    finally:
        temporary.unlink(missing_ok=True)


def copy_exact(source: Path, destination: Path, expected_sha: str) -> None:
    if sha(source) != expected_sha:
        raise RuntimeError(f"source hash divergente: {source}")
    temporary = destination.with_name(f".{destination.name}.{os.getpid()}.tmp")
    try:
        with source.open("rb") as input_stream, temporary.open("xb") as output_stream:
            shutil.copyfileobj(input_stream, output_stream);output_stream.flush();os.fsync(output_stream.fileno())
        if sha(temporary) != expected_sha:
            raise RuntimeError("copia divergente")
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def package_versions() -> dict:
    names = ["torch", "torchvision", "transformers", "tokenizers", "safetensors", "Pillow", "numpy", "psutil", "accelerate"]
    result = {}
    for name in names:
        try: result[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: result[name] = None
    return result


def gpu_identity() -> dict:
    command = ["nvidia-smi", "--query-gpu=name,uuid,driver_version,pci.device_id", "--format=csv,noheader"]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    rows = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
    return {"probe": "nvidia-smi_nvml_no_cuda_context", "returncode": completed.returncode, "rows": rows, "verified_gb10": completed.returncode == 0 and len(rows) == 1 and rows[0].startswith("NVIDIA GB10,")}


def verify_checkpoint() -> dict:
    manifest_path = MODEL / "atlas-checkpoint-manifest.json"
    manifest = json.loads(manifest_path.read_text())
    rows = []
    for expected in manifest["shards"]:
        path = MODEL / expected["filename"]
        observed = {"filename": path.name, "size_bytes": path.stat().st_size, "sha256": sha(path)}
        observed["passed"] = observed["size_bytes"] == expected["size_bytes"] and observed["sha256"] == expected["sha256"]
        rows.append(observed)
    auxiliary = {name: sha(MODEL / name) for name in ("config.json", "generation_config.json", "preprocessor_config.json", "tokenizer_config.json", "chat_template.jinja", "model.safetensors.index.json")}
    return {"manifest_sha256": sha(manifest_path), "manifest_status": manifest["status"], "shards": rows, "auxiliary_sha256": auxiliary, "passed": all(row["passed"] for row in rows)}


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--package-root",type=Path,required=True)
    parser.add_argument("--future-output-root",type=Path,required=True)
    parser.add_argument("--probe-samples",type=int,default=5)
    parser.add_argument("--probe-interval-seconds",type=float,default=2.0)
    args=parser.parse_args()
    if args.package_root.exists() or args.future_output_root.exists():
        raise SystemExit("package/future output preexistente")
    if "torch" in sys.modules:
        raise SystemExit("torch importado antes del preflight")
    args.package_root.mkdir(parents=True,mode=0o700);os.chmod(args.package_root,0o700)
    media=args.package_root/"media";media.mkdir(mode=0o700);os.chmod(media,0o700)
    source_request=json.loads((SOURCE/"request.json").read_text())
    source_panel=json.loads((SOURCE/"blind/package.json").read_text())
    lineage=json.loads((SOURCE/"private-lineage.json").read_text())
    ranking=json.loads(SOURCE_RANKING.read_text())
    for relative,expected in EXPECTED_SOURCE.items():
        if sha(SOURCE/relative)!=expected:raise SystemExit(f"source divergente: {relative}")
    if sha(SOURCE_RANKING)!=EXPECTED_RANKING:raise SystemExit("ranking fuente divergente")
    ranking_by_id={row["candidate_id"]:row for row in ranking["results"]}
    records={row["image_ref"]:row for row in lineage["records"]}
    for image in source_panel["images"]:
        record=records[image["image_ref"]];ranked=ranking_by_id[record["candidate_id"]]
        if ranked["rank"]!=record["ct2l_rank"] or record["image_sha256"]!=image["sha256"]:raise SystemExit("lineage panel/ranking divergente")
        copy_exact(SOURCE/"blind"/image["logical_path"],media/f"{image['image_ref']}.jpg",image["sha256"])
    history=source_request["native_messages"][-1]["content"][-1]["text"].split("\nDialogue History:\n",1)[1]
    request={"schema_version":"1.0","contract_version":"dq-pilot13-native-round-request-v1","session_id":"dq-pilot15-h27-phase-a","query_id":"H27","round_index":0,"source_ranking_sha256":EXPECTED_RANKING,"source_panel_sha256":EXPECTED_SOURCE["blind/package.json"],"history":{"native_text":history,"sha256":hashlib.sha256(history.encode()).hexdigest(),"turn_count":0,"prior_questions":[]},"images":[{key:value for key,value in image.items() if key in {"candidate_ref","image_ref","logical_path","sha256","size_bytes"}} for image in source_panel["images"]],"native_messages":source_request["native_messages"],"native_prompt_identity":source_request["native_prompt_identity"],"generation":GENERATION,"constraints":{"ground_truth_used":False,"coordinates_sent":False,"ranks_sent":False,"scores_sent":False,"answerer_used":False,"cmpl_used":False,"question_templates_used":False,"translation_performed":False},"projection":{"source_request_sha256":EXPECTED_SOURCE["request.json"],"source_panel_sha256":EXPECTED_SOURCE["blind/package.json"],"source_lineage_sha256":EXPECTED_SOURCE["private-lineage.json"],"content_changed_for_quality":False}}
    request["request_id"]="dq-pilot13-round-request-sha256-"+hashlib.sha256(canonical(request)).hexdigest()
    atomic(args.package_root/"request.json",request)
    copy_exact(SOURCE/"blind/package.json",args.package_root/"source-panel.json",EXPECTED_SOURCE["blind/package.json"])
    copy_exact(SOURCE_RANKING,args.package_root/"source-ranking.json",EXPECTED_RANKING)
    copy_exact(SOURCE/"private-lineage.json",args.package_root/"source-private-lineage.json",EXPECTED_SOURCE["private-lineage.json"])
    copy_exact(SOURCE/"manifest.json",args.package_root/"source-manifest.json",EXPECTED_SOURCE["manifest.json"])
    load_and_validate_request(args.package_root/"request.json")
    runtime=json.loads(RUNTIME.read_text())
    probe=LinuxGB10ResourceProbe(disk_path=args.package_root,samples=args.probe_samples,interval_seconds=args.probe_interval_seconds)
    resource=dict(probe.snapshot());reasons=evaluate_resource_guard(resource,RuntimePolicy(mode="one_shot"))
    checkpoint=verify_checkpoint();gpu=gpu_identity();versions=package_versions()
    static_versions_pass=versions["torch"]==runtime["software"]["torch"] and versions["transformers"]==runtime["software"]["transformers_effective"]
    passed=platform.machine()=="aarch64" and gpu["verified_gb10"] and static_versions_pass and checkpoint["passed"] and not reasons and "torch" not in sys.modules
    preflight={"schema_version":"1.0","contract_version":"dq-pilot15-cpu-preflight-v1","status":"CPU_STATIC_PREFLIGHT_PASS_CUDA_COMPATIBILITY_NOT_PROVEN" if passed else "CPU_STATIC_PREFLIGHT_BLOCKED","recorded_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"request_sha256":sha(args.package_root/"request.json"),"source_panel_sha256":EXPECTED_SOURCE["blind/package.json"],"source_ranking_sha256":EXPECTED_RANKING,"host":{"architecture":platform.machine(),"pointer_bits":64 if sys.maxsize>2**32 else 32,"gpu":gpu},"packages":{"metadata_only":True,"versions":versions,"passed":static_versions_pass},"checkpoint":checkpoint,"resource_guard":{"policy":"stable-swap-v2","snapshot":resource,"blocking_reasons":reasons,"passed":not reasons},"execution":{"torch_imported":False,"cuda_context_created":False,"models_loaded":False,"model_loads":0,"generate_calls":0,"inferences":0,"gpu_used":False,"network_used":False,"downloads":0},"limitations":["nvidia-smi uses NVML/driver query but does not create a model CUDA context","CUDA kernel compatibility remains pending Phase A","swap occupancy alone is not a blocking signal under stable-swap-v2"]}
    atomic(args.package_root/"preflight.json",preflight)
    authorization={"schema_version":"1.0","contract_version":AUTHORIZATION_CONTRACT,"status":"PENDING_OPERATOR_AUTHORIZATION","approved":False,"gpu_authorized":False,"approved_by":None,"approved_at_utc":None,"authorization_source":"DQ-PILOT.15 preparation only","request_sha256":sha(args.package_root/"request.json"),"runtime_sha256":sha(RUNTIME),"runtime_implementation_sha256":sha(ROOT/"research/dq_pilot_gb10_runtime_v1.py"),"checkpoint_manifest_sha256":checkpoint["manifest_sha256"],"worker_sha256":sha(WORKER),"execution_supervisor_sha256":sha(SUPERVISOR),"panel_artifact_sha256":sha(args.package_root/"source-panel.json"),"ranking_artifact_sha256":sha(args.package_root/"source-ranking.json"),"configuration_sha256":sha(RUNTIME),"preflight_sha256":sha(args.package_root/"preflight.json"),"source_panel_sha256":EXPECTED_SOURCE["blind/package.json"],"source_ranking_sha256":EXPECTED_RANKING,"output_root":str(args.future_output_root),"mode":"one_shot","maximum_model_loads":1,"maximum_generate_calls":1,"queries":1,"images":4,"generation":GENERATION,"network_permitted":False,"downloads_permitted":False,"training_permitted":False,"ground_truth_permitted":False,"retain_private_output":True,"automatic_retries":0,"fallbacks":0,"authorization_consumed":False,"one_shot":True,"reusable":False}
    atomic(args.package_root/"authorization.pending.json",authorization)
    validate_authorization(authorization,request_sha256=authorization["request_sha256"],runtime_sha256=authorization["runtime_sha256"],runtime_implementation_sha256=authorization["runtime_implementation_sha256"],checkpoint_manifest_sha256=authorization["checkpoint_manifest_sha256"],worker_sha256=authorization["worker_sha256"],execution_supervisor_sha256=authorization["execution_supervisor_sha256"],panel_artifact_sha256=authorization["panel_artifact_sha256"],ranking_artifact_sha256=authorization["ranking_artifact_sha256"],configuration_sha256=authorization["configuration_sha256"],preflight_sha256=authorization["preflight_sha256"],source_panel_sha256=authorization["source_panel_sha256"],source_ranking_sha256=authorization["source_ranking_sha256"],output_root=authorization["output_root"],mode="one_shot",require_approved=False)
    manifest={"schema_version":"1.0","contract_version":"dq-pilot15-phase-a-package-v1","status":"DQ_PILOT15_GPU_PHASE_A_REQUEST_READY" if passed else "DQ_PILOT15_PREFLIGHT_BLOCKED","selection":{"query_id":"H27","development_reused":True,"previous_use":"DQ-PILOT.11","scientific_independence":False,"criterion":"only pre-existing D112 development panel with 4_of_4 accepted distinct images; selected without GT or geographic metrics"},"artifacts":{name:sha(args.package_root/name) for name in ("request.json","source-panel.json","source-ranking.json","source-private-lineage.json","source-manifest.json","preflight.json","authorization.pending.json")},"images":{path.name:sha(path) for path in sorted(media.iterdir())},"future_output_root":str(args.future_output_root),"authorization_approved":False,"gpu_authorized":False,"gpu_used":False,"inferences":0,"h33_used":False,"h38_h61_opened":False}
    atomic(args.package_root/"package-manifest.json",manifest)
    print(json.dumps({"status":manifest["status"],"package_root":str(args.package_root),"manifest_sha256":sha(args.package_root/"package-manifest.json"),"gpu_used":False,"inferences":0},sort_keys=True))
    return 0 if passed else 2


if __name__=="__main__":raise SystemExit(main())
