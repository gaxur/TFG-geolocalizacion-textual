#!/usr/bin/env python3
"""Autoriza campaña V7 congelada de seis llamadas one-shot."""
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
 m=json.loads((a.campaign_root/'manifest.json').read_text());r=json.loads((a.campaign_root/'authorization.request.json').read_text())
 if m['status']!='PREPARED_PENDING_OPERATOR_AUTHORIZATION' or r['status']!='PENDING_OPERATOR_AUTHORIZATION' or r['approved'] is not False or r['gpu_authorized'] is not False or m['ordered_query_ids']!=['H28','H29','H31','H33','H36','H37'] or m['budget']!={'maximum_calls':6,'maximum_model_loads':6,'automatic_retries':0,'fallback':False,'batching':False,'maximum_new_tokens':512}:raise SystemExit('campaign pending incompatible')
 if m['rankings_manifest_sha256']!='94324000e452e0a7c60bf8edae6097fb2e7eea2eccbb53c9c6b80c4e45acfdb9' or m['cohort_sha256']!='57fecb72a9074c5ec5454cbb7d032f0011daff09f27b20358d441e22599c84bc' or m['visual_protocol_sha256']!='d841651d7bfe236b37b73b29f9e3214549b29ab835ddb77e570102f9eeeacdf9':raise SystemExit('cohorte/protocolo divergente')
 a.output_root.mkdir(parents=True);auth={'schema_version':'1.0','contract_version':'dq-dev621-v7-campaign-authorization-v1','status':'OPERATOR_AUTHORIZED','approved':True,'gpu_authorized':True,'approved_by':a.operator,'approved_at_utc':now(),'authorization_source':'explicit_operator_instruction_dq_dev621','manifest_sha256':sha(a.campaign_root/'manifest.json'),'rankings_manifest_sha256':m['rankings_manifest_sha256'],'cohort_sha256':m['cohort_sha256'],'visual_protocol_sha256':m['visual_protocol_sha256'],'ordered_query_ids':m['ordered_query_ids'],'records':m['records'],'policy_sha256':m['policy_sha256'],'worker_sha256':m['worker_sha256'],'worker_support_sha256':m['worker_support_sha256'],'execution_supervisor_sha256':sha(ROOT/'scripts/run_dq_dev621_visual_campaign.py'),'model':m['model'],'maximum_calls':6,'maximum_model_loads':6,'maximum_new_tokens':512,'automatic_retries':0,'fallback_permitted':False,'batching':False,'ground_truth_permitted':False,'h38_h61_permitted':False,'ct2l_permitted':False,'qwen_text_permitted':False,'dq_pilot_permitted':False,'e1_permitted':False,'reusable':False};finalize_public_json_atomic(output_path=a.output_root/'authorization.approved.json',document=auth);print(json.dumps({'status':'AUTHORIZED_PENDING_PREFLIGHT','authorization_sha256':sha(a.output_root/'authorization.approved.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
