import hashlib,json,stat
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];PACKAGE=Path("/tmp/opencode/dq-pilot15-h27-phase-a-v1");RUN=Path("/tmp/opencode/dq-pilot15-h27-phase-a-run-v1")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_authorization_was_consumed_once_after_single_failed_launch():
 approved=json.loads((PACKAGE/"authorization.approved.json").read_text());consumed=json.loads((PACKAGE/"authorization.consumed.json").read_text())
 assert consumed["authorization_sha256_before_execution"]==sha(PACKAGE/"authorization.approved.json")=="aa9cb2d7cf1c97cdd9c9cc567d44f2882a2b4f33e9b125b9c0005af4e9a84e15"
 assert approved["authorization_consumed"] is False and consumed["authorization_consumed"] is True
 assert consumed["result"]=="FAIL_BEFORE_MODEL_LOAD" and consumed["worker_launches"]==1
 assert consumed["model_load_attempts"]==1 and consumed["model_loads_completed"]==consumed["generate_calls"]==consumed["inferences"]==0
 assert consumed["automatic_retries"]==consumed["fallbacks"]==0 and consumed["additional_execution_authorized"] is consumed["phase_b_authorized"] is False
def test_failure_is_config_contract_mismatch_before_model_or_processor():
 failure=json.loads((RUN/"failure.json").read_text());manifest=json.loads((RUN/"final-manifest.json").read_text())
 assert failure["code"]=="BACKEND_LOAD_FAILED" and failure["stage"]=="load" and failure["message"]=="KeyError"
 assert failure["model_loads"]==failure["generate_calls"]==0 and failure["retry_permitted"] is False
 assert manifest["status"]=="GPU_PHASE_A_FAILED_BEFORE_MODEL_LOAD"
 assert manifest["root_cause"]["type"]=="configuration_contract_mismatch" and manifest["root_cause"]["retry_permitted"] is False
 assert manifest["comparison_dq_pilot11"]=={"generation_not_reached":True,"input_not_processed":True,"new_question":None,"output_comparison_available":False}
def test_release_and_privacy_are_clean():
 release=json.loads((RUN/"release.json").read_text());manifest=json.loads((RUN/"final-manifest.json").read_text())
 assert release["status"]=="IN_PROCESS_RELEASE_COMPLETE" and release["cuda_allocated_after_release_bytes"]==release["cuda_reserved_after_release_bytes"]==0
 assert manifest["cuda_release"]["post_exit_compute_processes"]==[]
 assert manifest["raw_output_created"] is manifest["private_reasoning_created"] is manifest["question_generated"] is False
 assert not (RUN/"private").exists() and not (RUN/"public-result.json").exists() and not (RUN/"telemetry.json").exists()
 assert stat.S_IMODE((PACKAGE/"authorization.approved.json").stat().st_mode)==0o600 and stat.S_IMODE((PACKAGE/"authorization.consumed.json").stat().st_mode)==0o600
def test_no_restricted_scope_was_used():
 manifest=json.loads((RUN/"final-manifest.json").read_text())
 assert manifest["h33_used"] is manifest["h38_h61_opened"] is manifest["ct2l_e1_used"] is manifest["phase_b_authorized"] is False
