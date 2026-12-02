#!/usr/bin/env python3
"""Worker D105 compacto con XGrammar; bloqueado sin perfil aprobado."""
from __future__ import annotations
import argparse,hashlib,importlib.metadata,json,platform,signal,sys,time
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from jsonschema import Draft202012Validator
from research.dialogue_visual_compact_d105 import validate_compact
from research.dialogue_visual_generative_v1 import artifact_sha256,file_sha256,fail_closed_stop
from research.visual_question_telemetry_v1 import GenerationTelemetryStreamer,InstrumentedLogitsProcessor,TelemetryRecorder,generate_with_logits_processor_telemetry,write_emergency_error,write_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor,build_xgrammar_profile,compile_json_schema,resolve_text_vocab_size
def load(path):return json.loads(path.read_text())
def system_memory():
 values={line.split(':',1)[0]:int(line.split(':',1)[1].strip().split()[0])*1024 for line in Path('/proc/meminfo').read_text().splitlines()};return {'total_bytes':values['MemTotal'],'available_bytes':values['MemAvailable'],'swap_total_bytes':values['SwapTotal'],'swap_free_bytes':values['SwapFree']}
def cuda_memory(torch):return {'allocated_bytes':int(torch.cuda.memory_allocated()),'reserved_bytes':int(torch.cuda.memory_reserved()),'peak_allocated_bytes':int(torch.cuda.max_memory_allocated()),'peak_reserved_bytes':int(torch.cuda.max_memory_reserved())}
def resources(torch=None):
 try:return {'cuda':cuda_memory(torch) if torch else None,'system':system_memory()}
 except Exception:return None
class WorkerTimeout(TimeoutError):pass
@contextmanager
def deadline(seconds,stage):
 def handler(signum,frame):raise WorkerTimeout(f'{stage}_timeout')
 old=signal.signal(signal.SIGALRM,handler);signal.alarm(seconds)
 try:yield
 finally:signal.alarm(0);signal.signal(signal.SIGALRM,old)
