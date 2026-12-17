import ast
import json
import os
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from PIL import Image

from research.visual_signal_infrastructure_d1131 import (
    ALL_DIMENSIONS, ContentAddressedVisualSignalCache, CpuExtremeTechnicalQualityEvaluator,
    DimensionOutcome, EvaluatorIdentity, SyntheticVisualSignalEvaluator,
    VisualSignalInfrastructureError, build_prediction, build_signal_evaluation_report,
    compose_signal_bundle, digest, evaluate_with_cache, file_sha256,
    grouped_selective_metrics, latency_cache_metrics, project_complete_bundle_to_d112_annotation,
    selective_metrics, validate_infrastructure_policy, validate_outcome,
    visual_signal_task_id,
)


ROOT=Path(__file__).resolve().parents[4]
POLICY=json.loads((ROOT/'fases/05_experimentos/VLM/config/visual_signal_infrastructure_d1131_v1.json').read_text())
PREDICTION_SCHEMA=json.loads((ROOT/'schemas/visual_signal_prediction_d113.schema.json').read_text())
BUNDLE_SCHEMA=json.loads((ROOT/'schemas/visual_signal_bundle_d113.schema.json').read_text())
CACHE_SCHEMA=json.loads((ROOT/'schemas/visual_signal_cache_entry_d113.schema.json').read_text())
REPORT_SCHEMA=json.loads((ROOT/'schemas/visual_signal_evaluation_report_d113.schema.json').read_text())


def identity(dimensions=('technical_quality',)):
 return EvaluatorIdentity('fake','1.0','fixture',tuple(dimensions),None,None,None,None,'1'*64,None,'2'*64,'3'*64,False,True)
def outcome(dimension='technical_quality',decision='ABSTAIN',label=None,abstention='uncertain',error=None):return DimensionOutcome(dimension,decision,label,abstention,error)
def make_image(path,color=(100,120,140),size=(640,480)):
 image=Image.new('RGB',size,color);image.save(path);return file_sha256(path)


def test_policy_is_cpu_fail_closed_and_adapter_disabled():
 validate_infrastructure_policy(POLICY)
 assert POLICY['cpu_screen']['technical_quality_pass_permitted'] is False
 assert POLICY['d112_adapter']['automatic_projection_enabled'] is False


@pytest.mark.parametrize('value',[
 {'dimension':'technical_quality','decision':'PASS','predicted_label':None,'abstention_reason':None,'error_code':None},
 {'dimension':'technical_quality','decision':'ABSTAIN','predicted_label':None,'abstention_reason':None,'error_code':None},
 {'dimension':'technical_quality','decision':'ERROR','predicted_label':None,'abstention_reason':None,'error_code':None},
 {'dimension':'stable_urban_relevance','decision':'PASS','predicted_label':'representative','abstention_reason':None,'error_code':None},
])
def test_outcome_inconsistencies_are_rejected(value):
 with pytest.raises(VisualSignalInfrastructureError):validate_outcome(value)


def test_task_identity_depends_on_bytes_dimension_and_evaluator_not_association_or_path():
 first=visual_signal_task_id(image_sha256='a'*64,dimension='technical_quality',evaluator=identity())
 assert first==visual_signal_task_id(image_sha256='a'*64,dimension='technical_quality',evaluator=identity())
 assert first!=visual_signal_task_id(image_sha256='b'*64,dimension='technical_quality',evaluator=identity())
 other=identity(('stable_urban_relevance',));assert first!=visual_signal_task_id(image_sha256='a'*64,dimension='stable_urban_relevance',evaluator=other)


def test_prediction_schema_and_content_identity():
 prediction=build_prediction(candidate_id='c',image_id='i',image_sha256='a'*64,outcome=outcome(),evaluator=identity(),source='cpu_baseline',cache_entry_sha256=None)
 Draft202012Validator(PREDICTION_SCHEMA).validate(prediction)
 assert prediction['prediction_id'].startswith('visual-signal-prediction-d113-sha256-')
 changed=build_prediction(candidate_id='c2',image_id='i2',image_sha256='a'*64,outcome=outcome(),evaluator=identity(),source='cpu_baseline',cache_entry_sha256=None)
 assert prediction['task_id']==changed['task_id'] and prediction['prediction_id']!=changed['prediction_id']


