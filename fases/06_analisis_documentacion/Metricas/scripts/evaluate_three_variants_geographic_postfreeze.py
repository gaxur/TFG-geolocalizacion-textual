#!/usr/bin/env python3
"""Evaluación post-freeze; validate-only no acepta ni abre rutas GT."""
from __future__ import annotations
from importlib import import_module
import argparse,hashlib,json
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
from src.tfg_phase0.config import load_region_config
from src.tfg_phase0.f4_validation import load_verified_f1_50m

three_variants_geographic_evaluation = import_module("fases.05_experimentos.Evaluacion_factorial.three_variants_geographic_evaluation")
ALLOWED_QUERY_IDS = three_variants_geographic_evaluation.ALLOWED_QUERY_IDS
evaluate_ranking = three_variants_geographic_evaluation.evaluate_ranking
jaccard_at_k = three_variants_geographic_evaluation.jaccard_at_k
load_authorized_development_references = three_variants_geographic_evaluation.load_authorized_development_references
numeric_summary = three_variants_geographic_evaluation.numeric_summary
paired_binary = three_variants_geographic_evaluation.paired_binary
paired_numeric = three_variants_geographic_evaluation.paired_numeric
stage_pairs = three_variants_geographic_evaluation.stage_pairs
EXECUTION=ROOT/'results/generated/dialogue-vpr-three-variants-three-lengths-execution-v2';EXPECTED_EXECUTION='17d92b63f76bb361a64317c58f57382e9563583a9f1b31575b0ee06129f62e63';EXPECTED_SCHEDULE='65df6d46901a4929dc7c26abd8bdf5aefa50844205b89cd2fc05f6d4e3cafa72'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text())
def frozen_inputs(schedule_path):
 if sha(EXECUTION/'manifest.json')!=EXPECTED_EXECUTION or sha(schedule_path)!=EXPECTED_SCHEDULE:raise ValueError('freeze o schedule divergente')
 manifest=load(EXECUTION/'manifest.json')
 if not manifest['complete_for_geographic_evaluation'] or manifest['controls']['ground_truth_consulted'] is not False or manifest['counts']['rankings']!=138:raise ValueError('bundle no elegible')
 if not all(sha(EXECUTION/path)==digest for path,digest in manifest['artifacts'].items()):raise ValueError('artefacto execution-v2 divergente')
 schedule=load(schedule_path);tasks={x['task_id']:x for x in schedule['tasks']};rankings={};semantic={};latency={}
 for kind in ('qwen','ct2l'):
  for path in (EXECUTION/'ledger'/kind).glob('*/COMPLETED.json'):
   value=load(path);task=value['task_id']
   if kind=='qwen':semantic[task]=value['record']['semantic_label'];raw=load(path.parent/'raw.json');latency.setdefault(task,{})['qwen_ms']=raw['metadata'].get('duration_ms') if not value['record'].get('cache_reused') else None;latency[task]['qwen_cache']=value['record'].get('cache_reused') is True
   else:rankings[task]=value['record']['ranking'];latency.setdefault(task,{})['ct2l_ms']=value['record']['ranking']['retrieval_elapsed_ms']
 if set(tasks)!=set(rankings) or set(tasks)!=set(semantic):raise ValueError('proyección de resultados incompleta')
 return schedule,tasks,rankings,semantic,latency
def aggregate(rows):
 groups=defaultdict(list)
 for row in rows:groups[(row['arm'],row['length'],row['stage'])].append(row)
 output=[]
 for key,items in sorted(groups.items()):
  exact=[x for x in items if x['metrics']['exact_identity_defined']];entry={'arm':key[0],'length':key[1],'stage':key[2],'rows':len(items),'exact_identity_defined':len(exact),'recall_at_k':{},'mrr':sum(x['metrics']['reciprocal_rank'] for x in exact)/len(exact) if exact else None,'geometry_top1_m':numeric_summary([x['metrics']['geometry_distance_m']['top1'] for x in items]),'geometry_minimum_top10_m':numeric_summary([x['metrics']['geometry_distance_m']['minimum_top10'] for x in items]),'center_top1_m_diagnostic':numeric_summary([x['metrics']['center_distance_m_diagnostic']['top1'] for x in items]),'geo_recall_at_k':{},'latency':{'qwen_ms':numeric_summary([x['latency']['qwen_ms'] for x in items if x['latency'].get('qwen_ms') is not None]),'ct2l_ms':numeric_summary([x['latency']['ct2l_ms'] for x in items])}}
  for k in ('1','5','10'):entry['recall_at_k'][k]={'hits':sum(x['metrics']['recall_at_k'][k] is True for x in exact),'total':len(exact),'value':sum(x['metrics']['recall_at_k'][k] is True for x in exact)/len(exact) if exact else None};entry['geo_recall_at_k'][k]={}
  for k in ('1','5','10'):
   for threshold in ('25','50','100'):entry['geo_recall_at_k'][k][threshold]={'hits':sum(x['metrics']['geo_recall_at_k'][k][threshold] for x in items),'total':len(items),'value':sum(x['metrics']['geo_recall_at_k'][k][threshold] for x in items)/len(items)}
  output.append(entry)
 return output
