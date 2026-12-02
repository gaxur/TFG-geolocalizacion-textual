#!/usr/bin/env python3
"""H27 incremental V9d: percibe ranks 1/2 y reutiliza rank 12 validado."""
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
def persist_raw(root,kind,alias,raw,tokens,limit,latency):root.mkdir(parents=True);write_json_atomic(root/'raw-output.json',{'schema_version':'1.0','contract_version':'dq-dev657-v9d-raw-v1','kind':kind,'alias':alias,'raw_output':raw,'raw_output_sha256':hashlib.sha256(raw.encode()).hexdigest(),'output_tokens':tokens,'maximum_new_tokens':limit,'latency_ms':latency,'stage':'generated_before_parse_or_validation','automatic_retries':0})
def validate_inputs(a):
 manifest=load(a.campaign_root/'manifest.json');auth=load(a.authorization);host=load(a.campaign_root/'host.json');reused=load(a.campaign_root/'I3.reused-perception.json')
 if manifest.get('query_id')!='H27' or auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('manifest_sha256')!=sha(a.campaign_root/'manifest.json') or auth.get('worker_sha256')!=sha(Path(__file__)) or auth.get('authorization_consumed') is not False or reused.get('source_perception_sha256')!='1ac2fb31f3761f6574271e2d9971c8879a185906b4a37714759b4250cce86a99':raise SystemExit('campaña/autorización incremental incompatible')
 cases=[]
 for alias in ('I1','I2'):
  req=load(a.campaign_root/f'{alias}.request.json');assoc=host['associations'][alias];path=(a.authorized_images/assoc['logical_path']).resolve();encoded=json.dumps(req).casefold()
  if req['image_sha256']!=assoc['image_sha256'] or a.authorized_images.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha(path)!=assoc['image_sha256'] or path.stat().st_size!=assoc['size_bytes'] or any(x in encoded for x in ('candidate_id','candidate_rank','candidate_score','cosine_similarity','ground_truth','latitude','longitude','osm_')):raise SystemExit(f'input incremental {alias} divergente')
  cases.append((alias,req,path))
 return manifest,host,reused,cases
