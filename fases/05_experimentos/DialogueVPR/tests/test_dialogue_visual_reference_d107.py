import hashlib,json,subprocess,sys
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from research.dialogue_visual_compact_d105 import build_alias_map
from importlib import import_module

dialogue_visual_reference_d107 = import_module("fases.05_experimentos.DialogueVPR.research.dialogue_visual_reference_d107")
POLICY_ID = dialogue_visual_reference_d107.POLICY_ID
ReferencePolicyError = dialogue_visual_reference_d107.ReferencePolicyError
apply_policy = dialogue_visual_reference_d107.apply_policy
validate_human_review = dialogue_visual_reference_d107.validate_human_review
from research.dialogue_visual_uncertainty_d106 import UNCERTAINTY_SUFFIX,materialize

ROOT=Path(__file__).resolve().parents[4]
def context():return {'context_id':'ctx','description_original':'Veo una plaza.','description_effective':'I see a square.','history':[],'images':[{'image_id':f'image-{n}'} for n in range(1,5)],'candidates':[{'slot_id':f'candidate-{n:02d}','selected_image_ids':[f'image-{n}']} for n in range(1,5)]}
def decision(core='¿Hay un paso de cebra cerca de ti?'):
 ctx=context();return materialize({'a':'A','q':core,'c':['C1','C2'],'i':['I1','I2']},ctx,build_alias_map(ctx))
def apply(core):
 ctx=context();return apply_policy(source_decision=decision(core),context=ctx,alias_map=build_alias_map(ctx),source_identity={'response_sha256':'a'*64},policy_sha256='b'*64)

@pytest.mark.parametrize('core',["¿Hay un paso de cebra en la imagen?","¿La fachada tiene arcos en esta FOTO?","¿Se ve una torre en esa fotografía?"])
def test_single_media_locative_is_transformed_auditably(core):
 result=apply(core);assert result['category']=='TRANSFORM';assert result['transformation']['operation']=='delete_exact_span';assert result['source_core']==core;assert result['output_decision']['question_core'] not in core or result['output_decision']['question_core']!=core;assert result['output_decision']['question'].endswith(UNCERTAINTY_SUFFIX);assert result['publishable'] is False;assert result['human_review_required'] is True;assert result['output_decision']['grounding']==decision(core)['grounding']

def test_d106_real_question_transforms_but_presupposition_blocks_publication():
 result=apply('¿Dónde está el paso de cebra en la imagen?');assert result['category']=='TRANSFORM';assert result['transformation']['output_core']=='¿Dónde está el paso de cebra?';assert 'PRESUPPOSITION_REQUIRES_HUMAN_REVIEW' in result['reason_codes'];assert result['publishable'] is False

@pytest.mark.parametrize('core',["¿Qué edificio aparece en la imagen?","¿Dónde está el paso en la primera imagen?","¿Qué diferencia hay entre ambas fotos?","¿La imagen de la izquierda tiene arcos?","¿Qué muestra el candidato?"])
def test_unsafe_media_or_internal_references_are_rejected(core):
 result=apply(core);assert result['category']=='REJECT';assert result['output_decision'] is None;assert result['automatic_checks_passed'] is False

def test_internal_alias_is_rejected_even_for_legacy_source_bypassing_d106():
 ctx=context();aliases=build_alias_map(ctx);source={'action':'ASK','question_core':'¿C1 tiene un paso de cebra?','question':f'¿C1 tiene un paso de cebra? {UNCERTAINTY_SUFFIX}','decision_sha256':'x','grounding':{'slot_refs':['C1','C2'],'image_refs':['I1','I2'],'resolved_candidate_slots':['candidate-01','candidate-02'],'resolved_image_ids':['image-1','image-2']}};result=apply_policy(source_decision=source,context=ctx,alias_map=aliases,source_identity={},policy_sha256='b'*64);assert result['category']=='REJECT';assert 'INTERNAL_REFERENCE' in result['reason_codes']

def test_clean_question_is_accepted_only_textually():
 result=apply('¿Hay un paso de cebra cerca de ti?');assert result['category']=='ACCEPT';assert result['output_decision']['question_core']=='¿Hay un paso de cebra cerca de ti?';assert result['publishable'] is False;assert 'textual_policy_does_not_prove_visual_grounding' in result['limitations']

def test_multiple_media_spans_or_semantic_substitution_are_not_transformed():
 result=apply('¿Hay arcos en la imagen y en la foto?');assert result['category']=='REJECT'
 result=apply('¿Qué edificio aparece en esta foto?');assert result['category']=='REJECT'

def test_source_is_immutable_and_validation_is_deterministic():
 source=decision('¿Hay un paso de cebra en la imagen?');before=json.loads(json.dumps(source));ctx=context();aliases=build_alias_map(ctx);first=apply_policy(source_decision=source,context=ctx,alias_map=aliases,source_identity={},policy_sha256='b'*64);second=apply_policy(source_decision=source,context=ctx,alias_map=aliases,source_identity={},policy_sha256='b'*64);assert source==before;assert first==second;assert first['validation_id'].startswith('d107-validation-sha256-');schema=json.loads((ROOT/'schemas/dialogue_visual_reference_validation_d107.schema.json').read_text());Draft202012Validator(schema).validate(first)

