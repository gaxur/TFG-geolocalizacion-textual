import hashlib,json,stat
from pathlib import Path
PACKAGE=Path("/tmp/opencode/dq-pilot17-h27-phase-a-v2");RUN=Path("/tmp/opencode/dq-pilot17-h27-phase-a-run-v2");HIST=Path("/tmp/opencode/dq-pilot11-h27-generation-v1")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_exactly_one_load_generation_and_consumed_authorization():
 telemetry=json.loads((RUN/"telemetry.json").read_text());consumed=json.loads((PACKAGE/"authorization.consumed.json").read_text());manifest=json.loads((RUN/"final-manifest.json").read_text())
 assert telemetry["model_loads_total"]==telemetry["generate_calls_total"]==1
 assert consumed["authorization_consumed"] is True and consumed["worker_launches"]==consumed["model_loads_completed"]==consumed["generate_calls"]==1
 assert consumed["automatic_retries"]==consumed["fallbacks"]==0 and consumed["additional_execution_authorized"] is consumed["phase_b_authorized"] is False
 assert manifest["status"]=="GPU_PHASE_A_COMPLETED" and manifest["model_loads_completed"]==manifest["generate_calls"]==1
def test_output_matches_dq_pilot11_exactly():
 projection=json.loads((RUN/"generation-projection.json").read_text());telemetry=json.loads((RUN/"telemetry.json").read_text());historical=json.loads((HIST/"telemetry.json").read_text());raw=json.loads((HIST/"raw-output.json").read_text())
 assert projection["question"]=="What specific feature can be seen on the building to the left of the witness?"
 assert projection["raw_output_sha256"]==raw["raw_output_sha256"]=="1005a22bc2478a56e9a99b6cc592d3dea4a2dbdfb75500785ef7291845b36bed"
 assert telemetry["generation"]["input_tokens"]==historical["input"]["input_tokens"]==3967
 assert telemetry["generation"]["image_grid_thw"]==historical["input"]["image_grid_thw"]
 assert telemetry["generation"]["generated_tokens"]==historical["generation"]["generated_tokens"]==465
def test_privacy_permissions_and_hashes():
 projection=json.loads((RUN/"generation-projection.json").read_text());private=RUN/"private/native-output.json"
 assert projection["reasoning_public"] is False and "raw_output" not in projection
 assert stat.S_IMODE((RUN/"private").stat().st_mode)==0o700 and stat.S_IMODE(private.stat().st_mode)==0o600
 assert projection["private_output_sha256"]==sha(private) and projection["telemetry_sha256"]==sha(RUN/"telemetry.json") and projection["release_sha256"]==sha(RUN/"release.json")
def test_release_and_postflight():
 release=json.loads((RUN/"release.json").read_text());manifest=json.loads((RUN/"final-manifest.json").read_text());post=json.loads((RUN/"postflight.json").read_text())
 assert release["status"]=="IN_PROCESS_RESIDUAL_ALLOCATIONS" and release["cuda_allocated_after_release_bytes"]==9568256 and release["cuda_reserved_after_release_bytes"]==39845888
 assert manifest["release"]["post_exit_compute_processes"]==[] and post["status"]=="POST_EXIT_HOST_STABLE" and post["blocking_reasons"]==[]
 assert post["phase_b_authorized"] is False and post["retry_permitted"] is False
def test_restricted_scope_not_used():
 manifest=json.loads((RUN/"final-manifest.json").read_text())
 assert manifest["h33_used"] is manifest["h38_h61_opened"] is manifest["ct2l_e1_used"] is manifest["phase_b_authorized"] is manifest["additional_execution_authorized"] is False
