#!/usr/bin/env python3
"""Worker CT2L H28/E0 con project_root desacoplado del código read-only."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from backend.atlas_api.dialogue_sessions import atomic_write
from src.tfg_phase0.crosstext2loc_runtime import EXPECTED_CHECKPOINT_SHA256,EXPECTED_CLIP_WEIGHTS_SHA256,load_runtime_config
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('validate','execute'),required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--project-root',type=Path,required=True);p.add_argument('--runtime-config',type=Path,required=True);p.add_argument('--region-config',type=Path,required=True);p.add_argument('--clip',type=Path,required=True);p.add_argument('--cvg-utils-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();request=json.loads(a.request.read_text());project=a.project_root.resolve()
 required={'contract_version':'atlas-dialogue-ct2l-request-v1','query_id':'H28','round':0,'language':'en','automatic_retries':0}
 if any(request.get(k)!=v for k,v in required.items()) or hashlib.sha256(request.get('text','').encode()).hexdigest()!=request.get('text_sha256'):raise ValueError('request CT2L H28/E0 incompatible')
 model,galleries=load_runtime_config(a.runtime_config,project_root=project,cvg_utils_sha256=a.cvg_utils_sha256,clip_weights_path=a.clip);selected=[row for row in galleries if row.gallery_id=='madrid-50m']
 resources={'project_root':str(project),'checkpoint':str(model.checkpoint),'checkpoint_sha256':sha(model.checkpoint),'clip':str(model.clip_weights),'clip_sha256':sha(model.clip_weights),'cvg_text_root':str(model.cvg_text_root),'catalog_manifest':str(selected[0].catalog_manifest) if len(selected)==1 else None,'visual_bundle':str(selected[0].visual_bundle) if len(selected)==1 else None,'embedding_bundle':str(selected[0].embedding_bundle) if len(selected)==1 else None}
 if len(selected)!=1 or resources['checkpoint_sha256']!=EXPECTED_CHECKPOINT_SHA256 or resources['clip_sha256']!=EXPECTED_CLIP_WEIGHTS_SHA256 or not model.cvg_text_root.is_dir() or any(not path.exists() for path in (selected[0].catalog_manifest,selected[0].visual_bundle,selected[0].embedding_bundle)):raise ValueError('recursos CT2L H28/E0 divergentes')
 probe=a.output.parent/'.dq-dev634-ct2l-probe.json';atomic_write(probe,{'status':'probe'});loaded=json.loads(probe.read_text());probe.unlink()
 if loaded!={'status':'probe'} or probe.exists():raise RuntimeError('publicación atómica CT2L incompatible')
 if a.mode=='validate':print(json.dumps({'status':'DQ_DEV634_CT2L_DOCKER_PREFLIGHT_PASS','resources':resources,'imports_passed':True,'output_write_read_rename_cleanup':True,'models_loaded':False,'cuda_initialized':False,'retrievals':0},sort_keys=True));return 0
 from src.tfg_phase0.crosstext2loc_runtime import CrossText2LocRetriever
 from src.tfg_phase0.interactive_dialogue import ResidentCT2LAdapter
 runtime=CrossText2LocRetriever.load(model_config=model,gallery_configs=selected,region_config=a.region_config,deep_validate_visual_assets=False)
 try:ranking=ResidentCT2LAdapter(runtime,'madrid-50m').retrieve_full(query_id='H28-E0',text=request['text'],language='en')
 finally:runtime.close()
 if len(ranking.get('results',[]))!=253:raise RuntimeError('ranking CT2L no exhaustivo')
 atomic_write(a.output,ranking);return 0
if __name__=='__main__':raise SystemExit(main())
