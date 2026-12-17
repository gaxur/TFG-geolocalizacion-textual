from importlib import import_module
import hashlib
from pathlib import Path
import pytest
from research.dialoguevpr_visual_v9c import associate_perceptions,validate_perception
from research.dialoguevpr_visual_v9d import VisualV9dError,build_evidence_catalogue,build_generation_request,materialize_decision,perception_prompt_v9d,perception_schema_v9d,validate_generated_question,validate_perception_v9d
from tests.freetext_historico import FreeTextDialogueExecutor

VisualV9dQuestionPolicyAdapter = import_module("fases.05_experimentos.DialogueVPR.question_policy_v9d").VisualV9dQuestionPolicyAdapter

def perception(alias,family,value,status='OBSERVED'):
 return validate_perception({'observations':[{'family':family,'value':value,'status':status,'permanent':True,'perspective_dependency':'NONE','confidence':'HIGH','visual_basis_es':'La geometría se observa de forma directa'}],'limitations_es':[]},image_alias=alias)
ASSOCIATIONS={'I1':{'candidate_alias':'C1','candidate_id':'c001','candidate_rank':1,'candidate_score':.8,'image_id':'img1','image_sha256':'a'*64},'I2':{'candidate_alias':'C2','candidate_id':'c002','candidate_rank':2,'candidate_score':.7,'image_id':'img2','image_sha256':'b'*64}}
def observations():return associate_perceptions(associations=ASSOCIATIONS,perceptions={'I1':perception('I1','road_termination','continues_straight'),'I2':perception('I2','road_termination','opens_to_square')})
def request(description='Veo edificios junto a una calle.'):
 catalogue=build_evidence_catalogue(observations=observations(),original_description=description);return build_generation_request(catalogue=catalogue,original_description=description,history=[])
def ask():return {'action':'ASK','selected_evidence':['E1','E2'],'groups':{'A':['C1'],'B':['C2']},'alternatives':{'A':'Continúa recta','B':'Desemboca en una plaza'},'neutral_answer':'No puedo determinarlo','public_question':'¿La calle continúa recta o desemboca en una plaza?','reasoning_summary':'La terminación de la vía separa los grupos.'}
def test_model_generated_ask_is_validated_without_question_template():
 req=request();validation=validate_generated_question(ask(),request=req,original_description='Veo edificios junto a una calle.',history=[]);decision=materialize_decision(ask(),validation,model={'model_id':'fixture'})
 assert decision['question']=='¿La calle continúa recta o desemboca en una plaza?' and decision['question_origin']=='qwen3_vl_visual_v9d_generative'
 assert decision['alternatives']['neutral']=='No puedo determinarlo' and len(decision['selected_evidence'])==2
 source=(Path(__file__).resolve().parents[4]/'research/dialoguevpr_visual_v9d.py').read_text();assert 'QUESTIONS' not in source and '.format(a=' not in source
def test_v9d_perception_v2_is_compact_and_complete():
 schema=perception_schema_v9d();assert schema['properties']['observations']['maxItems']==2 and schema['properties']['limitations_es']['maxItems']==1
 assert 'máximo 2 observaciones' in perception_prompt_v9d('I1') and 'máximo 60 caracteres' in perception_prompt_v9d('I1')
 payload={'observations':[{'family':'building_configuration','value':'corner_building','status':'OBSERVED','permanent':True,'perspective_dependency':'NONE','confidence':'HIGH','visual_basis_es':'Edificio estructural situado en una esquina'}],'limitations_es':[]};result=validate_perception_v9d(payload,image_alias='I1');assert result['observations'][0]['eligible_positive'] is True
def test_v9d_perception_v2_filters_uncertainty_without_relabeling():
 for status,permanent,perspective in [('NOT_VERIFIABLE',True,'NONE'),('OBSERVED',False,'NONE'),('OBSERVED',True,'UNKNOWN')]:
  payload={'observations':[{'family':'road_grade','value':'uphill','status':status,'permanent':permanent,'perspective_dependency':perspective,'confidence':'HIGH','visual_basis_es':'La rasante visible parece ascendente'}],'limitations_es':[]};assert validate_perception_v9d(payload,image_alias='I1')['observations'][0]['eligible_positive'] is False
def test_truncated_v9d_perception_is_not_repaired():
 with pytest.raises(__import__('json').JSONDecodeError):validate_perception_v9d(__import__('json').loads('{"observations":['),image_alias='I1')
