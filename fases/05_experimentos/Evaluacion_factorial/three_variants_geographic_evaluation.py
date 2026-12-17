"""Métricas puras y acceso post-freeze autorizado para la matriz geográfica."""
from __future__ import annotations
import hashlib,json,math,statistics
from pathlib import Path
from typing import Any,Mapping,Sequence
from src.tfg_phase0.crs import wgs84_to_epsg25830
from src.tfg_phase0.f3_inputs import CatalogInput
from src.tfg_phase0.f4_evaluation import assign_reference
ALLOWED_QUERY_IDS=('H26','H27','H28','H29','H31','H33','H36','H37');KS=(1,5,10);THRESHOLDS=(25.0,50.0,100.0)
def sha(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()
def _finite(value,name):
 if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):raise ValueError(f'{name} no finito')
 return float(value)
def validate_ranking(ranking:Mapping[str,Any])->list[Mapping[str,Any]]:
 rows=ranking.get('results',[])
 if len(rows)!=253 or [x.get('rank') for x in rows]!=list(range(1,254)) or len({x.get('candidate_id') for x in rows})!=253:raise ValueError('ranking no exhaustivo de 253')
 scores=[_finite(x.get('cosine_similarity'),'score') for x in rows]
 if any(scores[i]<scores[i+1] for i in range(252)):raise ValueError('scores no decrecientes')
 return rows
def point_to_square_distance_m(reference_xy:tuple[float,float],candidate,cell_size_m:float)->float:
 half=cell_size_m/2;dx=max(abs(reference_xy[0]-candidate.center_easting_m)-half,0.0);dy=max(abs(reference_xy[1]-candidate.center_northing_m)-half,0.0);return math.hypot(dx,dy)
def point_to_center_distance_m(reference_xy:tuple[float,float],candidate)->float:return math.hypot(reference_xy[0]-candidate.center_easting_m,reference_xy[1]-candidate.center_northing_m)
def evaluate_ranking(*,ranking:Mapping[str,Any],latitude:float,longitude:float,catalog:CatalogInput,assignment:Mapping[str,Any]|None=None)->dict[str,Any]:
 rows=validate_ranking(ranking);by_id={x.candidate_id:x for x in catalog.candidates};rank_ids=[x['candidate_id'] for x in rows]
 if set(rank_ids)!=set(by_id):raise ValueError('universo ranking/catálogo divergente')
 lat=_finite(latitude,'latitude');lon=_finite(longitude,'longitude')
 if not -90<=lat<=90 or not -180<=lon<=180:raise ValueError('referencia fuera de rango')
 assignment=dict(assignment or assign_reference(lat,lon,catalog,reported_accuracy_m=None));reference_xy=wgs84_to_epsg25830(lat,lon);geometry=[point_to_square_distance_m(reference_xy,by_id[x],catalog.cell_size_m) for x in rank_ids];centers=[point_to_center_distance_m(reference_xy,by_id[x]) for x in rank_ids]
 exact_id=assignment.get('candidate_id') if assignment.get('status')=='assigned' else None;exact_rank=rank_ids.index(exact_id)+1 if exact_id in rank_ids else None
 if exact_id is not None and exact_rank is None:raise ValueError('candidato exacto no aparece en ranking exhaustivo')
 return {'assignment':assignment,'exact_identity_defined':exact_id is not None,'exact_candidate_id':exact_id,'exact_rank':exact_rank,'recall_at_k':{str(k):(exact_rank<=k if exact_rank is not None else None) for k in KS},'reciprocal_rank':(1/exact_rank if exact_rank is not None else None),'geometry_distance_m':{'top1':geometry[0],'minimum_top10':min(geometry[:10])},'center_distance_m_diagnostic':{'top1':centers[0],'minimum_top10':min(centers[:10])},'geo_recall_at_k':{str(k):{str(int(t)):min(geometry[:k])<=t for t in THRESHOLDS} for k in KS},'nearest_geometry_candidate':{'candidate_id':rank_ids[min(range(len(geometry)),key=geometry.__getitem__)],'rank':min(range(len(geometry)),key=geometry.__getitem__)+1,'distance_m':min(geometry)},'distance_contract':'EPSG:25830_reference_point_to_candidate_square_primary_center_diagnostic'}
