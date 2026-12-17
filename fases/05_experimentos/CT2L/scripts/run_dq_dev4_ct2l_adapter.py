#!/usr/bin/env python3
"""Adapter CT2L DQ-DEV.4 observable; requiere autorización futura explícita."""
from __future__ import annotations
from importlib import import_module
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
ct2l_supervisor_v2 = import_module("fases.04_integracion_ia.CT2L.ct2l_supervisor_v2")
candidate_ids_hash = ct2l_supervisor_v2.candidate_ids_hash
run_once = ct2l_supervisor_v2.run_once
sha = ct2l_supervisor_v2.sha
from research.dialogue_transition_runner_dqdev2 import DialogueTransitionError,expected_call,validate_authorization,validate_plan
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic

IMAGE='crosstext2loc-gb10:f511';IMAGE_ID='sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72'
def load_ids(path:Path)->list[str]:return [json.loads(line)['candidate_id'] for line in path.read_text().splitlines() if line.strip()]
def docker_command(*,integrated_root:Path,resource_root:Path,output_root:Path,request:Path,clip:Path,worker:str,cvg_utils_sha256:str)->list[str]:
 return ['docker','run','--rm','--gpus','all','--network','none','--read-only','--tmpfs','/tmp:rw,noexec,nosuid,size=1g','-e','HOME=/tmp','-e','HF_HOME=/tmp/huggingface','-v',f'{integrated_root.resolve()}:/workspace/project:ro','-v',f'{resource_root.resolve()}:/workspace/resources:ro','-v',f'{output_root.resolve()}:/run-output:rw','-v',f'{clip.resolve()}:/models/ViT-L-14-336px.pt:ro','-w','/workspace/project','--entrypoint','python',IMAGE,f'/workspace/project/{worker}','--request',f'/run-output/{request.name}','--project-root','/workspace/resources','--runtime-config','/workspace/project/config/madrid_f46_retriever.json','--region-config','/workspace/project/config/madrid.yaml','--clip-weights','/models/ViT-L-14-336px.pt','--cvg-utils-sha256',cvg_utils_sha256,'--output','/run-output/ranking.json']
