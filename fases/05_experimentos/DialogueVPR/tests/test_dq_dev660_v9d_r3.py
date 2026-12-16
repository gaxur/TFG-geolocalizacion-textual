import json
from pathlib import Path
import pytest
from research.dialoguevpr_visual_v9d import VisualV9dError
from research.dialoguevpr_visual_v9d_r3 import build_request,generation_schema,validate
CAT=Path('/tmp/opencode/dq-dev658-h27-v9d-r2-preparation-v1/contrast-catalogue.json')
def payload():return {'action':'ASK','contrast_ref':'K1','alternative_A':'Fachadas en un frente continuo','alternative_B':'Edificio situado en una esquina','neutral_answer':'No puedo determinarlo','public_question':'¿Fachadas en un frente continuo o edificio situado en una esquina?','reasoning_summary':'Contraste arquitectónico observable.'}
def request():return build_request(catalogue=json.loads(CAT.read_text()),original_description='Veo edificios.',history=[])
def test_declarative_alternatives_and_literal_question_pass():assert validate(payload(),request=request(),original_description='Veo edificios.',history=[])['status']=='eligible_for_perceptual_review'
@pytest.mark.parametrize('field,value',[('alternative_A','¿Fachada continua?'),('alternative_B','Edificio en esquina?')])
def test_interrogative_alternatives_rejected_by_schema(field,value):
 p=payload();p[field]=value
 with pytest.raises(VisualV9dError) as error:validate(p,request=request(),original_description='Veo edificios.',history=[])
 assert any(x.startswith('schema:') for x in error.value.reasons)
def test_literal_and_semantic_gates_remain():
 p=payload();p['public_question']='¿Fachada continua o edificio en esquina?'
 with pytest.raises(VisualV9dError) as error:validate(p,request=request(),original_description='Veo edificios.',history=[])
 assert 'question:alternative_A_not_literal' in error.value.reasons
 p=payload();p['alternative_A']='La calle asciende'
 with pytest.raises(VisualV9dError) as error:validate(p,request=request(),original_description='Veo edificios.',history=[])
 assert 'grounding:alternative_A_mismatch' in error.value.reasons
def test_stop_and_abstain_pass_and_no_templates_exist():
 for p in ({'action':'STOP','reason':'NO_RELIABLE_NOVEL_VISUAL_CONTRAST'},{'action':'ABSTAIN','reason':'EVIDENCE_AMBIGUOUS'}):assert validate(p,request=request(),original_description='',history=[])['status']=='valid_terminal'
 source=(Path(__file__).resolve().parents[4]/'research/dialoguevpr_visual_v9d_r3.py').read_text();assert 'QUESTIONS' not in source and '.format(' not in source and "'question_templates_used':False" in source