def test_stop_is_preserved_and_never_transformed():
 stop=materialize({'a':'S','r':'D'},context(),build_alias_map(context()));result=apply_policy(source_decision=stop,context=context(),alias_map=build_alias_map(context()),source_identity={},policy_sha256='b'*64);assert result['category']=='ACCEPT';assert result['output_decision']==stop;assert result['transformation']['operation']=='none'

def test_repetition_after_transform_is_rejected():
 ctx=context();ctx['history']=[{'question':f'¿Hay un paso de cebra? {UNCERTAINTY_SUFFIX}'}];source=materialize({'a':'A','q':'¿Hay un paso de cebra en la imagen?','c':['C1','C2'],'i':['I1','I2']},context(),build_alias_map(context()))
 with pytest.raises(Exception):apply_policy(source_decision=source,context=ctx,alias_map=build_alias_map(ctx),source_identity={},policy_sha256='b'*64)

def test_policy_file_is_inactive_and_versioned():
 policy=json.loads((ROOT/'fases/05_experimentos/DialogueVPR/config/dialogue_visual_reference_d107_v1.json').read_text());assert policy['policy_id']==POLICY_ID;assert policy['status']=='cpu_validated_not_runtime_active';assert policy['constraints']['gpu_permitted'] is False;assert policy['human_review']['publishable_before_review'] is False

def test_human_review_package_is_pending_and_byte_exact(tmp_path):
 source=Path('/tmp/opencode/d1061-uncertainty-worker-final-v1');cache=ROOT/'data/cache/mapillary'
 if not (source/'run/commit.json').is_file():pytest.skip('resultado D106.1 ausente')
 subprocess.run([sys.executable,'-m', 'fases.05_experimentos.DialogueVPR.scripts.prepare_d107_grounding_review','--d106-root',str(source),'--cache-root',str(cache),'--output-root',str(tmp_path)],cwd=ROOT,check=True,capture_output=True,text=True);manifest=json.loads((tmp_path/'manifest.json').read_text());review=json.loads((tmp_path/'review.json').read_text());validation=json.loads((tmp_path/'validation.json').read_text());assert manifest['status']=='pending_human_review';assert validation['category']=='TRANSFORM';assert review['status']=='pending' and review['decision']=='pending';assert review['ground_truth_used'] is False;assert manifest['protocol']['model_review_used'] is False
 for row in manifest['media']:assert hashlib.sha256((tmp_path/row['logical_path']).read_bytes()).hexdigest()==row['sha256']
 Draft202012Validator(json.loads((ROOT/'schemas/dialogue_visual_grounding_package_d107.schema.json').read_text())).validate(manifest);Draft202012Validator(json.loads((ROOT/'schemas/dialogue_visual_grounding_review_d107.schema.json').read_text())).validate(review)

def test_human_acceptance_requires_bilateral_visibility_discrimination_and_answerability():
 package={'package_id':'p','policy_validation':{'validation_id':'v'}};base={'package_id':'p','validation_id':'v','status':'reviewed','reviewer_pseudonym':'human-a','reviewed_at_utc':'2026-11-17T10:00:00Z','ground_truth_used':False,'blindness':{'ground_truth_visible':False,'ranking_scores_visible':False,'candidate_real_ids_visible':False,'other_review_visible':False},'decision':'accept_transformed','justification_es':'El paso es visible y diferencia ambas vistas.','candidate_discrimination':'supported','user_answerable_in_situ':'yes','presupposition_safe':'pass','image_reviews':[{'image_ref':'I1','crosswalk_visibility':'visible','distinguishable':'yes','occlusion':'clear'},{'image_ref':'I2','crosswalk_visibility':'visible','distinguishable':'yes','occlusion':'clear'}]};assert validate_human_review(base,package)['decision']=='accept_transformed'
 bad=json.loads(json.dumps(base));bad['image_reviews'][1]['crosswalk_visibility']='unverifiable'
 with pytest.raises(ReferencePolicyError):validate_human_review(bad,package)
 bad=json.loads(json.dumps(base));bad['candidate_discrimination']='unverifiable'
 with pytest.raises(ReferencePolicyError):validate_human_review(bad,package)

def test_pending_review_validates_without_becoming_result(tmp_path):
 source=Path('/tmp/opencode/d107-grounding-review-d1061-v1')
 if not (source/'manifest.json').is_file():pytest.skip('package D107 ausente')
 result=subprocess.run([sys.executable,'-m', 'fases.05_experimentos.DialogueVPR.scripts.validate_d107_grounding_review','--package-root',str(source)],cwd=ROOT,check=True,capture_output=True,text=True);assert json.loads(result.stdout)=={'package_id':'d107-review-package-sha256-bf75a57fc9e627094104d9f54cbd820928b4e30fc9cfab1fbefdf760c3df3c60','status':'pending','decision':'pending'}
