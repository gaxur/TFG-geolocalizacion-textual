import copy,json,sys
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from research.dq_pilot_gb10_runtime_v1 import DQPilotRuntimeError,TransformersGB10Backend
from research.dq_pilot_runtime_manifest_v2 import RuntimeManifestContractError,load_runtime_manifest,normalize_runtime_manifest,normalize_runtime_versions

ROOT=Path(__file__).resolve().parents[4]
V14=json.loads((ROOT/"config/dq_pilot14_gb10_runtime.json").read_text())
V9=json.loads((ROOT/"config/dq_pilot9_arm64_runtime.json").read_text())

def test_dq_pilot16_failure_is_reproduced_exactly_without_torch():
 assert "torch" not in sys.modules
 with pytest.raises(KeyError) as caught:_=V14["versions"]
 assert caught.value.args==("versions",) and "torch" not in sys.modules

def test_v14_software_normalizes_and_validates_schema():
 spec=load_runtime_manifest(ROOT/"config/dq_pilot14_gb10_runtime.json");document=spec.document();schema=json.loads((ROOT/"schemas/dq_pilot_runtime_manifest_v2.schema.json").read_text())
 assert spec.versions.torch=="2.11.0+cu130" and spec.versions.transformers=="5.9.0" and spec.source_contract_version=="dq-pilot14-gb10-runtime-v1"
 assert list(Draft202012Validator(schema).iter_errors(document))==[]

def test_backend_rejects_raw_mapping_before_dependency_import():
 before=set(sys.modules)
 with pytest.raises(DQPilotRuntimeError) as caught:TransformersGB10Backend(model_root=Path("/tmp/model"),runtime_manifest=V14)
 assert caught.value.code=="RUNTIME_MANIFEST_INVALID" and set(sys.modules)-before==set()

def test_historical_v9_versions_supported_but_full_launch_rejected():
 versions=normalize_runtime_versions(V9);assert versions.torch=="2.11.0+cu130" and versions.transformers=="5.9.0"
 with pytest.raises(RuntimeManifestContractError,match="solo dq-pilot14"):normalize_runtime_manifest(V9)

@pytest.mark.parametrize("mutation",[
 lambda d:d.pop("schema_version"),
 lambda d:d["software"].pop("torch"),
 lambda d:d["software"].__setitem__("torch",7),
 lambda d:d.__setitem__("versions",dict(V9["versions"])),
 lambda d:d.__setitem__("contract_version","unknown"),
 lambda d:d["generation"].pop("use_cache"),
 lambda d:d["generation"].__setitem__("num_beams",True),
 lambda d:d["model"].__setitem__("parameter_count","8292166656"),
])
def test_invalid_or_ambiguous_manifests_fail_closed(mutation):
 value=copy.deepcopy(V14);mutation(value)
 with pytest.raises(RuntimeManifestContractError):normalize_runtime_manifest(value)

def test_v9_ambiguous_software_and_v14_ambiguous_versions_rejected():
 old=copy.deepcopy(V9);old["software"]={}
 with pytest.raises(RuntimeManifestContractError,match="ambiguo"):normalize_runtime_versions(old)
 new=copy.deepcopy(V14);new["versions"]={}
 with pytest.raises(RuntimeManifestContractError,match="ambiguo"):normalize_runtime_versions(new)
