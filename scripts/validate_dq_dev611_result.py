#!/usr/bin/env python3
"""Auditoría final DQ-DEV.6.11; clasifica sin reparar ni materializar."""
from __future__ import annotations
import argparse,hashlib,json,re,sys
from pathlib import Path
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_visual_grounding_v3 import validate_and_adapt_v3
from research.dialoguevpr_visual_materialization_v4 import validate_text_integrity
from research.dialoguevpr_visual_semantic_v2 import VisualSemanticValidationError,validate_natural_language_fields
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate(raw,failure,aliases,schema):
 payload=json.loads(raw['raw_output']);schema_errors=list(Draft202012Validator(schema).iter_errors(payload));semantic=[]
 try:validate_natural_language_fields(payload,aliases)
 except VisualSemanticValidationError as error:semantic=list(error.reasons)
 rows=payload.get('selected_evidence',[]);candidates=[x.get('candidate') for x in rows];images=[x.get('image') for x in rows];osm=[ref for x in rows for ref in x.get('osm_evidence',[])];grounding=len(rows)==2 and len(set(candidates))==2 and len(set(images))==2 and len(osm)==len(set(osm)) and all(x.get('image') in aliases['candidate_images'].get(x.get('candidate'),[]) and all(aliases['osm_descriptions'].get(ref,{}).get('candidate_alias')==x.get('candidate') for ref in x.get('osm_evidence',[])) for x in rows)
 text=True
 try:validate_text_integrity(payload)
 except Exception:text=False
 question=payload.get('question','');scope=payload.get('question_scope');qtype=payload.get('question_type');relation=payload.get('relation_candidate');spatial=bool(re.search(r'\b(frente a|enfrente de|detrás de|delante de|al lado de|junto a|entre|al otro lado de)\b',question,re.I));presence=bool(re.match(r'^¿?(hay|ves|puedes ver|puedes observar|observas)\b',question,re.I));comparative=bool(re.search(r'\s+o\s+',question,re.I));neutral=any(x in question.casefold() for x in ('ambas','ninguna','ninguno','no puedes','no puedo','no lo sabes'));scope_ok=(scope=='single_candidate_observation' and relation is None and not spatial) or (scope=='alternative_comparison' and relation is None and comparative and neutral and not spatial) or (scope=='within_candidate_spatial_relation' and relation in {x['candidate'] for x in payload.get('selected_evidence',[])} and spatial and qtype=='spatial_relation');type_ok=not presence or spatial or qtype=='object_presence';checks={'json_schema_v5':not schema_errors,'nested_grounding_v3':grounding,'text_integrity':text,'natural_language_no_leaks':not semantic,'question_type_consistent':type_ok,'scope_semantics_consistent':scope_ok,'comparison_neutral_when_applicable':scope!='alternative_comparison' or (comparative and neutral),'relation_candidate_consistent':(scope=='within_candidate_spatial_relation')==(relation is not None),'raw_preserved':failure.get('raw_output_preserved') is True,'no_repair':raw.get('automatic_repair_attempted') is False,'stop_token_below_budget':raw.get('termination_reason')=='stop_token' and raw.get('output_tokens',0)<raw.get('maximum_new_tokens',0)};blocking=[k for k,v in checks.items() if not v]
 return {'schema_version':'1.0','contract_version':'dq-dev611-result-validation-v1','status':'REJECTED_POLICY_FREEZE_RECOMMENDED' if blocking else 'ASK_READY_FOR_HUMAN_REVIEW','checks':checks,'blocking_reasons':blocking,'observations':{'action':payload.get('action'),'question_exact_raw':question,'question_type':qtype,'question_scope':scope,'relation_candidate':relation,'selected_evidence':payload.get('selected_evidence'),'justification':payload.get('justification'),'semantic_reasons':semantic,'spatial_expression':spatial,'presence_form':presence,'explicit_comparison':comparative,'neutral_answer_explicit':neutral,'worker_error_type':failure.get('error_type'),'worker_semantic_reasons':failure.get('semantic_reasons')},'question_publishable':not blocking,'automatic_repair_attempted':False,'h26_further_automatic_adjustment_recommended':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--run-root',type=Path,required=True);p.add_argument('--aliases',type=Path,required=True);p.add_argument('--schema',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();w=a.run_root/'worker';raw=w/'raw-output.json';failure=w/'failure.json';before={x.name:sha(x) for x in (raw,failure)};doc=validate(json.loads(raw.read_text()),json.loads(failure.read_text()),json.loads(a.aliases.read_text()),json.loads(a.schema.read_text()));doc['artifacts']={'raw_output_sha256':before['raw-output.json'],'failure_sha256':before['failure.json'],'aliases_sha256':sha(a.aliases),'schema_sha256':sha(a.schema)};finalize_public_json_atomic(output_path=a.output,document=doc)
 if before!={x.name:sha(x) for x in (raw,failure)}:raise SystemExit('validador modificó output')
 print(json.dumps({'status':doc['status'],'output_sha256':sha(a.output)},sort_keys=True));return 0 if not doc['blocking_reasons'] else 2
if __name__=='__main__':raise SystemExit(main())
