import hashlib
from pathlib import Path
import pytest
from research.dialoguevpr_visual_direct_v2 import DirectV2Error,build_request,review_schema,similarity,validate
def ask():return {'action':'ASK','reason':'NONE','candidate_A':'C1','candidate_B':'C2','image_A':'I1','image_B':'I2','evidence_A':'Un pasaje cubierto rodea el tramo inmediato','evidence_B':'Un corredor abierto recorre el tramo inmediato','visual_difference':'Cubierta estructural frente a espacio al aire libre','alternative_A':'El tramo está cubierto','alternative_B':'El tramo está al aire libre','neutral_answer':'No puedo determinarlo','public_question':'¿El tramo está cubierto o el tramo está al aire libre?'}
def test_prompt_excludes_description_and_request_marks_host_only_novelty():
 r=build_request();assert 'Descripción' not in r['prompt'] and r['constraints']['description_sent_to_model'] is False and r['constraints']['history_sent_to_model'] is False
def test_valid_ask_pending_pixel_semantics():
 result=validate(ask(),request=build_request(),description_original='Veo edificios.');assert result['status']=='contract_valid_semantic_distinction_pending_pixel_review' and result['semantic_distinction_pending_pixel_review'] is True
 assert {'difference_real','practically_exclusive','same_referent','perspective_safe'}<=set(review_schema()['required'])
@pytest.mark.parametrize('mutate,reason',[
 (lambda p:p.update(evidence_B=p['evidence_A']),'discrimination:identical_evidence'),
 (lambda p:p.update(evidence_B='El tramo inmediato está rodeado por un pasaje cubierto'),'discrimination:paraphrased_evidence'),
 (lambda p:p.update(alternative_B=p['alternative_A']),'discrimination:identical_alternatives'),
 (lambda p:p.update(alternative_B='El tramo permanece cubierto'),'discrimination:equivalent_alternatives'),
 (lambda p:p.update(evidence_A='No hay cubierta'),'grounding:evidence_A_absence'),
 (lambda p:p.update(visual_difference='No hay cubierta en I2'),'discrimination:difference_uses_absence'),
 (lambda p:p.update(public_question='¿El tramo está cubierto? ¿El tramo está al aire libre?'),'question:not_single_complete'),
])
def test_failure_modes(mutate,reason):
 p=ask();mutate(p)
 with pytest.raises(DirectV2Error) as e:validate(p,request=build_request(),description_original='Veo edificios.')
 assert reason in e.value.reasons
def test_copy_of_known_description_rejected_and_terminal_valid():
 p=ask();desc=p['evidence_A']+' '+p['evidence_B']
 with pytest.raises(DirectV2Error) as e:validate(p,request=build_request(),description_original=desc)
 assert 'question:copied_known_description' in e.value.reasons
 terminal={'action':'ABSTAIN','reason':'GROUNDING_UNVERIFIABLE','candidate_A':'NONE','candidate_B':'NONE','image_A':'NONE','image_B':'NONE','evidence_A':'','evidence_B':'','visual_difference':'','alternative_A':'','alternative_B':'','neutral_answer':'NONE','public_question':''};assert validate(terminal,request=build_request(),description_original='')['status']=='valid_terminal'
def test_no_templates_and_direct_v1_unchanged():
 root=Path(__file__).resolve().parents[1];source=(root/'research/dialoguevpr_visual_direct_v2.py').read_text();assert 'QUESTIONS' not in source and '.format(' not in source
 assert hashlib.sha256((root/'research/dialoguevpr_visual_direct_v1.py').read_bytes()).hexdigest()=='4dce5ad352122afdef9a3240f5450d0acda55dd768a232dc8e63797851d2bc30'
