#!/usr/bin/env python3
"""Adapter paired/compile_en hacia el worker histórico Qwen H26."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
from research.dialogue_transition_runner_dqdev2 import DialogueTransitionError,expected_call,validate_authorization,validate_plan
from importlib import import_module

qwen_compile_supervisor_v1 = import_module("fases.04_integracion_ia.Qwen.research.qwen_compile_supervisor_v1")
run_once = qwen_compile_supervisor_v1.run_once
from research.ct2l_supervisor_v3 import sha
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
IMAGE='crosstext2loc-gb10:f511';IMAGE_ID='sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72';MODEL_ID='Qwen/Qwen3-8B';REV='b968826d9c46dd6066d109eabc6255188de91218';MANIFEST='d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570'
def historical_artifact_id(a:Mapping[str,Any])->str:
 payload={k:a[k] for k in ('contract_version','status','query_id','round','spanish_source','compiled_query','provenance')};return 'dialogue-development-compiled-query-sha256-'+hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def docker_command(*,integrated_root:Path,main_root:Path,model:Path,output:Path,request:Path,worker_path:str)->list[str]:return ['docker','run','--rm','--gpus','all','--network','none','--read-only','--tmpfs','/tmp:rw,noexec,nosuid,size=2g','-e','HOME=/tmp','-e','HF_HOME=/tmp/huggingface','-e','HF_HUB_OFFLINE=1','-e','TRANSFORMERS_OFFLINE=1','-v',f'{integrated_root.resolve()}:/workspace/integrated:ro','-v',f'{main_root.resolve()}:/workspace/main:ro','-v',f'{model.resolve()}:/models/Qwen3-8B:ro','-v',f'{output.resolve()}:/run-output:rw','-w','/workspace/main','--entrypoint','python',IMAGE,f'/workspace/main/{worker_path}','--request',f'/run-output/{request.name}','--model-path','/models/Qwen3-8B','--output','/run-output/compiled-query.json']
def validate_raw(a:Mapping[str,Any],*,call,source,worker_sha):
 if a.get('contract_version')!='dialogue-development-compiled-query-v1' or a.get('status')!='compiled_qwen_worker_complete' or a.get('query_id')!=call.query_id or a.get('round')!=call.round_index or a.get('artifact_id')!=historical_artifact_id(a):raise DialogueTransitionError('artefacto histórico incompatible')
 c=a.get('compiled_query',{});s=a.get('spanish_source',{});p=a.get('provenance',{});t=c.get('transformer',{}).get('transformer',{})
 if c.get('query_id')!=f'{call.query_id}-E{call.round_index}' or c.get('round_index')!=call.round_index or c.get('variant')!='en_cartographic' or c.get('language')!='en' or hashlib.sha256(c.get('text','').encode()).hexdigest()!=c.get('text_sha256') or c.get('source_spanish_sha256')!=source['spanish_text_sha256'] or s.get('spanish_text_sha256')!=source['spanish_text_sha256'] or c.get('validation',{}).get('structurally_valid') is not True:raise DialogueTransitionError('compiled query/lineage inválido')
 if t.get('model_id')!=MODEL_ID or t.get('revision')!=REV or t.get('artifact_manifest_sha256')!=MANIFEST or t.get('real_model_inference') is not True or p.get('worker_sha256')!=worker_sha or p.get('model_loads')!=1 or p.get('model_calls')!=1 or p.get('automatic_retries')!=0 or any(p.get(k) is not False for k in ('network_used','ground_truth_used','references_used','vlm_used')):raise DialogueTransitionError('provenance Qwen divergente')
 return c
def project_compiled_call(*,raw:Mapping[str,Any],call,source:Mapping[str,Any],worker_sha:str,raw_sha256:str)->dict[str,Any]:
 compiled=validate_raw(raw,call=call,source=source,worker_sha=worker_sha);return {'schema_version':'1.0','contract_version':'dq-dev61-compiled-query-call-v1','call_id':call.call_id,'query_id':compiled['query_id'],'round_index':compiled['round_index'],'variant':compiled['variant'],'text':compiled['text'],'text_sha256':compiled['text_sha256'],'source_spanish_sha256':compiled['source_spanish_sha256'],'language':'en','real_model_inference':True,'historical_artifact':{'path':'compiled-query.json','sha256':raw_sha256,'artifact_id':raw['artifact_id'],'contract_version':raw['contract_version']}}
def main():
 p=argparse.ArgumentParser();p.add_argument('--check-startup',action='store_true');p.add_argument('--dry-run',action='store_true');p.add_argument('--dry-run-output',type=Path);p.add_argument('--plan',type=Path);p.add_argument('--authorization',type=Path);p.add_argument('--spanish-source',type=Path);p.add_argument('--main-root',type=Path);p.add_argument('--model-path',type=Path);p.add_argument('--output-root',type=Path);a=p.parse_args()
 if a.check_startup:print(json.dumps({'status':'DQ_DEV61_QWEN_ADAPTER_CPU_PASS','models_loaded':False,'torch_imported':'torch' in sys.modules,'cuda_initialized':False}));return 0
 if not all((a.plan,a.authorization,a.spanish_source,a.main_root,a.model_path,a.output_root)):raise ValueError('inputs adapter Qwen ausentes')
 plan=json.loads(a.plan.read_text());validate_plan(plan);spec=next((x for x in plan['calls'] if x['stage']=='compile_en'),None);call=expected_call(plan,spec);auth=json.loads(a.authorization.read_text());source=json.loads(a.spanish_source.read_text())
 if a.dry_run:
  if auth.get('status')!='PENDING_OPERATOR_AUTHORIZATION' or auth.get('approved') is not False or auth.get('call',{}).get('call_id')!=call.call_id:raise DialogueTransitionError('request pending incompatible')
 else:validate_authorization(auth,call)
 worker=(a.main_root/plan['implementation']['worker_path']);deps={k:sha(a.main_root/v) for k,v in plan['implementation']['dependency_paths'].items()}
 if sha(worker)!=spec['worker_sha256'] or deps!=plan['implementation']['dependency_sha256'] or plan['model']['manifest_sha256']!=MANIFEST or plan['model']['snapshot_preflight_sha256']!=auth.get('snapshot_preflight_sha256') or source!={'query_id':call.query_id,'round_index':0,'spanish_text':plan['spanish_source']['spanish_text'],'spanish_text_sha256':call.input_sha256,'available_turns':[],'source_artifact_id':plan['spanish_source']['source_artifact_id']}:raise DialogueTransitionError('worker/dependencias/source/model divergente')
 out=a.dry_run_output if a.dry_run else a.output_root
 if out is None or out.exists():raise ValueError('output root ausente o existente')
 out.mkdir(parents=True);request={'contract_version':'dialogue-development-qwen-request-v1','query_id':call.query_id,'round':0,'action':'start','description':source['spanish_text'],'description_sha256':source['spanish_text_sha256'],'call_id':call.call_id,'authorization_sha256':sha(a.authorization)};request_path=out/'worker-request.json';finalize_public_json_atomic(output_path=request_path,document=request);command=docker_command(integrated_root=ROOT,main_root=a.main_root,model=a.model_path,output=out,request=request_path,worker_path=plan['implementation']['worker_path']);attempt={'attempt_id':'dq-dev61-qwen-attempt-sha256-'+hashlib.sha256(json.dumps({'call_id':call.call_id,'auth':sha(a.authorization),'request':sha(request_path),'command':command},sort_keys=True,separators=(',',':')).encode()).hexdigest(),'call_id':call.call_id,'authorization_sha256':sha(a.authorization),'request_sha256':sha(request_path),'worker_sha256':spec['worker_sha256'],'automatic_retries':0}
 if a.dry_run:
  dry={'schema_version':'1.0','contract_version':'dq-dev61-qwen-dry-run-v1','status':'DRY_RUN_PASS','command':command,'attempt_preview':attempt,'authorization_consumed':False,'subprocess_started':False,'models_loaded':False,'torch_imported':'torch' in sys.modules,'cuda_initialized':False,'ct2l_started':False};finalize_public_json_atomic(output_path=out/'dry-run.json',document=dry);print(json.dumps({'status':'DRY_RUN_PASS','sha256':sha(out/'dry-run.json')}));return 0
 result=run_once(root=out,attempt=attempt,command=command,raw_path=out/'compiled-query.json')
 if result['status']!='WORKER_COMPLETED':print(json.dumps({'status':'FAILED','supervisor':str(out/'supervisor.json')}));return 1
 raw=json.loads((out/'compiled-query.json').read_text());projection=project_compiled_call(raw=raw,call=call,source=source,worker_sha=spec['worker_sha256'],raw_sha256=sha(out/'compiled-query.json'));finalize_public_json_atomic(output_path=out/f'{call.call_id}.json',document=projection);print(json.dumps({'status':'SUCCEEDED','call_id':call.call_id,'projection_sha256':sha(out/f'{call.call_id}.json')}));return 0
if __name__=='__main__':raise SystemExit(main())
