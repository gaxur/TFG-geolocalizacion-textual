import hashlib,json,stat
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];PACKAGE=Path("/tmp/opencode/dq-pilot19-resident-phase-b-v2");RUN=Path("/tmp/opencode/dq-pilot19-resident-phase-b-cpu-v4");FAILED=Path("/tmp/opencode/dq-pilot19-resident-phase-b-cpu-v1")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_package_has_two_distinct_technical_requests_and_pending_auths():
 plan=json.loads((PACKAGE/"plan.json").read_text());manifest=json.loads((PACKAGE/"package-manifest.json").read_text())
 assert plan["status"]=="RESIDENT_RUNTIME_PREPARED_GPU_PHASE_B_NOT_AUTHORIZED" and manifest["status"]=="RESIDENT_RUNTIME_PREPARED"
 assert plan["budget"]=={"model_loads":1,"generate_calls_max":2,"concurrent_generations":1,"automatic_retries":0,"fallbacks":0}
 assert manifest["approved"] is manifest["gpu_authorized"] is manifest["authorization_consumed"] is False
 requests=[]
 for slot in (1,2):
  root=PACKAGE/f"request-{slot}";request=json.loads((root/"request.json").read_text());panel=json.loads((root/"panel.json").read_text());ranking=json.loads((root/"ranking.json").read_text());auth=json.loads((root/"authorization.pending.json").read_text());requests.append(request)
  assert request["query_id"]==f"TECH-R{slot}" and request["fixture_policy"]=={"cpu_only":True,"scientific_evidence":False,"synthetic_human_answer":False,"panel_differs_from_other_slot":True}
  assert panel["ground_truth_used"] is panel["synthetic_human_answer_used"] is panel["scientific_evidence"] is False and ranking["ground_truth_used"] is ranking["scientific_evidence"] is False
  assert auth["approved"] is auth["gpu_authorized"] is auth["authorization_consumed"] is False and auth["single_use"] is True and auth["reusable"] is False
  assert auth["request_sha256"]==sha(root/"request.json") and auth["panel_sha256"]==sha(root/"panel.json") and auth["ranking_sha256"]==sha(root/"ranking.json")
 assert requests[0]["request_id"]!=requests[1]["request_id"] and requests[0]["source_panel_sha256"]!=requests[1]["source_panel_sha256"] and requests[0]["source_ranking_sha256"]!=requests[1]["source_ranking_sha256"]
def test_lease_and_policy_are_pending_gpu_zero():
 lease=json.loads((PACKAGE/"lease.pending.json").read_text());policy=json.loads((ROOT/"config/dq_pilot19_resident_policy.json").read_text())
 assert lease=={"contract_version":"dq-pilot19-resident-lease-v1","status":"PENDING_OPERATOR_AUTHORIZATION","approved":False,"gpu_authorized":False,"session_id":"dq-pilot19-resident-cpu-v1","maximum_model_loads":1,"maximum_generate_calls":2,"concurrent_generations":1,"automatic_retries":0,"fallbacks":0,"reusable":False}
 assert policy["status"]=="CPU_PREPARED_GPU_NOT_AUTHORIZED" and policy["authorization"]["resident_lease_approved"] is policy["authorization"]["gpu_authorized"] is False
 assert policy["cuda_residual"]["post_unload_nonzero_action"]=="EXIT_REQUIRED_AND_RUNTIME_FAILED" and policy["cuda_residual"]["single_session_leak_claim_permitted"] is False
def test_cpu_simulation_one_load_two_generations_full_monitor():
 report=json.loads((RUN/"report.json").read_text());summary=report["monitor_summary"]
 assert report["status"]=="TWO_REQUEST_CPU_SIMULATION_PASS" and report["model_loads"]==1 and report["generate_calls"]==2 and report["releases"]==1
 assert report["gpu_used"] is report["real_model_inference"] is report["scientific_evidence"] is report["synthetic_human_answers"] is False
 assert summary["status"]=="MONITOR_PASS" and summary["observed_stages"]==["PRELOAD","MODEL_LOADING","MODEL_READY","PROCESSING","GENERATING","IDLE","PROCESSING","GENERATING","IDLE","RELEASING","POSTFLIGHT"]
 assert summary["torch_imported_by_monitor"] is False and summary["cuda_snapshot_count"]==6
 assert report["session_state"]["status"]=="COMPLETED" and report["session_state"]["model_loads"]==1 and report["session_state"]["generate_calls"]==2 and len(report["session_state"]["completed"])==2
def test_commits_privacy_permissions_and_failed_v1_not_reused():
 for slot in (1,2):
  root=RUN/f"session/request-{slot}";commit=json.loads((root/"commit.json").read_text());projection=json.loads((RUN/"session"/commit["projection_ref"]).read_text())
  assert projection["reasoning_public"] is False and "raw_output" not in projection
  assert stat.S_IMODE((root/"operation/private").stat().st_mode)==0o700 and stat.S_IMODE((root/"operation/private/native-output.json").stat().st_mode)==0o600
 assert FAILED.exists() and not (FAILED/"report.json").exists()
 partial=json.loads((FAILED/"session/session-state.json").read_text());assert partial["status"]=="FAILED" and partial["uncertain"] is True
def test_package_hashes_and_no_phase_b_execution_authorized():
 manifest=json.loads((PACKAGE/"package-manifest.json").read_text());assert manifest["plan_sha256"]==sha(PACKAGE/"plan.json") and manifest["lease_sha256"]==sha(PACKAGE/"lease.pending.json")
 assert manifest["gpu_used"] is False and manifest["inferences"]==0 and not (PACKAGE/"lease.approved.json").exists() and not Path("/tmp/opencode/dq-pilot19-resident-phase-b-run-v2").exists()