def test_cache_miss_hit_reuse_permissions_and_manifest(tmp_path):
 image=tmp_path/'image.png';sha=make_image(image);expected=DimensionOutcome('technical_quality','ABSTAIN',None,'uncertain')
 evaluator=SyntheticVisualSignalEvaluator(identity(),{(sha,'technical_quality'):expected});cache=ContentAddressedVisualSignalCache(tmp_path/'cache')
 first=evaluate_with_cache(evaluator=evaluator,cache=cache,candidate_id='c1',image_id='i1',image_path=image,image_sha256=sha,dimensions=('technical_quality',))
 second=evaluate_with_cache(evaluator=evaluator,cache=cache,candidate_id='c2',image_id='i2',image_path=image,image_sha256=sha,dimensions=('technical_quality',))
 assert len(evaluator.calls)==1 and first[0]['source']=='executed' and second[0]['source']=='cache';assert first[0]['task_id']==second[0]['task_id']
 entry=next((tmp_path/'cache/entries').glob('*/*.json'));assert oct(entry.stat().st_mode&0o777)=='0o600';Draft202012Validator(CACHE_SCHEMA).validate(json.loads(entry.read_text()))
 manifest=cache.manifest();assert manifest['entry_count']==1 and manifest['entries'][0]['file_sha256']==file_sha256(entry)


def test_corrupt_cache_fails_closed_without_evaluator_call(tmp_path):
 image=tmp_path/'image.png';sha=make_image(image);evaluator=SyntheticVisualSignalEvaluator(identity(),{(sha,'technical_quality'):outcome()});cache=ContentAddressedVisualSignalCache(tmp_path/'cache')
 task=visual_signal_task_id(image_sha256=sha,dimension='technical_quality',evaluator=evaluator.identity);path=cache.entry_path(task);path.parent.mkdir(parents=True);path.write_text('{bad')
 with pytest.raises(VisualSignalInfrastructureError,match='CORRUPT'):evaluate_with_cache(evaluator=evaluator,cache=cache,candidate_id='c',image_id='i',image_path=image,image_sha256=sha,dimensions=('technical_quality',))
 assert evaluator.calls==[]


def test_cache_symlink_entry_fails_closed(tmp_path):
 image=tmp_path/'image.png';sha=make_image(image);evaluator=SyntheticVisualSignalEvaluator(identity(),{(sha,'technical_quality'):outcome()});cache=ContentAddressedVisualSignalCache(tmp_path/'cache');task=visual_signal_task_id(image_sha256=sha,dimension='technical_quality',evaluator=evaluator.identity);path=cache.entry_path(task);path.parent.mkdir(parents=True);outside=tmp_path/'outside.json';outside.write_text('{}');path.symlink_to(outside)
 with pytest.raises(VisualSignalInfrastructureError,match='ruta insegura'):evaluate_with_cache(evaluator=evaluator,cache=cache,candidate_id='c',image_id='i',image_path=image,image_sha256=sha,dimensions=('technical_quality',))


def test_cpu_screen_never_passes_normal_and_fails_extreme_dark(tmp_path):
 evaluator=CpuExtremeTechnicalQualityEvaluator(policy=POLICY,policy_sha256='3'*64,output_schema_sha256='1'*64)
 normal=tmp_path/'normal.png';image=Image.new('RGB',(640,480));image.putdata([((x*3+y)%256,(x+y*2)%256,(x*2+y*3)%256) for y in range(480) for x in range(640)]);image.save(normal)
 dark=tmp_path/'dark.png';make_image(dark,(0,0,0));n=evaluator.evaluate(image_path=normal,image_sha256=file_sha256(normal),dimensions=('technical_quality',))[0];d=evaluator.evaluate(image_path=dark,image_sha256=file_sha256(dark),dimensions=('technical_quality',))[0]
 assert n.decision=='ABSTAIN' and n.predicted_label is None;assert d.decision=='FAIL' and d.predicted_label=='reject'


def predictions_for_bundle(sha='a'*64):
 evaluator=identity(('technical_quality','stable_urban_relevance','cell_representativeness'))
 rows=[]
 for dimension,decision,label,reason,source in [('technical_quality','PASS','acceptable',None,'executed'),('stable_urban_relevance','NOT_IMPLEMENTED',None,'dimension_not_implemented','not_implemented'),('cell_representativeness','NOT_IMPLEMENTED',None,'dimension_not_implemented','not_implemented')]:
  rows.append(build_prediction(candidate_id='c',image_id='i',image_sha256=sha,outcome=DimensionOutcome(dimension,decision,label,reason),evaluator=evaluator,source=source,cache_entry_sha256='f'*64 if source=='executed' else None))
 return rows


