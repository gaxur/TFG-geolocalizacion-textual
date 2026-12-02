#!/usr/bin/env python3
"""Worker CT2L residente batch; validate-only no importa ni carga CT2L."""
from __future__ import annotations
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.three_variants_three_lengths import canonical,validate_ranking,validate_schedule
from src.tfg_phase0.three_variants_ledger import MatrixLedger
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--mode',choices=('validate-only','execute'),required=True);parser.add_argument('--schedule',type=Path,required=True);parser.add_argument('--group',type=Path,required=True);parser.add_argument('--ledger-root',type=Path);parser.add_argument('--authorization',type=Path);parser.add_argument('--runtime-config',type=Path);parser.add_argument('--region-config',type=Path);parser.add_argument('--clip',type=Path);parser.add_argument('--cvg-utils-sha256');args=parser.parse_args();schedule=json.loads(args.schedule.read_text());validate_schedule(schedule);group=json.loads(args.group.read_text());index={x['task_id']:x for x in schedule['tasks']};rows=[index[x] for x in group['task_ids']]
 if [x['task_id'] for x in rows]!=group['task_ids']:raise ValueError('orden CT2L divergente')
 if args.mode=='validate-only':print(json.dumps({'status':'VALIDATION_PASS_NO_MODEL','tasks':len(rows),'models_loaded':False,'attempts_reserved':False}));return 0
 if not all((args.ledger_root,args.authorization,args.runtime_config,args.region_config,args.clip,args.cvg_utils_sha256)):raise ValueError('execute CT2L incompleto')
 auth=json.loads(args.authorization.read_text())
 if auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('approved') is not True or auth.get('schedule_sha256')!=__import__('hashlib').sha256(args.schedule.read_bytes()).hexdigest():raise ValueError('autorización no aprobada o schedule divergente')
 from src.tfg_phase0.crosstext2loc_runtime import CrossText2LocRetriever,load_runtime_config
 from src.tfg_phase0.interactive_dialogue import ResidentCT2LAdapter
 model,galleries=load_runtime_config(args.runtime_config,project_root=ROOT,cvg_utils_sha256=args.cvg_utils_sha256,clip_weights_path=args.clip);runtime=CrossText2LocRetriever.load(model_config=model,gallery_configs=[x for x in galleries if x.gallery_id=='madrid-50m'],region_config=args.region_config,deep_validate_visual_assets=False);adapter=ResidentCT2LAdapter(runtime,'madrid-50m');ledger=MatrixLedger(args.ledger_root,schedule=schedule);universe=None
 try:
  for row in rows:
   task=row['task_id'];qwen=ledger.recover_completed('qwen',task)
   if qwen is None:raise RuntimeError('CT2L requiere Qwen COMPLETED')
   if ledger.state('ct2l',task)=='COMPLETED':continue
   ledger.transition('ct2l',task,'RESERVED',record={'worker_group':group['group_id']});started=time.perf_counter()
   try:
    ranking=adapter.retrieve_full(query_id=task,text=qwen['text'],language='en');ranking['retrieval_elapsed_ms']=(time.perf_counter()-started)*1000;raw=ledger.preserve_raw('ct2l',task,raw_output=canonical(ranking).decode(),metadata={'query_text_sha256':qwen['text_sha256']});universe=validate_ranking(ranking,universe);ledger.transition('ct2l',task,'COMPLETED',record={'ranking':ranking,'ranking_sha256':raw['raw_output_sha256'],'candidate_universe_sha256':__import__('hashlib').sha256('\n'.join(sorted(universe)).encode()).hexdigest()})
   except Exception as error:
    if ledger.state('ct2l',task)=='RESERVED':ledger.transition('ct2l',task,'FAILED',record={'error_type':type(error).__name__,'message':str(error)})
    raise
 finally:runtime.close()
 return 0
if __name__=='__main__':raise SystemExit(main())
