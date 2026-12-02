#!/usr/bin/env python3
"""Crea, solo tras autorización expresa, una copia aprobada de H27-v3-02."""
from __future__ import annotations
import argparse,hashlib,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'results/generated/dialogue-vpr-adaptive-v3-functional-h27-reset-02');p.add_argument('--output',type=Path,required=True);p.add_argument('--approved-by',required=True);p.add_argument('--approved-at-utc',required=True);p.add_argument('--confirm-authorization-id',required=True);a=p.parse_args()
 if a.confirm_authorization_id!='atlas-dialogue-v3-functional-h27-02':raise SystemExit('authorization_id no confirmado')
 if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',a.approved_at_utc):raise SystemExit('approved_at_utc inválido')
 if a.output.exists():raise SystemExit('output ya existe')
 if sha(a.source/'manifest.json')!='ae074f17d133dd8956a880971ca47e41e1ba4ac829c1be8a4309cd27505bc6fa':raise SystemExit('manifest reset divergente')
 auth_name='dialogue_adaptive_v3_functional_h27_02_authorization.request.json';plan_name='dialogue_v3_functional_h27_02_plan.json';audit_name='POST_SESSION_AUDIT_PLAN.json';auth=json.loads((a.source/auth_name).read_text());assert auth['approved'] is False and auth['status']=='PENDING_OPERATOR_AUTHORIZATION';a.output.mkdir(parents=True);shutil.copyfile(a.source/plan_name,a.output/plan_name);shutil.copyfile(a.source/audit_name,a.output/audit_name);auth.update({'status':'OPERATOR_AUTHORIZED','approved':True,'approved_by':a.approved_by,'approved_at_utc':a.approved_at_utc,'operator_scope_acknowledged':True,'budget_acknowledged':True,'blind_audit_acknowledged':True,'p0_stop_rules_acknowledged':True,'single_consumption_acknowledged':True});(a.output/auth_name).write_bytes(canonical(auth)+b'\n')
 manifest={'schema_version':'1.0','contract_version':'dialogue-v3-functional-h27-02-approved-manifest-v1','status':'OPERATOR_AUTHORIZED_NOT_CONSUMED','authorization_id':auth['authorization_id'],'pending_parent_manifest_sha256':'ae074f17d133dd8956a880971ca47e41e1ba4ac829c1be8a4309cd27505bc6fa','authorization_sha256':sha(a.output/auth_name),'plan_sha256':sha(a.output/plan_name),'audit_plan_sha256':sha(a.output/audit_name),'approved_by':a.approved_by,'approved_at_utc':a.approved_at_utc,'session_started':False,'models_executed':False};(a.output/'manifest.json').write_bytes(canonical(manifest)+b'\n');print(json.dumps({'authorization_sha256':manifest['authorization_sha256'],'manifest_sha256':sha(a.output/'manifest.json')},indent=2))
if __name__=='__main__':main()
