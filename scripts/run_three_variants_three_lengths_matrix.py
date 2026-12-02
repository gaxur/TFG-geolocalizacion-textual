#!/usr/bin/env python3
"""Orquestador operacional de cuatro cargas; execute exige autorización aprobada."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.dialogue_freetext_semantic_runtime import atomic_immutable_json,run_lock,stable_swap_v2,supervise_group,utc
from src.tfg_phase0.three_variants_ledger import MatrixLedger
from src.tfg_phase0.three_variants_three_lengths import sha_file,validate_schedule
def auth_ok(auth,schedule_path,schedule):
 expected={'authorization_id':'atlas-three-variants-three-lengths-01','experiment_id':schedule['plan_id'],'schedule_sha256':sha_file(schedule_path),'maximum_new_qwen_calls':132,'maximum_ct2l_calls':138,'maximum_model_loads':4,'automatic_retries':0,'authorization_reusable':False,'qwen_worker_sha256':sha_file(ROOT/'scripts/run_three_variants_qwen_batch_worker.py'),'ct2l_worker_sha256':sha_file(ROOT/'scripts/run_three_variants_ct2l_batch_worker.py'),'execution_runner_sha256':sha_file(Path(__file__)),'runtime_core_sha256':sha_file(ROOT/'src/tfg_phase0/three_variants_three_lengths.py'),'ledger_sha256':sha_file(ROOT/'src/tfg_phase0/three_variants_ledger.py'),'resource_runtime_sha256':sha_file(ROOT/'src/tfg_phase0/dialogue_freetext_semantic_runtime.py')}
 return all(auth.get(k)==v for k,v in expected.items()) and auth.get('status')=='OPERATOR_AUTHORIZED' and auth.get('approved') is True and not auth.get('blocking_requirements')
def import_cache(ledger,schedule):
 for task in schedule['tasks']:
  source=task['qwen'].get('cache_source')
  if not source:continue
  historical=ROOT/source['historical_completed_path'];completed=json.loads(historical.read_text());raw=json.loads((historical.parent/'raw.json').read_text());record=completed['record']
  ledger.transition('qwen',task['task_id'],'RESERVED',record={'source':'verified_cache','historical_attempt_id':source['historical_attempt_id']});preserved=ledger.preserve_raw('qwen',task['task_id'],raw_output=raw['raw_output'],metadata={'source':'verified_cache','historical_raw_sha256':raw['raw_output_sha256']});ledger.transition('qwen',task['task_id'],'COMPLETED',record={'text':record['text'],'text_sha256':record['text_sha256'],'raw_output_sha256':preserved['raw_output_sha256'],'semantic_label':record['verifier'],'semantic_failure_blocks_ct2l':False,'cache_reused':True})
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=('validate-only','execute'),required=True);parser.add_argument('--schedule',type=Path,required=True);parser.add_argument('--authorization',type=Path,required=True);parser.add_argument('--run-root',type=Path,required=True);parser.add_argument('--model-dir',type=Path);parser.add_argument('--runtime-config',type=Path);parser.add_argument('--region-config',type=Path);parser.add_argument('--clip',type=Path);parser.add_argument('--cvg-utils-sha256');parser.add_argument('--ollama-url',default='http://127.0.0.1:11434/api/ps');args=parser.parse_args();schedule=json.loads(args.schedule.read_text());validate_schedule(schedule);auth=json.loads(args.authorization.read_text())
 if args.mode=='validate-only':
  if auth.get('status')!='PENDING_OPERATOR_AUTHORIZATION' or auth.get('approved') is not False:raise ValueError('validate-only requiere request pending intacto')
  if args.run_root.exists():raise ValueError('validate-only no reutiliza run-root')
  print(json.dumps({'status':'VALIDATION_PASS_NOT_EXECUTABLE','tasks':138,'qwen_new':132,'qwen_cache':6,'ct2l':138,'loads':4,'models_loaded':False,'attempts_reserved':False,'authorization_consumed':False}));return 0
 if not auth_ok(auth,args.schedule,schedule):raise ValueError('autorización aprobada ausente o divergente')
 if not all((args.model_dir,args.runtime_config,args.region_config,args.clip,args.cvg_utils_sha256)):raise ValueError('rutas de ejecución incompletas')
 consumption=ROOT/auth['consumption_record_path']
 if consumption.exists() or args.run_root.exists():raise ValueError('autorización consumida o run existente')
 with run_lock(args.run_root):
  atomic_immutable_json(consumption,{'schema_version':'1.0','contract_version':'three-variants-authorization-consumption-v1','authorization_sha256':sha_file(args.authorization),'schedule_sha256':sha_file(args.schedule),'run_root':str(args.run_root.resolve().relative_to(ROOT)),'consumed_at_utc':utc()});ledger=MatrixLedger(args.run_root/'ledger',schedule=schedule);ledger.initialize();import_cache(ledger,schedule)
  for number,group in enumerate(schedule['load_groups'],1):
   gate=stable_swap_v2(ollama_url=args.ollama_url);atomic_immutable_json(args.run_root/f'load-{number:03d}-resource-gate.json',gate)
   if not gate['passed']:raise RuntimeError('stable-swap-v2 bloquea antes de carga')
   group_path=args.run_root/f'load-{number:03d}-group.json';atomic_immutable_json(group_path,group)
   if group['kind']=='qwen':command=[sys.executable,str(ROOT/'scripts/run_three_variants_qwen_batch_worker.py'),'--mode','execute','--schedule',str(args.schedule),'--group',str(group_path),'--ledger-root',str(args.run_root/'ledger'),'--model-dir',str(args.model_dir),'--authorization',str(args.authorization)]
   else:command=[sys.executable,str(ROOT/'scripts/run_three_variants_ct2l_batch_worker.py'),'--mode','execute','--schedule',str(args.schedule),'--group',str(group_path),'--ledger-root',str(args.run_root/'ledger'),'--authorization',str(args.authorization),'--runtime-config',str(args.runtime_config),'--region-config',str(args.region_config),'--clip',str(args.clip),'--cvg-utils-sha256',args.cvg_utils_sha256]
   result=supervise_group(command,timeout=7200,output=args.run_root/f'load-{number:03d}-supervisor',identity=group)
   if result['returncode']!=0 or result['timed_out']:
    for task_id in group['task_ids']:
     if ledger.state(group['kind'],task_id)=='RESERVED':ledger.transition(group['kind'],task_id,'UNCERTAIN',record={'reason':'worker terminated without terminal'})
    raise RuntimeError('worker falló; campaña detenida sin retry')
  atomic_immutable_json(args.run_root/'execution-complete.json',{'schema_version':'1.0','status':'COMPLETED_PENDING_GT_EVALUATION','qwen_new':132,'qwen_cache':6,'ct2l':138,'automatic_retries':0,'completed_at_utc':utc()})
if __name__=='__main__':raise SystemExit(main())