def test_composer_preserves_dimensions_and_incomplete_bundle_cannot_project():
 rows=predictions_for_bundle();geometry={'status':'observed','label':'supported','source_sha256':'e'*64,'provenance':{'kind':'computed'}}
 bundle=compose_signal_bundle(candidate_id='c',image_id='i',image_sha256='a'*64,predictions=list(reversed(rows)),geometry=geometry,required_dimensions=('technical_quality','stable_urban_relevance','cell_representativeness'))
 Draft202012Validator(BUNDLE_SCHEMA).validate(bundle);assert bundle['dimensions']['technical_quality']['status']=='observed';assert bundle['dimensions']['stable_urban_relevance']['status']=='missing';assert bundle['complete_for_d112_projection'] is False
 assert project_complete_bundle_to_d112_annotation(bundle,enabled=True,projection_policy_id='future') is None


def test_composer_rejects_duplicate_dimension_and_mixed_sha():
 rows=predictions_for_bundle();geometry={'status':'observed','label':'supported','source_sha256':'e'*64,'provenance':{}}
 with pytest.raises(VisualSignalInfrastructureError,match='duplicada'):compose_signal_bundle(candidate_id='c',image_id='i',image_sha256='a'*64,predictions=[rows[0],rows[0]],geometry=geometry,required_dimensions=('technical_quality',))
 bad=dict(rows[0]);bad['image_sha256']='b'*64
 with pytest.raises(VisualSignalInfrastructureError):compose_signal_bundle(candidate_id='c',image_id='i',image_sha256='a'*64,predictions=[bad],geometry=geometry,required_dimensions=('technical_quality',))


def test_future_complete_bundle_projection_is_explicit_and_d112_compatible():
 evaluator=identity(('technical_quality','stable_urban_relevance','cell_representativeness'));rows=[]
 for dimension,label in [('technical_quality','acceptable'),('stable_urban_relevance','relevant_stable_environment'),('cell_representativeness','representative')]:
  rows.append(build_prediction(candidate_id='c',image_id='i',image_sha256='a'*64,outcome=DimensionOutcome(dimension,'PASS',label),evaluator=evaluator,source='executed',cache_entry_sha256='f'*64))
 bundle=compose_signal_bundle(candidate_id='c',image_id='i',image_sha256='a'*64,predictions=rows,geometry={'status':'observed','label':'limited','source_sha256':'e'*64,'provenance':{}},required_dimensions=('technical_quality','stable_urban_relevance','cell_representativeness'))
 assert project_complete_bundle_to_d112_annotation(bundle,enabled=False) is None
 annotation=project_complete_bundle_to_d112_annotation(bundle,enabled=True,projection_policy_id='future-approved');assert annotation=={'candidate_id':'c','image_id':'i','image_sha256':'a'*64,'technical_quality':'acceptable','relevance':'relevant_stable_environment','representativeness':'representative','geometry_compatibility':'limited','final_decision':'accept','signal_source':'future-approved','source_sha256':digest(bundle)}


def test_metrics_include_denominators_grouping_latency_and_schema():
 rows=[{'candidate_id':'c1','image_id':'i1','image_sha256':'a'*64,'sequence_group':'s1','dimension':'technical_quality','reference':'positive','decision':'PASS','source':'executed'},{'candidate_id':'c2','image_id':'i2','image_sha256':'b'*64,'sequence_group':'s2','dimension':'technical_quality','reference':'negative','decision':'ABSTAIN','source':'cache'}]
 value=selective_metrics(rows);assert value['counts']['tp']==1 and value['counts']['abstain']==1;assert value['rates']['decision_coverage']=={'numerator':1,'denominator':2,'value':.5};assert value['rates']['conditional_fpr']['value'] is None
 grouped=grouped_selective_metrics(rows,group_field='candidate_id');assert grouped['group_count']==2
 latency=latency_cache_metrics([{**rows[0],'latency_ms':10},{**rows[1],'latency_ms':None}]);assert latency['executed']==1 and latency['cache_hits']==1 and latency['executed_latency_ms']['p95']==10


