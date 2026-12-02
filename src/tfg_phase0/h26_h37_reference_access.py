"""Acceso autorizado y fail-closed a referencias development materializadas."""
from __future__ import annotations
import hashlib,json,math,os,uuid
from pathlib import Path
from typing import Any,Mapping
from .crs import wgs84_to_epsg25830
from .f3_inputs import CatalogInput
from .f4_evaluation import assign_reference
DEVELOPMENT_IDS=tuple(f'H{i:02d}' for i in range(26,38));ALLOWED_IDS=('H26','H27','H28','H29','H31','H33','H36','H37')
EXPECTED={'selection.json':'6118ce8b014657eb50c14f631ac34d8df25927e33589ea3a938749707b004f2e','remote-campaign-annotations.frozen.json':'da6ffbd65297fe36812fcd4d9826c836124a5d6998ece2f29e2a7091fdb351ed','h38-h61-container-seal.json':'f6b51f12f7a22c8d9c18e30e6e00f259b88dbdfb0375587b67e556dde63210fd'}
def sha_bytes(value:bytes)->str:return hashlib.sha256(value).hexdigest()
def read_verified_bytes(root:Path)->dict[str,bytes]:
 values={}
 for name,digest in EXPECTED.items():
  path=root/name
  if path.is_symlink() or not path.is_file():raise ValueError(f'fuente materializada inválida: {name}')
  value=path.read_bytes()
  if sha_bytes(value)!=digest:raise ValueError(f'hash materializado divergente: {name}')
  values[name]=value
 return values
def validate_authorization(auth:Mapping[str,Any],root:Path)->None:
 if auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('approved') is not True or auth.get('consumed') is True:raise ValueError('autorización de acceso ausente, pending o consumida')
 if auth.get('allowed_query_ids')!=list(ALLOWED_IDS) or auth.get('development_container_ids')!=list(DEVELOPMENT_IDS):raise ValueError('scope de consultas divergente')
 if auth.get('h38_h61_permitted') is not False or auth.get('metrics_permitted') is not False or auth.get('inference_permitted') is not False:raise ValueError('scope prohibido en autorización')
 if auth.get('materialization_manifest_sha256')!='5ec914a459300b98b34048742ece9f9b642224fa4ad92f28861ee235711640ef':raise ValueError('manifest materializado divergente')
 if auth.get('source_hashes')!=EXPECTED:raise ValueError('hashes autorizados divergentes')
 if Path(auth.get('materialized_root','')).resolve()!=root.resolve():raise ValueError('root materializado divergente')
def _position(row):
 value=row.get('reference_asset',{}).get('position')
 if not isinstance(value,Mapping):raise ValueError('posición de referencia ausente')
 return value
