#!/usr/bin/env python3
"""Worker Qwen de una carga para un grupo congelado del piloto semántico."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.dialogue_freetext_semantic_runtime import SemanticAttemptLedger,atomic_immutable_json,sha,sha_bytes,utc
from src.tfg_phase0.dialogue_freetext_semantic_pilot import BUILDERS,validate_package
from src.tfg_phase0.dialogue_freetext_v2 import observation_text_from_transcript,validate_semantic_fidelity
def main():
 p=argparse.ArgumentParser();p.add_argument('--request',type=Path,required=True);p.add_argument('--preparation-root',type=Path,required=True);p.add_argument('--run-root',type=Path,required=True);p.add_argument('--model-dir',type=Path,required=True);a=p.parse_args();request=json.loads(a.request.read_text());package=validate_package(a.preparation_root);schedule=package['schedule'];load=next(x for x in schedule['loads'] if x['load_ordinal']==request['load_ordinal']);assert load['arm']==request['arm'] and request['schedule_sha256']==sha(a.run_root/'schedule.json') and request['attempt_ids']==load['attempt_ids']
 from src.tfg_phase0.f5_text_transform import GenerationConfig,QwenTransformersAdapter
 adapter=QwenTransformersAdapter(a.model_dir,model_id='Qwen/Qwen3-8B',revision='b968826d9c46dd6066d109eabc6255188de91218')
 if adapter.metadata.artifact_manifest_sha256!=request['model_artifact_sha256']:adapter.close();raise RuntimeError('snapshot Qwen divergente de la autorización')
 ledger=SemanticAttemptLedger(a.run_root/'ledger',plan_id=schedule['plan_id'],maximum=24,kind='generation');records={x['input_id']:x for x in package['dataset']['records']};attempts={x['attempt_id']:x for x in schedule['attempts']};generation=GenerationConfig(max_new_tokens=256,seed=0,do_sample=False,temperature=0.0,enable_thinking=False)
 try:
  for attempt_id in load['attempt_ids']:
   job=attempts[attempt_id];record=records[job['input_id']];prompt=BUILDERS[job['arm']](record['transcript']);assert sha_bytes(prompt.encode())==job['prompt_sha256'];ledger.reserve(attempt_id,job)
   try:
    result=adapter.generate_prompt(prompt,generation);ledger.raw(attempt_id,result.raw_output,{'duration_ms':result.duration_ms,'model':adapter.metadata.__dict__,'generation':generation.__dict__,'prompt_sha256':job['prompt_sha256'],'transcript_sha256':job['transcript_sha256']});verification=validate_semantic_fidelity(observation_text_from_transcript(record['transcript']),result.text);ledger.complete(attempt_id,{'input_id':job['input_id'],'opaque_case_id':job['opaque_case_id'],'source_kind':job['source_kind'],'arm':job['arm'],'text':result.text,'text_sha256':sha_bytes(result.text.encode()),'verifier':verification})
   except Exception as error:
    if ledger.state(attempt_id) in {'reserved','raw'}:ledger.fail(attempt_id,'generation_or_validation',error)
    raise
 finally:adapter.close()
 atomic_immutable_json(a.run_root/f"load-{request['load_ordinal']:03d}-worker-report.json",{'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-group-worker-report-v1','load_ordinal':request['load_ordinal'],'arm':request['arm'],'attempt_count':len(load['attempt_ids']),'completed_at_utc':utc(),'model':adapter.metadata.__dict__});return 0
if __name__=='__main__':raise SystemExit(main())
