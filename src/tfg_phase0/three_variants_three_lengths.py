"""Contratos CPU para la matriz geográfica de tres variantes y longitudes."""
from __future__ import annotations
import hashlib,json,math
from pathlib import Path
from typing import Any,Mapping
from .dialogue_freetext_v1 import build_freetext_prompt,render_literal_transcript
from .dialogue_freetext_v2 import build_strict_prompt
from .f5_text_transform import prepare_prompt
QUERIES=('H26','H27','H28','H29','H31','H33','H36','H37');REPLAY=QUERIES[1:];LENGTHS=('short','medium','long');ARMS=('baseline_en_cartographic','freetext_v1','freetext_v2')
MODEL={'model_id':'Qwen/Qwen3-8B','revision':'b968826d9c46dd6066d109eabc6255188de91218','artifact_sha256':'d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570'}
GENERATION={'max_new_tokens':256,'seed':0,'do_sample':False,'temperature':0.0,'enable_thinking':False,'max_output_characters':2400,'max_length_ratio':2.5}
def canonical(value:Any)->bytes:return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha_bytes(value:bytes)->str:return hashlib.sha256(value).hexdigest()
def sha_text(value:str)->str:return sha_bytes(value.encode())
def sha_file(path:Path)->str:return sha_bytes(path.read_bytes())
def refresh_schedule_id(schedule:dict[str,Any])->None:
 schedule.pop('schedule_id',None);schedule['schedule_id']='three-variants-schedule-sha256-'+sha_bytes(canonical(schedule))
def reject_forbidden(value:Any,path='$')->None:
 if isinstance(value,Mapping):
  for key,item in value.items():
   lowered=str(key).lower()
   if 'ground_truth' in lowered:
    if item not in (False,None):raise ValueError(f'GT prohibido: {path}.{key}')
    continue
   if any(token in lowered for token in ('reference_lat','reference_lon','exact_candidate','evaluation_assignment')):raise ValueError(f'campo prohibido: {path}.{key}')
   reject_forbidden(item,f'{path}.{key}')
 elif isinstance(value,list):
  for index,item in enumerate(value):reject_forbidden(item,f'{path}[{index}]')
def _turns(session:Mapping[str,Any])->list[dict[str,Any]]:
 rows=[]
 for expected,turn in enumerate(session['state']['turns'],1):
  if turn['index']!=expected or turn.get('answer') is None:raise ValueError('turnos históricos incompatibles')
  question=turn['question']['question'];answer=turn['answer']['literal']
  if sha_text(question)!=turn['question']['question_sha256'] or sha_text(answer)!=turn['answer']['sha256']:raise ValueError('hash histórico divergente')
  rows.append({'index':expected,'question':{'literal':question},'answer':{'literal':answer},'question_sha256':sha_text(question),'answer_sha256':sha_text(answer)})
 return rows