def comparisons(rows,tasks,rankings):
 by={x['task_id']:x for x in rows};pairs=[]
 for query in ALLOWED_QUERY_IDS[1:]:
  for length in ('short','medium','long'):
   stages=sorted({x['stage'] for x in rows if x['query_id']==query and x['length']==length and x['arm']=='freetext_v1'})
   for stage in stages:
    left=f'{query}:{length}:freetext_v1:{stage}';right=f'{query}:{length}:freetext_v2:{stage}'
    if left in by and right in by:pairs.append(pair_row('v1_vs_v2_same_transcript',by[left],by[right],rankings))
 evolution=[pair_row('consecutive_stage',by[left],by[right],rankings) for left,right in stage_pairs(list(tasks.values()))]
 terminal=[]
 for query in ALLOWED_QUERY_IDS[1:]:
  for length in ('short','medium','long'):
   baseline=by[f'{query}:{length}:baseline_en_cartographic:E0']
   for arm in ('freetext_v1','freetext_v2'):
    candidates=[x for x in rows if x['query_id']==query and x['length']==length and x['arm']==arm];last=max(candidates,key=lambda x:int(x['stage'][1:]));terminal.append(pair_row('baseline_vs_terminal_descriptive_information_differs',baseline,last,rankings))
 return {'v1_vs_v2':pairs,'stage_evolution':evolution,'baseline_vs_terminal':terminal}
def pair_row(kind,left,right,rankings):
 lm,rm=left['metrics'],right['metrics'];return {'kind':kind,'left_task_id':left['task_id'],'right_task_id':right['task_id'],'query_id':left['query_id'],'length':left['length'],'exact_recall10_transition':paired_binary(lm['recall_at_k']['10'],rm['recall_at_k']['10']),'geo_recall10_100_transition':paired_binary(lm['geo_recall_at_k']['10']['100'],rm['geo_recall_at_k']['10']['100']),'geometry_top1_transition':paired_numeric(lm['geometry_distance_m']['top1'],rm['geometry_distance_m']['top1']),'geometry_top1_delta_m':rm['geometry_distance_m']['top1']-lm['geometry_distance_m']['top1'],'minimum_top10_delta_m':rm['geometry_distance_m']['minimum_top10']-lm['geometry_distance_m']['minimum_top10'],'jaccard_at_10':jaccard_at_k(rankings[left['task_id']],rankings[right['task_id']])}
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('validate-only','execute'),required=True);p.add_argument('--schedule',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--campaign',type=Path);p.add_argument('--selection',type=Path);p.add_argument('--catalog',type=Path,default=ROOT/'data/processed/catalog/manifest-50m.json');p.add_argument('--region-config',type=Path,default=ROOT/'config/madrid.yaml');a=p.parse_args();schedule,tasks,rankings,semantic,latency=frozen_inputs(a.schedule);auth=load(a.authorization)
 if a.mode=='validate-only':
  if any((a.campaign,a.selection)) or auth.get('status')!='PENDING_OPERATOR_AUTHORIZATION' or auth.get('approved') is not False:raise ValueError('validate-only no acepta GT ni autorización aprobada')
  if a.output_root.exists():raise ValueError('output ya existe')
  print(json.dumps({'status':'GEOGRAPHIC_EVALUATION_VALIDATION_PASS_NO_GT','rankings':len(rankings),'rows':len(rankings)*253,'tasks':len(tasks),'gt_files_opened':0,'models_executed':0}));return 0
 if not a.campaign or not a.selection or a.output_root.exists():raise ValueError('execute requiere GT autorizado y output nuevo')
 refs=load_authorized_development_references(authorization_path=a.authorization,campaign_path=a.campaign,selection_path=a.selection);config=load_region_config(a.region_config);catalog=load_verified_f1_50m(a.catalog,config);rows=[]
 for task_id,task in tasks.items():rows.append({'task_id':task_id,'query_id':task['query_id'],'length':task['length'],'arm':task['arm'],'stage':task['stage'],'semantic_label':semantic[task_id],'latency':latency[task_id],'metrics':evaluate_ranking(ranking=rankings[task_id],latitude=refs[task['query_id']]['latitude'],longitude=refs[task['query_id']]['longitude'],catalog=catalog)})
 result={'schema_version':'1.0','contract_version':'three-variants-geographic-evaluation-v1','status':'EVALUATED_DEVELOPMENT_MAPILLARY_PROXY','reference_policy':'mapillary_camera_proxy_unknown_accuracy_not_official_f54','inputs':{'execution_manifest_sha256':EXPECTED_EXECUTION,'schedule_sha256':EXPECTED_SCHEDULE,'campaign_sha256':sha(a.campaign),'selection_sha256':sha(a.selection),'catalog_sha256':sha(a.catalog)},'rows':rows,'aggregates':aggregate(rows),'comparisons':comparisons(rows,tasks,rankings),'limitations':['development_only','mapillary_camera_proxy_unknown_accuracy','not_official_f54','replayed_historical_answers_short_medium','non_independent_repeated_rankings','no_winner_from_single_mean']};a.output_root.mkdir(parents=True);(a.output_root/'evaluation.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({'status':result['status'],'rows':len(rows)}));return 0
if __name__=='__main__':raise SystemExit(main())
