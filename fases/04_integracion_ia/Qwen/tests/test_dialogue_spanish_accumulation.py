import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from src.tfg_phase0.dialogue_multiquery import DialogueMultiqueryError
from src.tfg_phase0.dialogue_spanish_accumulation import build_accumulation,build_from_packages,artifact_id
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
DESCRIPTION="Estoy en una plaza y estoy rodeado de edificios con balcones."
def turn(i,feature,label,answer,kind):
 q=f"¿Puedes ver {label}?";return {"turn_index":i,"question":q,"question_sha256":sha(q),"intent_family":feature,"label":label,"answer_literal":answer,"answer_sha256":sha(answer),"answer_kind":kind,"notes":"","review_status":"reviewed","human_attested":True}
def packages(answers=None):
 answers=answers or [("Sí","affirmation"),("No","negation"),("No","negation")];spec=[("monument","un monumento o elemento histórico"),("church","una iglesia o lugar de culto"),("park","un parque o jardín")];qturns=[];aturns=[]
 for i,((feature,label),(answer,kind)) in enumerate(zip(spec,answers),1):
  value=turn(i,feature,label,answer,kind);qturns.append({k:value[k] for k in ("turn_index","question","question_sha256","intent_family","label")});aturns.append({k:value[k] for k in ("turn_index","question","question_sha256","intent_family","answer_literal","answer_sha256","answer_kind","notes")})
 question={"contract_version":"dialogue-multiquery-question-package-v1","package_id":"dialogue-multiquery-question-package-sha256-"+"a"*64,"status":"frozen","queries":[{"query_id":"I01","description_es":DESCRIPTION,"description_sha256":sha(DESCRIPTION),"turns":qturns}]};qhash="b"*64;human={"contract_version":"dialogue-multiquery-human-package-v1","status":"reviewed","submissions":[{"query_id":"I01","question_package_id":question["package_id"],"question_package_sha256":qhash,"human_attested":True,"review_status":"reviewed","rankings_visible":False,"ground_truth_visible":False,"future_questions_visible":False,"external_context_used":False,"turns":aturns}]};return question,human,qhash
class SpanishAccumulationTests(unittest.TestCase):
 def test_es0_es3_description_first_chronological(self):
  q,h,qhash=packages();value=build_from_packages(q,h,"I01",question_package_sha256=qhash,human_package_sha256="c"*64);texts=[x["spanish_text"] for x in value["rounds"]];self.assertEqual(texts[0],DESCRIPTION);self.assertEqual(texts[1],DESCRIPTION+" Puedo ver un monumento o elemento histórico.");self.assertEqual(texts[2],texts[1]+" No puedo ver una iglesia o lugar de culto desde mi posición.");self.assertEqual(texts[3],texts[2]+" No puedo ver un parque o jardín desde mi posición.");self.assertEqual(value["artifact_id"],artifact_id(value));self.assertFalse(value["provenance"]["english_chaining_used"])
 def test_each_round_reconstructs_from_spanish_sources(self):
  q,h,qhash=packages();value=build_from_packages(q,h,"I01",question_package_sha256=qhash,human_package_sha256="c"*64);self.assertTrue(all(row["spanish_text"].startswith(DESCRIPTION) for row in value["rounds"]));self.assertNotIn("English",json.dumps(value));self.assertEqual([len(x["clarifications"]) for x in value["rounds"]],[0,1,2,3])
 def test_unknown_unobservable_ambiguous_are_traced_not_factual(self):
  answers=[("No puedo comprobarlo","unobservable"),("Quizá","unknown"),("Sí, aunque quizá no","ambiguous")];q,h,qhash=packages(answers);value=build_from_packages(q,h,"I01",question_package_sha256=qhash,human_package_sha256="c"*64);self.assertTrue(all(row["spanish_text"]==DESCRIPTION for row in value["rounds"]));self.assertEqual([len(x["omitted_noninformative_turns"]) for x in value["rounds"]],[0,1,2,3])
 def test_rejects_unreviewed_or_leaky_submission(self):
  for field,value in (("review_status","pending"),("rankings_visible",True),("ground_truth_visible",True),("future_questions_visible",True),("external_context_used",True)):
   q,h,qhash=packages();h["submissions"][0][field]=value
   with self.assertRaises(DialogueMultiqueryError):build_from_packages(q,h,"I01",question_package_sha256=qhash,human_package_sha256="c"*64)
 def test_rejects_hash_question_package_and_turn_mismatch(self):
  q,h,qhash=packages();h["submissions"][0]["question_package_sha256"]="0"*64
  with self.assertRaises(DialogueMultiqueryError):build_from_packages(q,h,"I01",question_package_sha256=qhash,human_package_sha256="c"*64)
  q,h,qhash=packages();h["submissions"][0]["turns"][0]["question"]="otra"
  with self.assertRaises(DialogueMultiqueryError):build_from_packages(q,h,"I01",question_package_sha256=qhash,human_package_sha256="c"*64)
  q,h,qhash=packages();h["submissions"][0]["turns"][0]["answer_kind"]="negation"
  with self.assertRaises(DialogueMultiqueryError):build_from_packages(q,h,"I01",question_package_sha256=qhash,human_package_sha256="c"*64)
 def test_historical_artifacts_are_not_inputs_or_modified(self):
  before=hashlib.sha256(Path("results/generated/dialogue-v3-en-cartographic-queries-composed-v2/queries.json").read_bytes()).hexdigest();q,h,qhash=packages();build_from_packages(q,h,"I01",question_package_sha256=qhash,human_package_sha256="c"*64);after=hashlib.sha256(Path("results/generated/dialogue-v3-en-cartographic-queries-composed-v2/queries.json").read_bytes()).hexdigest();self.assertEqual(before,after);self.assertEqual(before,"0cefcc61ece14e509641d61a31a7d63a0dec61be72bc397a1fd8408c64bb5f15")
if __name__=="__main__":unittest.main()
