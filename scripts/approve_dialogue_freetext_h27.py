#!/usr/bin/env python3
"""Crea una copia aprobada FreeText H27 tras autorización expresa."""
from __future__ import annotations
import argparse,hashlib,json,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'results/generated/dialogue-vpr-freetext-h27-authorization-preflight-v1/operational-pending');p.add_argument('--output',type=Path,required=True);p.add_argument('--approved-by',required=True);p.add_argument('--approved-at-utc',required=True);p.add_argument('--confirm-authorization-id',required=True);a=p.parse_args()
 if a.confirm_authorization_id!='atlas-dialogue-freetext-h27-01':raise SystemExit('authorization_id no confirmado')
 if not re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z',a.approved_at_utc):raise SystemExit('UTC inválido')
 if a.output.exists():raise SystemExit('output ya existe')
 if sha(a.source/'manifest.json')!='af44cad88980f5982818a31b2ff641c03fcf0356685af7a4c48bc5a282d611a9':raise SystemExit('snapshot pending divergente')
 auth_name='freetext_h27_authorization.request.json';plan_name='freetext_h27_plan.json';auth=json.loads((a.source/auth_name).read_text());assert auth['approved'] is False and auth['status']=='PENDING_OPERATOR_AUTHORIZATION';a.output.mkdir(parents=True);shutil.copyfile(a.source/plan_name,a.output/plan_name);auth.update({'approved':True,'status':'OPERATOR_AUTHORIZED','approved_by':a.approved_by,'approved_at_utc':a.approved_at_utc});(a.output/auth_name).write_bytes(canonical(auth)+b'\n')
 manifest={'schema_version':'1.0','contract_version':'dialogue-freetext-h27-approved-manifest-v1','status':'OPERATOR_AUTHORIZED_NOT_CONSUMED','authorization_id':auth['authorization_id'],'pending_parent_manifest_sha256':'af44cad88980f5982818a31b2ff641c03fcf0356685af7a4c48bc5a282d611a9','authorization_sha256':sha(a.output/auth_name),'plan_sha256':sha(a.output/plan_name),'approved_by':a.approved_by,'approved_at_utc':a.approved_at_utc,'session_started':False,'models_executed':False};(a.output/'manifest.json').write_bytes(canonical(manifest)+b'\n');print(json.dumps({'authorization_sha256':manifest['authorization_sha256'],'manifest_sha256':sha(a.output/'manifest.json')},indent=2))
if __name__=='__main__':main()
