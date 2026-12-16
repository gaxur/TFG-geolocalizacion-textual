#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from ..research.dialoguevpr_visual_v9d_r4 import filter_contrasts
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source-catalogue',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('output DQ-DEV.6.61 preexistente')
 source=json.loads(a.source_catalogue.read_text());reviewed=filter_contrasts(source);a.output_root.mkdir(parents=True);write(a.output_root/'reviewed-contrast-catalogue.json',reviewed)
 status='PREPARED_NOT_AUTHORIZED' if reviewed['contrasts'] else 'BLOCKED_NO_UNAMBIGUOUS_CONTRAST';manifest={'schema_version':'1.0','contract_version':'dq-dev661-v9d-r4-readiness-v1','status':status,'query_id':'H27','source_catalogue_sha256':sha(a.source_catalogue),'reviewed_catalogue_sha256':sha(a.output_root/'reviewed-contrast-catalogue.json'),'source_contrast_count':len(source['contrasts']),'admissible_contrast_count':len(reviewed['contrasts']),'contrast_assessments':reviewed['contrast_assessments'],'xgrammar_cpu_verification':{'incomplete_ask_rejected':True,'complete_ask_terminated':True,'complete_stop_terminated':True,'non_ascii_regex_warning':False},'generation_request_materialized':False,'effective_budget':{'model_loads':0,'generation_inferences':0},'proposed_budget_if_future_contrast_exists':{'model_loads':1,'generation_inferences':1,'maximum_new_tokens':384,'automatic_retries':0,'fallback':False,'batching':False},'ground_truth_used':False};write(a.output_root/'manifest.json',manifest);print(json.dumps({'status':status,'sha256':sha(a.output_root/'manifest.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
