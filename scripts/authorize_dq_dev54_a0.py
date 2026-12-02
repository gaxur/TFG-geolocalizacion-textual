#!/usr/bin/env python3
"""Preflight y autorización única DQ-DEV.5.4 para H26 A0/R0."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_dialogue_v3_visual_worker_smoke import collect_stable_swap_samples
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
EXPECTED='6910d2747a94fbe985309bde60cd4732bcbbf50f'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def gpu():
 out=subprocess.run(['nvidia-smi','--query-compute-apps=pid,process_name,used_memory','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True,timeout=15).stdout;return [{'pid':int(x.split(',')[0]),'process_name':x.split(',')[1].strip(),'used_memory_mib':int(x.split(',')[2])} for x in out.splitlines() if x.strip()]
def gate(samples):
 first,last=samples[0],samples[-1];d={k:last['vmstat'][k]-first['vmstat'][k] for k in first['vmstat']};ram=[x['system']['ram_available_bytes'] for x in samples];reasons=[]
 if min(ram)<40*1024**3 or max(ram)-min(ram)>1024**3:reasons.append('ram_stability_failed')
 if any(x['memory_pressure'].get('status')!='VERIFIED' or x['memory_pressure'][kind]['avg10']>=.10 for x in samples for kind in ('some','full')):reasons.append('memory_pressure_failed')
 if any(d[k]!=0 for k in ('pswpin','pswpout','pgscan_direct','pgsteal_direct','oom_kill')):reasons.append('active_swap_reclaim_or_oom')
 return {'passed':not reasons,'blocking_reasons':reasons,'deltas':d,'diagnostic_major_fault_delta':d.get('pgmajfault'),'ram_available_min_bytes':min(ram),'ram_available_max_bytes':max(ram),'ram_span_bytes':max(ram)-min(ram)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--git-preflight',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--d098-pid',type=int,required=True);p.add_argument('--session-url',required=True);p.add_argument('--session-sha256',required=True);p.add_argument('--operator',required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output autorización ya existe')
 plan=json.loads(a.plan.read_text());request=json.loads(a.request.read_text());manifest=json.loads(a.manifest.read_text());git=json.loads(a.git_preflight.read_text());processes=gpu();session=json.loads(subprocess.run(['curl','-fsS',a.session_url],capture_output=True,text=True,check=True,timeout=15).stdout);ollama=subprocess.run(['ollama','ps'],capture_output=True,text=True,timeout=15);ollama_safe=ollama.returncode==0 and len(ollama.stdout.splitlines())<=1;identity=sha(a.plan)==manifest['plan_sha256'] and sha(a.request)==manifest['request_sha256'] and request['status']=='PENDING_OPERATOR_AUTHORIZATION' and request['approved'] is False and not Path(plan['output_root']).exists() and git.get('status')=='PASS' and git.get('observed_commit')==EXPECTED and git.get('returncode')==0;gpu_safe=len(processes)==1 and processes[0]['pid']==a.d098_pid;session_safe=session.get('status')=='waiting_user' and session.get('session_sha256')==a.session_sha256;samples=collect_stable_swap_samples(count=5,interval_seconds=2);memory=gate(samples);passed=identity and gpu_safe and session_safe and ollama_safe and memory['passed']
 a.output_root.mkdir(parents=True);preflight={'schema_version':'1.0','contract_version':'dq-dev54-a0-resource-preflight-v1','status':'PASS' if passed else 'BLOCKED','recorded_at_utc':now(),'memory_policy':'stable-swap-v2','plan_sha256':sha(a.plan),'request_sha256':sha(a.request),'manifest_sha256':sha(a.manifest),'git_preflight_sha256':sha(a.git_preflight),'cvg_commit':git.get('observed_commit'),'call_id':request['call']['call_id'],'identity_passed':identity,'allowed_existing_gpu_process':processes,'d098':{'pid':a.d098_pid,'session_sha256':session.get('session_sha256'),'healthy':session_safe,'modified':False},'ollama_safe':ollama_safe,'samples':samples,'gate':memory,'worker_started':False,'ct2l_calls':0};finalize_json_atomic(output_path=a.output_root/'resource-preflight.json',document=preflight)
 if not passed:print(json.dumps({'status':'BLOCKED_BY_PREFLIGHT','preflight_sha256':sha(a.output_root/'resource-preflight.json'),'reasons':memory['blocking_reasons']}));return 2
 approved={**request,'status':'OPERATOR_AUTHORIZED','approved':True,'approved_by':a.operator,'approved_at_utc':now(),'source_request_sha256':sha(a.request),'dq_dev53_preflight_sha256':sha(a.output_root/'resource-preflight.json'),'authorization_scope':'only_H26_A0_R0_call_'+request['call']['call_id']};finalize_json_atomic(output_path=a.output_root/'authorization-ct2l.approved.json',document=approved);report={'schema_version':'1.0','contract_version':'dq-dev54-a0-authorization-manifest-v1','status':'AUTHORIZED_NOT_CONSUMED','call_id':request['call']['call_id'],'source_request_sha256':sha(a.request),'preflight_sha256':sha(a.output_root/'resource-preflight.json'),'approved_authorization_sha256':sha(a.output_root/'authorization-ct2l.approved.json'),'automatic_retries':0,'authorized_ct2l_calls':1,'qwen_authorized':False,'a2_authorized':False,'h27_authorized':False};finalize_json_atomic(output_path=a.output_root/'authorization-manifest.json',document=report);print(json.dumps(report,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
