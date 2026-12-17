#!/usr/bin/env python3
"""Adapter Qwen DQ-DEV.2 por call ID; no contiene ni carga el modelo."""
from __future__ import annotations

import argparse,hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from research.dialogue_transition_runner_dqdev2 import DialogueTransitionError,digest,expected_call,validate_authorization,validate_plan
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def build_command(*,worker:Path,request:Path,model_path:Path,output:Path)->list[str]:return [sys.executable,str(worker),'--request',str(request),'--model-path',str(model_path),'--output',str(output)]
def main():
    p=argparse.ArgumentParser();p.add_argument('--check-startup',action='store_true');p.add_argument('--authorization',type=Path);p.add_argument('--plan',type=Path);p.add_argument('--call-key');p.add_argument('--spanish-source',type=Path);p.add_argument('--worker',type=Path);p.add_argument('--model-path',type=Path);p.add_argument('--model-manifest-sha256');p.add_argument('--output-root',type=Path);a=p.parse_args()
    if a.check_startup:print(json.dumps({'status':'DQ_DEV2_QWEN_ADAPTER_CPU_PASS','models_loaded':False,'cuda_initialized':False,'network_used':False}));return 0
    if not all((a.authorization,a.plan,a.call_key,a.spanish_source,a.worker,a.model_path,a.model_manifest_sha256,a.output_root)) or a.output_root.exists():raise ValueError('adapter Qwen requiere inputs y output nuevo')
    plan=json.loads(a.plan.read_text());validate_plan(plan);spec=next((x for x in plan['calls'] if x['call_key']==a.call_key),None)
    if plan['mode']!='paired' or spec is None or spec['stage']!='compile_en':raise DialogueTransitionError('adapter Qwen requiere call compile_en paired')
    authorization=json.loads(a.authorization.read_text());call=expected_call(plan,spec);validate_authorization(authorization,call);source=json.loads(a.spanish_source.read_text())
    if call.worker_sha256!=sha(a.worker) or authorization.get('output_root')!=str(a.output_root) or source.get('spanish_text_sha256')!=call.input_sha256 or source.get('query_id')!=call.query_id or source.get('round_index')!=call.round_index or hashlib.sha256(source.get('spanish_text','').encode()).hexdigest()!=source.get('spanish_text_sha256') or authorization.get('model_manifest_sha256')!=a.model_manifest_sha256:raise DialogueTransitionError('worker/output/source/model Qwen divergente')
    a.output_root.mkdir(parents=True);request={'contract_version':'dialogue-development-qwen-request-v1' if call.round_index==0 else 'dialogue-development-qwen-request-v2','query_id':call.query_id,'round':call.round_index,'action':'start' if call.round_index==0 else 'answer','description':source['spanish_text'] if call.round_index==0 else None,'description_sha256':source['spanish_text_sha256'] if call.round_index==0 else None,'spanish_source':source if call.round_index>0 else None,'call_id':call.call_id,'authorization_sha256':sha(a.authorization)};request_path=a.output_root/'worker-request.json';finalize_json_atomic(output_path=request_path,document=request);raw=a.output_root/'compiled-query.json';result=subprocess.run(build_command(worker=a.worker,request=request_path,model_path=a.model_path,output=raw),capture_output=True,text=True,timeout=240)
    if result.returncode!=0:raise RuntimeError('worker Qwen externo falló sin retry')
    artifact=json.loads(raw.read_text());compiled=artifact.get('compiled_query',{})
    if artifact.get('query_id')!=call.query_id or artifact.get('round')!=call.round_index or compiled.get('source_spanish_sha256')!=source['spanish_text_sha256']:raise DialogueTransitionError('compiled query no corresponde a call')
    artifact['call_id']=call.call_id;call_artifact=a.output_root/f'{call.call_id}.json';finalize_json_atomic(output_path=call_artifact,document=artifact);print(json.dumps({'status':'completed','call_id':call.call_id,'call_artifact':str(call_artifact),'artifact_sha256':sha(call_artifact)}));return 0
if __name__=='__main__':raise SystemExit(main())
