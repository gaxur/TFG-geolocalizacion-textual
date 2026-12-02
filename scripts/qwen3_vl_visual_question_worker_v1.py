#!/usr/bin/env python3
"""Worker Qwen3-VL para preguntas visuales DialogueVPR V1, una call y cero retry."""
from __future__ import annotations
import argparse,hashlib,importlib.metadata,json,signal,sys
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from jsonschema import Draft202012Validator
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_ID,MODEL_REVISION,MODEL_SNAPSHOT_SHA256,materialize_decision
from research.visual_question_telemetry_v1 import GenerationTelemetryStreamer,InstrumentedLogitsProcessor,TelemetryRecorder,generate_with_logits_processor_telemetry,write_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor,build_xgrammar_profile,compile_json_schema,resolve_text_vocab_size
class WorkerTimeout(TimeoutError):pass
@contextmanager
def deadline(seconds):
 def handler(signum,frame):raise WorkerTimeout('generation_timeout')
 old=signal.signal(signal.SIGALRM,handler);signal.alarm(seconds)
 try:yield
 finally:signal.alarm(0);signal.signal(signal.SIGALRM,old)
def load(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def artifact_sha(root):
 rows=[{'path':p.relative_to(root).as_posix(),'sha256':sha(p)} for p in sorted(x for x in root.rglob('*') if x.is_file())];return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--profile',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--authorized-images',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args();profile=load(a.profile);auth=load(a.authorization);request=load(a.root/'request.json');context=load(a.root/'context.json');aliases=load(a.root/'aliases.json');schema=load(a.root/'decision-schema.json');cache=load(a.root/'cache-manifest.json')
 if profile.get('contract_version')!='dialoguevpr-qwen3-vl-visual-profile-v1' or profile.get('model')!={'model_id':MODEL_ID,'revision':MODEL_REVISION,'snapshot_sha256':MODEL_SNAPSHOT_SHA256} or profile.get('generation')!={'do_sample':False,'max_new_tokens':160,'automatic_retries':0,'attention':'sdpa','dtype':'bfloat16'}:raise SystemExit('profile visual incompatible')
 files={'request_sha256':a.root/'request.json','context_sha256':a.root/'context.json','aliases_sha256':a.root/'aliases.json','schema_sha256':a.root/'decision-schema.json','cache_manifest_sha256':a.root/'cache-manifest.json','worker_sha256':Path(__file__),'policy_module_sha256':ROOT/'research/dialoguevpr_qwen3_vl_visual_questions_v1.py','evidence_module_sha256':ROOT/'research/dialoguevpr_visual_evidence_v1.py'}
 if any(profile[k]!=sha(v) for k,v in files.items()):raise SystemExit('profile/hashes visual divergentes')
 if request.get('prompt_sha256')!=hashlib.sha256(request['prompt'].encode()).hexdigest() or request.get('generation')!={'do_sample':False,'max_new_tokens':160,'automatic_retries':0}:raise SystemExit('request visual divergente')
 paths=[]
 for row in request['images']:
  cached=cache['assets'].get(row['image_alias']);logical=Path(cached['logical_path']) if cached else Path('missing');path=(a.authorized_images/logical).resolve()
  if a.authorized_images.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha(path)!=row['sha256'] or path.stat().st_size!=row['size_bytes']:raise SystemExit('imagen visual divergente')
  paths.append(path)
 if a.validate_only:print(json.dumps({'status':'VALIDATION_PASS','profile_status':profile['status'],'authorization_status':auth['status'],'gpu_used':False,'torch_imported':'torch' in sys.modules,'models_loaded':False,'snapshot_body_rehashed':False}));return 0
 if auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('approved') is not True or auth.get('profile_sha256')!=sha(a.profile) or auth.get('request_sha256')!=sha(a.root/'request.json') or auth.get('maximum_calls')!=1 or auth.get('automatic_retries')!=0 or profile['model']['snapshot_sha256']!=artifact_sha(a.model_root):raise SystemExit('autorización/snapshot visual ausente')
 if a.output_root.exists():raise SystemExit('output visual existe')
 a.output_root.mkdir(parents=True);import torch
 from PIL import Image
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 identity={'profile_sha256':sha(a.profile),'authorization_sha256':sha(a.authorization),'request_id':request['request_id']};rec=TelemetryRecorder(a.output_root/'telemetry.json',profile_identity=identity,request_id=request['request_id'],context_id=context['context_id']);rec.record_generation_limit(160);rec.record_input(image_count=len(paths));model=processor=None
 try:
  rec.start_stage('model_load');processor=AutoProcessor.from_pretrained(a.model_root,local_files_only=True);config=AutoConfig.from_pretrained(a.model_root,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_root,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();rec.complete_stage('model_load');content=[]
  for path in paths:
   with Image.open(path) as img:content.append({'type':'image','image':img.convert('RGB').copy()})
  content.append({'type':'text','text':request['prompt']});inputs=processor.apply_chat_template([{'role':'user','content':content}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);xprofile=build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=(151643,151645));compiled=compile_json_schema(xprofile,schema);structured=InstrumentedLogitsProcessor(build_transformers_logits_processor(compiled),rec);streamer=GenerationTelemetryStreamer(rec,input_token_count=int(inputs.input_ids.shape[1]));rec.start_stage('generation')
  with deadline(90),torch.inference_mode():generated=generate_with_logits_processor_telemetry(model=model,inputs=inputs,max_new_tokens=160,logits_processor=structured,streamer=streamer)
  torch.cuda.synchronize();rec.complete_stage('generation');output=generated[:,inputs.input_ids.shape[1]:];raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];payload=json.loads(raw);Draft202012Validator(schema).validate(payload);decision=materialize_decision(payload,context,aliases,{'model_id':MODEL_ID,'revision':MODEL_REVISION,'snapshot_sha256':MODEL_SNAPSHOT_SHA256,'real_model_inference':True});response={'schema_version':'1.0','contract_version':'dialoguevpr-qwen3-vl-visual-worker-response-v1','request_id':request['request_id'],'context_id':context['context_id'],'raw_output':raw,'decision':decision,'automatic_retries':0};write_json_atomic(a.output_root/'response.json',response);rec.finish(status='completed');write_json_atomic(a.output_root/'commit.json',{'status':'committed','response_sha256':sha(a.output_root/'response.json'),'telemetry_sha256':sha(a.output_root/'telemetry.json'),'automatic_retries':0});return 0
 except Exception as error:
  try:rec.finish(status='failed',error_type=type(error).__name__,error_message=str(error))
  finally:write_json_atomic(a.output_root/'failure.json',{'status':'failed','error_type':type(error).__name__,'error_message':str(error)[:1000],'automatic_retries':0});return 1
 finally:
  if model is not None:
   del model,processor
   import gc;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':raise SystemExit(main())
