#!/usr/bin/env python3
"""Preflight D114.1 dentro de la imagen final; no carga pesos ni inicializa CUDA."""

from __future__ import annotations
import argparse,ast,hashlib,importlib.metadata,itertools,json,math,platform,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from jsonschema import Draft202012Validator
from research.automatic_quality_contract_d114 import DEFECTS,OBSERVABILITY,SEVERITIES,derive_quality_outcome,load_schema,parse_observation,process_raw_observation,quality_observation_prompt
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes,finalize_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_xgrammar_profile,compile_json_schema,resolve_text_vocab_size
EXPECTED={'xgrammar_version':'0.2.1','apache_tvm_ffi_version':'0.1.9','bindings_sha256':'d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231','hf_adapter_sha256':'f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17','vocab_size':151936,'eos_token_ids':[151643,151645],'maximum_new_tokens':96}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(canonical_bytes(value)).hexdigest()
def compact(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'))
def expected_valid(value):
 d=value['defects'];s=value['severity'];o=value['observability'];return (not d and s=='NONE' and o in {'FULL','PARTIAL'}) or (not d and s=='UNKNOWN' and o in {'FULL','PARTIAL','UNKNOWN'}) or (bool(d) and s in {'LIMITED','UNKNOWN'} and o in {'FULL','PARTIAL','UNKNOWN'}) or (bool(d) and s=='SEVERE' and o in {'FULL','PARTIAL','NONE','UNKNOWN'})
def replay(tokenizer,compiled,value):
 import torch,xgrammar as xgr
 matcher=xgr.GrammarMatcher(compiled);mask=xgr.allocate_token_bitmask(1,EXPECTED['vocab_size']);scores=torch.zeros((1,EXPECTED['vocab_size']));tokens=tokenizer.encode(compact(value),add_special_tokens=False)
 for token in tokens:
  matcher.fill_next_token_bitmask(mask);local=scores.clone();xgr.apply_token_bitmask_inplace(local,mask,vocab_size=EXPECTED['vocab_size'],backend='cpu')
  if not math.isfinite(float(local[0,token])) or not matcher.accept_token(token):return False,len(tokens)
 completed=matcher.is_completed();eos=matcher.accept_token(151645) if completed else False;return completed and eos,len(tokens)
def main():
 p=argparse.ArgumentParser();p.add_argument('--schema',type=Path,required=True);p.add_argument('--tokenizer',type=Path,required=True);p.add_argument('--worker',type=Path,required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 import xgrammar,torch,transformers,tokenizers
 xroot=Path(xgrammar.__file__).parent;identity={'python':platform.python_version(),'machine':platform.machine(),'torch':torch.__version__,'transformers':transformers.__version__,'tokenizers':tokenizers.__version__,'xgrammar_version':importlib.metadata.version('xgrammar'),'apache_tvm_ffi_version':importlib.metadata.version('apache-tvm-ffi'),'bindings_sha256':sha(xroot/'libxgrammar_bindings.so'),'hf_adapter_sha256':sha(xroot/'contrib/hf.py')}
 for key in ('xgrammar_version','apache_tvm_ffi_version','bindings_sha256','hf_adapter_sha256'):
  if identity[key]!=EXPECTED[key]:raise ValueError(f'identidad XGrammar incompatible: {key}')
 if torch.cuda.is_initialized():raise ValueError('preflight CPU inicializó CUDA')
 schema=load_schema(a.schema);request=json.loads(a.request.read_text());from transformers import AutoConfig,AutoTokenizer
 tokenizer=AutoTokenizer.from_pretrained(a.tokenizer,local_files_only=True);config=AutoConfig.from_pretrained(a.tokenizer,local_files_only=True);vocab=resolve_text_vocab_size(config);eos=sorted({tokenizer.eos_token_id,151643})
 if vocab!=EXPECTED['vocab_size'] or eos!=EXPECTED['eos_token_ids'] or request['generation']['engine']!='xgrammar' or request['generation']['maximum_new_tokens']!=EXPECTED['maximum_new_tokens'] or request['generation']['retries']!=0:raise ValueError('tokenizer/generation incompatibles')
 started=time.perf_counter();compiled=compile_json_schema(build_xgrammar_profile(tokenizer=tokenizer,vocab_size=vocab,stop_token_ids=tuple(eos)),schema);setup_ms=(time.perf_counter()-started)*1000;validator=Draft202012Validator(schema);valid=[];invalid=[]
 subsets=[]
 for count in range(5):subsets.extend(itertools.combinations(DEFECTS,count))
 for defects,severity,observability in itertools.product(subsets,SEVERITIES,OBSERVABILITY):
  value={'defects':list(defects),'severity':severity,'observability':observability};actual=not list(validator.iter_errors(value));expected=expected_valid(value)
  if actual!=expected:raise ValueError('schema diverge de regla formal')
  (valid if actual else invalid).append(value)
 replay_rows=[]
 for value in valid:
  ok,count=replay(tokenizer,compiled,value)
  if not ok:raise ValueError('XGrammar rechazó documento válido')
  outcome=derive_quality_outcome(parse_observation(compact(value),schema));replay_rows.append({'tokens':count,'decision':outcome.decision})
 adversarial=['```json\n{}\n```',' '+compact({'defects':[],'severity':'NONE','observability':'FULL'}),compact({'defects':['BLUR'],'severity':'NONE','observability':'FULL'}),compact({'defects':[],'severity':'NONE','observability':'NONE'}),compact({'defects':[],'severity':'NONE','observability':'FULL','decision':'PASS'}),'{"defects":[]']
 if any(process_raw_observation(raw,schema)[1].decision!='ERROR' for raw in adversarial):raise ValueError('adversarial no falla cerrado')
 tree=ast.parse(a.worker.read_text());imports={(node.module or '') for node in ast.walk(tree) if isinstance(node,ast.ImportFrom)};worker_text=a.worker.read_text()
 if 'src.tfg_phase0.xgrammar_guidance' not in imports:raise ValueError('worker no importa adaptador XGrammar autorizado')
 if 'lmformatenforcer' in worker_text:raise ValueError('worker contiene fallback LMFE prohibido')
 if 'max_new_tokens=96' not in worker_text:raise ValueError('worker no fija max_new_tokens=96')
 summary={'valid':len(valid),'invalid':len(invalid),'xgrammar_completed':len(replay_rows),'mapping':{state:sum(row['decision']==state for row in replay_rows) for state in ('PASS','FAIL','ABSTAIN')},'maximum_valid_tokens':max(row['tokens'] for row in replay_rows),'token_reserve':96-max(row['tokens'] for row in replay_rows),'adversarial_errors':len(adversarial),'cuda_initialized':torch.cuda.is_initialized()}
 scientific={'schema_version':'1.0','contract_version':'d1141-xgrammar-container-preflight-v1','preflight_id':'','status':'PASS','identity':identity,'expected':EXPECTED,'inputs':{'schema_sha256':sha(a.schema),'tokenizer_config_sha256':sha(a.tokenizer/'config.json'),'worker_sha256':sha(a.worker),'request_sha256':sha(a.request),'prompt_sha256':hashlib.sha256(quality_observation_prompt().encode()).hexdigest()},'summary':summary,'protocol':{'model_weights_loaded':False,'gpu_inference':False,'network_used':False,'decoder':'xgrammar','lmfe_fallback':False}};scientific['preflight_id']='d1141-preflight-sha256-'+digest({k:v for k,v in scientific.items() if k!='preflight_id'});finalize_json_atomic(output_path=a.output,document=scientific);print(json.dumps({**summary,'preflight_id':scientific['preflight_id'],'xgrammar_setup_ms_observational':setup_ms},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
