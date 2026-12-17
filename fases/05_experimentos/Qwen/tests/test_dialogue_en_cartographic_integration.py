from importlib import import_module
import hashlib,json,unittest
from src.tfg_phase0.dialogue_en_cartographic_integration import AdaptiveEnCartographicDialogueOrchestrator,CompiledRetrievalQuery,SpanishRoundSource,integration_id,run_paired_frozen_trajectory,summarize_paired_deltas
from src.tfg_phase0.dialogue_spanish_accumulation import build_accumulation,sha
from src.tfg_phase0.interactive_dialogue import DialoguePolicyConfig
_interactive_dialogue_multiturn_fixtures = import_module("fases.04_integracion_ia.Backend.tests.test_interactive_dialogue_multiturn")
AdaptiveRetriever = _interactive_dialogue_multiturn_fixtures.AdaptiveRetriever
adaptive_evidence = _interactive_dialogue_multiturn_fixtures.adaptive_evidence
class Compiler:
 def __init__(self):self.calls=[]
 @property
 def metadata(self):return {"adapter":"fake-en-cartographic","real_model_inference":False,"calls":len(self.calls)}
 def compile(self,source):
  self.calls.append(source);text=f"ENGLISH_SENTINEL_{source.round_index} translated {source.spanish_text}";return CompiledRetrievalQuery(f"{source.query_id}-E{source.round_index}",source.round_index,"en_cartographic",text,"en",sha(text),source.spanish_text_sha256,self.metadata,{"structurally_valid":True})
def accumulation():
 d="Estoy en una plaza.";turns=[]
 for i,(feature,label,answer,kind) in enumerate((("monument","un monumento","Sí","affirmation"),("church","una iglesia","No","negation")),1):
  q=f"¿Puedes ver {label}?";turns.append({"turn_index":i,"question":q,"question_sha256":sha(q),"intent_family":feature,"label":label,"answer_literal":answer,"answer_sha256":sha(answer),"answer_kind":kind,"review_status":"reviewed","human_attested":True})
 return build_accumulation(description=d,query_id="Q1",turns=turns,source_hashes={"description_sha256":sha(d),"question_package_sha256":"a"*64,"human_package_sha256":"b"*64})
