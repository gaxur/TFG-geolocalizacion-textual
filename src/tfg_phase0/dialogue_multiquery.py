"""Contratos CPU para preparar una evaluación DialogueVPR multi-consulta."""
from __future__ import annotations
import hashlib,json,re
from typing import Any,Mapping
from .validation import validate_document
FORBIDDEN={"ground_truth","reference","latitude","longitude","coordinates","ranking","rankings","prediction","candidate_id","correct_candidate","target_candidate_id"}
COORD_RE=re.compile(r"(?<!\w)[+-]?\d{1,3}[.,]\d{3,}")
class DialogueMultiqueryError(ValueError):pass
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def _id(document,prefix,keys):return prefix+hashlib.sha256(canonical({key:document[key] for key in keys})).hexdigest()
def dataset_id(document):return _id(document,"dialogue-multiquery-dataset-sha256-",("contract_version","dataset_version","status","partition","query_order","policy","blinding","queries"))
def protocol_id(document):return _id(document,"dialogue-multiquery-protocol-sha256-",("contract_version","status","dataset","arms","question_policy","text_transform","retrieval","metrics","execution_budget","reference_opening_policy"))
def human_package_id(document):return _id(document,"dialogue-multiquery-human-package-sha256-",("contract_version","status","collection_mode","instructions_sha256","blinding","submissions"))
def _forbidden(value):
 if isinstance(value,Mapping):return any(str(k).casefold() in FORBIDDEN or _forbidden(v) for k,v in value.items())
 if isinstance(value,list):return any(_forbidden(x) for x in value)
 return False
def validate_dataset(document:Mapping[str,Any],*,minimum_eligible:int=12)->dict[str,Any]:
 validate_document(document,"dialogue_multiquery_dataset")
 if document["dataset_id"]!=dataset_id(document):raise DialogueMultiqueryError("dataset_id divergente")
 if _forbidden(document):raise DialogueMultiqueryError("dataset operativo contiene señal de evaluación")
 queries=document["queries"];ids=[q["query_id"] for q in queries]
 if ids!=document["query_order"] or len(ids)!=len(set(ids)):raise DialogueMultiqueryError("orden o IDs de consultas incompatibles")
 locations={}
 for query in queries:
  if hashlib.sha256(query["description"].encode()).hexdigest()!=query["description_sha256"] or COORD_RE.search(query["description"]):raise DialogueMultiqueryError("descripción inválida o con coordenadas")
  previous=locations.setdefault(query["location_id"],query["derivation_group_id"])
  if previous!=query["derivation_group_id"]:raise DialogueMultiqueryError("location_id cruza grupos")
  if [t["turn_index"] for t in query["turns"]]!=list(range(1,len(query["turns"])+1)):raise DialogueMultiqueryError("turnos no consecutivos")
  for turn in query["turns"]:
   if hashlib.sha256(turn["question"].encode()).hexdigest()!=turn["question_sha256"] or hashlib.sha256(turn["answer_literal"].encode()).hexdigest()!=turn["answer_sha256"]:raise DialogueMultiqueryError("hash de pregunta/respuesta divergente")
 eligible=[q for q in queries if q["eligibility"]=="eligible" and len(q["turns"])>0 and all(t["human_attested"] and t["review_status"]=="reviewed" for t in q["turns"])]
 ready=document["status"]=="frozen" and len(eligible)>=minimum_eligible and len(eligible)==len(queries)
 return {"query_count":len(queries),"eligible_count":len(eligible),"minimum_eligible":minimum_eligible,"ready_for_inference":ready,"blocking_reasons":([] if ready else ["dataset_not_frozen_or_insufficient_verified_dialogues"])}
def validate_protocol(document:Mapping[str,Any],dataset:Mapping[str,Any])->dict[str,Any]:
 validate_document(document,"dialogue_multiquery_protocol")
 if document["protocol_id"]!=protocol_id(document):raise DialogueMultiqueryError("protocol_id divergente")
 if document["dataset"]!={"dataset_id":dataset["dataset_id"],"sha256":hashlib.sha256(canonical(dataset)).hexdigest()}:raise DialogueMultiqueryError("protocolo no corresponde al dataset")
 summary=validate_dataset(dataset);frozen=document["status"]=="frozen_before_rankings_and_reference_access" and summary["ready_for_inference"]
 return {"protocol_frozen":frozen,"ready_for_inference":frozen,"blocking_reasons":([] if frozen else ["protocol_or_dataset_not_frozen"])}
def validate_human_package(document:Mapping[str,Any])->dict[str,Any]:
 validate_document(document,"dialogue_multiquery_human_package")
 if document["package_id"]!=human_package_id(document):raise DialogueMultiqueryError("package_id divergente")
 submissions=document["submissions"]
 complete=[]
 for row in submissions:
  if _forbidden(row):raise DialogueMultiqueryError("paquete humano contiene señal prohibida")
  if row.get("review_status")=="reviewed" and row.get("human_attested") is True and row.get("rankings_visible") is False and row.get("ground_truth_visible") is False:complete.append(row)
 return {"submission_count":len(submissions),"reviewed_human_count":len(complete),"frozen":document["status"]=="frozen","ready":document["status"]=="frozen" and len(complete)==len(submissions) and bool(submissions)}
