#!/usr/bin/env python3
"""Autoriza exclusivamente H27 A0/R0."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
OTHER=['H28','H29','H31','H33','H36','H37']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def main():
 p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--cohort-root',type=Path,required=True);p.add_argument('--resource-preflight',type=Path,required=True);p.add_argument('--git-preflight',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--operator',required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output auth existe')
 plan=json.loads(a.plan.read_text());req=json.loads(a.request.read_text());res=json.loads(a.resource_preflight.read_text());git=json.loads(a.git_preflight.read_text());states=subprocess.run(['docker','inspect','-f','{{.State.Status}}','f8d9f5e13bd5','01465c8a4c70','c924cd13ecd6'],capture_output=True,text=True,check=True).stdout.split();others=True
 for q in OTHER:
  other=json.loads((a.cohort_root/f'pending/{q}/A0-R0/authorization-ct2l.request.json').read_text());others=others and other['approved'] is False and not (a.cohort_root/f'pending/{q}/A0-R0/run').exists()
 passed=plan['query_id']=='H27' and plan['evaluation_arm']=='A0' and plan['target_round']==0 and req['call']['query_id']=='H27' and req['status']=='PENDING_OPERATOR_AUTHORIZATION' and req['approved'] is False and not Path(plan['output_root']).exists() and others and states==['exited']*3 and res.get('status')=='PASS' and res.get('gate',{}).get('passed') is True and res.get('compute_processes_before')==[] and git.get('status')=='PASS' and git.get('observed_commit')==plan['runtime_identity']['cvg_commit']
 a.output_root.mkdir(parents=True);check={'schema_version':'1.0','contract_version':'dq-dev60-h27-a0-preflight-v1','status':'PASS' if passed else 'BLOCKED','recorded_at_utc':now(),'plan_sha256':sha(a.plan),'request_sha256':sha(a.request),'resource_preflight_sha256':sha(a.resource_preflight),'git_preflight_sha256':sha(a.git_preflight),'container_states':states,'call_id':req['call']['call_id'],'other_queries_untouched':others,'ct2l_calls':0};finalize_json_atomic(output_path=a.output_root/'combined-preflight.json',document=check)
 if not passed:print(json.dumps({'status':'BLOCKED_BY_PREFLIGHT'}));return 2
 approved={**req,'status':'OPERATOR_AUTHORIZED','approved':True,'approved_by':a.operator,'approved_at_utc':now(),'source_request_sha256':sha(a.request),'dq_dev53_preflight_sha256':sha(a.resource_preflight),'dq_dev60_combined_preflight_sha256':sha(a.output_root/'combined-preflight.json'),'authorization_scope':'only_H27_A0_R0_call_'+req['call']['call_id']};finalize_json_atomic(output_path=a.output_root/'authorization-ct2l.approved.json',document=approved);report={'schema_version':'1.0','contract_version':'dq-dev60-h27-a0-auth-manifest-v1','status':'AUTHORIZED_NOT_CONSUMED','call_id':req['call']['call_id'],'approved_authorization_sha256':sha(a.output_root/'authorization-ct2l.approved.json'),'resource_preflight_sha256':sha(a.resource_preflight),'automatic_retries':0,'authorized_ct2l_calls':1,'qwen_authorized':False,'other_queries_authorized':False};finalize_json_atomic(output_path=a.output_root/'authorization-manifest.json',document=report);print(json.dumps(report,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
