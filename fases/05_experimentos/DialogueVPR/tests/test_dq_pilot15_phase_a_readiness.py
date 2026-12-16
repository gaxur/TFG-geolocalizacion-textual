import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
PACKAGE=Path("/tmp/opencode/dq-pilot15-h27-phase-a-v1")
FUTURE=Path("/tmp/opencode/dq-pilot15-h27-phase-a-run-v1")
SOURCE=Path("/tmp/opencode/dq-pilot2-h27-v1")

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def test_h27_projection_preserves_native_content_and_four_images():
 request=json.loads((PACKAGE/"request.json").read_text());source=json.loads((SOURCE/"request.json").read_text())
 assert request["query_id"]=="H27" and request["round_index"]==0
 assert request["native_messages"]==source["native_messages"]
 assert request["native_prompt_identity"]==source["native_prompt_identity"]
 assert request["projection"]["content_changed_for_quality"] is False
 assert [row["image_ref"] for row in request["images"]]==["I1","I2","I3","I4"]
 assert len({row["sha256"] for row in request["images"]})==4
 for row in request["images"]:assert sha(PACKAGE/row["logical_path"])==row["sha256"]

def test_panel_lineage_matches_frozen_ranking_without_gt():
 request=json.loads((PACKAGE/"request.json").read_text());panel=json.loads((PACKAGE/"source-panel.json").read_text());lineage=json.loads((PACKAGE/"source-private-lineage.json").read_text());ranking=json.loads((PACKAGE/"source-ranking.json").read_text())
 assert sha(PACKAGE/"source-panel.json")==request["source_panel_sha256"]=="db118bd4f3977aa1f67b9aa1eb6a965e06a5bda7234206159375a0d664d4df60"
 assert sha(PACKAGE/"source-ranking.json")==request["source_ranking_sha256"]=="ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f"
 assert panel["ground_truth_used"] is lineage["ground_truth_used"] is ranking["protocol"]["ground_truth_used"] is False
 assert ranking["protocol"]["references_used"] is ranking["protocol"]["h38_h61_used"] is False
 rows={row["candidate_id"]:row for row in ranking["results"]}
 for record,image in zip(lineage["records"],panel["images"]):
  assert rows[record["candidate_id"]]["rank"]==record["ct2l_rank"]
  assert record["image_ref"]==image["image_ref"] and record["image_sha256"]==image["sha256"]

def test_model_prompt_has_no_gt_coordinates_ranks_or_scores():
 request=json.loads((PACKAGE/"request.json").read_text());native=json.dumps(request["native_messages"],ensure_ascii=False).casefold()
 assert request["constraints"]=={"ground_truth_used":False,"coordinates_sent":False,"ranks_sent":False,"scores_sent":False,"answerer_used":False,"cmpl_used":False,"question_templates_used":False,"translation_performed":False}
 for term in ("candidate_id","ct2l_rank","cosine_similarity","latitude","longitude","ground_truth"):assert term not in native

def test_preflight_v1_failure_and_v2_correction_are_preserved():
 first=json.loads((PACKAGE/"preflight.json").read_text());second=json.loads((PACKAGE/"preflight-v2.json").read_text())
 assert first["status"]=="CPU_STATIC_PREFLIGHT_BLOCKED" and first["resource_guard"]["blocking_reasons"]==[]
 assert second["status"]=="CPU_STATIC_PREFLIGHT_PASS_CUDA_COMPATIBILITY_NOT_PROVEN"
 assert second["supersedes_sha256"]==sha(PACKAGE/"preflight.json")
 assert second["packages"]["effective_static_version_files"]["torch"]=="2.11.0+cu130"
 assert second["execution"]=={"cuda_context_created":False,"downloads":0,"generate_calls":0,"gpu_used":False,"inferences":0,"model_loads":0,"models_loaded":False,"network_used":False,"torch_imported":False}
 assert second["checkpoint"]["passed"] is second["host"]["gpu"]["verified_gb10"] is second["resource_guard"]["passed"] is True

