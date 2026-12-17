import hashlib
import json
import threading
import os
import subprocess
import sys
from pathlib import Path

import pytest

from research.dq_pilot_gb10_runtime_v1 import (
    AUTHORIZATION_CONTRACT,
    GENERATION,
    DQPilotRuntime,
    DQPilotRuntimeError,
    RuntimePolicy,
    evaluate_resource_guard,
)
from research.dq_pilot_iterative_controller_v1 import canonical
from research.dq_pilot_zero_shot_v1 import build_native_messages

ROOT = Path(__file__).resolve().parents[4]
SCHEMA = json.loads((ROOT / "schemas/dq_pilot_host_outcome_v1.schema.json").read_text())
IDENTITIES = {"runtime_sha256": "1" * 64, "runtime_implementation_sha256":"8"*64,"checkpoint_manifest_sha256": "2" * 64, "worker_sha256": "3" * 64,"execution_supervisor_sha256":"9"*64, "panel_artifact_sha256": "4" * 64, "ranking_artifact_sha256": "5" * 64, "configuration_sha256": "6" * 64, "preflight_sha256": "7" * 64}


def write_request(root: Path, *, round_index=0, forbidden=False):
    media = root / "media"; media.mkdir(parents=True)
    images = []
    for index in range(1, 5):
        path = media / f"I{index}.jpg"; path.write_bytes(f"image-{index}".encode())
        images.append({"candidate_ref": f"C{index}", "image_ref": f"I{index}", "logical_path": f"media/I{index}.jpg", "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "size_bytes": path.stat().st_size})
    native = build_native_messages(image_refs=["I1", "I2", "I3", "I4"], dialogue_history="Witness: Original.", seed=42)
    request = {"schema_version": "1.0", "contract_version": "dq-pilot13-native-round-request-v1", "session_id": "session", "query_id": "H33", "round_index": round_index, "source_ranking_sha256": "a" * 64, "source_panel_sha256": "b" * 64, "history": {"native_text": "Witness: Original.", "sha256": hashlib.sha256(b"Witness: Original.").hexdigest(), "turn_count": 0, "prior_questions": []}, "images": images, "native_messages": native["messages"], "native_prompt_identity": {key: native[key] for key in ("instruction_index", "instruction_sha256", "system_prompt_sha256", "seed")}, "generation": {key: GENERATION[key] for key in ("do_sample", "num_beams", "max_new_tokens", "repetition_penalty", "eos_token_ids", "pad_token_id", "use_cache", "automatic_retries", "fallbacks")}, "constraints": {"ground_truth_used": False, "coordinates_sent": False, "ranks_sent": False, "scores_sent": False, "answerer_used": False, "cmpl_used": False, "question_templates_used": False, "translation_performed": False}}
    if forbidden: request["ground_truth"] = "forbidden"
    request["request_id"] = "dq-pilot13-round-request-sha256-" + hashlib.sha256(canonical(request)).hexdigest()
    path = root / "request.json"; path.write_bytes(canonical(request) + b"\n")
    return path


def authorization(request_path: Path, *, mode="resident", output_root=None):
    request=json.loads(request_path.read_text())
    return {"schema_version": "1.0", "contract_version": AUTHORIZATION_CONTRACT, "status": "OPERATOR_AUTHORIZED", "approved": True, "gpu_authorized": True, "request_sha256": hashlib.sha256(request_path.read_bytes()).hexdigest(), **IDENTITIES, "source_panel_sha256":request["source_panel_sha256"],"source_ranking_sha256":request["source_ranking_sha256"],"output_root":str(output_root or request_path.parent/"operation"), "mode": mode, "maximum_model_loads": 1, "maximum_generate_calls": 1, "queries":1,"images": 4, "generation": GENERATION, "network_permitted": False, "downloads_permitted": False, "training_permitted": False, "ground_truth_permitted": False, "retain_private_output": True, "automatic_retries": 0, "fallbacks": 0, "authorization_consumed": False,"one_shot":True,"reusable":False}


class Probe:
    def __init__(self, **overrides): self.overrides = overrides
    def snapshot(self):
        return {"host_available_bytes": 80 * 1024**3, "host_available_spread_bytes": 0, "memory_psi_avg10": 0.0, "swap_used_bytes": 17_000_000_000, "foreign_cuda_processes": [], "ollama_models": [], "blocking_vmstat_deltas": {}, "diagnostic_pgmajfault_delta": 7, "disk_free_bytes": 6 * 1024**3, **self.overrides}


class Backend:
    identity = {"backend": "fake-cpu"}
    def __init__(self, *, block=None, fail_release=False): self.loads=0;self.generates=0;self.releases=0;self.block=block;self.fail_release=fail_release
    def load(self): self.loads += 1; return {"load_ms": 1.0, "cache_hit": False}
    def generate(self, *, request, request_root):
        self.generates += 1
        if self.block: self.block.wait(timeout=2)
        return {"raw_output": "<think>private visual reasoning</think><question>Is the entrance arched?</question>", "image_preparation_ms": 1.0, "generation_ms": 2.0, "generated_tokens": 8, "time_to_first_token_ms": 0.5, "tokens_per_second": 4.0}
    def release(self, *, reason):
        self.releases += 1
        if self.fail_release: raise RuntimeError("release failed")
        return {"status": "IN_PROCESS_RELEASE_COMPLETE", "release_ms": 1.0, "cuda_allocated_after_release_bytes": 0, "cuda_reserved_after_release_bytes": 0}
    def resource_snapshot(self): return {"model_resident":self.loads>self.releases,"cuda_allocated_bytes":0,"cuda_reserved_bytes":0}


class Clock:
    def __init__(self): self.value = 100.0
    def __call__(self): return self.value


def runtime(backend, *, mode="resident", probe=None, clock=None, idle=10.0):
    policy = RuntimePolicy(mode=mode, idle_unload_seconds=idle if mode == "resident" else None)
    return DQPilotRuntime(backend=backend, probe=probe or Probe(), policy=policy, outcome_schema=SCHEMA, clock=clock or Clock())


def test_resident_loads_once_and_reuses_for_three_rounds(tmp_path):
    backend=Backend();run=runtime(backend)
    for index in range(3):
        request=write_request(tmp_path/f"request-{index}",round_index=index)
        operation=tmp_path/f"operation-{index}";result=run.execute(request_path=request,authorization=authorization(request,output_root=operation),operation_root=operation,identities=IDENTITIES)
        assert result["question"]=="Is the entrance arched?" and "raw_output" not in result
    assert (backend.loads,backend.generates,backend.releases)==(1,3,0)
    assert run.generate_count==3 and run.state=="READY"
    run.close();assert backend.releases==1 and run.state=="CLOSED"


def test_one_shot_loads_generates_and_releases(tmp_path):
    backend=Backend();run=runtime(backend,mode="one_shot")
    request=write_request(tmp_path/"request")
    operation=tmp_path/"operation";result=run.execute(request_path=request,authorization=authorization(request,mode="one_shot",output_root=operation),operation_root=operation,identities=IDENTITIES)
    assert (backend.loads,backend.generates,backend.releases)==(1,1,1)
    assert result["release_sha256"] and run.state=="CLOSED"


def test_private_think_is_not_in_public_or_telemetry(tmp_path):
    backend=Backend();run=runtime(backend,mode="one_shot");request=write_request(tmp_path/"request");operation=tmp_path/"operation"
    result=run.execute(request_path=request,authorization=authorization(request,mode="one_shot",output_root=operation),operation_root=operation,identities=IDENTITIES)
    public=json.dumps(result);telemetry=(operation/"telemetry.json").read_text()
    assert "private visual reasoning" not in public+telemetry
    private=operation/"private/native-output.json"
    assert "private visual reasoning" in private.read_text()
    assert private.stat().st_mode & 0o777 == 0o600 and private.parent.stat().st_mode & 0o777 == 0o700


def test_round_three_and_ground_truth_are_rejected_before_load(tmp_path):
    for round_index,forbidden in ((3,False),(0,True)):
        backend=Backend();run=runtime(backend);request=write_request(tmp_path/f"r-{round_index}-{forbidden}",round_index=round_index,forbidden=forbidden)
        with pytest.raises(DQPilotRuntimeError,match="rounds 0-2|campo prohibido"):
            operation=tmp_path/f"o-{round_index}-{forbidden}";run.execute(request_path=request,authorization=authorization(request,output_root=operation),operation_root=operation,identities=IDENTITIES)
        assert backend.loads==backend.generates==0


def test_resource_pressure_blocks_before_load_and_swap_full_alone_does_not(tmp_path):
    request=write_request(tmp_path/"request")
    backend=Backend();run=runtime(backend,probe=Probe(memory_psi_avg10=0.2))
    with pytest.raises(DQPilotRuntimeError) as caught:
        operation=tmp_path/"blocked";run.execute(request_path=request,authorization=authorization(request,output_root=operation),operation_root=operation,identities=IDENTITIES)
    assert caught.value.code=="MEMORY_PRESSURE_BLOCKED" and backend.loads==0
    assert evaluate_resource_guard(Probe().snapshot(),RuntimePolicy(mode="resident"))==[]


def test_runtime_serializes_requests_and_rejects_busy(tmp_path):
    gate=threading.Event();backend=Backend(block=gate);run=runtime(backend)
    first=write_request(tmp_path/"first");second=write_request(tmp_path/"second",round_index=1);errors=[]
    first_operation=tmp_path/"op-first";thread=threading.Thread(target=lambda: run.execute(request_path=first,authorization=authorization(first,output_root=first_operation),operation_root=first_operation,identities=IDENTITIES))
    thread.start()
    for _ in range(100):
        if run.state=="GENERATING":break
        threading.Event().wait(0.005)
    with pytest.raises(DQPilotRuntimeError) as caught:
        second_operation=tmp_path/"op-second";run.execute(request_path=second,authorization=authorization(second,output_root=second_operation),operation_root=second_operation,identities=IDENTITIES)
    assert caught.value.code=="RUNTIME_BUSY"
    gate.set();thread.join(timeout=2);assert not thread.is_alive() and backend.generates==1


def test_idle_and_memory_pressure_unload_resident_model(tmp_path):
    clock=Clock();backend=Backend();run=runtime(backend,clock=clock,idle=10);request=write_request(tmp_path/"request")
    operation=tmp_path/"operation";run.execute(request_path=request,authorization=authorization(request,output_root=operation),operation_root=operation,identities=IDENTITIES)
    clock.value+=11;assert run.reap_if_needed() is True and run.state=="NEW" and backend.releases==1
    request2=write_request(tmp_path/"request2",round_index=1);operation2=tmp_path/"operation2"
    with pytest.raises(DQPilotRuntimeError,match="no permite recarga"):
        run.execute(request_path=request2,authorization=authorization(request2,output_root=operation2),operation_root=operation2,identities=IDENTITIES)
    assert run.state=="FAILED" and backend.loads==backend.releases==1


def test_release_failure_poison_runtime(tmp_path):
    backend=Backend(fail_release=True);run=runtime(backend,mode="one_shot");request=write_request(tmp_path/"request")
    with pytest.raises(DQPilotRuntimeError) as caught:
        operation=tmp_path/"operation";run.execute(request_path=request,authorization=authorization(request,mode="one_shot",output_root=operation),operation_root=operation,identities=IDENTITIES)
    assert caught.value.code=="BACKEND_RELEASE_FAILED" and run.state=="FAILED"


def test_authorization_is_bound_to_exact_request(tmp_path):
    backend=Backend();run=runtime(backend);first=write_request(tmp_path/"first");second=write_request(tmp_path/"second",round_index=1)
    with pytest.raises(DQPilotRuntimeError) as caught:
        operation=tmp_path/"operation";run.execute(request_path=second,authorization=authorization(first,output_root=operation),operation_root=operation,identities=IDENTITIES)
    assert caught.value.code=="AUTHORIZATION_SCOPE_MISMATCH" and backend.loads==0


def test_resident_rejects_repeated_round_without_fourth_generation(tmp_path):
    backend=Backend();run=runtime(backend)
    requests=[]
    for index in range(3):
        request=write_request(tmp_path/f"request-{index}",round_index=index);requests.append(request)
        operation=tmp_path/f"operation-{index}";run.execute(request_path=request,authorization=authorization(request,output_root=operation),operation_root=operation,identities=IDENTITIES)
    repeated=write_request(tmp_path/"repeated",round_index=2)
    with pytest.raises(DQPilotRuntimeError) as caught:
        operation=tmp_path/"operation-repeated";run.execute(request_path=repeated,authorization=authorization(repeated,output_root=operation),operation_root=operation,identities=IDENTITIES)
    assert caught.value.code=="REQUEST_INVALID" and backend.generates==3


def test_generic_worker_validate_only_uses_no_gpu_or_outputs(tmp_path):
    request=write_request(tmp_path/"request")
    runtime_path=ROOT/"config/dq_pilot14_gb10_runtime.json"
    checkpoint=Path("/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce")
    worker=ROOT/"scripts/run_dq_pilot14_generic_worker.py"
    panel=tmp_path/"panel.json";panel.write_text("{}")
    ranking=tmp_path/"ranking.json";ranking.write_text("{}")
    preflight=tmp_path/"preflight.json";preflight.write_text("{}")
    configuration=ROOT/"config/dq_pilot14_gb10_runtime.json"
    output=tmp_path/"output"
    auth=authorization(request,mode="one_shot")
    auth.update({"status":"PENDING_OPERATOR_AUTHORIZATION","approved":False,"gpu_authorized":False,"runtime_sha256":hashlib.sha256(runtime_path.read_bytes()).hexdigest(),"runtime_implementation_sha256":hashlib.sha256((ROOT/"research/dq_pilot_gb10_runtime_v1.py").read_bytes()).hexdigest(),"checkpoint_manifest_sha256":hashlib.sha256((checkpoint/"atlas-checkpoint-manifest.json").read_bytes()).hexdigest(),"worker_sha256":hashlib.sha256(worker.read_bytes()).hexdigest(),"panel_artifact_sha256":hashlib.sha256(panel.read_bytes()).hexdigest(),"ranking_artifact_sha256":hashlib.sha256(ranking.read_bytes()).hexdigest(),"configuration_sha256":hashlib.sha256(configuration.read_bytes()).hexdigest(),"preflight_sha256":hashlib.sha256(preflight.read_bytes()).hexdigest(),"output_root":str(output)})
    auth_path=tmp_path/"authorization.json";auth_path.write_bytes(canonical(auth)+b"\n")
    env=dict(os.environ);env["CUDA_VISIBLE_DEVICES"]=""
    completed=subprocess.run([sys.executable,str(worker),"--request",str(request),"--authorization",str(auth_path),"--runtime",str(runtime_path),"--configuration",str(configuration),"--panel",str(panel),"--ranking",str(ranking),"--preflight",str(preflight),"--checkpoint-root",str(checkpoint),"--outcome-schema",str(ROOT/"schemas/dq_pilot_host_outcome_v1.schema.json"),"--output-root",str(output),"--validate-only"],cwd=ROOT,env=env,capture_output=True,text=True)
    assert completed.returncode==0,completed.stderr
    result=json.loads(completed.stdout)
    assert result["status"]=="DQ_PILOT14_STATIC_VALIDATION_PASS" and result["model_loads"]==result["generate_calls"]==result["inferences"]==0
    assert result["gpu_used"] is False and not output.exists()
