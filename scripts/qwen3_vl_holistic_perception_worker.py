#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json,signal,sys,time
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_holistic_perception_v1 import validate
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_SNAPSHOT_SHA256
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
def tree(root):
 rows=[{'path':p.relative_to(root).as_posix(),'sha256':sha(p)} for p in sorted(x for x in root.rglob('*') if x.is_file())];return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--images',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args();m=load(a.campaign_root/'manifest.json');auth=load(a.authorization);host=load(a.campaign_root/'host.json')
 if m.get('query_id')!='H37' or auth.get('manifest_sha256')!=sha(a.campaign_root/'manifest.json') or auth.get('worker_sha256')!=sha(Path(__file__)) or auth.get('authorization_consumed') is not False or auth.get('limits')!=m['budget']:raise SystemExit('campaña/autorización holística incompatible')
 cases=[]
 for alias in ('I1','I2'):
  req=load(a.campaign_root/f'{alias}.request.json');assoc=host['associations'][alias];path=(a.images/assoc['logical_path']).resolve();encoded=json.dumps(req).casefold()
  if req['image_sha256']!=assoc['image_sha256'] or a.images.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha(path)!=assoc['image_sha256'] or path.stat().st_size!=assoc['size_bytes'] or any(x in encoded for x in ('candidate_id','candidate_rank','candidate_score','cosine_similarity','ground_truth','latitude','longitude','osm_')):raise SystemExit(f'input holístico {alias} divergente')
  cases.append((alias,req,path))
 if a.validate_only:print(json.dumps({'status':'VALIDATION_PASS','query_id':'H37','perception_inferences':2,'question_generation':0,'gpu_used':False}));return 0
 if a.output_root.exists() or tree(a.model_root)!=MODEL_SNAPSHOT_SHA256:raise SystemExit('output/snapshot holístico incompatible')
 a.output_root.mkdir(parents=True);import torch
 from PIL import Image
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 model=processor=None;telemetry={'schema_version':'1.0','contract_version':'dq-dev663-holistic-telemetry-v1','model_loads':0,'inferences':[],'automatic_retries':0,'fallback':False}
 try:
  started=time.perf_counter();processor=AutoProcessor.from_pretrained(a.model_root,local_files_only=True);config=AutoConfig.from_pretrained(a.model_root,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_root,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();telemetry['model_loads']=1;telemetry['model_load_ms']=(time.perf_counter()-started)*1000;stops=(151643,151645)
  for alias,req,path in cases:
   with Image.open(path) as image:content=[{'type':'image','image':image.convert('RGB').copy()},{'type':'text','text':req['prompt']}]
   compiled=compile_json_schema(build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=stops),req['schema']);guided=build_transformers_logits_processor(compiled);inputs=processor.apply_chat_template([{'role':'user','content':content}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);started=time.perf_counter()
   with deadline(180),torch.inference_mode():output=model.generate(**inputs,max_new_tokens=384,do_sample=False,logits_processor=[guided])[:,inputs.input_ids.shape[1]:]
   torch.cuda.synchronize();latency=(time.perf_counter()-started)*1000;raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];root=a.output_root/alias;root.mkdir(parents=True);write_json_atomic(root/'raw-output.json',{'raw_output':raw,'raw_output_sha256':hashlib.sha256(raw.encode()).hexdigest(),'input_tokens':int(inputs.input_ids.shape[1]),'output_tokens':int(output.shape[1]),'maximum_new_tokens':384,'stage':'generated_before_parse_or_validation','automatic_retries':0})
   try:perception=validate(json.loads(raw),alias);write_json_atomic(root/'perception.json',perception);status='validated'
   except Exception as error:write_json_atomic(root/'failure.json',{'status':'validation_rejected','error_type':type(error).__name__,'message':str(error)[:1000],'raw_preserved':True});status='validation_rejected'
   telemetry['inferences'].append({'alias':alias,'input_tokens':int(inputs.input_ids.shape[1]),'output_tokens':int(output.shape[1]),'latency_ms':latency,'status':status});write_json_atomic(a.output_root/'telemetry.json',telemetry)
  return 0
 finally:
  if model is not None:
   del model,processor
   import gc;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':raise SystemExit(main())
