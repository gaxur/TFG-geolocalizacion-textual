import hashlib,json,stat
from pathlib import Path
PACKAGE=Path("/tmp/opencode/dq-pilot20-real-phase-b-v4");RUN=Path("/tmp/opencode/dq-pilot20-real-phase-b-run-v4");HIST=Path("/tmp/opencode/dq-pilot17-h27-phase-a-run-v2")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_single_worker_load_and_two_generate_attempts_consumed():
 final=json.loads((RUN/"final-manifest.json").read_text());lease=json.loads((PACKAGE/"lease.consumed.json").read_text());supervisor=json.loads((RUN/"supervisor.json").read_text())
 assert final["status"]=="GPU_RESIDENT_PHASE_B_FAILED_AFTER_TWO_GENERATIONS"
 assert final["worker_launches"]==final["model_loads_completed"]==1 and final["generate_calls"]==2 and final["concurrent_generations_max"]==1
 assert lease["authorization_consumed"] is True and lease["generate_calls"]==2 and lease["additional_session_authorized"] is lease["phase_c_authorized"] is False
 assert supervisor["worker_launches"]==1 and supervisor["automatic_retries"]==0 and supervisor["status"]=="FAILED_NO_RETRY"
def test_h27_matches_phase_a_and_h28_is_host_rejected():
 final=json.loads((RUN/"final-manifest.json").read_text());projection=json.loads((PACKAGE/"outputs/request-1/generation-projection.json").read_text());historical=json.loads((HIST/"generation-projection.json").read_text());failure=json.loads((PACKAGE/"outputs/request-2/failure.json").read_text())
 assert projection["question"]==historical["question"] and projection["raw_output_sha256"]==historical["raw_output_sha256"]
 assert final["request_1"]["status"]=="PUBLISHED_ASK" and final["request_1"]["question"]==projection["question"]
 assert failure["generate_calls"]==2 and failure["code"]=="PUBLIC_OUTPUT_INVALID" and failure["message"]=="question:internal_reference"
 assert final["request_2"]=={"failure_code":"PUBLIC_OUTPUT_INVALID","failure_reason":"question:internal_reference","failure_sha256":"4ba7cdf289b5bbe931235242aef0471a606fec8be3f23cbd50bd843a89518b3f","generate_completed":True,"private_reasoning_preserved":False,"public_question":None,"query_id":"H28","raw_output_preserved":False,"status":"HOST_REJECTED"}
def test_monitor_proves_residency_and_no_concurrency():
 events=[json.loads(line) for line in (RUN/"monitor/stage-events.jsonl").read_text().splitlines()];cuda=[json.loads(line) for line in (RUN/"monitor/cuda-snapshots.jsonl").read_text().splitlines()];summary=json.loads((RUN/"monitor/summary.json").read_text())
 assert [row["stage"] for row in events]==["PRELOAD","MODEL_LOADING","MODEL_READY","PROCESSING","GENERATING","IDLE","PROCESSING","GENERATING","RELEASING","POSTFLIGHT"]
 assert sum(row["stage"]=="MODEL_LOADING" for row in events)==1 and sum(row["stage"]=="GENERATING" for row in events)==2
 idle=next(row for row in cuda if row["stage"]=="IDLE");second=[row for row in cuda if row["stage"]=="GENERATING"][1]
 assert idle["allocated_bytes"]==second["allocated_bytes"]==16593924608 and idle["reserved_bytes"]==second["reserved_bytes"]==18211667968
 releasing=next(row for row in cuda if row["stage"]=="RELEASING")
 assert second["max_allocated_bytes"]==idle["max_allocated_bytes"]
 assert releasing["max_allocated_bytes"]-idle["max_allocated_bytes"]==751104
 assert summary["status"]=="MONITOR_PASS" and summary["failure_reason"] is None and summary["sample_count"]==204 and summary["torch_imported_by_monitor"] is False
def test_privacy_release_postflight_and_permissions():
 final=json.loads((RUN/"final-manifest.json").read_text());release=json.loads((PACKAGE/"outputs/request-2/release.json").read_text());post=json.loads((RUN/"postflight.json").read_text())
 assert stat.S_IMODE((PACKAGE/"outputs/request-1/private").stat().st_mode)==0o700 and stat.S_IMODE((PACKAGE/"outputs/request-1/private/native-output.json").stat().st_mode)==0o600
 assert not (PACKAGE/"outputs/request-2/private/native-output.json").exists()
 assert release["status"]=="IN_PROCESS_RESIDUAL_ALLOCATIONS" and release["exit_required"] is True and release["cuda_allocated_after_release_bytes"]==9568256 and release["cuda_reserved_after_release_bytes"]==39845888
 assert final["release"]["post_exit_compute_processes"]==[] and post["status"]=="POST_EXIT_HOST_STABLE" and post["blocking_reasons"]==[]
 assert post["phase_c_authorized"] is False and post["retry_permitted"] is False
def test_lease_and_both_auths_consumed_no_reuse():
 lease=json.loads((PACKAGE/"lease.consumed.json").read_text());assert lease["reusable"] is False and lease["automatic_retries"]==lease["fallbacks"]==0
 for slot in (1,2):
  auth=json.loads((PACKAGE/f"request-{slot}/authorization.consumed.json").read_text());assert auth["authorization_consumed"] is True and auth["additional_execution_authorized"] is False and auth["reusable"] is False and auth["generate_calls"]==1
 assert not (PACKAGE/"phase-c.authorization.json").exists() and not (RUN/"third-generation.json").exists()
