#!/usr/bin/env python3
"""Supervisor CPU externo de Fase B residente; GPU solo con lease/auths aprobadas."""
from __future__ import annotations
import argparse,hashlib,json,os,select,signal,subprocess,sys,time
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_resident_ipc_v1 import validate_message  # noqa:E402
from research.dq_pilot_resident_monitor_v1 import MonitorPolicy,ProcSampleProvider,ResidentMonitor  # noqa:E402
WORKER=ROOT/"scripts/run_dq_pilot20_resident_worker.py"
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def reserve(path,doc):
 raw=json.dumps(doc,sort_keys=True,separators=(",",":"))+"\n";fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"w") as stream:stream.write(raw);stream.flush();os.fsync(stream.fileno())
def validate(root,policy_path,*,require_approved):
 lease_path=root/("lease.approved.json" if require_approved else "lease.pending.json");lease=json.loads(lease_path.read_text());policy=json.loads(policy_path.read_text());schema=json.loads((ROOT/"schemas/dq_pilot20_resident_lease.schema.json").read_text());errors=list(Draft202012Validator(schema).iter_errors(lease))
 if errors:raise SystemExit("lease schema: "+errors[0].message)
 if require_approved and (lease["status"]!="OPERATOR_AUTHORIZED" or not lease["approved"] or not lease["gpu_authorized"]):raise SystemExit("lease no aprobada")
 if not require_approved and (lease["status"]!="PENDING_OPERATOR_AUTHORIZATION" or lease["approved"] or lease["gpu_authorized"]):raise SystemExit("lease pending incompatible")
 if lease["policy_sha256"]!=sha(policy_path) or lease["worker_sha256"]!=sha(WORKER) or lease["supervisor_sha256"]!=sha(Path(__file__)):raise SystemExit("lease/code/policy divergente")
 auths=[]
 for slot in (1,2):
  request=root/f"request-{slot}/request.json";auth_path=root/f"request-{slot}"/("authorization.approved.json" if require_approved else "authorization.pending.json");auth=json.loads(auth_path.read_text())
  if auth["request_sha256"]!=sha(request) or auth["lease_sha256"]!=sha(lease_path) or auth["slot"]!=slot or auth["session_id"]!=lease["session_id"] or auth["single_use"] is not True or auth["reusable"] is not False or auth["authorization_consumed"] is not False:raise SystemExit(f"auth {slot} divergente")
  if require_approved and (not auth["approved"] or not auth["gpu_authorized"]):raise SystemExit(f"auth {slot} no aprobada")
  if not require_approved and (auth["approved"] or auth["gpu_authorized"]):raise SystemExit(f"auth {slot} pending incompatible")
  auths.append((auth_path,auth))
 projected=[]
 for _,auth in auths:
  value={**auth,"lease_sha256":None,"status":"PENDING_OPERATOR_AUTHORIZATION","approved":False,"gpu_authorized":False,"authorization_consumed":False};projected.append(hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()+b"\n").hexdigest())
 if lease["request_authorization_sha256"]!=projected:raise SystemExit("lease no liga identidades proyectadas de autorizaciones")
 return lease_path,lease,auths,policy
def terminate(proc):
 if proc.poll() is not None:return False
 os.killpg(proc.pid,signal.SIGTERM)
 try:proc.wait(timeout=10);return False
 except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait();return True