class IntegrationTests(unittest.TestCase):
 def test_paired_uses_same_spanish_source_and_independent_compilation(self):
  compiler=Compiler();left=AdaptiveRetriever();right=AdaptiveRetriever();result=run_paired_frozen_trajectory(accumulation=accumulation(),compiler=compiler,literal_retriever=left,en_retriever=right);self.assertEqual(result["trajectory_kind"],"paired_frozen");self.assertEqual(len(compiler.calls),3);self.assertEqual([x["text"] for x in left.calls],[x.spanish_text for x in compiler.calls]);self.assertTrue(all(x["language"]=="es" for x in left.calls));self.assertTrue(all(x["language"]=="en" for x in right.calls));self.assertTrue(all("ENGLISH_SENTINEL" not in source.spanish_text for source in compiler.calls));self.assertTrue(result["provenance"]["same_spanish_source_between_arms"]);self.assertEqual(result["run_id"],integration_id(result))
 def test_adaptive_order_is_es_compile_retrieve_question(self):
  compiler=Compiler();retriever=AdaptiveRetriever();policy=DialoguePolicyConfig(reserve_size=6,cluster_radius_m=75,maximum_supported_fraction=.75);engine=AdaptiveEnCartographicDialogueOrchestrator(retriever=retriever,compiler=compiler,evidence=adaptive_evidence(),policy=policy,max_questions=2);session=engine.start(query_id="Q1",description="Una calle");self.assertEqual(len(compiler.calls),1);self.assertEqual(compiler.calls[0].round_index,0);self.assertEqual(retriever.calls[0]["text"],session["rounds"][0]["compiled_query"]["text"]);self.assertEqual(retriever.calls[0]["language"],"en");question=session["turns"][0]["question"];updated=engine.answer(session,"Sí");self.assertEqual(len(compiler.calls),2);self.assertIn("Puedo ver",compiler.calls[1].spanish_text);self.assertNotIn("ENGLISH_SENTINEL_0",compiler.calls[1].spanish_text);self.assertEqual(updated["turns"][0]["question"],question);self.assertEqual(updated["rounds"][1]["compiled_query"]["source_spanish_sha256"],compiler.calls[1].spanish_text_sha256);self.assertFalse(updated["provenance"]["ground_truth_used"])
 def test_noninformative_answer_does_not_compile_or_retrieve(self):
  compiler=Compiler();retriever=AdaptiveRetriever();engine=AdaptiveEnCartographicDialogueOrchestrator(retriever=retriever,compiler=compiler,evidence=adaptive_evidence(),policy=DialoguePolicyConfig(reserve_size=6,cluster_radius_m=75,maximum_supported_fraction=.75),max_questions=2);session=engine.start(query_id="Q2",description="Una calle");updated=engine.answer(session,"No puedo comprobarlo");self.assertEqual(len(compiler.calls),1);self.assertEqual(len(retriever.calls),1);self.assertEqual(len(updated["rounds"]),1)
 def test_ranking_e_selects_questions_and_gt_is_absent(self):
  c1,c2=Compiler(),Compiler();r1,r2=AdaptiveRetriever(),AdaptiveRetriever();r2.ids=list(reversed(r2.ids));policy=DialoguePolicyConfig(reserve_size=6,cluster_radius_m=75,maximum_supported_fraction=.75);s1=AdaptiveEnCartographicDialogueOrchestrator(retriever=r1,compiler=c1,evidence=adaptive_evidence(),policy=policy).start(query_id="A",description="Una calle");s2=AdaptiveEnCartographicDialogueOrchestrator(retriever=r2,compiler=c2,evidence=adaptive_evidence(),policy=policy).start(query_id="B",description="Una calle");self.assertNotEqual(s1["rounds"][0]["ranking_sha256"],s2["rounds"][0]["ranking_sha256"]);self.assertFalse(s1["provenance"]["ground_truth_used"]);self.assertNotIn("reference",json.dumps(s1).casefold())
 def test_paired_summary_uses_queries_not_turns_as_units(self):
  summary=summarize_paired_deltas([{"literal_value":10,"en_value":8},{"literal_value":10,"en_value":12},{"literal_value":10,"en_value":10}]);self.assertEqual(summary["query_count"],3);self.assertEqual((summary["improved"],summary["worsened"],summary["tied"]),(1,1,1));self.assertEqual(summary["mean_delta"],0);self.assertTrue(summary["turns_are_repeated_measures"])
 def test_third_answer_closes_without_fourth_retrieval(self):
  compiler=Compiler();retriever=AdaptiveRetriever();engine=AdaptiveEnCartographicDialogueOrchestrator(retriever=retriever,compiler=compiler,evidence=adaptive_evidence(),policy=DialoguePolicyConfig(reserve_size=6,cluster_radius_m=75,maximum_supported_fraction=.75),max_questions=3);session=engine.start(query_id='Q3',description='Una calle');session=engine.answer(session,'No');session=engine.answer(session,'No');calls=(len(compiler.calls),len(retriever.calls),len(session['rounds']));session=engine.answer(session,'No');self.assertEqual(session['status'],'completed');self.assertEqual(session['stop_reason'],'max_questions_reached');self.assertEqual((len(compiler.calls),len(retriever.calls),len(session['rounds'])),calls);self.assertEqual(session['terminal_spanish_round']['round'],3);self.assertEqual(len(session['claims']),3)
 def test_real_compiler_preserves_rejected_attempt_for_persistence(self):
  from src.tfg_phase0.dialogue_en_cartographic_integration import EnCartographicQueryCompiler
  from src.tfg_phase0.f5_text_transform import FakeTransformer
  source=SpanishRoundSource('QX',1,'Una plaza. No puedo ver un monumento desde mi posición.',sha('Una plaza. No puedo ver un monumento desde mi posición.'),(1,),None);compiler=EnCartographicQueryCompiler(FakeTransformer({'translate_en_cartographic':'invalid'}))
  with self.assertRaises(Exception):compiler.compile(source)
  self.assertIsNotNone(compiler.last_attempt);self.assertEqual(compiler.last_attempt['raw_output'],'invalid');self.assertFalse(compiler.last_attempt['validation']['structurally_valid'])
if __name__=="__main__":unittest.main()
