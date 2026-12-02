"""Preflight profundo DQ-Pilot v17 sin imports de modelo, CUDA o imágenes."""
from __future__ import annotations
import ast,hashlib,json,sys
from email.parser import Parser
from pathlib import Path
from typing import Any
from jsonschema import Draft202012Validator
from research.dq_pilot_gb10_runtime_v1 import load_and_validate_request
from research.dq_pilot_runtime_manifest_v2 import RuntimeManifestSpec

FORBIDDEN_MODULES=("torch","transformers","PIL")
AUXILIARY=("config.json","generation_config.json","preprocessor_config.json","tokenizer_config.json","chat_template.jinja","model.safetensors.index.json")
class DeepPreflightError(ValueError):pass
def sha(path:Path)->str:
 h=hashlib.sha256()
 with path.open("rb") as stream:
  for block in iter(lambda:stream.read(1024*1024),b""):h.update(block)
 return h.hexdigest()
def forbidden_loaded()->list[str]:return sorted(name for name in sys.modules if any(name==root or name.startswith(root+".") for root in FORBIDDEN_MODULES))
def _literal(path:Path)->dict[str,Any]:
 output={}
 for node in ast.parse(path.read_text()).body:
  if isinstance(node,(ast.Assign,ast.AnnAssign)):
   target=node.targets[0] if isinstance(node,ast.Assign) else node.target
   if isinstance(target,ast.Name):
    try:output[target.id]=ast.literal_eval(node.value)
    except (ValueError,TypeError):pass
 return output
def _metadata(site:Path,name:str)->tuple[str,str]:
 rows=[]
 for path in site.glob("*.dist-info"):
  if path.is_dir() and not path.is_symlink() and (path/"METADATA").is_file():
   meta=Parser().parsestr((path/"METADATA").read_text())
   if meta.get("Name","").casefold()==name.casefold():rows.append((path,meta))
 if len(rows)!=1:raise DeepPreflightError(f"metadata {name} count={len(rows)}")
 return rows[0][1]["Version"],sha(rows[0][0]/"METADATA")
def inspect_static_packages(site:Path,spec:RuntimeManifestSpec)->dict[str,Any]:
 torch_meta,torch_meta_sha=_metadata(site,"torch");transformers_meta,transformers_meta_sha=_metadata(site,"transformers");torch=_literal(site/"torch/version.py");vision=_literal(site/"torchvision/version.py");transformers=_literal(site/"transformers/__init__.py")
 observed={"torch_metadata":torch_meta,"torch_static":torch.get("__version__"),"torch_cuda":torch.get("cuda"),"torchvision_static":vision.get("__version__"),"transformers_metadata":transformers_meta,"transformers_static":transformers.get("__version__")}
 expected={"torch_metadata":spec.versions.torch.split("+",1)[0],"torch_static":spec.versions.torch,"torch_cuda":spec.versions.cuda_build,"torchvision_static":spec.versions.torchvision,"transformers_metadata":spec.versions.transformers,"transformers_static":spec.versions.transformers}
 if observed!=expected:raise DeepPreflightError(f"paquetes estáticos divergentes: {observed}")
 return {"observed":observed,"metadata_sha256":{"torch":torch_meta_sha,"transformers":transformers_meta_sha},"static_sha256":{"torch/version.py":sha(site/"torch/version.py"),"torchvision/version.py":sha(site/"torchvision/version.py"),"transformers/__init__.py":sha(site/"transformers/__init__.py")}}
