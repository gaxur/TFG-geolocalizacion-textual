#!/usr/bin/env python3
"""Materializa el schedule CPU de 138 tareas sin inferencia ni GT."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.three_variants_three_lengths import audit_cache,build_schedule,canonical,refresh_schedule_id,sha_file,validate_schedule
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--length-manifest',type=Path,default=ROOT/'results/generated/description-length-experiments/manifest.json');parser.add_argument('--session-inventory',type=Path,default=ROOT/'results/generated/dialogue-h27-h37-joint-evaluation-v1/session_inventory.json');parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
 lengths=json.loads(args.length_manifest.read_text());inventory=json.loads(args.session_inventory.read_text());sessions={};hashes={}
 for row in inventory:
  path=ROOT/row['path'];session=json.loads(path.read_text())
  if session.get('session_sha256')!=row['session_sha256']:raise ValueError(f"contrato de sesión divergente: {row['query_id']}")
  sessions[row['query_id']]=session;hashes[row['query_id']]=sha_file(path)
 schedule=build_schedule(length_manifest=lengths,sessions=sessions,source_hashes=hashes);schedule['inputs']={'length_manifest_sha256':sha_file(args.length_manifest),'session_inventory_sha256':sha_file(args.session_inventory),'session_sha256':dict(sorted(hashes.items()))};schedule['cache_audit']=audit_cache(schedule,ROOT/'results/generated/dialogue-vpr-freetext-v2-semantic-pilot-execution-v1');schedule['counts']['qwen_new']=sum(x['qwen'].get('cache_audit')!='VERIFIED_REUSABLE' for x in schedule['tasks']);schedule['counts']['qwen_cache_reuse']=138-schedule['counts']['qwen_new'];schedule['load_groups']=[{'group_id':'qwen-baseline','kind':'qwen','arm':'baseline_en_cartographic','task_ids':[x['task_id'] for x in schedule['tasks'] if x['arm']=='baseline_en_cartographic']},{'group_id':'qwen-freetext-v1','kind':'qwen','arm':'freetext_v1','task_ids':[x['task_id'] for x in schedule['tasks'] if x['arm']=='freetext_v1' and x['qwen'].get('cache_audit')!='VERIFIED_REUSABLE']},{'group_id':'qwen-freetext-v2','kind':'qwen','arm':'freetext_v2','task_ids':[x['task_id'] for x in schedule['tasks'] if x['arm']=='freetext_v2' and x['qwen'].get('cache_audit')!='VERIFIED_REUSABLE']},{'group_id':'ct2l-all','kind':'ct2l','arm':None,'task_ids':[x['task_id'] for x in schedule['tasks']]}];refresh_schedule_id(schedule);validate_schedule(schedule)
 if args.output.exists():raise ValueError('output ya existe')
 args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_bytes(canonical(schedule)+b'\n');print(json.dumps({'schedule_id':schedule['schedule_id'],'sha256':sha_file(args.output),'tasks':len(schedule['tasks'])}))
if __name__=='__main__':main()
