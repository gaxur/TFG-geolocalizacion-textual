import itertools,json
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from research.automatic_quality_contract_d114 import DEFECTS,AutomaticQualityContractError,derive_quality_outcome,load_schema,parse_observation,process_raw_observation,quality_observation_prompt
from research.automatic_quality_worker_d114 import process_quality_generation
from research.visual_signal_infrastructure_d1131 import EvaluatorIdentity,validate_outcome
ROOT=Path(__file__).resolve().parents[4];SCHEMA=load_schema(ROOT/'schemas/automatic_quality_observation_d114.schema.json')
def compact(value):return json.dumps(value,separators=(',',':'))
@pytest.mark.parametrize('value,decision',[
 ({'defects':[],'severity':'NONE','observability':'FULL'},'PASS'),
 ({'defects':[],'severity':'NONE','observability':'PARTIAL'},'ABSTAIN'),
 ({'defects':[],'severity':'UNKNOWN','observability':'UNKNOWN'},'ABSTAIN'),
 ({'defects':['LOW_CONTRAST'],'severity':'LIMITED','observability':'FULL'},'ABSTAIN'),
 ({'defects':['BLUR'],'severity':'UNKNOWN','observability':'UNKNOWN'},'ABSTAIN'),
 ({'defects':['BLUR'],'severity':'SEVERE','observability':'PARTIAL'},'FAIL'),
 ({'defects':['OBSTRUCTED_LENS'],'severity':'SEVERE','observability':'NONE'},'FAIL')])
def test_valid_examples_map_deterministically(value,decision):
 parsed=parse_observation(compact(value),SCHEMA);outcome=derive_quality_outcome(parsed);assert outcome.decision==decision;validate_outcome(outcome.as_dict())
@pytest.mark.parametrize('value',[
 {'defects':['BLUR'],'severity':'NONE','observability':'FULL'},
 {'defects':[],'severity':'LIMITED','observability':'FULL'},
 {'defects':[],'severity':'SEVERE','observability':'NONE'},
 {'defects':[],'severity':'NONE','observability':'NONE'},
 {'defects':['BLUR','BLUR'],'severity':'LIMITED','observability':'FULL'},
 {'defects':['UNKNOWN'],'severity':'LIMITED','observability':'FULL'},
 {'defects':[],'severity':'NONE','observability':'FULL','decision':'PASS'}])
def test_invalid_combinations_are_error_without_repair(value):
 with pytest.raises(AutomaticQualityContractError) as error:parse_observation(compact(value),SCHEMA)
 assert error.value.code=='json_schema_error'
 observation,outcome=process_raw_observation(compact(value),SCHEMA);assert observation is None and outcome.decision=='ERROR' and outcome.error_code=='json_schema_error'
def test_strict_json_and_termination_fail_closed():
 good=compact({'defects':[],'severity':'NONE','observability':'FULL'})
 for raw,reason in [(' '+good,'strict_json_error'),('```json\n'+good+'\n```','strict_json_error'),(good+' trailing','strict_json_error'),('{','strict_json_error')]:
  assert process_raw_observation(raw,SCHEMA)[1].error_code==reason
 assert process_raw_observation(good,SCHEMA,termination_reason='max_new_tokens')[1].error_code=='max_tokens_termination'
def test_defect_order_does_not_change_normalized_mapping():
 a=parse_observation(compact({'defects':['BLUR','LOW_CONTRAST'],'severity':'LIMITED','observability':'FULL'}),SCHEMA);b=parse_observation(compact({'defects':['LOW_CONTRAST','BLUR'],'severity':'LIMITED','observability':'FULL'}),SCHEMA);assert a==b and derive_quality_outcome(a)==derive_quality_outcome(b)
def test_exactly_one_pass_path():
 passed=[]
 subsets=[()] + [(d,) for d in DEFECTS]
 for defects,severity,obs in itertools.product(subsets,('NONE','LIMITED','SEVERE','UNKNOWN'),('FULL','PARTIAL','NONE','UNKNOWN')):
  value={'defects':list(defects),'severity':severity,'observability':obs}
  if not list(Draft202012Validator(SCHEMA).iter_errors(value)) and derive_quality_outcome(value).decision=='PASS':passed.append(value)
 assert passed==[{'defects':[],'severity':'NONE','observability':'FULL'}]
