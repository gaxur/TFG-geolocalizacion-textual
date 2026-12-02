#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--preparation-root',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();m=json.loads((a.preparation_root/'manifest.json').read_text());pre=json.loads(a.preflight.read_text());package=a.preparation_root/'package'
 if m.get('status')!='PREPARED_NOT_AUTHORIZED' or m.get('query_id')!='H31' or m.get('effective_budget')!={'model_loads':0,'inferences':0} or pre.get('status')!='PASS' or pre.get('compute_processes')!=[]:raise SystemExit('preparación/preflight H31 incompatible')
 d={'schema_version':'1.0','contract_version':'dq-dev650-h31-v9b-authorization-v1','authorization_id':'','status':'OPERATOR_AUTHORIZED','approved':True,'gpu_authorized':True,'approved_by':'user_explicit_DQ-DEV.6.50','approved_at_utc':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),'authorization_source':'explicit_user_instruction_DQ-DEV.6.50','preparation_manifest_sha256':sha(a.preparation_root/'manifest.json'),'profile_sha256':sha(package/'profile.json'),'request_sha256':sha(package/'request.json'),'worker_sha256':sha(ROOT/'scripts/qwen3_vl_visual_question_worker_v12.py'),'worker_support_sha256':sha(ROOT/'research/dialoguevpr_visual_worker_v12.py'),'policy_sha256':sha(ROOT/'research/dialoguevpr_visual_v9b.py'),'outcome_policy_sha256':sha(ROOT/'src/tfg_phase0/question_policy_outcome_v2.py'),'query_id':'H31','stage':'E0','maximum_calls':1,'maximum_model_loads':1,'maximum_new_tokens':512,'automatic_retries':0,'fallback_permitted':False,'batching':False,'qwen_text_calls':0,'ct2l_calls':0,'qwen3_vl_calls':1,'ground_truth_permitted':False,'h28_permitted':False,'h38_h61_permitted':False,'i01_i20_permitted':False,'human_answers_permitted':False,'e1_permitted':False,'network_permitted':False,'output_root':'/run-output/worker','one_shot':True,'reusable':False,'authorization_consumed':False}
 d['authorization_id']='dq-dev650-authorization-sha256-'+hashlib.sha256(json.dumps({k:v for k,v in d.items() if k!='authorization_id'},sort_keys=True,separators=(',',':')).encode()).hexdigest();finalize_public_json_atomic(output_path=a.output,document=d);print(json.dumps({'status':'AUTHORIZED_NOT_CONSUMED','sha256':sha(a.output)},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
