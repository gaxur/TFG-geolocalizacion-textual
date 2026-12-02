#!/usr/bin/env python3
"""Audita readiness DialogueVPR/DQ-Pilot sin abrir referencias ni ejecutar modelos."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialogue_paired_evaluation_preparation import audit_readiness


def sha(path: Path) -> str:return hashlib.sha256(path.read_bytes()).hexdigest()
def main() -> int:
    p=argparse.ArgumentParser();p.add_argument('--protocol',type=Path,required=True);p.add_argument('--cohort',type=Path,required=True);p.add_argument('--h26-final',type=Path,required=True);p.add_argument('--h27-plan',type=Path,required=True);p.add_argument('--h27-qwen-request',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise ValueError('audit DQ-Pilot ya existe')
    protocol=json.loads(a.protocol.read_text());cohort=json.loads(a.cohort.read_text());h26=json.loads(a.h26_final.read_text());h27_plan=json.loads(a.h27_plan.read_text());h27_request=json.loads(a.h27_qwen_request.read_text())
    if protocol['query_ids']!=cohort['selected_query_ids']:raise ValueError('cohorte/protocolo divergentes')
    cases=[]
    for query_id in protocol['query_ids']:
        if query_id=='H26':
            rounds=h26.get('rounds',[]);cases.append({'query_id':'H26','human_answer_count':len(h26.get('answers',[])),'same_human_answers_for_A2_A3':False,'arms':{'A3':{'rankings_frozen_before_reference_access':h26.get('rankings_frozen_before_reference_access') is True,'round_count':len(rounds)}}})
        elif query_id=='H27':
            cases.append({'query_id':'H27','human_answer_count':0,'same_human_answers_for_A2_A3':False,'arms':{},'prepared_plan_id':h27_plan.get('plan_id'),'qwen_request_approved':h27_request.get('approved') is True})
    audit=audit_readiness(protocol,cases);audit['inputs']={'protocol_sha256':sha(a.protocol),'cohort_sha256':sha(a.cohort),'h26_final_sha256':sha(a.h26_final),'h27_plan_sha256':sha(a.h27_plan),'h27_qwen_request_sha256':sha(a.h27_qwen_request)};audit['implementation_status']={'atlas_dialogue_policy':'implemented','d098_freetext_application':'implemented_and_active','official_dq_pilot':'not_implemented','official_dq_pilot_checkpoint_present':False,'official_dq_pilot_training_reproduced':False};audit['h26_specific']={'answers':len(h26.get('answers',[])),'rankings':len(h26.get('rounds',[])),'ranking_after_third_answer':False,'causal_dialogue_only_comparison_available':False};audit['h27_specific']={'plan_prepared':True,'qwen_authorized':h27_request.get('approved') is True,'execution_started':False};a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(audit,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps({'status':audit['status'],'summary':audit['summary'],'audit_id':audit['audit_id'],'output_sha256':sha(a.output)},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
