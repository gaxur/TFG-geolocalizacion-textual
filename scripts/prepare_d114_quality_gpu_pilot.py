#!/usr/bin/env python3
"""Prepara fixture ciega y autorización derivada D114; no carga modelos."""
from __future__ import annotations
import argparse,hashlib,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes,finalize_json_atomic
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(canonical_bytes(value)).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--request',type=Path,required=True);p.add_argument('--package-root',type=Path,required=True);p.add_argument('--worker',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output root D114 existe')
 request=json.loads(a.request.read_text());package=json.loads((a.package_root/'package.json').read_text());request_sha=sha(a.request)
 if request_sha!='65279f7c3e445a20e366858e39c8d6b2b5430146234d2885e6aab385c9bcacbe' or request['generation']['maximum_inferences']!=12 or request['generation']['retries']!=0:raise ValueError('request D114 inesperada')
 rows=[]
 for candidate in package['candidates']:
  for view in candidate['views']:rows.append({'view_ref':view['view_ref'],'image_sha256':view['sha256'],'size_bytes':view['size_bytes'],'source':a.package_root/'phase-2-geometry'/view['path']})
 rows.sort(key=lambda row:hashlib.sha256(row['view_ref'].encode()).hexdigest());rows=rows[:12];media=a.output_root/'media';media.mkdir(parents=True)
 selected=[]
 for row in rows:
  if not row['source'].is_file() or sha(row['source'])!=row['image_sha256'] or row['source'].stat().st_size!=row['size_bytes']:raise ValueError('imagen D114 corrupta')
  ref='D'+hashlib.sha256(('d114:'+row['image_sha256']).encode()).hexdigest()[:12].upper();dst=media/f'{ref}.jpg';shutil.copyfile(row['source'],dst);selected.append({'view_ref':ref,'logical_path':f'media/{ref}.jpg','image_sha256':row['image_sha256'],'size_bytes':row['size_bytes']})
 selection_core=[{'view_ref':row['view_ref'],'image_sha256':row['image_sha256'],'size_bytes':row['size_bytes']} for row in rows];fixture={'schema_version':'1.0','contract_version':'d114-blind-quality-fixture-v1','fixture_id':'','selection_id':'d114-sample-sha256-'+digest(selection_core),'view_count':12,'privacy':{'human_labels_present':False,'candidate_ids_present':False,'query_text_present':False,'geometry_present':False,'rankings_present':False,'scores_present':False,'ground_truth_present':False},'views':selected};fixture['fixture_id']='d114-fixture-sha256-'+digest({k:v for k,v in fixture.items() if k!='fixture_id'});a.output_root.mkdir(exist_ok=True);finalize_json_atomic(output_path=a.output_root/'fixture.json',document=fixture)
 components={'request_sha256':request_sha,'policy_sha256':sha(ROOT/'config/automatic_quality_gate_d114_v1.json'),'schema_sha256':sha(ROOT/'schemas/automatic_quality_observation_d114.schema.json'),'contract_sha256':sha(ROOT/'research/automatic_quality_contract_d114.py'),'worker_core_sha256':sha(ROOT/'research/automatic_quality_worker_d114.py'),'worker_sha256':sha(a.worker),'xgrammar_sha256':sha(ROOT/'src/tfg_phase0/xgrammar_guidance.py'),'fixture_sha256':sha(a.output_root/'fixture.json')}
 auth={'schema_version':'1.0','contract_version':'d114-quality-gpu-authorization-v1','authorization_id':'','status':'OPERATOR_AUTHORIZED','approved':True,'gpu_authorized':True,'authorization_origin':'explicit_user_message_d114','components':components,'model':request['model'],'generation':request['generation'],'limits':{'maximum_model_loads':1,'maximum_inferences':12,'maximum_calls_per_image':1,'retries':0,'maximum_wall_seconds':300,'stop_after_more_than_errors_in_first_five':2},'forbidden':dict(request['constraints']),'output_root_must_not_exist':True};auth['authorization_id']='d114-authorization-sha256-'+digest({k:v for k,v in auth.items() if k!='authorization_id'});finalize_json_atomic(output_path=a.output_root/'authorization.json',document=auth)
 print(json.dumps({'fixture_id':fixture['fixture_id'],'selection_id':fixture['selection_id'],'views':12,'authorization_id':auth['authorization_id'],'authorization_sha256':sha(a.output_root/'authorization.json'),'worker_sha256':components['worker_sha256']},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
