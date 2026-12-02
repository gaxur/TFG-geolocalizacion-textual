#!/usr/bin/env python3
"""Worker CT2L exhaustivo DQ-DEV.2; valida request antes de cargar modelo."""
from __future__ import annotations

import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from src.tfg_phase0.crosstext2loc_runtime import CrossText2LocRetriever,load_runtime_config


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--check-startup',action='store_true');p.add_argument('--request',type=Path);p.add_argument('--project-root',type=Path,default=ROOT);p.add_argument('--runtime-config',type=Path,required=True);p.add_argument('--region-config',type=Path,required=True);p.add_argument('--clip-weights',type=Path,required=True);p.add_argument('--cvg-utils-sha256',required=True);p.add_argument('--output',type=Path);a=p.parse_args();project_root=a.project_root.resolve()
    if a.check_startup:
        model,galleries=load_runtime_config(a.runtime_config,project_root=project_root,cvg_utils_sha256=a.cvg_utils_sha256,clip_weights_path=a.clip_weights);selected=[x for x in galleries if x.gallery_id=='madrid-50m'];print(json.dumps({'status':'DQ_DEV2_CT2L_WORKER_CPU_PASS','project_root':str(project_root),'gallery_count_expected':253,'checkpoint_sha256':sha(model.checkpoint),'clip_sha256':sha(model.clip_weights),'gallery_config_count':len(selected),'torch_imported':'torch' in sys.modules,'cuda_initialized':False,'models_loaded':False,'network_used':False}));return 0
    if a.request is None or a.output is None or a.output.exists():raise ValueError('request/output DQ-DEV.2 ausente o usado')
    request=json.loads(a.request.read_text());required={'contract_version':'dq-dev2-ct2l-call-v1','status':'OPERATOR_AUTHORIZED','approved':True,'gallery_id':'madrid-50m','candidate_count':253,'automatic_retries':0,'network_permitted':False,'ground_truth_permitted':False,'references_permitted':False,'h38_h61_permitted':False}
    if any(request.get(key)!=value for key,value in required.items()) or request.get('language') not in {'es','en'} or not request.get('text') or hashlib.sha256(request['text'].encode()).hexdigest()!=request.get('input_sha256') or not str(request.get('call_id','')).startswith('dialogue-call-sha256-'):raise ValueError('request DQ-DEV.2 incompatible')
    # No imports/carga de modelo antes de validar por completo request y output.
    model,galleries=load_runtime_config(a.runtime_config,project_root=project_root,cvg_utils_sha256=a.cvg_utils_sha256,clip_weights_path=a.clip_weights);selected=[x for x in galleries if x.gallery_id=='madrid-50m']
    if len(selected)!=1:raise ValueError('galería madrid-50m ausente')
    runtime=CrossText2LocRetriever.load(model_config=model,gallery_configs=selected,region_config=a.region_config,deep_validate_visual_assets=False)
    try:response=runtime.retrieve_many(gallery_ids=['madrid-50m'],query_id=request['query_id'],text=request['text'],language=request['language'],k=253)
    finally:runtime.close()
    retrieval=response['retrievals'][0]
    if retrieval['gallery_count']!=253 or len(retrieval['results'])!=253 or [x['rank'] for x in retrieval['results']]!=list(range(1,254)):raise RuntimeError('ranking DQ-DEV.2 no exhaustivo')
    document={'schema_version':'1.0','contract_version':'dq-dev2-authorized-ranking-v1','call_id':request['call_id'],'transition_id':request['transition_id'],'query_id':request['query_id'],'round_index':request['round_index'],'arm':request['arm'],'gallery_id':'madrid-50m','ranking_method':'exhaustive_cosine','candidate_count':253,'results':retrieval['results'],'timings_ms':response['timings_ms'],'identities':{'checkpoint_sha256':response['model']['checkpoint_sha256'],'worker_sha256':sha(Path(__file__))},'protocol':{'automatic_retries':0,'network_used':False,'ground_truth_used':False,'references_used':False,'h38_h61_used':False}}
    finalize_json_atomic(output_path=a.output,document=document);print(json.dumps({'status':'completed','call_id':request['call_id'],'output_sha256':sha(a.output)}));return 0
if __name__=='__main__':raise SystemExit(main())