def build_schedule(*,length_manifest:Mapping[str,Any],sessions:Mapping[str,Mapping[str,Any]],source_hashes:Mapping[str,str])->dict[str,Any]:
 reject_forbidden(length_manifest)
 if length_manifest.get('variant_count')!=24 or tuple(length_manifest.get('scope_query_ids',[]))!=QUERIES:raise ValueError('manifest de longitudes incompatible')
 variants={(row['source_query_id'],row['length']):row for row in length_manifest['variants']}
 if set(variants)!={(q,l) for q in QUERIES for l in LENGTHS}:raise ValueError('matriz textual incompleta')
 tasks=[];ordinal=0
 for query in QUERIES:
  for length in LENGTHS:
   variant=variants[(query,length)];text=variant['text_es'];text_hash=sha_text(text)
   if text_hash!=variant['text_sha256']:raise ValueError('hash de variante divergente')
   prompt,_=prepare_prompt(text,'translate_en_cartographic',[]);ordinal+=1;tasks.append(_task(ordinal,query,length,'baseline_en_cartographic',0,text,text_hash,prompt,'f53b-text-transform-v2',None,source_hashes))
 for arm,builder,version in (('freetext_v1',build_freetext_prompt,'dialogue-vpr-freetext-qwen-v1'),('freetext_v2',build_strict_prompt,'dialogue-vpr-freetext-qwen-v2-strict-spatial')):
  for query in REPLAY:
   session=sessions[query];turns=_turns(session)
   if session['query_id']!=query or sha_text(session['description_es'])!=session['description_sha256']:raise ValueError('sesión histórica divergente')
   for length in LENGTHS:
    text=variants[(query,length)]['text_es'];text_hash=sha_text(text)
    for stage in range(len(turns)+1):
     transcript=render_literal_transcript(text,turns[:stage]);prompt=builder(transcript);ordinal+=1;dependencies=[] if stage==0 else [f'{query}:{length}:{arm}:E{stage-1}'];tasks.append(_task(ordinal,query,length,arm,stage,transcript,sha_text(transcript),prompt,version,{'session_sha256':source_hashes[query],'question_answer_prefix':[{k:v for k,v in row.items() if k in ('question_sha256','answer_sha256')} for row in turns[:stage]]},source_hashes,dependencies))
 if ordinal!=138:raise ValueError('presupuesto físico divergente')
 ids=[x['task_id'] for x in tasks]
 if len(set(ids))!=138:raise ValueError('IDs duplicados')
 schedule={'schema_version':'1.0','contract_version':'dialogue-vpr-three-variants-three-lengths-schedule-v1','plan_id':'DIALOGUE-VPR-THREE-VARIANTS-THREE-LENGTHS-01','model':MODEL,'generation':GENERATION,'gallery':{'gallery_id':'madrid-50m','candidate_count':253,'retrieval_method':'exhaustive_cosine','tie_break':'candidate_id_ascending'},'counts':{'tasks':138,'baseline':24,'freetext_v1':57,'freetext_v2':57,'terminal_conditions':66},'tasks':tasks,'ground_truth_used':False,'automatic_retries':0}
 refresh_schedule_id(schedule);return schedule
def _task(ordinal,query,length,arm,stage,input_text,input_sha,prompt,version,provenance,source_hashes,dependencies=None):
 task_id=f'{query}:{length}:{arm}:E{stage}';identity={'task_id':task_id,'query_id':query,'length':length,'arm':arm,'stage':f'E{stage}','input_sha256':input_sha,'prompt_version':version,'prompt_sha256':sha_text(prompt),'model':MODEL,'generation':GENERATION};return {'ordinal':ordinal,**identity,'input_text':input_text,'prompt':prompt,'dependencies':dependencies or [],'source_provenance':provenance,'qwen':{'status':'PLANNED','attempt_id':f'qwen:{task_id}'},'ct2l':{'status':'PLANNED','attempt_id':f'ct2l:{task_id}','depends_on':f'qwen:{task_id}'},'identity_sha256':sha_bytes(canonical(identity))}
def validate_schedule(schedule:Mapping[str,Any])->None:
 reject_forbidden(schedule);tasks=schedule['tasks']
 expected={'tasks':138,'baseline':24,'freetext_v1':57,'freetext_v2':57,'terminal_conditions':66}
 if any(schedule['counts'].get(k)!=v for k,v in expected.items()) or len(tasks)!=138:raise ValueError('conteos inválidos')
 if 'qwen_new' in schedule['counts'] and schedule['counts']['qwen_new']+schedule['counts'].get('qwen_cache_reuse',0)!=138:raise ValueError('conteos de caché inválidos')
 if [x['ordinal'] for x in tasks]!=list(range(1,139)) or len({x['task_id'] for x in tasks})!=138:raise ValueError('orden o IDs inválidos')
 if any(x['query_id'] not in QUERIES or x['length'] not in LENGTHS or x['arm'] not in ARMS for x in tasks):raise ValueError('scope inválido')
 unsigned=dict(schedule);schedule_id=unsigned.pop('schedule_id',None)
 if schedule_id!='three-variants-schedule-sha256-'+sha_bytes(canonical(unsigned)):raise ValueError('schedule_id divergente')
 for row in tasks:
  identity={k:row[k] for k in ('task_id','query_id','length','arm','stage','input_sha256','prompt_version','prompt_sha256','model','generation')}
  if sha_bytes(canonical(identity))!=row['identity_sha256']:raise ValueError('identidad divergente')
  if sha_text(row['input_text'])!=row['input_sha256'] or sha_text(row['prompt'])!=row['prompt_sha256']:raise ValueError('bytes de tarea divergentes')
