import json
from pathlib import Path
from scripts.validate_dq_dev611_result import validate
W=Path('/tmp/opencode/dq-dev611-h26-visual-run-v1/worker');A=json.loads(Path('/tmp/opencode/dq-dev611-h26-visual-pilot-v1/aliases.json').read_text());S=json.loads(Path('/tmp/opencode/dq-dev611-h26-visual-pilot-v1/decision-schema.json').read_text())
def test_real_output_is_grounded_but_semantically_incoherent_and_freezes():
 d=validate(json.loads((W/'raw-output.json').read_text()),json.loads((W/'failure.json').read_text()),A,S);assert d['checks']['json_schema_v5'] and d['checks']['nested_grounding_v3'] and d['checks']['text_integrity'];assert not d['checks']['natural_language_no_leaks'] and not d['checks']['question_type_consistent'] and not d['checks']['scope_semantics_consistent'] and not d['checks']['comparison_neutral_when_applicable'];assert d['h26_further_automatic_adjustment_recommended'] is False and d['question_publishable'] is False
def test_consistent_single_observation_would_pass():
 raw=json.loads((W/'raw-output.json').read_text());p=json.loads(raw['raw_output']);p['question_type']='object_presence';p['question_scope']='single_candidate_observation';p['justification']='La pregunta contrasta la presencia de un elemento que puede distinguir ambos entornos.';raw['raw_output']=json.dumps(p,ensure_ascii=False);d=validate(raw,{'raw_output_preserved':True},A,S);assert d['status']=='ASK_READY_FOR_HUMAN_REVIEW' and not d['blocking_reasons']
