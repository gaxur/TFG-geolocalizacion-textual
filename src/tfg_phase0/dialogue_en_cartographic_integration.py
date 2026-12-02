"""Integración explícita ES -> en_cartographic -> CT2L -> pregunta DialogueVPR."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib,json
from typing import Any,Mapping,Protocol,Sequence
from .dialogue_multiquery import DialogueMultiqueryError,canonical
from .dialogue_spanish_accumulation import build_accumulation,sha
from .f5_text_transform import GenerationConfig,TextTransformer,validate_transformation
from .interactive_dialogue import DialoguePolicyConfig,F3EvidenceIndex,QuestionIntent,_validate_ranking_document,cluster_ranked_candidates,compare_rankings,select_question_intent
from .interactive_dialogue_multiturn import interpret_answer
CONTRACT="dialogue-en-cartographic-integration-v1"
@dataclass(frozen=True)
class SpanishRoundSource:
 query_id:str;round_index:int;spanish_text:str;spanish_text_sha256:str;available_turns:tuple[int,...];source_artifact_id:str|None
@dataclass(frozen=True)
class CompiledRetrievalQuery:
 query_id:str;round_index:int;variant:str;text:str;language:str;text_sha256:str;source_spanish_sha256:str;transformer:Mapping[str,Any];validation:Mapping[str,Any]
class RetrievalQueryCompiler(Protocol):
 @property
 def metadata(self)->Mapping[str,Any]:...
 def compile(self,source:SpanishRoundSource)->CompiledRetrievalQuery:...
class ExhaustiveRetriever(Protocol):
 gallery_id:str
 @property
 def metadata(self)->Mapping[str,Any]:...
 def retrieve_full(self,*,query_id:str,text:str,language:str)->dict[str,Any]:...
class EnCartographicQueryCompiler:
 def __init__(self,transformer:TextTransformer,generation:GenerationConfig=GenerationConfig(),protected_toponyms:Mapping[str,Sequence[str]]|None=None):self.transformer=transformer;self.generation=generation;self.protected=protected_toponyms or {};self.calls=[];self.last_attempt=None
 @property
 def metadata(self):return {"adapter":"en-cartographic-query-compiler-v1","task":"translate_en_cartographic","transformer":self.transformer.metadata.__dict__,"calls":list(self.calls)}
 def compile(self,source):
  protected=self.protected.get(source.query_id,());result=self.transformer.transform(source.spanish_text,"translate_en_cartographic",protected,self.generation);validation=validate_transformation(source.spanish_text,result.text,"translate_en_cartographic",protected,self.generation);self.last_attempt={"query_id":source.query_id,"round_index":source.round_index,"source_spanish_sha256":source.spanish_text_sha256,"text":result.text,"raw_output":result.raw_output,"output_sha256":sha(result.text),"duration_ms":result.duration_ms,"validation":validation}
  if not validation["structurally_valid"]:raise DialogueMultiqueryError("transformación en_cartographic inválida")
  row={"round_index":source.round_index,"source_spanish_sha256":source.spanish_text_sha256,"output_sha256":sha(result.text),"duration_ms":result.duration_ms};self.calls.append(row);return CompiledRetrievalQuery(f"{source.query_id}-E{source.round_index}",source.round_index,"en_cartographic",result.text,"en",row["output_sha256"],source.spanish_text_sha256,self.metadata,validation)
def source_from_accumulation(accumulation:Mapping[str,Any],row:Mapping[str,Any])->SpanishRoundSource:return SpanishRoundSource(accumulation["query_id"],row["round"],row["spanish_text"],row["spanish_text_sha256"],tuple(row["available_turns"]),accumulation.get("artifact_id"))
def _ranking(retriever,compiled):
 ranking=retriever.retrieve_full(query_id=compiled.query_id,text=compiled.text,language=compiled.language);_validate_ranking_document(ranking,retriever.gallery_id);return ranking
def _round(source,compiled,ranking):return {"round":source.round_index,"spanish_source":source.__dict__,"compiled_query":compiled.__dict__,"ranking":ranking,"ranking_sha256":hashlib.sha256(canonical(ranking)).hexdigest()}
def integration_id(document):return "dialogue-en-cartographic-integration-sha256-"+hashlib.sha256(canonical({k:document[k] for k in ("contract_version","status","trajectory_kind","query_id","rounds","provenance")})).hexdigest()
def run_paired_frozen_trajectory(*,accumulation:Mapping[str,Any],compiler:RetrievalQueryCompiler,literal_retriever:ExhaustiveRetriever,en_retriever:ExhaustiveRetriever)->dict[str,Any]:
 rounds=[]
 for row in accumulation["rounds"]:
  source=source_from_accumulation(accumulation,row);literal=literal_retriever.retrieve_full(query_id=f"{source.query_id}-R{source.round_index}",text=source.spanish_text,language="es");_validate_ranking_document(literal,literal_retriever.gallery_id);compiled=compiler.compile(source);english=_ranking(en_retriever,compiled);rounds.append({**_round(source,compiled,english),"literal_ranking":literal,"literal_ranking_sha256":hashlib.sha256(canonical(literal)).hexdigest(),"comparison":compare_rankings(literal,english)})
 document={"schema_version":"1.0","contract_version":CONTRACT,"run_id":"","status":"completed","trajectory_kind":"paired_frozen","query_id":accumulation["query_id"],"rounds":rounds,"provenance":{"questions_frozen_before_rankings":True,"rankings_used_for_question_selection":False,"ground_truth_used":False,"english_chaining_used":False,"same_spanish_source_between_arms":True}};document["run_id"]=integration_id(document);return document
def summarize_paired_deltas(rows:Sequence[Mapping[str,Any]])->dict[str,Any]:
 values=[float(row["en_value"])-float(row["literal_value"]) for row in rows]
 ordered=sorted(values);n=len(values);median=None if not values else ordered[n//2] if n%2 else (ordered[n//2-1]+ordered[n//2])/2
 return {"query_count":n,"mean_delta":sum(values)/n if n else None,"median_delta":median,"improved":sum(value<0 for value in values),"worsened":sum(value>0 for value in values),"tied":sum(value==0 for value in values),"deltas":values,"unit":"query_observation","turns_are_repeated_measures":True}
class AdaptiveEnCartographicDialogueOrchestrator:
 def __init__(self,*,retriever:ExhaustiveRetriever,compiler:RetrievalQueryCompiler,evidence:F3EvidenceIndex,policy:DialoguePolicyConfig=DialoguePolicyConfig(),max_questions:int=3):self.retriever=retriever;self.compiler=compiler;self.evidence=evidence;self.policy=policy;self.max_questions=max_questions
 def start(self,*,query_id:str,description:str)->dict[str,Any]:
  accumulation=build_accumulation(description=description,query_id=query_id,turns=[],source_hashes={"description_sha256":sha(description),"question_package_sha256":"adaptive-not-frozen","human_package_sha256":"adaptive-live"});source=source_from_accumulation(accumulation,accumulation["rounds"][0]);compiled=self.compiler.compile(source);ranking=_ranking(self.retriever,compiled);session={"schema_version":"1.0","contract_version":CONTRACT,"run_id":"","status":"awaiting_answer","trajectory_kind":"adaptive_en_ranking","query_id":query_id,"description":description,"turns":[],"answers":[],"claims":[],"rounds":[_round(source,compiled,ranking)],"current_ranking":ranking,"provenance":{"question_selection_ranking_variant":"en_cartographic","ground_truth_used":False,"english_chaining_used":False,"questions_frozen_before_rankings":False}};self._select(session);session["run_id"]=integration_id(session);return session
 def answer(self,session:Mapping[str,Any],answer:str)->dict[str,Any]:
  if session["status"]!="awaiting_answer" or not session["turns"] or session["turns"][-1].get("answer") is not None:raise DialogueMultiqueryError("sesión no espera respuesta")
  result=json.loads(json.dumps(session));turn=result["turns"][-1];q=turn["question"];intent=QuestionIntent(q["intent_id"],q["feature"],q["label"],tuple(q["supported_hypothesis_ids"]),tuple(q["unknown_hypothesis_ids"]),tuple(q["evidence_refs"]),q["question"],());interpreted=interpret_answer(answer,intent,result["claims"]);turn["answer"]={"literal":answer,"sha256":sha(answer),"interpretation":interpreted};result["answers"].append({"turn_index":turn["index"],"literal":answer,"sha256":sha(answer)})
  if interpreted["kind"]=="stop" or interpreted.get("conflict"):result["status"]="completed";result["stop_reason"]="human_requested_stop" if interpreted["kind"]=="stop" else "unresolvable_contradiction";result["run_id"]=integration_id(result);return result
  if interpreted["informative"]:
   result["claims"].append({"claim_id":f"claim-{turn['index']:03d}","feature":intent.feature,"label":intent.label,"polarity":interpreted["polarity"],"active":True});reviewed_turns=[]
   for existing in result["turns"]:
    if existing.get("answer") is None:continue
    reviewed_turns.append({"turn_index":existing["index"],"question":existing["question"]["question"],"question_sha256":existing["question"]["question_sha256"],"intent_family":existing["question"]["feature"],"label":existing["question"]["label"],"answer_literal":existing["answer"]["literal"],"answer_sha256":existing["answer"]["sha256"],"answer_kind":existing["answer"]["interpretation"]["kind"],"review_status":"reviewed","human_attested":True})
   if len(result["turns"])>=self.max_questions:
    accumulation=build_accumulation(description=result["description"],query_id=result["query_id"],turns=reviewed_turns,source_hashes={"description_sha256":sha(result["description"]),"question_package_sha256":"adaptive-live","human_package_sha256":"adaptive-live"});result["terminal_spanish_round"]=accumulation["rounds"][-1];result["status"]="completed";result["stop_reason"]="max_questions_reached";result["run_id"]=integration_id(result);return result
   accumulation=build_accumulation(description=result["description"],query_id=result["query_id"],turns=reviewed_turns,source_hashes={"description_sha256":sha(result["description"]),"question_package_sha256":"adaptive-live","human_package_sha256":"adaptive-live"});source=source_from_accumulation(accumulation,accumulation["rounds"][-1]);compiled=self.compiler.compile(source);ranking=_ranking(self.retriever,compiled);result["rounds"].append(_round(source,compiled,ranking));result["current_ranking"]=ranking
  if len(result["turns"])>=self.max_questions:result["status"]="completed";result["stop_reason"]="max_questions_reached"
  else:self._select(result)
  result["run_id"]=integration_id(result);return result
 def _select(self,session):
  hypotheses=cluster_ranked_candidates(session["current_ranking"],self.evidence,reserve_size=self.policy.reserve_size,radius_m=self.policy.cluster_radius_m);used={t["question"]["feature"] for t in session["turns"]};description=session["description"]+" "+" ".join(("Puedo ver " if c["polarity"]=="positive" else "No puedo ver ")+c["label"] for c in session["claims"]);intent=select_question_intent(description,hypotheses,self.policy)
  if intent is None or intent.feature in used:session["status"]="completed";session["stop_reason"]="no_discriminative_question";return
  session["turns"].append({"index":len(session["turns"])+1,"input_ranking_sha256":hashlib.sha256(canonical(session["current_ranking"])).hexdigest(),"question":{"intent_id":intent.intent_id,"feature":intent.feature,"label":intent.label,"question":intent.deterministic_question,"question_sha256":sha(intent.deterministic_question),"supported_hypothesis_ids":list(intent.supported_hypothesis_ids),"unknown_hypothesis_ids":list(intent.unknown_hypothesis_ids),"evidence_refs":list(intent.evidence_refs)},"answer":None})