def main():
 p=argparse.ArgumentParser();p.add_argument('--check-startup',action='store_true');p.add_argument('--dry-run',action='store_true');p.add_argument('--dry-run-output',type=Path);p.add_argument('--plan',type=Path);p.add_argument('--authorization',type=Path);p.add_argument('--resource-preflight',type=Path);p.add_argument('--resource-root',type=Path);p.add_argument('--clip-weights',type=Path);p.add_argument('--output-root',type=Path);a=p.parse_args()
 if a.check_startup:print(json.dumps({'status':'DQ_DEV4_ADAPTER_CPU_PASS','models_loaded':False,'torch_imported':'torch' in sys.modules,'cuda_initialized':False}));return 0
 if not all((a.plan,a.authorization,a.resource_root,a.clip_weights,a.output_root)):raise ValueError('faltan inputs DQ-DEV.4')
 plan=json.loads(a.plan.read_text());validate_plan(plan);spec=plan['calls'][0];call=expected_call(plan,spec);authorization=json.loads(a.authorization.read_text())
 if a.dry_run:
  expected={'call_id':call.call_id,'transition_id':call.transition_id,'stage':call.stage,'arm':call.arm,'query_id':call.query_id,'round_index':call.round_index,'input_sha256':call.input_sha256,'worker_sha256':call.worker_sha256,'model_id':call.model_id,'model_revision':call.model_revision,'model_artifact_sha256':call.model_artifact_sha256,'maximum_calls':1,'maximum_model_loads':1,'automatic_retries':0}
  if authorization.get('status')!='PENDING_OPERATOR_AUTHORIZATION' or authorization.get('approved') is not False or any(authorization.get('call',{}).get(k)!=v for k,v in expected.items()):raise DialogueTransitionError('dry-run requiere request pending exacto')
 else:
  validate_authorization(authorization,call)
  if a.resource_preflight is None:raise DialogueTransitionError('preflight stable-swap-v2 obligatorio')
  preflight=json.loads(a.resource_preflight.read_text())
  if preflight.get('status')!='PASS' or preflight.get('memory_policy')!='stable-swap-v2' or preflight.get('gate',{}).get('passed') is not True or authorization.get('dq_dev4_preflight_sha256')!=sha(a.resource_preflight):raise DialogueTransitionError('preflight stable-swap-v2 divergente')
 if plan.get('runtime',{}).get('backend')!='docker-f511-observable-v1' or plan['runtime']['image_id']!=IMAGE_ID or plan['implementation']['adapter_sha256']!=sha(Path(__file__)) or spec['worker_sha256']!=sha(ROOT/plan['implementation']['worker_path']):raise DialogueTransitionError('runtime/adapter/worker divergente')
 ids_path=a.resource_root/plan['candidate_universe']['candidate_ids_path'];ids=load_ids(ids_path)
 if len(ids)!=253 or sha(ids_path)!=plan['candidate_universe']['candidate_ids_file_sha256'] or candidate_ids_hash(ids)!=plan['candidate_universe']['ordered_candidate_ids_sha256']:raise DialogueTransitionError('universo canónico divergente')
 runtime={'runtime_config_sha256':sha(ROOT/'config/madrid_f46_retriever.json'),'region_config_sha256':sha(ROOT/'config/madrid.yaml'),'clip_weights_sha256':sha(a.clip_weights),'cvg_utils_sha256':plan['runtime_identity']['cvg_utils_sha256']}
 if runtime!=plan['runtime_identity'] or authorization.get('runtime_identity')!=runtime or authorization.get('output_root')!=plan['output_root'] or (not a.dry_run and plan['output_root']!=str(a.output_root)):raise DialogueTransitionError('runtime/output divergente')
 output_root=(a.dry_run_output if a.dry_run else a.output_root)
 if output_root is None:raise ValueError('--dry-run-output es obligatorio')
 request={'schema_version':'1.0','contract_version':'dq-dev2-ct2l-call-v1','status':'PENDING_DRY_RUN' if a.dry_run else 'OPERATOR_AUTHORIZED','approved':False if a.dry_run else True,'authorization_sha256':sha(a.authorization),'call_id':call.call_id,'transition_id':call.transition_id,'query_id':f'{call.query_id}-{call.arm}{call.round_index}','round_index':call.round_index,'arm':call.arm,'text':plan['retrieval_input']['text'],'language':'es','input_sha256':call.input_sha256,'candidate_universe_hash':plan['candidate_universe_hash'],'runtime_identity':runtime,'gallery_id':'madrid-50m','candidate_count':253,'automatic_retries':0,'network_permitted':False,'ground_truth_permitted':False,'references_permitted':False,'h38_h61_permitted':False};output_root.mkdir(parents=True,exist_ok=False);request_path=output_root/'worker-request.json';finalize_json_atomic(output_path=request_path,document=request)
 command=docker_command(integrated_root=ROOT,resource_root=a.resource_root,output_root=output_root,request=request_path,clip=a.clip_weights,worker=plan['implementation']['worker_path'],cvg_utils_sha256=runtime['cvg_utils_sha256']);attempt={'schema_version':'1.0','contract_version':'dq-dev4-ct2l-attempt-v1','attempt_id':'dq-dev4-attempt-sha256-'+hashlib.sha256(json.dumps({'call_id':call.call_id,'authorization_sha256':sha(a.authorization),'request_sha256':sha(request_path),'command':command},sort_keys=True,separators=(',',':')).encode()).hexdigest(),'call_id':call.call_id,'authorization_sha256':sha(a.authorization),'request_sha256':sha(request_path),'request_path':str(request_path),'plan_sha256':sha(a.plan),'adapter_sha256':sha(Path(__file__)),'worker_sha256':spec['worker_sha256'],'image_id':IMAGE_ID,'resource_preflight_sha256':None if a.dry_run else sha(a.resource_preflight),'automatic_retries':0}
 if a.dry_run:
  dry={'schema_version':'1.0','contract_version':'dq-dev4-ct2l-dry-run-v1','status':'DRY_RUN_PASS','attempt_preview':attempt,'command':command,'authorization_consumed':False,'subprocess_started':False,'models_loaded':False,'torch_imported':'torch' in sys.modules,'cuda_initialized':False};finalize_json_atomic(output_path=output_root/'dry-run.json',document=dry);print(json.dumps({'status':dry['status'],'dry_run_sha256':sha(output_root/'dry-run.json')}));return 0
 result=run_once(root=output_root,attempt=attempt,command=command,ranking_path=output_root/'ranking.json',expected_ids_hash=plan['candidate_universe']['ordered_candidate_ids_sha256'])
 print(json.dumps({'status':result['status'],'failure_kind':result['failure_kind'],'supervisor':str(output_root/'supervisor.json')}));return 0 if result['status']=='SUCCEEDED' else 1
if __name__=='__main__':raise SystemExit(main())
