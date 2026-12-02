#!/usr/bin/env python3
"""Materializa solicitud Qwen E0 desde una sesión preparada; no ejecuta modelos."""
from __future__ import annotations
import argparse,hashlib,json,os
from pathlib import Path
from research.dq_pilot_real_adapters_v1 import QWEN_IDENTITY
from src.tfg_phase0.dialogue_freetext_v1 import build_freetext_prompt,render_literal_transcript
def sha_bytes(value:bytes)->str:return hashlib.sha256(value).hexdigest()
def sha(path:Path)->str:return sha_bytes(path.read_bytes())
def atomic(path:Path,value):
 raw=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()+b"\n";path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp")
 with tmp.open('xb') as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
 os.replace(tmp,path);os.chmod(path,0o600)
def main():
 p=argparse.ArgumentParser();p.add_argument('--session-root',type=Path,required=True);p.add_argument('--session-id',required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--worker',type=Path,default=Path('scripts/run_dialogue_freetext_worker.py'));a=p.parse_args()
 if not a.session_id.startswith('dq-iterative-'):raise SystemExit('session-id inválido')
 source=a.session_root/a.session_id/'session.json'
 if not source.is_file():raise SystemExit('sesión no encontrada')
 session=json.loads(source.read_text());expected=sha_bytes(json.dumps({k:v for k,v in session.items() if k!='session_sha256'},ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
 if session.get('session_sha256')!=expected or session.get('status')!='waiting_authorization' or session.get('current_stage')!='QWEN_E0' or session.get('gpu_used') is not False or session.get('search_executed') is not False:raise SystemExit('sesión no está preparada para Qwen E0')
 description=session['description_es'];transcript=render_literal_transcript(description,[]);prompt=build_freetext_prompt(transcript);request={'schema_version':'1.0','contract_version':'dq-pilot28-qwen-e0-request-v1','session_id':a.session_id,'stage':'E0','description_sha256':hashlib.sha256(description.encode()).hexdigest(),'transcript':transcript,'transcript_sha256':hashlib.sha256(transcript.encode()).hexdigest(),'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'prompt_version':QWEN_IDENTITY['prompt_version'],'model':QWEN_IDENTITY,'generation':{'do_sample':False,'temperature':None,'max_new_tokens':256,'enable_thinking':False},'constraints':{'ground_truth_used':False,'network_permitted':False,'downloads_permitted':False,'training_permitted':False,'automatic_retries':0,'fallbacks':0}}
 request_sha=sha_bytes(json.dumps(request,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()+b'\n');plan={'schema_version':'1.0','contract_version':'dq-pilot28-qwen-e0-plan-v1','status':'PENDING_OPERATOR_AUTHORIZATION','session_id':a.session_id,'session_sha256':session['session_sha256'],'request_sha256':request_sha,'worker_sha256':sha(a.worker),'maximum_model_loads':1,'maximum_inferences':1,'timeout_seconds':360,'measured_prior_load_ms_range':[82035.84,89282.41],'measured_prior_cuda_peak_allocated_bytes':16425854976,'output_artifacts':['qwen-e0.json','runtime-telemetry.json','release.json','terminal-commit.json'],'stop_conditions':['foreign_cuda_process','ollama_model_resident','memory_gate_failure','swap_io_or_direct_reclaim','oom','identity_or_hash_mismatch','first_runtime_failure','unexpected_network_access','release_failure'],'automatic_retries':0,'fallbacks':0,'gpu_used':False};authorization={'schema_version':'1.0','contract_version':'dq-pilot28-qwen-e0-authorization-pending-v1','status':'PENDING_OPERATOR_AUTHORIZATION','approved':False,'gpu_authorized':False,'session_id':a.session_id,'session_sha256':session['session_sha256'],'request_sha256':request_sha,'plan_sha256':None,'model_id':QWEN_IDENTITY['model_id'],'model_revision':QWEN_IDENTITY['revision'],'model_manifest_sha256':QWEN_IDENTITY['artifact_manifest_sha256'],'maximum_model_loads':1,'maximum_inferences':1,'timeout_seconds':360,'automatic_retries':0,'fallbacks':0,'network_permitted':False,'downloads_permitted':False,'training_permitted':False,'ground_truth_permitted':False,'h33_permitted':False,'h38_h61_permitted':False,'single_use':True,'reusable':False,'authorization_consumed':False}
 if a.output_root.exists():raise SystemExit('output-root preexistente')
 atomic(a.output_root/'request.json',request);atomic(a.output_root/'plan.json',plan);plan_sha=sha(a.output_root/'plan.json');authorization['plan_sha256']=plan_sha;atomic(a.output_root/'authorization.pending.json',authorization);print(json.dumps({'status':'DQ_PILOT28_QWEN_E0_AUTHORIZATION_PREPARED','session_id':a.session_id,'description_sha256':request['description_sha256'],'request_sha256':sha(a.output_root/'request.json'),'plan_sha256':plan_sha,'gpu_used':False},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
