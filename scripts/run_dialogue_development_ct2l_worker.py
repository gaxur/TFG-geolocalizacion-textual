#!/usr/bin/env python3
"""Worker efímero CT2L: consume EN0, congela E0 y selecciona pregunta 1."""
from __future__ import annotations
import argparse,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from src.tfg_phase0.crosstext2loc_runtime import CrossText2LocRetriever,load_runtime_config
from src.tfg_phase0.dialogue_development_runtime import FrozenCompiledQueryCompiler,sha256_file
from src.tfg_phase0.dialogue_en_cartographic_integration import AdaptiveEnCartographicDialogueOrchestrator
from src.tfg_phase0.interactive_dialogue import DialoguePolicyConfig,F3EvidenceIndex,ResidentCT2LAdapter
IMAGE_ID='sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72'
def main():
 p=argparse.ArgumentParser();p.add_argument('--check-startup',action='store_true');p.add_argument('--request',type=Path);p.add_argument('--compiled-query',type=Path);p.add_argument('--session',type=Path);p.add_argument('--response',type=Path);p.add_argument('--turn-package',type=Path);p.add_argument('--runtime-config',type=Path,required=True);p.add_argument('--region-config',type=Path,required=True);p.add_argument('--f3-bundle',type=Path,required=True);p.add_argument('--clip-weights',type=Path,required=True);p.add_argument('--cvg-utils-sha256',required=True);p.add_argument('--output',type=Path);a=p.parse_args()
 if a.check_startup:
  from src.tfg_phase0.crosstext2loc_runtime import ResidentGallery
  model,galleries=load_runtime_config(a.runtime_config,project_root=ROOT,cvg_utils_sha256=a.cvg_utils_sha256,clip_weights_path=a.clip_weights);selected=[row for row in galleries if row.gallery_id=='madrid-50m'];resident=ResidentGallery.load(selected[0],region_config=a.region_config,deep_validate_visual_assets=False);evidence=F3EvidenceIndex.load_bundle(a.f3_bundle)
  if evidence.catalog_manifest_id!=resident.catalog.manifest_id:raise ValueError('F3 y galería incompatibles')
  print(json.dumps({'status':'CT2L_WORKER_CPU_PASS','python':sys.version.split()[0],'gallery_id':resident.gallery_id,'gallery_count':len(resident.candidate_ids),'embedding_dataset_id':resident.embedding_manifest['embedding_dataset_id'],'checkpoint_sha256':sha256_file(model.checkpoint),'clip_sha256':sha256_file(model.clip_weights),'torch_imported':'torch' in sys.modules,'clip_imported':'clip' in sys.modules,'cuda_initialized':False,'models_loaded':False,'network_used':False}));return 0
 if None in (a.request,a.compiled_query,a.output):raise ValueError('ejecución requiere request, compiled-query y output')
 request=json.loads(a.request.read_text());artifact=json.loads(a.compiled_query.read_text())
 query_id=request.get('query_id')
 if not isinstance(query_id,str) or not query_id or request.get('compiled_artifact_sha256')!=sha256_file(a.compiled_query):raise ValueError('request CT2L incompatible')
 compiler=FrozenCompiledQueryCompiler(artifact);model,galleries=load_runtime_config(a.runtime_config,project_root=ROOT,cvg_utils_sha256=a.cvg_utils_sha256,clip_weights_path=a.clip_weights);selected=[row for row in galleries if row.gallery_id=='madrid-50m']
 if len(selected)!=1:raise ValueError('galería madrid-50m ausente')
 runtime=CrossText2LocRetriever.load(model_config=model,gallery_configs=selected,region_config=a.region_config,deep_validate_visual_assets=False)
 try:
  policy=DialoguePolicyConfig(reserve_size=20,cluster_radius_m=75.0,minimum_hypotheses=2,minimum_supported_hypotheses=1,maximum_supported_fraction=.75,allow_qwen_question=False,enable_controlled_rewrite=False);engine=AdaptiveEnCartographicDialogueOrchestrator(retriever=ResidentCT2LAdapter(runtime,'madrid-50m'),compiler=compiler,evidence=F3EvidenceIndex.load_bundle(a.f3_bundle),policy=policy,max_questions=3)
  if request.get('contract_version')=='dialogue-development-ct2l-request-v1' and request.get('round')==0:session=engine.start(query_id=query_id,description=request['description'])
  elif request.get('contract_version')=='dialogue-development-ct2l-request-v2' and request.get('action')=='answer' and request.get('round') in {1,2} and all((a.session,a.response,a.turn_package)):
   from src.tfg_phase0.dialogue_development import validate_response
   previous=json.loads(a.session.read_text());answer=validate_response(json.loads(a.turn_package.read_text()),json.loads(a.response.read_text()));session=engine.answer(previous,answer)
  else:raise ValueError('acción CT2L incompatible')
 finally:runtime.close()
 expected_rounds=request.get('round',0)+1;expected_turns=request.get('round',0)+1
 if not compiler.used or session.get('status') not in {'awaiting_answer','completed'} or len(session.get('rounds',[]))!=expected_rounds or len(session.get('turns',[]))!=expected_turns:raise RuntimeError('CT2L no alcanzó el estado adaptativo esperado')
 session['rankings_frozen_before_reference_access']=True;session['sequential_runtime']={'backend':'f511-ephemeral-sequential-v1','container_image_id':IMAGE_ID,'qwen_artifact_id':artifact['artifact_id'],'qwen_artifact_sha256':sha256_file(a.compiled_query),'ct2l_worker_sha256':sha256_file(Path(__file__)),'simultaneous_model_residency':False,'network_used':False,'ground_truth_used':False,'references_used':False,'vlm_used':False};finalize_json_atomic(output_path=a.output,document=session);os.chmod(a.output,0o644);print(json.dumps({'status':session['status'],'run_id':session['run_id'],'rounds':len(session['rounds']),'turns':len(session['turns'])}));return 0
if __name__=='__main__':raise SystemExit(main())
