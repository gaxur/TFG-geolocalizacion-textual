#!/usr/bin/env python3
"""Valida raw DQ-DEV.6.8 rechazado sin materializar ni reparar preguntas."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_visual_semantic_v2 import VisualSemanticValidationError,validate_natural_language_fields
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate(raw_doc,aliases,schema,failure):
 payload=json.loads(raw_doc['raw_output']);schema_errors=list(Draft202012Validator(schema).iter_errors(payload));semantic=[]
 try:validate_natural_language_fields(payload,aliases)
 except VisualSemanticValidationError as error:semantic=list(error.reasons)
 candidates=set(payload.get('candidates',[]));images=set(payload.get('images',[]));osm=set(payload.get('osm_evidence',[]));allowed_images={i for c in candidates for i in aliases['candidate_images'].get(c,[])};image_ok=len(candidates)==2 and images<=allowed_images and all(set(aliases['candidate_images'].get(c,[]))&images for c in candidates);invalid_osm=[ref for ref in osm if aliases['osm_descriptions'].get(ref,{}).get('candidate_alias') not in candidates];question_reasons=[x for x in semantic if x.startswith('question:')];justification_reasons=[x for x in semantic if x.startswith('justification:')];blocking=(['json_schema'] if schema_errors else [])+([] if image_ok else ['candidate_image_grounding'])+(['osm_grounding'] if invalid_osm else [])+semantic
 return {'schema_version':'1.0','contract_version':'dq-dev68-result-validation-v1','status':'REJECTED_NOT_READY_FOR_HUMAN_REVIEW' if blocking else 'ASK_READY_FOR_HUMAN_REVIEW','checks':{'json_schema':not schema_errors,'candidate_image_grounding':image_ok,'osm_grounding':not invalid_osm,'question_semantic_safety':not question_reasons,'justification_semantic_safety':not justification_reasons,'raw_preserved':failure.get('raw_output_preserved') is True,'no_automatic_repair':raw_doc.get('automatic_repair_attempted') is False,'stop_token_below_budget':raw_doc.get('termination_reason')=='stop_token' and raw_doc.get('output_tokens',0)<raw_doc.get('maximum_new_tokens',0)},'blocking_reasons':blocking,'observations':{'action':payload.get('action'),'question_exact_raw':payload.get('question'),'question_type':payload.get('question_type'),'candidate_refs':payload.get('candidates'),'image_refs':payload.get('images'),'osm_refs':payload.get('osm_evidence'),'invalid_osm_refs':invalid_osm,'semantic_reasons':semantic,'question_reasons':question_reasons,'justification_reasons':justification_reasons},'question_publishable':not blocking,'response_published':False,'automatic_repair_attempted':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--run-root',type=Path,required=True);p.add_argument('--aliases',type=Path,required=True);p.add_argument('--schema',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();worker=a.run_root/'worker';paths=(worker/'raw-output.json',worker/'failure.json');before={x.name:sha(x) for x in paths};doc=validate(json.loads(paths[0].read_text()),json.loads(a.aliases.read_text()),json.loads(a.schema.read_text()),json.loads(paths[1].read_text()));doc['artifacts']={'raw_output_sha256':before['raw-output.json'],'failure_sha256':before['failure.json'],'aliases_sha256':sha(a.aliases),'schema_sha256':sha(a.schema)};finalize_public_json_atomic(output_path=a.output,document=doc)
 if before!={x.name:sha(x) for x in paths}:raise SystemExit('validador modificó output')
 print(json.dumps({'status':doc['status'],'output_sha256':sha(a.output)},sort_keys=True));return 0 if not doc['blocking_reasons'] else 2
if __name__=='__main__':raise SystemExit(main())
