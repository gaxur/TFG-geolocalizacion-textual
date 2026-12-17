#!/usr/bin/env python3
"""Validación acotada EN-ES con Qwen3-8B; GPU solo con autorización aprobada."""
from __future__ import annotations
import argparse,hashlib,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))

MODEL_ID="Qwen/Qwen3-8B";REVISION="b968826d9c46dd6066d109eabc6255188de91218";MANIFEST="d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570"
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(value)->bytes:return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()
def atomic_write_json(path:Path,value)->None:
 path.parent.mkdir(parents=True,exist_ok=True);temporary=path.with_name(f".{path.name}.{os.getpid()}.tmp")
 try:
  with temporary.open("xb") as stream:stream.write(canonical(value)+b"\n");stream.flush();os.fsync(stream.fileno())
  os.replace(temporary,path);os.chmod(path,0o600);descriptor=os.open(path.parent,os.O_RDONLY|getattr(os,"O_DIRECTORY",0));os.fsync(descriptor);os.close(descriptor)
 finally:temporary.unlink(missing_ok=True)
def validate(plan_path:Path,corpus_path:Path,authorization_path:Path|None,model_path:Path,*,execute:bool):
 plan=json.loads(plan_path.read_text());corpus=json.loads(corpus_path.read_text());
 if plan.get("contract_version")!="dq-pilot25-qwen-translation-validation-request-v1" or plan.get("model")!={"model_id":MODEL_ID,"revision":REVISION,"artifact_manifest_sha256":MANIFEST} or plan.get("maximum_model_loads")!=1 or plan.get("maximum_inferences")!=12 or plan.get("outputs_per_case")!=1 or plan.get("generation")!={"do_sample":False,"temperature":None,"maximum_new_tokens":128,"automatic_retries":0,"fallbacks":0}:raise SystemExit("plan de traducción incompatible")
 if corpus.get("contract_version")!="dq-pilot24-translation-corpus-v1" or len(corpus.get("cases",[]))!=12 or corpus.get("candidate_outputs",{}).get("qwen3_8b")!="not_run":raise SystemExit("corpus de traducción incompatible")
 if not model_path.is_dir():raise SystemExit("snapshot Qwen local ausente")
 if not execute:return plan,corpus,None
 if authorization_path is None or not authorization_path.is_file():raise SystemExit("autorización aprobada ausente")
 auth=json.loads(authorization_path.read_text());expected={"contract_version":"dq-pilot25-qwen-translation-authorization-v1","status":"OPERATOR_AUTHORIZED","approved":True,"gpu_authorized":True,"plan_sha256":sha(plan_path),"corpus_sha256":sha(corpus_path),"model_id":MODEL_ID,"model_revision":REVISION,"model_manifest_sha256":MANIFEST,"maximum_model_loads":1,"maximum_inferences":12,"automatic_retries":0,"fallbacks":0,"network_permitted":False,"downloads_permitted":False,"training_permitted":False,"single_use":True,"reusable":False,"authorization_consumed":False}
 if auth!=expected:raise SystemExit("autorización de traducción incompatible")
 return plan,corpus,auth
def main():
 p=argparse.ArgumentParser();p.add_argument("--plan",type=Path,required=True);p.add_argument("--corpus",type=Path,required=True);p.add_argument("--model-path",type=Path,required=True);p.add_argument("--authorization",type=Path);p.add_argument("--output-root",type=Path);p.add_argument("--validate-only",action="store_true");a=p.parse_args();plan,corpus,auth=validate(a.plan,a.corpus,a.authorization,a.model_path,execute=not a.validate_only)
 if a.validate_only:print(json.dumps({"status":"DQ_PILOT25_QWEN_TRANSLATION_VALIDATE_ONLY_PASS","gpu_used":False,"model_loads":0,"inferences":0,"case_count":12},sort_keys=True));return 0
 if a.output_root is None or a.output_root.exists():raise SystemExit("output-root obligatorio y no preexistente")
 a.output_root.mkdir(parents=True,mode=0o700);os.chmod(a.output_root,0o700)
 os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",HF_DATASETS_OFFLINE="1",WANDB_DISABLED="true")
 import torch
 from src.tfg_phase0.f5_text_transform import GenerationConfig,QwenTransformersAdapter
 before={"allocated_bytes":int(torch.cuda.memory_allocated()),"reserved_bytes":int(torch.cuda.memory_reserved())};started=time.perf_counter();adapter=None;rows=[]
 try:
  adapter=QwenTransformersAdapter(a.model_path,model_id=MODEL_ID,revision=REVISION)
  prompt_prefix=plan["prompt"]+"\nEnglish question:\n"
  config=GenerationConfig(max_new_tokens=128,seed=0,do_sample=False,temperature=0.0,enable_thinking=False,max_output_characters=1200,max_length_ratio=4.0)
  for case in corpus["cases"]:
   source=case["source_question_en"];result=adapter.generate_prompt(prompt_prefix+source,config);row={"case_id":case["case_id"],"source_question_en":source,"source_question_sha256":hashlib.sha256(source.encode()).hexdigest(),"translated_question_es":result.text,"translated_question_sha256":hashlib.sha256(result.text.encode()).hexdigest(),"duration_ms":result.duration_ms,"model_id":MODEL_ID,"revision":REVISION,"semantic_repair_performed":False,"automatic_retries":0,"fallback_used":False,"network_used":False,"human_review_status":"pending"};atomic_write_json(a.output_root/f"{case['case_id']}.json",row);rows.append(row)
  usage=dict(adapter.resource_usage);adapter.close();usage=dict(adapter.resource_usage);adapter=None
  report={"schema_version":"1.0","contract_version":"dq-pilot25-qwen-translation-run-v1","status":"COMPLETED_PENDING_BILINGUAL_REVIEW","plan_sha256":sha(a.plan),"corpus_sha256":sha(a.corpus),"authorization_sha256":sha(a.authorization),"model":{"model_id":MODEL_ID,"revision":REVISION,"artifact_manifest_sha256":MANIFEST},"case_count":len(rows),"maximum_model_loads":1,"model_loads":1,"inferences":len(rows),"automatic_retries":0,"fallbacks":0,"elapsed_ms":(time.perf_counter()-started)*1000,"cuda_before":before,"resource_usage":usage,"cuda_after_release":{"allocated_bytes":int(torch.cuda.memory_allocated()),"reserved_bytes":int(torch.cuda.memory_reserved())},"results_sha256":hashlib.sha256(canonical(rows)).hexdigest(),"human_review_required":True};atomic_write_json(a.output_root/"report.json",report);print(json.dumps(report,sort_keys=True));return 0
 finally:
  if adapter is not None:adapter.close()
if __name__=="__main__":raise SystemExit(main())
