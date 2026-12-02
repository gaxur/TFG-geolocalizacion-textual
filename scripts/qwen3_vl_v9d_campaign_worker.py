#!/usr/bin/env python3
"""Campaña H27/V9d: dos percepciones y generación Qwen condicional, una carga."""
from __future__ import annotations
import argparse,hashlib,json,signal,sys,time
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_v9c import associate_perceptions,select_comparison
from research.dialoguevpr_visual_v9d import build_evidence_catalogue,build_generation_request,materialize_decision,validate_generated_question,validate_perception_v9d
from research.visual_question_telemetry_v1 import write_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor,build_xgrammar_profile,compile_json_schema,resolve_text_vocab_size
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
def persist_raw(root,*,kind,alias,raw,tokens,limit,latency_ms):
 root.mkdir(parents=True);doc={'schema_version':'1.0','contract_version':'dialoguevpr-v9d-raw-output-v1','kind':kind,'alias':alias,'raw_output':raw,'raw_output_sha256':hashlib.sha256(raw.encode()).hexdigest(),'output_tokens':tokens,'maximum_new_tokens':limit,'latency_ms':latency_ms,'stage':'generated_before_parse_or_validation','automatic_retries':0,'fallback':False};write_json_atomic(root/'raw-output.json',doc);return doc
def validate_inputs(a):
 manifest=load(a.campaign_root/'manifest.json');auth=load(a.authorization);host=load(a.campaign_root/'host-associations.json');limits={'maximum_model_loads':1,'maximum_physical_inferences':3,'maximum_perception_inferences':2,'maximum_generation_inferences':1,'maximum_perception_tokens_each':384,'maximum_generation_tokens':384,'maximum_total_new_tokens':1152,'automatic_retries':0,'fallback':False,'batching':False}
 if manifest.get('query_id')!='H27' or manifest.get('budget')!=limits or auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('approved') is not True or auth.get('gpu_authorized') is not True or auth.get('manifest_sha256')!=sha(a.campaign_root/'manifest.json') or auth.get('worker_sha256')!=sha(Path(__file__)) or auth.get('limits')!=limits or auth.get('authorization_consumed') is not False:raise SystemExit('campaña/autorización V9d incompatible')
 cases=[]
 for alias in ('I1','I2'):
  request=load(a.campaign_root/f'{alias}.request.json');association=host['associations'][alias];path=(a.authorized_images/association['logical_path']).resolve()
  if request.get('image_alias')!=alias or request.get('image_sha256')!=association['image_sha256'] or a.authorized_images.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha(path)!=association['image_sha256'] or path.stat().st_size!=association['size_bytes']:raise SystemExit(f'input V9d {alias} divergente')
  encoded=json.dumps(request).casefold()
  if any(token in encoded for token in ('candidate_id','candidate_rank','candidate_score','cosine_similarity','ground_truth','longitude','latitude','osm_')):raise SystemExit(f'fuga perceptual V9d {alias}')
  cases.append((alias,request,association,path))
 return manifest,auth,host,cases
