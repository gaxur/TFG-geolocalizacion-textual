#!/usr/bin/env python3
"""Materializa autorización independiente D115.2 desde request D115.1 inmutable."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser=argparse.ArgumentParser();parser.add_argument('--request',type=Path,required=True);parser.add_argument('--fixture',type=Path,required=True);parser.add_argument('--semantic-preflight',type=Path,required=True);parser.add_argument('--cache-preflight',type=Path,required=True);parser.add_argument('--worker',type=Path,required=True);parser.add_argument('--wrapper',type=Path,required=True);parser.add_argument('--supervisor',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if args.output.exists():raise ValueError('autorización D115.2 ya existe')
    root=Path(__file__).resolve().parents[4];request=json.loads(args.request.read_text());fixture=json.loads(args.fixture.read_text());preflight=json.loads(args.semantic_preflight.read_text())
    if request['status']!='pending_explicit_authorization' or request['approved'] or request['gpu_authorized']:raise ValueError('request D115.1 no permanece pendiente')
    identity=request['identity'];paths={'fixture_sha256':args.fixture,'semantic_policy_sha256':root/'config/d1151_semantic_evaluators_policy.json','relevance_schema_sha256':root/'schemas/d115_stable_relevance_observation.schema.json','suitability_schema_sha256':root/'schemas/d1151_visual_suitability_observation.schema.json','association_context_schema_sha256':root/'schemas/d1151_association_context.schema.json','association_prediction_schema_sha256':root/'schemas/d1151_association_prediction.schema.json','contract_sha256':root/'research/semantic_visual_contracts_d1151.py','worker_core_sha256':root/'research/semantic_visual_worker_d1151.py','gpu_worker_sha256':args.worker,'wrapper_sha256':args.wrapper}
    if any(identity[key]!=sha(path) for key,path in paths.items()) or identity['d1151_contract_preflight_sha256']!=sha(args.semantic_preflight) or identity['d1144_cache_preflight_sha256']!=sha(args.cache_preflight):raise ValueError('identidad D115.1 incompatible')
    if preflight['preflight_id']!=identity['d1151_contract_preflight_id'] or fixture['view_count']!=50 or fixture['strict_interior_count']!=27 or any(fixture['privacy'].values()):raise ValueError('preflight/fixture D115.1 incompatible')
    components={'request_sha256':sha(args.request),'fixture_sha256':sha(args.fixture),'policy_sha256':sha(root/'config/d1151_semantic_evaluators_policy.json'),'relevance_schema_sha256':sha(root/'schemas/d115_stable_relevance_observation.schema.json'),'suitability_schema_sha256':sha(root/'schemas/d1151_visual_suitability_observation.schema.json'),'association_context_schema_sha256':sha(root/'schemas/d1151_association_context.schema.json'),'association_prediction_schema_sha256':sha(root/'schemas/d1151_association_prediction.schema.json'),'contract_sha256':sha(root/'research/semantic_visual_contracts_d1151.py'),'worker_core_sha256':sha(root/'research/semantic_visual_worker_d1151.py'),'worker_sha256':sha(args.worker),'wrapper_sha256':sha(args.wrapper),'supervisor_sha256':sha(args.supervisor),'semantic_preflight_sha256':sha(args.semantic_preflight),'cache_preflight_sha256':sha(args.cache_preflight),'relevance_prompt_sha256':identity['relevance_prompt_sha256'],'suitability_prompt_sha256':identity['suitability_prompt_sha256']}
    auth={'schema_version':'1.0','contract_version':'d1152-semantic-gpu-authorization-v1','authorization_id':'','status':'OPERATOR_AUTHORIZED','approved':True,'gpu_authorized':True,'authorization_origin':'explicit_user_message_d1152_77_inferences','request_sha256':sha(args.request),'request_remains_unmodified_pending':True,'components':components,'model':{'model_id':identity['model_id'],'revision':identity['revision'],'dtype':'bfloat16','attention':'sdpa','local_files_only':True},'limits':{'maximum_model_loads':1,'maximum_inferences':77,'retries':0,'maximum_new_tokens':96},'constraints':request['constraints'],'output_root_must_not_exist':True}
    auth['authorization_id']='d1152-authorization-sha256-'+hashlib.sha256(canonical({key:value for key,value in auth.items() if key!='authorization_id'})).hexdigest();args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_bytes(canonical(auth)+b'\n');print(json.dumps({'authorization_id':auth['authorization_id'],'authorization_sha256':sha(args.output)},sort_keys=True));return 0


if __name__=='__main__':raise SystemExit(main())
