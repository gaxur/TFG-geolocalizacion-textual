import json
from pathlib import Path
import pytest
from research.dialoguevpr_visual_v9d import VisualV9dError
from importlib import import_module

dialoguevpr_visual_v9d_r4 = import_module("fases.05_experimentos.DialogueVPR.research.dialoguevpr_visual_v9d_r4")
assess_contrast = dialoguevpr_visual_v9d_r4.assess_contrast
build_request = dialoguevpr_visual_v9d_r4.build_request
filter_contrasts = dialoguevpr_visual_v9d_r4.filter_contrasts
schema = dialoguevpr_visual_v9d_r4.schema
validate = dialoguevpr_visual_v9d_r4.validate
CAT=Path('/tmp/opencode/dq-dev658-h27-v9d-r2-preparation-v1/contrast-catalogue.json')
def original():return json.loads(CAT.read_text())
def test_k1_is_ambiguous_because_properties_can_coexist():
 assessment=assess_contrast(original()['contrasts'][0]);assert assessment['status']=='AMBIGUOUS_COEXISTENCE' and assessment['mutually_exclusive_practical'] is False
 assert filter_contrasts(original())['contrasts']==[]
def test_flat_schema_requires_every_field_and_has_no_union():
 s=schema(['K1']);assert set(s['required'])=={'action','reason','contrast_ref','alternative_A','alternative_B','neutral_answer','public_question'} and 'oneOf' not in s
def test_flat_ask_and_terminals_invariants():
 catalogue=original();req=build_request(catalogue=catalogue,original_description='Veo edificios.');ask={'action':'ASK','reason':'NONE','contrast_ref':'K1','alternative_A':'Fachadas en un frente continuo','alternative_B':'Edificio situado en una esquina','neutral_answer':'No puedo determinarlo','public_question':'¿Fachadas en un frente continuo o edificio situado en una esquina?'};assert validate(ask,request=req,original_description='Veo edificios.')['status']=='eligible_for_perceptual_review'
 for terminal in ({'action':'STOP','reason':'NO_RELIABLE_NOVEL_VISUAL_CONTRAST','contrast_ref':'NONE','alternative_A':'','alternative_B':'','neutral_answer':'NONE','public_question':''},{'action':'ABSTAIN','reason':'EVIDENCE_AMBIGUOUS','contrast_ref':'NONE','alternative_A':'','alternative_B':'','neutral_answer':'NONE','public_question':''}):assert validate(terminal,request=req,original_description='')['status']=='valid_terminal'
def test_incomplete_ask_rejected_by_schema():
 req=build_request(catalogue=original(),original_description='')
 with pytest.raises(VisualV9dError) as e:validate({'action':'ASK','reason':'NONE'},request=req,original_description='')
 assert any(x.startswith('schema:') for x in e.value.reasons)
def test_no_campaign_request_when_reviewed_catalogue_empty():assert filter_contrasts(original())['contrasts']==[]
