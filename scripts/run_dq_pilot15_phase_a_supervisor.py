#!/usr/bin/env python3
"""Supervisor one-shot DQ-PILOT.15; no ejecuta sin autorización aprobada."""
from __future__ import annotations
import argparse,hashlib,json,os,signal,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
WORKER=ROOT/"scripts/run_dq_pilot14_generic_worker.py"
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def compute_processes():
 result=subprocess.run(["nvidia-smi","--query-compute-apps=pid,process_name","--format=csv,noheader,nounits"],capture_output=True,text=True,check=False)
 return [line.strip() for line in result.stdout.splitlines() if line.strip()] if result.returncode==0 else ["NOT_VERIFIED"]
def main():
 p=argparse.ArgumentParser();p.add_argument("--request",type=Path,required=True);p.add_argument("--authorization",type=Path,required=True);p.add_argument("--runtime",type=Path,required=True);p.add_argument("--configuration",type=Path,required=True);p.add_argument("--panel",type=Path,required=True);p.add_argument("--ranking",type=Path,required=True);p.add_argument("--preflight",type=Path,required=True);p.add_argument("--checkpoint-root",type=Path,required=True);p.add_argument("--outcome-schema",type=Path,required=True);p.add_argument("--output-root",type=Path,required=True);p.add_argument("--timeout-seconds",type=int,default=300);p.add_argument("--validate-only",action="store_true");a=p.parse_args()
 auth=json.loads(a.authorization.read_text())
 expected={"execution_supervisor_sha256":sha(Path(__file__)),"worker_sha256":sha(WORKER),"output_root":str(a.output_root),"request_sha256":sha(a.request),"preflight_sha256":sha(a.preflight),"approved":not a.validate_only,"gpu_authorized":not a.validate_only,"authorization_consumed":False,"one_shot":True,"reusable":False}
 divergent=[key for key,value in expected.items() if auth.get(key)!=value]
 if divergent:raise SystemExit("autorización/supervisor divergente: "+",".join(divergent))
 if not a.validate_only and auth.get("status")!="OPERATOR_AUTHORIZED":raise SystemExit("Fase A no autorizada")
 command=[sys.executable,str(WORKER),"--request",str(a.request),"--authorization",str(a.authorization),"--runtime",str(a.runtime),"--configuration",str(a.configuration),"--panel",str(a.panel),"--ranking",str(a.ranking),"--preflight",str(a.preflight),"--checkpoint-root",str(a.checkpoint_root),"--outcome-schema",str(a.outcome_schema),"--output-root",str(a.output_root)]
 if a.validate_only:command.append("--validate-only")
 if compute_processes():raise SystemExit("procesos CUDA presentes o no verificables")
 started=time.perf_counter();process=subprocess.Popen(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
 timed_out=False;kill_used=False
 try:stdout,stderr=process.communicate(timeout=a.timeout_seconds)
 except subprocess.TimeoutExpired:
  timed_out=True;os.killpg(process.pid,signal.SIGTERM)
  try:stdout,stderr=process.communicate(timeout=10)
  except subprocess.TimeoutExpired:kill_used=True;os.killpg(process.pid,signal.SIGKILL);stdout,stderr=process.communicate()
 post=compute_processes();summary={"status":"VALIDATE_ONLY_PASS" if a.validate_only and process.returncode==0 and not post else "PHASE_A_PROCESS_EXITED" if process.returncode==0 and not post else "PHASE_A_FAILED_OR_RESOURCES_NOT_RELEASED","returncode":process.returncode,"timed_out":timed_out,"sigkill_used":kill_used,"duration_seconds":time.perf_counter()-started,"post_exit_compute_processes":post,"stdout":stdout[-4000:],"stderr":stderr[-4000:],"automatic_retries":0,"worker_launches":1,"gpu_authorized":auth["gpu_authorized"]}
 print(json.dumps(summary,sort_keys=True));return 0 if summary["status"] in {"VALIDATE_ONLY_PASS","PHASE_A_PROCESS_EXITED"} else 2
if __name__=="__main__":raise SystemExit(main())
