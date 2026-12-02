"""Puerto filesystem privado para un supervisor DQ-Pilot externo y autorizado."""
from __future__ import annotations
import hashlib,json,os,shutil,time,uuid
from pathlib import Path
from typing import Any,Mapping

class ExternalSpoolError(RuntimeError):pass
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def atomic(path:Path,document:Mapping[str,Any])->None:
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
 with tmp.open("x",encoding="utf-8") as stream:json.dump(document,stream,sort_keys=True,separators=(",",":"),ensure_ascii=False);stream.write("\n");stream.flush();os.fsync(stream.fileno())
 os.replace(tmp,path);os.chmod(path,0o600);fd=os.open(path.parent,os.O_RDONLY|getattr(os,"O_DIRECTORY",0));os.fsync(fd);os.close(fd)

class DQPilotExternalSpoolExecutionPort:
 """Publica una sola operación y consume solo un commit terminal ya validado."""
 def __init__(self,*,spool_root:Path,timeout_seconds:int=180,poll_seconds:float=.25):
  self.root=spool_root.resolve();self.timeout_seconds=timeout_seconds;self.poll_seconds=poll_seconds
  if timeout_seconds<=0 or poll_seconds<=0:raise ValueError("timeouts spool inválidos")
  for name in ("requests","results"):path=self.root/name;path.mkdir(parents=True,exist_ok=True);os.chmod(path,0o700)
 def execute(self,*,request_path:Path,operation_root:Path)->Mapping[str,Any]:
  request_path=request_path.resolve();operation_root=operation_root.resolve()
  if request_path.parent!=operation_root or not request_path.is_file():raise ExternalSpoolError("request fuera de operation_root")
  request=json.loads(request_path.read_text());request_id=request.get("request_id")
  if not isinstance(request_id,str) or not request_id.startswith("dq-pilot13-round-request-sha256-"):raise ExternalSpoolError("request_id DQ inválido")
  request_sha=sha(request_path);slot=self.root/"requests"/request_id;result=self.root/"results"/request_id
  if slot.exists():
   envelope=json.loads((slot/"envelope.json").read_text())
   if envelope.get("request_sha256")!=request_sha:raise ExternalSpoolError("request_id reutilizado con otros bytes")
  else:
   temporary=slot.with_name(f".{slot.name}.{uuid.uuid4().hex}.tmp");temporary.mkdir(mode=0o700)
   shutil.copy2(request_path,temporary/"request.json")
   media=operation_root/"media"
   if not media.is_dir():raise ExternalSpoolError("media DQ ausente")
   shutil.copytree(media,temporary/"media")
   media_rows=[]
   for row in request.get("images",[]):
    source=temporary/str(row["logical_path"])
    if not source.is_file() or sha(source)!=row["sha256"] or source.stat().st_size!=row["size_bytes"]:raise ExternalSpoolError("media DQ divergente")
    media_rows.append({"image_ref":row["image_ref"],"sha256":row["sha256"],"size_bytes":row["size_bytes"]})
   atomic(temporary/"envelope.json",{"schema_version":"1.0","contract_version":"dq-pilot25-external-spool-request-v1","request_id":request_id,"request_sha256":request_sha,"media":media_rows,"automatic_retries":0,"ground_truth_used":False})
   os.replace(temporary,slot);fd=os.open(slot.parent,os.O_RDONLY|getattr(os,"O_DIRECTORY",0));os.fsync(fd);os.close(fd)
  deadline=time.monotonic()+self.timeout_seconds
  while time.monotonic()<deadline:
   commit=result/"terminal-commit.json";projection=result/"generation-projection.json"
   if commit.is_file() and projection.is_file():
    terminal=json.loads(commit.read_text());public=json.loads(projection.read_text())
    if terminal.get("request_sha256")!=request_sha or terminal.get("projection_sha256")!=sha(projection):raise ExternalSpoolError("commit terminal DQ divergente")
    if public.get("request_sha256")!=request_sha or "raw_output" in public or public.get("reasoning_public") is not False or public.get("private_output_retained") is not True:raise ExternalSpoolError("proyección pública DQ inválida")
    runtime=operation_root/"runtime";runtime.mkdir(exist_ok=True);atomic(runtime/"generation-projection.json",public);atomic(runtime/"external-terminal-commit.json",terminal);return public
   time.sleep(self.poll_seconds)
  raise ExternalSpoolError("resultado DQ no disponible; no se reintenta")
