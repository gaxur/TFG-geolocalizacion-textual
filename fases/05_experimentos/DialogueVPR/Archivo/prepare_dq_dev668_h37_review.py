#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json,shutil
from pathlib import Path
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def main():
 p=argparse.ArgumentParser();p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('output review H37 preexistente')
 specs=[('VIEW-A','164032475645528','f4b126b126b9bf14d37862bc9c93726b12f67154ec459798881364c92b001862'),('VIEW-B','1103156960095151','8f68c78817a4074ce52ed006a3fedaf662812c17095d12c6fd7a8c577821eae7')];media=a.output_root/'blind/media';media.mkdir(parents=True)
 blind=[]
 for alias,image_id,digest in specs:
  source=a.cache_root/'images'/f'{image_id}.jpg'
  if not source.is_file() or sha(source)!=digest:raise SystemExit(f'asset {alias} divergente')
  target=media/f'{alias}.jpg';shutil.copyfile(source,target)
  if sha(target)!=digest:raise SystemExit(f'copia {alias} divergente')
  blind.append({'view_alias':alias,'logical_path':f'media/{alias}.jpg','sha256':digest})
 instructions={'schema_version':'1.0','contract_version':'blind-two-view-semantic-review-v1','status':'PENDING_HUMAN_PIXEL_REVIEW','views':blind,'contents':['pixels','instructions','review_fields'],'instructions':['Inspecciona ambas vistas sin consultar contexto externo.','Registra solo diferencias positivamente visibles y permanentes.','No infieras ausencia desde un encuadre parcial.','Para cada diferencia indica referente espacial, observabilidad, perspectiva, coexistencia e incertidumbre.','Una diferencia solo es potencialmente discriminativa si ambos lados tienen evidencia positiva del mismo referente y no pueden coexistir razonablemente.'],'difference_fields':['evidence_A_es','evidence_B_es','same_referent_es','permanent_A','permanent_B','observable_A','observable_B','perspective_safe','may_coexist','uncertainty_es','potentially_discriminative']};write(a.output_root/'blind/package.json',instructions)
 template={'schema_version':'1.0','contract_version':'dq-dev668-h37-human-review-response-v1','reviewer':None,'reviewed_at_utc':None,'technical_adequacy':{'VIEW-A':None,'VIEW-B':None},'observed_permanent_features':{'VIEW-A':[],'VIEW-B':[]},'candidate_differences':[],'overall_decision':None,'decision_values':['A_CLEAR_PERMANENT_DIFFERENCE','B_NO_SUFFICIENT_DIFFERENCE','C_INSUFFICIENT_TO_DECIDE'],'notes_es':None};write(a.output_root/'blind/review.template.json',template)
 private={'schema_version':'1.0','contract_version':'dq-dev668-h37-private-lineage-v1','query_id':'H37','mappings':{'VIEW-A':{'candidate_rank':1,'candidate_id':'MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0016_C0014','image_id':'164032475645528','image_sha256':specs[0][2],'d112_geometry':'supported'},'VIEW-B':{'candidate_rank':2,'candidate_id':'MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0015_C0015','image_id':'1103156960095151','image_sha256':specs[1][2],'d112_geometry':'limited'}},'d111_phase1_sha256':'f8f76c68090b5dcc295b803817bafb05b0b4e760b444b98a5432cdd86827eb84','d111_phase2_sha256':'6430e0433a6eb69708b595774ad885d77b8c48d3a0866566b99e49729db9e86f','d112_sha256':'0f8d01f6585e8dbddb1cfde61d3d904250704bf20899e3a263e76dbac1e09116','ground_truth_used':False};write(a.output_root/'private-lineage.json',private)
 report={'schema_version':'1.0','contract_version':'dq-dev668-h37-review-preparation-v1','status':'PENDING_HUMAN_PIXEL_REVIEW','recommendation':'C_INSUFFICIENT_TO_DECIDE_WITHOUT_HUMAN_PIXEL_REVIEW','blind_package_sha256':sha(a.output_root/'blind/package.json'),'review_template_sha256':sha(a.output_root/'blind/review.template.json'),'private_lineage_sha256':sha(a.output_root/'private-lineage.json'),'image_hashes':{x['view_alias']:x['sha256'] for x in blind},'gpu_used':False,'ground_truth_used':False};write(a.output_root/'manifest.json',report);print(json.dumps({'status':report['status'],'sha256':sha(a.output_root/'manifest.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
