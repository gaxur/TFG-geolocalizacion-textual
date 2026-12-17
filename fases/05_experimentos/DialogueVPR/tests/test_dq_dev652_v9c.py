import hashlib,json
from pathlib import Path
from research.dialoguevpr_visual_v9c import formulate_question,known_values,select_comparison,validate_perception
from tests.freetext_historico import FreeTextDialogueExecutor
from importlib import import_module

VisualV9cQuestionPolicyAdapter = import_module("fases.05_experimentos.DialogueVPR.adaptadores_v9").VisualV9cQuestionPolicyAdapter
VisualContextBuilderV9c = import_module("fases.05_experimentos.DialogueVPR.visual_question_runtime_v9c").VisualContextBuilderV9c

def perception(alias,family,value,status='OBSERVED',permanent=True,perspective='NONE',confidence='HIGH'):
 return validate_perception({'observations':[{'family':family,'value':value,'status':status,'permanent':permanent,'perspective_dependency':perspective,'confidence':confidence,'visual_basis_es':'La forma de la vía se aprecia directamente'}],'limitations_es':[]},image_alias=alias)
def associated():
 associations={'I1':{'candidate_alias':'C1','candidate_id':'c1','candidate_rank':1,'candidate_score':.8,'image_id':'img1','image_sha256':'a'*64},'I2':{'candidate_alias':'C2','candidate_id':'c2','candidate_rank':2,'candidate_score':.7,'image_id':'img2','image_sha256':'b'*64}}
 from research.dialoguevpr_visual_v9c import associate_perceptions
 return associate_perceptions(associations=associations,perceptions={'I1':perception('I1','road_termination','continues_straight'),'I2':perception('I2','road_termination','opens_to_square')})
def test_deterministic_question_has_complete_alternatives_and_neutral():
 result=formulate_question(select_comparison(observations=associated(),original_description='Veo edificios junto a una vía.'))
 assert result['action']=='ASK' and result['question']=='¿La calle continúa recta o desemboca en una plaza?'
 assert result['alternatives']=={'A':'Continúa recta','B':'Desemboca en una plaza','neutral':'No puedo determinarlo'}
 assert all(x not in result['question'].casefold() for x in ('imagen','candidato','ranking','mapillary'))
def test_nonverifiable_ambiguous_temporary_and_perspective_are_not_positive():
 rows=associated()
 for status in ('AMBIGUOUS','NOT_VERIFIABLE'):
  changed=[{**row,'status':status,'eligible_positive':False} for row in rows];assert select_comparison(observations=changed,original_description='')['action']=='STOP'
 changed=[{**row,'perspective_dependency':'CAMERA_DEPENDENT','eligible_positive':False} for row in rows];assert select_comparison(observations=changed,original_description='')['action']=='STOP'
def test_known_feature_and_unknown_coverage_do_not_create_negative_evidence():
 assert ('road_termination','opens_to_square') in known_values('La calle desemboca en una plaza.')
 assert select_comparison(observations=associated(),original_description='La calle desemboca en una plaza.')['action']=='STOP'
 assert select_comparison(observations=associated()[:1],original_description='')['action']=='STOP'
def test_host_association_verifies_bytes_and_hides_candidates_from_perception_request(tmp_path):
 images=tmp_path/'images';images.mkdir();raw=b'img';(images/'one.jpg').write_bytes(raw);evidence=[{'candidate_id':'c001','image_id':'img1','image_sha256':hashlib.sha256(raw).hexdigest(),'logical_path':'images/one.jpg','size_bytes':3}];ranking={'results':[{'rank':i,'candidate_id':f'c{i:03d}','cosine_similarity':1-i/1000} for i in range(1,254)]};context=VisualContextBuilderV9c(evidence=evidence,cache_root=tmp_path)(original_description='x',literal_history=[],ranking=ranking,stage='E0',remaining_questions=3);encoded=json.dumps(context['requests'])
 assert 'candidate_id' not in encoded and 'cosine_similarity' not in encoded and context['associations']['I1']['candidate_id']=='c001'
class Qwen:
 def transform(self,**kwargs):return {'text':'en'}
class Retriever:
 def retrieve(self,**kwargs):return {'results':[{'rank':i,'candidate_id':f'c{i:03d}','cosine_similarity':1-i/1000} for i in range(1,254)]}
class Builder:
 def __call__(self,**kwargs):
  from research.dialoguevpr_visual_v9c import associate_perceptions
  associations={'I1':{'candidate_alias':'C1','candidate_id':'c001','candidate_rank':1,'candidate_score':.8,'image_id':'img1','image_sha256':'a'*64},'I2':{'candidate_alias':'C2','candidate_id':'c002','candidate_rank':2,'candidate_score':.7,'image_id':'img2','image_sha256':'b'*64}}
  return {'ranking_sha256':'x','public_context':{'stage':kwargs['stage']},'associate':lambda p:associate_perceptions(associations=associations,perceptions=p)}
class Provider:
 def __call__(self,context):return {'I1':perception('I1','road_grade','uphill'),'I2':perception('I2','road_grade','downhill')}
def test_v9c_adapter_connects_to_existing_dialogue_loop():
 policy=VisualV9cQuestionPolicyAdapter(identity={'policy_id':'v9c-fixture'},context_builder=Builder(),perception_provider=Provider());core=FreeTextDialogueExecutor(qwen=Qwen(),retriever=Retriever(),question_policy=policy);state=core.start(query_id='H27',description='Veo edificios.')
 assert state['status']=='awaiting_answer' and state['turns'][0]['question']['literal'] in {'¿La calle asciende o desciende?','¿La calle desciende o asciende?'}
 assert state['question_policy_identity']['policy_id']=='v9c-fixture'
def test_v8_v9a_v9b_and_workers_remain_unchanged():
 root=Path(__file__).resolve().parents[4];expected={'research/dialoguevpr_visual_grounding_v8.py':'3b259666eb183763b2561290150c566c4607511a0eb128202ed6d024223e4a73','research/dialoguevpr_visual_v9a.py':'4a24a6a45f0f881e267f5aa1b6d7ab2bb5801579e64998efbc1efe41972a6352','research/dialoguevpr_visual_v9b.py':'1d8ed6b33a049a6767e06a37dd19091fab3264da8613bfc059f7df18dc279ab2','scripts/qwen3_vl_visual_question_worker_v10.py':'3a255be5d56ed84904c5c8b0f794cee814509233a9d9c60bb7026849c4d95546','scripts/qwen3_vl_visual_question_worker_v11.py':'57d9cbc1a15a00a30d9ce2ba7cd5896ae6338364df5892b66d390cbbd52e0a8f','scripts/qwen3_vl_visual_question_worker_v12.py':'e8752c6759c7010a6fe4fa8ff79bfa775ba5ab5a59c36a4ba867e468bcb32f47'}
 for path,value in expected.items():assert hashlib.sha256((root/path).read_bytes()).hexdigest()==value