def generate(model,processor,config,content,schema,limit):
 stops=(151643,151645);compiled=compile_json_schema(build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=stops),schema);guided=build_transformers_logits_processor(compiled);inputs=processor.apply_chat_template([{'role':'user','content':content}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);started=time.perf_counter();import torch
 with deadline(180),torch.inference_mode():output=model.generate(**inputs,max_new_tokens=limit,do_sample=False,logits_processor=[guided])[:,inputs.input_ids.shape[1]:]
 torch.cuda.synchronize();return processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0],int(output.shape[1]),int(inputs.input_ids.shape[1]),(time.perf_counter()-started)*1000
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--authorized-images',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args();manifest,host,reused,cases=validate_inputs(a)
 if a.validate_only:print(json.dumps({'status':'VALIDATION_PASS','new_perceptions':2,'reused_perceptions':1,'generation_conditional':True,'gpu_used':False}));return 0
 if a.output_root.exists() or artifact_sha(a.model_root)!=MODEL_SNAPSHOT_SHA256:raise SystemExit('output/snapshot incremental incompatible')
 a.output_root.mkdir(parents=True);import torch
 from PIL import Image
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 model=processor=None;telemetry={'schema_version':'1.0','contract_version':'dq-dev657-campaign-telemetry-v1','model_loads':0,'inferences':[],'reused_perceptions':1,'automatic_retries':0,'fallback':False}
 try:
  started=time.perf_counter();processor=AutoProcessor.from_pretrained(a.model_root,local_files_only=True);config=AutoConfig.from_pretrained(a.model_root,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_root,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();telemetry['model_loads']=1;telemetry['model_load_ms']=(time.perf_counter()-started)*1000;perceptions={'I3':reused}
  for alias,req,path in cases:
   with Image.open(path) as image:content=[{'type':'image','image':image.convert('RGB').copy()},{'type':'text','text':req['prompt']}]
   limit=req['generation']['max_new_tokens'];raw,tokens,input_tokens,latency=generate(model,processor,config,content,req['schema'],limit);root=a.output_root/'perception'/alias;persist_raw(root,'perception',alias,raw,tokens,limit,latency)
   try:validated=validate_perception_v9d(json.loads(raw),image_alias=alias);write_json_atomic(root/'perception.json',validated);perceptions[alias]=validated;status='validated'
   except Exception as error:write_json_atomic(root/'failure.json',{'status':'validation_rejected','error_type':type(error).__name__,'message':str(error)[:1000],'raw_preserved':True,'automatic_retries':0});status='validation_rejected'
   telemetry['inferences'].append({'kind':'perception','alias':alias,'input_tokens':input_tokens,'output_tokens':tokens,'latency_ms':latency,'status':status});write_json_atomic(a.output_root/'telemetry.json',telemetry)
  if not {'I1','I2','I3'}<=set(perceptions):write_json_atomic(a.output_root/'outcome.json',{'status':'STOP','reason':'PERCEPTION_VALIDATION_FAILED','physical_inferences':2,'generation_executed':False});return 0
  observations=associate_perceptions(associations=host['associations'],perceptions=perceptions)
  for row in observations:row['perception_id']=perceptions[row['image_alias']]['perception_id']
  catalogue=build_evidence_catalogue(observations=observations,original_description=host['description_original']);comparison=select_comparison(observations=observations,original_description=host['description_original']);write_json_atomic(a.output_root/'evidence-catalogue.json',catalogue);write_json_atomic(a.output_root/'contrast-audit.json',{'contrast_exists':comparison['action']=='ASK','eligible_observations':len(catalogue['observations']),'covered_candidates':len(set(x['candidate_alias'] for x in catalogue['observations'])),'generation_permitted':comparison['action']=='ASK','model_selects_final_difference':True})
  if comparison['action']!='ASK':write_json_atomic(a.output_root/'outcome.json',{'status':'STOP','reason':comparison['reason'],'physical_inferences':2,'generation_executed':False});return 0
  request=build_generation_request(catalogue=catalogue,original_description=host['description_original'],history=[]);write_json_atomic(a.output_root/'generation-request.json',request);raw,tokens,input_tokens,latency=generate(model,processor,config,[{'type':'text','text':request['prompt']}],request['schema'],384);root=a.output_root/'generation';persist_raw(root,'question_generation','H27-E0',raw,tokens,384,latency)
  try:payload=json.loads(raw);validation=validate_generated_question(payload,request=request,original_description=host['description_original'],history=[]);decision=materialize_decision(payload,validation,model=manifest.get('model',{}));write_json_atomic(root/'decision.json',decision);outcome={'status':'ASK_GENERATED_CONTRACT_VALID' if decision['status']=='ask' else decision['action'],'question':decision.get('question'),'alternatives':decision.get('alternatives'),'physical_inferences':3,'generation_executed':True,'perceptual_review_required':decision.get('perceptual_review_required',False)};write_json_atomic(a.output_root/'outcome.json',outcome);status='contract_valid'
  except Exception as error:reasons=list(getattr(error,'reasons',())) or [f'{type(error).__name__}:{str(error)[:500]}'];write_json_atomic(root/'failure.json',{'status':'validation_rejected','error_type':type(error).__name__,'reasons':reasons,'raw_preserved':True});write_json_atomic(a.output_root/'outcome.json',{'status':'VALIDATION_REJECTED','reasons':reasons,'physical_inferences':3,'generation_executed':True});status='validation_rejected'
  telemetry['inferences'].append({'kind':'question_generation','input_tokens':input_tokens,'output_tokens':tokens,'latency_ms':latency,'status':status});write_json_atomic(a.output_root/'telemetry.json',telemetry);return 0
 finally:
  if model is not None:
   del model,processor
   import gc;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':raise SystemExit(main())
