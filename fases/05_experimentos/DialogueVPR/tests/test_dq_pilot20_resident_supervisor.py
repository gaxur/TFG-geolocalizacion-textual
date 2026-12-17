import hashlib,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];SUPERVISOR=ROOT/"scripts/run_dq_pilot20_resident_supervisor.py";FAKE=ROOT/"fases/05_experimentos/DialogueVPR/tests/fixtures/dq_pilot20_resident_worker_fake.py";POLICY=ROOT/"config/dq_pilot19_resident_policy.json";PACKAGE=Path("/tmp/opencode/dq-pilot20-real-phase-b-v4")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def approved_copy(tmp_path):
 root=tmp_path/"session";import shutil;shutil.copytree(PACKAGE,root);pending=json.loads((root/"lease.pending.json").read_text());lease={**pending,"status":"OPERATOR_AUTHORIZED","approved":True,"gpu_authorized":True};(root/"lease.approved.json").write_text(json.dumps(lease,sort_keys=True,separators=(",",":"))+"\n");lease_sha=sha(root/"lease.approved.json")
 for path in (root/"lease.reserved.json",root/"lease.consumed.json",root/"approval-manifest.json",root/"preflight-dq-pilot21.json"):
  path.unlink(missing_ok=True)
 for slot in (1,2):
  for path in (root/f"request-{slot}/authorization.reserved.json",root/f"request-{slot}/authorization.consumed.json"):
   path.unlink(missing_ok=True)
  path=root/f"request-{slot}/authorization.pending.json";auth=json.loads(path.read_text());approved={**auth,"status":"OPERATOR_AUTHORIZED","approved":True,"gpu_authorized":True,"lease_sha256":lease_sha};(root/f"request-{slot}/authorization.approved.json").write_text(json.dumps(approved,sort_keys=True,separators=(",",":"))+"\n")
 # Lease projected identities remain based on lease_sha256=null by contract.
 return root
def command(root,out,mode,**timeouts):
 values=[sys.executable,str(SUPERVISOR),"--session-root",str(root),"--policy",str(POLICY),"--runtime",str(root/"runtime.json"),"--checkpoint-root","/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce","--outcome-schema",str(ROOT/"schemas/dq_pilot_host_outcome_v1.schema.json"),"--output-root",str(out),"--worker-command",sys.executable,str(FAKE),"dq-pilot20-resident-h27-h28-v1",mode]
 for key,value in timeouts.items():values.extend(["--"+key.replace("_","-"),str(value)])
 return values
def test_validate_only_real_package_no_gpu(tmp_path):
 out=tmp_path/"out";result=subprocess.run([sys.executable,str(SUPERVISOR),"--session-root",str(PACKAGE),"--policy",str(POLICY),"--runtime",str(PACKAGE/"runtime.json"),"--checkpoint-root","/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce","--outcome-schema",str(ROOT/"schemas/dq_pilot_host_outcome_v1.schema.json"),"--output-root",str(out),"--validate-only"],cwd=ROOT,capture_output=True,text=True);assert result.returncode==0,result.stderr;doc=json.loads(result.stdout);assert doc["status"]=="DQ_PILOT20_TWO_REQUEST_VALIDATE_ONLY_PASS" and doc["gpu_used"] is False and not out.exists()
def test_fake_worker_happy_path_monitor_and_single_launch(tmp_path):
 root=approved_copy(tmp_path);out=tmp_path/"out";result=subprocess.run(command(root,out,"ok"),cwd=ROOT,capture_output=True,text=True);assert result.returncode==0,result.stderr;doc=json.loads(result.stdout);assert doc["status"]=="COMPLETED" and doc["worker_launches"]==1 and doc["automatic_retries"]==0 and doc["monitor_summary"]["status"]=="MONITOR_PASS" and doc["monitor_summary"]["observed_stages"]==["PRELOAD","MODEL_LOADING","MODEL_READY","PROCESSING","GENERATING","IDLE","PROCESSING","GENERATING","IDLE","RELEASING","POSTFLIGHT"]
def test_load_timeout_no_retry(tmp_path):
 root=approved_copy(tmp_path);out=tmp_path/"out";result=subprocess.run(command(root,out,"load-timeout",load_timeout=1,total_timeout=5),cwd=ROOT,capture_output=True,text=True);assert result.returncode==2;doc=json.loads(result.stdout);assert doc["status"]=="FAILED_NO_RETRY" and doc["protocol_error"]=="STAGE_TIMEOUT" and doc["worker_launches"]==1 and doc["automatic_retries"]==0
def test_generation_failure_no_second_worker(tmp_path):
 root=approved_copy(tmp_path);out=tmp_path/"out";result=subprocess.run(command(root,out,"fail-generation"),cwd=ROOT,capture_output=True,text=True);assert result.returncode==2;doc=json.loads(result.stdout);assert doc["status"]=="FAILED_NO_RETRY" and doc["worker_launches"]==1
def test_duplicate_lease_reservation_blocks_second_supervisor(tmp_path):
 root=approved_copy(tmp_path);(root/"lease.reserved.json").write_text("{}")
 result=subprocess.run(command(root,tmp_path/"out","ok"),cwd=ROOT,capture_output=True,text=True);assert result.returncode!=0 and not (tmp_path/"out").exists()
