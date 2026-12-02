#!/usr/bin/env python3
"""Deriva seis autorizaciones CT2L consumibles tras stable-swap-v2 PASS."""
from __future__ import annotations
import argparse,hashlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--aggregate-authorization',type=Path,required=True);p.add_argument('--resource-preflight',type=Path,required=True);a=p.parse_args();aggregate=json.loads(a.aggregate_authorization.read_text());pre=json.loads(a.resource_preflight.read_text());manifest=json.loads((a.campaign_root/'manifest.json').read_text())
 if aggregate['status']!='OPERATOR_AUTHORIZED' or aggregate['approved'] is not True or aggregate['gpu_authorized'] is not True or aggregate['manifest_sha256']!=sha(a.campaign_root/'manifest.json'):raise SystemExit('aggregate authorization incompatible')
 if pre.get('status')!='PASS' or pre.get('memory_policy')!='stable-swap-v2' or pre.get('gate',{}).get('passed') is not True or pre.get('compute_processes_before')!=[]:raise SystemExit('preflight incompatible')
 records=[]
 for row in manifest['records']:
  pending_path=Path(row['pending_authorization_path']);plan_path=Path(row['plan_path']);pending=json.loads(pending_path.read_text());plan=json.loads(plan_path.read_text());call=pending['call'];root=a.campaign_root/'authorizations'/row['query_id'];root.mkdir(parents=True);auth={**pending,'authorization_id':'dq-dev620-authorized-'+row['query_id'],'status':'OPERATOR_AUTHORIZED','approved':True,'approved_by':aggregate['approved_by'],'approved_at_utc':now(),'output_root':plan['output_root'],'dq_dev53_preflight_sha256':sha(a.resource_preflight),'aggregate_authorization_sha256':sha(a.aggregate_authorization),'dq_dev620_manifest_sha256':sha(a.campaign_root/'manifest.json')};path=root/'authorization.approved.json';finalize_public_json_atomic(output_path=path,document=auth);records.append({'query_id':row['query_id'],'call_id':call['call_id'],'authorization_path':str(path),'authorization_sha256':sha(path),'plan_path':str(plan_path),'output_root':plan['output_root']})
 derived={'schema_version':'1.0','contract_version':'dq-dev620-derived-call-authorizations-v1','status':'AUTHORIZED_NOT_CONSUMED','aggregate_authorization_sha256':sha(a.aggregate_authorization),'resource_preflight_sha256':sha(a.resource_preflight),'records':records,'maximum_calls':6,'automatic_retries':0};finalize_public_json_atomic(output_path=a.campaign_root/'derived-authorizations.json',document=derived);print(json.dumps({'status':derived['status'],'sha256':sha(a.campaign_root/'derived-authorizations.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
