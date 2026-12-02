"""Ledger y primitivas operativas del piloto semántico FreeText."""
from __future__ import annotations
from contextlib import contextmanager
from datetime import datetime,timezone
import fcntl,hashlib,json,os,re,signal,subprocess,time,urllib.request,uuid
from pathlib import Path
from typing import Any,Mapping
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha_bytes(v):return hashlib.sha256(v).hexdigest()
def sha(path):return sha_bytes(path.read_bytes())
def utc():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def atomic_immutable_json(path:Path,document:Mapping[str,Any]):
 payload=canonical(document)+b'\n';path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():
  if path.read_bytes()!=payload:raise RuntimeError(f'artefacto inmutable divergente: {path}')
  return
 tmp=path.with_name(f'.{path.name}.{uuid.uuid4().hex}.tmp')
 try:
  with tmp.open('xb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
  try:os.link(tmp,path)
  except FileExistsError:
   if path.read_bytes()!=payload:raise RuntimeError(f'carrera inmutable divergente: {path}')
  fd=os.open(path.parent,os.O_RDONLY);os.fsync(fd);os.close(fd)
 finally:tmp.unlink(missing_ok=True)
@contextmanager
def run_lock(root:Path):
 root.mkdir(parents=True,exist_ok=True);handle=(root/'.run.lock').open('a+');fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
 try:yield
 finally:fcntl.flock(handle,fcntl.LOCK_UN);handle.close()
def safe_id(value:str):return re.sub(r'[^a-zA-Z0-9._-]+','_',value)[:80]+'-'+sha_bytes(value.encode())[:16]
def validate_operational_authorization(auth:Mapping[str,Any],*,expected:Mapping[str,Any],root:Path)->Path:
 if any(auth.get(key)!=value for key,value in expected.items()):raise RuntimeError('autorización operativa incompatible')
 if auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('approved') is not True or not auth.get('approved_by') or not auth.get('approved_at_utc'):raise RuntimeError('autorización ausente o pending')
 if auth.get('blocking_requirements'):raise RuntimeError('autorización mantiene bloqueos')
 if auth.get('automatic_retries')!=0 or auth.get('authorization_reusable') is not False:raise RuntimeError('política de consumo incompatible')
 consumption=(root/auth['consumption_record_path']).resolve()
 if root.resolve() not in consumption.parents:raise RuntimeError('ruta de consumo fuera del proyecto')
 if consumption.exists():raise RuntimeError('autorización ya consumida')
 return consumption
class SemanticAttemptLedger:
 def __init__(self,root:Path,*,plan_id:str,maximum:int,kind:str):self.root=root;self.plan_id=plan_id;self.maximum=maximum;self.kind=kind
 def path(self,attempt_id):return self.root/self.kind/safe_id(attempt_id)
 def state(self,attempt_id):
  p=self.path(attempt_id)
  terminal=[x for x in ('completed.json','failed.json','uncertain.json') if (p/x).exists()]
  if len(terminal)>1:raise RuntimeError('terminales contradictorios')
  if terminal:return terminal[0].split('.')[0]
  if (p/'raw.json').exists():return 'raw'
  if (p/'reserved.json').exists():return 'reserved'
  return 'missing'
 def reserve(self,attempt_id,identity):
  state=self.state(attempt_id)
  if state!='missing':raise RuntimeError(f'intento ya consumido: {state}')
  attempted=len(list((self.root/self.kind).glob('*/reserved.json'))) if (self.root/self.kind).exists() else 0
  if attempted>=self.maximum:raise RuntimeError('presupuesto agotado')
  p=self.path(attempt_id);atomic_immutable_json(p/'reserved.json',{'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-attempt-reservation-v1','plan_id':self.plan_id,'attempt_id':attempt_id,'kind':self.kind,'reserved_at_utc':utc(),'identity':dict(identity)});return p
 def raw(self,attempt_id,text,metadata):
  if self.state(attempt_id)!='reserved':raise RuntimeError('raw requiere reserva única')
  atomic_immutable_json(self.path(attempt_id)/'raw.json',{'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-raw-v1','plan_id':self.plan_id,'attempt_id':attempt_id,'raw_output':text,'raw_output_sha256':sha_bytes(text.encode()),'metadata':dict(metadata)})
 def complete(self,attempt_id,record):
  if self.state(attempt_id)!='raw':raise RuntimeError('resultado requiere raw')
  atomic_immutable_json(self.path(attempt_id)/'completed.json',{'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-result-v1','plan_id':self.plan_id,'attempt_id':attempt_id,'completed_at_utc':utc(),'record':dict(record)})
 def fail(self,attempt_id,stage,error):
  if self.state(attempt_id) not in {'reserved','raw'}:raise RuntimeError('fallo requiere intento activo')
  atomic_immutable_json(self.path(attempt_id)/'failed.json',{'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-failure-v1','plan_id':self.plan_id,'attempt_id':attempt_id,'failed_at_utc':utc(),'stage':stage,'error_type':type(error).__name__,'message':str(error)})
 def uncertain(self,attempt_id,reason):
  if self.state(attempt_id) not in {'reserved','raw'}:raise RuntimeError('incierto requiere intento activo')
  atomic_immutable_json(self.path(attempt_id)/'uncertain.json',{'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-uncertain-v1','plan_id':self.plan_id,'attempt_id':attempt_id,'recorded_at_utc':utc(),'reason':reason,'retry_permitted':False})
def supervise_group(command:list[str],*,timeout:int,output:Path,identity:Mapping[str,Any]):
 output.mkdir(parents=True,exist_ok=False);started=utc();stdout_path=output/'stdout.log';stderr_path=output/'stderr.log'
 with stdout_path.open('w') as stdout,stderr_path.open('w') as stderr:
  process=subprocess.Popen(command,stdout=stdout,stderr=stderr,text=True,start_new_session=True);pid=process.pid;timed_out=False;signal_used=None
  atomic_immutable_json(output/'started.json',{'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-supervisor-start-v1','started_at_utc':started,'pid':pid,'pgid':os.getpgid(pid),'timeout_seconds':timeout,'identity':dict(identity)})
  try:process.wait(timeout=timeout)
  except subprocess.TimeoutExpired:
   timed_out=True;signal_used='SIGTERM'
   try:os.killpg(pid,signal.SIGTERM)
   except ProcessLookupError:pass
   try:process.wait(timeout=10)
   except subprocess.TimeoutExpired:
    signal_used='SIGKILL'
    try:os.killpg(pid,signal.SIGKILL)
    except ProcessLookupError:pass
    process.wait()
 result={'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-supervisor-result-v1','started_at_utc':started,'finished_at_utc':utc(),'pid':pid,'returncode':process.returncode,'timed_out':timed_out,'termination_signal':signal_used,'stdout_sha256':sha(stdout_path),'stderr_sha256':sha(stderr_path),'identity':dict(identity)};atomic_immutable_json(output/'result.json',result);return result
def stable_swap_v2(*,ollama_url:str,sleep=time.sleep)->dict[str,Any]:
 keys=('pswpin','pswpout','pgmajfault','pgscan_direct','pgsteal_direct','oom_kill');samples=[]
 for index in range(5):
  mem={}
  for line in Path('/proc/meminfo').read_text().splitlines():
   key,raw=line.split(':',1)
   if key in {'MemAvailable','SwapTotal','SwapFree'}:mem[key]=int(raw.strip().split()[0])*1024
  vm={k:int(v) for k,v in (x.split() for x in Path('/proc/vmstat').read_text().splitlines()) if k in keys};psi={}
  for line in Path('/proc/pressure/memory').read_text().splitlines():
   parts=line.split();psi[parts[0]]=float(dict(x.split('=',1) for x in parts[1:])['avg10'])
  result=subprocess.run(['nvidia-smi','--query-compute-apps=pid,process_name','--format=csv,noheader,nounits'],capture_output=True,text=True);gpu=['NOT_VERIFIED'] if result.returncode else [x.strip() for x in result.stdout.splitlines() if x.strip()];samples.append({'index':index+1,'memory':mem,'vmstat':vm,'psi':psi,'gpu_compute_processes':gpu})
  if index<4:sleep(2)
 first,last=samples[0],samples[-1];deltas={k:last['vmstat'][k]-first['vmstat'][k] for k in keys};blocking={k:v for k,v in deltas.items() if k!='pgmajfault' and v}
 try:ollama=json.loads(urllib.request.urlopen(ollama_url,timeout=3).read()).get('models',[])
 except Exception as error:ollama=[{'status':'NOT_VERIFIED','error':type(error).__name__}]
 ram=[x['memory']['MemAvailable'] for x in samples];psi=max(max(x['psi'].values()) for x in samples);foreign=[row for x in samples for row in x['gpu_compute_processes']];passed=not blocking and not ollama and not foreign and min(ram)>=40*1024**3 and max(ram)-min(ram)<=1024**3 and psi<.10
 return {'schema_version':'1.0','contract_version':'atlas-dialogue-stable-swap-v2','passed':passed,'samples':samples,'deltas':deltas,'blocking_deltas':blocking,'ollama_models':ollama,'foreign_compute_processes':foreign,'minimum_available_bytes':min(ram),'available_variation_bytes':max(ram)-min(ram),'swap_free_minimum_bytes':min(x['memory']['SwapFree'] for x in samples),'processes_modified':False}