def test_final_authorization_is_pending_hash_bound_and_not_reusable():
 auth=json.loads((PACKAGE/"authorization.pending-v4.json").read_text());manifest=json.loads((PACKAGE/"package-manifest-v4.json").read_text())
 assert auth["status"]=="PENDING_OPERATOR_AUTHORIZATION" and auth["approved"] is auth["gpu_authorized"] is False
 assert auth["authorization_consumed"] is False and auth["one_shot"] is True and auth["reusable"] is False
 assert auth["maximum_model_loads"]==auth["maximum_generate_calls"]==auth["queries"]==1 and auth["images"]==4
 assert auth["automatic_retries"]==auth["fallbacks"]==0
 assert auth["request_sha256"]==sha(PACKAGE/"request.json") and auth["preflight_sha256"]==sha(PACKAGE/"preflight-v2.json")
 assert auth["panel_artifact_sha256"]==sha(PACKAGE/"source-panel.json") and auth["ranking_artifact_sha256"]==sha(PACKAGE/"source-ranking.json")
 assert auth["worker_sha256"]=="509bcf2f81ae0b0fe4c48f241b80520c416fb47f45c10b5b17da2a2def7382ab"
 assert auth["runtime_implementation_sha256"]=="c4c83264b997f5dc18399262eaeecf75cb60751cf8dc1a4b95cc0fc299c3dd84"
 assert auth["execution_supervisor_sha256"]=="cc45643606ce2d77185d5afa0459e936fc5c36e51520b78e265d4cfd0935ae4e"
 assert auth["worker_sha256"]!=sha(ROOT/"scripts/run_dq_pilot14_generic_worker.py") or auth["runtime_implementation_sha256"]!=sha(ROOT/"research/dq_pilot_gb10_runtime_v1.py")
 assert manifest["status"]=="DQ_PILOT15_GPU_PHASE_A_REQUEST_READY" and manifest["authorization_approved"] is manifest["gpu_authorized"] is False
 assert manifest["gpu_used"] is False and manifest["inferences"]==0
 if FUTURE.exists():
  consumed=json.loads((PACKAGE/"authorization.consumed.json").read_text())
  assert consumed["authorization_consumed"] is True and consumed["additional_execution_authorized"] is False
 else:
  assert not (PACKAGE/"authorization.consumed.json").exists()

def test_supervisor_validate_only_has_no_gpu_or_output():
 if FUTURE.exists():
  final=json.loads((FUTURE/"final-manifest.json").read_text())
  assert final["generate_calls"]==0 and final["phase_b_authorized"] is False
  return
 command=[sys.executable,str(ROOT/"scripts/run_dq_pilot15_phase_a_supervisor.py"),"--request",str(PACKAGE/"request.json"),"--authorization",str(PACKAGE/"authorization.pending-v4.json"),"--runtime",str(ROOT/"config/dq_pilot14_gb10_runtime.json"),"--configuration",str(ROOT/"config/dq_pilot14_gb10_runtime.json"),"--panel",str(PACKAGE/"source-panel.json"),"--ranking",str(PACKAGE/"source-ranking.json"),"--preflight",str(PACKAGE/"preflight-v2.json"),"--checkpoint-root","/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce","--outcome-schema",str(ROOT/"schemas/dq_pilot_host_outcome_v1.schema.json"),"--output-root",str(FUTURE),"--validate-only"]
 env=dict(os.environ);env["CUDA_VISIBLE_DEVICES"]=""
 completed=subprocess.run(command,cwd=ROOT,env=env,capture_output=True,text=True)
 assert completed.returncode==0,completed.stderr
 result=json.loads(completed.stdout);assert result["status"]=="VALIDATE_ONLY_PASS" and result["post_exit_compute_processes"]==[] and result["worker_launches"]==1
 assert result["gpu_authorized"] is False and not FUTURE.exists()
