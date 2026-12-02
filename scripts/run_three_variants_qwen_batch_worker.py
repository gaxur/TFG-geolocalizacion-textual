#!/usr/bin/env python3
"""Worker Qwen batch por brazo; validate-only no importa ni carga modelos."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.three_variants_three_lengths import GENERATION,MODEL,sha_text,validate_schedule
from src.tfg_phase0.three_variants_ledger import MatrixLedger
def selected(schedule,arm,ids):
 rows=[x for x in schedule['tasks'] if x['task_id'] in ids]
 if len(rows)!=len(ids) or any(x['arm']!=arm for x in rows) or [x['task_id'] for x in rows]!=ids:raise ValueError('grupo Qwen no coincide con schedule/orden')
 return rows
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=('validate-only','execute'),required=True);parser.add_argument('--schedule',type=Path,required=True);parser.add_argument('--group',type=Path,required=True);parser.add_argument('--ledger-root',type=Path);parser.add_argument('--model-dir',type=Path);parser.add_argument('--authorization',type=Path);args=parser.parse_args();schedule=json.loads(args.schedule.read_text());validate_schedule(schedule);group=json.loads(args.group.read_text());rows=selected(schedule,group['arm'],group['task_ids'])
 if args.mode=='validate-only':print(json.dumps({'status':'VALIDATION_PASS_NO_MODEL','arm':group['arm'],'tasks':len(rows),'models_loaded':False,'attempts_reserved':False}));return 0
 if not args.authorization or not args.model_dir or not args.ledger_root:raise ValueError('execute requiere autorización/modelo/ledger')
 auth=json.loads(args.authorization.read_text())
 if auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('approved') is not True or auth.get('schedule_sha256')!=__import__('hashlib').sha256(args.schedule.read_bytes()).hexdigest():raise ValueError('autorización no aprobada o divergente')
 from src.tfg_phase0.f5_text_transform import GenerationConfig,QwenTransformersAdapter,validate_transformation
 from src.tfg_phase0.dialogue_freetext_v2 import observation_text_from_transcript,validate_semantic_fidelity
 adapter=QwenTransformersAdapter(args.model_dir,model_id=MODEL['model_id'],revision=MODEL['revision'])
 if adapter.metadata.artifact_manifest_sha256!=MODEL['artifact_sha256']:adapter.close();raise ValueError('snapshot Qwen divergente')
 ledger=MatrixLedger(args.ledger_root,schedule=schedule);config=GenerationConfig(**GENERATION)
 try:
  for row in rows:
   task=row['task_id']
   if ledger.state('qwen',task)=='COMPLETED':continue
   ledger.transition('qwen',task,'RESERVED',record={'worker_group':group['group_id']})
   try:
    result=adapter.generate_prompt(row['prompt'],config);raw=ledger.preserve_raw('qwen',task,raw_output=result.raw_output,metadata={'duration_ms':result.duration_ms,'model':adapter.metadata.__dict__,'prompt_sha256':row['prompt_sha256'],'generation':GENERATION})
    if row['arm']=='baseline_en_cartographic':verification=validate_transformation(row['input_text'],result.text,'translate_en_cartographic',[],config)
    else:verification=validate_semantic_fidelity(observation_text_from_transcript(row['input_text']),result.text)
    ledger.transition('qwen',task,'COMPLETED',record={'text':result.text,'text_sha256':sha_text(result.text),'raw_output_sha256':raw['raw_output_sha256'],'semantic_label':verification,'semantic_failure_blocks_ct2l':False})
   except Exception as error:
    if ledger.state('qwen',task)=='RESERVED':ledger.transition('qwen',task,'FAILED',record={'error_type':type(error).__name__,'message':str(error)})
    raise
 finally:adapter.close()
 return 0
if __name__=='__main__':raise SystemExit(main())
