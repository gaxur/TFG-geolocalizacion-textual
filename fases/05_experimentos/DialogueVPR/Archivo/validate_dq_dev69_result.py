#!/usr/bin/env python3
"""Audita raw grounding V3 y separa contrato nuevo del adaptador legado."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[4];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_visual_grounding_v3 import VisualGroundingValidationError,validate_and_adapt_v3
from research.dialoguevpr_visual_semantic_v2 import VisualSemanticValidationError
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate(raw_doc,aliases,schema,failure):
 payload=json.loads(raw_doc['raw_output']);errors=list(Draft202012Validator(schema).iter_errors(payload));grounding=[];adapted=None
 try:adapted=validate_and_adapt_v3(payload,aliases)
 except (VisualGroundingValidationError,VisualSemanticValidationError) as error:grounding=list(error.reasons)
 question=payload.get('question','');justification=payload.get('justification','');length_boundary=len(question)==140 or len(justification)==240;fragment=question.rstrip().endswith((' n',' f')) or justification.rstrip().endswith((' n',' f'));legacy_limit=adapted is not None and len(adapted.get('osm_evidence',[]))>8
 blocking=(['json_schema_v3'] if errors else [])+grounding+(['natural_language_at_length_boundary'] if length_boundary else [])+(['natural_language_incomplete_fragment'] if fragment else [])+(['legacy_materializer_global_osm_limit'] if legacy_limit else [])
 return {'schema_version':'1.0','contract_version':'dq-dev69-result-validation-v1','status':'REJECTED_NOT_READY_FOR_HUMAN_REVIEW' if blocking else 'ASK_READY_FOR_HUMAN_REVIEW','checks':{'json_schema_v3':not errors,'nested_grounding_v3':not grounding,'justification_no_internal_alias':not any(x.endswith('internal_alias') for x in grounding),'candidate_image_osm_associations':not grounding,'natural_language_below_field_limits':not length_boundary,'natural_language_complete':not fragment,'legacy_adapter_compatible':not legacy_limit,'raw_preserved':failure.get('raw_output_preserved') is True,'no_automatic_repair':raw_doc.get('automatic_repair_attempted') is False,'stop_token_below_budget':raw_doc.get('termination_reason')=='stop_token' and raw_doc.get('output_tokens',0)<raw_doc.get('maximum_new_tokens',0)},'blocking_reasons':blocking,'observations':{'action':payload.get('action'),'question_exact_raw':question,'question_characters':len(question),'justification_exact_raw':justification,'justification_characters':len(justification),'selected_evidence':payload.get('selected_evidence'),'flattened_osm_count':sum(len(x.get('osm_evidence',[])) for x in payload.get('selected_evidence',[])),'worker_error_type':failure.get('error_type'),'worker_error_message':failure.get('error_message')},'question_publishable':not blocking,'response_published':False,'automatic_repair_attempted':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--run-root',type=Path,required=True);p.add_argument('--aliases',type=Path,required=True);p.add_argument('--schema',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();worker=a.run_root/'worker';raw=worker/'raw-output.json';failure=worker/'failure.json';before={x.name:sha(x) for x in (raw,failure)};doc=validate(json.loads(raw.read_text()),json.loads(a.aliases.read_text()),json.loads(a.schema.read_text()),json.loads(failure.read_text()));doc['artifacts']={'raw_output_sha256':before['raw-output.json'],'failure_sha256':before['failure.json'],'aliases_sha256':sha(a.aliases),'schema_sha256':sha(a.schema)};finalize_public_json_atomic(output_path=a.output,document=doc)
 if before!={x.name:sha(x) for x in (raw,failure)}:raise SystemExit('validador modificó output')
 print(json.dumps({'status':doc['status'],'output_sha256':sha(a.output)},sort_keys=True));return 0 if not doc['blocking_reasons'] else 2
if __name__=='__main__':raise SystemExit(main())
