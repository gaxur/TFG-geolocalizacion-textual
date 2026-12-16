#!/usr/bin/env python3
import argparse,json,statistics,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from research.dialogue_visual_compact_d105 import build_alias_map
from research.dialogue_visual_uncertainty_d106 import build_prompt,core_schema,materialize
from src.tfg_phase0.xgrammar_guidance import build_xgrammar_profile,compile_json_schema
def context():return {'context_id':'ctx','description_original':'Veo una plaza.','description_effective':'I see a square.','history':[],'images':[{'image_id':f'image-{n}'} for n in range(1,5)],'candidates':[{'slot_id':f'candidate-{n:02d}','selected_image_ids':[f'image-{n}']} for n in range(1,5)]}
def replay(tokenizer,compiled,payload):
 import xgrammar as xgr
 tokens=tokenizer.encode(json.dumps(payload,ensure_ascii=False,separators=(',',':')),add_special_tokens=False);matcher=xgr.GrammarMatcher(compiled);times=[]
 for index,token in enumerate(tokens):
  start=time.perf_counter();accepted=matcher.accept_token(token);times.append((time.perf_counter()-start)*1000)
  if not accepted:raise RuntimeError(f'XGrammar rechazó D106 válido index={index} token={token} text={tokenizer.decode([token])!r}')
 if not matcher.is_completed() or not matcher.accept_token(151645):raise RuntimeError('D106 no cerró EOS')
 return {'tokens':len(tokens),'characters':len(json.dumps(payload,ensure_ascii=False,separators=(',',':'))),'accept_total_ms':sum(times),'accept_median_ms':statistics.median(times),'accept_maximum_ms':max(times)}
def main():
 p=argparse.ArgumentParser();p.add_argument('--tokenizer',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();from transformers import AutoTokenizer;tokenizer=AutoTokenizer.from_pretrained(a.tokenizer,local_files_only=True);ctx=context();aliases=build_alias_map(ctx);schema=core_schema(aliases);start=time.perf_counter();compiled=compile_json_schema(build_xgrammar_profile(tokenizer=tokenizer,vocab_size=151936,stop_token_ids=(151643,151645)),schema);setup=(time.perf_counter()-start)*1000;payloads={'stop':{'a':'S','r':'D'},'ask_min':{'a':'A','q':'¿Ves arcos altos?','c':['C1','C2'],'i':['I1','I2']},'ask_typical':{'a':'A','q':'¿La fachada tiene arcos visibles?','c':['C1','C2'],'i':['I1','I2']},'ask_max':{'a':'A','q':'¿La fachada principal tiene una hilera de arcos claramente visibles desde la plaza?','c':['C1','C2'],'i':['I1','I2']}};results={name:{**replay(tokenizer,compiled,value),'final_question_characters':len(materialize(value,ctx,aliases)['question'] or '')} for name,value in payloads.items()};prompt=build_prompt(ctx,aliases);report={'schema_version':'1.0','contract_version':'d106-contract-cpu-benchmark-v1','setup_ms':setup,'compiled_memory_bytes':compiled.memory_size_bytes,'prompt_characters':len(prompt),'prompt_tokens':len(tokenizer.encode(prompt,add_special_tokens=False)),'results':results,'recommended_max_new_tokens':96};a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
