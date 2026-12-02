import hashlib,json,tempfile
from pathlib import Path
from backend.atlas_api.dialogue_adaptive_executor_v3 import AdaptiveDialogueExecutorV3
from src.tfg_phase0.interactive_dialogue import CandidateFeature,DialoguePolicyConfig,F3EvidenceIndex

FIXTURE=json.loads(Path('tests/fixtures/dialogue_adaptive_h27_v3_answers.json').read_text())

class FakeV3(AdaptiveDialogueExecutorV3):
 def __init__(self):
  self.max_questions=3;self.policy=DialoguePolicyConfig(reserve_size=6,cluster_radius_m=1,maximum_supported_fraction=.75);features={'c001':('monument','church','square'),'c002':(),'c003':('church',),'c004':('square',),'c005':('park',),'c006':()};self.evidence=F3EvidenceIndex(dataset_id='fake',features_by_candidate={k:tuple(CandidateFeature(x,f'label {x}',(f'n/{k}/{x}',),False) for x in v) for k,v in features.items()},source_hashes={});self.qwen=[];self.ct2l=[]
 def _qwen(self,*,query_id,round_index,spanish_text,root):self.qwen.append(spanish_text);text=f'EN{round_index}: {spanish_text}';return {'text':text,'text_sha256':hashlib.sha256(text.encode()).hexdigest(),'duration_ms':1}
 def _ct2l(self,*,query_id,round_index,english,root):self.ct2l.append(english['text']);return {'results':[{'rank':i,'candidate_id':f'c{i:03d}','latitude':40+i/10000,'longitude':-3,'cosine_similarity':1-i/1000} for i in range(1,254)],'retrieval_elapsed_ms':1}

def set_question(state,turn,feature,label,qtype):
 state['turns'][-1]['question'].update({'feature':feature,'label':label,'question_type':qtype,'intent_key':f'fixture:{turn}:{feature}'})

def test_h27_v3_replay_has_stable_references_and_clean_es3():
 with tempfile.TemporaryDirectory() as tmp:
  executor=FakeV3();state=executor.start(query_id='X-H27-V3',description='Descripción H27',session_root=Path(tmp));questions=[('monument','monumento','closed_presence'),('commercial','comercio','closed_presence'),('commercial|monument','commercial|monument','open_spatial')]
  for index,(answer,question) in enumerate(zip(FIXTURE['answers'],questions),1):
   set_question(state,index,*question);state=executor.answer(state=state,answer=answer['literal'],answer_kind='spatial_description' if index==3 else 'free_text',session_root=Path(tmp))
  assert state['status']=='completed';assert len(state['turns'])==3;assert len(executor.qwen)==3 and len(executor.ct2l)==3
  active=[x for x in state['observations'] if x['active']];directions=[x['relative_direction'] for x in active if x['entity']['category']=='commercial'];assert directions==['left']
  assert state['observations'][2]['active'] is False;assert state['observations'][2]['superseded_by']=='observation-004'
  assert state['relations'][0]['predicate']=='in_front_of';assert state['relations'][0]['subject']['observation_id']=='observation-004';assert state['relations'][0]['object']['observation_id']=='observation-002'
  es3=state['rounds'][-1]['es'];assert 'comercio a la izquierda' in es3;assert 'tienda a la derecha' not in es3;assert 'comercio delante de instituto' in es3
  assert state['turns'][1]['answer']['structured_parse']['target_response']['observation_id']=='observation-003';assert state['merge_decisions'][1]['decisions'][0]['observation_id']=='observation-003';assert state['final_ranking_round']==2
  reconstructed=json.loads(json.dumps(state));executor._validate_references(reconstructed);assert reconstructed==state

def test_v2_and_v3_policy_ids_are_distinct():
 from backend.atlas_api.dialogue_adaptive_executor import AdaptiveDialogueExecutor
 assert AdaptiveDialogueExecutor.policy_id=='post-final-answer-retrieval-v1';assert AdaptiveDialogueExecutorV3.policy_id=='post-final-answer-retrieval-v3'
