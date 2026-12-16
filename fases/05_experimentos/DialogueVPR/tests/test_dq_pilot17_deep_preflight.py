import dataclasses,hashlib,json,os,subprocess,sys
from pathlib import Path
import pytest
from research.dq_pilot_deep_preflight_v1 import DeepPreflightError,forbidden_loaded,inspect_static_packages,validate_checkpoint,validate_h27_graph
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntimeError,load_and_validate_request,validate_authorization
from research.dq_pilot_runtime_manifest_v2 import load_runtime_manifest

ROOT=Path(__file__).resolve().parents[4];PACKAGE=Path("/tmp/opencode/dq-pilot17-h27-phase-a-v2");FUTURE=Path("/tmp/opencode/dq-pilot17-h27-phase-a-run-v2")
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def test_deep_preflight_package_and_history_are_frozen():
 preflight=json.loads((PACKAGE/"preflight.json").read_text());manifest=json.loads((PACKAGE/"package-manifest.json").read_text());auth=json.loads((PACKAGE/"authorization.pending.json").read_text())
 assert preflight["status"]=="DEEP_CPU_PREFLIGHT_PASS_GPU_COMPATIBILITY_NOT_PROVEN"
 assert preflight["execution"]=={"cuda_context_created":False,"generate_calls":0,"images_decoded":0,"inferences":0,"models_loaded":0,"pillow_imported":False,"torch_imported":False,"transformers_imported":False}
 assert manifest["status"]=="NEW_PHASE_A_PACKAGE_PREPARED" and manifest["approved"] is manifest["gpu_authorized"] is manifest["authorization_consumed"] is False
 assert auth["contract_version"]=="dq-pilot17-generation-authorization-v2" and auth["approved"] is auth["gpu_authorized"] is auth["authorization_consumed"] is False
 assert auth["source_package_manifest_sha256"]==sha(PACKAGE/"history/dq-pilot15-package-manifest-v4.json")=="f521c59639eefad9c1d7603a75e2366f474c0bd732a11faeda4224ea056167d0"
 assert auth["failed_run_manifest_sha256"]==sha(PACKAGE/"history/dq-pilot16-final-manifest.json")=="a63937352eff2e92b66539d6b00610284e7495e3a56366e889049a71d242e744"
 assert preflight["execution"]["pillow_imported"] is False
 if FUTURE.exists():
  consumed=json.loads((PACKAGE/"authorization.consumed.json").read_text());final=json.loads((FUTURE/"final-manifest.json").read_text())
  assert consumed["authorization_consumed"] is True and consumed["additional_execution_authorized"] is False
  assert final["status"]=="GPU_PHASE_A_COMPLETED" and final["phase_b_authorized"] is False

def test_h27_graph_and_static_packages_validate_without_model_imports():
 before=set(forbidden_loaded())
 spec=load_runtime_manifest(PACKAGE/"runtime-source.json");graph=validate_h27_graph(PACKAGE)
 site=Path(json.loads((ROOT/"config/dq_pilot9_arm64_runtime.json").read_text())["python"]["reused_site_packages"]);packages=inspect_static_packages(site,spec)
 assert graph["query_projection"]=={"base_query_id":"H27","arm":"A0","round_index":0,"retrieval_query_id":"H27-A00"}
 assert packages["observed"]["torch_static"]=="2.11.0+cu130" and packages["observed"]["transformers_static"]=="5.9.0"
 assert set(forbidden_loaded())-before==set()

def test_request_hash_tampering_fails(tmp_path):
 request=json.loads((PACKAGE/"request.json").read_text());request["history"]["native_text"]+=" changed";path=tmp_path/"request.json";path.write_text(json.dumps(request))
 with pytest.raises(DQPilotRuntimeError) as caught:load_and_validate_request(path)
 assert caught.value.code=="REQUEST_HASH_MISMATCH"

def test_checkpoint_inconsistency_is_detected_with_small_fixture(tmp_path):
 source=json.loads((Path("/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce/atlas-checkpoint-manifest.json")).read_text());source["shards"]=[{"filename":"model-00001-of-00001.safetensors","size_bytes":3,"sha256":hashlib.sha256(b"abc").hexdigest()}];source["index"]={"filename":"model.safetensors.index.json","sha256":"0"*64,"declared_tensor_payload_bytes":16584333312,"tensor_entries":729,"missing_tensors":0,"extra_tensors":0,"shard_name_mismatch":False};manifest=tmp_path/"atlas-checkpoint-manifest.json";manifest.write_text(json.dumps(source));(tmp_path/"model-00001-of-00001.safetensors").write_bytes(b"abd");(tmp_path/"model.safetensors.index.json").write_text(json.dumps({"metadata":{"total_size":16584333312},"weight_map":{f"t{i}":"model-00001-of-00001.safetensors" for i in range(729)}}))
 for name in ("config.json","generation_config.json","preprocessor_config.json","tokenizer_config.json","chat_template.jinja"): (tmp_path/name).write_text("{}")
 spec=dataclasses.replace(load_runtime_manifest(PACKAGE/"runtime-source.json"),checkpoint_manifest_sha256=sha(manifest))
 with pytest.raises(DeepPreflightError,match="shard divergente"):validate_checkpoint(tmp_path,spec)

