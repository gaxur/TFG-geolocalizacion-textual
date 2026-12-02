#!/usr/bin/env python3
"""Prepara copia operativa pending FreeText H27 con identidad runtime completa."""
from __future__ import annotations
import argparse,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'results/generated/dialogue-vpr-freetext-v1-h27-comparison-design');p.add_argument('--output',type=Path,default=ROOT/'results/generated/dialogue-vpr-freetext-h27-authorization-preflight-v1/operational-pending');a=p.parse_args()
 if a.output.exists():raise SystemExit('output ya existe')
 if sha(a.source/'manifest.json')!='e35953e33481db8e5cd33cc51ae4e225f9e0b70acd81820f25f4fe30dcb9c891':raise SystemExit('manifest diseño divergente')
 a.output.mkdir(parents=True);plan_name='freetext_h27_plan.json';auth_name='freetext_h27_authorization.request.json';shutil.copyfile(a.source/plan_name,a.output/plan_name);auth=json.loads((a.source/auth_name).read_text());assert auth['approved'] is False and auth['status']=='PENDING_OPERATOR_AUTHORIZATION';auth.update({'executor_sha256':sha(ROOT/'backend/atlas_api/dialogue_executor.py'),'worker_sha256':sha(ROOT/'scripts/run_mvp_dialogue_worker.py'),'answer_parser_sha256':sha(ROOT/'src/tfg_phase0/interactive_dialogue_multiturn.py'),'text_transform_sha256':sha(ROOT/'src/tfg_phase0/f5_text_transform.py')});(a.output/auth_name).write_bytes(canonical(auth)+b'\n')
 manifest={'schema_version':'1.0','contract_version':'dialogue-freetext-h27-operational-pending-manifest-v1','status':'PENDING_OPERATOR_AUTHORIZATION','parent_design_manifest_sha256':'e35953e33481db8e5cd33cc51ae4e225f9e0b70acd81820f25f4fe30dcb9c891','parent_request_sha256':'7dd63497784b8a9db20e381c38538d03d6db734bff1f85dff97f28d00fd70c0b','authorization_sha256':sha(a.output/auth_name),'plan_sha256':sha(a.output/plan_name),'approved':False,'consumed':False,'session_started':False,'models_executed':False,'only_h27':True};(a.output/'manifest.json').write_bytes(canonical(manifest)+b'\n');print(json.dumps({'manifest_sha256':sha(a.output/'manifest.json'),'authorization_sha256':manifest['authorization_sha256']},indent=2))
if __name__=='__main__':main()
