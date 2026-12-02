"""Ledger atómico de estado único para la matriz de 138 tareas."""
from __future__ import annotations
import fcntl,json
from contextlib import contextmanager
from pathlib import Path
from typing import Any,Mapping
from .dialogue_freetext_semantic_runtime import atomic_immutable_json,sha_bytes,utc
STATES=('PLANNED','RESERVED','COMPLETED','FAILED','UNCERTAIN')
class MatrixLedger:
 def __init__(self,root:Path,*,schedule:Mapping[str,Any]):self.root=root;self.schedule=schedule;self.tasks={x['task_id']:x for x in schedule['tasks']}
 def initialize(self):
  for task_id,task in self.tasks.items():
   for kind in ('qwen','ct2l'):atomic_immutable_json(self._dir(kind,task_id)/'PLANNED.json',{'schema_version':'1.0','contract_version':'three-variants-attempt-state-v1','state':'PLANNED','kind':kind,'attempt_id':task[kind]['attempt_id'],'task_id':task_id,'identity_sha256':task['identity_sha256'],'schedule_id':self.schedule['schedule_id']})
 def _dir(self,kind,task_id):return self.root/kind/(sha_bytes(task_id.encode())[:16]+'-'+task_id.replace(':','_'))
 def state(self,kind,task_id):
  present=[state for state in STATES if (self._dir(kind,task_id)/f'{state}.json').exists()]
  if not present:return 'MISSING'
  chains=(['PLANNED'],['PLANNED','RESERVED'],['PLANNED','RESERVED','COMPLETED'],['PLANNED','RESERVED','FAILED'],['PLANNED','RESERVED','UNCERTAIN'])
  if present not in chains:raise RuntimeError('ledger con cadena contradictoria')
  return present[-1]
 @contextmanager
 def lock(self):
  self.root.mkdir(parents=True,exist_ok=True);handle=(self.root/'.lock').open('a+');fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:yield
  finally:fcntl.flock(handle,fcntl.LOCK_UN);handle.close()
 def transition(self,kind,task_id,target,*,record:Mapping[str,Any]):
  if task_id not in self.tasks or kind not in {'qwen','ct2l'} or target not in STATES[1:]:raise ValueError('transición inválida')
  current=self.state(kind,task_id);allowed={'PLANNED':{'RESERVED'},'RESERVED':{'COMPLETED','FAILED','UNCERTAIN'}}
  if target not in allowed.get(current,set()):raise RuntimeError(f'transición prohibida: {current}->{target}')
  directory=self._dir(kind,task_id);document={'schema_version':'1.0','contract_version':'three-variants-attempt-state-v1','state':target,'kind':kind,'attempt_id':self.tasks[task_id][kind]['attempt_id'],'task_id':task_id,'identity_sha256':self.tasks[task_id]['identity_sha256'],'schedule_id':self.schedule['schedule_id'],'recorded_at_utc':utc(),'record':dict(record)}
  atomic_immutable_json(directory/f'{target}.json',document);return document
 def preserve_raw(self,kind,task_id,*,raw_output:str,metadata:Mapping[str,Any]):
  if self.state(kind,task_id)!='RESERVED':raise RuntimeError('raw requiere RESERVED')
  document={'schema_version':'1.0','contract_version':'three-variants-raw-v1','kind':kind,'attempt_id':self.tasks[task_id][kind]['attempt_id'],'task_id':task_id,'identity_sha256':self.tasks[task_id]['identity_sha256'],'raw_output':raw_output,'raw_output_sha256':sha_bytes(raw_output.encode()),'metadata':dict(metadata)};atomic_immutable_json(self._dir(kind,task_id)/'raw.json',document);return document
 def recover_completed(self,kind,task_id):
  if self.state(kind,task_id)!='COMPLETED':return None
  return json.loads((self._dir(kind,task_id)/'COMPLETED.json').read_text())['record']
