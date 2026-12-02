#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();m=json.loads((a.campaign_root/'manifest.json').read_text());pre=json.loads(a.preflight.read_text());limits=m['budget']
 if m.get('contract_version')!='dq-dev655-h27-v9d-campaign-preparation-v2' or m.get('query_id')!='H27' or limits.get('maximum_total_new_tokens')!=1152 or pre.get('status')!='PASS' or pre.get('compute_processes')!=[]:raise SystemExit('campaña/preflight DQ-DEV.6.55 incompatible')
 d={'schema_version':'1.0','contract_version':'dq-dev655-h27-v9d-authorization-v1','authorization_id':'','status':'OPERATOR_AUTHORIZED','approved':True,'gpu_authorized':True,'approved_by':'user_explicit_DQ-DEV.6.55','approved_at_utc':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),'authorization_source':'explicit_user_instruction_DQ-DEV.6.55','manifest_sha256':sha(a.campaign_root/'manifest.json'),'preflight_sha256':sha(a.preflight),'worker_sha256':sha(ROOT/'scripts/qwen3_vl_v9d_campaign_worker.py'),'v9c_policy_sha256':sha(ROOT/'research/dialoguevpr_visual_v9c.py'),'v9d_policy_sha256':sha(ROOT/'research/dialoguevpr_visual_v9d.py'),'limits':limits,'query_id':'H27','ground_truth_permitted':False,'h28_permitted':False,'h38_h61_permitted':False,'i01_i20_permitted':False,'ct2l_permitted':False,'human_answers_permitted':False,'reranker_permitted':False,'network_permitted':False,'downloads_permitted':False,'output_root':'/run-output/worker','one_shot':True,'reusable':False,'authorization_consumed':False};d['authorization_id']='dq-dev655-authorization-sha256-'+hashlib.sha256(json.dumps({k:v for k,v in d.items() if k!='authorization_id'},sort_keys=True,separators=(',',':')).encode()).hexdigest();finalize_public_json_atomic(output_path=a.output,document=d);print(json.dumps({'status':'AUTHORIZED_NOT_CONSUMED','sha256':sha(a.output)},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
