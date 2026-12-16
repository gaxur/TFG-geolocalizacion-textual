import hashlib,json,subprocess,sys
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from importlib import import_module

analysis = import_module("fases.05_experimentos.DialogueVPR.Analisis.dialogue_visual_grounding_d1071")
GroundingReviewError = analysis.GroundingReviewError
validate_review = analysis.validate_review

ROOT=Path(__file__).resolve().parents[4]
PARENT_HASHES={'manifest.json':'9623ee005150da0806293a5bc572daf51b873b58a78bda0c5e75d59ff46be9eb','validation.json':'9c3ee3695a76f131e9c10c59351e9d43521d2fe9668437a38231d9fa8b204231','review.json':'b5119f2b00bd059e30cbad40fc6f7e285bebbf47706804833d7174bb8cf3b9e4'}
def package():return {'package_id':'p','parent':{'package_id':'old'}}
def row(ref,state,reliability='sufficient',spatial='supported',signature=None,absence=False,relation='junto al bordillo',contradiction=None):return {'image_ref':ref,'candidate_slot':'C1' if ref=='I1' else 'C2','evidence_state':state,'reliability':reliability,'absence_claimed':absence,'spatial_answerability':spatial,'observed_relation':relation if spatial=='supported' else None,'feature_signature':signature,'contradiction_description':contradiction,'occlusion_notes':None,'notes_es':'revisión fixture'}
def review(rows,basis,discrimination='supported',question_type='presence_absence',answerability='yes',presupposition='pass',sufficiency='sufficient',decision='accept_transformed'):
 return {'schema_version':'1.0','contract_version':'dialogue-visual-grounding-human-review-d1071-v1','review_id':'r','package_id':'p','parent_package_id':'old','status':'reviewed','reviewer_pseudonym':'human-a','reviewed_at_utc':'2026-11-17T11:00:00Z','blindness':{'ground_truth_visible':False,'ranking_scores_visible':False,'candidate_real_ids_visible':False,'other_review_visible':False},'source_core':'¿Dónde está el paso?','proposed_question':'¿Dónde está el paso?','question_type':question_type,'image_reviews':rows,'candidate_discrimination':discrimination,'discrimination_basis':basis,'evidence_sufficiency':sufficiency,'user_answerable_in_situ':answerability,'presupposition_safe':presupposition,'decision':decision,'reason_codes':[],'justification_es':'Justificación humana suficiente.','ground_truth_used':False}

def test_presence_vs_verified_absence_can_discriminate():
 doc=review([row('I1','visible'),row('I2','verified_absent',absence=True,spatial='unsupported',relation=None)],'presence_vs_verified_absence');assert validate_review(doc,package())['decision']=='accept_transformed'

@pytest.mark.parametrize('state',('unverifiable','occluded'))
def test_unverifiable_or_occluded_is_never_absence(state):
 doc=review([row('I1','visible'),row('I2',state,reliability='limited',spatial='unverifiable',relation=None)],'presence_vs_verified_absence')
 with pytest.raises(GroundingReviewError):validate_review(doc,package())
 doc['image_reviews'][1]['absence_claimed']=True
 with pytest.raises(GroundingReviewError):validate_review(doc,package())

def test_shared_object_does_not_imply_discrimination():
 rows=[row('I1','visible',signature='crosswalk'),row('I2','visible',signature='crosswalk')];doc=review(rows,'shared_evidence_not_discriminative',discrimination='unsupported',decision='reject',sufficiency='insufficient');assert validate_review(doc,package())['decision']=='reject'
 bad=review(rows,'none',discrimination='supported')
 with pytest.raises(GroundingReviewError):validate_review(bad,package())

def test_different_spatial_relation_can_discriminate_visible_evidence():
 rows=[row('I1','visible',signature='crosswalk',relation='delante de la cámara'),row('I2','visible',signature='crosswalk',relation='a la derecha')];doc=review(rows,'different_spatial_relation',question_type='spatial_location');assert validate_review(doc,package())['decision']=='accept_transformed'

def test_spatial_question_not_answerable_in_situ_is_rejected():
 rows=[row('I1','visible',relation='en la imagen'),row('I2','visible',relation='en la imagen')];doc=review(rows,'different_spatial_relation',question_type='spatial_location',answerability='no',decision='reject',discrimination='supported');assert validate_review(doc,package())['decision']=='reject'
 doc['decision']='accept_transformed'
 with pytest.raises(GroundingReviewError):validate_review(doc,package())

def test_contradiction_requires_sufficient_reliability():
 good=review([row('I1','contradictory',contradiction='señal incompatible'),row('I2','visible')],'reliable_contradiction');assert validate_review(good,package())['decision']=='accept_transformed'
 bad=review([row('I1','contradictory',reliability='limited',contradiction='duda'),row('I2','visible')],'reliable_contradiction')
 with pytest.raises(GroundingReviewError):validate_review(bad,package())

def test_pending_cannot_be_omitted_or_promoted():
 pending={'package_id':'p','parent_package_id':'old','status':'pending','reviewer_pseudonym':None,'reviewed_at_utc':None,'decision':'pending','ground_truth_used':False,'blindness':{'ground_truth_visible':False,'ranking_scores_visible':False,'candidate_real_ids_visible':False,'other_review_visible':False}};assert validate_review(pending,package())['status']=='pending';pending['decision']='accept'
 with pytest.raises(GroundingReviewError):validate_review(pending,package())

def test_historical_d107_hashes_are_unchanged():
 root=Path('/tmp/opencode/d107-grounding-review-d1061-v1')
 for name,digest in PARENT_HASHES.items():assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest

def test_prepare_d1071_package_is_pending_and_derivative(tmp_path):
 parent=Path('/tmp/opencode/d107-grounding-review-d1061-v1')
 if not parent.is_dir():pytest.skip('parent D107 ausente')
 subprocess.run([sys.executable,'-m', 'fases.05_experimentos.DialogueVPR.scripts.prepare_d1071_grounding_review','--parent-root',str(parent),'--output-root',str(tmp_path)],cwd=ROOT,check=True,capture_output=True,text=True);manifest=json.loads((tmp_path/'manifest.json').read_text());review_doc=json.loads((tmp_path/'review.json').read_text());assert manifest['status']=='pending_human_review';assert manifest['parent']['historical_artifacts_modified'] is False;assert review_doc['status']=='pending' and review_doc['question_type']=='pending';assert review_doc['ground_truth_used'] is False
 Draft202012Validator(json.loads((ROOT/'schemas/dialogue_visual_grounding_package_d1071.schema.json').read_text())).validate(manifest);Draft202012Validator(json.loads((ROOT/'schemas/dialogue_visual_grounding_review_d1071.schema.json').read_text())).validate(review_doc)
 for row in manifest['media']:assert hashlib.sha256((tmp_path/row['logical_path']).read_bytes()).hexdigest()==row['sha256']

def test_policy_d1071_encodes_correct_absence_rules():
 policy=json.loads((ROOT/'config/dialogue_visual_grounding_d1071_v1.json').read_text());assert policy['rules']['unverifiable_is_not_absence'] is True;assert policy['rules']['shared_presence_is_not_discrimination'] is True;assert policy['status']=='human_review_pending'
