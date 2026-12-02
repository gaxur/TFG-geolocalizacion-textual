import json
from pathlib import Path
import pytest
from research.dialoguevpr_visual_v9d import VisualV9dError
from research.dialoguevpr_visual_v9d_r2 import build_contrast_catalogue,build_request,materialize,validate
ROOT=Path(__file__).resolve().parents[1];EVIDENCE=Path('/tmp/opencode/dq-dev657-h27-v9d-run-v1/worker/evidence-catalogue.json')
def catalogue(description=''):
 return build_contrast_catalogue(evidence_catalogue=json.loads(EVIDENCE.read_text()),original_description=description)
def ask(ref='K1',contrast=None):
 contrast=contrast or catalogue()['contrasts'][0];labels={'corner_building':'Hay un edificio en esquina','continuous_frontage':'Las fachadas forman un frente continuo'};a,b=labels[contrast['value_A']],labels[contrast['value_B']];return {'action':'ASK','contrast_ref':ref,'alternative_A':a,'alternative_B':b,'neutral_answer':'No puedo determinarlo','public_question':f'¿{a} o {b.casefold()}?','reasoning_summary':'La configuración arquitectónica separa los grupos.'}
def test_real_h27_catalogue_contains_only_admissible_architectural_contrast():
 d=catalogue();assert len(d['contrasts'])==1;row=d['contrasts'][0];assert row['family']=='building_configuration' and {row['value_A'],row['value_B']}=={'corner_building','continuous_frontage'}
 assert not set(row['candidate_aliases_A'])&set(row['candidate_aliases_B']);groups={row['value_A']:(row['candidate_aliases_A'],row['evidence_refs_A']),row['value_B']:(row['candidate_aliases_B'],row['evidence_refs_B'])};assert groups['corner_building']==(['C1','C3'],['E2','E4']) and groups['continuous_frontage']==(['C2'],['E6'])
def test_level_vs_level_and_overlapping_groups_are_not_contrasts():
 d=catalogue();assert all(not (x['value_A']==x['value_B']=='level') for x in d['contrasts']);assert all(not set(x['candidate_aliases_A'])&set(x['candidate_aliases_B']) for x in d['contrasts'])
def test_qwen_selects_contrast_and_writes_question_while_host_derives_groups():
 d=catalogue();contrast=d['contrasts'][0];payload=ask(contrast['contrast_ref'],contrast);req=build_request(catalogue=d,original_description='',history=[]);checked=validate(payload,request=req,original_description='',history=[]);decision=materialize(payload,checked,{'model_id':'fixture'})
 assert decision['question_origin']=='qwen3_vl_visual_v9d_r2_contrast_ref';assert set(decision['candidate_groups']['A'])|set(decision['candidate_groups']['B'])=={'C1','C2','C3'}
 assert sorted(x['evidence_ref'] for x in decision['selected_evidence'])==['E2','E4','E6']
 assert 'groups' not in ask() and 'selected_evidence' not in ask()
@pytest.mark.parametrize('payload,reason',[
 ({**ask(),'contrast_ref':'K9'},'schema:'),
 ({**ask(),'alternative_A':'La calle tiene pendiente'},'grounding:alternative_A_mismatch'),
 ({**ask(),'public_question':'¿En la imagen hay un edificio en esquina o las fachadas forman un frente continuo?'},'question:internal_or_proxy_reference'),
 ({**ask(),'public_question':'¿Hay un edificio en esquina o frente continuo?'},'question:alternative_A_not_literal'),
])
def test_invalid_ref_semantics_proxy_and_literal_fail_separately(payload,reason):
 req=build_request(catalogue=catalogue(),original_description='',history=[])
 with pytest.raises(VisualV9dError) as error:validate(payload,request=req,original_description='',history=[])
 assert any(x.startswith(reason) if reason.endswith(':') else x==reason for x in error.value.reasons)
def test_redundant_contrast_is_removed_before_generation():
 assert catalogue('Veo un edificio en esquina.')['contrasts']==[]
def test_stop_and_abstain_are_valid_model_choices():
 req=build_request(catalogue=catalogue(),original_description='',history=[])
 for payload in ({'action':'STOP','reason':'NO_RELIABLE_NOVEL_VISUAL_CONTRAST'},{'action':'ABSTAIN','reason':'EVIDENCE_AMBIGUOUS'}):assert validate(payload,request=req,original_description='',history=[])['status']=='valid_terminal'
def test_v9d_r2_has_no_question_templates_and_v9d_is_unchanged():
 source=(ROOT/'research/dialoguevpr_visual_v9d_r2.py').read_text();assert 'QUESTIONS' not in source and 'public_question' in source
 import hashlib;assert hashlib.sha256((ROOT/'research/dialoguevpr_visual_v9d.py').read_bytes()).hexdigest()=='62ffcb4e265510ebe7db6a40f989a1530de38552025524a44731d77540a21bb4'
