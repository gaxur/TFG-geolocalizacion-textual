"""Lector sucesor para selección v1 y remote-mapillary-campaign-v2."""
from __future__ import annotations
import json,math,os,uuid
from pathlib import Path
from typing import Any,Mapping
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.f3_inputs import CatalogInput
from src.tfg_phase0.f4_evaluation import assign_reference
from src.tfg_phase0.h26_h37_reference_access import ALLOWED_IDS,DEVELOPMENT_IDS,EXPECTED,read_verified_bytes
PREDECESSOR_MANIFEST='cd1b8cc4e97a88f34108999446a9905bae6e1334462dd77d702f11c2d9b03f37'
MATERIALIZATION_MANIFEST='5ec914a459300b98b34048742ece9f9b642224fa4ad92f28861ee235711640ef'
def validate_authorization_v2(auth:Mapping[str,Any],root:Path)->None:
 if auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('approved') is not True or auth.get('consumed') is True:raise ValueError('autorización sucesora ausente, pending o consumida')
 if auth.get('authorization_id')!='atlas-three-variants-reference-access-successor-01' or auth.get('predecessor_manifest_sha256')!=PREDECESSOR_MANIFEST or auth.get('predecessor_authorization_consumed') is not True:raise ValueError('linaje sucesor inválido')
 if auth.get('allowed_query_ids')!=list(ALLOWED_IDS) or auth.get('development_container_ids')!=list(DEVELOPMENT_IDS):raise ValueError('scope de IDs divergente')
 if auth.get('h38_h61_permitted') is not False or auth.get('metrics_permitted') is not False or auth.get('inference_permitted') is not False:raise ValueError('scope prohibido')
 if auth.get('materialization_manifest_sha256')!=MATERIALIZATION_MANIFEST or auth.get('source_hashes')!=EXPECTED or Path(auth.get('materialized_root','')).resolve()!=root.resolve():raise ValueError('fuentes sucesoras divergentes')
def _position(row):
 value=row.get('reference_asset',{}).get('position')
 if not isinstance(value,Mapping):raise ValueError('posición obligatoria ausente')
 return value
