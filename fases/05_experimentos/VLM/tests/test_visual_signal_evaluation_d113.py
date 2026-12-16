import ast
import json
from pathlib import Path

from jsonschema import Draft202012Validator
from research.visual_signal_infrastructure_d1131 import DimensionOutcome,EvaluatorIdentity,build_prediction


ROOT=Path(__file__).resolve().parents[4]


def load(path):return json.loads(path.read_text(encoding='utf-8'))


def test_d113_plan_is_design_only_and_forbids_expensive_execution():
 plan=load(ROOT/'fases/05_experimentos/VLM/config/visual_signal_evaluation_d113_v1.json');assert plan['status']=='frozen_design_no_model_execution';assert plan['primary_safety_metric']=='false_pass_count'
 assert all(plan['constraints'][key] is False for key in plan['constraints'])
 assert plan['fixture']=={'views':50,'candidates':18,'role':'reused_development_single_reviewer','independent_validation':False}


def test_prediction_schema_distinguishes_pass_fail_abstain_error_and_not_implemented():
 schema=load(ROOT/'schemas/visual_signal_prediction_d113.schema.json');validator=Draft202012Validator(schema);identity=EvaluatorIdentity('test','1','fixture',('technical_quality',),None,None,None,None,'1'*64,None,'2'*64,'3'*64,False,True)
 values=[(DimensionOutcome('technical_quality','PASS','acceptable'),'cpu_baseline',None),(DimensionOutcome('technical_quality','FAIL','reject'),'cpu_baseline',None),(DimensionOutcome('technical_quality','ABSTAIN',None,'uncertain'),'cpu_baseline',None),(DimensionOutcome('technical_quality','ERROR',None,error_code='decode'),'cpu_baseline',None),(DimensionOutcome('technical_quality','NOT_IMPLEMENTED',None,'dimension_not_implemented'),'not_implemented',None)]
 for outcome,source,cache in values:validator.validate(build_prediction(candidate_id='c',image_id='i',image_sha256='a'*64,outcome=outcome,evaluator=identity,source=source,cache_entry_sha256=cache))


def test_cpu_baseline_report_is_frozen_and_shows_false_pass_limit():
 report=load(Path('/tmp/opencode/d113-visual-signal-design/cpu-baselines.json'));screen=report['technical_quality']['d110_cpu_warning_screen']
 assert report['status']=='completed_cpu_descriptive_no_model_execution';assert report['protocol']['models_run'] is False and report['protocol']['gpu_used'] is False
 assert report['technical_quality']['reference_counts']=={'positive':44,'negative':6,'unresolved':0}
 assert screen['decision_coverage']==1 and screen['false_pass_count']==6 and screen['unsafe_pass_rate']==.12
 assert report['unimplemented_dimensions']['stable_urban_relevance']=='no_automatic_evaluator_validated'
 assert report['unimplemented_dimensions']['cell_representativeness']=='no_automatic_evaluator_validated'


def test_quality_score_remains_descriptive_without_threshold():
 report=load(Path('/tmp/opencode/d113-visual-signal-design/cpu-baselines.json'));quality=report['mapillary_quality_score'];assert quality['status']=='descriptive_only_no_threshold';assert 'no_threshold_selected' in quality['limitations']


def test_d113_cpu_runner_has_no_model_or_network_imports():
 tree=ast.parse((ROOT/'fases/05_experimentos/VLM/scripts/evaluate_d113_cpu_signal_baselines.py').read_text());imports=set()
 for node in ast.walk(tree):
  if isinstance(node,ast.Import):imports.update(alias.name for alias in node.names)
  elif isinstance(node,ast.ImportFrom):imports.add(node.module or '')
 assert not any(name.startswith(('torch','transformers','requests','urllib','clip')) for name in imports)


def test_d112_release_and_historical_inputs_remain_hash_bound():
 report=load(Path('/tmp/opencode/d113-visual-signal-design/cpu-baselines.json'));assert report['inputs']['package_sha256']=='a9bb32f41844205f4434e9ed0dd820abe0927148d2f398fdf44d9bdf2694a78c';assert report['inputs']['phase1_sha256']=='f8f76c68090b5dcc295b803817bafb05b0b4e760b444b98a5432cdd86827eb84';assert report['inputs']['phase2_sha256']=='6430e0433a6eb69708b595774ad885d77b8c48d3a0866566b99e49729db9e86f'
