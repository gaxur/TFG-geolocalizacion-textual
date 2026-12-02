#!/usr/bin/env python3
"""Preflight de recursos y autorizaciones exactas DQ-DEV.3 para H26."""
from __future__ import annotations

import argparse,hashlib,json,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from scripts.run_dialogue_v3_visual_worker_smoke import collect_stable_swap_samples


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def gpu_processes():
    result=subprocess.run(['nvidia-smi','--query-compute-apps=pid,process_name,used_memory','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True,timeout=15);rows=[]
    for line in result.stdout.splitlines():
        if line.strip():pid,name,memory=(x.strip() for x in line.split(',',2));rows.append({'pid':int(pid),'process_name':name,'used_memory_mib':int(memory)})
    return rows
def session(url):return json.loads(subprocess.run(['curl','-fsS',url],capture_output=True,text=True,check=True,timeout=15).stdout)
def stable_swap_v2(samples):
    first,last=samples[0],samples[-1];deltas={key:last['vmstat'][key]-first['vmstat'][key] for key in first['vmstat']};ram=[row['system']['ram_available_bytes'] for row in samples];psi_ok=all(row['memory_pressure'].get('status')=='VERIFIED' and row['memory_pressure'][kind]['avg10']<0.10 for row in samples for kind in ('some','full'));blocking=('pswpin','pswpout','pgscan_direct','pgsteal_direct','oom_kill');reasons=[]
    if min(ram)<40*1024**3 or max(ram)-min(ram)>1024**3:reasons.append('ram_stability_failed')
    if not psi_ok:reasons.append('memory_pressure_not_safe_or_unverified')
    if any(deltas[key]!=0 for key in blocking):reasons.append('active_swap_reclaim_or_oom')
    return {'passed':not reasons,'blocking_reasons':reasons,'policy':'stable-swap-v2','sample_count':len(samples),'interval_seconds':2,'deltas':deltas,'active_counters':sorted(key for key,value in deltas.items() if value),'diagnostic_major_fault_delta':deltas.get('pgmajfault'),'ram_available_min_bytes':min(ram),'ram_available_max_bytes':max(ram),'ram_drop_span_bytes':max(ram)-min(ram),'residual_risk':'swap nearly full; abort on swap-in/out, direct reclaim, OOM, PSI or RAM gate'}
def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);p.add_argument('--requests-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--d098-pid',type=int,required=True);p.add_argument('--session-url',required=True);p.add_argument('--session-sha256',required=True);p.add_argument('--operator',required=True);a=p.parse_args()
    if a.output_root.exists():raise ValueError('output authorization root ya existe')
    manifest=json.loads(a.manifest.read_text());before=gpu_processes();live=session(a.session_url);ollama=subprocess.run(['ollama','ps'],capture_output=True,text=True,timeout=15);ollama_safe=ollama.returncode==0 and len(ollama.stdout.splitlines())<=1;allowed=before==[{'pid':a.d098_pid,'process_name':'/usr/bin/python','used_memory_mib':before[0]['used_memory_mib']}] if len(before)==1 else False
    samples=collect_stable_swap_samples(count=5,interval_seconds=2);gate=stable_swap_v2(samples);session_ok=live.get('session_sha256')==a.session_sha256 and live.get('status')=='waiting_user';passed=manifest.get('status')=='prepared_not_authorized' and manifest.get('approved_count')==0 and allowed and ollama_safe and session_ok and gate['passed']
    a.output_root.mkdir(parents=True);preflight={'schema_version':'1.0','contract_version':'dq-dev3-h26-resource-preflight-v1','recorded_at_utc':now(),'status':'PASS' if passed else 'BLOCKED','manifest_sha256':sha(a.manifest),'allowed_existing_gpu_process':before,'d098':{'pid':a.d098_pid,'session_sha256':live.get('session_sha256'),'expected_session_sha256':a.session_sha256,'healthy':session_ok,'modified':False},'ollama_safe':ollama_safe,'memory_policy':'stable-swap-v2','samples':samples,'gate':gate,'foreign_gpu_processes':[] if allowed else before,'worker_started':False,'ct2l_calls':0};finalize_json_atomic(output_path=a.output_root/'preflight.json',document=preflight)
    if not passed:print(json.dumps({'status':'BLOCKED_BY_GPU_RESOURCE_CONFLICT','preflight':str(a.output_root/'preflight.json'),'reasons':gate['blocking_reasons']}));return 2
    approvals=[]
    for row in manifest['h26_requests']:
        base=a.requests_root/row['task_id'];pending=base/'authorization-ct2l.request.json';plan=base/'plan.json'
        if sha(plan)!=row['plan_sha256'] or sha(pending)!=row['request_sha256']:raise ValueError('plan/request divergente')
        document=json.loads(pending.read_text());document.update({'status':'OPERATOR_AUTHORIZED','approved':True,'approved_by':a.operator,'approved_at_utc':now(),'source_request_sha256':sha(pending),'dq_dev3_preflight_sha256':sha(a.output_root/'preflight.json'),'authorization_scope':'only_this_h26_ct2l_call'});output=base/'authorization-ct2l.approved.json';finalize_json_atomic(output_path=output,document=document);approvals.append({'task_id':row['task_id'],'call_id':document['call']['call_id'],'pending_request_sha256':sha(pending),'approved_authorization_sha256':sha(output),'approved_path':str(output)})
    report={'schema_version':'1.0','contract_version':'dq-dev3-h26-authorization-manifest-v1','status':'AUTHORIZED_THREE_CALLS_NOT_YET_CONSUMED','manifest_sha256':sha(a.manifest),'preflight_sha256':sha(a.output_root/'preflight.json'),'approvals':approvals,'qwen_calls_authorized':0,'ct2l_calls_authorized':3,'automatic_retries':0,'h27_h37_authorized':False,'r3_e3_authorized':False};finalize_json_atomic(output_path=a.output_root/'authorizations.json',document=report);print(json.dumps({'status':report['status'],'approvals':len(approvals),'preflight_sha256':report['preflight_sha256']}));return 0
if __name__=='__main__':raise SystemExit(main())
