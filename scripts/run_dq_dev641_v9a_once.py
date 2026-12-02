#!/usr/bin/env python3
"""Ejecuta una única inferencia V9a/V11 con contrato compartido validado."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.dq_dev640_visual_runtime import command
from scripts.run_dq_dev622_visual_campaign import atomic
from scripts.run_dq_dev66_visual_docker import gpu_snapshot
from src.tfg_phase0.atomic_output_runtime import validate_owner_mode
from src.tfg_phase0.question_policy_outcome_v2 import legacy_projection
from src.tfg_phase0.visual_authorization_v9a import validate_authorization_v9a
MANIFEST='4c01c7d306aab8bad30e3cfb49b1e71fdd8f336b65e6b7e4fa916372d0068ff9'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def validate(a):
 auth=json.loads(a.authorization.read_text());pre=json.loads(a.preflight.read_text());manifest=json.loads(a.manifest.read_text());runtime_sha=sha(a.manifest);supervisor_sha=sha(Path(__file__))
 if runtime_sha!=MANIFEST or manifest.get('decision')!='VISUAL_V9A_AUTHORIZATION_CONTRACT_READY' or pre.get('status')!='PASS' or pre.get('compute_processes')!=[] or pre.get('models_loaded')!=0 or pre.get('physical_inferences')!=0:raise SystemExit('manifest/preflight DQ-DEV.6.41 incompatible')
 validate_owner_mode(a.output_root,uid=1000,gid=1000,mode=0o750)
 if list(a.output_root.iterdir()) or (a.output_root/'attempt.json').exists():raise SystemExit('output DQ-DEV.6.41 consumido')
 validated=validate_authorization_v9a(auth,profile_path=a.package/'profile.json',request_path=a.package/'request.json',output_root=Path('/run-output/worker'),output_guard_root=a.output_root/'worker',runtime_manifest_sha256=runtime_sha,expected_supervisor_sha256=supervisor_sha)
 if gpu_snapshot():raise SystemExit('compute incompatible antes de V9a')
 return auth,validated,runtime_sha,supervisor_sha
def run(command,timeout=300):
 p=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);start=time.perf_counter();snaps=[]
 while p.poll() is None:
  snaps.append({'elapsed_ms':(time.perf_counter()-start)*1000,'processes':gpu_snapshot()})
  if time.perf_counter()-start>timeout:p.kill();break
  time.sleep(1)
 out,err=p.communicate();return p.returncode,out,err,(time.perf_counter()-start)*1000,snaps
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('dry-run','execute'),required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--xgrammar-site',type=Path,required=True);a=p.parse_args();auth,validated,runtime_sha,supervisor_sha=validate(a);cmd=command(mode='execute',package=a.package,authorization=a.authorization,output_root=a.output_root,cache=a.cache,model=a.model,xgrammar_site=a.xgrammar_site,runtime_manifest_sha256=runtime_sha,execution_supervisor_sha256=supervisor_sha)
 if a.mode=='dry-run':print(json.dumps({'status':'DQ_DEV641_DRY_RUN_PASS','authorization_validation':validated,'command':cmd,'qwen_text_calls':0,'ct2l_calls':0,'authorization_consumed':False,'subprocess_started':False,'models_loaded':0,'physical_inferences':0},sort_keys=True));return 0
 atomic(a.output_root/'attempt.json',{'schema_version':'1.0','contract_version':'dq-dev641-v9a-h28-e0-attempt-v1','authorization_sha256':sha(a.authorization),'authorization_id':auth['authorization_id'],'manifest_sha256':runtime_sha,'preflight_sha256':sha(a.preflight),'package_profile_sha256':sha(a.package/'profile.json'),'package_request_sha256':sha(a.package/'request.json'),'authorization_consumed':True,'automatic_retries':0})
 rc,out,err,duration,snaps=run(cmd);worker=a.output_root/'worker';outcome=json.loads((worker/'outcome.json').read_text()) if (worker/'outcome.json').is_file() else None
 if outcome:atomic(a.output_root/'question-policy-decision.json',legacy_projection(outcome))
 final=outcome['final_outcome'] if outcome else 'TECHNICAL_FAILURE';status='COMPLETED' if final in {'PUBLISHED_ASK','STOP','ABSTAIN','VALIDATION_REJECTED'} else 'FAILED';observed=[x for s in snaps for x in s['processes']];supervisor={'schema_version':'1.0','contract_version':'dq-dev641-v9a-h28-e0-supervisor-v1','status':status,'returncode':rc,'duration_ms':duration,'stdout':out[-8192:],'stderr':err[-8192:],'outcome_sha256':sha(worker/'outcome.json') if outcome else None,'final_outcome':final,'legacy_decision_sha256':sha(a.output_root/'question-policy-decision.json') if outcome else None,'raw_preserved':(worker/'raw-output.json').is_file(),'commit':(worker/'commit.json').is_file(),'failure':(worker/'failure.json').is_file(),'budget_authorized':{'qwen_text_calls':0,'ct2l_calls':0,'qwen3_vl_calls':1,'model_loads':1,'automatic_retries':0},'budget_observed':{'qwen_text_calls':0,'ct2l_calls':0,'qwen3_vl_calls':1 if (worker/'telemetry.json').is_file() else 0,'model_loads':1 if (worker/'telemetry.json').is_file() else 0,'physical_inferences':1 if (worker/'raw-output.json').is_file() else 0},'gpu_monitor':{'sample_count':len(snaps),'maximum_reported_memory_mib':max((int(x['used_memory_mib']) for x in observed if x['used_memory_mib'].isdigit()),default=None),'snapshots':snaps},'human_answers':0,'e1_executed':False};atomic(a.output_root/'supervisor.json',supervisor);print(json.dumps({'status':'H28_E0_V9A_RECOVERY_COMPLETED','final_outcome':final,'supervisor_sha256':sha(a.output_root/'supervisor.json')},sort_keys=True));return 0 if status=='COMPLETED' else 2
if __name__=='__main__':raise SystemExit(main())
