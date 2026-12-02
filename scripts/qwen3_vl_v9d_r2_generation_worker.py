#!/usr/bin/env python3
"""Worker one-shot V9d-r2: una generación textual sobre contrastes verificados."""
from __future__ import annotations
import argparse,hashlib,json,signal,sys,time
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_v9d_r2 import materialize,validate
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
def validate_inputs(a):
 manifest=load(a.campaign_root/'manifest.json');request=load(a.campaign_root/'request.json');auth=load(a.authorization)
 if manifest.get('query_id')!='H27' or manifest.get('contrast_refs')!=['K1'] or manifest.get('perceptions_reused')!=3 or auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('manifest_sha256')!=sha(a.campaign_root/'manifest.json') or auth.get('request_sha256')!=sha(a.campaign_root/'request.json') or auth.get('worker_sha256')!=sha(Path(__file__)) or auth.get('authorization_consumed') is not False:raise SystemExit('campaña/autorización V9d-r2 incompatible')
 if request.get('generation')!={'do_sample':False,'max_new_tokens':384,'automatic_retries':0} or request.get('constraints',{}).get('question_templates_used') is not False or len(request.get('contrast_catalogue',{}).get('contrasts',[]))!=1:raise SystemExit('request V9d-r2 incompatible')
 return manifest,request
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args();manifest,request=validate_inputs(a)
 if a.validate_only:print(json.dumps({'status':'VALIDATION_PASS','query_id':'H27','contrast_refs':['K1'],'perception_inferences':0,'gpu_used':False}));return 0
 if a.output_root.exists() or artifact_sha(a.model_root)!=MODEL_SNAPSHOT_SHA256:raise SystemExit('output/snapshot V9d-r2 incompatible')
 a.output_root.mkdir(parents=True);import torch
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 model=processor=None
 try:
  load_started=time.perf_counter();processor=AutoProcessor.from_pretrained(a.model_root,local_files_only=True);config=AutoConfig.from_pretrained(a.model_root,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_root,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();load_ms=(time.perf_counter()-load_started)*1000;stops=(151643,151645);compiled=compile_json_schema(build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=stops),request['schema']);guided=build_transformers_logits_processor(compiled);inputs=processor.apply_chat_template([{'role':'user','content':[{'type':'text','text':request['prompt']}]}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);started=time.perf_counter()
  with deadline(180),torch.inference_mode():output=model.generate(**inputs,max_new_tokens=384,do_sample=False,logits_processor=[guided])[:,inputs.input_ids.shape[1]:]
  torch.cuda.synchronize();latency=(time.perf_counter()-started)*1000;raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];raw_doc={'schema_version':'1.0','contract_version':'dq-dev659-v9d-r2-raw-v1','raw_output':raw,'raw_output_sha256':hashlib.sha256(raw.encode()).hexdigest(),'input_tokens':int(inputs.input_ids.shape[1]),'output_tokens':int(output.shape[1]),'maximum_new_tokens':384,'stage':'generated_before_parse_or_validation','automatic_retries':0};write_json_atomic(a.output_root/'raw-output.json',raw_doc);telemetry={'schema_version':'1.0','contract_version':'dq-dev659-v9d-r2-telemetry-v1','model_loads':1,'model_load_ms':load_ms,'inferences':1,'input_tokens':raw_doc['input_tokens'],'output_tokens':raw_doc['output_tokens'],'generation_latency_ms':latency,'automatic_retries':0,'fallback':False};write_json_atomic(a.output_root/'telemetry.json',telemetry)
  try:payload=json.loads(raw);validation_context=request['validation_context'];checked=validate(payload,request=request,original_description=validation_context['description_original'],history=validation_context['history']);decision=materialize(payload,checked,manifest.get('model',{}));write_json_atomic(a.output_root/'decision.json',decision);outcome={'status':'ASK_GENERATED_CONTRACT_VALID' if decision['status']=='ask' else decision['action'],'question':decision.get('question'),'alternatives':decision.get('alternatives'),'contrast_ref':decision.get('contrast_ref'),'perceptual_review_required':decision.get('perceptual_review_required',False)};write_json_atomic(a.output_root/'outcome.json',outcome)
  except Exception as error:reasons=list(getattr(error,'reasons',())) or [f'{type(error).__name__}:{str(error)[:500]}'];write_json_atomic(a.output_root/'failure.json',{'status':'validation_rejected','error_type':type(error).__name__,'reasons':reasons,'raw_preserved':True,'automatic_retries':0});write_json_atomic(a.output_root/'outcome.json',{'status':'VALIDATION_REJECTED','reasons':reasons})
  return 0
 finally:
  if model is not None:
   del model,processor
   import gc;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':raise SystemExit(main())
