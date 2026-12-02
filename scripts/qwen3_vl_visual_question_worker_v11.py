#!/usr/bin/env python3
"""Worker V11 explícito para DialogueVPR V9a; no activado por defecto."""
from __future__ import annotations
import argparse,hashlib,json,signal,sys
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_ID,MODEL_REVISION,MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_worker_v2 import termination_reason
from research.dialoguevpr_visual_worker_v11 import finalize_generated_v11
from research.visual_question_telemetry_v1 import GenerationTelemetryStreamer,InstrumentedLogitsProcessor,TelemetryRecorder,generate_with_logits_processor_telemetry,write_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor,build_xgrammar_profile,compile_json_schema,resolve_text_vocab_size
from src.tfg_phase0.visual_authorization_v9a import validate_authorization_v9a
@contextmanager
def deadline(seconds):
 def handler(signum,frame):raise TimeoutError('generation_timeout')
 old=signal.signal(signal.SIGALRM,handler);signal.alarm(seconds)
 try:yield
 finally:signal.alarm(0);signal.signal(signal.SIGALRM,old)
def load(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def artifact_sha(root):
 rows=[{'path':p.relative_to(root).as_posix(),'sha256':sha(p)} for p in sorted(x for x in root.rglob('*') if x.is_file())];return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def validate_inputs(a):
 profile=load(a.profile);auth=load(a.authorization);request=load(a.root/'request.json');context=load(a.root/'context.json');aliases=load(a.root/'aliases.json');schema=load(a.root/'decision-schema.json');cache=load(a.root/'cache-manifest.json');generation={'do_sample':False,'max_new_tokens':512,'automatic_retries':0,'attention':'sdpa','dtype':'bfloat16'}
 files={'request_sha256':a.root/'request.json','context_sha256':a.root/'context.json','aliases_sha256':a.root/'aliases.json','schema_sha256':a.root/'decision-schema.json','cache_manifest_sha256':a.root/'cache-manifest.json','worker_sha256':Path(__file__),'worker_support_sha256':ROOT/'research/dialoguevpr_visual_worker_v11.py','contract_policy_sha256':ROOT/'research/dialoguevpr_visual_contract_v6.py','grounding_policy_sha256':ROOT/'research/dialoguevpr_visual_v9a.py','outcome_policy_sha256':ROOT/'src/tfg_phase0/question_policy_outcome_v2.py','authorization_policy_sha256':ROOT/'src/tfg_phase0/visual_authorization_v9a.py'}
 if profile.get('contract_version')!='dialoguevpr-qwen3-vl-visual-profile-v11' or profile.get('model')!={'model_id':MODEL_ID,'revision':MODEL_REVISION,'snapshot_sha256':MODEL_SNAPSHOT_SHA256} or profile.get('generation')!=generation or any(profile.get(k)!=sha(v) for k,v in files.items()):raise SystemExit('profile visual V11 incompatible')
 if request.get('prompt_sha256')!=hashlib.sha256(request['prompt'].encode()).hexdigest() or request.get('prompt_version')!='dialoguevpr-qwen3-vl-visual-v9a' or request.get('generation')!={'do_sample':False,'max_new_tokens':512,'automatic_retries':0}:raise SystemExit('request visual V11 divergente')
 paths=[]
 for row in request['images']:
  cached=cache['assets'].get(row['image_alias']);path=(a.authorized_images/Path(cached['logical_path']) if cached else a.authorized_images/'missing').resolve()
  if a.authorized_images.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha(path)!=row['sha256'] or path.stat().st_size!=row['size_bytes']:raise SystemExit('imagen visual divergente')
  paths.append(path)
 return profile,auth,request,context,aliases,schema,paths
def main():
 p=argparse.ArgumentParser();p.add_argument('--profile',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--root',type=Path,required=True);p.add_argument('--authorized-images',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--runtime-manifest-sha256',required=True);p.add_argument('--execution-supervisor-sha256',required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args();profile,auth,request,context,aliases,schema,paths=validate_inputs(a);auth_validation=validate_authorization_v9a(auth,profile_path=a.profile,request_path=a.root/'request.json',output_root=a.output_root,runtime_manifest_sha256=a.runtime_manifest_sha256,expected_supervisor_sha256=a.execution_supervisor_sha256)
 if a.validate_only:print(json.dumps({'status':'VALIDATION_PASS','worker':'explicit_v11','policy':'v9a','outcome':'question-policy-outcome-v2','authorization_contract':auth_validation['contract_version'],'authorization_id':auth_validation['authorization_id'],'authorization_approved':True,'raw_first':True,'gpu_used':False,'cuda_initialized':False,'models_loaded':False}));return 0
 if profile['model']['snapshot_sha256']!=artifact_sha(a.model_root):raise SystemExit('snapshot visual ausente')
 if a.output_root.exists():raise SystemExit('output visual existe')
 a.output_root.mkdir(parents=True);import torch
 from PIL import Image
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 identity={'profile_sha256':sha(a.profile),'authorization_sha256':sha(a.authorization),'request_id':request['request_id']};rec=TelemetryRecorder(a.output_root/'telemetry.json',profile_identity=identity,request_id=request['request_id'],context_id=context['context_id']);rec.record_generation_limit(512);rec.record_input(image_count=len(paths));model=processor=None
 try:
  rec.start_stage('model_load');processor=AutoProcessor.from_pretrained(a.model_root,local_files_only=True);config=AutoConfig.from_pretrained(a.model_root,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_root,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();rec.complete_stage('model_load');content=[]
  for path in paths:
   with Image.open(path) as image:content.append({'type':'image','image':image.convert('RGB').copy()})
  content.append({'type':'text','text':request['prompt']});inputs=processor.apply_chat_template([{'role':'user','content':content}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);stops=(151643,151645);xp=build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=stops);compiled=compile_json_schema(xp,schema);structured=InstrumentedLogitsProcessor(build_transformers_logits_processor(compiled),rec);streamer=GenerationTelemetryStreamer(rec,input_token_count=int(inputs.input_ids.shape[1]));rec.start_stage('generation')
  with deadline(180),torch.inference_mode():generated=generate_with_logits_processor_telemetry(model=model,inputs=inputs,max_new_tokens=512,logits_processor=structured,streamer=streamer)
  torch.cuda.synchronize();rec.complete_stage('generation');output=generated[:,inputs.input_ids.shape[1]:];tokens=int(output.shape[1]);final=int(output[0,-1].item()) if tokens else None;reason=termination_reason(output_tokens=tokens,maximum_new_tokens=512,final_token_id=final,stop_token_ids=stops);raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];metadata={'model_id':MODEL_ID,'revision':MODEL_REVISION,'snapshot_sha256':MODEL_SNAPSHOT_SHA256,'real_model_inference':True};result=finalize_generated_v11(output_root=a.output_root,raw=raw,output_tokens=tokens,maximum_new_tokens=512,termination_reason=reason,identity=identity,request=request,context=context,history=context.get('history',[]),aliases=aliases,schema=schema,model=metadata,recorder=rec);return 0 if result['status']=='published' else 1
 finally:
  if model is not None:
   del model,processor
   import gc;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':raise SystemExit(main())
