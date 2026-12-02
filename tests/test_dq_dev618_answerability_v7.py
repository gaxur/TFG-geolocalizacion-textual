import json
from pathlib import Path
import pytest
from research.dialoguevpr_visual_answerability_v7 import VisualAnswerabilityV7Error,answerability_signal,build_prompt_v7,validate_answerability_v7
A=json.loads(Path('/tmp/opencode/dq-dev615-h27-v8-readiness-v1/aliases.json').read_text());C=json.loads(Path('/tmp/opencode/dq-dev615-h27-v8-readiness-v1/context.json').read_text())
def rows():
 keys=list(A['candidates'])[:2];return [{'candidate':k,'image':A['candidate_images'][k][0],'osm_evidence':[r for r,v in A['osm_descriptions'].items() if v['candidate_alias']==k][:1]} for k in keys]
def ask(q):return {'action':'ASK','question':q,'selected_evidence':rows()}
@pytest.mark.parametrize('question',['¿En qué intersección se encuentra el edificio?','¿Cómo se llama la calle?','¿Dónde te encuentras?','¿Cuáles son las coordenadas?'])
def test_location_identification_requires_external_knowledge(question):
 with pytest.raises(VisualAnswerabilityV7Error,match='requires_external_location_knowledge'):validate_answerability_v7(ask(question),A)
@pytest.mark.parametrize('question',['¿Ves algún edificio con fachada curva?','¿La calle tiene varios carriles y bolardos?','¿El edificio presenta balcones negros?','¿Puedes observar una torre de ladrillo?'])
def test_observable_specific_questions_pass(question):assert validate_answerability_v7(ask(question),A)['deterministic_answerability']=='eligible_for_perceptual_review'
def test_open_descriptive_question_is_valid():assert validate_answerability_v7(ask('¿Cómo es la fachada del edificio que ves?'),A)['observational_open'] is True
def test_observable_but_generic_requires_discriminative_review_not_rejection():
 signal=validate_answerability_v7(ask('¿Ves algún edificio en la calle?'),A);assert signal['genericity']=='requires_discriminative_review' and signal['discriminative_utility']=='unverified'
def test_mutable_signage_is_mixed_not_automatically_accepted():
 signal=validate_answerability_v7(ask('¿Ves algún cartel comercial fijo en la fachada?'),A);assert signal['deterministic_answerability']=='eligible_for_perceptual_review' and signal['discriminative_utility']=='unverified'
def test_mobile_object_only_is_rejected_but_bus_stop_is_not():
 with pytest.raises(Exception):validate_answerability_v7(ask('¿Ves un autobús azul?'),A)
 assert validate_answerability_v7(ask('¿Ves una parada señalizada de autobús?'),A)['deterministic_answerability']=='eligible_for_perceptual_review'
def test_unsupported_spatial_relation_still_rejected_by_v6():
 with pytest.raises(Exception):validate_answerability_v7(ask('¿Ves una fachada frente a una torre?'),A)
def test_negative_answer_never_claims_exclusion():assert validate_answerability_v7(ask('¿Ves algún balcón negro?'),A)['negative_answer_interpretation']=='non_exclusionary_due_to_proxy_occlusion_and_time'
def test_stop_and_abstain_pass():
 assert validate_answerability_v7({'action':'STOP','reason':'NO_SAFE_DISCRIMINATIVE_FEATURE'},A)['action']=='STOP';assert validate_answerability_v7({'action':'ABSTAIN','reason':'USER_ANSWERABILITY_UNCERTAIN'},A)['action']=='ABSTAIN'
def test_h27_real_question_is_regression_rejected():
 payload=json.loads(json.loads(Path('/tmp/opencode/dq-dev616-h27-v8-run-v1/worker/raw-output.json').read_text())['raw_output'])
 with pytest.raises(VisualAnswerabilityV7Error,match='external_location_knowledge'):validate_answerability_v7(payload,A)
def test_h26_rejected_questions_remain_historical_regressions():
 paths=['/tmp/opencode/dq-dev67-h26-visual-run-v1/worker/raw-output.json','/tmp/opencode/dq-dev610-h26-visual-run-v1/worker/raw-output.json']
 for path in paths:
  payload=json.loads(json.loads(Path(path).read_text())['raw_output']);assert payload['action']=='ASK'
def test_prompt_states_observation_without_templates_or_gt():
 prompt=build_prompt_v7(C,A);assert 'sin mapa, coordenadas, nombres de calles' in prompt and 'Las preguntas abiertas son válidas' in prompt and 'respuesta negativa como descarte automático' in prompt and 'ground truth' not in prompt.casefold()
