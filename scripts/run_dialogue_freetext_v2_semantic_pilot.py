#!/usr/bin/env python3
"""Runner del piloto semántico; esta versión prepara validate-only."""
from __future__ import annotations
import argparse,json,shutil
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.dialogue_freetext_semantic_pilot import canonical,sha,validate_package
from src.tfg_phase0.dialogue_freetext_semantic_runtime import SemanticAttemptLedger,atomic_immutable_json,run_lock,stable_swap_v2,supervise_group,utc,validate_operational_authorization
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('validate-only','execute'),required=True);p.add_argument('--preparation-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--authorization',type=Path);p.add_argument('--model-dir',type=Path);p.add_argument('--ollama-url',default='http://127.0.0.1:11434/api/ps');p.add_argument('--worker-timeout',type=int,default=1800);a=p.parse_args()
 if a.output.exists():raise SystemExit('output ya existe')
 package=validate_package(a.preparation_root)
 if a.mode=='validate-only':
  a.output.mkdir(parents=True);(a.output/'schedule.json').write_bytes(canonical(package['schedule'])+b'\n');report={'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-pilot-validate-only-v1','status':'VALIDATION_PASS_NOT_EXECUTABLE','preparation_manifest_sha256':sha(a.preparation_root/'manifest.json'),'schedule_sha256':sha(a.output/'schedule.json'),'runner_sha256':sha(Path(__file__)),'worker_sha256':sha(ROOT/'scripts/run_dialogue_freetext_semantic_group_worker.py'),'runtime_module_sha256':sha(ROOT/'src/tfg_phase0/dialogue_freetext_semantic_runtime.py'),'verifier_source_sha256':package['verifier_source_sha256'],'verifier_callable_sha256':package['verifier_callable_sha256'],'authorization_status':package['authorization']['status'],'authorization_approved':package['authorization']['approved'],'attempt_count':package['schedule']['attempt_count'],'load_count':package['schedule']['load_count'],'model_weights_loaded':False,'models_executed':False,'attempts_reserved':False};(a.output/'validate_only_report.json').write_bytes(canonical(report)+b'\n');print(json.dumps({'report_sha256':sha(a.output/'validate_only_report.json'),'schedule_sha256':report['schedule_sha256'],'status':report['status']},indent=2));return
 if a.authorization is None or a.model_dir is None:raise SystemExit('execute requiere autorización y model-dir')
 auth=json.loads(a.authorization.read_text());schedule=package['schedule'];expected={'authorization_id':'atlas-freetext-v2-semantic-pilot-01','experiment_id':schedule['plan_id'],'dataset_sha256':sha(a.preparation_root/'input_dataset.json'),'schedule_sha256':None,'prompt_v1_sha256':package['plan']['arms']['freetext_v1']['prompt_template_sha256'],'prompt_v2_sha256':package['plan']['arms']['freetext_v2']['prompt_template_sha256'],'runner_sha256':sha(Path(__file__)),'worker_sha256':sha(ROOT/'scripts/run_dialogue_freetext_semantic_group_worker.py'),'runtime_module_sha256':sha(ROOT/'src/tfg_phase0/dialogue_freetext_semantic_runtime.py'),'verifier_source_sha256':package['verifier_source_sha256'],'model_artifact_sha256':'d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570','maximum_model_load_attempts':4,'maximum_generation_attempts':24,'authorization_reusable':False,'continue_after_load_failure':False,'continue_after_systemic_worker_failure':False,'generation':{'model_id':'Qwen/Qwen3-8B','revision':'b968826d9c46dd6066d109eabc6255188de91218','seed':0,'do_sample':False,'temperature':0.0,'enable_thinking':False,'max_new_tokens':256},'automatic_retries':0}
 schedule_payload=canonical(schedule)+b'\n';schedule_hash=__import__('hashlib').sha256(schedule_payload).hexdigest();expected['schedule_sha256']=schedule_hash
 try:consumption_path=validate_operational_authorization(auth,expected=expected,root=ROOT)
 except RuntimeError as error:raise SystemExit(str(error)) from error
 if not a.model_dir.is_dir():raise SystemExit('modelo local ausente')
 with run_lock(a.output):
  a.output.mkdir(parents=True,exist_ok=True);(a.output/'schedule.json').write_bytes(schedule_payload);atomic_immutable_json(a.output/'authorization.snapshot.json',auth);consumption={'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-authorization-consumption-v1','authorization_id':auth['authorization_id'],'authorization_sha256':sha(a.authorization),'schedule_sha256':schedule_hash,'run_root':str(a.output.resolve().relative_to(ROOT)),'consumed_at_utc':utc(),'runner_sha256':sha(Path(__file__))};atomic_immutable_json(consumption_path,consumption);atomic_immutable_json(a.output/'authorization-consumption.json',consumption);load_ledger=SemanticAttemptLedger(a.output/'ledger',plan_id=schedule['plan_id'],maximum=4,kind='load')
  for load in schedule['loads']:
   load_id=f"load-{load['load_ordinal']:03d}-{load['arm']}";gate=stable_swap_v2(ollama_url=a.ollama_url);atomic_immutable_json(a.output/f"load-{load['load_ordinal']:03d}-resource-gate.json",gate)
   if not gate['passed']:raise SystemExit('stable-swap-v2 bloquea campaña antes de reservar carga')
   load_ledger.reserve(load_id,load);request={'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-group-worker-request-v1','load_ordinal':load['load_ordinal'],'arm':load['arm'],'attempt_ids':load['attempt_ids'],'schedule_sha256':schedule_hash,'model_artifact_sha256':auth['model_artifact_sha256']};request_path=a.output/f"load-{load['load_ordinal']:03d}-request.json";atomic_immutable_json(request_path,request);command=[sys.executable,str(ROOT/'scripts/run_dialogue_freetext_semantic_group_worker.py'),'--request',str(request_path),'--preparation-root',str(a.preparation_root),'--run-root',str(a.output),'--model-dir',str(a.model_dir)];result=supervise_group(command,timeout=a.worker_timeout,output=a.output/f"load-{load['load_ordinal']:03d}-supervisor",identity=load)
   if result['returncode']!=0 or result['timed_out']:
    generation_ledger=SemanticAttemptLedger(a.output/'ledger',plan_id=schedule['plan_id'],maximum=24,kind='generation')
    for attempt_id in load['attempt_ids']:
     if generation_ledger.state(attempt_id) in {'reserved','raw'}:generation_ledger.uncertain(attempt_id,'worker process ended without a verifiable terminal state')
    load_ledger.uncertain(load_id,'worker failed or timed out');raise SystemExit('worker de grupo falló; campaña detenida')
   report=a.output/f"load-{load['load_ordinal']:03d}-worker-report.json"
   if not report.is_file():load_ledger.uncertain(load_id,'worker report missing');raise SystemExit('worker sin reporte')
   load_ledger.raw(load_id,report.read_text(),{'report_sha256':sha(report)});load_ledger.complete(load_id,{'worker_report_sha256':sha(report),'attempt_ids':load['attempt_ids']})
  atomic_immutable_json(a.output/'execution-complete.json',{'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-execution-complete-v1','status':'COMPLETED_INFERENCE_FROZEN','completed_at_utc':utc(),'schedule_sha256':schedule_hash,'automatic_retries':0})
if __name__=='__main__':main()
