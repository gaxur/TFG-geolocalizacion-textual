#!/usr/bin/env python3
"""Agrega campaña V7 y prepara paquetes ciegos sin revisión perceptual."""
from __future__ import annotations
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_visual_answerability_v7 import validate_answerability_v7
from research.dialoguevpr_visual_contract_v6 import geographic_utility_signal
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--authorization-root',type=Path,required=True);p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('finalization output existente')
 manifest=json.loads((a.campaign_root/'manifest.json').read_text());run=json.loads((a.campaign_root/'campaign-run.json').read_text());a.output_root.mkdir(parents=True);packages=a.output_root/'blind-review';packages.mkdir();records=[];run_by={x['query_id']:x for x in run['records']}
 for row in manifest['records']:
  query_id=row['query_id'];root=Path(row['output_root']);worker=root/'worker';status=run_by.get(query_id,{}).get('status','NOT_EXECUTED');record={'query_id':query_id,'run_status':status,'latency_ms':run_by.get(query_id,{}).get('duration_ms'),'tokens':None,'gpu_memory_mib':None,'decision':None,'automatic_validation':None,'blind_package_sha256':None}
  supervisor=json.loads((root/'supervisor.json').read_text()) if (root/'supervisor.json').is_file() else {};record['gpu_memory_mib']=supervisor.get('gpu_monitor',{}).get('maximum_reported_memory_mib')
  if (worker/'telemetry.json').is_file():record['tokens']=json.loads((worker/'telemetry.json').read_text())['generation']['generated_tokens_observed']
  if (worker/'raw-output.json').is_file():
   raw=json.loads((worker/'raw-output.json').read_text());payload=json.loads(raw['raw_output']);aliases=json.loads((a.campaign_root/query_id/'aliases.json').read_text());valid=True;reasons=[]
   try:signal=validate_answerability_v7(payload,aliases,[])
   except Exception as error:valid=False;reasons=list(getattr(error,'reasons',(str(error),)));signal=geographic_utility_signal(payload.get('question','')) if payload.get('action')=='ASK' else None
   record['decision']=payload['action'];record['automatic_validation']={'accepted':valid,'reasons':reasons,'geographic_utility_signal':signal}
   if payload['action']=='ASK' and valid and (worker/'response.json').is_file():
    response=json.loads((worker/'response.json').read_text());cache=json.loads((a.campaign_root/query_id/'cache-manifest.json').read_text());package_root=packages/query_id;media=package_root/'media';media.mkdir(parents=True);views=[]
    for index,evidence in enumerate(response['decision']['selected_evidence'],1):
     asset=cache['assets'][evidence['image_ref']];source=a.cache_root/asset['logical_path'];target=media/f'V{index}.jpg';os.symlink(source,target);views.append({'view_ref':f'V{index}','image_sha256':asset['sha256'],'osm_feature_categories':sorted({aliases['osm_descriptions'][ref]['feature'] for ref in evidence['osm_refs']}),'proxy_evidence':True,'visibility_not_claimed':True})
    package={'schema_version':'1.0','contract_version':'dq-dev621-v7-blind-review-package-v1','status':'PERCEPTUAL_REVIEW_PENDING','query_ref':query_id,'question':response['decision']['question'],'question_sha256':response['decision']['question_sha256'],'views':views,'blindness':{'ground_truth_visible':False,'coordinates_visible':False,'candidate_ids_visible':False,'ranks_visible':False,'scores_visible':False,'historical_results_visible':False},'review_required':['photographic_grounding','observability','presupposition_safety','discriminative_capacity','temporal_stability'],'answer_question':False,'advance_e1':False,'response_sha256':sha(worker/'response.json')};write(package_root/'package.json',package);record['blind_package_sha256']=sha(package_root/'package.json')
  records.append(record)
 counts={key:0 for key in ('ask','stop','abstain','technical_failure','not_executed','ask_accepted_automatic','ask_rejected_automatic','perceptual_review_pending','temporary_only')}
 for row in records:
  decision=(row['decision'] or '').casefold()
  if decision=='ask':counts['ask']+=1;counts['ask_accepted_automatic' if row['automatic_validation']['accepted'] else 'ask_rejected_automatic']+=1
  elif decision=='stop':counts['stop']+=1
  elif decision=='abstain':counts['abstain']+=1
  elif row['run_status']=='NOT_EXECUTED':counts['not_executed']+=1
  else:counts['technical_failure']+=1
  if row['blind_package_sha256']:counts['perceptual_review_pending']+=1
  if row['automatic_validation'] and row['automatic_validation'].get('geographic_utility_signal',{}).get('temporary_feature_is_sole_basis'):counts['temporary_only']+=1
 metrics={'schema_version':'1.0','contract_version':'dq-dev621-v7-campaign-metrics-v2','denominator':6,'counts':counts,'rates':{key:value/6 for key,value in counts.items()},'perceptually_verified':0,'contestable_confirmed':0,'potentially_discriminative_confirmed':0,'recall_claimed':False,'campaign_stop_policy':'stop_on_first_technical_failure_no_retry','records':records};write(a.output_root/'metrics.json',metrics);decision='VISUAL_V7_READY_FOR_INDEPENDENT_PERCEPTUAL_REVIEW' if counts['technical_failure']==0 and counts['not_executed']==0 and counts['perceptual_review_pending']>0 else 'VISUAL_V7_EVALUATION_FAILED' if counts['technical_failure'] or counts['not_executed'] else 'VISUAL_V7_PARTIALLY_VALIDATED';summary={'schema_version':'1.0','contract_version':'dq-dev621-v7-finalization-manifest-v2','decision':decision,'campaign_manifest_sha256':sha(a.campaign_root/'manifest.json'),'campaign_authorization_sha256':sha(a.authorization_root/'authorization.approved.json'),'campaign_run_sha256':sha(a.campaign_root/'campaign-run.json'),'metrics_sha256':sha(a.output_root/'metrics.json'),'denominator':6,'counts':counts,'gpu_inferences':sum(1 for x in records if x['run_status'] in {'SUCCEEDED','REJECTED'}),'human_answers':0,'e1_executed':False};write(a.output_root/'manifest.json',summary);print(json.dumps(summary,sort_keys=True));return 0 if decision!='VISUAL_V7_EVALUATION_FAILED' else 2
if __name__=='__main__':raise SystemExit(main())
