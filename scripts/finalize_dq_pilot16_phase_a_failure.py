#!/usr/bin/env python3
"""Consume la autorización DQ-PILOT.16 y congela el fallo one-shot, sin retry."""
from __future__ import annotations
import hashlib,json,os,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
PACKAGE=Path("/tmp/opencode/dq-pilot15-h27-phase-a-v1");RUN=Path("/tmp/opencode/dq-pilot15-h27-phase-a-run-v1")
EXPECTED={"authorization":"aa9cb2d7cf1c97cdd9c9cc567d44f2882a2b4f33e9b125b9c0005af4e9a84e15","preflight":"43342f7858807daf1fb4797a82dddeca21b6a9f03e4d1fdd59ccd8eed1d43838","failure":"3b3e0a7354166a7c141ae2c1781710076f5acdd91bad85f9fb45c8db88a78df1","release":"31308f5d6cec05a7920a985a26ae13eb10120ea5905c0e30f33eb49e33c37eff"}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,doc):
 payload=canonical(doc)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path);os.chmod(path,0o600)
 finally:tmp.unlink(missing_ok=True)
def processes():
 result=subprocess.run(["nvidia-smi","--query-compute-apps=pid,process_name","--format=csv,noheader,nounits"],capture_output=True,text=True,check=False)
 return [line.strip() for line in result.stdout.splitlines() if line.strip()] if result.returncode==0 else ["NOT_VERIFIED"]
def main():
 approved=PACKAGE/"authorization.approved.json";preflight=PACKAGE/"preflight-dq-pilot16.json";failure=RUN/"failure.json";release=RUN/"release.json";consumed=PACKAGE/"authorization.consumed.json";manifest=RUN/"final-manifest.json"
 if consumed.exists() or manifest.exists():raise SystemExit("finalización preexistente")
 observed={"authorization":sha(approved),"preflight":sha(preflight),"failure":sha(failure),"release":sha(release)}
 if observed!=EXPECTED:raise SystemExit("artefactos divergentes")
 auth=json.loads(approved.read_text());failed=json.loads(failure.read_text());released=json.loads(release.read_text());post=processes()
 if not auth["approved"] or not auth["gpu_authorized"] or auth["authorization_consumed"] or failed!={"schema_version":"1.0","contract_version":"dq-pilot14-runtime-failure-v1","status":"failed","code":"BACKEND_LOAD_FAILED","stage":"load","error_type":"DQPilotRuntimeError","message":"KeyError","request_sha256":auth["request_sha256"],"model_loads":0,"generate_calls":0,"retry_permitted":False} or released["status"]!="IN_PROCESS_RELEASE_COMPLETE" or post:raise SystemExit("resultado no coincide con fallo seguro esperado")
 consumed_doc={**auth,"status":"CONSUMED_FAILED","authorization_consumed":True,"consumed_at_utc":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"authorization_sha256_before_execution":EXPECTED["authorization"],"result":"FAIL_BEFORE_MODEL_LOAD","worker_launches":1,"model_load_attempts":1,"model_loads_completed":0,"generate_calls":0,"inferences":0,"automatic_retries":0,"fallbacks":0,"failure_sha256":EXPECTED["failure"],"release_sha256":EXPECTED["release"],"additional_execution_authorized":False,"phase_b_authorized":False,"reusable":False}
 write(consumed,consumed_doc)
 manifest_doc={"schema_version":"1.0","contract_version":"dq-pilot16-phase-a-final-v1","status":"GPU_PHASE_A_FAILED_BEFORE_MODEL_LOAD","authorization_sha256":EXPECTED["authorization"],"authorization_consumed_sha256":sha(consumed),"preflight_sha256":EXPECTED["preflight"],"request_sha256":auth["request_sha256"],"panel_sha256":auth["panel_artifact_sha256"],"ranking_sha256":auth["ranking_artifact_sha256"],"runtime_sha256":auth["runtime_sha256"],"runtime_implementation_sha256":auth["runtime_implementation_sha256"],"worker_sha256":auth["worker_sha256"],"supervisor_sha256":auth["execution_supervisor_sha256"],"failure_sha256":EXPECTED["failure"],"release_sha256":EXPECTED["release"],"worker_launches":1,"model_load_attempts":1,"model_loads_completed":0,"generate_calls":0,"inferences":0,"question_generated":False,"raw_output_created":False,"private_reasoning_created":False,"cuda_release":{"allocated_bytes":released["cuda_allocated_after_release_bytes"],"reserved_bytes":released["cuda_reserved_after_release_bytes"],"post_exit_compute_processes":post},"root_cause":{"type":"configuration_contract_mismatch","detail":"TransformersGB10Backend.load expected runtime_manifest.versions but authorized dq-pilot14 config exposes runtime_manifest.software","retry_permitted":False},"comparison_dq_pilot11":{"input_not_processed":True,"generation_not_reached":True,"new_question":None,"output_comparison_available":False},"h33_used":False,"h38_h61_opened":False,"ct2l_e1_used":False,"phase_b_authorized":False}
 write(manifest,manifest_doc)
 print(json.dumps({"status":manifest_doc["status"],"authorization_consumed_sha256":sha(consumed),"final_manifest_sha256":sha(manifest),"model_loads_completed":0,"generate_calls":0,"post_exit_compute_processes":post},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
