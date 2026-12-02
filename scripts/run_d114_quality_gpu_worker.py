#!/usr/bin/env python3
"""Worker GPU D114: observaciones XGrammar, mapping host, raw por vista y cero retries."""
from __future__ import annotations
import argparse,hashlib,json,resource,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.automatic_quality_contract_d114 import quality_observation_prompt
from research.automatic_quality_worker_d114 import process_quality_generation
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes,finalize_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor,build_xgrammar_profile,compile_json_schema,resolve_text_vocab_size
MODEL_FILES={'model-00001-of-00004.safetensors':(4902275944,'d5d0aef0eb170fc7453a296c43c0849a56f510555d3588e4fd662bb35490aefa'),'model-00002-of-00004.safetensors':(4915962496,'8be88fb5501e4d5719a6d4cc212e6a13480330e74f3e8c77daa1a68f199106b5'),'model-00003-of-00004.safetensors':(4999831048,'83de00eafe6e0d57ccd009dbcf71c9974d74df2f016c27afb7e95aafd16b2192'),'model-00004-of-00004.safetensors':(2716270024,'0a88b98e9f96270973f567e6a2c103ede6ccdf915ca3075e21c755604d0377a5')}
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as stream:
  while chunk:=stream.read(8*1024*1024):h.update(chunk)
 return h.hexdigest()
def digest(value):return hashlib.sha256(canonical_bytes(value)).hexdigest()
class CountingProcessor:
 def __init__(self,processor):self.processor=processor;self.calls=0;self.total_ms=0.0;self.maximum_ms=0.0
 def __call__(self,input_ids,scores):
  before=time.perf_counter();result=self.processor(input_ids,scores);elapsed=(time.perf_counter()-before)*1000;self.calls+=1;self.total_ms+=elapsed;self.maximum_ms=max(self.maximum_ms,elapsed);return result
 def metrics_snapshot(self):return {'engine':'xgrammar','calls':self.calls,'total_ms':self.total_ms,'maximum_ms':self.maximum_ms,'mean_ms':self.total_ms/self.calls if self.calls else 0.0}
