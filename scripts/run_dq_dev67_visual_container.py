#!/usr/bin/env python3
"""Frontera DQ-DEV.6.7: cache validada y worker visual V2 observable."""
from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import json
import os
import runpy
import shutil
import sys
from pathlib import Path

from scripts.run_dq_dev66_visual_container import EXPECTED_XGRAMMAR,durable_probe,mount_for,publish_permissions,sha,shared_object_probe


def main() -> int:
    parser=argparse.ArgumentParser(add_help=False);parser.add_argument('--mode',choices=('validate','execute'),required=True);parser.add_argument('--cache-policy',type=Path,required=True);parser.add_argument('--runtime-output-parent',type=Path,required=True);args,remaining=parser.parse_known_args()
    policy=json.loads(args.cache_policy.read_text());expected_env=policy['environment']
    if {key:os.environ.get(key) for key in expected_env}!=expected_env:raise SystemExit('entorno de caché DQ-DEV.6.7 divergente')
    cache_root=Path(policy['triton_mount']['path']);cache=Path(expected_env['TRITON_CACHE_DIR']);triton_mount=mount_for(cache_root);tmp_mount=mount_for(Path('/tmp'));triton_options=set(triton_mount['mount_options'])|set(triton_mount['super_options']);tmp_options=set(tmp_mount['mount_options'])|set(tmp_mount['super_options'])
    if cache.parent!=cache_root or triton_mount['mount_point']!=str(cache_root) or triton_mount['filesystem']!='tmpfs' or not {'rw','nosuid','nodev'}<=triton_options or 'noexec' in triton_options:raise SystemExit('caché Triton no ejecutable/aislada')
    if tmp_mount['mount_point']!='/tmp' or tmp_mount['filesystem']!='tmpfs' or 'rw' not in tmp_options or 'noexec' not in tmp_options:raise SystemExit('/tmp no conserva noexec')
    if not args.runtime_output_parent.is_dir() or args.runtime_output_parent.is_symlink():raise SystemExit('output inseguro')
    probes={'triton_write':durable_probe(cache),'shared_object':shared_object_probe(cache),'output':durable_probe(args.runtime_output_parent)}
    for key in ('HOME','HF_HOME','TORCHINDUCTOR_CACHE_DIR'):probes[key]=durable_probe(Path(expected_env[key]))
    versions={}
    for module in ('torch','transformers','PIL','jsonschema','xgrammar','tvm_ffi'):
        loaded=importlib.import_module(module);distribution='apache-tvm-ffi' if module=='tvm_ffi' else module
        try:versions[module]=importlib.metadata.version(distribution)
        except importlib.metadata.PackageNotFoundError:versions[module]=getattr(loaded,'__version__','available')
    xgrammar=importlib.import_module('xgrammar');xroot=Path(xgrammar.__file__).parent;actual={'version':versions['xgrammar'],'tvm_ffi':versions['tvm_ffi'],'bindings':sha(xroot/'libxgrammar_bindings.so'),'hf':sha(xroot/'contrib/hf.py')}
    if actual!=EXPECTED_XGRAMMAR:raise SystemExit('XGrammar/tvm-ffi incompatible')
    for module in ('research.dialoguevpr_qwen3_vl_visual_questions_v1','research.dialoguevpr_visual_worker_v2','research.visual_question_telemetry_v1','src.tfg_phase0.xgrammar_guidance'):importlib.import_module(module)
    free=shutil.disk_usage(cache_root).free
    if free<128*1024*1024:raise SystemExit('espacio Triton insuficiente')
    print(json.dumps({'status':'DQ_DEV67_CONTAINER_PREFLIGHT_PASS','python_executable':sys.executable,'dependencies':versions,'mounts':{'triton':triton_mount,'tmp':tmp_mount},'triton_cache_dir':str(cache),'triton_free_bytes':free,'probes':probes,'maximum_new_tokens':512,'raw_output_persistence':'before_parse','cuda_initialized':False,'model_loaded':False,'physical_inferences':0},sort_keys=True),flush=True)
    worker=Path('/workspace/integrated/scripts/qwen3_vl_visual_question_worker_v2.py')
    if not worker.is_file():raise SystemExit('worker visual V2 ausente')
    sys.argv=[str(worker),*remaining]
    if args.mode=='validate':sys.argv.append('--validate-only')
    try:runpy.run_path(str(worker),run_name='__main__')
    finally:publish_permissions(args.runtime_output_parent/'worker')
    return 0


if __name__=='__main__':raise SystemExit(main())
