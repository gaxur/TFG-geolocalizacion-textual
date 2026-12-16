"""Supervisor observable CPU-testable para una compilación Qwen."""
from __future__ import annotations
import hashlib,json,subprocess,time
from pathlib import Path
from typing import Any,Mapping,Sequence
from research.ct2l_supervisor_v3 import atomic,bounded,now,redact,sha
from research.dialogue_transition_runner_dqdev2 import DialogueTransitionError
def run_once(*,root:Path,attempt:Mapping[str,Any],command:Sequence[str],raw_path:Path,timeout:int=240,executor=subprocess.run)->dict[str,Any]:
 ap=root/'attempt.json';sp=root/'supervisor.json'
 if ap.exists():
  if json.loads(ap.read_text())!=attempt:raise DialogueTransitionError('output reservado por otro intento')
  if sp.exists():return json.loads(sp.read_text())
  raise DialogueTransitionError('autorización consumida por intento no terminal')
 atomic(ap,attempt);started=now();tick=time.perf_counter();status='FAILED';kind='PROCESS_INIT_FAILED';stdout=stderr='';rc=None;timed=False
 try:
  result=executor(list(command),capture_output=True,text=True,timeout=timeout);stdout=result.stdout or '';stderr=result.stderr or '';rc=result.returncode;kind='WORKER_NONZERO' if rc else 'OUTPUT_MISSING'
  if rc==0 and raw_path.is_file():status='WORKER_COMPLETED';kind=None
 except subprocess.TimeoutExpired as e:kind='WORKER_TIMEOUT';timed=True;stdout=e.stdout or '';stderr=e.stderr or ''
 except BaseException as e:kind='PROCESS_INIT_FAILED';stderr=f'{type(e).__name__}: {e}'
 doc={'schema_version':'1.0','contract_version':'dq-dev61-qwen-supervisor-v1','attempt_id':attempt['attempt_id'],'call_id':attempt['call_id'],'authorization_sha256':attempt['authorization_sha256'],'request_sha256':attempt['request_sha256'],'status':status,'failure_kind':kind,'started_at_utc':started,'finished_at_utc':now(),'duration_ms':(time.perf_counter()-tick)*1000,'command':redact(command),'returncode':rc,'timed_out':timed,'stdout':bounded(stdout),'stderr':bounded(stderr),'raw_artifact':{'path':str(raw_path),'exists':raw_path.is_file(),'sha256':sha(raw_path) if raw_path.is_file() else None},'automatic_retries':0};atomic(sp,doc);return doc
