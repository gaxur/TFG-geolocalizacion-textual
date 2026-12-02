#!/usr/bin/env python3
"""Worker efímero Qwen: ES0 a EN0 y terminación del proceso."""
from __future__ import annotations
import argparse,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from src.tfg_phase0.dialogue_multiquery import DialogueMultiqueryError
from src.tfg_phase0.dialogue_development_runtime import build_compiled_artifact,sha256_file
from src.tfg_phase0.dialogue_en_cartographic_integration import EnCartographicQueryCompiler,SpanishRoundSource,source_from_accumulation
from src.tfg_phase0.dialogue_spanish_accumulation import build_accumulation,sha
from src.tfg_phase0.f5_text_transform import QwenTransformersAdapter,hash_tree_manifest
IMAGE_ID='sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72'
def main():
 p=argparse.ArgumentParser();p.add_argument('--check-startup',action='store_true');p.add_argument('--request',type=Path);p.add_argument('--model-path',type=Path,required=True);p.add_argument('--output',type=Path);a=p.parse_args()
 if a.check_startup:
  import torch,transformers
  from transformers import AutoConfig
  config=AutoConfig.from_pretrained(a.model_path,local_files_only=True,trust_remote_code=False)
  print(json.dumps({'status':'QWEN_WORKER_CPU_PASS','python':sys.version.split()[0],'transformers':transformers.__version__,'model_config_class':type(config).__name__,'model_manifest_sha256':hash_tree_manifest(a.model_path),'torch_imported':True,'cuda_initialized':torch.cuda.is_initialized(),'models_loaded':False,'network_used':False}));return 0
 if a.request is None or a.output is None:raise ValueError('ejecución requiere request y output')
 request=json.loads(a.request.read_text())
 query_id=request.get('query_id')
 if not isinstance(query_id,str) or not query_id:raise ValueError('request Qwen incompatible')
 if request.get('contract_version')=='dialogue-development-qwen-request-v1' and request.get('round')==0 and sha(request.get('description',''))==request.get('description_sha256'):
  accumulation=build_accumulation(description=request['description'],query_id=query_id,turns=[],source_hashes={'description_sha256':request['description_sha256'],'question_package_sha256':'adaptive-not-frozen','human_package_sha256':'adaptive-live'});source=source_from_accumulation(accumulation,accumulation['rounds'][0])
 elif request.get('contract_version')=='dialogue-development-qwen-request-v2' and request.get('action')=='answer' and request.get('round') in {1,2}:
  round_index=request['round'];row=request.get('spanish_source',{});source=SpanishRoundSource(query_id,round_index,row.get('spanish_text',''),row.get('spanish_text_sha256',''),tuple(row.get('available_turns',[])),row.get('source_artifact_id'))
  if sha(source.spanish_text)!=source.spanish_text_sha256 or source.available_turns!=tuple(range(1,round_index+1)):raise ValueError(f'fuente ES{round_index} incompatible')
 else:raise ValueError('request Qwen incompatible')
 transformer=QwenTransformersAdapter(a.model_path,model_id='Qwen/Qwen3-8B',revision='b968826d9c46dd6066d109eabc6255188de91218');compiler=EnCartographicQueryCompiler(transformer)
 try:
  try:compiled=compiler.compile(source)
  except DialogueMultiqueryError:
   if compiler.last_attempt is None:raise
   rejected={"schema_version":"1.0","contract_version":"dialogue-development-qwen-rejection-v1","status":"REJECTED_STRUCTURAL_VALIDATION","query_id":source.query_id,"round":source.round_index,"attempt":compiler.last_attempt,"provenance":{"worker_sha256":sha256_file(Path(__file__)),"container_image_id":IMAGE_ID,"model_loads":1,"model_calls":1,"automatic_retries":0,"network_used":False,"ground_truth_used":False,"references_used":False,"vlm_used":False}};finalize_json_atomic(output_path=a.output,document=rejected);os.chmod(a.output,0o644);print(json.dumps({'status':rejected['status'],'output':str(a.output)}));return 2
  document=build_compiled_artifact(source,compiled,worker_sha256=sha256_file(Path(__file__)),image_id=IMAGE_ID)
 finally:transformer.close()
 finalize_json_atomic(output_path=a.output,document=document);os.chmod(a.output,0o644);print(json.dumps({'status':document['status'],'artifact_id':document['artifact_id']}));return 0
if __name__=='__main__':raise SystemExit(main())