def build_sidecar_v2(*,selection:Mapping[str,Any],campaign:Mapping[str,Any],catalog:CatalogInput,source_hashes:Mapping[str,str])->dict[str,Any]:
 if selection.get('contract_version')!='h26-h37-isolated-selection-v1' or selection.get('partition')!='development' or selection.get('query_ids')!=list(DEVELOPMENT_IDS):raise ValueError('contrato selección inválido')
 selection_rows=selection.get('references')
 if not isinstance(selection_rows,list) or len(selection_rows)!=12:raise ValueError('selección requiere 12 referencias')
 selection_ids=tuple(row.get('query_id') for row in selection_rows)
 if selection_ids!=DEVELOPMENT_IDS or len(set(selection_ids))!=12:raise ValueError('IDs/orden de selección inválidos')
 if campaign.get('contract_version')!='remote-mapillary-campaign-v2':raise ValueError('contrato campaña inválido')
 observations=campaign.get('observations')
 if not isinstance(observations,list) or len(observations)!=12:raise ValueError('campaña requiere 12 observaciones')
 campaign_ids=tuple(row.get('query_id') for row in observations)
 if campaign_ids!=DEVELOPMENT_IDS or len(set(campaign_ids))!=12 or campaign_ids!=selection_ids:raise ValueError('IDs/orden de campaña inválidos')
 if any(38<=int(qid[1:])<=61 for qid in (*selection_ids,*campaign_ids)):raise ValueError('H38-H61 infiltrado')
 by_selection={row['query_id']:row for row in selection_rows};by_campaign={row['query_id']:row for row in observations};reference_ids=[];records=[]
 for row in observations:
  query_id=row['query_id']
  if row.get('partition')!='development' or row.get('lifecycle_status')!='frozen':raise ValueError(f'partición/lifecycle inválido: {query_id}')
  review=row.get('human_review')
  freeze=row.get('freeze')
  if not isinstance(review,Mapping) or review.get('status')!='approved' or review.get('rankings_seen') is not False or review.get('vlm_outputs_seen') is not False:raise ValueError(f'revisión obligatoria inválida: {query_id}')
  if not isinstance(freeze,Mapping) or not isinstance(freeze.get('canonical_sha256'),str) or len(freeze['canonical_sha256'])!=64 or not freeze.get('frozen_at_utc'):raise ValueError(f'freeze obligatorio inválido: {query_id}')
  reference=row.get('reference_asset')
  if not isinstance(reference,Mapping) or reference.get('role')!='reference_only_not_vlm_input':raise ValueError(f'referencia Mapillary inválida: {query_id}')
  reference_id=reference.get('image_id');selected=by_selection[query_id].get('reference')
  if not isinstance(reference_id,str) or not reference_id or not isinstance(selected,Mapping) or selected.get('image_id')!=reference_id:raise ValueError(f'cámara discordante: {query_id}')
  reference_ids.append(reference_id);position=_position(row);lat=position.get('reported_latitude');lon=position.get('reported_longitude')
  if isinstance(lat,bool) or isinstance(lon,bool) or not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)) or not math.isfinite(lat) or not math.isfinite(lon) or not -90<=lat<=90 or not -180<=lon<=180:raise ValueError(f'coordenada inválida: {query_id}')
  required={'crs':'EPSG:4326','reported_accuracy_m':None,'accuracy_status':'unknown','observer_position_estimate':'reference_camera_coordinate','evaluation_policy':'approximate_reference_with_sensitivity_analysis'}
  if any(position.get(key)!=value for key,value in required.items()) or position.get('coordinate_source') not in {'computed_geometry','geometry'}:raise ValueError(f'contrato posición inválido: {query_id}')
  if query_id not in ALLOWED_IDS:continue
  x,y=wgs84_to_epsg25830(float(lat),float(lon));assignment=assign_reference(float(lat),float(lon),catalog,reported_accuracy_m=None)
  records.append({'query_id':query_id,'mapillary_reference_id':reference_id,'camera_position':{'latitude':float(lat),'longitude':float(lon),'crs':'EPSG:4326'},'evaluation_crs':'EPSG:25830','provenance':{'provider':'Mapillary','coordinate_source':position['coordinate_source'],'reference_role':'reference_camera_coordinate','campaign_observation_canonical_sha256':freeze['canonical_sha256']},'source_hashes':dict(source_hashes),'positional_accuracy':{'status':'unknown','reported_accuracy_m':None,'warning':'mapillary_camera_proxy_not_centimetric_not_official_f54'},'validation':{'status':'validated_development_proxy','projected_coordinate_finite':math.isfinite(x) and math.isfinite(y),'catalog_assignment':assignment,'geometry_distance_contract':'point_to_square_epsg25830','center_distance_role':'diagnostic_only','nearest_center_used_as_exact_identity':False}})
 if len(set(reference_ids))!=12:raise ValueError('referencia Mapillary duplicada en development')
 if [row['query_id'] for row in records]!=list(ALLOWED_IDS):raise ValueError('subconjunto publicable incompleto')
 return {'schema_version':'1.0','contract_version':'three-variants-development-reference-sidecar-v1','status':'VALIDATED_REFERENCE_SIDECAR_NO_METRICS','allowed_query_ids':list(ALLOWED_IDS),'records':records,'controls':{'metrics_computed':False,'rankings_opened':False,'h38_h61_opened':False,'models_executed':False},'limitations':['development_only','mapillary_camera_proxy_unknown_accuracy','not_official_f54']}
def consume_and_publish_v2(*,authorization_path:Path,materialized_root:Path,catalog:CatalogInput,output:Path)->dict[str,Any]:
 auth=json.loads(authorization_path.read_text());validate_authorization_v2(auth,materialized_root);values=read_verified_bytes(materialized_root);selection=json.loads(values['selection.json']);campaign=json.loads(values['remote-campaign-annotations.frozen.json']);seal=json.loads(values['h38-h61-container-seal.json'])
 if seal.get('contract_version')!='h38-h61-unopened-container-seal-v1' or seal.get('status')!='sealed_unopened' or seal.get('content_inspected') is not False:raise ValueError('seal H38-H61 inválido')
 sidecar=build_sidecar_v2(selection=selection,campaign=campaign,catalog=catalog,source_hashes=EXPECTED)
 if output.exists():raise ValueError('sidecar sucesor ya existe')
 output.parent.mkdir(parents=True,exist_ok=True);temporary=output.with_name(f'.{output.name}.{uuid.uuid4().hex}.tmp');payload=json.dumps(sidecar,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()+b'\n'
 with temporary.open('xb') as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
 try:os.link(temporary,output)
 finally:temporary.unlink(missing_ok=True)
 fd=os.open(output.parent,os.O_RDONLY);os.fsync(fd);os.close(fd);return sidecar