def main():
 p=argparse.ArgumentParser();p.add_argument('--profile',type=Path,required=True);p.add_argument('--policy',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--authorized-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args();profile=load(a.profile);schema_profile=load(ROOT/'schemas/dialogue_visual_compact_profile_d105.schema.json');Draft202012Validator(schema_profile).validate(profile)
 if not profile['approved'] or not profile['gpu_inference_permitted']:
  if a.validate_only:print(json.dumps(fail_closed_stop('POLICY_BLOCKED'),sort_keys=True));return 0
  raise SystemExit('perfil D105 no autorizado')
 files={'policy_sha256':a.policy,'worker_sha256':Path(__file__),'telemetry_sha256':ROOT/'research/visual_question_telemetry_v1.py','compact_module_sha256':ROOT/'research/dialogue_visual_compact_d105.py','xgrammar_adapter_sha256':ROOT/'src/tfg_phase0/xgrammar_guidance.py','profile_schema_sha256':ROOT/'schemas/dialogue_visual_compact_profile_d105.schema.json','decision_schema_sha256':a.root/'decision-schema.json','request_sha256':a.root/'request.json','context_sha256':a.root/'context.json','alias_map_sha256':a.root/'alias-map.json','cache_manifest_sha256':a.root/'cache-manifest.json','inventory_sha256':a.inventory}
 if any(profile[key]!=file_sha256(path) for key,path in files.items()) or profile['model_snapshot_sha256']!=artifact_sha256(a.model_root):raise SystemExit('perfil D105 divergente')
 dependencies={'python':platform.python_version(),'torch':importlib.metadata.version('torch'),'transformers':importlib.metadata.version('transformers'),'tokenizers':importlib.metadata.version('tokenizers'),'xgrammar':importlib.metadata.version('xgrammar')}
 if profile['dependency_identity']!=dependencies:raise SystemExit('dependencias D105 divergentes')
 if a.validate_only:return 0
 request=load(a.root/'request.json');context=load(a.root/'context.json');aliases=load(a.root/'alias-map.json');schema=load(a.root/'decision-schema.json');cache=load(a.root/'cache-manifest.json');cache_assets=cache['assets'];image_paths=[]
 if hashlib.sha256(request['prompt'].encode()).hexdigest()!=request['prompt_sha256']:raise SystemExit('prompt D105 divergente')
 for image in request['images']:
  row=cache_assets[image['image_id']];path=(a.authorized_root/row['logical_path']).resolve()
  if file_sha256(path)!=image['sha256']:raise SystemExit('imagen D105 divergente')
  image_paths.append(path)
 import torch
 from PIL import Image
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 identity={'profile_id':profile['profile_id'],'profile_sha256':file_sha256(a.profile),'profile_canonical_sha256':hashlib.sha256(json.dumps(profile,sort_keys=True,separators=(',',':')).encode()).hexdigest()};recorder=TelemetryRecorder(a.output_root/'telemetry.json',profile_identity=identity,request_id=request['request_id'],context_id=context['context_id']);recorder.record_generation_limit(128);recorder.record_input(image_count=4);model=processor=inputs=generated=structured=streamer=None
 try:
  recorder.start_stage('model_load');started=time.perf_counter();processor=AutoProcessor.from_pretrained(a.model_root,local_files_only=True);config=AutoConfig.from_pretrained(a.model_root,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_root,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();recorder.complete_stage('model_load');torch.cuda.reset_peak_memory_stats();recorder.record_resources('after_load',resources(torch))
  recorder.start_stage('image_decode');content=[];dimensions=[]
  for path in image_paths:
   with Image.open(path) as source:dimensions.append([source.width,source.height]);content.append({'type':'image','image':source.convert('RGB').copy()})
  recorder.record_input(original_dimensions=dimensions);recorder.complete_stage('image_decode');content.append({'type':'text','text':request['prompt']});recorder.start_stage('multimodal_processing');inputs=processor.apply_chat_template([{'role':'user','content':content}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);grid=inputs.get('image_grid_thw');merge=processor.image_processor.merge_size;recorder.record_input(input_tokens=int(inputs.input_ids.shape[1]),pixel_values_shape=list(inputs.pixel_values.shape),image_grid_thw=grid.tolist(),visual_tokens=int(grid.prod(dim=1).sum().item()//(merge**2)),processor={'size':processor.image_processor.size,'patch_size':processor.image_processor.patch_size,'merge_size':merge,'min_pixels':getattr(processor.image_processor,'min_pixels',None),'max_pixels':getattr(processor.image_processor,'max_pixels',None)});recorder.complete_stage('multimodal_processing');recorder.record_resources('after_multimodal_processing',resources(torch))
  recorder.start_stage('guidance_setup');vocab=resolve_text_vocab_size(config);xprofile=build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=vocab,stop_token_ids=(151643,151645));compiled=compile_json_schema(xprofile,schema);structured=InstrumentedLogitsProcessor(build_transformers_logits_processor(compiled),recorder);streamer=GenerationTelemetryStreamer(recorder,input_token_count=int(inputs.input_ids.shape[1]));recorder.complete_stage('guidance_setup');recorder.start_stage('generation');begin=time.perf_counter()
  with deadline(90,'generation'),torch.inference_mode():generated=generate_with_logits_processor_telemetry(model=model,inputs=inputs,max_new_tokens=128,logits_processor=structured,streamer=streamer)
  torch.cuda.synchronize();recorder.complete_stage('generation');recorder.record_structured_decoder(structured.metrics_snapshot());recorder.record_resources('after_generation',resources(torch));recorder.start_stage('decode');output=generated[:,inputs.input_ids.shape[1]:];raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];recorder.complete_stage('decode');recorder.start_stage('decision_validation');payload=json.loads(raw);Draft202012Validator(schema).validate(payload);decision=validate_compact(payload,context,aliases);recorder.complete_stage('decision_validation');response={'schema_version':'1.0','contract_version':'dialogue-visual-compact-worker-response-v1','request_id':request['request_id'],'decision':decision,'input_tokens':int(inputs.input_ids.shape[1]),'output_tokens':int(output.shape[1]),'automatic_retry':False};response_result=write_json_atomic(a.output_root/'response.json',response);recorder.finish(status='completed');write_json_atomic(a.output_root/'commit.json',{'schema_version':'1.0','contract_version':'dialogue-visual-worker-commit-v1','request_id':request['request_id'],'response_sha256':response_result.payload_sha256,'telemetry_sha256':file_sha256(recorder.path),'status':'committed','automatic_retry':False});return 0
 except Exception as error:
  secondary=[]
  try:
   if structured is not None:recorder.record_structured_decoder(structured.metrics_snapshot())
   recorder.record_resources('at_failure',resources(torch));recorder.finish(status='failed',error_type=type(error).__name__,error_message=str(error))
  except Exception as child:secondary.append(child)
  try:write_json_atomic(a.output_root/'response.json',{'schema_version':'1.0','contract_version':'dialogue-visual-compact-worker-response-v1','request_id':request['request_id'],'decision':fail_closed_stop('OUTPUT_INVALID'),'error_type':type(error).__name__,'error_message':str(error)[:1000],'automatic_retry':False})
  except Exception as child:secondary.append(child)
  write_emergency_error(a.output_root/'emergency-error.json',primary=error,request_id=request['request_id'],context_id=context['context_id'],active_stage=recorder.document.get('active_stage'),completed_stage=recorder.document.get('completed_stage'),secondary_errors=tuple(secondary));return 1
 finally:
  if model is not None:
   del generated,inputs,model,processor
   import gc;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':raise SystemExit(main())