def jaccard_at_k(left:Mapping[str,Any],right:Mapping[str,Any],k:int=10)->float:
 if k<1:raise ValueError('k inválido')
 a={x['candidate_id'] for x in validate_ranking(left)[:k]};b={x['candidate_id'] for x in validate_ranking(right)[:k]};return len(a&b)/len(a|b)
def paired_binary(left:bool|None,right:bool|None)->str:
 if left is None or right is None:return 'not_available'
 if not left and right:return 'failure_to_hit'
 if left and not right:return 'hit_to_failure'
 return 'unchanged'
def paired_numeric(left:float|None,right:float|None,tolerance:float=1e-9)->str:
 if left is None or right is None:return 'not_available'
 delta=right-left
 if delta < -tolerance:return 'improved'
 if delta > tolerance:return 'degraded'
 return 'unchanged'
def numeric_summary(values:Sequence[float])->dict[str,Any]:
 values=list(values)
 return {'count':len(values),'mean':statistics.fmean(values) if values else None,'median':statistics.median(values) if values else None,'minimum':min(values) if values else None,'maximum':max(values) if values else None}
def stage_pairs(tasks:Sequence[Mapping[str,Any]])->list[tuple[str,str]]:
 by={row['task_id']:row for row in tasks};pairs=[]
 for row in tasks:
  for dependency in row.get('dependencies',[]):
   if dependency not in by:raise ValueError('dependencia ausente')
   prior=by[dependency]
   if any(prior[key]!=row[key] for key in ('query_id','length','arm')) or int(row['stage'][1:])!=int(prior['stage'][1:])+1:raise ValueError('transición de etapa incompatible')
   pairs.append((dependency,row['task_id']))
 return pairs
def load_authorized_development_references(*,authorization_path:Path,campaign_path:Path,selection_path:Path)->dict[str,Mapping[str,Any]]:
 authorization=json.loads(authorization_path.read_text())
 expected_scope=list(ALLOWED_QUERY_IDS)
 if authorization.get('status')!='OPERATOR_AUTHORIZED' or authorization.get('approved') is not True or authorization.get('consumed') is True:raise ValueError('autorización GT ausente, pending o consumida')
 if authorization.get('allowed_query_ids')!=expected_scope or authorization.get('h38_h61_permitted') is not False or authorization.get('inference_permitted') is not False:raise ValueError('scope GT incompatible')
 if authorization.get('campaign_sha256')!=sha(campaign_path) or authorization.get('selection_sha256')!=sha(selection_path):raise ValueError('hash GT/campaña divergente')
 campaign=json.loads(campaign_path.read_text());selection=json.loads(selection_path.read_text())
 expected_development=[f'H{i:02d}' for i in range(26,38)]
 if campaign.get('partition')!='development' or campaign.get('query_ids')!=expected_development or selection.get('partition')!='development' or selection.get('query_ids')!=expected_development:raise ValueError('paquete no aislado a H26-H37')
 if 'other_partition_records' not in campaign.get('forbidden_content',[]) or selection.get('protocol',{}).get('reserved_records_parsed') is not False:raise ValueError('sellado H38-H61 no demostrado')
 observations={row.get('query_id'):row for row in campaign.get('observations',[])}
 if list(observations)!=expected_development:raise ValueError('observaciones development incompletas/desordenadas')
 output={}
 for query_id in ALLOWED_QUERY_IDS:
  row=observations[query_id];position=row.get('reference_asset',{}).get('position',{})
  if row.get('partition')!='development' or position.get('crs')!='EPSG:4326' or position.get('observer_position_estimate')!='reference_camera_coordinate' or position.get('evaluation_policy')!='approximate_reference_with_sensitivity_analysis' or position.get('accuracy_status')!='unknown':raise ValueError(f'contrato Mapillary inválido: {query_id}')
  output[query_id]={'query_id':query_id,'latitude':position['reported_latitude'],'longitude':position['reported_longitude'],'reference_kind':'mapillary_camera_proxy_unknown_accuracy','coordinate_source':position['coordinate_source'],'official_f54':False}
 return output