def audit_cache(schedule:dict[str,Any],pilot_root:Path)->list[dict[str,Any]]:
 candidates={(query,'long',arm,'E0') for query in ('H29','H31','H36') for arm in ('freetext_v1','freetext_v2')};by_key={(x['query_id'],x['length'],x['arm'],x['stage']):x for x in schedule['tasks']};rows=[]
 historical=[]
 for path in sorted((pilot_root/'ledger/generation').glob('*/completed.json')):
  completed=json.loads(path.read_text());reserved=json.loads((path.parent/'reserved.json').read_text());raw=json.loads((path.parent/'raw.json').read_text());record=completed['record'];historical.append((reserved,raw,record,path))
 for key in sorted(candidates):
  task=by_key[key];matches=[x for x in historical if x[2]['input_id']==f'human-{key[0]}-description' and x[2]['arm']==key[2]];checks={}
  if len(matches)!=1:classification='INSUFFICIENT_EVIDENCE';evidence={}
  else:
   reserved,raw,record,path=matches[0];generation=raw['metadata']['generation'];model=raw['metadata']['model'];checks={'input_sha256':reserved['identity']['transcript_sha256']==task['input_sha256']==raw['metadata']['transcript_sha256'],'prompt_sha256':reserved['identity']['prompt_sha256']==task['prompt_sha256']==raw['metadata']['prompt_sha256'],'model_id':model['model_id']==MODEL['model_id'],'revision':model['revision']==MODEL['revision'],'artifact_sha256':model['artifact_manifest_sha256']==MODEL['artifact_sha256'],'generation':generation==GENERATION,'raw_sha256':sha_text(raw['raw_output'])==raw['raw_output_sha256'],'output_identity':record['text']==raw['raw_output'] and record['text_sha256']==raw['raw_output_sha256']}
   classification='VERIFIED_REUSABLE' if all(checks.values()) else 'NOT_REUSABLE';evidence={'historical_completed_path':str(path.relative_to(pilot_root.parent.parent.parent)),'historical_attempt_id':completed['attempt_id'],'raw_output_sha256':raw['raw_output_sha256'],'text':record['text'],'checks':checks}
  task['qwen']['cache_audit']=classification
  if classification=='VERIFIED_REUSABLE':task['qwen']['cache_source']=evidence
  rows.append({'task_id':task['task_id'],'classification':classification,**evidence})
 refresh_schedule_id(schedule);return rows
def validate_ranking(ranking:Mapping[str,Any],expected_universe:set[str]|None=None)->set[str]:
 reject_forbidden(ranking);rows=ranking.get('results',[]);ids=[x.get('candidate_id') for x in rows];scores=[x.get('cosine_similarity') for x in rows]
 if ranking.get('gallery_id')!='madrid-50m' or len(rows)!=253 or len(set(ids))!=253 or [x.get('rank') for x in rows]!=list(range(1,254)):raise ValueError('ranking no exhaustivo')
 if not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in scores) or any(scores[i]<scores[i+1] for i in range(252)):raise ValueError('scores inválidos')
 for row in rows:
  if not isinstance(row.get('latitude'),(int,float)) or not isinstance(row.get('longitude'),(int,float)) or not math.isfinite(row['latitude']) or not math.isfinite(row['longitude']) or not -90<=row['latitude']<=90 or not -180<=row['longitude']<=180:raise ValueError('coordenadas inválidas')
 for left,right in zip(rows,rows[1:]):
  if left['cosine_similarity']==right['cosine_similarity'] and left['candidate_id']>right['candidate_id']:raise ValueError('tie-break inválido')
 universe=set(ids)
 if expected_universe is not None and universe!=expected_universe:raise ValueError('universo divergente')
 return universe
