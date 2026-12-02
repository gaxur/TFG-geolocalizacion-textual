#!/usr/bin/env python3
"""Supervisa workers efímeros secuenciales para una transición development."""
from __future__ import annotations
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.dialogue_development import validate_authorization,validate_response
from src.tfg_phase0.dialogue_development_runtime import run_h26_sequential,sha256_file
from scripts.run_qwen3_vl_8b_memory_smoke import atomic_write_json,utc_now
def main():
 p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--cohort',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--mode',choices=('preflight','start','answer','paired'),default='preflight');p.add_argument('--query-id');p.add_argument('--session',type=Path);p.add_argument('--turn-package',type=Path);p.add_argument('--response',type=Path);p.add_argument('--accumulation',type=Path);p.add_argument('--qwen-authorization',type=Path);p.add_argument('--ct2l-authorization',type=Path);p.add_argument('--qwen-model-path',type=Path);p.add_argument('--session-config',type=Path,default=ROOT/'config/dialogue_v3_real_session_madrid_prueba_visual_01.json');p.add_argument('--runtime-config',type=Path,default=ROOT/'config/madrid_f46_retriever.json');p.add_argument('--region-config',type=Path,default=ROOT/'config/madrid.yaml');p.add_argument('--clip-cache',type=Path,default=Path.home()/'.cache/clip');p.add_argument('--f3-bundle',type=Path);a=p.parse_args();plan=json.loads(a.plan.read_text());cohort=json.loads(a.cohort.read_text())
 if plan.get('contract_version')!='dialogue-development-execution-plan-v1':raise ValueError('plan incompatible')
 if a.mode=='preflight':print(json.dumps({'status':'PREPARED_NOT_EXECUTED','plan_id':plan['plan_id'],'models_loaded':False,'vlm_executed':False}));return 0
 if a.mode!='start' or a.query_id!='H26':raise ValueError('runtime secuencial v1 autoriza exclusivamente --mode start --query-id H26')
 if not all((a.qwen_authorization,a.ct2l_authorization,a.qwen_model_path,a.f3_bundle)):raise ValueError('start requiere autorizaciones Qwen/CT2L, modelo local y F3')
 action='start';target_query='H26'
 for stage,path in (('qwen3_8b',a.qwen_authorization),('ct2l',a.ct2l_authorization)):validate_authorization(json.loads(path.read_text()),stage=stage,plan_path=a.plan,runner_path=Path(__file__),output_root=a.output_root,project_root=ROOT,query_id=target_query,action=action)
 from scripts.run_dialogue_v3_visual_worker_smoke import STABLE_SWAP_INTERVAL_SECONDS,STABLE_SWAP_SAMPLES,collect_stable_swap_samples,evaluate_memory_gate
 from scripts.run_qwen3_vl_8b_memory_smoke import compute_processes
 memory_policy=plan.get('gates',{}).get('memory_policy')
 if memory_policy!='stable-swap-v2':raise ValueError('plan H26 requiere memory_policy stable-swap-v2')
 ollama=subprocess.run(['ollama','ps'],capture_output=True,text=True,timeout=10);ollama_status='no_model_resident' if ollama.returncode==0 and len(ollama.stdout.splitlines())<=1 else 'model_resident_or_unverified';samples=collect_stable_swap_samples(count=STABLE_SWAP_SAMPLES,interval_seconds=STABLE_SWAP_INTERVAL_SECONDS);gate=evaluate_memory_gate(policy=memory_policy,host_compute_process_count=len(compute_processes()),host_ollama_status=ollama_status,samples=samples);gate_record={'schema_version':'1.0','contract_version':'dialogue-development-resource-gate-v1','recorded_at_utc':utc_now(),'query_id':'H26','action':'start','policy':memory_policy,'ollama_status':ollama_status,'samples':samples,'gate':gate,'models_loaded':False,'cuda_initialized':False};gate_path=a.output_root.parent/(a.output_root.name+'-resource-gate.json');atomic_write_json(gate_path,gate_record)
 if not gate['passed']:raise RuntimeError('stable-swap-v1 bloquea ejecución: '+','.join(gate['blocking_reasons']))
 config=json.loads(a.session_config.read_text());result=run_h26_sequential(cohort=cohort,plan=plan,output_root=a.output_root,image=plan['runtime']['container_image'],project_root=ROOT,qwen_model_path=a.qwen_model_path,clip_cache=a.clip_cache,f3_bundle=a.f3_bundle,runtime_config=a.runtime_config,region_config=a.region_config,cvg_utils_sha256=config['cvg_utils_sha256']);session=result['session'];print(json.dumps({'status':session['status'],'run_id':session['run_id'],'session':result['session_path'],'rounds':1,'turns':1}));return 0
if __name__=='__main__':raise SystemExit(main())
