"""Orquestación terminal CPU-inyectable del worker visual D106."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any,Mapping
from jsonschema import Draft202012Validator
from research.dialogue_visual_generative_v1 import fail_closed_stop,file_sha256
from research.dialogue_visual_uncertainty_d106 import materialize
from research.visual_question_telemetry_v1 import TelemetryRecorder,write_emergency_error,write_json_atomic

DIAGNOSTIC_CONTRACT='dialogue-visual-generation-diagnostic-d106-v1';RAW_LIMIT=4096
class D106WorkerError(RuntimeError):pass

def ensure_fresh_output_root(root:Path)->None:
 root.mkdir(parents=True,exist_ok=True)
 forbidden=('commit.json','response.json','telemetry.json','generation-diagnostic.json','emergency-error.json')
 if any((root/name).exists() for name in forbidden):raise D106WorkerError('output-root contiene artefactos de ejecución previos')

def diagnostic_document(*,request_id:str,context_id:str,profile_identity:Mapping[str,Any],raw:str,output_tokens:int,max_new_tokens:int,termination_reason:str,decoder_metrics:Mapping[str,Any])->dict[str,Any]:
 encoded=raw.encode();return {'schema_version':'1.0','contract_version':DIAGNOSTIC_CONTRACT,'request_id':request_id,'context_id':context_id,'profile_identity':dict(profile_identity),'raw_output':raw[:RAW_LIMIT],'raw_output_sha256':hashlib.sha256(encoded).hexdigest(),'raw_output_truncated_for_persistence':len(raw)>RAW_LIMIT,'persisted_characters':min(len(raw),RAW_LIMIT),'output_tokens':output_tokens,'max_new_tokens':max_new_tokens,'termination_reason':termination_reason,'structured_decoder':{'engine':'xgrammar','metrics':dict(decoder_metrics)},'validation':{'json_syntax':False,'json_schema':False,'semantic_contract':False,'materialization':False,'error_type':None,'error_message':None},'automatic_retry':False}

def process_decoded_output(*,raw:str,output_tokens:int,max_new_tokens:int,termination_reason:str,decoder_metrics:Mapping[str,Any],request:Mapping[str,Any],context:Mapping[str,Any],aliases:Mapping[str,Any],schema:Mapping[str,Any],profile_identity:Mapping[str,Any],recorder:TelemetryRecorder,output_root:Path,diagnostic_schema:Mapping[str,Any]|None=None)->dict[str,Any]:
 diagnostic=diagnostic_document(request_id=request['request_id'],context_id=context['context_id'],profile_identity=profile_identity,raw=raw,output_tokens=output_tokens,max_new_tokens=max_new_tokens,termination_reason=termination_reason,decoder_metrics=decoder_metrics);diagnostic_path=output_root/'generation-diagnostic.json';
 if diagnostic_schema is not None:Draft202012Validator(diagnostic_schema).validate(diagnostic)
 write_json_atomic(diagnostic_path,diagnostic)
 try:
  payload=json.loads(raw);diagnostic['validation']['json_syntax']=True;Draft202012Validator(schema).validate(payload);diagnostic['validation']['json_schema']=True;decision=materialize(payload,context,aliases);diagnostic['validation']['semantic_contract']=True;diagnostic['validation']['materialization']=True
  if diagnostic_schema is not None:Draft202012Validator(diagnostic_schema).validate(diagnostic)
  write_json_atomic(diagnostic_path,diagnostic)
  response={'schema_version':'1.0','contract_version':'dialogue-visual-uncertainty-worker-response-v1','request_id':request['request_id'],'context_id':context['context_id'],'profile_identity':dict(profile_identity),'decision':decision,'input_tokens':recorder.document['input']['input_tokens'],'output_tokens':output_tokens,'generation_diagnostic_path':'generation-diagnostic.json','automatic_retry':False};response_result=write_json_atomic(output_root/'response.json',response);recorder.complete_stage('decision_validation');recorder.finish(status='completed');telemetry_sha=file_sha256(recorder.path);diagnostic_sha=file_sha256(diagnostic_path);write_json_atomic(output_root/'commit.json',{'schema_version':'1.0','contract_version':'dialogue-visual-worker-commit-v2','status':'committed','request_id':request['request_id'],'context_id':context['context_id'],'profile_identity':dict(profile_identity),'response_sha256':response_result.payload_sha256,'telemetry_sha256':telemetry_sha,'generation_diagnostic_sha256':diagnostic_sha,'automatic_retry':False});return decision
 except Exception as error:
  diagnostic['validation']['error_type']=type(error).__name__;diagnostic['validation']['error_message']=str(error)[:1000]
  if diagnostic_schema is not None:Draft202012Validator(diagnostic_schema).validate(diagnostic)
  write_json_atomic(diagnostic_path,diagnostic);raise

def publish_failure(*,error:BaseException,request:Mapping[str,Any],context:Mapping[str,Any],profile_identity:Mapping[str,Any],recorder:TelemetryRecorder,output_root:Path,timeout:bool=False)->None:
 secondary=[]
 try:recorder.finish(status='timeout' if timeout else 'failed',timeout_stage=recorder.document.get('active_stage') if timeout else None,error_type=type(error).__name__,error_message=str(error))
 except Exception as child:secondary.append(child)
 try:write_json_atomic(output_root/'response.json',{'schema_version':'1.0','contract_version':'dialogue-visual-uncertainty-worker-response-v1','request_id':request['request_id'],'context_id':context['context_id'],'profile_identity':dict(profile_identity),'decision':fail_closed_stop('WORKER_TIMEOUT' if timeout else 'OUTPUT_INVALID'),'error_type':type(error).__name__,'error_message':str(error)[:1000],'automatic_retry':False})
 except Exception as child:secondary.append(child)
 write_emergency_error(output_root/'emergency-error.json',primary=error,request_id=request.get('request_id'),context_id=context.get('context_id'),active_stage=recorder.document.get('active_stage'),completed_stage=recorder.document.get('completed_stage'),secondary_errors=tuple(secondary))
