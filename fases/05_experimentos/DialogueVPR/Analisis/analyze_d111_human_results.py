#!/usr/bin/env python3
"""Agrega resultados humanos D111 v2 y compara S0-S3 sin reinterpretar reviews."""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import statistics
from pathlib import Path


def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(value): return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def counts(values): return dict(sorted(collections.Counter(values).items()))


def main():
 p=argparse.ArgumentParser();p.add_argument('--package-root',type=Path,required=True);p.add_argument('--phase1',type=Path,required=True);p.add_argument('--phase2',type=Path,required=True);p.add_argument('--rectification',type=Path,required=True);p.add_argument('--simulation',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 package=load(a.package_root/'package.json');p1=load(a.phase1);p2=load(a.phase2);rect=load(a.rectification);sim=load(a.simulation)
 p1_by={(r['candidate_ref'],v['view_ref']):v for r in p1['records'] for v in r['views']};p2_by={(r['candidate_ref'],v['view_ref']):v for r in p2['records'] for v in r['views']};private={(r['candidate_ref'],v['view_ref']):v for r in package['candidates'] for v in r['views']};candidate_private={r['candidate_ref']:r for r in package['candidates']};candidate_p2={r['candidate_ref']:r for r in p2['records']};candidate_p1={r['candidate_ref']:r for r in p1['records']}
 rows=[]
 for key,meta in private.items():
  h1=p1_by[key];h2=p2_by[key];rows.append({'candidate_ref':key[0],'view_ref':key[1],'role':meta['role'],'strict_interior':meta['strict_interior'],'automatic_classification':meta['classification'],'automatic_ambiguity':meta['ambiguity_status'],'surface_distance_m':meta['surface_distance_m'],'center_distance_m':meta['center_distance_m'],'orientation_band':meta['orientation_band'],'phase1_decision':h1['decision'],'technical_quality':h1['technical_quality'],'relevance':h1['relevance'],'representativeness':h1['representativeness'],'geometry_compatibility':h2['geometry_compatibility'],'final_decision':h2['final_decision'],'changed_after_geometry':h2['changed_after_geometry'],'change_justification_es':h2['change_justification_es']})
 changes=[row for row in rows if row['changed_after_geometry']]
 accepted=[row for row in rows if row['final_decision']=='accept'];rejected=[row for row in rows if row['final_decision']=='reject'];review=[row for row in rows if row['final_decision']=='review']
 def group_stats(group):
  return {'views':len(group),'accept':sum(x['final_decision']=='accept' for x in group),'reject':sum(x['final_decision']=='reject' for x in group),'review':sum(x['final_decision']=='review' for x in group),'accept_rate':sum(x['final_decision']=='accept' for x in group)/len(group) if group else None,'mean_surface_distance_m':statistics.fmean(x['surface_distance_m'] for x in group) if group else None,'median_surface_distance_m':statistics.median(x['surface_distance_m'] for x in group) if group else None}
 complementarity=[]
 for candidate in p1['records']:
  decisions={v['view_ref']:p2_by[(candidate['candidate_ref'],v['view_ref'])]['final_decision'] for v in candidate['views']}
  for item in candidate['complementarity']:
   complementarity.append({'candidate_ref':candidate['candidate_ref'],'view_ref':item['view_ref'],'assessment':item['assessment'],'final_decision':decisions[item['view_ref']],'usable_complementary':item['assessment']=='adds_information' and decisions[item['view_ref']]=='accept'})
 # Conservative S3 contribution: labels are relative to the first displayed view.
 effective_second=[]
 for candidate in p1['records']:
  anchor=candidate['views'][0];anchor_final=p2_by[(candidate['candidate_ref'],anchor['view_ref'])]['final_decision']
  additions=[x for x in complementarity if x['candidate_ref']==candidate['candidate_ref'] and x['usable_complementary']]
  if anchor_final=='accept' and additions:effective_second.append({'candidate_ref':candidate['candidate_ref'],'anchor_view_ref':anchor['view_ref'],'second_view_ref':additions[0]['view_ref']})
 strategies={}
 def human_priority(cref,view):
  h1=p1_by[(cref,view['view_ref'])];h2=p2_by[(cref,view['view_ref'])]
  return ({'acceptable':0,'limited':1,'reject':2,'uncertain':3}[h1['technical_quality']],{'representative':0,'partially_representative':1,'not_representative':2,'unverifiable':3}[h1['representativeness']],{'relevant_stable_environment':0,'generic_but_usable':1,'irrelevant':2,'unverifiable':3}[h1['relevance']],{'supported':0,'limited':1,'unverifiable':2,'unsupported':3}[h2['geometry_compatibility']],not view['strict_interior'],view['surface_distance_m'],view['view_ref'])
 for name in ('S0','S1','S2'):
  selected=[]
  for candidate in package['candidates']:
   cref=candidate['candidate_ref'];views=candidate['views']
   if name=='S0':pool=[v for v in views if v['role']=='d109_original']
   elif name=='S1':pool=[v for v in views if v['strict_interior']]
   else:pool=list(views)
   accepted_pool=[v for v in pool if p2_by[(cref,v['view_ref'])]['final_decision']=='accept']
   accepted_pool.sort(key=lambda v:human_priority(cref,v))
   if accepted_pool:selected.append({'candidate_ref':cref,'view_refs':[accepted_pool[0]['view_ref']]})
  strategies[name]={'candidates_with_accepted_evidence':len(selected),'candidates_insufficient':18-len(selected),'selected_views':sum(len(x['view_refs']) for x in selected),'selected':selected,'estimated_visual_tokens_per_full_panel':2816}
 s2_by={x['candidate_ref']:x for x in strategies['S2']['selected']};effective={x['candidate_ref']:x for x in effective_second};s3=[]
 for cref,first in s2_by.items():
  refs=list(first['view_refs']);extra=effective.get(cref)
  if extra and extra['anchor_view_ref']==refs[0] and extra['second_view_ref'] not in refs:refs.append(extra['second_view_ref'])
  s3.append({'candidate_ref':cref,'view_refs':refs})
 strategies['S3']={'candidates_with_accepted_evidence':len(s3),'candidates_insufficient':18-len(s3),'selected_views':sum(len(x['view_refs']) for x in s3),'effective_second_views':sum(len(x['view_refs'])==2 for x in s3),'selected':s3,'estimated_visual_tokens_per_full_panel':5632}
 originals=[x for x in rows if x['role']=='d109_original'];alternatives=[x for x in rows if x['role']=='alternative'];interior=[x for x in rows if x['strict_interior']];exterior=[x for x in rows if not x['strict_interior']]
 no_interior={x['candidate_ref'] for x in package['candidates'] if x['no_cached_strict_interior_stratum']}
 for name,value in strategies.items():
  selected_candidates={x['candidate_ref'] for x in value['selected']};value['no_interior_stratum_covered']=len(selected_candidates&no_interior);value['no_interior_stratum_insufficient']=len(no_interior-selected_candidates)
  selected_keys={(x['candidate_ref'],view_ref) for x in value['selected'] for view_ref in x['view_refs']};selected_rows=[x for x in rows if (x['candidate_ref'],x['view_ref']) in selected_keys]
  value['selected_strict_interior']=sum(x['strict_interior'] for x in selected_rows);value['selected_exterior']=sum(not x['strict_interior'] for x in selected_rows);value['selected_quality_counts']=counts(x['technical_quality'] for x in selected_rows);value['selected_representativeness_counts']=counts(x['representativeness'] for x in selected_rows);value['selected_geometry_counts']=counts(x['geometry_compatibility'] for x in selected_rows);value['selected_ambiguous']=sum(x['automatic_ambiguity']=='spatially_ambiguous' for x in selected_rows)
 report={'schema_version':'1.0','contract_version':'d111-human-selector-analysis-v1','analysis_id':'','status':'completed_human_reviewed_no_selector_implementation','inputs':{'package_sha256':sha(a.package_root/'package.json'),'phase1_sha256':sha(a.phase1),'phase2_v2_sha256':sha(a.phase2),'rectification_sha256':sha(a.rectification),'simulation_sha256':sha(a.simulation)},'integrity':{'phase1_commitment':p1['phase1_commitment'],'phase2_links_phase1':p2['phase1_commitment']==p1['phase1_commitment'],'rectification_diff':rect['structured_diff'],'views':len(rows),'candidates':len(package['candidates'])},'human_phase1':{'decision_counts':counts(x['phase1_decision'] for x in rows),'technical_quality_counts':counts(x['technical_quality'] for x in rows),'relevance_counts':counts(x['relevance'] for x in rows),'representativeness_counts':counts(x['representativeness'] for x in rows),'complementarity_counts':counts(x['assessment'] for x in complementarity)},'human_phase2':{'final_decision_counts':counts(x['final_decision'] for x in rows),'geometry_compatibility_counts':counts(x['geometry_compatibility'] for x in rows),'coverage_status_counts':counts(x['coverage_status'] for x in p2['records']),'changes':changes,'change_count':len(changes)},'automatic_geometry_vs_human':{'strict_interior':group_stats(interior),'exterior_proxy':group_stats(exterior),'originals':group_stats(originals),'alternatives':group_stats(alternatives),'ambiguity_counts':counts(x['automatic_ambiguity'] for x in rows),'accepted_ambiguity_counts':counts(x['automatic_ambiguity'] for x in accepted),'orientation':{key:group_stats([x for x in rows if x['orientation_band']==key]) for key in sorted({x['orientation_band'] for x in rows})},'geometry_human_cross':{key:counts(x['final_decision'] for x in rows if x['geometry_compatibility']==key) for key in sorted({x['geometry_compatibility'] for x in rows})}},'complementarity':{'records':len(complementarity),'usable_adds_information_and_accept':sum(x['usable_complementary'] for x in complementarity),'effective_second_views_conservative':effective_second,'effective_second_view_count':len(effective_second),'note':'complementarity was assessed relative to first displayed view; effective second requires that anchor and added view are final accept'},'strategies':strategies,'limitations':['single_human_reviewer','development_reused_candidates','geometry_compatibility_is_human_judgment_after_metadata_reveal','S0_reports_human_acceptance_of_historical_original_not_merely_presence','S3_conservative_pairwise_complementarity_only_against_display_anchor','no_questioner_inference_or_geographic_evaluation']};report['analysis_id']='d111-analysis-sha256-'+hashlib.sha256(canonical({k:v for k,v in report.items() if k!='analysis_id'})).hexdigest();a.output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8');print(json.dumps({'analysis_id':report['analysis_id'],'final':report['human_phase2']['final_decision_counts'],'coverage':report['human_phase2']['coverage_status_counts'],'strategies':{k:{x:y for x,y in v.items() if x not in {'selected'}} for k,v in strategies.items()},'effective_second_views':len(effective_second)},ensure_ascii=False,sort_keys=True));return 0

if __name__=='__main__':raise SystemExit(main())
