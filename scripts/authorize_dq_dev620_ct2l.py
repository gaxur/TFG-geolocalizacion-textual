#!/usr/bin/env python3
"""Materializa aprobación agregada CT2L antes del preflight."""
from __future__ import annotations
import argparse,hashlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--operator',required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('authorization existente')
 manifest=json.loads((a.campaign_root/'manifest.json').read_text());request=json.loads((a.campaign_root/'authorization.request.json').read_text())
 if manifest['status']!='PREPARED_PENDING_AGGREGATE_AUTHORIZATION' or request['status']!='PENDING_OPERATOR_AUTHORIZATION' or request['approved'] is not False or request['gpu_authorized'] is not False or manifest['ordered_query_ids']!=['H28','H29','H31','H33','H36','H37'] or manifest['budget']!={'maximum_calls':6,'maximum_model_loads':6,'automatic_retries':0,'batching':False}:raise SystemExit('campaign pending incompatible')
 a.output_root.mkdir(parents=True);auth={'schema_version':'1.0','contract_version':'dq-dev620-aggregate-ct2l-authorization-v1','status':'OPERATOR_AUTHORIZED','approved':True,'gpu_authorized':True,'approved_by':a.operator,'approved_at_utc':now(),'authorization_source':'explicit_operator_instruction_dq_dev620','manifest_sha256':sha(a.campaign_root/'manifest.json'),'ranking_plan_sha256':manifest['ranking_plan_sha256'],'ordered_query_ids':manifest['ordered_query_ids'],'records':manifest['records'],'implementation':manifest['implementation'],'runtime':manifest['runtime'],'maximum_calls':6,'maximum_model_loads':6,'automatic_retries':0,'batching':False,'visual_inference_permitted':False,'qwen_text_permitted':False,'ground_truth_permitted':False,'references_permitted':False,'h38_h61_permitted':False,'e1_permitted':False,'dq_pilot_permitted':False,'reusable':False};finalize_public_json_atomic(output_path=a.output_root/'authorization.approved.json',document=auth);print(json.dumps({'status':'AUTHORIZED_PENDING_PREFLIGHT','authorization_sha256':sha(a.output_root/'authorization.approved.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
