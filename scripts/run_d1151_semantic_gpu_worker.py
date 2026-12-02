#!/usr/bin/env python3
"""Worker GPU D115.1 preparado; no se ejecuta sin autorización separada."""
from __future__ import annotations

import argparse
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.semantic_visual_contracts_d1151 import relevance_prompt, suitability_prompt
from research.semantic_visual_worker_d1151 import process_semantic_generation
from research.visual_signal_infrastructure_d1131 import EvaluatorIdentity
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from src.tfg_phase0.xgrammar_guidance import build_transformers_logits_processor, build_xgrammar_profile, compile_json_schema, resolve_text_vocab_size

MODEL_FILES = {"model-00001-of-00004.safetensors": "d5d0aef0eb170fc7453a296c43c0849a56f510555d3588e4fd662bb35490aefa", "model-00002-of-00004.safetensors": "8be88fb5501e4d5719a6d4cc212e6a13480330e74f3e8c77daa1a68f199106b5", "model-00003-of-00004.safetensors": "83de00eafe6e0d57ccd009dbcf71c9974d74df2f016c27afb7e95aafd16b2192", "model-00004-of-00004.safetensors": "0a88b98e9f96270973f567e6a2c103ede6ccdf915ca3075e21c755604d0377a5"}


def sha(path: Path) -> str:
    value=hashlib.sha256();
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(8*1024*1024),b""):value.update(chunk)
    return value.hexdigest()


def planned_tasks(fixture: dict) -> list[dict]:
    views = fixture.get("views", [])
    if len(views) != 50 or len({row["image_sha256"] for row in views}) != 50:
        raise ValueError("fixture D115.1 requiere 50 imágenes únicas")
    tasks = []
    for row in sorted(views, key=lambda value: value["image_sha256"]):
        tasks.append({"dimension": "stable_urban_relevance", "image_sha256": row["image_sha256"], "prompt": relevance_prompt(), "association_context": None})
    for row in sorted((row for row in views if row["association_context"]["association_mode"] == "STRICT_INTERIOR"), key=lambda value: (value["association_context"]["association_ref"], value["image_sha256"])):
        tasks.append({"dimension": "cell_representativeness", "image_sha256": row["image_sha256"], "prompt": suitability_prompt(row["association_context"]), "association_context": row["association_context"]})
    if len(tasks) != 77:
        raise ValueError("plan D115.1 debe contener 77 calls")
    return tasks


