"""Construcción determinista ES(q,t) desde preguntas y respuestas humanas revisadas."""
from __future__ import annotations
import hashlib,json
from typing import Any,Mapping,Sequence
from .dialogue_multiquery import DialogueMultiqueryError,canonical
from .interactive_dialogue import QuestionIntent
from .interactive_dialogue_multiturn import interpret_answer
CONTRACT="dialogue-spanish-accumulation-v1"
POLICY="description-first-chronological-clarifications-v1"
def sha(text):return hashlib.sha256(text.encode()).hexdigest()
def artifact_id(document):return "dialogue-spanish-accumulation-sha256-"+hashlib.sha256(canonical({k:document[k] for k in ("contract_version","status","query_id","policy_version","description","rounds","provenance")})).hexdigest()
def _intent(turn):return QuestionIntent("frozen-question",turn["intent_family"],turn["label"],(),(),(),turn["question"],())
def first_person_clarification(interpretation:Mapping[str,Any],label:str)->str|None:
 if not interpretation["informative"]:return None
 if interpretation["polarity"]=="positive":return f"Puedo ver {label}."
 if interpretation["polarity"]=="negative":return f"No puedo ver {label} desde mi posición."
 raise DialogueMultiqueryError("polaridad informativa incompatible")
def build_accumulation(*,description:str,query_id:str,turns:Sequence[Mapping[str,Any]],source_hashes:Mapping[str,str])->dict[str,Any]:
 if not description.strip() or sha(description)!=source_hashes.get("description_sha256"):raise DialogueMultiqueryError("descripción ausente o hash divergente")
 rounds=[{"round":0,"available_turns":[],"spanish_text":description.strip(),"spanish_text_sha256":sha(description.strip()),"clarifications":[],"omitted_noninformative_turns":[]}];claims=[];clarifications=[];omitted=[]
 for expected,turn in enumerate(turns,1):
  if turn["turn_index"]!=expected or sha(turn["question"])!=turn["question_sha256"] or sha(turn["answer_literal"])!=turn["answer_sha256"]:raise DialogueMultiqueryError("turno o hashes incompatibles")
  if turn.get("review_status")!="reviewed" or turn.get("human_attested") is not True:raise DialogueMultiqueryError("respuesta no revisada o no atestada")
  interpretation=interpret_answer(turn["answer_literal"],_intent(turn),claims);clarification=first_person_clarification(interpretation,turn["label"])
  if turn.get("answer_kind")!=interpretation["kind"]:raise DialogueMultiqueryError("answer_kind no corresponde al literal")
  if clarification is None:omitted.append({"turn_index":expected,"answer_kind":interpretation["kind"],"reason":"noninformative_no_factual_clarification"})
  else:
   clarifications.append({"turn_index":expected,"feature":turn["intent_family"],"polarity":interpretation["polarity"],"text":clarification,"text_sha256":sha(clarification),"question_sha256":turn["question_sha256"],"answer_sha256":turn["answer_sha256"]});claims.append({"claim_id":f"claim-{expected:03d}","feature":turn["intent_family"],"label":turn["label"],"polarity":interpretation["polarity"],"clarification":interpretation["clarification"],"active":True})
  text=" ".join([description.strip(),*[x["text"] for x in clarifications]])
  rounds.append({"round":expected,"available_turns":list(range(1,expected+1)),"spanish_text":text,"spanish_text_sha256":sha(text),"clarifications":json.loads(json.dumps(clarifications)),"omitted_noninformative_turns":json.loads(json.dumps(omitted))})
 document={"schema_version":"1.0","contract_version":CONTRACT,"artifact_id":"","status":"prepared_for_en_cartographic","query_id":query_id,"policy_version":POLICY,"description":{"text":description.strip(),"sha256":sha(description.strip())},"rounds":rounds,"provenance":{"question_package_sha256":source_hashes["question_package_sha256"],"human_package_sha256":source_hashes["human_package_sha256"],"rankings_used":False,"ground_truth_used":False,"mapillary_used":False,"english_chaining_used":False,"responses_modified":False}};document["artifact_id"]=artifact_id(document);return document
def build_from_packages(question_package:Mapping[str,Any],human_package:Mapping[str,Any],query_id:str,*,question_package_sha256:str,human_package_sha256:str)->dict[str,Any]:
 if question_package.get("contract_version")!="dialogue-multiquery-question-package-v1" or question_package.get("status")!="frozen":raise DialogueMultiqueryError("paquete de preguntas no congelado")
 if human_package.get("contract_version")!="dialogue-multiquery-human-package-v1" or human_package.get("status") not in {"reviewed","frozen"}:raise DialogueMultiqueryError("paquete humano no revisado")
 queries={x["query_id"]:x for x in question_package["queries"]};submissions={x["query_id"]:x for x in human_package["submissions"]}
 if query_id not in queries or query_id not in submissions:raise DialogueMultiqueryError("consulta ausente")
 q,s=queries[query_id],submissions[query_id]
 if s.get("question_package_id")!=question_package["package_id"] or s.get("question_package_sha256")!=question_package_sha256:raise DialogueMultiqueryError("submission pertenece a otro paquete de preguntas")
 if sha(q["description_es"])!=q["description_sha256"]:raise DialogueMultiqueryError("hash de descripción divergente")
 if s["review_status"]!="reviewed" or s["human_attested"] is not True or any(s[k] for k in ("rankings_visible","ground_truth_visible","future_questions_visible","external_context_used")):raise DialogueMultiqueryError("submission no ciega o no revisada")
 if [x["turn_index"] for x in q["turns"]]!=list(range(1,len(q["turns"])+1)) or [x["turn_index"] for x in s["turns"]]!=list(range(1,len(s["turns"])+1)) or len(q["turns"])!=len(s["turns"]):raise DialogueMultiqueryError("turnos incompletos o no consecutivos")
 qturns={x["turn_index"]:x for x in q["turns"]};turns=[]
 for answer in s["turns"]:
  question=qturns.get(answer["turn_index"])
  if question is None or answer["question"]!=question["question"] or answer["question_sha256"]!=question["question_sha256"] or answer["intent_family"]!=question["intent_family"]:raise DialogueMultiqueryError("respuesta no corresponde a pregunta")
  turns.append({**answer,"label":question["label"],"review_status":s["review_status"],"human_attested":s["human_attested"]})
 return build_accumulation(description=q["description_es"],query_id=query_id,turns=turns,source_hashes={"description_sha256":q["description_sha256"],"question_package_sha256":question_package_sha256,"human_package_sha256":human_package_sha256})
