import copy,hashlib,json,unittest
from unittest.mock import patch
from src.tfg_phase0.dialogue_multiquery import DialogueMultiqueryError,dataset_id,human_package_id,protocol_id,validate_dataset,validate_human_package,validate_protocol
def query(i,eligible=True):
 text=f"Descripción humana {i}";question="¿Ves un monumento?";answer="Sí"
 return {"query_id":f"I{i:02d}","source_observation_id":f"obs-{i}","location_id":f"loc-{i}","derivation_group_id":f"group-{i}","description":text,"description_sha256":hashlib.sha256(text.encode()).hexdigest(),"language":"es","eligibility":"eligible" if eligible else "pending","exclusion_reasons":[],"turns":[{"turn_index":1,"question":question,"question_sha256":hashlib.sha256(question.encode()).hexdigest(),"intent_family":"monument","answer_literal":answer,"answer_sha256":hashlib.sha256(answer.encode()).hexdigest(),"answer_kind":"affirmation","human_attested":eligible,"review_status":"reviewed" if eligible else "pending","blindness":{"rankings_visible":False,"ground_truth_visible":False,"future_questions_visible":False,"external_context_used":False}}]}
def dataset(n=12,eligible=True,status="frozen"):
 queries=[query(i+1,eligible) for i in range(n)];doc={"schema_version":"1.0","contract_version":"dialogue-multiquery-dataset-v1","dataset_id":"","dataset_version":"fixture","status":status,"partition":"evaluation","query_order":[q["query_id"] for q in queries],"policy":{"question_policy_version":"fixture","max_questions":3,"arms":["literal_concatenation","en_cartographic"],"gallery_id":"madrid-50m","candidate_count":253},"blinding":{"rankings_present":False,"predictions_present":False,"candidate_information_present":False,"ground_truth_present":False,"coordinates_present":False},"queries":queries};doc["dataset_id"]=dataset_id(doc);return doc
class MultiqueryTests(unittest.TestCase):
 def validator(self,document,name):return None
 def test_ready_requires_twelve_frozen_verified_dialogues(self):
  with patch("src.tfg_phase0.dialogue_multiquery.validate_document",side_effect=self.validator):self.assertTrue(validate_dataset(dataset())["ready_for_inference"]);self.assertFalse(validate_dataset(dataset(11))["ready_for_inference"])
 def test_pending_human_answers_block(self):
  with patch("src.tfg_phase0.dialogue_multiquery.validate_document",side_effect=self.validator):self.assertFalse(validate_dataset(dataset(20,False,"template_not_collected"))["ready_for_inference"])
 def test_rejects_hash_coordinates_order_and_evaluation_leak(self):
  for mutation in (lambda d:d["queries"][0].update(description="40.415, -3.707"),lambda d:d["query_order"].reverse(),lambda d:d["queries"][0].update(ground_truth={})):
   doc=dataset();mutation(doc);doc["dataset_id"]=dataset_id(doc)
   with patch("src.tfg_phase0.dialogue_multiquery.validate_document",side_effect=self.validator):
    with self.assertRaises(DialogueMultiqueryError):validate_dataset(doc)
 def test_protocol_must_match_frozen_dataset(self):
  data=dataset();raw=hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest();protocol={"schema_version":"1.0","contract_version":"dialogue-multiquery-protocol-freeze-v1","protocol_id":"","status":"frozen_before_rankings_and_reference_access","dataset":{"dataset_id":data["dataset_id"],"sha256":raw},"arms":["A0_original","A1_en_cartographic","A2_dialogue_literal","A3_dialogue_en_cartographic"],"question_policy":{},"text_transform":{},"retrieval":{},"metrics":{},"execution_budget":{},"reference_opening_policy":{}};protocol["protocol_id"]=protocol_id(protocol)
  with patch("src.tfg_phase0.dialogue_multiquery.validate_document",side_effect=self.validator):self.assertTrue(validate_protocol(protocol,data)["ready_for_inference"])
 def test_empty_human_package_is_not_ready(self):
  package={"schema_version":"1.0","contract_version":"dialogue-multiquery-human-package-v1","package_id":"","status":"template_not_collected","collection_mode":"prospective_live_dialogue","instructions_sha256":"0"*64,"blinding":{"rankings_present":False,"predictions_present":False,"candidate_information_present":False,"ground_truth_present":False},"submissions":[]};package["package_id"]=human_package_id(package)
  with patch("src.tfg_phase0.dialogue_multiquery.validate_document",side_effect=self.validator):self.assertFalse(validate_human_package(package)["ready"])
 def test_question_package_schema_is_registered(self):
  from src.tfg_phase0.validation import validate_document
  package={"schema_version":"1.0","contract_version":"dialogue-multiquery-question-package-v1","package_id":"dialogue-multiquery-question-package-sha256-"+"0"*64,"status":"frozen","policy_sha256":"0"*64,"queries":[]}
  validate_document(package,"dialogue_multiquery_question_package")
if __name__=="__main__":unittest.main()
