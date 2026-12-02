"""Preflights CPU de los runtimes Qwen y CT2L separados."""
from __future__ import annotations
import hashlib,json,subprocess
from pathlib import Path
from typing import Any
QWEN_VERSIONS={'transformers':'5.9.0','tokenizers':'0.22.2','torch':'2.11.0','accelerate':'1.13.0','huggingface_hub':'1.15.0','safetensors':'0.7.0'}
QWEN_SNAPSHOT_SHA='d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570'
TOKENIZER_SHA='aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4'
TOKENIZER_CONFIG_SHA='d5d09f07b48c3086c508b30d1c9114bd1189145b74e982a265350c923acd8101'
MODEL_CONFIG_SHA='f7c4eadfbbf522470667b797a3c89be2524832d2d599797248dc304fff447c30'
PROBE="""import importlib.metadata as m,json,sys
names=('transformers','tokenizers','torch','accelerate','huggingface_hub','safetensors')
print(json.dumps({'python':sys.version.split()[0],'prefix':sys.prefix,'base_prefix':sys.base_prefix,'versions':{x:m.version(x) for x in names}},sort_keys=True))"""
def sha(path:Path)->str:
 digest=hashlib.sha256()
 with path.open('rb') as stream:
  for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
 return digest.hexdigest()
def hash_tree(root:Path)->str:
 rows=[]
 for path in sorted(x for x in root.rglob('*') if x.is_file() and '.cache' not in x.relative_to(root).parts):rows.append({'path':path.relative_to(root).as_posix(),'size':path.stat().st_size,'sha256':sha(path)})
 if not rows:raise ValueError('snapshot Qwen vacío')
 return hashlib.sha256(json.dumps(rows,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def validate_qwen_environment(*,python:Path,model_dir:Path,requirements:Path)->dict[str,Any]:
 python=python.absolute();environment=python.parent.parent.resolve()
 if not python.is_file() or python.parent.name!='bin':raise ValueError('intérprete Qwen ausente')
 result=subprocess.run([str(python),'-I','-c',PROBE],capture_output=True,text=True,timeout=30)
 if result.returncode:raise ValueError('probe Qwen falló')
 probe=json.loads(result.stdout)
 if probe['python']!='3.12.3' or Path(probe['prefix']).resolve()!=environment or Path(probe['base_prefix']).resolve()==environment:raise ValueError('virtualenv Qwen incompatible')
 if probe['versions']!=QWEN_VERSIONS:raise ValueError('versiones Qwen divergentes')
 required=QWEN_VERSIONS|{'huggingface_hub':'1.15.0'};lock=requirements.read_text()
 for name in ('transformers','accelerate','huggingface_hub'):
  if f'{name}=={required[name]}' not in lock:raise ValueError('requirements Qwen divergentes')
 files={'tokenizer.json':TOKENIZER_SHA,'tokenizer_config.json':TOKENIZER_CONFIG_SHA,'config.json':MODEL_CONFIG_SHA}
 if any(not (model_dir/name).is_file() or sha(model_dir/name)!=digest for name,digest in files.items()):raise ValueError('metadatos snapshot Qwen divergentes')
 tokenizer=json.loads((model_dir/'tokenizer.json').read_text())
 shape={'version':tokenizer.get('version'),'model_type':tokenizer.get('model',{}).get('type'),'pre_tokenizer_type':tokenizer.get('pre_tokenizer',{}).get('type'),'decoder_type':tokenizer.get('decoder',{}).get('type'),'added_tokens':len(tokenizer.get('added_tokens',[]))}
 if shape!={'version':'1.0','model_type':'BPE','pre_tokenizer_type':'Sequence','decoder_type':'ByteLevel','added_tokens':26}:raise ValueError('estructura tokenizer Qwen divergente')
 tree=hash_tree(model_dir)
 if tree!=QWEN_SNAPSHOT_SHA:raise ValueError('árbol snapshot Qwen divergente')
 return {'status':'QWEN_ENVIRONMENT_STATIC_PASS_TOKENIZER_NOT_LOADED','python_entrypoint':str(python),'environment_root':str(environment),'python_version':probe['python'],'versions':probe['versions'],'snapshot_metadata':files,'tokenizer_shape':shape,'snapshot_tree_sha256':tree,'tokenizer_loaded':False,'model_loaded':False,'cuda_initialized':False,'evidence_strength':'static_stack_match_plus_prior_successful_inference_not_historical_entrypoint_proof'}
