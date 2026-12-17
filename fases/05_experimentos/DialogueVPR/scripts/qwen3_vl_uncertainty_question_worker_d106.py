#!/usr/bin/env python3
"""Worker GPU D106.1 con núcleo visual y cláusula host; fail-closed."""
from __future__ import annotations
import argparse,hashlib,importlib.metadata,json,platform,signal,sys
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from jsonschema import Draft202012Validator
from research.dialogue_visual_generative_v1 import artifact_sha256,file_sha256,fail_closed_stop
from research.dialogue_visual_worker_d106 import ensure_fresh_output_root,process_decoded_output,publish_failure
from research.visual_question_telemetry_v1 import GenerationTelemetryStreamer,InstrumentedLogitsProcessor,TelemetryRecorder,generate_with_logits_processor_telemetry
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor,build_xgrammar_profile,compile_json_schema,resolve_text_vocab_size
def load(path):return json.loads(path.read_text())
class WorkerTimeout(TimeoutError):pass
@contextmanager
def deadline(seconds,stage):
 def handler(signum,frame):raise WorkerTimeout(f'{stage}_timeout')
 old=signal.signal(signal.SIGALRM,handler);signal.alarm(seconds)
 try:yield
 finally:signal.alarm(0);signal.signal(signal.SIGALRM,old)
def system_memory():
 values={line.split(':',1)[0]:int(line.split(':',1)[1].strip().split()[0])*1024 for line in Path('/proc/meminfo').read_text().splitlines()};return {'total_bytes':values['MemTotal'],'available_bytes':values['MemAvailable'],'swap_total_bytes':values['SwapTotal'],'swap_free_bytes':values['SwapFree']}
def resources(torch=None):
 try:return {'cuda':{'allocated_bytes':int(torch.cuda.memory_allocated()),'reserved_bytes':int(torch.cuda.memory_reserved()),'peak_allocated_bytes':int(torch.cuda.max_memory_allocated()),'peak_reserved_bytes':int(torch.cuda.max_memory_reserved())} if torch else None,'system':system_memory()}
 except Exception:return None
def verify(profile,args):
 schema_path=ROOT/'schemas/dialogue_visual_uncertainty_profile_d106.schema.json';Draft202012Validator(load(schema_path)).validate(profile);files={'policy_sha256':args.policy,'worker_sha256':Path(__file__),'execution_module_sha256':ROOT/'research/dialogue_visual_worker_d106.py','materializer_sha256':ROOT/'research/dialogue_visual_uncertainty_d106.py','telemetry_sha256':ROOT/'research/visual_question_telemetry_v1.py','xgrammar_adapter_sha256':ROOT/'src/tfg_phase0/xgrammar_guidance.py','profile_schema_sha256':schema_path,'decision_schema_sha256':args.root/'decision-schema.json','diagnostic_schema_sha256':ROOT/'schemas/dialogue_visual_generation_diagnostic_d106.schema.json','request_sha256':args.root/'request.json','context_sha256':args.root/'context.json','alias_map_sha256':args.root/'alias-map.json','cache_manifest_sha256':args.root/'cache-manifest.json','inventory_sha256':args.inventory}
 if any(profile[key]!=file_sha256(path) for key,path in files.items()) or profile['model_snapshot_sha256']!=artifact_sha256(args.model_root):raise SystemExit('perfil D106.1 divergente')
 dependencies={'python':platform.python_version(),'torch':importlib.metadata.version('torch'),'transformers':importlib.metadata.version('transformers'),'tokenizers':importlib.metadata.version('tokenizers'),'xgrammar':importlib.metadata.version('xgrammar')}
 if profile['dependency_identity']!=dependencies:raise SystemExit('dependencias D106.1 divergentes')
def resolve_images(request,cache,root):
 paths=[]
 for image in request['images']:
  row=cache['assets'].get(image['image_id']);logical=Path(row['logical_path']) if row else Path('missing')
  if logical.is_absolute() or '..' in logical.parts:raise ValueError('ruta D106 insegura')
  path=(root/logical).resolve()
  if root.resolve() not in path.parents or not path.is_file() or path.is_symlink() or file_sha256(path)!=image['sha256'] or path.stat().st_size!=image['size_bytes']:raise ValueError('imagen D106 divergente')
  paths.append(path)
 return paths
