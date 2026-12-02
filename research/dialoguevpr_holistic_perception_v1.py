"""Percepción holística del espacio inmediato del observador para V9d-r4."""
from __future__ import annotations
import hashlib,json
from typing import Any,Mapping,Sequence
from jsonschema import Draft202012Validator
VALUES=('covered_pedestrian_passage','open_air_pedestrian_corridor','enclosed_street_canyon','pedestrian_space_opening_into_square','multi_arm_intersection','linear_street_corridor')
INCOMPATIBILITY={frozenset(('covered_pedestrian_passage','open_air_pedestrian_corridor')):'overhead_enclosure_same_immediate_segment',frozenset(('multi_arm_intersection','linear_street_corridor')):'junction_topology_same_immediate_segment'}
AMBIGUOUS={frozenset(('enclosed_street_canyon','pedestrian_space_opening_into_square')):'street_canyon_can_open_into_square'}
class HolisticPerceptionError(ValueError):pass
def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
def schema():
 observation={'type':'object','additionalProperties':False,'required':['value','status','permanent','perspective_dependency','confidence','scope','coverage','visual_basis_es'],'properties':{'value':{'enum':list(VALUES)},'status':{'enum':['OBSERVED','AMBIGUOUS','NOT_VERIFIABLE']},'permanent':{'type':'boolean'},'perspective_dependency':{'enum':['NONE','CAMERA_DEPENDENT','UNKNOWN']},'confidence':{'enum':['HIGH','MEDIUM','LOW']},'scope':{'const':'observer_space'},'coverage':{'enum':['LOCAL_SPACE_SUFFICIENT','PARTIAL','INSUFFICIENT']},'visual_basis_es':{'type':'string','minLength':4,'maxLength':80}}}
 return {'$schema':'https://json-schema.org/draft/2020-12/schema','type':'object','additionalProperties':False,'required':['observations','limitations_es'],'properties':{'observations':{'type':'array','maxItems':2,'items':observation},'limitations_es':{'type':'array','maxItems':1,'items':{'type':'string','maxLength':80}}}}
def prompt(alias):return f'''Analiza solo la fotografía {alias} y clasifica configuraciones holísticas del espacio transitable inmediato donde está la cámara (observer_space). Máximo 2 observaciones JSON.
Valores permitidos: covered_pedestrian_passage, open_air_pedestrian_corridor, enclosed_street_canyon, pedestrian_space_opening_into_square, multi_arm_intersection, linear_street_corridor.
covered/open_air describe si el tramo inmediato está estructuralmente cubierto o al aire libre. multi_arm/linear describe si el espacio inmediato es una intersección con varios brazos positivamente visibles o un corredor lineal; no infieras ramas ausentes. enclosed/opening describe morfología positiva, pero puede coexistir en transiciones.
Cada observación exige value,status,permanent,perspective_dependency,confidence,scope=observer_space,coverage y visual_basis_es. OBSERVED solo con evidencia positiva directa. LOCAL_SPACE_SUFFICIENT solo si el encuadre permite clasificar el mismo tramo inmediato. No uses ausencia, fondo lejano, izquierda/derecha, personas, vehículos, comercios, carteles, luz o clima. No menciones candidato, rank, score, OSM, coordenadas, GT u otras fotos. JSON completo, máximo una limitación.'''
def validate(payload:Mapping[str,Any],alias:str):
 errors=list(Draft202012Validator(schema()).iter_errors(payload))
 if errors:raise HolisticPerceptionError('schema:'+errors[0].message)
 seen=set();rows=[]
 for row in payload['observations']:
  if row['value'] in seen:raise HolisticPerceptionError('duplicate_value')
  seen.add(row['value']);eligible=row['status']=='OBSERVED' and row['permanent'] and row['perspective_dependency']=='NONE' and row['confidence'] in {'HIGH','MEDIUM'} and row['coverage']=='LOCAL_SPACE_SUFFICIENT'
  rows.append({**dict(row),'image_alias':alias,'eligible_positive':eligible})
 return {'schema_version':'1.0','contract_version':'dialoguevpr-holistic-perception-v1','image_alias':alias,'observations':rows,'limitations_es':list(payload['limitations_es']),'perception_id':'holistic-perception-sha256-'+hashlib.sha256(canonical({'alias':alias,'payload':payload})).hexdigest()}
def compare(*,left:Mapping[str,Any],right:Mapping[str,Any]):
 a=[x for x in left['observations'] if x['eligible_positive']];b=[x for x in right['observations'] if x['eligible_positive']];admitted=[];rejected=[]
 for x in a:
  for y in b:
   pair=frozenset((x['value'],y['value']))
   if len(pair)<2:rejected.append({'values':sorted(pair),'reason':'identical_value'})
   elif pair in INCOMPATIBILITY:admitted.append({'values_A':[x['value']],'values_B':[y['value']],'scope':'observer_space','incompatibility_reason':INCOMPATIBILITY[pair],'evidence_A':x,'evidence_B':y})
   else:rejected.append({'values':sorted(pair),'reason':AMBIGUOUS.get(pair,'cross_configuration_can_coexist')})
 return {'schema_version':'1.0','contract_version':'dialoguevpr-holistic-contrast-review-v1','admitted':admitted,'rejected':rejected,'coverage_positive_both_sides':bool(a and b),'ground_truth_used':False}