def test_prompt_forbids_context_and_model_decision():
 prompt=quality_observation_prompt();assert 'No emitas una decisión' in prompt;assert all(word in prompt for word in ('descripción','candidato','coordenadas','geometría','ranking','score','ground truth'))
def test_cpu_validation_artifact_meets_token_gate():
 path=Path('/tmp/opencode/d114-quality-contract-cpu-release/validation.json')
 if not path.exists():pytest.skip('validación D114 local no materializada')
 report=json.loads(path.read_text());summary=report['summary'];assert summary['valid']==summary['xgrammar_completed'];assert summary['adversarial_errors']==len(report['adversarial']);assert summary['maximum_valid_tokens']<=56 and summary['token_reserve']>=40
def test_d1132_frozen_artifacts_are_not_inputs_to_d114_mapping():
 assert 'd1132' not in quality_observation_prompt().casefold()
def evaluator():return EvaluatorIdentity('d114-fixture','1.0','cpu-double',('technical_quality',),None,None,None,None,'1'*64,None,'2'*64,'3'*64,False,True)
def test_worker_valid_pass_preserves_raw_observation_prediction_and_commit(tmp_path):
 raw=compact({'defects':[],'severity':'NONE','observability':'FULL'});result=process_quality_generation(raw=raw,output_tokens=15,max_new_tokens=96,termination_reason='eos',decoder_metrics={'calls':15},candidate_id='c',image_id='i',image_sha256='a'*64,schema=SCHEMA,evaluator=evaluator(),output_root=tmp_path)
 assert result['outcome']['decision']=='PASS' and (tmp_path/'observation.json').exists();commit=json.loads((tmp_path/'commit.json').read_text());assert commit['decision']=='PASS' and commit['automatic_retry'] is False
 diagnostic=json.loads((tmp_path/'diagnostic.json').read_text());assert diagnostic['raw_output']==raw and diagnostic['validation']['host_mapping'] is True
def test_worker_invalid_output_commits_error_without_observation_or_repair(tmp_path):
 raw=compact({'defects':['BLUR'],'severity':'NONE','observability':'FULL'});result=process_quality_generation(raw=raw,output_tokens=20,max_new_tokens=96,termination_reason='eos',decoder_metrics={},candidate_id='c',image_id='i',image_sha256='a'*64,schema=SCHEMA,evaluator=evaluator(),output_root=tmp_path)
 assert result['outcome']=={'dimension':'technical_quality','decision':'ERROR','predicted_label':None,'abstention_reason':None,'error_code':'json_schema_error'};assert not (tmp_path/'observation.json').exists();assert json.loads((tmp_path/'diagnostic.json').read_text())['raw_output']==raw
def test_worker_max_tokens_is_error_and_never_retry(tmp_path):
 raw=compact({'defects':[],'severity':'NONE','observability':'FULL'});result=process_quality_generation(raw=raw,output_tokens=96,max_new_tokens=96,termination_reason='max_new_tokens',decoder_metrics={},candidate_id='c',image_id='i',image_sha256='a'*64,schema=SCHEMA,evaluator=evaluator(),output_root=tmp_path);assert result['outcome']['decision']=='ERROR' and result['outcome']['error_code']=='max_tokens_termination';assert result['commit']['automatic_retry'] is False
def test_worker_rejects_used_output_root(tmp_path):
 (tmp_path/'diagnostic.json').write_text('{}')
 with pytest.raises(ValueError,match='usado'):process_quality_generation(raw='{}',output_tokens=1,max_new_tokens=96,termination_reason='eos',decoder_metrics={},candidate_id='c',image_id='i',image_sha256='a'*64,schema=SCHEMA,evaluator=evaluator(),output_root=tmp_path)
