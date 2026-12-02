#!/usr/bin/env python3
"""Wrapper fail-fast D114.1; verifica entorno XGrammar antes de delegar y cargar pesos."""
from __future__ import annotations
import argparse,hashlib,importlib.metadata,json,runpy,sys
from pathlib import Path
EXPECTED={'xgrammar':'0.2.1','apache-tvm-ffi':'0.1.9','bindings':'d1ac6fb91262b509218331559c7e0ce5b09d0e82998ac5f36eabfbb536303231','hf':'f81e92e9ce8465c7e4f4c8ab5785c0b660380177c0f88c7c61023b99aaa45f17','preflight_id':'d1141-preflight-sha256-9d3fa6bc6a89cdf13e936d8d7c6df0a04dbe0bf7b041619453ca760aafafa3f1'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def preflight(path,expected_sha):
 import xgrammar
 root=Path(xgrammar.__file__).parent;document=json.loads(path.read_text())
 actual={'xgrammar':importlib.metadata.version('xgrammar'),'apache-tvm-ffi':importlib.metadata.version('apache-tvm-ffi'),'bindings':sha(root/'libxgrammar_bindings.so'),'hf':sha(root/'contrib/hf.py')}
 if actual!={k:EXPECTED[k] for k in actual}:raise SystemExit('entorno XGrammar D114.1 incompatible')
 if sha(path)!=expected_sha or document.get('preflight_id')!=EXPECTED['preflight_id'] or document.get('status')!='PASS' or document.get('summary',{}).get('xgrammar_completed')!=985 or document.get('summary',{}).get('cuda_initialized') is not False or document.get('protocol',{}).get('lmfe_fallback') is not False:raise SystemExit('preflight D114.1 ausente o incompatible')
 return actual
def main():
 p=argparse.ArgumentParser(add_help=False);p.add_argument('--environment-preflight',type=Path,required=True);p.add_argument('--environment-preflight-sha256',required=True);args,remaining=p.parse_known_args();preflight(args.environment_preflight,args.environment_preflight_sha256)
 worker=Path(__file__).with_name('run_d114_quality_gpu_worker.py');sys.argv=[str(worker),*remaining];runpy.run_path(str(worker),run_name='__main__');return 0
if __name__=='__main__':raise SystemExit(main())
