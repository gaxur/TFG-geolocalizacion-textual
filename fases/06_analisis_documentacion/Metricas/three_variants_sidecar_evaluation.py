"""Frontera sidecar-native para evaluación geográfica autorizada."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any,Mapping
from jsonschema import Draft202012Validator
ALLOWED_IDS=('H26','H27','H28','H29','H31','H33','H36','H37')
EXECUTION_SHA='17d92b63f76bb361a64317c58f57382e9563583a9f1b31575b0ee06129f62e63';SIDECAR_SHA='50c1c7d6ddc57b11f95771e9bd89e781ade9bfd1387fc9a2f8f7aa767e974c65';SIDECAR_MANIFEST_SHA='f9924e70995ef623df0a1eed8f40c15853028ff5376cec7a15d89afa0bbade3e';SCHEMA_SHA='0b968ba721278b21886a81fc967f17e336dfe1e62bd4a6d1365a34cd47a4f712'
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def validate_sidecar_files(*,references:Path,manifest:Path,schema:Path)->dict[str,Any]:
 if sha(references)!=SIDECAR_SHA or sha(manifest)!=SIDECAR_MANIFEST_SHA or sha(schema)!=SCHEMA_SHA:raise ValueError('hash sidecar/manifest/schema divergente')
 metadata=json.loads(manifest.read_text())
 if metadata.get('status')!='THREE_VARIANTS_THREE_LENGTHS_REFERENCE_SIDECAR_MATERIALIZED_PENDING_GEOGRAPHIC_EVALUATION_AUTHORIZATION' or metadata.get('sidecar_sha256')!=SIDECAR_SHA or metadata.get('published_query_ids')!=list(ALLOWED_IDS):raise ValueError('manifest sidecar incompatible')
 if metadata.get('controls')!={'coordinates_printed':False,'h38_h61_opened':False,'metrics_computed':False,'models_executed':False,'rankings_opened':False}:raise ValueError('controles sidecar incompatibles')
 return {'references_sha256':SIDECAR_SHA,'manifest_sha256':SIDECAR_MANIFEST_SHA,'schema_sha256':SCHEMA_SHA,'records_declared':8,'references_deserialized':False}
def validate_authorization(auth:Mapping[str,Any])->None:
 if auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('approved') is not True or auth.get('consumed') is True:raise ValueError('autorización geográfica ausente, pending o consumida')
 expected={'execution_manifest_sha256':EXECUTION_SHA,'reference_sidecar_sha256':SIDECAR_SHA,'reference_sidecar_manifest_sha256':SIDECAR_MANIFEST_SHA,'sidecar_schema_sha256':SCHEMA_SHA,'allowed_query_ids':list(ALLOWED_IDS),'h38_h61_permitted':False,'inference_permitted':False}
 if any(auth.get(k)!=v for k,v in expected.items()):raise ValueError('scope/hash autorización divergente')
 if auth.get('metrics_permitted') is not True or auth.get('models_permitted') is not False:raise ValueError('permisos evaluación incompatibles')
def load_authorized_sidecar(*,authorization:Path,references:Path,manifest:Path,schema:Path)->dict[str,Mapping[str,Any]]:
 auth=json.loads(authorization.read_text());validate_authorization(auth);validate_sidecar_files(references=references,manifest=manifest,schema=schema);document=json.loads(references.read_text());schema_doc=json.loads(schema.read_text());Draft202012Validator(schema_doc).validate(document)
 records=document['records'];ids=[x['query_id'] for x in records]
 if ids!=list(ALLOWED_IDS) or len({x['mapillary_reference_id'] for x in records})!=8:raise ValueError('IDs/referencias sidecar incompatibles')
 if any(38<=int(value[1:])<=61 for value in ids):raise ValueError('H38-H61 infiltrado')
 by={x['query_id']:x for x in records}
 h31=by['H31']['validation']['catalog_assignment']
 if h31.get('status')!='outside_catalog_coverage' or h31.get('candidate_id') is not None:raise ValueError('contrato H31 divergente')
 return by
