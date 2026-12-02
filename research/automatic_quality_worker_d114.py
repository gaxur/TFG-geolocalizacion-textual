"""Materialización terminal D114, inyectable y sin dependencia de modelo."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any,Mapping
from jsonschema import Draft202012Validator
from research.automatic_quality_contract_d114 import process_raw_observation
from research.visual_signal_infrastructure_d1131 import build_prediction,digest,file_sha256
from research.visual_question_telemetry_v1 import write_json_atomic
RAW_LIMIT=512
def process_quality_generation(*,raw:str,output_tokens:int,max_new_tokens:int,termination_reason:str,decoder_metrics:Mapping[str,Any],candidate_id:str,image_id:str,image_sha256:str,schema:Mapping[str,Any],evaluator,output_root:Path)->dict[str,Any]:
 output_root.mkdir(parents=True,exist_ok=True)
 if any((output_root/name).exists() for name in ('diagnostic.json','observation.json','prediction.json','commit.json')):raise ValueError('output root D114 usado')
 observation,outcome=process_raw_observation(raw,schema,termination_reason=termination_reason);error_code=outcome.error_code
 diagnostic={'schema_version':'1.0','contract_version':'d114-quality-generation-diagnostic-v1','raw_output':raw[:RAW_LIMIT],'raw_output_sha256':hashlib.sha256(raw.encode()).hexdigest(),'raw_output_truncated_for_persistence':len(raw)>RAW_LIMIT,'persisted_characters':min(len(raw),RAW_LIMIT),'output_tokens':output_tokens,'maximum_new_tokens':max_new_tokens,'termination_reason':termination_reason,'structured_decoder':{'engine':'xgrammar','metrics':dict(decoder_metrics)},'validation':{'strict_json':observation is not None,'json_schema':observation is not None,'contract_invariants':observation is not None,'host_mapping':True,'error_code':error_code},'automatic_retry':False};write_json_atomic(output_root/'diagnostic.json',diagnostic)
 if observation is not None:write_json_atomic(output_root/'observation.json',{'schema_version':'1.0','contract_version':'d114-quality-observation-normalized-v1','observation':observation,'observation_sha256':digest(observation)})
 prediction=build_prediction(candidate_id=candidate_id,image_id=image_id,image_sha256=image_sha256,outcome=outcome,evaluator=evaluator,source='executed',cache_entry_sha256='0'*64);write_json_atomic(output_root/'prediction.json',prediction)
 commit={'schema_version':'1.0','contract_version':'d114-quality-worker-commit-v1','status':'committed','diagnostic_sha256':file_sha256(output_root/'diagnostic.json'),'observation_sha256':file_sha256(output_root/'observation.json') if (output_root/'observation.json').exists() else None,'prediction_sha256':file_sha256(output_root/'prediction.json'),'decision':outcome.decision,'automatic_retry':False};write_json_atomic(output_root/'commit.json',commit);return {'observation':observation,'outcome':outcome.as_dict(),'commit':commit}
