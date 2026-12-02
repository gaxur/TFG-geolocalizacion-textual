import json
from pathlib import Path
import pytest
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntime,DQPilotRuntimeError,RuntimePolicy
import research.dq_pilot_gb10_runtime_v1 as runtime_module
from tests.test_dq_pilot14_gb10_runtime import Backend,Probe,authorization,IDENTITIES,write_request,SCHEMA

class RejectBackend(Backend):
 def generate(self,*,request,request_root):self.generates+=1;return {"raw_output":"<think>private rejected fixture</think><question>Which candidate image has an arch?</question>","generated_tokens":10,"generation_ms":2,"image_preparation_ms":1,"time_to_first_token_ms":.5,"tokens_per_second":5}
class FormatBackend(Backend):
 def generate(self,*,request,request_root):self.generates+=1;return {"raw_output":"invalid native output","generated_tokens":3,"generation_ms":1}
@pytest.mark.parametrize("backend,reason",[(RejectBackend(),"question:internal_reference"),(FormatBackend(),"native_output:format_invalid")])
def test_runtime_rejection_preserves_private_before_host_decision(tmp_path,backend,reason):
 request=write_request(tmp_path/"request");operation=tmp_path/"operation";runtime=DQPilotRuntime(backend=backend,probe=Probe(),policy=RuntimePolicy(mode="resident",maximum_requests_per_session=2,maximum_model_loads_per_session=1),outcome_schema=SCHEMA)
 with pytest.raises(DQPilotRuntimeError) as caught:runtime.execute(request_path=request,authorization=authorization(request,output_root=operation),operation_root=operation,identities=IDENTITIES)
 assert caught.value.code=="PUBLIC_OUTPUT_INVALID" and backend.generates==1
 assert (operation/"private/native-output.json").is_file() and (operation/"private/generation-metadata.json").is_file() and (operation/"private/raw-commit.json").is_file()
 decision=json.loads((operation/"host-decision.json").read_text());terminal=json.loads((operation/"terminal-commit.json").read_text());assert decision["decision"]=="REJECT" and reason in decision["reason_codes"] and decision["publishable"] is False and terminal["status"]=="HOST_REJECTED"
 assert not (operation/"generation-projection.json").exists() and not (operation/"public-result.json").exists()
 assert "private rejected fixture" not in (operation/"failure.json").read_text()
def test_internal_reference_patterns_controlled_examples():
 from research.dq_pilot_zero_shot_v1 import INTERNAL
 positives=["Which candidate image has an arch?","Can you see this photo?","Which camera view shows a tower?","Does Candidate Place 2 have balconies?","Which ranking is correct?","Is this Mapillary picture curved?","Does the building have a camera-shaped sign?"]
 negatives=["Is there an arched entrance?","Can you see a stone facade?","Is there a photographic mural?","Does the building have a lens-shaped sign?","Is the possible street curved?","Is the candidate street curved?"]
 assert all(INTERNAL.search(value) for value in positives)
 assert all(not INTERNAL.search(value) for value in negatives)
def test_persistence_failure_after_generate_releases_and_never_validates(tmp_path,monkeypatch):
 backend=RejectBackend();request=write_request(tmp_path/"request");operation=tmp_path/"operation";runtime=DQPilotRuntime(backend=backend,probe=Probe(),policy=RuntimePolicy(mode="resident",maximum_requests_per_session=2,maximum_model_loads_per_session=1),outcome_schema=SCHEMA);calls=[]
 original=runtime_module.GenerationTransaction.commit_private
 def fail(self,raw,metrics):raise runtime_module.GenerationTransactionError("PERSISTENCE_FAILED","private_raw","injected")
 monkeypatch.setattr(runtime_module.GenerationTransaction,"commit_private",fail)
 with pytest.raises(DQPilotRuntimeError) as caught:runtime.execute(request_path=request,authorization=authorization(request,output_root=operation),operation_root=operation,identities=IDENTITIES)
 assert caught.value.code=="PRIVATE_PERSISTENCE_FAILED" and backend.generates==1 and backend.releases==1 and runtime.state in {"FAILED","NEW"}
 assert not (operation/"host-decision.json").exists() and not (operation/"generation-projection.json").exists()
 assert "private rejected fixture" not in (operation/"release.json").read_text()
