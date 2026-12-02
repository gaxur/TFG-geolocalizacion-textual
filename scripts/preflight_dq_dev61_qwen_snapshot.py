#!/usr/bin/env python3
"""Preflight metadata-assisted de Qwen3-8B sin Torch, CUDA o pesos cargados."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes,finalize_json_atomic
REV='b968826d9c46dd6066d109eabc6255188de91218';EXPECTED='d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570'
def sha(path):
 d=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):d.update(block)
 return d.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--snapshot',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();root=a.snapshot.resolve()
 if a.output.exists():raise ValueError('output preflight existe')
 files=sorted(x for x in root.rglob('*') if x.is_file());included=[x for x in files if '.cache' not in x.relative_to(root).parts];shards=sorted(root.glob('model-*-of-00005.safetensors'));rows=[];metadata={}
 for shard in shards:
  meta=root/'.cache/huggingface/download'/f'{shard.name}.metadata';lines=meta.read_text().splitlines();metadata[shard.name]={'revision':lines[0],'sha256':lines[1]};rows.append({'path':shard.name,'size':shard.stat().st_size,'sha256':lines[1]})
 for path in included:
  if path not in shards:rows.append({'path':path.relative_to(root).as_posix(),'size':path.stat().st_size,'sha256':sha(path)})
 manifest=hashlib.sha256(canonical_bytes(sorted(rows,key=lambda x:x['path']))).hexdigest();index=json.loads((root/'model.safetensors.index.json').read_text());config=json.loads((root/'config.json').read_text());readme=(root/'README.md').read_text();license_text=(root/'LICENSE').read_text();revisions={v['revision'] for v in metadata.values()};shard_names={x.name for x in shards};indexed_shards=set(index['weight_map'].values());checks={'physical_files':len(files)==30,'included_files':len(included)==14,'cache_files':len(files)-len(included)==16,'five_shards':len(shards)==5,'revision':revisions=={REV},'index_size':index['metadata']['total_size']==16381470720,'weight_entries':len(index['weight_map'])==399,'index_shards':indexed_shards==shard_names,'architecture':config.get('architectures')==['Qwen3ForCausalLM'] and config.get('model_type')=='qwen3' and config.get('torch_dtype')=='bfloat16','license':'license: apache-2.0' in readme and 'Apache License' in license_text,'manifest':manifest==EXPECTED};doc={'schema_version':'1.0','contract_version':'dq-dev61-qwen-snapshot-preflight-v1','status':'PASS' if all(checks.values()) else 'FAIL','snapshot_path':str(root),'model_id':'Qwen/Qwen3-8B','revision':REV,'manifest_sha256':manifest,'expected_manifest_sha256':EXPECTED,'checks':checks,'inventory':{'physical_files':len(files),'included_files':len(included),'cache_files':len(files)-len(included),'safetensor_shards':len(shards),'physical_tree_size_bytes':sum(x.stat().st_size for x in files),'manifest_tree_size_bytes':sum(x.stat().st_size for x in included),'logical_tensor_size_bytes':index['metadata']['total_size'],'weight_entries':len(index['weight_map'])},'verification_level':'metadata_assisted','shard_contents_rehashed':False,'small_files_rehashed':True,'gpu_used':False,'network_used':False,'torch_imported':'torch' in sys.modules,'transformers_imported':'transformers' in sys.modules,'models_loaded':False};finalize_json_atomic(output_path=a.output,document=doc);print(json.dumps({'status':doc['status'],'manifest_sha256':manifest}));return 0 if doc['status']=='PASS' else 2
if __name__=='__main__':raise SystemExit(main())
