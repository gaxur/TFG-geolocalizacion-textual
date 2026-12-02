#!/usr/bin/env python3
"""Perfila solo processor/tokenizer Qwen3-VL en CPU; no carga pesos del modelo."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialogue_visual_generative_v1 import build_question_prompt,file_sha256

def plain(value):
    if value is None or isinstance(value,(str,int,float,bool)):return value
    if isinstance(value,dict):return {str(k):plain(v) for k,v in value.items()}
    if hasattr(value,'items'):return {str(k):plain(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [plain(v) for v in value]
    return str(value)


def run(*,context_path:Path,cache_root:Path,model_root:Path,request_path:Path|None=None)->dict:
    from PIL import Image
    from transformers import AutoProcessor
    context=json.loads(context_path.read_text());request=json.loads(request_path.read_text()) if request_path else None;started=time.perf_counter();processor=AutoProcessor.from_pretrained(model_root,local_files_only=True);processor_load_ms=(time.perf_counter()-started)*1000;images=[];dimensions=[];decode=time.perf_counter()
    for row in context['images']:
        path=(cache_root/row['logical_path']).resolve()
        if file_sha256(path)!=row['sha256']:raise ValueError('imagen D104 sin integridad')
        with Image.open(path) as source:dimensions.append([source.width,source.height]);images.append(source.convert('RGB').copy())
    prompt=request['prompt'] if request else build_question_prompt(context);decode_ms=(time.perf_counter()-decode)*1000;content=[{'type':'image','image':image} for image in images]+[{'type':'text','text':prompt}];process=time.perf_counter();inputs=processor.apply_chat_template([{'role':'user','content':content}],tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt');processing_ms=(time.perf_counter()-process)*1000;grid=inputs.get('image_grid_thw');merge=getattr(processor.image_processor,'merge_size',None);visual_tokens=int(grid.prod(dim=1).sum().item()//(merge**2)) if grid is not None and merge else None
    return plain({'context_id':context['context_id'],'request_id':request.get('request_id') if request else None,'prompt_version':request.get('prompt_version') if request else 'full-reconstructed','prompt_characters':len(prompt),'image_count':len(images),'dimensions':dimensions,'processor_load_ms':processor_load_ms,'image_decode_ms':decode_ms,'multimodal_processing_cpu_ms':processing_ms,'input_tokens':int(inputs.input_ids.shape[1]),'visual_tokens':visual_tokens,'text_and_control_tokens':int(inputs.input_ids.shape[1])-visual_tokens if visual_tokens is not None else None,'pixel_values_shape':list(inputs.pixel_values.shape),'image_grid_thw':grid.tolist() if grid is not None else None,'processor':{'size':getattr(processor.image_processor,'size',None),'patch_size':getattr(processor.image_processor,'patch_size',None),'merge_size':merge,'min_pixels':getattr(processor.image_processor,'min_pixels',None),'max_pixels':getattr(processor.image_processor,'max_pixels',None)}})


def main():
    p=argparse.ArgumentParser();p.add_argument('--context',type=Path,required=True);p.add_argument('--request',type=Path);p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--model-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();doc=run(context_path=a.context,request_path=a.request,cache_root=a.cache_root,model_root=a.model_root);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(doc,ensure_ascii=False,sort_keys=True,indent=2)+'\n');print(json.dumps(doc,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