def generate(*,model,processor,config,content,schema,limit):
 stops=(151643,151645);compiled=compile_json_schema(build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=stops),schema);guided=build_transformers_logits_processor(compiled);inputs=processor.apply_chat_template([{'role':'user','content':content}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);started=time.perf_counter()
 import torch
 with deadline(180),torch.inference_mode():output=model.generate(**inputs,max_new_tokens=limit,do_sample=False,logits_processor=[guided])[:,inputs.input_ids.shape[1]:]
 torch.cuda.synchronize();raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];return raw,int(output.shape[1]),int(inputs.input_ids.shape[1]),(time.perf_counter()-started)*1000
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--authorized-images',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args();manifest,auth,host,cases=validate_inputs(a)
 if a.validate_only:print(json.dumps({'status':'VALIDATION_PASS','query_id':'H27','perception_requests':2,'generation_conditional':True,'gpu_used':False,'models_loaded':False}));return 0
 if a.output_root.exists():raise SystemExit('output V9d preexistente')
 if artifact_sha(a.model_root)!=MODEL_SNAPSHOT_SHA256:raise SystemExit('snapshot V9d divergente')
 a.output_root.mkdir(parents=True);import torch
 from PIL import Image
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 model=processor=None;telemetry={'schema_version':'1.0','contract_version':'dq-dev654-v9d-campaign-telemetry-v1','model_loads':0,'inferences':[],'automatic_retries':0,'fallback':False,'batching':False}
 try:
  started=time.perf_counter();processor=AutoProcessor.from_pretrained(a.model_root,local_files_only=True);config=AutoConfig.from_pretrained(a.model_root,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_root,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();telemetry['model_loads']=1;telemetry['model_load_ms']=(time.perf_counter()-started)*1000;perceptions={}
  for alias,request,association,path in cases:
   with Image.open(path) as image:content=[{'type':'image','image':image.convert('RGB').copy()},{'type':'text','text':request['prompt']}]
   limit=request['generation']['max_new_tokens'];raw,tokens,input_tokens,latency=generate(model=model,processor=processor,config=config,content=content,schema=request['schema'],limit=limit);root=a.output_root/'perception'/alias;raw_doc=persist_raw(root,kind='perception',alias=alias,raw=raw,tokens=tokens,limit=limit,latency_ms=latency)
   try:payload=json.loads(raw);validated=validate_perception_v9d(payload,image_alias=alias);write_json_atomic(root/'perception.json',validated);status='validated';perceptions[alias]=validated
   except Exception as error:write_json_atomic(root/'failure.json',{'status':'validation_rejected','error_type':type(error).__name__,'message':str(error)[:1000],'raw_output_sha256':sha(root/'raw-output.json'),'automatic_retries':0});status='validation_rejected'
   telemetry['inferences'].append({'kind':'perception','alias':alias,'input_tokens':input_tokens,'output_tokens':tokens,'latency_ms':latency,'status':status});write_json_atomic(a.output_root/'telemetry.json',telemetry)
  if len(perceptions)!=2:
   outcome={'status':'STOP','reason':'PERCEPTION_VALIDATION_FAILED','generation_inference_executed':False,'physical_inferences':2};write_json_atomic(a.output_root/'outcome.json',outcome);return 0
  observations=associate_perceptions(associations=host['associations'],perceptions=perceptions)
  for row in observations:row['perception_id']=perceptions[row['image_alias']]['perception_id']
  comparison=select_comparison(observations=observations,original_description=host['description_original'])
  catalogue=build_evidence_catalogue(observations=observations,original_description=host['description_original']);write_json_atomic(a.output_root/'evidence-catalogue.json',catalogue);write_json_atomic(a.output_root/'host-contrast-audit.json',{'contrast_exists':comparison['action']=='ASK','eligible_observation_count':len(catalogue['observations']),'candidate_alias_count':len(set(row['candidate_alias'] for row in catalogue['observations'])),'generation_permitted':comparison['action']=='ASK','comparison_values_not_forced_on_model':True})
  if comparison['action']!='ASK':
   outcome={'status':'STOP','reason':comparison['reason'],'generation_inference_executed':False,'physical_inferences':2};write_json_atomic(a.output_root/'outcome.json',outcome);return 0
  request=build_generation_request(catalogue=catalogue,original_description=host['description_original'],history=[]);write_json_atomic(a.output_root/'generation-request.json',request);content=[{'type':'text','text':request['prompt']}];raw,tokens,input_tokens,latency=generate(model=model,processor=processor,config=config,content=content,schema=request['schema'],limit=384);root=a.output_root/'generation';persist_raw(root,kind='question_generation',alias='H27-E0',raw=raw,tokens=tokens,limit=384,latency_ms=latency)
  try:
   payload=json.loads(raw);validation=validate_generated_question(payload,request=request,original_description=host['description_original'],history=[]);decision=materialize_decision(payload,validation,model=manifest['model']);write_json_atomic(root/'decision.json',decision);outcome={'status':'ASK_GENERATED_CONTRACT_VALID' if decision['status']=='ask' else decision['action'],'question':decision.get('question'),'generation_inference_executed':True,'physical_inferences':3,'perceptual_review_required':decision.get('perceptual_review_required',False)};write_json_atomic(a.output_root/'outcome.json',outcome);status='contract_valid'
  except Exception as error:
   reasons=list(getattr(error,'reasons',())) or [f'{type(error).__name__}:{str(error)[:500]}'];write_json_atomic(root/'failure.json',{'status':'validation_rejected','error_type':type(error).__name__,'reasons':reasons,'raw_output_preserved':True,'automatic_retries':0});write_json_atomic(a.output_root/'outcome.json',{'status':'VALIDATION_REJECTED','reasons':reasons,'generation_inference_executed':True,'physical_inferences':3});status='validation_rejected'
  telemetry['inferences'].append({'kind':'question_generation','alias':'H27-E0','input_tokens':input_tokens,'output_tokens':tokens,'latency_ms':latency,'status':status});write_json_atomic(a.output_root/'telemetry.json',telemetry);return 0
 finally:
  if model is not None:
   del model,processor
   import gc;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':raise SystemExit(main())