def main():
 p=argparse.ArgumentParser();p.add_argument('--fixture-root',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--model-path',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output root worker D114 existe')
 fixture=json.loads((a.fixture_root/'fixture.json').read_text());auth=json.loads(a.authorization.read_text());components=auth['components'];paths={'request_sha256':ROOT/'config/d114_quality_gpu_pilot.request.json','policy_sha256':ROOT/'config/automatic_quality_gate_d114_v1.json','schema_sha256':ROOT/'schemas/automatic_quality_observation_d114.schema.json','contract_sha256':ROOT/'research/automatic_quality_contract_d114.py','worker_core_sha256':ROOT/'research/automatic_quality_worker_d114.py','worker_sha256':Path(__file__),'xgrammar_sha256':ROOT/'src/tfg_phase0/xgrammar_guidance.py','fixture_sha256':a.fixture_root/'fixture.json'}
 if not auth.get('approved') or not auth.get('gpu_authorized') or any(components[k]!=sha(v) for k,v in paths.items()) or auth['limits']['maximum_inferences']!=12 or auth['limits']['retries']!=0 or fixture['view_count']!=12 or any(fixture['privacy'].values()):raise ValueError('autorización D114 incompatible')
 for name,(size,expected) in MODEL_FILES.items():
  path=a.model_path/name
  if path.stat().st_size!=size or sha(path)!=expected:raise ValueError('peso D114 inválido')
 for row in fixture['views']:
  path=a.fixture_root/row['logical_path']
  if not path.is_file() or path.stat().st_size!=row['size_bytes'] or sha(path)!=row['image_sha256']:raise ValueError('imagen D114 corrupta')
 import torch
 from PIL import Image
 from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
 schema=json.loads((ROOT/'schemas/automatic_quality_observation_d114.schema.json').read_text());prompt=quality_observation_prompt();torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats();a.output_root.mkdir(parents=True);started=time.perf_counter();load_started=time.perf_counter();processor=AutoProcessor.from_pretrained(a.model_path,local_files_only=True);config=AutoConfig.from_pretrained(a.model_path,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(a.model_path,local_files_only=True,dtype=torch.bfloat16,device_map='cuda',attn_implementation='sdpa');model.eval();torch.cuda.synchronize();load_seconds=time.perf_counter()-load_started;compiled=compile_json_schema(build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=(151643,151645)),schema);records=[];systemic_errors=0;stop_reason='completed';evaluator=type('E',(),{'as_dict':lambda self:{'evaluator_id':'d114-qwen3-vl-quality','evaluator_version':'1.0.0','implementation':'Qwen3-VL XGrammar defects-severity-observability','supported_dimensions':['technical_quality'],'model_id':auth['model']['model_id'],'revision':auth['model']['revision'],'weight_sha256':[v[1] for v in MODEL_FILES.values()],'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'output_schema_sha256':components['schema_sha256'],'generation_sha256':digest(auth['generation']),'preprocessing_sha256':digest({'processor':'auto','local_files_only':True}),'policy_sha256':components['policy_sha256'],'real_model_inference':True,'cpu_only':False,'network_used':False,'ground_truth_used':False,'query_text_used':False,'candidate_context_used':False,'geometry_used':False}})()
 try:
  for index,row in enumerate(fixture['views']):
   path=a.fixture_root/row['logical_path'];before=time.perf_counter();raw='';termination='generation_exception';output_tokens=0;decoder_metrics={};error=None
   try:
    with Image.open(path) as source:image=source.convert('RGB').copy()
    inputs=processor.apply_chat_template([{'role':'user','content':[{'type':'image','image':image},{'type':'text','text':prompt}]}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device);processor_fn=CountingProcessor(build_transformers_logits_processor(compiled));begin=time.perf_counter()
    with torch.inference_mode():generated=model.generate(**inputs,max_new_tokens=96,do_sample=False,logits_processor=[processor_fn])
    torch.cuda.synchronize();output=generated[:,inputs.input_ids.shape[1]:];output_tokens=int(output.shape[1]);last=int(output[0,-1]) if output_tokens else None;termination='eos' if last in {151643,151645} else 'max_new_tokens' if output_tokens>=96 else 'stop_token';raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0];decoder_metrics=processor_fn.metrics_snapshot();result=process_quality_generation(raw=raw,output_tokens=output_tokens,max_new_tokens=96,termination_reason=termination,decoder_metrics=decoder_metrics,candidate_id='blind',image_id=row['view_ref'],image_sha256=row['image_sha256'],schema=schema,evaluator=evaluator,output_root=a.output_root/f'view-{index:02d}-{row["view_ref"]}');decision=result['outcome']['decision'];error_code=result['outcome']['error_code']
   except Exception as exc:
    error={'type':type(exc).__name__,'message':str(exc)[:1000]};systemic_errors+=1
    try:result=process_quality_generation(raw=raw,output_tokens=output_tokens,max_new_tokens=96,termination_reason='generation_exception',decoder_metrics=decoder_metrics,candidate_id='blind',image_id=row['view_ref'],image_sha256=row['image_sha256'],schema=schema,evaluator=evaluator,output_root=a.output_root/f'view-{index:02d}-{row["view_ref"]}');decision=result['outcome']['decision'];error_code=result['outcome']['error_code']
    except Exception:decision='ERROR';error_code='artifact_persistence_failure';stop_reason='artifact_persistence_failure'
   records.append({'index':index,'view_ref':row['view_ref'],'image_sha256':row['image_sha256'],'decision':decision,'error_code':error_code,'error':error,'raw_sha256':hashlib.sha256(raw.encode()).hexdigest() if raw else None,'output_tokens':output_tokens,'termination_reason':termination,'latency_ms':(time.perf_counter()-before)*1000})
   if stop_reason=='artifact_persistence_failure':break
   if index<5 and sum(r['decision']=='ERROR' for r in records)>2:stop_reason='more_than_2_errors_in_first_5_calls';break
 finally:
  del model,processor;import gc;gc.collect();torch.cuda.empty_cache()
 summary={state:sum(row['decision']==state for row in records) for state in ('PASS','FAIL','ABSTAIN','ERROR')};run={'schema_version':'1.0','contract_version':'d114-quality-gpu-run-v1','run_id':'','fixture_id':fixture['fixture_id'],'authorization_id':auth['authorization_id'],'model':auth['model'],'components':components,'protocol':{'model_loads':1,'physical_inferences':len(records),'retries':0,'network_used':False,'downloads':0,'ground_truth_used':False,'forbidden_context_used':False,'selector_used':False,'questioner_used':False},'records':records,'summary':summary,'stop_reason':stop_reason,'resources':{'model_load_seconds':load_seconds,'execution_seconds':time.perf_counter()-started,'cuda_peak_allocated_bytes':torch.cuda.max_memory_allocated(),'cuda_peak_reserved_bytes':torch.cuda.max_memory_reserved(),'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}};scientific={k:v for k,v in run.items() if k not in {'run_id','resources'}};run['run_id']='d114-run-sha256-'+digest(scientific);finalize_json_atomic(output_path=a.output_root/'run.json',document=run);commit={'schema_version':'1.0','contract_version':'d114-quality-gpu-commit-v1','status':'committed','run_sha256':sha(a.output_root/'run.json'),'run_id':run['run_id'],'fixture_sha256':components['fixture_sha256'],'authorization_sha256':sha(a.authorization),'worker_sha256':components['worker_sha256'],'physical_inferences':len(records),'model_loads':1,'retries':0,'stop_reason':stop_reason};finalize_json_atomic(output_path=a.output_root/'commit.json',document=commit);print(json.dumps({'run_id':run['run_id'],'summary':summary,'stop_reason':stop_reason,'resources':run['resources'],'commit_sha256':sha(a.output_root/'commit.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
