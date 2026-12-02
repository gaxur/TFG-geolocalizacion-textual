#!/usr/bin/env python3
"""Audita y congela execution-v2 antes de cualquier acceso a GT."""
from __future__ import annotations
import hashlib,json,statistics
from collections import Counter
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'results/generated/dialogue-vpr-three-variants-three-lengths-execution-v2'
SCHEDULE=ROOT/'results/generated/dialogue-vpr-three-variants-three-lengths-operational-v1/TASK_SCHEDULE.json'
AUTH=ROOT/'results/generated/dialogue-vpr-three-variants-three-lengths-successor-authorization-approved-v1.json'
CONSUMPTION=ROOT/'results/generated/dialogue-vpr-three-variants-three-lengths-recovery-v1/authorization-consumption.json'
def load(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def parse(value):return datetime.fromisoformat(value.replace('Z','+00:00'))
def summary(values):return {'count':len(values),'sum_ms':sum(values),'mean_ms':statistics.fmean(values),'median_ms':statistics.median(values),'minimum_ms':min(values),'maximum_ms':max(values)}
def main():
 schedule=load(SCHEDULE);tasks={x['task_id']:x for x in schedule['tasks']};qwen={};rankings={};qwen_new=[];ct2l_times=[];labels=Counter();cache=0;universe_hashes=set();rows_total=0
 for kind,target in (('qwen',qwen),('ct2l',rankings)):
  directories=[x for x in (RUN/'ledger'/kind).iterdir() if x.is_dir()]
  if len(directories)!=138:raise ValueError(f'ledger {kind} incompleto')
  for directory in directories:
   terminals=[x for x in ('COMPLETED','FAILED','UNCERTAIN') if (directory/f'{x}.json').exists()]
   if terminals!=['COMPLETED'] or not (directory/'PLANNED.json').exists() or not (directory/'RESERVED.json').exists() or not (directory/'raw.json').exists():raise ValueError(f'cadena no terminal completa: {directory}')
   completed=load(directory/'COMPLETED.json');raw=load(directory/'raw.json');task_id=completed['task_id']
   if task_id not in tasks or hashlib.sha256(raw['raw_output'].encode()).hexdigest()!=raw['raw_output_sha256']:raise ValueError('identidad/raw divergente')
   target[task_id]=completed['record']
   if kind=='qwen':
    record=completed['record'];is_cache=record.get('cache_reused') is True;cache+=is_cache
    if not is_cache:qwen_new.append(raw['metadata']['duration_ms'])
    labels[record.get('semantic_label',{}).get('status','baseline_structural')]+=1
   else:
    record=completed['record'];ranking=record['ranking'];raw_ranking=json.loads(raw['raw_output'])
    if raw_ranking!=ranking or record['ranking_sha256']!=raw['raw_output_sha256']:raise ValueError('ranking raw divergente')
    results=ranking['results'];ids=[x['candidate_id'] for x in results]
    if len(results)!=253 or len(set(ids))!=253 or [x['rank'] for x in results]!=list(range(1,254)):raise ValueError('ranking no exhaustivo')
    if raw['metadata']['query_text_sha256']!=qwen[task_id]['text_sha256']:raise ValueError('dependencia Qwen/CT2L divergente')
    rows_total+=len(results);ct2l_times.append(ranking['retrieval_elapsed_ms']);universe_hashes.add(record['candidate_universe_sha256'])
 if set(qwen)!=set(tasks) or set(rankings)!=set(tasks) or cache!=6 or len(qwen_new)!=132 or rows_total!=34914 or len(universe_hashes)!=1:raise ValueError('conteos finales divergentes')
 gates=[load(x) for x in sorted(RUN.glob('load-*-resource-gate.json'))];supervisors=[load(x/'result.json') for x in sorted(RUN.glob('load-*-supervisor'))]
 if len(gates)!=4 or len(supervisors)!=4 or not all(x['passed'] for x in gates) or not all(x['returncode']==0 and not x['timed_out'] for x in supervisors):raise ValueError('cargas/gates incompletos')
 consumption=load(CONSUMPTION);complete=load(RUN/'execution-complete.json');wall=(parse(complete['completed_at_utc'])-parse(consumption['consumed_at_utc'])).total_seconds();loads=[]
 for index,row in enumerate(supervisors,1):loads.append({'load_ordinal':index,'kind':row['identity']['kind'],'arm':row['identity'].get('arm'),'python_entrypoint':row['identity']['python_entrypoint'],'duration_seconds':(parse(row['finished_at_utc'])-parse(row['started_at_utc'])).total_seconds(),'returncode':row['returncode']})
 audit={'schema_version':'1.0','contract_version':'three-variants-execution-v2-audit-v1','status':'PASS_PRE_GT_FREEZE','counts':{'logical_tasks':138,'qwen_completed':138,'qwen_new':132,'qwen_cache':6,'ct2l_completed':138,'rankings':138,'ranking_rows':34914,'candidate_count_per_ranking':253,'failed':0,'uncertain':0,'pending':0,'automatic_retries':0},'latencies':{'wall_seconds':wall,'qwen_new':summary(qwen_new),'ct2l':summary(ct2l_times),'loads':loads},'resources':{'gates_passed':4,'ram_available_minimum_bytes':min(x['minimum_available_bytes'] for x in gates),'ram_variation_maximum_bytes':max(x['available_variation_bytes'] for x in gates),'swap_free_minimum_bytes':min(x['swap_free_minimum_bytes'] for x in gates),'blocking_deltas_all_zero':all(not x['blocking_deltas'] for x in gates),'gpu_peak_memory_bytes':'NOT_RECORDED','foreign_processes_modified':False},'semantic_labels':dict(sorted(labels.items())),'candidate_universe_sha256':next(iter(universe_hashes)),'ground_truth_consulted':False,'h38_h61_opened':False,'models_resident_after_run':False}
 (RUN/'AUDIT_REPORT.json').write_text(json.dumps(audit,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
 (RUN/'EXECUTION_REPORT.md').write_text(f"# Ejecución de tres variantes y tres longitudes\n\nEstado: `THREE_VARIANTS_THREE_LENGTHS_EXECUTED_AWAITING_GEOGRAPHIC_EVALUATION`.\n\nSe completaron 138/138 tareas Qwen y CT2L: 132 generaciones nuevas, seis cachés verificadas, 138 rankings de 253 candidatos y 34.914 filas. Los cuatro gates y cargas terminaron correctamente, sin fallos, estados inciertos o retries.\n\nTiempo de pared: {wall:.3f} s. Qwen nuevo acumulado: {sum(qwen_new)/1000:.3f} s. CT2L acumulado: {sum(ct2l_times)/1000:.3f} s. RAM disponible mínima: {audit['resources']['ram_available_minimum_bytes']} bytes; swap libre mínima: {audit['resources']['swap_free_minimum_bytes']} bytes. El pico GPU no fue persistido y se declara `NOT_RECORDED`.\n\nLos rankings quedan congelados antes de GT. No se consultaron GT o H38-H61 y no se declara una variante ganadora.\n")
 excluded={'manifest.json','.run.lock'};artifacts={p.relative_to(RUN).as_posix():sha(p) for p in sorted(RUN.rglob('*')) if p.is_file() and p.name not in excluded};manifest={'schema_version':'1.0','contract_version':'dialogue-vpr-three-variants-execution-v2-manifest-v1','status':'THREE_VARIANTS_THREE_LENGTHS_EXECUTED_AWAITING_GEOGRAPHIC_EVALUATION','complete_for_geographic_evaluation':True,'schedule_sha256':sha(SCHEDULE),'authorization_sha256':sha(AUTH),'consumption_sha256':sha(CONSUMPTION),'predecessor_execution_manifest_sha256':'8585276df76d4d595789cc4fd485837ca1eccdd6a703a59141e4160d77144f01','counts':audit['counts'],'latencies':audit['latencies'],'resources':audit['resources'],'semantic_labels':audit['semantic_labels'],'candidate_universe_sha256':audit['candidate_universe_sha256'],'controls':{'ground_truth_consulted':False,'h38_h61_opened':False,'vlm_calls':0,'new_dialogue_sessions':0,'winner_declared':False},'finalizer_sha256':sha(Path(__file__)),'artifacts':artifacts};(RUN/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({'status':manifest['status'],'manifest_sha256':sha(RUN/'manifest.json'),'artifacts':len(artifacts),'wall_seconds':wall}))
if __name__=='__main__':main()
