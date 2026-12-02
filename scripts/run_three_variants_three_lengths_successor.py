#!/usr/bin/env python3
"""Orquestador sucesor con intérpretes Qwen y CT2L separados."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.dialogue_freetext_semantic_runtime import atomic_immutable_json,run_lock,stable_swap_v2,supervise_group,utc
from src.tfg_phase0.three_variants_dual_runtime import validate_qwen_environment
from src.tfg_phase0.ct2l_isolated_environment import validate_ct2l_environment
from src.tfg_phase0.three_variants_ledger import MatrixLedger
from src.tfg_phase0.three_variants_three_lengths import sha_file,validate_schedule
QWEN_WORKER=ROOT/'scripts/run_three_variants_qwen_batch_worker.py';CT2L_WORKER=ROOT/'scripts/run_three_variants_ct2l_batch_worker.py';V1_MANIFEST=ROOT/'results/generated/dialogue-vpr-three-variants-three-lengths-execution-v1/manifest.json'
def expected(schedule_path:Path,schedule,qwen_python:Path,ct2l_python:Path):return {'authorization_id':'atlas-three-variants-three-lengths-successor-01','experiment_id':schedule['plan_id'],'schedule_sha256':sha_file(schedule_path),'predecessor_execution_manifest_sha256':sha_file(V1_MANIFEST),'maximum_new_qwen_calls':132,'qwen_cache_reuse':6,'maximum_ct2l_calls':138,'maximum_model_loads':4,'automatic_retries':0,'authorization_reusable':False,'qwen_python':str(qwen_python.absolute()),'ct2l_python':str(ct2l_python.absolute()),'qwen_worker_sha256':sha_file(QWEN_WORKER),'ct2l_worker_sha256':sha_file(CT2L_WORKER),'successor_runner_sha256':sha_file(Path(__file__)),'ledger_sha256':sha_file(ROOT/'src/tfg_phase0/three_variants_ledger.py'),'resource_runtime_sha256':sha_file(ROOT/'src/tfg_phase0/dialogue_freetext_semantic_runtime.py'),'dual_runtime_sha256':sha_file(ROOT/'src/tfg_phase0/three_variants_dual_runtime.py')}
def authorized(auth,values):return all(auth.get(k)==v for k,v in values.items()) and auth.get('status')=='OPERATOR_AUTHORIZED' and auth.get('approved') is True and not auth.get('blocking_requirements')
def import_cache(ledger,schedule):
 for task in schedule['tasks']:
  source=task['qwen'].get('cache_source')
  if not source:continue
  historical=ROOT/source['historical_completed_path'];completed=json.loads(historical.read_text());raw=json.loads((historical.parent/'raw.json').read_text());record=completed['record'];ledger.transition('qwen',task['task_id'],'RESERVED',record={'source':'verified_cache','historical_attempt_id':source['historical_attempt_id']});preserved=ledger.preserve_raw('qwen',task['task_id'],raw_output=raw['raw_output'],metadata={'source':'verified_cache','historical_raw_sha256':raw['raw_output_sha256']});ledger.transition('qwen',task['task_id'],'COMPLETED',record={'text':record['text'],'text_sha256':record['text_sha256'],'raw_output_sha256':preserved['raw_output_sha256'],'semantic_label':record['verifier'],'semantic_failure_blocks_ct2l':False,'cache_reused':True})
def preflight(qwen_python,ct2l_python,model_dir):
 qwen=validate_qwen_environment(python=qwen_python,model_dir=model_dir,requirements=ROOT/'requirements-f52-qwen.txt');manifest=json.loads((ROOT/'config/ct2l_isolated_runtime_cvgtext.json').read_text())
 if ct2l_python.absolute()!=ROOT/manifest['python_executable']:raise ValueError('entrypoint CT2L divergente')
 ct2l=validate_ct2l_environment(ROOT/'config/ct2l_isolated_runtime_cvgtext.json',ROOT)
 if Path(qwen['environment_root'])==Path(ct2l['environment_root']):raise ValueError('runtimes no separados')
 return {'qwen':qwen,'ct2l':ct2l,'models_loaded':False,'tokenizer_loaded':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('validate-only','execute'),required=True);p.add_argument('--schedule',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--run-root',type=Path,required=True);p.add_argument('--qwen-python',type=Path,required=True);p.add_argument('--ct2l-python',type=Path,required=True);p.add_argument('--model-dir',type=Path,required=True);p.add_argument('--runtime-config',type=Path);p.add_argument('--region-config',type=Path);p.add_argument('--clip',type=Path);p.add_argument('--cvg-utils-sha256');p.add_argument('--ollama-url',default='http://127.0.0.1:11434/api/ps');a=p.parse_args();schedule=json.loads(a.schedule.read_text());validate_schedule(schedule);auth=json.loads(a.authorization.read_text());runtime=preflight(a.qwen_python,a.ct2l_python,a.model_dir);values=expected(a.schedule,schedule,a.qwen_python,a.ct2l_python)
 if a.mode=='validate-only':
  if auth.get('status')!='PENDING_OPERATOR_AUTHORIZATION' or auth.get('approved') is not False:raise ValueError('validate-only sucesor requiere autorización pending')
  if a.run_root.exists():raise ValueError('run-root sucesor ya existe')
  print(json.dumps({'status':'SUCCESSOR_VALIDATION_PASS_NOT_EXECUTABLE','tasks':138,'qwen_new':132,'qwen_cache':6,'ct2l':138,'qwen_python':values['qwen_python'],'ct2l_python':values['ct2l_python'],'models_loaded':False,'tokenizer_loaded':False,'authorization_consumed':False}));return 0
 if not authorized(auth,values):raise ValueError('autorización sucesora ausente o divergente')
 if not all((a.runtime_config,a.region_config,a.clip,a.cvg_utils_sha256)):raise ValueError('rutas CT2L incompletas')
 consumption=ROOT/auth['consumption_record_path']
 if consumption.exists() or a.run_root.exists():raise ValueError('sucesor consumido o run existente')
 with run_lock(a.run_root):
  atomic_immutable_json(consumption,{'schema_version':'1.0','contract_version':'three-variants-successor-authorization-consumption-v1','authorization_sha256':sha_file(a.authorization),'schedule_sha256':sha_file(a.schedule),'predecessor_manifest_sha256':sha_file(V1_MANIFEST),'run_root':str(a.run_root.resolve().relative_to(ROOT)),'consumed_at_utc':utc()});atomic_immutable_json(a.run_root/'dual-runtime-preflight.json',runtime);ledger=MatrixLedger(a.run_root/'ledger',schedule=schedule);ledger.initialize();import_cache(ledger,schedule)
  for number,group in enumerate(schedule['load_groups'],1):
   gate=stable_swap_v2(ollama_url=a.ollama_url);atomic_immutable_json(a.run_root/f'load-{number:03d}-resource-gate.json',gate)
   if not gate['passed']:raise RuntimeError('stable-swap-v2 bloquea antes de carga')
   group_path=a.run_root/f'load-{number:03d}-group.json';atomic_immutable_json(group_path,group)
   if group['kind']=='qwen':command=[str(a.qwen_python),str(QWEN_WORKER),'--mode','execute','--schedule',str(a.schedule),'--group',str(group_path),'--ledger-root',str(a.run_root/'ledger'),'--model-dir',str(a.model_dir),'--authorization',str(a.authorization)]
   else:command=[str(a.ct2l_python),str(CT2L_WORKER),'--mode','execute','--schedule',str(a.schedule),'--group',str(group_path),'--ledger-root',str(a.run_root/'ledger'),'--authorization',str(a.authorization),'--runtime-config',str(a.runtime_config),'--region-config',str(a.region_config),'--clip',str(a.clip),'--cvg-utils-sha256',a.cvg_utils_sha256]
   result=supervise_group(command,timeout=7200,output=a.run_root/f'load-{number:03d}-supervisor',identity={**group,'python_entrypoint':command[0]})
   if result['returncode']!=0 or result['timed_out']:
    for task_id in group['task_ids']:
     if ledger.state(group['kind'],task_id)=='RESERVED':ledger.transition(group['kind'],task_id,'UNCERTAIN',record={'reason':'successor worker terminated without terminal'})
    raise RuntimeError('worker sucesor falló; sin retry')
  atomic_immutable_json(a.run_root/'execution-complete.json',{'schema_version':'1.0','status':'COMPLETED_PENDING_GT_EVALUATION','qwen_new':132,'qwen_cache':6,'ct2l':138,'automatic_retries':0,'completed_at_utc':utc()})
if __name__=='__main__':raise SystemExit(main())
