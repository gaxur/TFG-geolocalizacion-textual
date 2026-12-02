#!/usr/bin/env python3
"""Crea, solo por orden explícita, una copia operativa aprobada de A3-H27."""
from __future__ import annotations
import argparse,hashlib,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'results/generated/dialogue-vpr-a3-h27-operational-v1');p.add_argument('--output',type=Path,required=True);p.add_argument('--approved-by',required=True);p.add_argument('--approved-at-utc',required=True);p.add_argument('--confirm-authorization-id',required=True);a=p.parse_args()
 if a.confirm_authorization_id!='atlas-dialogue-a3-h27-v2-study-session-v1':raise SystemExit('authorization_id no confirmado')
 if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',a.approved_at_utc):raise SystemExit('approved_at_utc inválido')
 if a.output.exists():raise SystemExit('output ya existe')
 if sha(a.source/'manifest.json')!='d5f0b99a2fbf9b46b84819b14eb24efdcf68a23f7280414e439cc39e44ed6f73':raise SystemExit('snapshot pending divergente')
 a.output.mkdir(parents=True);auth_name='dialogue_adaptive_a3_h27_authorization.request.json';plan_name='dialogue_adaptive_a3_h27_plan.json';shutil.copyfile(a.source/plan_name,a.output/plan_name);auth=json.loads((a.source/auth_name).read_text());auth.update({'status':'OPERATOR_AUTHORIZED','approved':True,'approved_by':a.approved_by,'approved_at_utc':a.approved_at_utc});(a.output/auth_name).write_bytes(canonical(auth)+b'\n')
 manifest={'schema_version':'1.0','contract_version':'dialogue-a3-h27-approved-operational-manifest-v1','status':'OPERATOR_AUTHORIZED_NOT_CONSUMED','authorization_id':auth['authorization_id'],'pending_parent_manifest_sha256':'d5f0b99a2fbf9b46b84819b14eb24efdcf68a23f7280414e439cc39e44ed6f73','authorization_sha256':sha(a.output/auth_name),'plan_sha256':sha(a.output/plan_name),'approved_by':a.approved_by,'approved_at_utc':a.approved_at_utc,'session_started':False,'models_executed':False};(a.output/'manifest.json').write_bytes(canonical(manifest)+b'\n');print(json.dumps({'authorization_sha256':manifest['authorization_sha256'],'manifest_sha256':sha(a.output/'manifest.json')},indent=2))
if __name__=='__main__':main()
