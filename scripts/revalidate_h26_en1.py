#!/usr/bin/env python3
"""Revalida el raw EN1 persistido sin repetir Qwen y publica el artefacto compilado."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from src.tfg_phase0.dialogue_development_runtime import build_compiled_artifact,sha256_file
from src.tfg_phase0.dialogue_en_cartographic_integration import CompiledRetrievalQuery,SpanishRoundSource
from src.tfg_phase0.f5_text_transform import validate_transformation
def main():
 p=argparse.ArgumentParser();p.add_argument('--rejected',type=Path,required=True);p.add_argument('--replay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();rejected=json.loads(a.rejected.read_text());replay=json.loads(a.replay.read_text())
 if rejected.get('status')!='REJECTED_STRUCTURAL_VALIDATION' or rejected.get('query_id')!='H26' or rejected.get('round')!=1:raise ValueError('rechazo EN1 incompatible')
 attempt=rejected['attempt'];spanish=replay['spanish_round'];validation=validate_transformation(spanish['spanish_text'],attempt['text'],'translate_en_cartographic',[],__import__('src.tfg_phase0.f5_text_transform',fromlist=['GenerationConfig']).GenerationConfig())
 if not validation['structurally_valid']:raise ValueError('EN1 continúa inválido tras corrección versionada')
 source=SpanishRoundSource('H26',1,spanish['spanish_text'],spanish['spanish_text_sha256'],(1,),replay['replay_id']);metadata={'adapter':'transformers-qwen3-v1','model_id':'Qwen/Qwen3-8B','revision':'b968826d9c46dd6066d109eabc6255188de91218','tokenizer_id':'Qwen/Qwen3-8B','tokenizer_revision':'b968826d9c46dd6066d109eabc6255188de91218','artifact_manifest_sha256':'d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570','real_model_inference':True};compiled=CompiledRetrievalQuery('H26-E1',1,'en_cartographic',attempt['text'],'en',attempt['output_sha256'],source.spanish_text_sha256,{'adapter':'en-cartographic-query-compiler-v1','task':'translate_en_cartographic','transformer':metadata,'calls':[{'round_index':1,'source_spanish_sha256':source.spanish_text_sha256,'output_sha256':attempt['output_sha256'],'duration_ms':attempt['duration_ms']}]},validation);document=build_compiled_artifact(source,compiled,worker_sha256=rejected['provenance']['worker_sha256'],image_id=rejected['provenance']['container_image_id']);document['revalidation']={'source_rejection_sha256':sha256_file(a.rejected),'validator_sha256':sha256_file(ROOT/'src/tfg_phase0/f5_text_transform.py'),'qwen_reexecuted':False,'raw_output_preserved':attempt['raw_output']==attempt['text'],'fixed_issue':'cannot_negation_evidence'};finalize_json_atomic(output_path=a.output,document=document);print(json.dumps({'status':document['status'],'artifact_id':document['artifact_id'],'text_sha256':compiled.text_sha256},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
