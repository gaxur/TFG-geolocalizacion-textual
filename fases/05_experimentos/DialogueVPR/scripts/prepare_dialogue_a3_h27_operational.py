#!/usr/bin/env python3
"""Copia byte-exacta pending de A3-H27 a un directorio operativo separado."""
from __future__ import annotations
import argparse,hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def main():
 p=argparse.ArgumentParser();p.add_argument('--source',type=Path,default=ROOT/'results/generated/dialogue-vpr-a3-prospective-evaluation-v1');p.add_argument('--output',type=Path,default=ROOT/'results/generated/dialogue-vpr-a3-h27-operational-v1');a=p.parse_args()
 if a.output.exists() and any(a.output.iterdir()):raise SystemExit(f'output no vacío: {a.output}')
 a.output.mkdir(parents=True,exist_ok=True);auth_name='dialogue_adaptive_a3_h27_authorization.request.json';plan_name='dialogue_adaptive_a3_h27_plan.json';source_auth=a.source/auth_name;source_plan=a.source/plan_name
 if sha(a.source/'manifest.json')!='24d8b27b03306dfc2d9411a327048864651c7e1fd817c04a2cc0c4f119eb848d':raise SystemExit('manifest A3 divergente')
 if sha(source_auth)!='a8a345b6d79e8be4b5755a6deb1882a7e22bd7fb731f46c965798371069c464a':raise SystemExit('request H27 divergente')
 shutil.copyfile(source_auth,a.output/auth_name);shutil.copyfile(source_plan,a.output/plan_name);auth=json.loads((a.output/auth_name).read_text());plan=json.loads((a.output/plan_name).read_text())
 assert auth['approved'] is False and auth['status']=='PENDING_OPERATOR_AUTHORIZATION';assert auth['experimental_query_id']=='X-DIALOGUE-ADAPTIVE-H27-V2-STUDY';assert auth['plan_sha256']==sha(a.output/plan_name);assert auth['description_sha256']==plan['description_sha256'];assert auth['reference_image_sha256']==plan['reference_image_sha256']
 resource={'schema_version':'1.0','contract_version':'dialogue-a3-h27-resource-snapshot-v1','status':'PREPARATION_ONLY_NOT_A_STABLE_SWAP_GATE','gpu_compute_processes':[],'ollama_models':[],'ram_total_bytes':130595160064,'ram_available_bytes':104012972032,'swap_total_bytes':17179865088,'swap_free_bytes':253952,'psi_memory':{'some_avg10':0.0,'some_avg60':0.0,'some_avg300':0.0,'full_avg10':0.0,'full_avg60':0.0,'full_avg300':0.0},'vmstat_absolute':{'pswpin':3778836,'pswpout':16048445,'pgmajfault':2246578,'pgsteal_direct':23478969,'pgscan_direct':25358547,'oom_kill':0},'api':'healthy','frontend':'healthy','stable_swap_v2_required_again_before_each_real_load':True,'external_gpu_process_blocking':False}
 (a.output/'resource_snapshot.json').write_bytes(canonical(resource)+b'\n')
 manifest={'schema_version':'1.0','contract_version':'dialogue-a3-h27-operational-manifest-v1','status':'PENDING_OPERATOR_AUTHORIZATION','experimental_query_id':auth['experimental_query_id'],'source_manifest_sha256':'24d8b27b03306dfc2d9411a327048864651c7e1fd817c04a2cc0c4f119eb848d','files':{auth_name:sha(a.output/auth_name),plan_name:sha(a.output/plan_name),'resource_snapshot.json':sha(a.output/'resource_snapshot.json')},'only_h27_in_scope':True,'authorization_consumed':False,'session_started':False,'models_executed':False,'approval_procedure':'Create a new approved operational copy after explicit authorization; do not edit this pending snapshot in place.'};(a.output/'manifest.json').write_bytes(canonical(manifest)+b'\n');print(json.dumps({'manifest_sha256':sha(a.output/'manifest.json'),'authorization_sha256':sha(a.output/auth_name),'status':auth['status']},indent=2))
if __name__=='__main__':main()
