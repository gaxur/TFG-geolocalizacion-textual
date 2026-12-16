import hashlib
from pathlib import Path
import pytest
from research.dialoguevpr_visual_direct_v1 import DirectVisualError,build_request,review_schema,schema,validate
def ask():return {'action':'ASK','reason':'NONE','candidate_group_A':'C1','candidate_group_B':'C2','image_A':'I1','image_B':'I2','evidence_A':'El tramo inmediato está cubierto por una estructura','evidence_B':'El tramo inmediato está al aire libre','same_referent':'observer_space','practical_exclusivity':'MUTUALLY_EXCLUSIVE','permanent_A':'YES','permanent_B':'YES','perspective_A':'INDEPENDENT','perspective_B':'INDEPENDENT','alternative_A':'El tramo está cubierto','alternative_B':'El tramo está al aire libre','neutral_answer':'No puedo determinarlo','public_question':'¿El tramo está cubierto o el tramo está al aire libre?'}
def request():return build_request(description_original='Veo una calle peatonal con edificios.',history=[])
def test_valid_direct_ask_and_review_gate():
 result=validate(ask(),request=request(),description_original='Veo una calle peatonal con edificios.');assert result['status']=='contract_valid_grounding_pending_pixel_review' and result['perceptual_review_required'] is True
 assert set(review_schema()['required'])=={'reviewer','evidence_A_grounded','evidence_B_grounded','same_referent','practically_exclusive','observable_by_user','question_clear','decision','notes_es'}
@pytest.mark.parametrize('mutate,reason',[
 (lambda p:p.update(image_A='I2'),'grounding:image_candidate_mismatch'),
 (lambda p:p.update(evidence_A='No hay cubierta'),'grounding:evidence_A_absence'),
 (lambda p:p.update(practical_exclusivity='MAY_COEXIST'),'discrimination:not_exclusive'),
 (lambda p:p.update(same_referent='NONE'),'discrimination:referent_missing'),
 (lambda p:p.update(public_question='¿En la imagen el tramo está cubierto o el tramo está al aire libre?'),'question:proxy_or_internal'),
 (lambda p:p.update(alternative_B='Espacio abierto'),'grounding:alternative_B_mismatch'),
])
def test_direct_rejections(mutate,reason):
 payload=ask();mutate(payload)
 with pytest.raises(DirectVisualError) as error:validate(payload,request=request(),description_original='Veo una calle peatonal con edificios.')
 assert reason in error.value.reasons
def test_redundant_question_and_terminal_invariants():
 with pytest.raises(DirectVisualError) as error:validate(ask(),request=request(),description_original='El tramo está cubierto y el tramo está al aire libre.')
 assert 'question:target_already_known' in error.value.reasons
 terminal={'action':'STOP','reason':'NO_RELIABLE_POSITIVE_DIFFERENCE','candidate_group_A':'NONE','candidate_group_B':'NONE','image_A':'NONE','image_B':'NONE','evidence_A':'','evidence_B':'','same_referent':'NONE','practical_exclusivity':'NONE','permanent_A':'NONE','permanent_B':'NONE','perspective_A':'NONE','perspective_B':'NONE','alternative_A':'','alternative_B':'','neutral_answer':'NONE','public_question':''};assert validate(terminal,request=request(),description_original='')['status']=='valid_terminal'
def test_no_templates_and_prior_variants_unchanged():
 root=Path(__file__).resolve().parents[4];source=(root/'research/dialoguevpr_visual_direct_v1.py').read_text();assert 'QUESTIONS' not in source and '.format(' not in source
 expected={'fases/05_experimentos/DialogueVPR/research/dialoguevpr_visual_v9d_r4.py':'6b86c9f3f46633769e5b6663023f1cc79c8ef9bf597e35fee8da28f39e074bc0','research/dialoguevpr_visual_v9d.py':'62ffcb4e265510ebe7db6a40f989a1530de38552025524a44731d77540a21bb4'}
 for path,value in expected.items():assert hashlib.sha256((root/path).read_bytes()).hexdigest()==value