def validate_checkpoint(root:Path,spec:RuntimeManifestSpec)->dict[str,Any]:
 manifest_path=root/"atlas-checkpoint-manifest.json";manifest=json.loads(manifest_path.read_text())
 if sha(manifest_path)!=spec.checkpoint_manifest_sha256 or manifest.get("status")!="CHECKPOINT_WEIGHTS_COMPLETE_SHA256_VERIFIED_SAFETENSORS_VALID" or manifest.get("model_id")!=spec.model_id or manifest.get("revision")!=spec.revision or manifest.get("configuration",{}).get("architecture")!=spec.model_architecture or manifest.get("configuration",{}).get("dtype")!=spec.dtype:raise DeepPreflightError("manifest checkpoint incompatible")
 expected_names={row["filename"] for row in manifest["shards"]};observed_names={path.name for path in root.glob("model-*-of-*.safetensors")}
 if expected_names!=observed_names:raise DeepPreflightError("shards ausentes/extra")
 shards=[]
 for row in manifest["shards"]:
  path=root/row["filename"]
  if path.is_symlink() or not path.is_file() or path.stat().st_size!=row["size_bytes"] or sha(path)!=row["sha256"]:raise DeepPreflightError(f"shard divergente: {path.name}")
  shards.append({"filename":path.name,"size_bytes":path.stat().st_size,"sha256":row["sha256"]})
 index=json.loads((root/"model.safetensors.index.json").read_text());weights=index.get("weight_map",{})
 if len(weights)!=729 or set(weights.values())!=expected_names or index.get("metadata",{}).get("total_size")!=16584333312:raise DeepPreflightError("índice Safetensors incompatible")
 return {"manifest_sha256":sha(manifest_path),"shards":shards,"index_sha256":sha(root/"model.safetensors.index.json"),"auxiliary_sha256":{name:sha(root/name) for name in AUXILIARY}}
def validate_h27_graph(package:Path)->dict[str,Any]:
 request,request_sha=load_and_validate_request(package/"request.json");panel=json.loads((package/"source-panel.json").read_text());ranking=json.loads((package/"source-ranking.json").read_text());lineage=json.loads((package/"source-private-lineage.json").read_text())
 expected_processor={"profile":"legacy-h27-v1","preprocessing":"rgb-convert-no-exif-transpose","image_order":["I1","I2","I3","I4"],"input_tokens":3967,"pixel_values_shape":[14652,1176],"image_grid_thw":[[1,54,74],[1,54,74],[1,54,74],[1,36,74]]}
 if request.get("query_id")!="H27" or request.get("round_index")!=0 or request.get("processor_expectation")!=expected_processor:raise DeepPreflightError("request H27/processor incompatible")
 if panel.get("query_id")!="H27" or panel.get("ground_truth_used") is not False or panel.get("ranking_scores_exposed") is not False or ranking.get("query_id")!="H27-A00" or ranking.get("arm")!="A0" or ranking.get("candidate_count")!=253 or ranking.get("ranking_method")!="exhaustive_cosine":raise DeepPreflightError("identidad panel/ranking incompatible")
 if ranking.get("protocol")!={"automatic_retries":0,"ground_truth_used":False,"h38_h61_used":False,"network_used":False,"references_used":False}:raise DeepPreflightError("protocolo ranking incompatible")
 rows=ranking.get("results",[])
 if len(rows)!=253 or [row.get("rank") for row in rows]!=list(range(1,254)) or len({row.get("candidate_id") for row in rows})!=253:raise DeepPreflightError("ranking no exhaustivo")
 by_id={row["candidate_id"]:row for row in rows};records={row["image_ref"]:row for row in lineage.get("records",[])}
 if len(records)!=4 or lineage.get("ground_truth_used") is not False:raise DeepPreflightError("lineage incompatible")
 for req,panel_image in zip(request["images"],panel.get("images",[])):
  record=records.get(req["image_ref"])
  if not record or req["image_ref"]!=panel_image.get("image_ref") or req["candidate_ref"]!=panel_image.get("candidate_ref") or req["sha256"]!=panel_image.get("sha256")!=record.get("image_sha256") or by_id.get(record["candidate_id"],{}).get("rank")!=record.get("ct2l_rank"):raise DeepPreflightError("bijección request/panel/lineage/ranking divergente")
 native=json.dumps(request["native_messages"],ensure_ascii=False).casefold()
 if any(term in native for term in ("candidate_id","ct2l_rank","cosine_similarity","latitude","longitude","ground_truth")):raise DeepPreflightError("fuga al prompt")
 return {"request_sha256":request_sha,"panel_sha256":sha(package/"source-panel.json"),"ranking_sha256":sha(package/"source-ranking.json"),"lineage_sha256":sha(package/"source-private-lineage.json"),"query_projection":{"base_query_id":"H27","arm":"A0","round_index":0,"retrieval_query_id":"H27-A00"}}
def validate_normalized_schema(spec:RuntimeManifestSpec,schema_path:Path)->str:
 document=spec.document();errors=list(Draft202012Validator(json.loads(schema_path.read_text())).iter_errors(document))
 if errors:raise DeepPreflightError("schema normalizado: "+errors[0].message)
 return hashlib.sha256(json.dumps(document,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
