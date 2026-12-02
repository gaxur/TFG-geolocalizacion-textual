#!/usr/bin/env python3
"""Preflight CPU del runtime secuencial H26, sin pesos ni CUDA."""
from __future__ import annotations
import argparse,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from src.tfg_phase0.dialogue_development_runtime import f511_worker_command,sha256_file
from scripts.run_dialogue_v3_visual_worker_smoke import STABLE_SWAP_INTERVAL_SECONDS,STABLE_SWAP_SAMPLES,collect_stable_swap_samples,evaluate_memory_gate
from scripts.run_qwen3_vl_8b_memory_smoke import compute_processes
IMAGE_ID='sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72'
def run(command):
 result=subprocess.run(command,capture_output=True,text=True,timeout=120)
 if result.returncode:raise RuntimeError(result.stderr.strip())
 return json.loads(result.stdout.strip().splitlines()[-1])
def main():
 p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--cohort',type=Path,required=True);p.add_argument('--qwen-request',type=Path,required=True);p.add_argument('--ct2l-request',type=Path,required=True);p.add_argument('--qwen-model-path',type=Path,required=True);p.add_argument('--clip-cache',type=Path,default=Path.home()/'.cache/clip');p.add_argument('--f3-bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();plan=json.loads(a.plan.read_text());cohort=json.loads(a.cohort.read_text())
 inspected=subprocess.run(['docker','image','inspect',plan['runtime']['container_image'],'--format','{{.Id}}'],capture_output=True,text=True,check=True).stdout.strip()
 if inspected!=IMAGE_ID or inspected!=plan['runtime']['container_image_id']:raise ValueError('imagen f511 divergente')
 scratch=a.output.parent/'preflight-scratch';scratch.mkdir(parents=True,exist_ok=True)
 qcmd=f511_worker_command(image=plan['runtime']['container_image'],project_root=ROOT,output_root=scratch,worker='scripts/run_dialogue_development_qwen_worker.py',arguments=['--check-startup','--model-path','/models/Qwen3-8B'],qwen_model_path=a.qwen_model_path,use_gpu=False);qwen=run(qcmd)
 relative_f3=a.f3_bundle.resolve().relative_to(ROOT).as_posix();ccmd=f511_worker_command(image=plan['runtime']['container_image'],project_root=ROOT,output_root=scratch,worker='scripts/run_dialogue_development_ct2l_worker.py',arguments=['--check-startup','--runtime-config','/workspace/project/config/madrid_f46_retriever.json','--region-config','/workspace/project/config/madrid.yaml','--f3-bundle',f'/workspace/project/{relative_f3}','--clip-weights','/root/.cache/clip/ViT-L-14-336px.pt','--cvg-utils-sha256','18dad4696c205dba5f934f9382ff5bd7d380c502680e462612bbdc49229ba597'],clip_cache=a.clip_cache,use_gpu=False);ct2l=run(ccmd)
 ollama=subprocess.run(['ollama','ps'],capture_output=True,text=True,timeout=10);ollama_status='no_model_resident' if ollama.returncode==0 and len(ollama.stdout.splitlines())<=1 else 'model_resident_or_unverified';samples=collect_stable_swap_samples(count=STABLE_SWAP_SAMPLES,interval_seconds=STABLE_SWAP_INTERVAL_SECONDS);gate=evaluate_memory_gate(policy='stable-swap',host_compute_process_count=len(compute_processes()),host_ollama_status=ollama_status,samples=samples)
 requests={'qwen':json.loads(a.qwen_request.read_text()),'ct2l':json.loads(a.ct2l_request.read_text())};ready=qwen['status']=='QWEN_WORKER_CPU_PASS' and ct2l['status']=='CT2L_WORKER_CPU_PASS' and gate['passed'] and all(value['status']=='PENDING_OPERATOR_AUTHORIZATION' and value['approved'] is False for value in requests.values())
 document={'schema_version':'1.0','contract_version':'dialogue-development-h26-sequential-preflight-v1','status':'H26_RUNTIME_READY_AWAITING_AUTHORIZATION' if ready else 'BLOCKED_BEFORE_AUTHORIZATION','models_loaded':False,'cuda_initialized':False,'real_inferences':0,'network_used':False,'plan_id':plan['plan_id'],'plan_sha256':sha256_file(a.plan),'cohort_sha256':sha256_file(a.cohort),'container_image_id':inspected,'backend':plan['runtime']['backend'],'qwen_worker':qwen,'ct2l_worker':ct2l,'resource_gate':gate,'ollama_status':ollama_status,'authorizations':{'qwen_request_sha256':sha256_file(a.qwen_request),'ct2l_request_sha256':sha256_file(a.ct2l_request),'approved':0},'restrictions':{'query_id':'H26','action':'start','qwen_loads_calls':[1,1],'ct2l_loads_calls':[1,1],'automatic_retries':0,'ground_truth':False,'references':False,'network':False,'vlm':False,'h38_h61':False},'checks':{'separate_ephemeral_processes':True,'qwen_finishes_before_ct2l_starts':True,'simultaneous_model_residency':False,'artifact_hash_boundary':True,'expected_stop':'awaiting_answer_after_question_1'}};finalize_json_atomic(output_path=a.output,document=document);print(json.dumps({'status':document['status'],'output':str(a.output)}));return 0
if __name__=='__main__':raise SystemExit(main())
