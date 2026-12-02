import hashlib,json,stat
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];PACKAGE=Path("/tmp/opencode/dq-pilot20-real-phase-b-v4");FUTURE=Path("/tmp/opencode/dq-pilot20-real-phase-b-run-v4")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_two_real_mapillary_panels_and_lineage():
 plan=json.loads((PACKAGE/"plan.json").read_text());assert plan["status"]=="REAL_MAPILLARY_PANELS_READY_PHASE_B_AUTHORIZATION_PENDING" and [x["query_id"] for x in plan["requests"]]==["H27","H28"]
 assert plan["requests"][0]["panel_status"]=="D112_ACCEPTED_4_OF_4" and plan["requests"][1]["panel_status"]=="V7_FROZEN_PROXY_4_OF_4_NOT_D112_ACCEPTED_4_OF_4"
 for slot in (1,2):
  root=PACKAGE/f"request-{slot}";request=json.loads((root/"request.json").read_text());panel=json.loads((root/"panel.json").read_text());ranking=json.loads((root/"ranking.json").read_text())
  assert len(request["images"])==4 and len({x["sha256"] for x in request["images"]})==4
  for row in request["images"]:assert sha(root/row["logical_path"])==row["sha256"] and stat.S_IMODE((root/row["logical_path"]).stat().st_mode) in {0o600,0o644}
  native=json.dumps(request["native_messages"],ensure_ascii=False).casefold();assert all(term not in native for term in ("candidate_id","ct2l_rank","cosine_similarity","latitude","longitude","ground_truth"))
  assert request["constraints"]["ground_truth_used"] is False and request["constraints"]["answerer_used"] is False
  if slot==2:
   assert panel["ground_truth_used"] is panel["reference_images_used"] is panel["synthetic_human_answers_used"] is panel["ranking_modified"] is False
   assert ranking["candidate_count"]==253 and ranking["protocol"]["ground_truth_used"] is ranking["protocol"]["references_used"] is ranking["protocol"]["h38_h61_used"] is False
def test_processor_contracts_are_frozen_without_model():
 r1=json.loads((PACKAGE/"request-1/request.json").read_text());r2=json.loads((PACKAGE/"request-2/request.json").read_text());pre=json.loads((PACKAGE/"request-2/processor-preflight.json").read_text())
 assert r1["processor_expectation"]["input_tokens"]==3967 and r2["processor_expectation"]["input_tokens"]==3972
 assert r1["processor_expectation"]["image_grid_thw"]==r2["processor_expectation"]["image_grid_thw"]==[[1,54,74],[1,54,74],[1,54,74],[1,36,74]]
 assert pre["status"]=="PROCESSOR_CPU_PASS_MODEL_NOT_LOADED" and pre["cuda_visible"] is pre["model_loaded"] is False and pre["generate_calls"]==0
def test_lease_and_authorizations_remain_pending():
 lease=json.loads((PACKAGE/"lease.pending.json").read_text());assert lease["approved"] is lease["gpu_authorized"] is lease["authorization_consumed"] is False and lease["maximum_model_loads"]==1 and lease["maximum_generate_calls"]==2
 for slot in (1,2):
  root=PACKAGE/f"request-{slot}";auth=json.loads((root/"authorization.pending.json").read_text());assert auth["approved"] is auth["gpu_authorized"] is auth["authorization_consumed"] is False and auth["single_use"] is True and auth["reusable"] is False and auth["lease_sha256"]==sha(PACKAGE/"lease.pending.json")
  projected={**auth,"lease_sha256":None};assert hashlib.sha256(json.dumps(projected,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()+b"\n").hexdigest()==lease["request_authorization_sha256"][slot-1]
 if (PACKAGE/"lease.approved.json").exists():
  consumed=json.loads((PACKAGE/"lease.consumed.json").read_text());final=json.loads((FUTURE/"final-manifest.json").read_text())
  assert consumed["authorization_consumed"] is True and consumed["additional_session_authorized"] is False
  assert final["phase_c_authorized"] is False and final["additional_execution_authorized"] is False
 else:
  assert not FUTURE.exists()
def test_final_manifest_hash_chain_and_reused_development_labels():
 manifest=json.loads((PACKAGE/"package-manifest-v2.json").read_text());plan=json.loads((PACKAGE/"plan.json").read_text());assert manifest["status"]=="REAL_MAPILLARY_PANELS_READY" and manifest["approved"] is manifest["gpu_authorized"] is manifest["authorization_consumed"] is False
 assert manifest["plan_sha256"]==sha(PACKAGE/"plan.json") and manifest["lease_pending_sha256"]==sha(PACKAGE/"lease.pending.json")
 assert plan["requests"][0]["previous_use"]=="DQ-PILOT.11/18" and plan["requests"][1]["previous_use"]=="V7/V8/V9a" and plan["h33_used"] is plan["h38_h61_opened"] is False