@pytest.mark.parametrize('mutate,reason',[
 (lambda p:p.update(selected_evidence=['E1','E9']),'grounding:unknown_evidence'),
 (lambda p:p['alternatives'].update(B='Una plaza con'),'question:alternative_B_not_literal'),
 (lambda p:p.update(public_question='¿En la imagen la calle continúa recta o desemboca en una plaza?'),'question:internal_or_proxy_reference'),
 (lambda p:p['groups'].update(B=['C1']),'grounding:group_evidence_mismatch'),
])
def test_invalid_generated_questions_are_rejected(mutate,reason):
 req=request();payload=ask();mutate(payload)
 with pytest.raises(VisualV9dError) as error:validate_generated_question(payload,request=req,original_description='Veo edificios junto a una calle.',history=[])
 assert reason in error.value.reasons
def test_redundant_and_nonverifiable_observations_never_reach_generator():
 rows=build_evidence_catalogue(observations=observations(),original_description='La calle desemboca en una plaza.')['observations'];assert len(rows)==1 and (rows[0]['family'],rows[0]['value'],rows[0]['candidate_alias'])==('road_termination','continues_straight','C1')
 uncertain=associate_perceptions(associations=ASSOCIATIONS,perceptions={'I1':perception('I1','road_grade','uphill','NOT_VERIFIABLE'),'I2':perception('I2','road_grade','downhill','AMBIGUOUS')});assert build_evidence_catalogue(observations=uncertain,original_description='')['observations']==[]
def test_stop_is_model_generated_and_valid_terminal():
 req=request();payload={'action':'STOP','reason':'NO_RELIABLE_NOVEL_VISUAL_CONTRAST'};validation=validate_generated_question(payload,request=req,original_description='',history=[]);assert validation['status']=='valid_terminal';assert materialize_decision(payload,validation,model={})['status']=='abstained'
class Qwen:
 def __init__(self):self.calls=[]
 def transform(self,**kwargs):self.calls.append(kwargs['stage']);return {'text':f"en-{kwargs['stage']}"}
class Retriever:
 def __init__(self):self.calls=[]
 def retrieve(self,**kwargs):self.calls.append(kwargs['stage']);return {'results':[{'rank':i,'candidate_id':f'c{i:03d}','cosine_similarity':1-i/1000} for i in range(1,254)]}
class Builder:
 def __call__(self,**kwargs):return {'ranking_sha256':kwargs['stage'],'public_context':{'stage':kwargs['stage']},'associate':lambda p:associate_perceptions(associations=ASSOCIATIONS,perceptions=p)}
class Perceptions:
 def __call__(self,context):return {'I1':perception('I1','road_termination','continues_straight'),'I2':perception('I2','road_termination','opens_to_square')}
class Generator:
 def __init__(self):self.calls=[]
 def __call__(self,req):self.calls.append(req);return ask()
def test_v9d_runs_in_existing_e0_answer_e1_loop():
 qwen,retriever,generator=Qwen(),Retriever(),Generator();policy=VisualV9dQuestionPolicyAdapter(identity={'policy_id':'v9d-fixture','model':{'real':False}},context_builder=Builder(),perception_provider=Perceptions(),question_generator=generator);core=FreeTextDialogueExecutor(qwen=qwen,retriever=retriever,question_policy=policy);state=core.start(query_id='H27',description='Veo edificios junto a una calle.');answer='Desemboca en una plaza.';state=core.answer(state=state,answer_literal=answer)
 assert qwen.calls==retriever.calls==['E0','E1'] and len(generator.calls)==1
 assert state['stages'][1]['transcript'].endswith(answer) and state['status']=='completed' and state['stop_reason'].startswith('question_policy_stop:')
def test_frozen_variants_and_workers_remain_byte_exact():
 root=Path(__file__).resolve().parents[4];expected={'research/dialoguevpr_visual_grounding_v8.py':'3b259666eb183763b2561290150c566c4607511a0eb128202ed6d024223e4a73','research/dialoguevpr_visual_v9a.py':'4a24a6a45f0f881e267f5aa1b6d7ab2bb5801579e64998efbc1efe41972a6352','research/dialoguevpr_visual_v9b.py':'1d8ed6b33a049a6767e06a37dd19091fab3264da8613bfc059f7df18dc279ab2','research/dialoguevpr_visual_v9c.py':'4048d4582072d45f21ade602b6d004e20815a0784bc635794a7eca0504185504','scripts/qwen3_vl_visual_question_worker_v10.py':'3a255be5d56ed84904c5c8b0f794cee814509233a9d9c60bb7026849c4d95546','scripts/qwen3_vl_visual_question_worker_v11.py':'57d9cbc1a15a00a30d9ce2ba7cd5896ae6338364df5892b66d390cbbd52e0a8f','scripts/qwen3_vl_visual_question_worker_v12.py':'e8752c6759c7010a6fe4fa8ff79bfa775ba5ab5a59c36a4ba867e468bcb32f47'}
 for path,value in expected.items():assert hashlib.sha256((root/path).read_bytes()).hexdigest()==value
