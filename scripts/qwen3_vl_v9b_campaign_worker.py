#!/usr/bin/env python3
"""Worker residente V12 para H29/H36: una carga, dos inferencias secuenciales."""
from __future__ import annotations
import argparse,hashlib,json,signal,sys,time
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_ID,MODEL_REVISION,MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_v9b import POLICY_ID,POLICY_VERSION,PROMPT_VERSION
from research.dialoguevpr_visual_worker_v2 import termination_reason
from research.dialoguevpr_visual_worker_v12 import finalize_generated_v12
from research.visual_question_telemetry_v1 import GenerationTelemetryStreamer,InstrumentedLogitsProcessor,TelemetryRecorder,generate_with_logits_processor_telemetry,write_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor,build_xgrammar_profile,compile_json_schema,resolve_text_vocab_size
IDS=('H29','H36')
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
def validate(a):
 campaign=load(a.campaign_root/'manifest.json');auth=load(a.authorization);expected={'maximum_model_loads':1,'maximum_inferences':2,'maximum_calls_per_query':1,'maximum_new_tokens':512,'automatic_retries':0,'fallback':False,'batching':False}
 if campaign.get('ordered_query_ids')!=list(IDS) or campaign.get('budget')!=expected or auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('approved') is not True or auth.get('gpu_authorized') is not True or auth.get('campaign_sha256')!=sha(a.campaign_root/'manifest.json') or auth.get('worker_sha256')!=sha(Path(__file__)) or auth.get('limits')!=expected or auth.get('authorization_consumed') is not False:raise SystemExit('campaña/autorización V9b DQ-DEV.6.51 incompatible')
 cases=[]
 for query_id in IDS:
  root=a.campaign_root/query_id/'package';profile=load(root/'profile.json');request=load(root/'request.json');context=load(root/'context.json');aliases=load(root/'aliases.json');schema=load(root/'decision-schema.json');cache=load(root/'cache-manifest.json')
  files={'request_sha256':root/'request.json','context_sha256':root/'context.json','aliases_sha256':root/'aliases.json','schema_sha256':root/'decision-schema.json','cache_manifest_sha256':root/'cache-manifest.json','worker_sha256':ROOT/'scripts/qwen3_vl_visual_question_worker_v12.py','worker_support_sha256':ROOT/'research/dialoguevpr_visual_worker_v12.py','grounding_policy_sha256':ROOT/'research/dialoguevpr_visual_v9b.py','outcome_policy_sha256':ROOT/'src/tfg_phase0/question_policy_outcome_v2.py'}
  generation={'do_sample':False,'max_new_tokens':512,'automatic_retries':0,'attention':'sdpa','dtype':'bfloat16'}
  if profile.get('policy_id')!=POLICY_ID or profile.get('policy_version')!=POLICY_VERSION or profile.get('model')!={'model_id':MODEL_ID,'revision':MODEL_REVISION,'snapshot_sha256':MODEL_SNAPSHOT_SHA256} or profile.get('generation')!=generation or any(profile.get(k)!=sha(v) for k,v in files.items()) or request.get('prompt_version')!=PROMPT_VERSION or request.get('prompt_sha256')!=hashlib.sha256(request['prompt'].encode()).hexdigest():raise SystemExit(f'package {query_id} incompatible')
  paths=[]
  for row in request['images']:
   asset=cache['assets'][row['image_alias']];path=(a.authorized_images/asset['logical_path']).resolve()
   if a.authorized_images.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha(path)!=row['sha256'] or path.stat().st_size!=row['size_bytes']:raise SystemExit(f'asset {query_id} divergente')
   paths.append(path)
  cases.append((query_id,profile,request,context,aliases,schema,paths))
 return cases
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--authorized-images',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args();cases=validate(a)
 if a.validate_only:print(json.dumps({'status':'VALIDATION_PASS','queries':list(IDS),'gpu_used':False,'models_loaded':False}));return 0
 if a.output_root.exists():raise SystemExit('output V9b campaign preexistente')
 if artifact_sha(a.model_root)!=MODEL_SNAPSHOT_SHA256:raise SystemExit('snapshot V9b divergente')
 a.output_root.mkdir(parents=True);import torch
 from PIL import Image
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 model=processor=None;campaign_telemetry={'schema_version':'1.0','contract_version':'dq-dev651-v9b-campaign-telemetry-v1','model_loads':0,'inferences':[],'automatic_retries':0,'fallback':False,'batching':False}
 try:
  started=time.perf_counter();processor=AutoProcessor.from_pretrained(a.model_root,local_files_only=True);config=AutoConfig.from_pretrained(a.model_root,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_root,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();campaign_telemetry['model_loads']=1;campaign_telemetry['model_load_ms']=(time.perf_counter()-started)*1000;stops=(151643,151645)
  for query_id,profile,request,context,aliases,schema,paths in cases:
   root=a.output_root/query_id;identity={'campaign_authorization_sha256':sha(a.authorization),'profile_sha256':sha(a.campaign_root/query_id/'package/profile.json'),'request_id':request['request_id']};rec=TelemetryRecorder(root/'telemetry.json',profile_identity=identity,request_id=request['request_id'],context_id=context['context_id']);rec.record_generation_limit(512);rec.record_input(image_count=len(paths));content=[]
   for path in paths:
    with Image.open(path) as image:content.append({'type':'image','image':image.convert('RGB').copy()})
   content.append({'type':'text','text':request['prompt']});inputs=processor.apply_chat_template([{'role':'user','content':content}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);compiled=compile_json_schema(build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=stops),schema);structured=InstrumentedLogitsProcessor(build_transformers_logits_processor(compiled),rec);streamer=GenerationTelemetryStreamer(rec,input_token_count=int(inputs.input_ids.shape[1]));rec.start_stage('generation');call_started=time.perf_counter()
   with deadline(180),torch.inference_mode():generated=generate_with_logits_processor_telemetry(model=model,inputs=inputs,max_new_tokens=512,logits_processor=structured,streamer=streamer)
   torch.cuda.synchronize();rec.complete_stage('generation');output=generated[:,inputs.input_ids.shape[1]:];tokens=int(output.shape[1]);final=int(output[0,-1].item()) if tokens else None;raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];result=finalize_generated_v12(output_root=root,raw=raw,output_tokens=tokens,maximum_new_tokens=512,termination_reason=termination_reason(output_tokens=tokens,maximum_new_tokens=512,final_token_id=final,stop_token_ids=stops),identity=identity,request=request,context=context,history=[],aliases=aliases,schema=schema,model={**profile['model'],'real_model_inference':True},recorder=rec);campaign_telemetry['inferences'].append({'query_id':query_id,'output_tokens':tokens,'latency_ms':(time.perf_counter()-call_started)*1000,'status':result['status'],'final_outcome':result['outcome']['final_outcome']});write_json_atomic(a.output_root/'telemetry.json',campaign_telemetry)
  return 0
 finally:
  if model is not None:
   del model,processor
   import gc;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':raise SystemExit(main())