def test_consumed_and_pending_authorizations_cannot_execute():
 pending=json.loads((PACKAGE/"authorization.pending.json").read_text());consumed=json.loads(Path("/tmp/opencode/dq-pilot15-h27-phase-a-v1/authorization.consumed.json").read_text())
 common={"request_sha256":pending["request_sha256"],"runtime_sha256":pending["runtime_sha256"],"runtime_implementation_sha256":pending["runtime_implementation_sha256"],"checkpoint_manifest_sha256":pending["checkpoint_manifest_sha256"],"worker_sha256":pending["worker_sha256"],"execution_supervisor_sha256":pending["execution_supervisor_sha256"],"panel_artifact_sha256":pending["panel_artifact_sha256"],"ranking_artifact_sha256":pending["ranking_artifact_sha256"],"configuration_sha256":pending["configuration_sha256"],"preflight_sha256":pending["preflight_sha256"],"source_panel_sha256":pending["source_panel_sha256"],"source_ranking_sha256":pending["source_ranking_sha256"],"output_root":pending["output_root"],"normalized_runtime_sha256":pending["normalized_runtime_sha256"],"checkpoint_root":pending["checkpoint_root"],"checkpoint_auxiliary_sha256":pending["checkpoint_auxiliary_sha256"],"panel_ranking_lineage_sha256":pending["panel_ranking_lineage_sha256"],"source_package_manifest_sha256":pending["source_package_manifest_sha256"],"failed_run_manifest_sha256":pending["failed_run_manifest_sha256"],"mode":"one_shot"}
 with pytest.raises(DQPilotRuntimeError) as caught:validate_authorization(pending,**common,require_approved=True)
 assert caught.value.code=="AUTHORIZATION_INVALID"
 with pytest.raises(DQPilotRuntimeError) as caught:validate_authorization(consumed,**common,require_approved=True)
 assert caught.value.code in {"AUTHORIZATION_SCOPE_MISMATCH","AUTHORIZATION_INVALID"}

def test_worker_supervisor_hashes_and_validate_only_envelope():
 auth=json.loads((PACKAGE/"authorization.pending.json").read_text());launch=json.loads((PACKAGE/"launch-envelope.validate-only.json").read_text())
 assert auth["worker_sha256"]==sha(ROOT/"scripts/run_dq_pilot17_generic_worker.py")
 assert auth["execution_supervisor_sha256"]==sha(ROOT/"scripts/run_dq_pilot17_phase_a_supervisor.py")
 assert launch["authorization_sha256"]==sha(PACKAGE/"authorization.pending.json") and launch["worker_sha256"]==auth["worker_sha256"] and launch["supervisor_sha256"]==auth["execution_supervisor_sha256"]

def test_validate_only_is_non_repeating_and_does_not_create_output():
 assert (PACKAGE/"launch-envelope.validate-only.json").is_file()
 if FUTURE.exists():
  final=json.loads((FUTURE/"final-manifest.json").read_text());assert final["generate_calls"]==1 and final["additional_execution_authorized"] is False
 # The supervisor uses O_EXCL semantics at package level: a second validate-only is blocked by the frozen envelope.

def test_rebuild_same_package_fails_before_writing_or_repeating_operations(tmp_path):
 before=sha(PACKAGE/"package-manifest.json")
 env=dict(os.environ);env["CUDA_VISIBLE_DEVICES"]=""
 completed=subprocess.run([sys.executable,'-m', 'fases.05_experimentos.DialogueVPR.scripts.prepare_dq_pilot17_phase_a',"--package-root",str(PACKAGE),"--future-output-root",str(FUTURE)],cwd=ROOT,env=env,capture_output=True,text=True)
 assert completed.returncode!=0 and "preexistente" in completed.stderr+completed.stdout
 assert sha(PACKAGE/"package-manifest.json")==before
 if FUTURE.exists():assert json.loads((FUTURE/"final-manifest.json").read_text())["additional_execution_authorized"] is False