def validate_privacy(fixture: dict) -> None:
    if any(fixture.get("privacy", {}).values()):
        raise ValueError("fixture D115.1 declara privacidad incompatible")
    forbidden = {"latitude", "longitude", "ground_truth", "query_text", "ct2l_rank", "ct2l_score", "cosine_similarity", "candidate_id", "human_label"}
    def walk(value, *, in_privacy=False):
        if isinstance(value, dict):
            for key, item in value.items():
                if not in_privacy and str(key).casefold() in forbidden:
                    raise ValueError("fixture D115.1 contiene contexto prohibido")
                walk(item, in_privacy=in_privacy or key == "privacy")
        elif isinstance(value, list):
            for item in value: walk(item, in_privacy=in_privacy)
    walk(fixture)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fixture-root", type=Path, required=True)
    parser.add_argument("--authorization", type=Path, required=True)
    parser.add_argument("--model-path", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise ValueError("output D115.1 ya existe")
    authorization = json.loads(args.authorization.read_text())
    fixture = json.loads((args.fixture_root / "fixture.json").read_text())
    if not authorization.get("approved") or not authorization.get("gpu_authorized"):
        raise ValueError("D115.1 GPU no autorizada")
    validate_privacy(fixture)
    tasks = planned_tasks(fixture)
    components=authorization["components"]
    expected={"fixture_sha256":sha(args.fixture_root/"fixture.json"),"worker_sha256":sha(Path(__file__)),"relevance_schema_sha256":sha(ROOT/"schemas/d115_stable_relevance_observation.schema.json"),"suitability_schema_sha256":sha(ROOT/"schemas/d1151_visual_suitability_observation.schema.json"),"contract_sha256":sha(ROOT/"research/semantic_visual_contracts_d1151.py"),"worker_core_sha256":sha(ROOT/"research/semantic_visual_worker_d1151.py")}
    if any(components.get(key)!=value for key,value in expected.items()) or authorization["limits"]!={"maximum_model_loads":1,"maximum_inferences":77,"retries":0,"maximum_new_tokens":96}:
        raise ValueError("autorización D115.1 incompatible")
    for row in fixture["views"]:
        path=args.fixture_root/row["logical_path"]
        if not path.is_file() or path.stat().st_size!=row["size_bytes"] or sha(path)!=row["image_sha256"]:raise ValueError("imagen D115.1 inválida")
    for name, expected_sha in MODEL_FILES.items():
        if sha(args.model_path/name)!=expected_sha:raise ValueError("peso D115.1 inválido")
    import torch
    from PIL import Image
    from transformers import AutoConfig,AutoProcessor,Qwen3VLForConditionalGeneration
    rel_schema=json.loads((ROOT/"schemas/d115_stable_relevance_observation.schema.json").read_text());suit_schema=json.loads((ROOT/"schemas/d1151_visual_suitability_observation.schema.json").read_text())
    args.output_root.mkdir(parents=True);started=time.perf_counter();load_started=time.perf_counter();processor=AutoProcessor.from_pretrained(args.model_path,local_files_only=True);config=AutoConfig.from_pretrained(args.model_path,local_files_only=True);model=Qwen3VLForConditionalGeneration.from_pretrained(args.model_path,local_files_only=True,dtype=torch.bfloat16,device_map="cuda",attn_implementation="sdpa");model.eval();torch.cuda.synchronize();load_seconds=time.perf_counter()-load_started
    profile=build_xgrammar_profile(tokenizer=processor.tokenizer,vocab_size=resolve_text_vocab_size(config),stop_token_ids=(151643,151645));grammars={"stable_urban_relevance":compile_json_schema(profile,rel_schema),"cell_representativeness":compile_json_schema(profile,suit_schema)};records=[];errors={"stable_urban_relevance":0,"cell_representativeness":0}
    weights=tuple(MODEL_FILES.values());generation_sha=hashlib.sha256(b"d1151-greedy-96-xgrammar").hexdigest();preprocessing_sha=hashlib.sha256(b"AutoProcessor-RGB-no-manual-resize").hexdigest();policy_sha=components["policy_sha256"]
    identities={"stable_urban_relevance":EvaluatorIdentity("d1151-qwen-stable-relevance","1.0.0","Qwen semantic observation",("stable_urban_relevance",),authorization["model"]["model_id"],authorization["model"]["revision"],weights,components["relevance_prompt_sha256"],components["relevance_schema_sha256"],generation_sha,preprocessing_sha,policy_sha,True,False),"cell_representativeness":{"evaluator_id":"d1151-qwen-conditional-visual-suitability","evaluator_version":"1.0.0","model_id":authorization["model"]["model_id"],"revision":authorization["model"]["revision"],"weight_sha256":list(weights),"prompt_sha256":components["suitability_prompt_sha256"],"observation_schema_sha256":components["suitability_schema_sha256"],"generation_sha256":generation_sha,"preprocessing_sha256":preprocessing_sha,"policy_sha256":policy_sha,"candidate_context_used":True,"geometry_used":True,"ground_truth_used":False,"query_text_used":False,"rankings_used":False}}
    view_by_sha={row["image_sha256"]:row for row in fixture["views"]}
    for index,task in enumerate(tasks):
        row=view_by_sha[task["image_sha256"]];dimension=task["dimension"];schema=rel_schema if dimension=="stable_urban_relevance" else suit_schema;candidate_id=row["candidate_ref"] if dimension=="cell_representativeness" else "C000000000000";image_id=row["image_ref"];before=time.perf_counter();raw="";tokens=0;termination="generation_exception";error=None
        try:
            with Image.open(args.fixture_root/row["logical_path"]) as source:image=source.convert("RGB").copy()
            inputs=processor.apply_chat_template([{"role":"user","content":[{"type":"image","image":image},{"type":"text","text":task["prompt"]}]}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors="pt").to(model.device);logits=build_transformers_logits_processor(grammars[dimension])
            with torch.inference_mode():generated=model.generate(**inputs,max_new_tokens=96,do_sample=False,logits_processor=[logits])
            torch.cuda.synchronize();output=generated[:,inputs.input_ids.shape[1]:];tokens=int(output.shape[1]);last=int(output[0,-1]);termination="eos" if last in {151643,151645} else "max_new_tokens" if tokens>=96 else "stop_token";raw=processor.batch_decode(output,skip_special_tokens=True,clean_up_tokenization_spaces=False)[0]
        except Exception as exc:error={"type":type(exc).__name__,"message":str(exc)[:1000]};errors[dimension]+=1
        task_payload=None
        if dimension=="cell_representativeness":
            from research.semantic_visual_contracts_d1151 import representativeness_task_payload
            task_payload=representativeness_task_payload(image_sha256=row["image_sha256"],evaluator_identity=identities[dimension],schema_sha256=components["suitability_schema_sha256"],prompt_sha256=components["suitability_prompt_sha256"],generation_sha256=generation_sha,preprocessing_sha256=preprocessing_sha,policy_sha256=policy_sha,context=row["association_context"])
        result=process_semantic_generation(dimension=dimension,raw=raw,output_tokens=tokens,max_new_tokens=96,termination_reason=termination,decoder_metrics={"engine":"xgrammar"},candidate_id=candidate_id,image_id=image_id,image_sha256=row["image_sha256"],schema=schema,evaluator=identities[dimension],output_root=args.output_root/f"task-{index:03d}-{dimension}",association_context=task["association_context"],association_task_payload=task_payload);records.append({"index":index,"dimension":dimension,"image_sha256":row["image_sha256"],"decision":result["outcome"]["decision"],"error":error,"tokens":tokens,"termination":termination,"latency_ms":(time.perf_counter()-before)*1000})
        if len([r for r in records if r["dimension"]==dimension])<=10 and errors[dimension]>2:break
    run={"schema_version":"1.0","contract_version":"d1151-semantic-gpu-run-v1","status":"completed" if len(records)==77 else "stopped","records":records,"summary":{state:sum(r["decision"]==state for r in records) for state in ("PASS","FAIL","ABSTAIN","ERROR")},"protocol":{"model_loads":1,"physical_inferences":len(records),"retries":0,"network_used":False,"ground_truth_used":False,"query_text_used":False,"rankings_used":False},"resources":{"model_load_seconds":load_seconds,"execution_seconds":time.perf_counter()-started,"cuda_peak_allocated_bytes":torch.cuda.max_memory_allocated(),"cuda_peak_reserved_bytes":torch.cuda.max_memory_reserved(),"peak_rss_bytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}}
    finalize_json_atomic(output_path=args.output_root/"run.json",document=run);finalize_json_atomic(output_path=args.output_root/"commit.json",document={"status":"committed_before_labels","run_sha256":sha(args.output_root/"run.json"),"authorization_sha256":sha(args.authorization),"records":len(records)});print(json.dumps({"records":len(records),"summary":run["summary"]},sort_keys=True));return 0


if __name__ == "__main__":
    raise SystemExit(main())
