#!/usr/bin/env python3
"""Valida exhaustivamente D114 y replay XGrammar con tokenizer Qwen real, sin pesos."""

from __future__ import annotations
import argparse,hashlib,itertools,json,math,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from jsonschema import Draft202012Validator
from research.automatic_quality_contract_d114 import DEFECTS,OBSERVABILITY,SEVERITIES,derive_quality_outcome,load_schema,parse_observation,process_raw_observation,quality_observation_prompt
from src.tfg_phase0.xgrammar_guidance import build_xgrammar_profile,compile_json_schema

def canonical(value):return json.dumps(value,ensure_ascii=False,separators=(',',':'))
def expected_valid(value):
 defects=value['defects'];severity=value['severity'];obs=value['observability']
 return (not defects and severity=='NONE' and obs in {'FULL','PARTIAL'}) or (not defects and severity=='UNKNOWN' and obs in {'FULL','PARTIAL','UNKNOWN'}) or (bool(defects) and severity in {'LIMITED','UNKNOWN'} and obs in {'FULL','PARTIAL','UNKNOWN'}) or (bool(defects) and severity=='SEVERE' and obs in {'FULL','PARTIAL','NONE','UNKNOWN'})
def replay(tokenizer,compiled,document):
 import xgrammar as xgr
 matcher=xgr.GrammarMatcher(compiled);mask=xgr.allocate_token_bitmask(1,151936);tokens=tokenizer.encode(canonical(document),add_special_tokens=False);scores=__import__('torch').zeros((1,151936));rejection=None
 for index,token in enumerate(tokens):
  matcher.fill_next_token_bitmask(mask);local=scores.clone();xgr.apply_token_bitmask_inplace(local,mask,vocab_size=151936,backend='cpu')
  if not math.isfinite(float(local[0,token])):rejection={'index':index,'token':token,'reason':'masked'};break
  if not matcher.accept_token(token):rejection={'index':index,'token':token,'reason':'rejected'};break
 completed=matcher.is_completed() if rejection is None else False;eos=matcher.accept_token(151645) if completed else False
 return {'tokens':len(tokens),'characters':len(canonical(document)),'completed':completed and eos,'rejection':rejection}
def main():
 p=argparse.ArgumentParser();p.add_argument('--schema',type=Path,required=True);p.add_argument('--tokenizer',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();schema=load_schema(a.schema);validator=Draft202012Validator(schema);valid=[];invalid=[]
 subsets=[]
 for count in range(5):subsets.extend(itertools.combinations(DEFECTS,count))
 for defects,severity,observability in itertools.product(subsets,SEVERITIES,OBSERVABILITY):
  value={'defects':list(defects),'severity':severity,'observability':observability};schema_valid=not list(validator.iter_errors(value));expected=expected_valid(value)
  if schema_valid!=expected:raise ValueError(f'schema/regla divergente: {value}')
  (valid if schema_valid else invalid).append(value)
 from transformers import AutoTokenizer
 tokenizer=AutoTokenizer.from_pretrained(a.tokenizer,local_files_only=True);start=time.perf_counter();compiled=compile_json_schema(build_xgrammar_profile(tokenizer=tokenizer,vocab_size=151936,stop_token_ids=(151643,151645)),schema);setup_ms=(time.perf_counter()-start)*1000;replays=[]
 for value in valid:
  normalized=parse_observation(canonical(value),schema);outcome=derive_quality_outcome(normalized);row=replay(tokenizer,compiled,value);row.update({'document':value,'decision':outcome.decision,'label':outcome.predicted_label,'abstention_reason':outcome.abstention_reason});replays.append(row)
 if any(not row['completed'] for row in replays):raise ValueError('XGrammar rechazó documento válido')
 adversarial=['```json\n{}\n```',' {"defects":[],"severity":"NONE","observability":"FULL"}',canonical({'defects':['BLUR'],'severity':'NONE','observability':'FULL'}),canonical({'defects':[],'severity':'NONE','observability':'NONE'}),canonical({'defects':[],'severity':'NONE','observability':'FULL','decision':'PASS'}),'{"defects":[]']
 adversarial_results=[]
 for raw in adversarial:
  observation,outcome=process_raw_observation(raw,schema);adversarial_results.append({'raw':raw,'observation':observation,'decision':outcome.decision,'error_code':outcome.error_code})
 if any(row['decision']!='ERROR' for row in adversarial_results):raise ValueError('adversarial no falló cerrado')
 counts={decision:sum(row['decision']==decision for row in replays) for decision in ('PASS','FAIL','ABSTAIN')};maximum=max(row['tokens'] for row in replays);report={'schema_version':'1.0','contract_version':'d114-quality-contract-cpu-validation-v1','schema_sha256':hashlib.sha256(a.schema.read_bytes()).hexdigest(),'prompt_sha256':hashlib.sha256(quality_observation_prompt().encode()).hexdigest(),'tokenizer':str(a.tokenizer),'protocol':{'model_weights_loaded':False,'gpu_used':False,'network_used':False,'valid_documents_exhaustive':True,'maximum_new_tokens_proposed':96},'summary':{'combinations':len(valid)+len(invalid),'valid':len(valid),'invalid':len(invalid),'mapping':counts,'maximum_valid_tokens':maximum,'minimum_valid_tokens':min(row['tokens'] for row in replays),'maximum_valid_characters':max(row['characters'] for row in replays),'xgrammar_completed':sum(row['completed'] for row in replays),'adversarial_errors':sum(row['decision']=='ERROR' for row in adversarial_results),'token_reserve':96-maximum},'replays':replays,'adversarial':adversarial_results};a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8');print(json.dumps({**report['summary'],'xgrammar_setup_ms_observational':setup_ms},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
