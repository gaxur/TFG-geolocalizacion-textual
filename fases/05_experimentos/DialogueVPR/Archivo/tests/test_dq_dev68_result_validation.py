import json
from pathlib import Path
from scripts.validate_dq_dev68_result import validate
ROOT=Path('/tmp/opencode/dq-dev68-h26-visual-run-v1/worker');ALIASES=json.loads(Path('/tmp/opencode/dq-dev68-h26-visual-pilot-v1/aliases.json').read_text());SCHEMA=json.loads(Path('/tmp/opencode/dq-dev68-h26-visual-pilot-v1/decision-schema.json').read_text())
def test_real_output_question_passes_but_justification_and_osm_block():
 doc=validate(json.loads((ROOT/'raw-output.json').read_text()),ALIASES,SCHEMA,json.loads((ROOT/'failure.json').read_text()));assert doc['checks']['question_semantic_safety'] is True and doc['checks']['candidate_image_grounding'] is True;assert doc['checks']['justification_semantic_safety'] is False and doc['checks']['osm_grounding'] is False;assert set(doc['observations']['invalid_osm_refs'])=={'O5','O6','O7','O8'};assert doc['question_publishable'] is False
def test_clean_grounded_payload_would_pass():
 raw=json.loads((ROOT/'raw-output.json').read_text());payload=json.loads(raw['raw_output']);payload['justification']='La fachada y los balcones permiten distinguir las alternativas.';payload['osm_evidence']=['O1','O2','O3','O4'];raw['raw_output']=json.dumps(payload,ensure_ascii=False);doc=validate(raw,ALIASES,SCHEMA,{'raw_output_preserved':True});assert doc['status']=='ASK_READY_FOR_HUMAN_REVIEW' and not doc['blocking_reasons']
