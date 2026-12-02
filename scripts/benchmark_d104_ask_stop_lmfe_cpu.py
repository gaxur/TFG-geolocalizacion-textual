#!/usr/bin/env python3
"""Benchmark token-a-token del schema D104 ASK/STOP, sin pesos ni GPU."""
import argparse,json,statistics,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.lmfe_transformers_compat_v1 import install_lmfe_transformers_compatibility
from src.tfg_phase0.fail_closed_lmfe import build_fail_closed_transformers_prefix

def replay(tokenizer,schema,document):
 import torch
 wrapper=build_fail_closed_transformers_prefix(tokenizer=tokenizer,schema=schema,eos_token_ids=[tokenizer.eos_token_id]);tokens=tokenizer.encode(json.dumps(document,separators=(',',':'),ensure_ascii=False),add_special_tokens=False);sequence=tokenizer.encode('prompt',add_special_tokens=False);times=[];sizes=[]
 for index,token in enumerate(tokens):
  begin=time.perf_counter();allowed=wrapper(0,torch.tensor(sequence));times.append((time.perf_counter()-begin)*1000);sizes.append(len(allowed))
  if token not in allowed or tokenizer.eos_token_id in allowed:raise RuntimeError(f'replay D104 divergente index={index} token={token} text={tokenizer.decode([token])!r} eos_allowed={tokenizer.eos_token_id in allowed} prefix={tokenizer.decode(sequence[len(tokenizer.encode("prompt",add_special_tokens=False)):])!r}')
  sequence.append(token)
 if tokenizer.eos_token_id not in wrapper(0,torch.tensor(sequence)):raise RuntimeError('EOS D104 rechazado')
 metrics=wrapper.metrics_snapshot();return {'document_tokens':len(tokens),'callback_total_ms':sum(times),'callback_median_ms':statistics.median(times),'callback_maximum_ms':max(times),'allowlist_mean':statistics.mean(sizes),'allowlist_maximum':max(sizes),'metrics':metrics}
def safe_replay(tokenizer,schema,document):
 try:return {'status':'PASS',**replay(tokenizer,schema,document)}
 except Exception as error:return {'status':'FAIL','error_type':type(error).__name__,'error':str(error)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--tokenizer',type=Path,required=True);p.add_argument('--schema',type=Path,default=ROOT/'schemas/dialogue_visual_generative_decision_v1.schema.json');p.add_argument('--output',type=Path,required=True);a=p.parse_args();from transformers import AutoTokenizer;tokenizer=AutoTokenizer.from_pretrained(a.tokenizer,local_files_only=True);install_lmfe_transformers_compatibility(tokenizer=tokenizer);schema=json.loads(a.schema.read_text());stop={'schema_version':'1.0','contract_version':'dialogue-visual-generative-decision-v1','action':'STOP','question':None,'intent_summary':None,'candidate_contrast':[],'expected_answer_type':None,'abstention_reason':'NO_DISCRIMINATIVE_VISIBLE_FEATURE'};ask={'schema_version':'1.0','contract_version':'dialogue-visual-generative-decision-v1','action':'ASK','question':'¿Puedes ver una fachada con arcos? Si no lo sabes o no puedes comprobarlo, indícalo.','intent_summary':'Distinguir fachadas visibles.','candidate_contrast':[{'candidate_ids':['candidate-01','candidate-02'],'image_ids':['168740668486634','6447583358671352'],'visual_claim':'Las fachadas visibles difieren.','evidence_status':'visible'}],'expected_answer_type':'free_text','abstention_reason':None};report={'schema_version':'1.0','contract_version':'d104-ask-stop-lmfe-cpu-benchmark-v1','stop':safe_replay(tokenizer,schema,stop),'ask':safe_replay(tokenizer,schema,ask)};a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
