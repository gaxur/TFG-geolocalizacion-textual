#!/usr/bin/env python3
"""Compara D104/D105 con LMFE y XGrammar usando tokenizer Qwen real, sin pesos."""
from __future__ import annotations
import argparse,hashlib,json,math,statistics,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.lmfe_transformers_compat_v1 import install_lmfe_transformers_compatibility
from src.tfg_phase0.fail_closed_lmfe import build_fail_closed_transformers_prefix
from src.tfg_phase0.xgrammar_guidance import build_xgrammar_profile,compile_json_schema

def stats(values):
 if not values:return None
 ordered=sorted(values);return {'count':len(values),'total_ms':sum(values),'median_ms':statistics.median(values),'p95_ms':ordered[min(len(ordered)-1,math.ceil(.95*len(ordered))-1)],'maximum_ms':max(values)}
def lmfe_replay(tokenizer,schema,document):
 import torch
 begin=time.perf_counter();wrapper=build_fail_closed_transformers_prefix(tokenizer=tokenizer,schema=schema,eos_token_ids=[tokenizer.eos_token_id]);setup=(time.perf_counter()-begin)*1000;tokens=tokenizer.encode(json.dumps(document,ensure_ascii=False,separators=(',',':')),add_special_tokens=False);sequence=tokenizer.encode('prompt',add_special_tokens=False);times=[];sizes=[];rejection=None
 for index,token in enumerate(tokens):
  started=time.perf_counter()
  try:allowed=wrapper(0,torch.tensor(sequence))
  except Exception as error:rejection={'index':index,'type':type(error).__name__,'message':str(error)};break
  times.append((time.perf_counter()-started)*1000);sizes.append(len(allowed))
  if token not in allowed:rejection={'index':index,'token':token,'text':tokenizer.decode([token]),'reason':'token_not_allowed'};break
  sequence.append(token)
 eos_allowed=False
 if rejection is None:eos_allowed=tokenizer.eos_token_id in wrapper(0,torch.tensor(sequence))
 return {'setup_ms':setup,'document_tokens':len(tokens),'document_characters':len(json.dumps(document,ensure_ascii=False,separators=(',',':'))),'steps':stats(times),'allowlist_mean':statistics.mean(sizes) if sizes else None,'allowlist_maximum':max(sizes) if sizes else None,'rejection':rejection,'completed':rejection is None and eos_allowed,'metrics':wrapper.metrics_snapshot()}
def xgrammar_replay(tokenizer,schema,document):
 import torch,xgrammar as xgr
 begin=time.perf_counter();profile=build_xgrammar_profile(tokenizer=tokenizer,vocab_size=151936,stop_token_ids=(151643,151645));compiled=compile_json_schema(profile,schema);setup=(time.perf_counter()-begin)*1000;matcher=xgr.GrammarMatcher(compiled);mask=xgr.allocate_token_bitmask(1,151936);tokens=tokenizer.encode(json.dumps(document,ensure_ascii=False,separators=(',',':')),add_special_tokens=False);fill=[];apply=[];accept=[];allowed_counts=[];scores=torch.zeros((1,151936));rejection=None
 for index,token in enumerate(tokens):
  start=time.perf_counter();matcher.fill_next_token_bitmask(mask);fill.append((time.perf_counter()-start)*1000);allowed_counts.append(sum(int(value).bit_count() for value in mask[0].tolist()));local=scores.clone();start=time.perf_counter();xgr.apply_token_bitmask_inplace(local,mask,vocab_size=151936,backend='cpu');apply.append((time.perf_counter()-start)*1000)
  if not math.isfinite(float(local[0,token])):rejection={'index':index,'token':token,'text':tokenizer.decode([token]),'reason':'token_masked'};break
  start=time.perf_counter();accepted=matcher.accept_token(token);accept.append((time.perf_counter()-start)*1000)
  if not accepted:rejection={'index':index,'token':token,'reason':'matcher_rejected'};break
 completed=matcher.is_completed() if rejection is None else False;eos=matcher.accept_token(151645) if completed else False
 return {'setup_ms':setup,'compiled_memory_bytes':compiled.memory_size_bytes,'document_tokens':len(tokens),'document_characters':len(json.dumps(document,ensure_ascii=False,separators=(',',':'))),'fill':stats(fill),'apply_cpu':stats(apply),'accept':stats(accept),'callback_total':stats([a+b+c for a,b,c in zip(fill,apply,accept)]),'allowlist_mean':statistics.mean(allowed_counts) if allowed_counts else None,'allowlist_maximum':max(allowed_counts) if allowed_counts else None,'rejection':rejection,'completed':completed and eos}
def documents():
 qmin='¿Ves arcos? Si no lo sabes, indícalo.';qtyp='¿Puedes ver una fachada con arcos? Si no lo sabes o no puedes comprobarlo, indícalo.';qmax='¿Puedes observar si la fachada principal tiene una hilera de arcos claramente visibles? Si no lo sabes o no puedes comprobarlo desde tu posición, indícalo.'
 return {'stop':{'a':'S','r':'D'},'ask_min':{'a':'A','q':qmin,'c':['C1','C2'],'i':['I1','I2']},'ask_typical':{'a':'A','q':qtyp,'c':['C1','C2'],'i':['I1','I2']},'ask_max':{'a':'A','q':qmax,'c':['C1','C2'],'i':['I1','I2']}}
def old_documents():
 stop={'schema_version':'1.0','contract_version':'dialogue-visual-generative-decision-v1','action':'STOP','question':None,'intent_summary':None,'candidate_contrast':[],'expected_answer_type':None,'abstention_reason':'NO_DISCRIMINATIVE_VISIBLE_FEATURE'};ask={'schema_version':'1.0','contract_version':'dialogue-visual-generative-decision-v1','action':'ASK','question':'¿Puedes ver una fachada con arcos? Si no lo sabes o no puedes comprobarlo, indícalo.','intent_summary':'Distinguir fachadas visibles.','candidate_contrast':[{'candidate_ids':['candidate-01','candidate-02'],'image_ids':['168740668486634','6447583358671352'],'visual_claim':'Las fachadas visibles difieren.','evidence_status':'visible'}],'expected_answer_type':'free_text','abstention_reason':None};return {'stop':stop,'ask_typical':ask}
def main():
 p=argparse.ArgumentParser();p.add_argument('--tokenizer',type=Path,required=True);p.add_argument('--old-schema',type=Path,default=ROOT/'schemas/dialogue_visual_generative_decision_v1.schema.json');p.add_argument('--new-schema',type=Path,default=ROOT/'schemas/dialogue_visual_compact_decision_d105.schema.json');p.add_argument('--output',type=Path,required=True);a=p.parse_args();from transformers import AutoTokenizer;tokenizer=AutoTokenizer.from_pretrained(a.tokenizer,local_files_only=True);install_lmfe_transformers_compatibility(tokenizer=tokenizer);schemas={'d104':json.loads(a.old_schema.read_text()),'d105':json.loads(a.new_schema.read_text())};sets={'d104':old_documents(),'d105':documents()};results={}
 for version in ('d104','d105'):
  results[version]={}
  for name,document in sets[version].items():results[version][name]={'lmfe':lmfe_replay(tokenizer,schemas[version],document),'xgrammar':xgrammar_replay(tokenizer,schemas[version],document)}
 report={'schema_version':'1.0','contract_version':'d105-structured-decoder-cpu-benchmark-v1','schema_sha256':{key:hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest() for key,value in schemas.items()},'results':results};a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(report,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
