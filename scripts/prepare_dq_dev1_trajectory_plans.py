#!/usr/bin/env python3
"""Prepara planes DQ-DEV.1 y derivación H26 sin ejecutar modelos ni abrir GT."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(canonical(value)).hexdigest()
def write(path,value):path.write_bytes(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2).encode()+b'\n')
def main():
    p=argparse.ArgumentParser();p.add_argument('--policy',type=Path,required=True);p.add_argument('--cohort',type=Path,required=True);p.add_argument('--h26-final',type=Path,required=True);p.add_argument('--historical-a0',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
    if a.output_root.exists():raise ValueError('output DQ-DEV.1 ya existe')
    policy=json.loads(a.policy.read_text());cohort=json.loads(a.cohort.read_text());h26=json.loads(a.h26_final.read_text());a0=json.loads(a.historical_a0.read_text());ids=policy['cohort_query_ids']
    if [x['query_id'] for x in cohort['queries']]!=ids or h26['query_id']!='H26' or h26['rankings_frozen_before_reference_access'] is not True:raise ValueError('inputs DQ-DEV.1 incompatibles')
    a.output_root.mkdir(parents=True);rounds=[]
    for row in h26['rounds']:
        rounds.append({'round':row['round'],'spanish_text':row['spanish_source']['spanish_text'],'spanish_text_sha256':row['spanish_source']['spanish_text_sha256'],'english_text':row['compiled_query']['text'],'english_text_sha256':row['compiled_query']['text_sha256'],'A3_ranking_sha256':row['ranking_sha256'],'A3_historical':True,'A2_ranking_status':'pending_new_ct2l_execution' if row['round'] else 'same_text_as_A0_pending_exhaustive_A0'})
    terminal=h26['terminal_spanish_round'];rounds.append({'round':3,'spanish_text':terminal['spanish_text'],'spanish_text_sha256':terminal['spanish_text_sha256'],'english_text':None,'english_text_sha256':None,'A3_ranking_sha256':None,'A3_historical':False,'A3_status':'optional_new_qwen_and_ct2l_not_primary_endpoint','A2_ranking_status':'optional_new_ct2l_not_primary_endpoint'})
    hist=a0['queries']['H26']['baseline_results'];h26_plan={'schema_version':'1.0','contract_version':'dq-dev1-h26-reconstruction-plan-v1','plan_id':'','status':'prepared_not_authorized','query_id':'H26','historical_inputs':{'final_state_sha256':sha(a.h26_final),'historical_a0_file_sha256':sha(a.historical_a0),'historical_a0_depth':len(hist),'historical_a0_sufficient_for_protocol':False},'answers_reused_without_reasking':True,'rounds':rounds,'primary_endpoint_round':2,'tasks':[{'task_id':'H26-A0-R0','kind':'ct2l','status':'pending_authorization','historical':False},{'task_id':'H26-A2-R1','kind':'ct2l','status':'pending_authorization','historical':False},{'task_id':'H26-A2-R2','kind':'ct2l','status':'pending_authorization','historical':False}], 'optional_extension_tasks':[{'task_id':'H26-A2-R3','kind':'ct2l'},{'task_id':'H26-A3-E3-Qwen','kind':'qwen'},{'task_id':'H26-A3-E3-CT2L','kind':'ct2l'}], 'guards':policy['guards']};h26_plan['plan_id']='dq-dev1-h26-plan-sha256-'+digest({k:v for k,v in h26_plan.items() if k!='plan_id'});write(a.output_root/'H26-plan.json',h26_plan)
    plans=[]
    for query in cohort['queries'][1:]:
        qid=query['query_id'];tasks=[{'stage':'A0-R0','kind':'ct2l','requires_human_answer':False},{'stage':'A3-E0','kind':'qwen_then_ct2l','requires_human_answer':False}]
        for turn in (1,2,3):
            tasks.append({'stage':f'answer-{turn}','kind':'human','requires_human_answer':True});
            if turn<3:tasks.extend([{'stage':f'A2-R{turn}','kind':'ct2l','requires_human_answer':False},{'stage':f'A3-E{turn}','kind':'qwen_then_ct2l','requires_human_answer':False}])
        plan={'query_id':qid,'description_es':query['description_es'],'description_sha256':query['description_sha256'],'status':'prepared_not_authorized','tasks':tasks,'automatic_next_query':False,'automatic_retries':0,'references_opened':False,'h38_h61_opened':False};plan['plan_id']='dq-dev1-query-plan-sha256-'+digest(plan);plans.append(plan)
    write(a.output_root/'pending-query-plans.json',{'schema_version':'1.0','contract_version':'dq-dev1-pending-query-plans-v1','status':'prepared_not_authorized','plans':plans,'summary':{'queries':7,'qwen_calls_A3_including_E0':21,'ct2l_A3_calls_including_E0':21,'ct2l_A2_additional_calls_R1_R2':14,'ct2l_A0_calls_reused_as_A2_R0':7,'total_ct2l_calls':42,'human_answers':21},'note':'round 3 has no post-answer ranking in primary endpoint'})
    requests=[]
    for plan in [h26_plan,*plans]:
        requests.append({'query_id':plan['query_id'],'status':'PENDING_OPERATOR_AUTHORIZATION','approved':False,'plan_id':plan['plan_id'],'maximum_qwen_calls':0 if plan['query_id']=='H26' else 3,'maximum_ct2l_calls':3 if plan['query_id']=='H26' else 6,'maximum_human_answers':0 if plan['query_id']=='H26' else 3,'automatic_retries':0,'ground_truth_permitted':False,'references_permitted':False,'h38_h61_permitted':False,'vlm_permitted':False,'s2a_permitted':False,'sequential_only':True})
    write(a.output_root/'authorization-requests.json',{'schema_version':'1.0','contract_version':'dq-dev1-authorization-requests-v1','status':'pending','approved_count':0,'requests':requests});manifest={'schema_version':'1.0','contract_version':'dq-dev1-preparation-manifest-v1','inputs':{'policy_sha256':sha(a.policy),'cohort_sha256':sha(a.cohort),'h26_final_sha256':sha(a.h26_final),'historical_a0_sha256':sha(a.historical_a0)},'artifacts':{name:sha(a.output_root/name) for name in ('H26-plan.json','pending-query-plans.json','authorization-requests.json')},'models_executed':False,'references_opened':False};write(a.output_root/'manifest.json',manifest);print(json.dumps({'h26_plan_id':h26_plan['plan_id'],'pending_queries':7,'manifest_sha256':sha(a.output_root/'manifest.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