def main():
 p=argparse.ArgumentParser();p.add_argument('--profile',type=Path,required=True);p.add_argument('--policy',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--authorized-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args();profile=load(a.profile)
 if not profile.get('approved') or not profile.get('gpu_inference_permitted'):
  if a.validate_only:print(json.dumps(fail_closed_stop('POLICY_BLOCKED'),sort_keys=True));return 0
  raise SystemExit('perfil D106.1 no autorizado')
 verify(profile,a);request=load(a.root/'request.json');context=load(a.root/'context.json');aliases=load(a.root/'alias-map.json');schema=load(a.root/'decision-schema.json');cache=load(a.root/'cache-manifest.json')
 if hashlib.sha256(request['prompt'].encode()).hexdigest()!=request['prompt_sha256'] or request['generation']!={'do_sample':False,'max_new_tokens':96,'batch_size':1}:raise SystemExit('request D106.1 divergente')
 image_paths=resolve_images(request,cache,a.authorized_root)
 if a.validate_only:return 0
 ensure_fresh_output_root(a.output_root)
 import torch
 from PIL import Image
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 identity={'profile_id':profile['profile_id'],'profile_sha256':file_sha256(a.profile),'profile_canonical_sha256':hashlib.sha256(json.dumps(profile,sort_keys=True,separators=(',',':')).encode()).hexdigest()};recorder=TelemetryRecorder(a.output_root/'telemetry.json',profile_identity=identity,request_id=request['request_id'],context_id=context['context_id']);recorder.record_generation_limit(96);recorder.record_input(image_count=4);model=processor=inputs=generated=structured=streamer=None
 try:
  recorder.start_stage('model_load');processor=AutoProcessor.from_pretrained(a.model_root,local_files_only=True);config=AutoConfig.from_pretrained(a.model_root,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_root,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();recorder.complete_stage('model_load');torch.cuda.reset_peak_memory_stats();recorder.record_resources('after_load',resources(torch))
  recorder.start_stage('image_decode');content=[];dimensions=[]
  for path in image_paths:
   with Image.open(path) as source:dimensions.append([source.width,source.height]);content.append({'type':'image','image':source.convert('RGB').copy()})
  recorder.record_input(original_dimensions=dimensions);recorder.complete_stage('image_decode');content.append({'type':'text','text':request['prompt']});recorder.start_stage('multimodal_processing');inputs=processor.apply_chat_template([{'role':'user','content':content}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);grid=inputs.get('image_grid_thw');merge=processor.image_processor.merge_size;recorder.record_input(input_tokens=int(inputs.input_ids.shape[1]),pixel_values_shape=list(inputs.pixel_values.shape),image_grid_thw=grid.tolist(),visual_tokens=int(grid.prod(dim=1).sum().item()//(merge**2)),processor={'size':processor.image_processor.size,'patch_size':processor.image_processor.patch_size,'merge_size':merge,'min_pixels':getattr(processor.image_processor,'min_pixels',None),'max_pixels':getattr(processor.image_processor,'max_pixels',None)});recorder.complete_stage('multimodal_processing');recorder.record_resources('after_multimodal_processing',resources(torch))
  recorder.start_stage('guidance_setup');xprofile=build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=(151643,151645));compiled=compile_json_schema(xprofile,schema);structured=InstrumentedLogitsProcessor(build_transformers_logits_processor(compiled),recorder);streamer=GenerationTelemetryStreamer(recorder,input_token_count=int(inputs.input_ids.shape[1]));recorder.complete_stage('guidance_setup');recorder.start_stage('generation')
  with deadline(90,'generation'),torch.inference_mode():generated=generate_with_logits_processor_telemetry(model=model,inputs=inputs,max_new_tokens=96,logits_processor=structured,streamer=streamer)
  torch.cuda.synchronize();recorder.complete_stage('generation');recorder.record_structured_decoder(structured.metrics_snapshot());recorder.record_resources('after_generation',resources(torch));recorder.start_stage('decode');output=generated[:,inputs.input_ids.shape[1]:];raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];recorder.complete_stage('decode');recorder.start_stage('decision_validation');last=int(output[0,-1]) if int(output.shape[1]) else None;termination='eos' if last in (151643,151645) else 'max_new_tokens' if int(output.shape[1])>=96 else 'other';diagnostic_schema=load(ROOT/'schemas/dialogue_visual_generation_diagnostic_d106.schema.json');process_decoded_output(raw=raw,output_tokens=int(output.shape[1]),max_new_tokens=96,termination_reason=termination,decoder_metrics=structured.metrics_snapshot(),request=request,context=context,aliases=aliases,schema=schema,profile_identity=identity,recorder=recorder,output_root=a.output_root,diagnostic_schema=diagnostic_schema);return 0
 except WorkerTimeout as error:publish_failure(error=error,request=request,context=context,profile_identity=identity,recorder=recorder,output_root=a.output_root,timeout=True);return 1
 except Exception as error:publish_failure(error=error,request=request,context=context,profile_identity=identity,recorder=recorder,output_root=a.output_root);return 1
 finally:
  if model is not None:
   del generated,inputs,model,processor
   import gc;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':raise SystemExit(main())
