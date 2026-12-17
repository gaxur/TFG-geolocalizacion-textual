#!/usr/bin/env python3
"""Evaluador sucesor que consume exclusivamente references.json."""
from __future__ import annotations
from importlib import import_module
import argparse,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
from .evaluate_three_variants_geographic_postfreeze import aggregate, comparisons, frozen_inputs
from src.tfg_phase0.config import load_region_config
from src.tfg_phase0.dialogue_freetext_semantic_runtime import atomic_immutable_json,utc
from src.tfg_phase0.f4_validation import load_verified_f1_50m

evaluate_ranking = import_module("fases.05_experimentos.Evaluacion_factorial.three_variants_geographic_evaluation").evaluate_ranking
three_variants_sidecar_evaluation = import_module("fases.06_analisis_documentacion.Metricas.three_variants_sidecar_evaluation")
EXECUTION_SHA = three_variants_sidecar_evaluation.EXECUTION_SHA
load_authorized_sidecar = three_variants_sidecar_evaluation.load_authorized_sidecar
sha = three_variants_sidecar_evaluation.sha
validate_authorization = three_variants_sidecar_evaluation.validate_authorization
validate_sidecar_files = three_variants_sidecar_evaluation.validate_sidecar_files
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('validate-only','execute'),required=True);p.add_argument('--schedule',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--references',type=Path,required=True);p.add_argument('--references-manifest',type=Path,required=True);p.add_argument('--sidecar-schema',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--catalog',type=Path,default=ROOT/'data/processed/catalog/manifest-50m.json');p.add_argument('--region-config',type=Path,default=ROOT/'config/madrid.yaml');a=p.parse_args();schedule,tasks,rankings,semantic,latency=frozen_inputs(a.schedule);sidecar_meta=validate_sidecar_files(references=a.references,manifest=a.references_manifest,schema=a.sidecar_schema);auth=json.loads(a.authorization.read_text())
 if a.mode=='validate-only':
  if auth.get('status')!='PENDING_OPERATOR_AUTHORIZATION' or auth.get('approved') is not False or a.output_root.exists():raise ValueError('validate-only requiere pending/output ausente')
  print(json.dumps({'status':'SIDECAR_NATIVE_EVALUATION_VALIDATION_PASS_NO_REFERENCE_DESERIALIZATION','rankings':len(rankings),'ranking_rows':len(rankings)*253,'sidecar_records_declared':sidecar_meta['records_declared'],'references_deserialized':False,'metrics_computed':False}));return 0
 if a.output_root.exists():raise ValueError('output ya existe')
 validate_authorization(auth);a.output_root.mkdir(parents=True);atomic_immutable_json(a.output_root/'authorization-consumption.json',{'schema_version':'1.0','contract_version':'three-variants-geographic-sidecar-evaluation-consumption-v1','authorization_sha256':sha(a.authorization),'execution_manifest_sha256':EXECUTION_SHA,'reference_sidecar_sha256':sha(a.references),'consumed_at_utc':utc(),'automatic_retries':0});refs=load_authorized_sidecar(authorization=a.authorization,references=a.references,manifest=a.references_manifest,schema=a.sidecar_schema);catalog=load_verified_f1_50m(a.catalog,load_region_config(a.region_config));rows=[]
 for task_id,task in tasks.items():
  ref=refs[task['query_id']];position=ref['camera_position'];assignment=ref['validation']['catalog_assignment'];metrics=evaluate_ranking(ranking=rankings[task_id],latitude=position['latitude'],longitude=position['longitude'],catalog=catalog,assignment=assignment)
  rows.append({'task_id':task_id,'query_id':task['query_id'],'length':task['length'],'arm':task['arm'],'stage':task['stage'],'semantic_label':semantic[task_id],'latency':latency[task_id],'reference_coverage':assignment['status'],'metrics':metrics})
 result={'schema_version':'1.0','contract_version':'three-variants-geographic-sidecar-evaluation-v1','status':'EVALUATED_DEVELOPMENT_MAPILLARY_PROXY','reference_policy':'sidecar_v2_mapillary_camera_proxy_unknown_accuracy_not_official_f54','inputs':{'execution_manifest_sha256':EXECUTION_SHA,'sidecar_sha256':sha(a.references),'sidecar_manifest_sha256':sha(a.references_manifest),'schedule_sha256':sha(a.schedule),'catalog_sha256':sha(a.catalog)},'rows':rows,'aggregates':aggregate(rows),'comparisons':comparisons(rows,tasks,rankings),'coverage':{'assigned_queries':[x for x in refs if refs[x]['validation']['catalog_assignment']['status']=='assigned'],'outside_catalog_coverage_queries':[x for x in refs if refs[x]['validation']['catalog_assignment']['status']=='outside_catalog_coverage']},'limitations':['development_only','mapillary_camera_proxy_unknown_accuracy','not_official_f54','H31_exact_metrics_null','replayed_historical_answers_short_medium','non_independent_repeated_rankings','no_winner_from_single_mean']};(a.output_root/'evaluation.json').write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({'status':result['status'],'rows':len(rows),'metrics_computed':True}));return 0
if __name__=='__main__':raise SystemExit(main())
