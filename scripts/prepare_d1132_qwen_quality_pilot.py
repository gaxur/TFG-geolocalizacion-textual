#!/usr/bin/env python3
"""Prepara fixture ciega y autorización derivada D113.2; no abre modelos."""

from __future__ import annotations
import argparse,hashlib,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes,finalize_json_atomic
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(canonical_bytes(value)).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--request',type=Path,required=True);p.add_argument('--package-root',type=Path,required=True);p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--worker',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise ValueError('output-root D113.2 ya existe')
 request=json.loads(a.request.read_text());package=json.loads((a.package_root/'package.json').read_text());request_sha=sha(a.request)
 if request_sha!='63be3e851ed1474d16637029a7af9c8c8c4578d88ce4690dc5c21016f3e5b28e' or request['scope']['maximum_inferences']!=50 or request['scope']['retries']!=0:raise ValueError('request D113.2 inesperada')
 views=[];seen=set();media=a.output_root/'media';media.mkdir(parents=True)
 for candidate in package['candidates']:
  for view in candidate['views']:
   iid=view['image_id'];source=a.cache_root/'images'/f'{iid}.jpg'
   if iid in seen or not source.is_file() or sha(source)!=view['sha256'] or source.stat().st_size!=view['size_bytes']:raise ValueError('vista D111 ausente/duplicada/corrupta')
   seen.add(iid);ref='Q'+hashlib.sha256(('d1132:'+view['sha256']).encode()).hexdigest()[:12].upper();destination=media/f'{ref}.jpg';shutil.copyfile(source,destination);views.append({'view_ref':ref,'logical_path':f'media/{ref}.jpg','image_sha256':view['sha256'],'size_bytes':view['size_bytes']})
 views.sort(key=lambda row:row['view_ref'])
 if len(views)!=50:raise ValueError('fixture D113.2 no contiene 50 vistas')
 fixture={'schema_version':'1.0','contract_version':'d1132-blind-quality-fixture-v1','fixture_id':'','view_count':50,'privacy':{'candidate_ids_present':False,'image_ids_present':False,'query_text_present':False,'geometry_present':False,'rankings_present':False,'scores_present':False,'ground_truth_present':False,'human_labels_present':False},'views':views};fixture['fixture_id']='d1132-fixture-sha256-'+digest({k:v for k,v in fixture.items() if k!='fixture_id'})
 authorization={'schema_version':'1.0','contract_version':'d1132-qwen-quality-authorization-v1','authorization_id':'','status':'OPERATOR_AUTHORIZED','approved':True,'gpu_authorized':True,'authorization_origin':'explicit_user_message_d1132','request_sha256':request_sha,'fixture_id':fixture['fixture_id'],'fixture_sha256':'','worker_sha256':sha(a.worker),'model':request['model'],'limits':{'maximum_model_loads':1,'maximum_inferences':50,'maximum_calls_per_image':1,'retries':0},'forbidden':{'network':True,'downloads':True,'query_text':True,'candidate_ids_to_model':True,'geometry_to_model':True,'rankings':True,'scores':True,'ground_truth':True,'human_labels_before_freeze':True,'relevance':True,'representativeness':True,'selector':True,'questioner':True,'h38_h61':True,'training':True,'fine_tuning':True},'output_root_must_not_exist':True}
 a.output_root.mkdir(exist_ok=True);finalize_json_atomic(output_path=a.output_root/'fixture.json',document=fixture);authorization['fixture_sha256']=sha(a.output_root/'fixture.json');authorization['authorization_id']='d1132-authorization-sha256-'+digest({k:v for k,v in authorization.items() if k!='authorization_id'});finalize_json_atomic(output_path=a.output_root/'authorization.json',document=authorization)
 print(json.dumps({'fixture_id':fixture['fixture_id'],'views':50,'request_sha256':request_sha,'fixture_sha256':authorization['fixture_sha256'],'worker_sha256':authorization['worker_sha256'],'authorization_id':authorization['authorization_id'],'authorization_sha256':sha(a.output_root/'authorization.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
