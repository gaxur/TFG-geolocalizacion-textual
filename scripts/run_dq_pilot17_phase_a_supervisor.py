#!/usr/bin/env python3
"""Supervisor v17; valida/consume launch envelope antes de un único worker."""
from __future__ import annotations
import argparse,hashlib,json,os,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];WORKER=ROOT/"scripts/run_dq_pilot17_generic_worker.py"
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def reserve(path,document):
 payload=json.dumps(document,sort_keys=True,separators=(",",":"))+"\n";fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"w") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
def processes():
 r=subprocess.run(["nvidia-smi","--query-compute-apps=pid,process_name","--format=csv,noheader,nounits"],capture_output=True,text=True,check=False);return [x.strip() for x in r.stdout.splitlines() if x.strip()] if r.returncode==0 else ["NOT_VERIFIED"]
def main():
 p=argparse.ArgumentParser()
 for name in ("request","authorization","runtime","normalized-runtime","panel","ranking","lineage","preflight","source-package-manifest","failed-run-manifest","outcome-schema"):p.add_argument("--"+name,type=Path,required=True)
 p.add_argument("--checkpoint-root",type=Path,required=True);p.add_argument("--output-root",type=Path,required=True);p.add_argument("--timeout-seconds",type=int,default=300);p.add_argument("--validate-only",action="store_true");a=p.parse_args();auth=json.loads(a.authorization.read_text())
 expected={"execution_supervisor_sha256":sha(Path(__file__)),"worker_sha256":sha(WORKER),"output_root":str(a.output_root),"request_sha256":sha(a.request),"approved":not a.validate_only,"gpu_authorized":not a.validate_only,"authorization_consumed":False,"one_shot":True,"reusable":False}
 bad=[k for k,v in expected.items() if auth.get(k)!=v]
 if bad:raise SystemExit("autorización divergente: "+",".join(bad))
 if not a.validate_only and auth.get("status")!="OPERATOR_AUTHORIZED":raise SystemExit("no autorizado")
 if not a.validate_only:
  reserve(a.authorization.with_name("authorization.reserved.json"),{"schema_version":"1.0","contract_version":"dq-pilot17-authorization-reservation-v1","authorization_sha256":sha(a.authorization),"output_root":str(a.output_root),"consumed_for_launch":True,"reusable":False})
 launch={"schema_version":"1.0","contract_version":"dq-pilot17-launch-envelope-v1","authorization_sha256":sha(a.authorization),"request_sha256":sha(a.request),"worker_sha256":sha(WORKER),"supervisor_sha256":sha(Path(__file__)),"output_root":str(a.output_root),"one_shot":True};launch_path=a.authorization.with_name("launch-envelope.validate-only.json" if a.validate_only else "launch-envelope.json")
 if launch_path.exists():raise SystemExit("launch envelope preexistente")
 launch_path.write_text(json.dumps(launch,sort_keys=True,separators=(",",":"))+"\n");os.chmod(launch_path,0o600)
 command=[sys.executable,str(WORKER)]
 for flag,value in (("request",a.request),("authorization",a.authorization),("runtime",a.runtime),("normalized-runtime",a.normalized_runtime),("panel",a.panel),("ranking",a.ranking),("lineage",a.lineage),("preflight",a.preflight),("source-package-manifest",a.source_package_manifest),("failed-run-manifest",a.failed_run_manifest),("launch-envelope",launch_path),("checkpoint-root",a.checkpoint_root),("outcome-schema",a.outcome_schema),("output-root",a.output_root)):command.extend(["--"+flag,str(value)])
 if a.validate_only:command.append("--validate-only")
 if processes():raise SystemExit("procesos CUDA presentes/no verificables")
 started=time.perf_counter();proc=subprocess.Popen(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True);timed=False;killed=False
 try:stdout,stderr=proc.communicate(timeout=a.timeout_seconds)
 except subprocess.TimeoutExpired:
  timed=True;os.killpg(proc.pid,signal.SIGTERM)
  try:stdout,stderr=proc.communicate(timeout=10)
  except subprocess.TimeoutExpired:killed=True;os.killpg(proc.pid,signal.SIGKILL);stdout,stderr=proc.communicate()
 post=processes();status="VALIDATE_ONLY_PASS" if a.validate_only and proc.returncode==0 and not post else "PHASE_A_EXITED" if proc.returncode==0 and not post else "FAILED_OR_RESOURCES_NOT_RELEASED";print(json.dumps({"status":status,"returncode":proc.returncode,"duration_seconds":time.perf_counter()-started,"timed_out":timed,"sigkill_used":killed,"post_exit_compute_processes":post,"stdout":stdout[-4000:],"stderr":stderr[-4000:],"worker_launches":1,"automatic_retries":0},sort_keys=True));return 0 if status in {"VALIDATE_ONLY_PASS","PHASE_A_EXITED"} else 2
if __name__=="__main__":raise SystemExit(main())
