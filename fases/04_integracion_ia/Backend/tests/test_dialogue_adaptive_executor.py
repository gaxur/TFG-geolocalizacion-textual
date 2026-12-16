import hashlib,tempfile,unittest
from pathlib import Path
from tests.respuestas_historicas import respuestas_adaptativas
from backend.atlas_api.dialogue_adaptive_executor import AdaptiveDialogueExecutor
from backend.atlas_api.dialogue_executor import SequentialDialogueExecutor
from src.tfg_phase0.interactive_dialogue import CandidateFeature,DialoguePolicyConfig,F3EvidenceIndex
class FakeMixin:
 def _qwen(self,*,query_id,round_index,spanish_text,root):self.qwen.append((round_index,spanish_text));return {'text':f'EN{round_index}: {spanish_text}','text_sha256':hashlib.sha256(f'EN{round_index}: {spanish_text}'.encode()).hexdigest(),'duration_ms':1}
 def _ct2l(self,*,query_id,round_index,english,root):self.ct2l.append((round_index,english['text']));return {'results':[{'rank':i,'candidate_id':f'c{i:03d}','latitude':40+i/10000,'longitude':-3,'cosine_similarity':1-i/1000} for i in range(1,254)],'retrieval_elapsed_ms':1}
class FakeAdaptive(FakeMixin,AdaptiveDialogueExecutor):
 def __init__(self):
   self.max_questions=3;self.policy=DialoguePolicyConfig(reserve_size=6,cluster_radius_m=1,maximum_supported_fraction=.75);features={'c001':('monument','church','square'),'c002':(),'c003':('church',),'c004':('square',),'c005':('park',),'c006':()};self.evidence=F3EvidenceIndex(dataset_id='fake',features_by_candidate={k:tuple(CandidateFeature(x,f'label {x}',(f'n/{k}/{x}',),False) for x in v) for k,v in features.items()},source_hashes={});self.qwen=[];self.ct2l=[]
class FakeLegacy(FakeMixin,SequentialDialogueExecutor):
 def __init__(self):FakeAdaptive.__init__(self)
class AdaptiveExecutorTests(unittest.TestCase):
 def test_informative_a3_creates_es3_en3_e3_and_no_q4(self):
  with tempfile.TemporaryDirectory() as tmp:
   e=FakeAdaptive();s=e.start(query_id='X-test',description='Una calle',session_root=Path(tmp));
   for answer in ('No veo un monumento','No veo una iglesia','Sí, veo una plaza a mi derecha'):s=e.answer(state=s,answer=answer,answer_kind='free_text',session_root=Path(tmp))
   self.assertEqual(s['status'],'completed');self.assertEqual(s['stop_reason'],'max_questions_reached_after_final_retrieval');self.assertEqual(len(s['rounds']),4);self.assertEqual([x[0] for x in e.qwen],[0,1,2,3]);self.assertEqual([x[0] for x in e.ct2l],[0,1,2,3]);self.assertIn('plaza a la derecha',s['rounds'][3]['es']);self.assertEqual(s['rounds'][3]['source_answer_turn'],3);self.assertEqual(len(s['turns']),3);self.assertEqual(s['final_ranking_round'],3)
 def test_unobservable_a3_skips_redundant_fourth_retrieval(self):
  with tempfile.TemporaryDirectory() as tmp:
   e=FakeAdaptive();s=e.start(query_id='X-test',description='Una calle',session_root=Path(tmp));s=e.answer(state=s,answer='No veo un monumento',answer_kind='free_text',session_root=Path(tmp));s=e.answer(state=s,answer='No veo una iglesia',answer_kind='free_text',session_root=Path(tmp));s=e.answer(state=s,answer='No puedo comprobarlo',answer_kind='free_text',session_root=Path(tmp));self.assertEqual(len(s['rounds']),3);self.assertEqual(s['stop_reason'],'max_questions_reached_no_new_information');self.assertEqual(len(e.qwen),3);self.assertEqual(len(e.ct2l),3);self.assertEqual(s['final_ranking_round'],2)
 def test_legacy_policy_still_stops_without_e3(self):
  with tempfile.TemporaryDirectory() as tmp:
   e=FakeLegacy();s=e.start(query_id='H-test',description='Una calle',session_root=Path(tmp));s=e.answer(state=s,answer='No',answer_kind='negation',session_root=Path(tmp));s=e.answer(state=s,answer='No',answer_kind='negation',session_root=Path(tmp));s=e.answer(state=s,answer='Sí',answer_kind='affirmation',session_root=Path(tmp));self.assertEqual(len(s['rounds']),3);self.assertEqual(len(e.qwen),3);self.assertEqual(s['stop_reason'],'max_questions_reached')
 def test_query_construction_preserves_original_and_traces_observations(self):
  with tempfile.TemporaryDirectory() as tmp:
   e=FakeAdaptive();s=e.start(query_id='X-test',description='Descripción original',session_root=Path(tmp));s=e.answer(state=s,answer='No veo un monumento, pero delante veo una farmacia',answer_kind='free_text',session_root=Path(tmp));query=s['rounds'][1]['query_construction'];self.assertTrue(query['original_preserved']);self.assertEqual(len(query['included_observation_ids']),2);self.assertIn('Descripción original',query['text']);self.assertIn('farmacia delante',query['text'])
 def test_real_h28_fixture_reaches_es3_en3_e3(self):
  fixture=respuestas_adaptativas('H28')
  with tempfile.TemporaryDirectory() as tmp:
   e=FakeAdaptive();s=e.start(query_id='X-fixture',description='Descripción H28',session_root=Path(tmp));features=[('observer_heading','observer_heading','clarification'),('square','una plaza','closed_presence'),('intersection','una intersección','closed_presence')]
   for index,(answer,(feature,label,qtype)) in enumerate(zip(fixture['answers'],features),1):
    s['turns'][-1]['question'].update({'feature':feature,'label':label,'question_type':qtype,'intent_key':f'fixture:{feature}'})
    s=e.answer(state=s,answer=answer['literal'],answer_kind='free_text',session_root=Path(tmp))
   self.assertEqual(len(s['rounds']),4);self.assertEqual(s['final_ranking_round'],3);self.assertEqual(len(e.qwen),4);self.assertEqual(len(e.ct2l),4);es3=s['rounds'][3]['es'];en3=s['rounds'][3]['en']['text'];self.assertIn('interseccion',es3);self.assertIn('dos calles que se unen',es3);self.assertNotIn('ver calle detrás',es3);self.assertIn('interseccion',en3);self.assertEqual(len(s['turns']),3);self.assertEqual(s['stop_reason'],'max_questions_reached_after_final_retrieval')
if __name__=='__main__':unittest.main()
