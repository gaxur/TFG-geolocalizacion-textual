#!/usr/bin/env python3
"""Reemite la copia aprobada H27-v3 con la identidad runtime base correcta."""
from __future__ import annotations
import argparse,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--source-approved',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():raise SystemExit('output ya existe')
 source=a.source_approved;auth_name='dialogue_adaptive_v3_functional_h27_authorization.request.json';plan_name='dialogue_v3_functional_h27_plan.json';audit_name='POST_SESSION_AUDIT_PLAN.json';auth=json.loads((source/auth_name).read_text());assert auth['approved'] is True and auth['authorization_id']=='atlas-dialogue-v3-functional-h27-01';a.output.mkdir(parents=True);shutil.copyfile(source/plan_name,a.output/plan_name);shutil.copyfile(source/audit_name,a.output/audit_name);auth['answer_parser_sha256']=sha(ROOT/'src/tfg_phase0/interactive_dialogue_multiturn.py');(a.output/auth_name).write_bytes(canonical(auth)+b'\n')
 manifest={'schema_version':'1.0','contract_version':'dialogue-v3-functional-h27-approved-rebind-manifest-v1','status':'OPERATOR_AUTHORIZED_NOT_CONSUMED','authorization_id':auth['authorization_id'],'rejected_parent_manifest_sha256':sha(source/'manifest.json'),'rebind_reason':'answer_parser_sha256 corrected to SequentialDialogueExecutor identity (interactive_dialogue_multiturn.py)','authorization_sha256':sha(a.output/auth_name),'plan_sha256':sha(a.output/plan_name),'audit_plan_sha256':sha(a.output/audit_name),'approved_by':auth['approved_by'],'approved_at_utc':auth['approved_at_utc'],'session_started':False,'models_executed':False};(a.output/'manifest.json').write_bytes(canonical(manifest)+b'\n');print(json.dumps({'authorization_sha256':manifest['authorization_sha256'],'manifest_sha256':sha(a.output/'manifest.json')},indent=2))
if __name__=='__main__':main()
