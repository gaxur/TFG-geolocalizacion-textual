#!/usr/bin/env python3
"""Worker GPU ciego D113.2: una carga, 50 imágenes, cero retries."""

from __future__ import annotations
import argparse,hashlib,json,resource,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes,finalize_json_atomic
from src.tfg_phase0.qwen_visual_quality_verifier import LocalQwenVisualQualityVerifier
from src.tfg_phase0.visual_quality_gate import quality_prompt,quality_schema
MODEL_FILES={'model-00001-of-00004.safetensors':(4902275944,'d5d0aef0eb170fc7453a296c43c0849a56f510555d3588e4fd662bb35490aefa'),'model-00002-of-00004.safetensors':(4915962496,'8be88fb5501e4d5719a6d4cc212e6a13480330e74f3e8c77daa1a68f199106b5'),'model-00003-of-00004.safetensors':(4999831048,'83de00eafe6e0d57ccd009dbcf71c9974d74df2f016c27afb7e95aafd16b2192'),'model-00004-of-00004.safetensors':(2716270024,'0a88b98e9f96270973f567e6a2c103ede6ccdf915ca3075e21c755604d0377a5')}
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as stream:
  while chunk:=stream.read(8*1024*1024):h.update(chunk)
 return h.hexdigest()
def digest(value):return hashlib.sha256(canonical_bytes(value)).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--fixture-root',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--model-path',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output-root worker ya existe')
 fixture=json.loads((a.fixture_root/'fixture.json').read_text());auth=json.loads(a.authorization.read_text())
 worker_sha=sha(Path(__file__));request_sha='63be3e851ed1474d16637029a7af9c8c8c4578d88ce4690dc5c21016f3e5b28e'
 if not auth.get('approved') or not auth.get('gpu_authorized') or auth.get('request_sha256')!=request_sha or auth.get('fixture_sha256')!=sha(a.fixture_root/'fixture.json') or auth.get('worker_sha256')!=worker_sha:raise ValueError('autorización D113.2 incompatible')
 if auth['limits']!={'maximum_model_loads':1,'maximum_inferences':50,'maximum_calls_per_image':1,'retries':0} or fixture['view_count']!=50 or any(fixture['privacy'].values()):raise ValueError('scope D113.2 incompatible')
 for name,(size,expected) in MODEL_FILES.items():
  path=a.model_path/name
  if path.stat().st_size!=size or sha(path)!=expected:raise ValueError('peso D113.2 inválido')
 for row in fixture['views']:
  path=a.fixture_root/row['logical_path']
  if not path.is_file() or path.stat().st_size!=row['size_bytes'] or sha(path)!=row['image_sha256']:raise ValueError('imagen D113.2 corrupta')
 import torch
 torch.cuda.empty_cache();torch.cuda.reset_peak_memory_stats();a.output_root.mkdir(parents=True);started=time.perf_counter();load_started=time.perf_counter();metadata={'model_id':auth['model']['model_id'],'revision':auth['model']['revision'],'weight_sha256':[value[1] for value in MODEL_FILES.values()],'dtype':'bfloat16','attention':'sdpa','prompt_version':'visual-image-quality-v1','preprocessing_policy':'qwen3-vl-auto-processor-local-files-only-v1','generation':{'do_sample':False,'max_new_tokens':48,'batch_size':1}}
 verifier=LocalQwenVisualQualityVerifier(model_path=a.model_path,metadata=metadata);load_seconds=time.perf_counter()-load_started;records=[]
 try:
  for index,row in enumerate(fixture['views']):
   before=time.perf_counter();status='valid';error=None
   try:decision=verifier.evaluate(image_path=a.fixture_root/row['logical_path'])
   except Exception as exc:decision=None;status='error';error={'error_type':type(exc).__name__,'error_message':str(exc)[:1000]}
   records.append({'index':index,'view_ref':row['view_ref'],'image_sha256':row['image_sha256'],'status':status,'decision':decision,'error':error,'latency_ms':(time.perf_counter()-before)*1000})
 finally:verifier.close()
 prediction={'schema_version':'1.0','contract_version':'d1132-blind-quality-predictions-v1','predictions_id':'','fixture_id':fixture['fixture_id'],'model':metadata,'prompt_sha256':hashlib.sha256(quality_prompt().encode()).hexdigest(),'schema_sha256':digest(quality_schema()),'protocol':{'physical_inferences':len(records),'model_loads':1,'retries':0,'network_used':False,'downloads':0,'query_text_used':False,'candidate_ids_used':False,'geometry_used':False,'rankings_used':False,'scores_used':False,'ground_truth_used':False,'human_labels_used':False,'relevance_evaluated':False,'representativeness_evaluated':False,'selector_used':False,'questioner_used':False},'records':records,'summary':{'valid':sum(r['status']=='valid' for r in records),'errors':sum(r['status']=='error' for r in records),'ACCEPT':sum(r.get('decision',{}).get('decision')=='ACCEPT' for r in records if r['decision']),'REVIEW':sum(r.get('decision',{}).get('decision')=='REVIEW' for r in records if r['decision']),'REJECT':sum(r.get('decision',{}).get('decision')=='REJECT' for r in records if r['decision'])},'resources':{'model_load_seconds':load_seconds,'execution_seconds':time.perf_counter()-started,'cuda_peak_allocated_bytes':torch.cuda.max_memory_allocated(),'cuda_peak_reserved_bytes':torch.cuda.max_memory_reserved(),'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}}
 scientific={key:value for key,value in prediction.items() if key not in {'predictions_id','resources'}};prediction['predictions_id']='d1132-predictions-sha256-'+digest(scientific);finalize_json_atomic(output_path=a.output_root/'predictions.json',document=prediction);commit={'schema_version':'1.0','contract_version':'d1132-quality-commit-v1','status':'committed','fixture_sha256':sha(a.fixture_root/'fixture.json'),'authorization_sha256':sha(a.authorization),'worker_sha256':worker_sha,'predictions_sha256':sha(a.output_root/'predictions.json'),'predictions_id':prediction['predictions_id'],'physical_inferences':len(records),'model_loads':1,'retries':0};finalize_json_atomic(output_path=a.output_root/'commit.json',document=commit);print(json.dumps({'predictions_id':prediction['predictions_id'],'summary':prediction['summary'],'resources':prediction['resources'],'commit_sha256':sha(a.output_root/'commit.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
