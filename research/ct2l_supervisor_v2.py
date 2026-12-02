"""Supervisor observable y fail-closed para una llamada CT2L autorizada."""
from __future__ import annotations
import hashlib,json,os,subprocess,time
from datetime import datetime,timezone
from pathlib import Path
from typing import Any,Mapping,Sequence
from research.dialogue_transition_runner_dqdev2 import DialogueTransitionError,canonical

def now():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def sha(path:Path)->str:
 d=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):d.update(block)
 return d.hexdigest()
def atomic(path:Path,doc:Mapping[str,Any]):
 payload=canonical(doc)+b'\n';path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():
  if path.read_bytes()!=payload:raise DialogueTransitionError('checkpoint divergente')
  return
 tmp=path.with_name('.'+path.name+f'.{os.getpid()}.tmp')
 try:
  with tmp.open('xb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
  os.replace(tmp,path);fd=os.open(path.parent,os.O_RDONLY);os.fsync(fd);os.close(fd)
 finally:tmp.unlink(missing_ok=True)
def bounded(value:str,limit:int=16384)->dict[str,Any]:
 raw=value.encode();return {'sha256':hashlib.sha256(raw).hexdigest(),'size_bytes':len(raw),'truncated':len(raw)>limit,'text':raw[:limit].decode(errors='replace')}
def redact(command:Sequence[str])->list[str]:
 secret_flags={'--token','--password','--secret','--api-key'};out=[];hide=False
 for value in command:
  if hide:out.append('[REDACTED]');hide=False
  else:out.append(value);hide=value in secret_flags
 return out
def candidate_ids_hash(ids:Sequence[str])->str:return hashlib.sha256(canonical(list(ids))).hexdigest()
def validate_ranking(doc:Mapping[str,Any],*,call_id:str,expected_ids_hash:str)->dict[str,Any]:
 rows=doc.get('results',[]);ids=[x.get('candidate_id') for x in rows]
 if doc.get('call_id')!=call_id:raise DialogueTransitionError('call_id de ranking divergente')
 if doc.get('candidate_count')!=253 or len(rows)!=253 or [x.get('rank') for x in rows]!=list(range(1,254)) or len(set(ids))!=253:raise DialogueTransitionError('ranking incompleto')
 observed=candidate_ids_hash(ids)
 if observed!=expected_ids_hash:raise DialogueTransitionError('universo de ranking divergente')
 return {'candidate_count':253,'candidate_ids_sha256':observed}
def run_once(*,root:Path,attempt:Mapping[str,Any],command:Sequence[str],ranking_path:Path,expected_ids_hash:str,timeout:int=240,executor=subprocess.run)->dict[str,Any]:
 attempt_path=root/'attempt.json';supervisor_path=root/'supervisor.json'
 if attempt_path.exists():
  existing=json.loads(attempt_path.read_text())
  if existing!=attempt:raise DialogueTransitionError('output reservado por otro intento')
  if supervisor_path.exists():return json.loads(supervisor_path.read_text())
  raise DialogueTransitionError('autorización consumida por intento no terminal')
 atomic(attempt_path,attempt);started=now();tick=time.perf_counter();status='FAILED';kind='PROCESS_INIT_FAILED';result=None;stdout='';stderr='';returncode=None;timed_out=False;validation=None
 try:
  result=executor(list(command),capture_output=True,text=True,timeout=timeout);stdout=result.stdout or '';stderr=result.stderr or '';returncode=result.returncode;kind=('MODEL_INIT_FAILED' if 'MODEL_INIT_STARTED' in stderr else 'WORKER_PRE_MODEL_FAILED') if returncode else 'OUTPUT_MISSING'
  if returncode==0 and ranking_path.is_file():
   try:validation=validate_ranking(json.loads(ranking_path.read_text()),call_id=attempt['call_id'],expected_ids_hash=expected_ids_hash);status='SUCCEEDED';kind=None
   except Exception as error:kind='OUTPUT_CONTRACT_INVALID';stderr+=(('\n' if stderr else '')+f'{type(error).__name__}: {error}');validation=None
  else:validation=None
 except subprocess.TimeoutExpired as error:timed_out=True;kind='WORKER_TIMEOUT';stdout=(error.stdout or '') if isinstance(error.stdout,str) else '';stderr=(error.stderr or '') if isinstance(error.stderr,str) else ''
 except KeyboardInterrupt:kind='INTERRUPTED';stderr='KeyboardInterrupt'
 except BaseException as error:kind='PROCESS_INIT_FAILED';stderr=f'{type(error).__name__}: {error}'
 finished=now();doc={'schema_version':'1.0','contract_version':'dq-dev4-ct2l-supervisor-v2','attempt_id':attempt['attempt_id'],'call_id':attempt['call_id'],'authorization_sha256':attempt['authorization_sha256'],'request_sha256':attempt['request_sha256'],'status':status,'failure_kind':kind,'started_at_utc':started,'finished_at_utc':finished,'duration_ms':(time.perf_counter()-tick)*1000,'command':redact(command),'cwd':str(Path.cwd()),'returncode':returncode,'timed_out':timed_out,'stdout':bounded(stdout),'stderr':bounded(stderr),'artifacts':{'request':{'path':attempt['request_path'],'sha256':attempt['request_sha256']},'ranking':{'path':str(ranking_path),'exists':ranking_path.is_file(),'sha256':sha(ranking_path) if ranking_path.is_file() else None}},'validation':validation,'automatic_retries':0}
 atomic(supervisor_path,doc);return doc
