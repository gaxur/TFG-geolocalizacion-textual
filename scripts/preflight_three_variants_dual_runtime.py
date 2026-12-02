#!/usr/bin/env python3
"""Valida runtimes separados sin cargar tokenizer ni modelos."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.ct2l_isolated_environment import validate_ct2l_environment
from src.tfg_phase0.three_variants_dual_runtime import validate_qwen_environment
def main():
 p=argparse.ArgumentParser();p.add_argument('--qwen-python',type=Path,required=True);p.add_argument('--ct2l-python',type=Path,required=True);p.add_argument('--model-dir',type=Path,required=True);p.add_argument('--output',type=Path);a=p.parse_args();qwen=validate_qwen_environment(python=a.qwen_python,model_dir=a.model_dir,requirements=ROOT/'requirements-f52-qwen.txt');ct2l_manifest=json.loads((ROOT/'config/ct2l_isolated_runtime_cvgtext.json').read_text());expected=(ROOT/ct2l_manifest['python_executable']).resolve()
 if a.ct2l_python.absolute()!=ROOT/ct2l_manifest['python_executable']:raise ValueError('intérprete CT2L no coincide con contrato')
 ct2l=validate_ct2l_environment(ROOT/'config/ct2l_isolated_runtime_cvgtext.json',ROOT);document={'schema_version':'1.0','contract_version':'three-variants-dual-runtime-preflight-v1','status':'DUAL_RUNTIME_STATIC_PASS_NO_MODELS','qwen':qwen,'ct2l':ct2l,'interpreters_distinct':qwen['environment_root']!=ct2l['environment_root'],'models_loaded':False,'tokenizer_loaded':False,'authorization_consumed':False}
 if not document['interpreters_distinct']:raise ValueError('runtimes no están separados')
 if a.output:
  if a.output.exists():raise ValueError('output ya existe')
  a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(document,sort_keys=True,separators=(',',':'))+'\n')
 print(json.dumps({'status':document['status'],'qwen_python':qwen['python_entrypoint'],'ct2l_python':ct2l['python_entrypoint']}));return 0
if __name__=='__main__':raise SystemExit(main())
