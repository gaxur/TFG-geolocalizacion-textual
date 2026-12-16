import copy,json
from pathlib import Path
from scripts.validate_dq_dev610_result import validate
RUN=Path('/tmp/opencode/dq-dev610-h26-visual-run-v1/worker');ALIASES=json.loads(Path('/tmp/opencode/dq-dev610-h26-visual-pilot-v1/aliases.json').read_text());SCHEMA=json.loads(Path('/tmp/opencode/dq-dev610-h26-visual-pilot-v1/decision-schema.json').read_text())
def docs():return [json.loads((RUN/name).read_text()) for name in ('raw-output.json','response.json','commit.json')]
def test_real_output_is_lossless_but_cross_candidate_spatial_question_blocks():
 doc=validate(*docs(),ALIASES,SCHEMA);assert doc['checks']['json_schema_v4'] and doc['checks']['grounding_v3'] and doc['checks']['direct_v3_materialization'] and doc['checks']['lossless_projection'] and doc['checks']['text_integrity'];assert not doc['checks']['question_type_consistent'] and not doc['checks']['no_cross_candidate_spatial_relation'] and not doc['checks']['comparative_allows_neutral_answer'];assert doc['question_publishable'] is False
def test_nonspatial_presence_question_would_pass():
 raw,response,commit=docs();payload=json.loads(raw['raw_output']);payload['question']='¿Ves algún edificio con fachada curva y balcones negros?';payload['question_type']='object_presence';raw['raw_output']=json.dumps(payload,ensure_ascii=False);response=copy.deepcopy(response);response['decision']['question_core']=payload['question'];response['decision']['question_type']='object_presence';doc=validate(raw,response,commit,ALIASES,SCHEMA);assert doc['status']=='ASK_READY_FOR_HUMAN_REVIEW' and not doc['blocking_reasons']
