#!/usr/bin/env python3
"""Evalúa predicciones ciegas D113.2 después de su commit, abriendo D111 humana."""
from __future__ import annotations
import argparse,hashlib,json,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes,finalize_json_atomic
from src.tfg_phase0.visual_statistics import wilson_interval
def load(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(canonical_bytes(value)).hexdigest()
def rate(n,d):return {'numerator':n,'denominator':d,'value':n/d if d else None}
def main():
 p=argparse.ArgumentParser();p.add_argument('--fixture-root',type=Path,required=True);p.add_argument('--predictions-root',type=Path,required=True);p.add_argument('--package-root',type=Path,required=True);p.add_argument('--phase1',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 fixture=load(a.fixture_root/'fixture.json');pred=load(a.predictions_root/'predictions.json');commit=load(a.predictions_root/'commit.json');package=load(a.package_root/'package.json');phase1=load(a.phase1)
 if commit['status']!='committed' or commit['predictions_sha256']!=sha(a.predictions_root/'predictions.json') or pred['fixture_id']!=fixture['fixture_id'] or pred['summary']['valid']+pred['summary']['errors']!=50:raise ValueError('predicciones D113.2 no congeladas')
 by_sha={}
 for candidate in package['candidates']:
  for view in candidate['views']:by_sha[view['sha256']]=(candidate['candidate_ref'],view['view_ref'],view['image_id'])
 human={(row['candidate_ref'],view['view_ref']):view['technical_quality'] for row in phase1['records'] for view in row['views']}
 rows=[]
 for record in pred['records']:
  key=by_sha.get(record['image_sha256'])
  if key is None:raise ValueError('predicción fuera de D111')
  label=human[(key[0],key[1])];reference='positive' if label=='acceptable' else 'negative' if label in {'limited','reject'} else 'unresolved'
  if record['status']=='error':decision='ERROR';reason=record['error']['error_type']
  else:
   raw=record['decision']['decision'];decision={'ACCEPT':'PASS','REJECT':'FAIL','REVIEW':'ABSTAIN'}[raw];reason=','.join(record['decision']['reason_codes']) or None
  rows.append({'view_ref':record['view_ref'],'candidate_ref':key[0],'image_id':key[2],'image_sha256':record['image_sha256'],'reference_label':label,'reference':reference,'decision':decision,'reason':reason,'latency_ms':record['latency_ms']})
 tp=sum(r['decision']=='PASS' and r['reference']=='positive' for r in rows);fp=sum(r['decision']=='PASS' and r['reference']=='negative' for r in rows);tn=sum(r['decision']=='FAIL' and r['reference']=='negative' for r in rows);fn=sum(r['decision']=='FAIL' and r['reference']=='positive' for r in rows);abstain=sum(r['decision']=='ABSTAIN' for r in rows);error=sum(r['decision']=='ERROR' for r in rows);decided=tp+fp+tn+fn;low,high=wilson_interval(fp,50);lat=sorted(r['latency_ms'] for r in rows)
 false_passes=[r for r in rows if r['decision']=='PASS' and r['reference']=='negative'];false_fails=[r for r in rows if r['decision']=='FAIL' and r['reference']=='positive']
 metrics={'total':50,'tp':tp,'fp':fp,'tn':tn,'fn':fn,'abstain':abstain,'error':error,'decision_coverage':rate(decided,50),'abstention_rate':rate(abstain,50),'error_rate':rate(error,50),'false_pass_count':fp,'unsafe_pass_rate':{**rate(fp,50),'wilson_95':[low,high]},'pass_precision':rate(tp,tp+fp),'conditional_fpr':rate(fp,fp+tn),'false_fail_rate':rate(fn,tp+fn),'selective_accuracy':rate(tp+tn,decided)}
 report={'schema_version':'1.0','contract_version':'d1132-qwen-quality-evaluation-v1','report_id':'','status':'completed_development_single_reviewer','inputs':{'fixture_sha256':sha(a.fixture_root/'fixture.json'),'predictions_sha256':sha(a.predictions_root/'predictions.json'),'commit_sha256':sha(a.predictions_root/'commit.json'),'package_sha256':sha(a.package_root/'package.json'),'phase1_sha256':sha(a.phase1)},'model':pred['model'],'prompt_sha256':pred['prompt_sha256'],'schema_sha256':pred['schema_sha256'],'protocol':{'predictions_frozen_before_human_reference_opened':True,'ground_truth_used':False,'rankings_used':False,'scores_used':False,'threshold_tuning_used':False,'single_reviewer':True,'reused_development':True,'feed_to_d112':False},'metrics':metrics,'false_passes':false_passes,'false_fails':false_fails,'rows':rows,'resources':{**pred['resources'],'latency_ms':{'mean':statistics.fmean(lat),'median':statistics.median(lat),'p90':lat[min(49,44)],'p95':lat[min(49,47)],'max':max(lat)}},'comparison_cpu':{'cpu_warning_screen_false_passes':6,'cpu_warning_screen_unsafe_pass_rate':.12},'limitations':['single_reviewer','six_negative_quality_views','reused_development_fixture','no_independent_generalization','quality_only_not_relevance_or_representativeness','not_fed_to_selector']};report['report_id']='d1132-evaluation-sha256-'+digest({k:v for k,v in report.items() if k!='report_id'});finalize_json_atomic(output_path=a.output,document=report);print(json.dumps({'report_id':report['report_id'],'metrics':metrics,'false_passes':len(false_passes),'false_fails':len(false_fails),'resources':report['resources']},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