def test_evaluation_report_is_grouped_and_content_addressed():
 evaluator=identity();p1=build_prediction(candidate_id='c1',image_id='i1',image_sha256='a'*64,outcome=DimensionOutcome('technical_quality','PASS','acceptable'),evaluator=evaluator,source='executed',cache_entry_sha256='f'*64);p2=build_prediction(candidate_id='c2',image_id='i2',image_sha256='b'*64,outcome=DimensionOutcome('technical_quality','FAIL','reject'),evaluator=evaluator,source='executed',cache_entry_sha256='e'*64)
 refs=[{'candidate_id':'c1','image_id':'i1','image_sha256':'a'*64,'dimension':'technical_quality','reference_label':'acceptable','sequence_id':'s1'},{'candidate_id':'c2','image_id':'i2','image_sha256':'b'*64,'dimension':'technical_quality','reference_label':'reject','sequence_id':'s2'}]
 report=build_signal_evaluation_report(predictions=[p2,p1],references=refs,reference_mapping={'technical_quality':{'positive':['acceptable'],'negative':['reject'],'unresolved':['uncertain']}},latency_rows=[],input_hashes={'predictions_sha256':'1'*64,'references_sha256':'2'*64,'policy_sha256':'3'*64});Draft202012Validator(REPORT_SCHEMA).validate(report);assert report['dimensions']['technical_quality']['micro']['counts']=={'tp':1,'fp':0,'tn':1,'fn':0,'abstain':0,'error':0,'not_implemented':0,'reference_unresolved':0,'unresolved_pass':0};assert report['dimensions']['technical_quality']['by_candidate']['group_count']==2


def test_cpu_fixture_outputs_expected_fail_closed_behavior_and_schemas():
 root=Path('/tmp/opencode/d1131-cpu-fixture-release-v2');predictions=json.loads((root/'predictions.json').read_text());bundles=json.loads((root/'bundles.json').read_text());report=json.loads((root/'evaluation-report.json').read_text());manifest=json.loads((root/'cache-manifest.json').read_text())
 assert len(predictions['records'])==16 and sum(row['decision']=='NOT_IMPLEMENTED' for row in predictions['records'])==12
 assert [row['complete_for_d112_projection'] for row in bundles['records']]==[False]*4 and bundles['d112_annotations_projected']==0
 assert manifest['entry_count']==3 and report['latency_cache']['cache_hits']==1 and report['latency_cache']['executed_latency_ms']['mean'] is None
 for row in predictions['records']:Draft202012Validator(PREDICTION_SCHEMA).validate(row)
 for row in bundles['records']:Draft202012Validator(BUNDLE_SCHEMA).validate(row)
 Draft202012Validator(REPORT_SCHEMA).validate(report)


def test_core_has_no_model_network_backend_d112_or_runtime_imports():
 tree=ast.parse((ROOT/'research/visual_signal_infrastructure_d1131.py').read_text());imports=set()
 for node in ast.walk(tree):
  if isinstance(node,ast.Import):imports.update(alias.name for alias in node.names)
  elif isinstance(node,ast.ImportFrom):imports.add(node.module or '')
 assert not any(name.startswith(('torch','transformers','requests','urllib','backend','research.mapillary_evidence_selector_v2','src.tfg_phase0.crosstext2loc_runtime')) for name in imports)
 assert not any(isinstance(n, ast.Constant) and n.value in ('fases.03_catalogo.Mapillary.mapillary_evidence_selector_v2',) for n in ast.walk(tree))


def test_no_gt_rank_score_or_query_fields_in_predictions_bundles_or_cache():
 root=Path('/tmp/opencode/d1131-cpu-fixture-release-v2');predictions=json.loads((root/'predictions.json').read_text());bundles=json.loads((root/'bundles.json').read_text())
 for row in predictions['records']:
  assert row['evaluator']['ground_truth_used'] is False and row['evaluator']['query_text_used'] is False and row['evaluator']['candidate_context_used'] is False
  assert not {'ct2l_rank','cosine_similarity','reference_latitude','reference_longitude'}&set(row)
 for row in bundles['records']:assert not {'ct2l_rank','cosine_similarity','query_text','ground_truth'}&set(row)
