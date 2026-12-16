#!/usr/bin/env python3
"""Audita H37 y genera perspectivas ciegas desde panoramas confirmados."""
from __future__ import annotations
import argparse,hashlib,json,shutil
from pathlib import Path
from PIL import Image
from importlib import import_module

equirectangular_projection_v1 = import_module("fases.03_catalogo.Mapillary.research.equirectangular_projection_v1")
ALGORITHM_ID = equirectangular_projection_v1.ALGORITHM_ID
project_rectilinear = equirectangular_projection_v1.project_rectilinear
provenance = equirectangular_projection_v1.provenance
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
IDS={'VIEW-A':('164032475645528','f4b126b126b9bf14d37862bc9c93726b12f67154ec459798881364c92b001862'),'VIEW-B':('1103156960095151','8f68c78817a4074ce52ed006a3fedaf662812c17095d12c6fd7a8c577821eae7')}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def main():
 p=argparse.ArgumentParser();p.add_argument('--blind-root',type=Path,required=True);p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('output DQ-DEV.6.70 preexistente')
 inventory=json.loads(a.inventory.read_text());by_id={x['image_id']:x for x in inventory['images']};private=[];blind_views=[];media=a.output_root/'blind/media';media.mkdir(parents=True)
 for view_alias,(image_id,expected_sha) in IDS.items():
  original=a.blind_root/'media'/f'{view_alias}.jpg';cache=a.cache_root/'images'/f'{image_id}.jpg';meta=json.loads((a.cache_root/'metadata'/f'{image_id}.json').read_text());inv=by_id[image_id]
  if sha(original)!=expected_sha or sha(cache)!=expected_sha or inv.get('camera_type')!='equirectangular' or [inv.get('width_px'),inv.get('height_px')]!=[5660,2830] or meta.get('downloaded_resolution')!=[1024,512]:raise SystemExit(f'evidencia panorámica incompatible: {view_alias}')
  with Image.open(original) as image:
   image.load();embedded={'format':image.format,'mode':image.mode,'resolution':[image.width,image.height],'exif_entry_count':len(image.getexif()),'jfif_version':list(image.info.get('jfif_version',())),'progressive':bool(image.info.get('progressive'))}
   if image.size!=(1024,512):raise SystemExit(f'resolución original incompatible: {view_alias}')
   original_target=media/f'{view_alias}-ORIGINAL.jpg';shutil.copyfile(original,original_target);derived=[]
   for yaw in (0,90,180,270):
    output=project_rectilinear(image,yaw_deg=yaw,pitch_deg=0,roll_deg=0,horizontal_fov_deg=90,output_width=1024,output_height=1024);name=f'{view_alias}-YAW-{yaw:03d}.jpg';path=media/name;output.save(path,format='JPEG',quality=95,subsampling=0,optimize=False,progressive=False);derived.append({'view_alias':f'{view_alias}-YAW-{yaw:03d}','logical_path':f'media/{name}','sha256':sha(path),'parameters':provenance(yaw_deg=yaw,pitch_deg=0,roll_deg=0,horizontal_fov_deg=90,output_width=1024,output_height=1024)})
  blind_views.append({'view_alias':view_alias,'original':{'logical_path':f'media/{view_alias}-ORIGINAL.jpg','sha256':expected_sha,'resolution':[1024,512]},'perspectives':derived})
  private.append({'view_alias':view_alias,'image_id':image_id,'original_sha256':expected_sha,'source_resolution':[inv['width_px'],inv['height_px']],'downloaded_resolution':meta['downloaded_resolution'],'camera_type':inv['camera_type'],'inventory_source_sha256':sha(a.inventory),'metadata_source_sha256':sha(a.cache_root/'metadata'/f'{image_id}.json'),'embedded_metadata':embedded,'classification':'A_EQUIRECTANGULAR_360_CONFIRMED','evidence':['mapillary_inventory_camera_type_equirectangular','source_resolution_2_to_1','downloaded_thumbnail_2_to_1'],'aspect_ratio_alone_sufficient':False,'acquisition':'official_thumb_1024_url_cached_bytes_no_tfg_content_edit'})
 blind={'schema_version':'1.0','contract_version':'dq-dev670-blind-perspective-comparison-v1','status':'PENDING_HUMAN_COMPARISON','contents':['original_pixels','derived_pixels','projection_parameters','review_fields'],'views':blind_views,'common_parameters':{'algorithm_id':ALGORITHM_ID,'yaw_degrees':[0,90,180,270],'pitch_deg':0,'roll_deg':0,'horizontal_fov_deg':90,'output_resolution':[1024,1024],'interpolation':'bilinear_horizontal_wrap_vertical_clamp'},'instructions':['Compara original y perspectivas sin consultar contexto externo.','La orientación no implica dirección del usuario ni favorece un candidato.','Registra distorsión, detalle visible, pérdida de contexto y comparabilidad.','No conviertas esta revisión exploratoria en anotación aprobada.']};write(a.output_root/'blind/package.json',blind)
 private_doc={'schema_version':'1.0','contract_version':'dq-dev670-private-panorama-lineage-v1','records':private,'algorithm_source_sha256':sha(Path(__file__).resolve().parents[4]/'fases/03_catalogo/Mapillary/research/equirectangular_projection_v1.py'),'ground_truth_used':False};write(a.output_root/'private-lineage.json',private_doc)
 review={'schema_version':'1.0','contract_version':'dq-dev670-perspective-review-template-v1','reviewer':None,'reviewed_at_utc':None,'per_view':{x:{'preferred_yaws':[],'original_distortion':None,'perspective_improves_detail':None,'lost_relevant_context':None,'notes_es':None} for x in IDS},'cross_candidate_comparability':None,'recommended_for_future_experiment':None,'notes_es':None,'automatic_promotion':False};write(a.output_root/'blind/review.template.json',review)
 manifest={'schema_version':'1.0','contract_version':'dq-dev670-h37-perspective-preparation-v1','status':'PERSPECTIVES_GENERATED_PENDING_HUMAN_REVIEW','classification':{'VIEW-A':'A_EQUIRECTANGULAR_360_CONFIRMED','VIEW-B':'A_EQUIRECTANGULAR_360_CONFIRMED'},'blind_package_sha256':sha(a.output_root/'blind/package.json'),'private_lineage_sha256':sha(a.output_root/'private-lineage.json'),'review_template_sha256':sha(a.output_root/'blind/review.template.json'),'derived_count':8,'originals_modified':False,'gpu_used':False,'ground_truth_used':False};write(a.output_root/'manifest.json',manifest);print(json.dumps({'status':manifest['status'],'sha256':sha(a.output_root/'manifest.json'),'derived':8},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