def build_sidecar(*,selection:Mapping[str,Any],campaign:Mapping[str,Any],catalog:CatalogInput,source_hashes:Mapping[str,str])->dict[str,Any]:
 selection_ids=tuple(row.get('query_id') for row in selection.get('references',[]));campaign_ids=tuple(row.get('query_id') for row in campaign.get('observations',[]))
 if selection.get('partition')!='development' or selection.get('query_ids')!=list(DEVELOPMENT_IDS) or selection_ids!=DEVELOPMENT_IDS:raise ValueError('selección no es exactamente H26-H37')
 if campaign.get('partition')!='development' or campaign.get('query_ids')!=list(DEVELOPMENT_IDS) or campaign_ids!=DEVELOPMENT_IDS:raise ValueError('campaña no es exactamente H26-H37')
 if any(38<=int(value[1:])<=61 for value in (*selection_ids,*campaign_ids)):raise ValueError('heldout detectado')
 by_selection={row['query_id']:row for row in selection['references']};by_campaign={row['query_id']:row for row in campaign['observations']};reference_ids=[];records=[]
 for query_id in ALLOWED_IDS:
  selected=by_selection[query_id];row=by_campaign[query_id];reference=row.get('reference_asset',{});position=_position(row);reference_id=reference.get('image_id')
  if not isinstance(reference_id,str) or not reference_id or selected.get('reference',{}).get('image_id')!=reference_id:raise ValueError(f'correspondencia consulta/cámara inválida: {query_id}')
  reference_ids.append(reference_id);lat=position.get('reported_latitude');lon=position.get('reported_longitude')
  if isinstance(lat,bool) or isinstance(lon,bool) or not isinstance(lat,(int,float)) or not isinstance(lon,(int,float)) or not math.isfinite(lat) or not math.isfinite(lon) or not -90<=lat<=90 or not -180<=lon<=180:raise ValueError(f'coordenada inválida: {query_id}')
  if position.get('crs')!='EPSG:4326' or position.get('accuracy_status')!='unknown' or position.get('reported_accuracy_m') is not None or position.get('observer_position_estimate')!='reference_camera_coordinate' or position.get('evaluation_policy')!='approximate_reference_with_sensitivity_analysis':raise ValueError(f'contrato de posición inválido: {query_id}')
  if row.get('lifecycle_status')!='frozen' or row.get('human_review',{}).get('status')!='approved' or row.get('human_review',{}).get('rankings_seen') is not False or row.get('human_review',{}).get('vlm_outputs_seen') is not False or not row.get('freeze',{}).get('canonical_sha256'):raise ValueError(f'freeze/revisión inválidos: {query_id}')
  x,y=wgs84_to_epsg25830(float(lat),float(lon));assignment=assign_reference(float(lat),float(lon),catalog,reported_accuracy_m=None)
  records.append({'query_id':query_id,'mapillary_reference_id':reference_id,'camera_position':{'latitude':float(lat),'longitude':float(lon),'crs':'EPSG:4326'},'evaluation_crs':'EPSG:25830','provenance':{'provider':'Mapillary','coordinate_source':position.get('coordinate_source'),'reference_role':'reference_camera_coordinate','campaign_observation_canonical_sha256':row['freeze']['canonical_sha256']},'source_hashes':dict(source_hashes),'positional_accuracy':{'status':'unknown','reported_accuracy_m':None,'warning':'mapillary_camera_proxy_not_centimetric_not_official_f54'},'validation':{'status':'validated_development_proxy','projected_coordinate_finite':math.isfinite(x) and math.isfinite(y),'catalog_assignment':assignment,'geometry_distance_contract':'point_to_square_epsg25830','center_distance_role':'diagnostic_only','nearest_center_used_as_exact_identity':False}})
 if len(set(reference_ids))!=len(reference_ids):raise ValueError('referencia Mapillary reutilizada entre consultas')
 return {'schema_version':'1.0','contract_version':'three-variants-development-reference-sidecar-v1','status':'VALIDATED_REFERENCE_SIDECAR_NO_METRICS','allowed_query_ids':list(ALLOWED_IDS),'records':records,'controls':{'metrics_computed':False,'rankings_opened':False,'h38_h61_opened':False,'models_executed':False},'limitations':['development_only','mapillary_camera_proxy_unknown_accuracy','not_official_f54']}
def consume_and_publish(*,authorization_path:Path,materialized_root:Path,catalog:CatalogInput,output:Path)->dict[str,Any]:
 auth=json.loads(authorization_path.read_text());validate_authorization(auth,materialized_root);values=read_verified_bytes(materialized_root);selection=json.loads(values['selection.json']);campaign=json.loads(values['remote-campaign-annotations.frozen.json']);seal=json.loads(values['h38-h61-container-seal.json'])
 if seal.get('status')!='sealed_unopened' or seal.get('content_inspected') is not False:raise ValueError('seal H38-H61 inválido')
 sidecar=build_sidecar(selection=selection,campaign=campaign,catalog=catalog,source_hashes=EXPECTED)
 if output.exists():raise ValueError('sidecar ya existe')
 output.parent.mkdir(parents=True,exist_ok=True);temporary=output.with_name(f'.{output.name}.{uuid.uuid4().hex}.tmp');payload=json.dumps(sidecar,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()+b'\n'
 with temporary.open('xb') as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
 os.link(temporary,output);temporary.unlink();fd=os.open(output.parent,os.O_RDONLY);os.fsync(fd);os.close(fd);return sidecar
