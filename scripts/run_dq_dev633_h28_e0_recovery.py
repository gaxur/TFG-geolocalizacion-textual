#!/usr/bin/env python3
"""Recuperación one-shot H28/E0 con outputs UID/GID alineados."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import run_dq_dev631_h28_e0 as base
from scripts.run_dq_dev632_h28_e0_recovery import with_user
from src.tfg_phase0.atomic_output_runtime import validate_owner_mode
from src.tfg_phase0.question_policy import normalize_visual_v10_result
from src.tfg_phase0.visual_question_runtime_v8 import VisualContextBuilderV8, sha

RECOVERY_MANIFEST_SHA256 = "2a6b47c3ac8c93f08fb7e468a9a2fad5341a7b8050ed8e1f0a73ec145f91efd4"
PLAN_SHA256 = "838ba5448271cfae1f3695159b9c9d23dd8e668dd13f020b49ccb084b5a4afa9"


def atomic(path: Path, document: dict) -> None:
    base.atomic(path, document)


def commands(args, qrequest, qoutput, crequest, coutput, package, call_auth, visual_root, uid, gid):
    return {
        "qwen_text": with_user(base.qwen_command(args, qrequest, qoutput), uid, gid),
        "ct2l": with_user(base.ct2l_command(args, crequest, coutput), uid, gid),
        "qwen3_vl": with_user(base.visual_command(args, package, call_auth, visual_root), uid, gid),
    }


def validate(args):
    plan = json.loads(args.plan.read_text()); authorization = json.loads(args.authorization.read_text()); preflight = json.loads(args.preflight.read_text()); recovery = json.loads(args.recovery_manifest.read_text())
    required = {"contract_version": "dq-dev633-h28-e0-recovery-authorization-v1", "status": "OPERATOR_AUTHORIZED", "approved": True, "gpu_authorized": True, "recovery_manifest_sha256": RECOVERY_MANIFEST_SHA256, "plan_sha256": PLAN_SHA256, "preflight_sha256": sha(args.preflight), "execution_supervisor_sha256": sha(Path(__file__)), "query_id": "H28", "stage": "E0", "maximum_calls": 3, "maximum_model_loads": 3, "qwen_text_calls": 1, "ct2l_calls": 1, "qwen3_vl_calls": 1, "automatic_retries": 0, "fallback_permitted": False, "human_answers_permitted": False, "e1_permitted": False, "reusable": False}
    if sha(args.recovery_manifest) != RECOVERY_MANIFEST_SHA256 or sha(args.plan) != PLAN_SHA256 or any(authorization.get(key) != value for key, value in required.items()): raise SystemExit("identidad/autorización DQ-DEV.6.33 incompatible")
    if recovery.get("decision") != "QWEN_TEXT_PUBLICATION_RECOVERY_READY_FOR_AUTHORIZATION" or preflight.get("contract_version") != "dq-dev633-h28-e0-recovery-preflight-v1" or preflight.get("status") != "PASS" or preflight.get("compute_processes") != []: raise SystemExit("recovery/preflight DQ-DEV.6.33 incompatible")
    uid, gid = recovery["permissions"][0]["uid"], recovery["permissions"][0]["gid"]
    for relative in ("", "qwen-text", "ct2l", "visual", "visual/package", "visual/worker", "supervisor", "blind-review", "seam-evidence"):
        validate_owner_mode(args.output_root / relative, uid=uid, gid=gid, mode=0o750)
    if (args.output_root / "attempt.json").exists() or any(list((args.output_root / name).iterdir()) for name in ("qwen-text", "ct2l", "supervisor", "blind-review")): raise SystemExit("raíz recovery ya consumida")
    if list((args.output_root / "visual/package").iterdir()) or list((args.output_root / "visual/worker").iterdir()): raise SystemExit("destino visual recovery no vacío")
    if base.gpu_snapshot(): raise SystemExit("compute incompatible antes de DQ-DEV.6.33")
    return plan, authorization, uid, gid


def main() -> int:
    p=argparse.ArgumentParser(); p.add_argument("--mode",choices=("dry-run","execute"),required=True); p.add_argument("--plan",type=Path,required=True); p.add_argument("--authorization",type=Path,required=True); p.add_argument("--preflight",type=Path,required=True); p.add_argument("--recovery-manifest",type=Path,required=True); p.add_argument("--runtime-root",type=Path,required=True); p.add_argument("--qwen-model",type=Path,required=True); p.add_argument("--visual-model",type=Path,required=True); p.add_argument("--project-resources",type=Path,required=True); p.add_argument("--clip-weights",type=Path,required=True); p.add_argument("--cache-root",type=Path,required=True); p.add_argument("--xgrammar-site",type=Path,required=True); p.add_argument("--output-root",type=Path,required=True); args=p.parse_args()
    plan, auth, uid, gid = validate(args); qdir=args.output_root/"qwen-text"; cdir=args.output_root/"ct2l"; vdir=args.output_root/"visual"; package=vdir/"package"
    qrequest,qoutput=qdir/"request.json",qdir/"compiled-query.json";crequest,coutput=cdir/"request.json",cdir/"ranking.json"; call_auth=vdir/"authorization.approved.json"
    preview=commands(args,qrequest,qoutput,crequest,coutput,package,call_auth,vdir,uid,gid)
    if args.mode=="dry-run": print(json.dumps({"status":"DQ_DEV633_RECOVERY_DRY_RUN_PASS","commands":preview,"authorization_consumed":False,"subprocess_started":False,"models_loaded":0,"physical_inferences":0},sort_keys=True));return 0
    description=plan["description"]["literal"];transcript=base.render_literal_transcript(description,[]);prompt=base.build_freetext_prompt(transcript)
    atomic(args.output_root/"description-original.json",{"literal":description,"sha256":hashlib.sha256(description.encode()).hexdigest()});atomic(args.output_root/"literal-transcript-E0.json",{"literal":transcript,"sha256":hashlib.sha256(transcript.encode()).hexdigest()})
    atomic(qrequest,{"schema_version":"1.0","contract_version":"atlas-dialogue-freetext-qwen-worker-request-v1","stage":"E0","transcript":transcript,"transcript_sha256":hashlib.sha256(transcript.encode()).hexdigest(),"prompt":prompt,"prompt_version":"dialogue-vpr-freetext-qwen-v1","prompt_sha256":hashlib.sha256(prompt.encode()).hexdigest()})
    atomic(args.output_root/"attempt.json",{"schema_version":"1.0","contract_version":"dq-dev633-h28-e0-recovery-attempt-v1","authorization_sha256":sha(args.authorization),"recovery_manifest_sha256":sha(args.recovery_manifest),"preflight_sha256":sha(args.preflight),"authorization_consumed":True,"previous_qwen_call_consumed":True,"automatic_retries":0})
    stages=[]
    result,duration,snapshots=base.run_command(preview["qwen_text"],timeout=360);stages.append({"component":"qwen_text","returncode":result.returncode,"duration_ms":duration,"stdout":result.stdout[-8192:],"stderr":result.stderr[-8192:],"gpu_snapshots":snapshots,"output_sha256":sha(qoutput) if qoutput.is_file() else None})
    if result.returncode!=0 or not qoutput.is_file() or base.gpu_snapshot(): atomic(args.output_root/"supervisor.json",{"status":"FAILED","stages":stages,"automatic_retries":0});return 2
    compiled=json.loads(qoutput.read_text());atomic(qdir/"telemetry.json",{"component":"qwen_text","model_loads":1,"physical_inferences":1,"duration_ms":duration,"output_sha256":sha(qoutput)})
    atomic(crequest,{"schema_version":"1.0","contract_version":"atlas-dialogue-ct2l-request-v1","query_id":"H28","round":0,"text":compiled["text"],"text_sha256":compiled["text_sha256"],"language":"en","automatic_retries":0})
    result,duration,snapshots=base.run_command(preview["ct2l"],timeout=300);stages.append({"component":"ct2l","returncode":result.returncode,"duration_ms":duration,"stdout":result.stdout[-8192:],"stderr":result.stderr[-8192:],"gpu_snapshots":snapshots,"output_sha256":sha(coutput) if coutput.is_file() else None})
    if result.returncode!=0 or not coutput.is_file() or base.gpu_snapshot(): atomic(args.output_root/"supervisor.json",{"status":"FAILED","stages":stages,"automatic_retries":0});return 2
    ranking=json.loads(coutput.read_text());atomic(cdir/"telemetry.json",{"component":"ct2l","model_loads":1,"physical_inferences":1,"duration_ms":duration,"candidate_count":len(ranking.get("results",[])),"output_sha256":sha(coutput)})
    profile=json.loads((args.runtime_root/"runtime-profile.json").read_text());catalogue=json.loads((args.runtime_root/"evidence-catalogue.json").read_text());features=json.loads((args.runtime_root/"f3-features.json").read_text())["features_by_candidate"]
    bundle=VisualContextBuilderV8(evidence_catalogue=catalogue,cache_root=args.cache_root,f3_features=features,maximum_candidates=4)(original_description=description,literal_history=[],ranking=ranking,stage="E0",remaining_questions=3)
    for filename,document in (("context.json",bundle["context"]),("aliases.json",bundle["aliases"]),("decision-schema.json",bundle["schema"]),("cache-manifest.json",bundle["cache_manifest"]),("selection-audit.json",bundle["selection_audit"])):atomic(package/filename,document)
    request={"schema_version":"1.0","contract_version":"dialoguevpr-qwen3-vl-question-request-v8","request_id":"dq-dev633-h28-e0","policy_id":profile["policy"]["id"],"policy_version":profile["policy"]["version"],"context_id":bundle["context"]["context_id"],"ranking_sha256":bundle["context"]["ranking"]["ranking_sha256"],"prompt_version":profile["prompt_version"],"prompt":bundle["prompt"],"prompt_sha256":bundle["prompt_sha256"],"schema":bundle["schema"],"generation":profile["generation"],"model":profile["model"],"images":[{"image_alias":row["image_alias"],"sha256":row["sha256"],"size_bytes":row["size_bytes"]} for row in bundle["context"]["images"]],"protocol":{"ground_truth_used":False,"network_used":False,"history_literal":True}};atomic(package/"request.json",request)
    worker_profile={**profile["worker_profile_template"],"profile_id":"dq-dev633-h28-e0-v8","request_sha256":sha(package/"request.json"),"context_sha256":sha(package/"context.json"),"aliases_sha256":sha(package/"aliases.json"),"schema_sha256":sha(package/"decision-schema.json"),"cache_manifest_sha256":sha(package/"cache-manifest.json")};atomic(package/"profile.json",worker_profile)
    visual_worker=vdir/"worker";visual_worker.rmdir()
    visual_auth={**auth,"contract_version":"dq-dev633-h28-e0-visual-call-authorization-v1","profile_sha256":sha(package/"profile.json"),"request_sha256":sha(package/"request.json"),"maximum_calls":1,"maximum_model_loads":1,"output_root":str(visual_worker)};atomic(call_auth,visual_auth)
    preview["qwen3_vl"]=with_user(base.visual_command(args,package,call_auth,vdir),uid,gid)
    result,duration,snapshots=base.run_command(preview["qwen3_vl"],timeout=300);stages.append({"component":"qwen3_vl","returncode":result.returncode,"duration_ms":duration,"stdout":result.stdout[-8192:],"stderr":result.stderr[-8192:],"gpu_snapshots":snapshots,"raw_preserved":(visual_worker/"raw-output.json").is_file(),"commit":(visual_worker/"commit.json").is_file(),"failure":(visual_worker/"failure.json").is_file()})
    if base.gpu_snapshot():atomic(args.output_root/"supervisor.json",{"status":"FAILED","stages":stages,"automatic_retries":0});return 2
    if (visual_worker/"commit.json").is_file():out={"decision":json.loads((visual_worker/"response.json").read_text())["decision"],"raw":json.loads((visual_worker/"raw-output.json").read_text()),"telemetry":json.loads((visual_worker/"telemetry.json").read_text()),"response_sha256":sha(visual_worker/"response.json"),"lineage":{"commit_sha256":sha(visual_worker/"commit.json")}}
    elif (visual_worker/"failure.json").is_file():out={"status":"failed","failure":json.loads((visual_worker/"failure.json").read_text()),"raw":json.loads((visual_worker/"raw-output.json").read_text()) if (visual_worker/"raw-output.json").is_file() else None,"telemetry":json.loads((visual_worker/"telemetry.json").read_text()) if (visual_worker/"telemetry.json").is_file() else None}
    else:out={"status":"failed","failure":{"error_type":"InfrastructureError","returncode":result.returncode,"stderr":result.stderr[-4096:]}}
    common=normalize_visual_v10_result(out);atomic(args.output_root/"question-policy-decision.json",common);atomic(args.output_root/"lineage.json",{"authorization_sha256":sha(args.authorization),"recovery_manifest_sha256":sha(args.recovery_manifest),"qwen_output_sha256":sha(qoutput),"ranking_sha256":sha(coutput),"visual_context_sha256":sha(package/"context.json"),"decision_sha256":sha(args.output_root/"question-policy-decision.json")})
    atomic(args.output_root/"supervisor.json",{"schema_version":"1.0","contract_version":"dq-dev633-h28-e0-recovery-supervisor-v1","status":"COMPLETED" if common["action"] in {"ASK","STOP","ABSTAIN"} else "FAILED","action":common["action"],"stages":stages,"budget":{"qwen_text_calls":1,"ct2l_calls":1,"qwen3_vl_calls":1,"model_loads":3,"automatic_retries":0},"human_answers":0,"e1_executed":False})
    print(json.dumps({"status":"H28_E0_RECOVERY_COMPLETED","action":common["action"],"supervisor_sha256":sha(args.output_root/"supervisor.json")},sort_keys=True));return 0 if common["action"] in {"ASK","STOP","ABSTAIN"} else 2


if __name__=="__main__":raise SystemExit(main())
