import json
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from research.dialoguevpr_visual_comparative_v5 import decision_schema_v5
from research.dialoguevpr_visual_worker_v6 import process_raw_output_v6
P=Path('/tmp/opencode/dq-dev610-h26-visual-pilot-v1');A=json.loads((P/'aliases.json').read_text());C=json.loads((P/'context.json').read_text());S=decision_schema_v5(A);I={'profile_sha256':'a'*64,'authorization_sha256':'b'*64,'request_id':'r'};M={'model_id':'fixture','revision':'x','real_model_inference':False}
def ask():return {'action':'ASK','question':'¿Ves algún edificio con fachada curva?','question_type':'object_presence','question_scope':'single_candidate_observation','relation_candidate':None,'selected_evidence':[{'candidate':'C1','image':'I1','osm_evidence':['O1']},{'candidate':'C4','image':'I4','osm_evidence':['O9']}],'justification':'La pregunta contrasta un rasgo que puede distinguir ambos entornos.'}
def test_valid_ask_and_stop_publish_raw(tmp_path):
 p=ask();d=process_raw_output_v6(output_root=tmp_path,raw=json.dumps(p),output_tokens=90,maximum_new_tokens=512,reason='stop_token',identity=I,schema=S,context=C,aliases=A,model=M);assert d['status']=='ask' and d['question_scope']=='single_candidate_observation' and d['relation_candidate_ref'] is None and (tmp_path/'raw-output.json').is_file()
 stop={'action':'STOP','reason':'NO_SAFE_DISCRIMINATIVE_FEATURE','justification':'No existe una pregunta suficientemente fundamentada.'};assert process_raw_output_v6(output_root=tmp_path/'s',raw=json.dumps(stop),output_tokens=20,maximum_new_tokens=512,reason='stop_token',identity=I,schema=S,context=C,aliases=A,model=M)['status']=='abstained'
def test_invalid_comparison_preserves_raw_without_response(tmp_path):
 p=ask();p.update(question='¿Ves una fachada curva frente a un edificio anaranjado, ambas o ninguna?',question_type='spatial_relation',question_scope='alternative_comparison')
 with pytest.raises(Exception):process_raw_output_v6(output_root=tmp_path,raw=json.dumps(p),output_tokens=90,maximum_new_tokens=512,reason='stop_token',identity=I,schema=S,context=C,aliases=A,model=M)
 assert (tmp_path/'raw-output.json').is_file() and not (tmp_path/'response.json').exists()
def test_historical_raws_do_not_satisfy_v5_schema():
 for stage in ('67','68','69','610'):
  root=f'/tmp/opencode/dq-dev{stage}-h26-visual-run-v1/worker/raw-output.json';payload=json.loads(json.loads(Path(root).read_text())['raw_output']);assert list(Draft202012Validator(S).iter_errors(payload))
