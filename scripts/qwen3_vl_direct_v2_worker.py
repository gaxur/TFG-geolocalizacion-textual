#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json,signal,sys,time
from contextlib import contextmanager
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import MODEL_SNAPSHOT_SHA256
from research.dialoguevpr_visual_direct_v2 import fold,semantically_equivalent,validate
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
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--images',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--validate-only',action='store_true');a=p.parse_args();m=load(a.campaign_root/'manifest.json');req=load(a.campaign_root/'request.json');auth=load(a.authorization)
 if m.get('query_id')!='H37' or m.get('policy',{}).get('policy_id')!='dialoguevpr_visual_direct_v2' or auth.get('manifest_sha256')!=sha(a.campaign_root/'manifest.json') or auth.get('request_sha256')!=sha(a.campaign_root/'request.json') or auth.get('worker_sha256')!=sha(Path(__file__)) or auth.get('authorization_consumed') is not False:raise SystemExit('Direct V2 input incompatible')
 paths=[]
 for row in req['images']:
  path=(a.images/row['logical_path']).resolve()
  if a.images.resolve() not in path.parents or not path.is_file() or path.is_symlink() or sha(path)!=row['sha256'] or path.stat().st_size!=row['size_bytes']:raise SystemExit('Direct V2 image incompatible')
  paths.append(path)
 if a.validate_only:print(json.dumps({'status':'VALIDATION_PASS','query_id':'H37','joint_images':2,'description_in_prompt':False,'gpu_used':False}));return 0
 if a.output_root.exists() or tree(a.model_root)!=MODEL_SNAPSHOT_SHA256:raise SystemExit('Direct V2 output/snapshot incompatible')
 a.output_root.mkdir(parents=True);import torch
 from PIL import Image
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 model=processor=None
 try:
  started=time.perf_counter();processor=AutoProcessor.from_pretrained(a.model_root,local_files_only=True);config=AutoConfig.from_pretrained(a.model_root,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_root,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();load_ms=(time.perf_counter()-started)*1000;content=[]
  for path in paths:
   with Image.open(path) as image:content.append({'type':'image','image':image.convert('RGB').copy()})
  content.append({'type':'text','text':req['prompt']});stops=(151643,151645);compiled=compile_json_schema(build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=stops),req['schema']);guided=build_transformers_logits_processor(compiled);inputs=processor.apply_chat_template([{'role':'user','content':content}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);started=time.perf_counter()
  with deadline(180),torch.inference_mode():output=model.generate(**inputs,max_new_tokens=512,do_sample=False,logits_processor=[guided])[:,inputs.input_ids.shape[1]:]
  torch.cuda.synchronize();latency=(time.perf_counter()-started)*1000;raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];write_json_atomic(a.output_root/'raw-output.json',{'schema_version':'1.0','contract_version':'dq-dev667-direct-v2-raw-v1','raw_output':raw,'raw_output_sha256':hashlib.sha256(raw.encode()).hexdigest(),'input_tokens':int(inputs.input_ids.shape[1]),'output_tokens':int(output.shape[1]),'maximum_new_tokens':512,'image_count':2,'stage':'generated_before_parse_or_validation','automatic_retries':0});write_json_atomic(a.output_root/'telemetry.json',{'schema_version':'1.0','contract_version':'dq-dev667-direct-v2-telemetry-v1','model_loads':1,'model_load_ms':load_ms,'inferences':1,'image_count':2,'input_tokens':int(inputs.input_ids.shape[1]),'output_tokens':int(output.shape[1]),'generation_latency_ms':latency,'automatic_retries':0,'fallback':False})
  try:
   payload=json.loads(raw);ctx=req['validation_context'];description=fold(ctx['description_original']);evidence_a=payload.get('evidence_A','');evidence_b=payload.get('evidence_B','');hypotheses={'A_reduction_of_copy':not (fold(evidence_a) and fold(evidence_a) in description and fold(evidence_b) and fold(evidence_b) in description),'B_visual_discrimination':bool(evidence_a and evidence_b and not semantically_equivalent(evidence_a,evidence_b))};write_json_atomic(a.output_root/'hypothesis-analysis.json',hypotheses);checked=validate(payload,request=req,description_original=ctx['description_original'],history=ctx['history']);write_json_atomic(a.output_root/'decision.json',checked);write_json_atomic(a.output_root/'outcome.json',{'status':'ASK_GENERATED_CONTRACT_VALID_SEMANTICS_PENDING_REVIEW' if checked['action']=='ASK' else checked['action'],'question':checked.get('question'),'alternatives':checked.get('alternatives'),'hypotheses':hypotheses,'perceptual_review_required':checked.get('perceptual_review_required',False)})
  except Exception as error:
   reasons=list(getattr(error,'reasons',())) or [f'{type(error).__name__}:{str(error)[:500]}'];write_json_atomic(a.output_root/'failure.json',{'status':'validation_rejected','error_type':type(error).__name__,'reasons':reasons,'raw_preserved':True,'automatic_retries':0});write_json_atomic(a.output_root/'outcome.json',{'status':'VALIDATION_REJECTED','reasons':reasons,'hypothesis_analysis_path':'hypothesis-analysis.json' if (a.output_root/'hypothesis-analysis.json').exists() else None})
  return 0
 finally:
  if model is not None:
   del model,processor
   import gc;gc.collect();torch.cuda.empty_cache()
if __name__=='__main__':raise SystemExit(main())
