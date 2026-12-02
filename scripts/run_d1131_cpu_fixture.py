#!/usr/bin/env python3
"""Ejecuta fixture D113.1 CPU; no modelos, red, GT ni selector D112."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from PIL import Image

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.visual_signal_infrastructure_d1131 import ContentAddressedVisualSignalCache,CpuExtremeTechnicalQualityEvaluator,ALL_DIMENSIONS,canonical_bytes,compose_signal_bundle,digest,evaluate_with_cache,file_sha256,build_signal_evaluation_report,project_complete_bundle_to_d112_annotation,validate_infrastructure_policy
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic

def load(path):return json.loads(path.read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
 p=argparse.ArgumentParser();p.add_argument('--policy',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--prediction-schema',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output-root D113.1 ya existe')
 policy=load(a.policy);validate_infrastructure_policy(policy);fixture=load(a.fixture);assets=a.output_root/'assets';assets.mkdir(parents=True);cache=ContentAddressedVisualSignalCache(a.output_root/'cache')
 colors={'dark':(0,0,0),'small':(120,120,120)};sizes={'small':(128,128)};paths={}
 for kind in ('normal','dark','small'):
  path=assets/f'{kind}.png'
  if kind=='normal':
   image=Image.new('RGB',(640,480));image.putdata([((x*3+y)%256,(x+y*2)%256,(x*2+y*3)%256) for y in range(480) for x in range(640)])
  else:image=Image.new('RGB',sizes.get(kind,(640,480)),colors[kind])
  image.save(path);paths[kind]=path
 evaluator=CpuExtremeTechnicalQualityEvaluator(policy=policy,policy_sha256=sha(a.policy),output_schema_sha256=sha(a.prediction_schema));predictions=[];bundles=[];references=[];latency=[];telemetry_rows=[]
 for case in fixture['cases']:
  kind='normal' if case['pixel_kind']=='normal_copy' else case['pixel_kind'];path=paths[kind];image_sha=file_sha256(path);before=time.perf_counter();rows=evaluate_with_cache(evaluator=evaluator,cache=cache,candidate_id=case['candidate_id'],image_id=case['image_id'],image_path=path,image_sha256=image_sha,dimensions=ALL_DIMENSIONS);elapsed=(time.perf_counter()-before)*1000;predictions.extend(rows)
  latency.extend({'candidate_id':case['candidate_id'],'image_id':case['image_id'],'dimension':row['dimension'],'decision':row['decision'],'source':row['source'],'latency_ms':None} for row in rows)
  telemetry_rows.append({'candidate_id':case['candidate_id'],'image_id':case['image_id'],'wall_ms':elapsed,'executed_dimensions':sum(row['source']=='executed' for row in rows),'cache_dimensions':sum(row['source']=='cache' for row in rows),'not_implemented_dimensions':sum(row['source']=='not_implemented' for row in rows)})
  geometry={'status':'observed','label':'supported','source_sha256':'f'*64,'provenance':{'kind':'synthetic_fixture_geometry','ground_truth_used':False}};bundle=compose_signal_bundle(candidate_id=case['candidate_id'],image_id=case['image_id'],image_sha256=image_sha,predictions=rows,geometry=geometry,required_dimensions=policy['required_dimensions_for_d112']);bundles.append(bundle)
  technical=next(row for row in rows if row['dimension']=='technical_quality');references.append({'candidate_id':case['candidate_id'],'image_id':case['image_id'],'image_sha256':image_sha,'dimension':'technical_quality','reference_label':case['human_technical_quality'],'sequence_id':case['sequence_id']})
  assert project_complete_bundle_to_d112_annotation(bundle,enabled=policy['d112_adapter']['automatic_projection_enabled']) is None
 predictions_doc={'schema_version':'1.0','contract_version':'d1131-cpu-fixture-predictions-v1','predictions_id':'','fixture_id':fixture['fixture_id'],'records':predictions};predictions_doc['predictions_id']='d1131-predictions-sha256-'+digest({k:v for k,v in predictions_doc.items() if k!='predictions_id'})
 bundles_doc={'schema_version':'1.0','contract_version':'d1131-cpu-fixture-bundles-v1','bundles_id':'','fixture_id':fixture['fixture_id'],'records':bundles,'d112_annotations_projected':0};bundles_doc['bundles_id']='d1131-bundles-sha256-'+digest({k:v for k,v in bundles_doc.items() if k!='bundles_id'})
 mapping={'technical_quality':{'positive':['acceptable'],'negative':['limited','reject'],'unresolved':['uncertain']}};report=build_signal_evaluation_report(predictions=[row for row in predictions if row['dimension']=='technical_quality'],references=references,reference_mapping=mapping,latency_rows=latency,input_hashes={'predictions_sha256':digest(predictions_doc),'references_sha256':digest(references),'policy_sha256':sha(a.policy)})
 telemetry={'schema_version':'1.0','contract_version':'d1131-cpu-fixture-telemetry-v1','scientific_identity':False,'rows':telemetry_rows,'summary':{'wall_ms_total':sum(row['wall_ms'] for row in telemetry_rows),'wall_ms_mean':sum(row['wall_ms'] for row in telemetry_rows)/len(telemetry_rows),'cache_hits':sum(row['cache_dimensions'] for row in telemetry_rows),'executed':sum(row['executed_dimensions'] for row in telemetry_rows)}}
 finalize_json_atomic(output_path=a.output_root/'predictions.json',document=predictions_doc);finalize_json_atomic(output_path=a.output_root/'bundles.json',document=bundles_doc);finalize_json_atomic(output_path=a.output_root/'evaluation-report.json',document=report);manifest=cache.manifest();finalize_json_atomic(output_path=a.output_root/'cache-manifest.json',document=manifest);finalize_json_atomic(output_path=a.output_root/'telemetry.json',document=telemetry)
 for path in (a.output_root/'predictions.json',a.output_root/'bundles.json',a.output_root/'evaluation-report.json',a.output_root/'cache-manifest.json',a.output_root/'telemetry.json'):path.chmod(0o600)
 summary={'predictions':len(predictions),'bundles':len(bundles),'complete_bundles':sum(row['complete_for_d112_projection'] for row in bundles),'d112_annotations':0,'cache_entries':manifest['entry_count'],'executed':sum(row['source']=='executed' for row in predictions),'cache_hits':sum(row['source']=='cache' for row in predictions),'technical_decisions':{state:sum(row['dimension']=='technical_quality' and row['decision']==state for row in predictions) for state in ('PASS','FAIL','ABSTAIN','ERROR')},'not_implemented':sum(row['decision']=='NOT_IMPLEMENTED' for row in predictions),'report_id':report['report_id']};print(json.dumps(summary,sort_keys=True));return 0

if __name__=='__main__':raise SystemExit(main())
