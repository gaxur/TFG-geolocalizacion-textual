#!/usr/bin/env python3
"""Adapter autorizado DQ-DEV.2 para el worker CT2L exhaustivo literal/EN."""
from __future__ import annotations

import argparse,hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialogue_transition_runner_dqdev2 import AuthorizedCall,DialogueTransitionError,expected_call,validate_authorization,validate_plan
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def build_command(*,worker:Path,request:Path,project_root:Path,runtime_config:Path,region_config:Path,clip_weights:Path,cvg_utils_sha256:str,output:Path)->list[str]:return [sys.executable,str(worker),'--request',str(request),'--project-root',str(project_root),'--runtime-config',str(runtime_config),'--region-config',str(region_config),'--clip-weights',str(clip_weights),'--cvg-utils-sha256',cvg_utils_sha256,'--output',str(output)]
def main():
    p=argparse.ArgumentParser();p.add_argument('--check-startup',action='store_true');p.add_argument('--authorization',type=Path);p.add_argument('--plan',type=Path);p.add_argument('--worker',type=Path);p.add_argument('--project-root',type=Path);p.add_argument('--runtime-config',type=Path);p.add_argument('--region-config',type=Path);p.add_argument('--clip-weights',type=Path);p.add_argument('--cvg-utils-sha256');p.add_argument('--output-root',type=Path);a=p.parse_args()
    if a.check_startup:print(json.dumps({'status':'DQ_DEV2_CT2L_ADAPTER_CPU_PASS','models_loaded':False,'cuda_initialized':False,'network_used':False}));return 0
    if not all((a.authorization,a.plan,a.worker,a.project_root,a.runtime_config,a.region_config,a.clip_weights,a.cvg_utils_sha256,a.output_root)) or a.output_root.exists():raise ValueError('adapter CT2L requiere inputs y output nuevo')
    plan=json.loads(a.plan.read_text());validate_plan(plan)
    if plan['mode']!='retrieval' or len(plan['calls'])!=1:raise DialogueTransitionError('adapter requiere plan retrieval único')
    authorization=json.loads(a.authorization.read_text());call=expected_call(plan,plan['calls'][0]);validate_authorization(authorization,call)
    runtime_identity={'runtime_config_sha256':sha(a.runtime_config),'region_config_sha256':sha(a.region_config),'clip_weights_sha256':sha(a.clip_weights),'cvg_utils_sha256':a.cvg_utils_sha256}
    if call.worker_sha256!=sha(a.worker) or authorization.get('output_root')!=str(a.output_root) or plan.get('runtime_identity')!=runtime_identity or authorization.get('runtime_identity')!=runtime_identity or authorization.get('candidate_universe_hash')!=plan.get('candidate_universe_hash'):raise DialogueTransitionError('worker/output/runtime adapter divergente')
    text=plan['retrieval_input']['text'];language=plan['retrieval_input']['language']
    if hashlib.sha256(text.encode()).hexdigest()!=call.input_sha256:raise DialogueTransitionError('texto no corresponde a call')
    a.output_root.mkdir(parents=True);worker_request={'schema_version':'1.0','contract_version':'dq-dev2-ct2l-call-v1','status':'OPERATOR_AUTHORIZED','approved':True,'authorization_sha256':sha(a.authorization),'call_id':call.call_id,'transition_id':call.transition_id,'query_id':f'{call.query_id}-{call.arm}{call.round_index}','round_index':call.round_index,'arm':call.arm,'text':text,'language':language,'input_sha256':call.input_sha256,'candidate_universe_hash':plan['candidate_universe_hash'],'runtime_identity':runtime_identity,'gallery_id':'madrid-50m','candidate_count':253,'automatic_retries':0,'network_permitted':False,'ground_truth_permitted':False,'references_permitted':False,'h38_h61_permitted':False};request_path=a.output_root/'worker-request.json';finalize_json_atomic(output_path=request_path,document=worker_request);ranking_path=a.output_root/'ranking.json';command=build_command(worker=a.worker,request=request_path,project_root=a.project_root,runtime_config=a.runtime_config,region_config=a.region_config,clip_weights=a.clip_weights,cvg_utils_sha256=a.cvg_utils_sha256,output=ranking_path);result=subprocess.run(command,capture_output=True,text=True,timeout=240);supervisor={'schema_version':'1.0','contract_version':'dq-dev2-ct2l-supervisor-v1','call_id':call.call_id,'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr,'automatic_retries':0};finalize_json_atomic(output_path=a.output_root/'supervisor.json',document=supervisor)
    if result.returncode!=0:raise RuntimeError('worker CT2L externo falló sin retry; ver supervisor.json')
    artifact=json.loads(ranking_path.read_text())
    if artifact.get('call_id')!=call.call_id or artifact.get('candidate_count')!=253:raise DialogueTransitionError('ranking publicado no corresponde a call')
    call_artifact=a.output_root/f'{call.call_id}.json';finalize_json_atomic(output_path=call_artifact,document=artifact)
    print(json.dumps({'status':'completed','call_id':call.call_id,'ranking':str(ranking_path),'call_artifact':str(call_artifact),'ranking_sha256':sha(ranking_path)}));return 0
if __name__=='__main__':raise SystemExit(main())