def main():
 p=argparse.ArgumentParser();p.add_argument("--session-root",type=Path,required=True);p.add_argument("--policy",type=Path,required=True);p.add_argument("--runtime",type=Path,required=True);p.add_argument("--checkpoint-root",type=Path,required=True);p.add_argument("--outcome-schema",type=Path,required=True);p.add_argument("--output-root",type=Path,required=True);p.add_argument("--load-timeout",type=int,default=180);p.add_argument("--generation-timeout",type=int,default=120);p.add_argument("--idle-timeout",type=int,default=300);p.add_argument("--total-timeout",type=int,default=600);p.add_argument("--validate-only",action="store_true");p.add_argument("--worker-command",nargs="+");a=p.parse_args();lease_path,lease,auths,policy=validate(a.session_root,a.policy,require_approved=not a.validate_only)
 if a.output_root.exists():raise SystemExit("output-root preexistente")
 if a.validate_only:
  print(json.dumps({"status":"DQ_PILOT20_TWO_REQUEST_VALIDATE_ONLY_PASS","request_count":2,"lease_approved":False,"request_authorizations_approved":0,"model_loads":0,"generate_calls":0,"gpu_used":False},sort_keys=True));return 0
 reserve(a.session_root/"lease.reserved.json",{"contract_version":"dq-pilot20-lease-reservation-v1","lease_sha256":sha(lease_path),"output_root":str(a.output_root),"single_use":True})
 for slot,(path,auth) in enumerate(auths,1):reserve(a.session_root/f"request-{slot}/authorization.reserved.json",{"contract_version":"dq-pilot20-request-reservation-v1","authorization_sha256":sha(path),"slot":slot,"single_use":True})
 a.output_root.mkdir(parents=True,mode=0o700);os.chmod(a.output_root,0o700);read_fd,write_fd=os.pipe();env=dict(os.environ);env["DQ_PILOT_STATUS_FD"]=str(write_fd);command=a.worker_command or [sys.executable,str(WORKER),"--session-root",str(a.session_root),"--checkpoint-root",str(a.checkpoint_root),"--runtime",str(a.runtime),"--outcome-schema",str(a.outcome_schema)];proc=subprocess.Popen(command,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True,pass_fds=(write_fd,));os.close(write_fd)
 monitor=ResidentMonitor(a.output_root/"monitor",run_id=lease["session_id"],provider=ProcSampleProvider(),policy=MonitorPolicy(interval_seconds=policy["monitor"]["interval_seconds"],minimum_available_bytes=policy["monitor"]["minimum_host_available_bytes"],maximum_psi_avg10=policy["monitor"]["maximum_memory_psi_avg10_exclusive"],maximum_owned_rss_bytes=policy["monitor"]["maximum_owned_rss_bytes"]));monitor.register_target(proc.pid);monitor.start();sequence=1;buffer=b"";started=time.monotonic();stage_started=started;killed=False;protocol_error=None
 pipe_eof=False
 while True:
  if monitor.failed:protocol_error=monitor.failed_reason;break
  if proc.poll() is not None and pipe_eof:break
  now=time.monotonic()
  if now-started>a.total_timeout:protocol_error="TOTAL_TIMEOUT";break
  timeout=a.total_timeout
  if monitor.stage=="MODEL_LOADING":timeout=a.load_timeout
  elif monitor.stage=="GENERATING":timeout=a.generation_timeout
  elif monitor.stage=="IDLE":timeout=a.idle_timeout
  if now-stage_started>timeout:protocol_error="STAGE_TIMEOUT";break
  ready,_,_=select.select([read_fd],[],[],.1)
  if ready:
   chunk=os.read(read_fd,65536)
   if not chunk:pipe_eof=True;continue
   buffer+=chunk
   while b"\n" in buffer:
    raw,buffer=buffer.split(b"\n",1);message=validate_message(json.loads(raw),session_id=lease["session_id"],expected_sequence=sequence);sequence+=1;stage_started=time.monotonic()
    if message["kind"]=="STAGE":monitor.emit(message["stage"],message["detail"])
    elif message["kind"]=="CUDA_SNAPSHOT":monitor.cuda_snapshot({key:message["detail"].get(source) for key,source in (("allocated_bytes","cuda_allocated_bytes"),("reserved_bytes","cuda_reserved_bytes"),("max_allocated_bytes","cuda_peak_allocated_bytes"),("max_reserved_bytes","cuda_peak_reserved_bytes"))})
    elif message["kind"] in {"RELEASED","WORKER_EXITING"}:pass
 if protocol_error:killed=terminate(proc)
 stdout,stderr=proc.communicate();os.close(read_fd)
 if monitor.stage=="RELEASING" and not monitor.failed:monitor.emit("POSTFLIGHT",{"worker_returncode":proc.returncode})
 summary=monitor.finish();result={"schema_version":"1.0","contract_version":"dq-pilot20-resident-supervisor-result-v1","status":"COMPLETED" if proc.returncode==0 and not protocol_error and summary["status"]=="MONITOR_PASS" else "FAILED_NO_RETRY","returncode":proc.returncode,"protocol_error":protocol_error,"sigkill_used":killed,"worker_launches":1,"automatic_retries":0,"stdout":stdout[-4000:],"stderr":stderr[-4000:],"monitor_summary":summary};(a.output_root/"supervisor.json").write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n");os.chmod(a.output_root/"supervisor.json",0o600);print(json.dumps(result,sort_keys=True));return 0 if result["status"]=="COMPLETED" else 2
if __name__=="__main__":raise SystemExit(main())
