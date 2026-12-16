#!/usr/bin/env python3
"""Prepara autorizaciones oficiales HXX pendientes ligadas al runtime actual."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
TARGETS=('H28','H29','H31','H33','H36','H37')
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def main()->int:
 p=argparse.ArgumentParser();p.add_argument('--cohort',type=Path,required=True);p.add_argument('--output-dir',type=Path,default=ROOT/'config');a=p.parse_args();cohort=json.loads(a.cohort.read_text());queries={q['query_id']:q for q in cohort['queries']}
 identity={'executor_sha256':sha(ROOT/'backend/atlas_api/dialogue_executor.py'),'worker_sha256':sha(ROOT/'scripts/run_mvp_dialogue_worker.py'),'answer_parser_sha256':sha(ROOT/'src/tfg_phase0/interactive_dialogue_multiturn.py'),'text_transform_sha256':sha(ROOT/'src/tfg_phase0/f5_text_transform.py')}
 a.output_dir.mkdir(parents=True,exist_ok=True)
 for query_id in TARGETS:
  query=queries[query_id];document={'schema_version':'1.0','contract_version':'atlas-dialogue-session-authorization-v1','authorization_id':f'atlas-dialogue-{query_id.casefold()}-session-v1','status':'PENDING_OPERATOR_AUTHORIZATION','approved':False,'approved_by':None,'approved_at_utc':None,'query_id':query_id,'maximum_questions':3,'maximum_qwen_loads':3,'maximum_qwen_calls':3,'maximum_ct2l_loads':3,'maximum_ct2l_calls':3,'automatic_retries':0,'memory_policy':'stable-swap-v2','network_permitted':False,'ground_truth_permitted':False,'references_permitted':False,'vlm_permitted':False,'h38_h61_permitted':False,'stop_after_max_questions':True,'cohort_id':cohort['cohort_id'],'description_sha256':query['description_sha256'],'cohort_sha256':sha(a.cohort),'reference_image_sha256':query['reference_image']['sha256'],**identity,'session_root':'/dialogue-sessions','reusable_for_other_session':False}
  path=a.output_dir/f'dialogue_{query_id.casefold()}_session_authorization.request.json'
  if path.exists():raise FileExistsError(path)
  path.write_text(json.dumps(document,ensure_ascii=False,indent=2)+'\n')
  print(f'{query_id} {sha(path)} {path}')
 return 0
if __name__=='__main__':raise SystemExit(main())
