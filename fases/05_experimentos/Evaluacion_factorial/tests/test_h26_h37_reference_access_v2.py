from importlib import import_module
import json,subprocess,sys,tempfile
from pathlib import Path
import pytest
from src.tfg_phase0.crs import epsg25830_to_wgs84
from src.tfg_phase0.f3_inputs import CandidateInput,CatalogInput
from src.tfg_phase0.h26_h37_reference_access import ALLOWED_IDS,DEVELOPMENT_IDS,EXPECTED

h26_h37_reference_access_v2 = import_module("fases.05_experimentos.Evaluacion_factorial.h26_h37_reference_access_v2")
build_sidecar_v2 = h26_h37_reference_access_v2.build_sidecar_v2
validate_authorization_v2 = h26_h37_reference_access_v2.validate_authorization_v2
def catalog():
 rows=[]
 for index in range(253):
  x=440000+index*50;y=4475000;lat,lon=epsg25830_to_wgs84(x,y);rows.append(CandidateInput(f'c{index:03d}',lat,lon,x,y,0,index,()))
 return CatalogInput(Path('fixture'),0,'a'*64,'fixture','madrid_pilot','v',50,50,'EPSG:4326','EPSG:25830','g',{'south':39,'north':42,'west':-5,'east':-1},{},tuple(rows))
def fixtures():
 cat=catalog();refs=[];observations=[]
 for index,qid in enumerate(DEVELOPMENT_IDS):
  candidate=cat.candidates[index];image=f'image-{qid}';refs.append({'query_id':qid,'partition':'development','reference':{'image_id':image}});observations.append({'query_id':qid,'partition':'development','lifecycle_status':'frozen','reference_asset':{'image_id':image,'role':'reference_only_not_vlm_input','position':{'reported_latitude':candidate.latitude,'reported_longitude':candidate.longitude,'crs':'EPSG:4326','coordinate_source':'computed_geometry','reported_accuracy_m':None,'accuracy_status':'unknown','observer_position_estimate':'reference_camera_coordinate','evaluation_policy':'approximate_reference_with_sensitivity_analysis'}},'human_review':{'status':'approved','rankings_seen':False,'vlm_outputs_seen':False},'freeze':{'canonical_sha256':f'{index:064x}','frozen_at_utc':'2026-01-01T00:00:00Z'}})
 selection={'contract_version':'h26-h37-isolated-selection-v1','partition':'development','query_ids':list(DEVELOPMENT_IDS),'references':refs};campaign={'contract_version':'remote-mapillary-campaign-v2','observations':observations};return selection,campaign,cat
def valid():
 selection,campaign,cat=fixtures();return build_sidecar_v2(selection=selection,campaign=campaign,catalog=cat,source_hashes=EXPECTED)
def test_valid_real_contract_without_top_level_scope():
 sidecar=valid();assert [x['query_id'] for x in sidecar['records']]==list(ALLOWED_IDS);assert len(sidecar['records'])==8;assert sidecar['controls']['metrics_computed'] is False
@pytest.mark.parametrize('mutation',('missing','duplicate','order','outside','h38','partition','not_frozen','camera_mismatch','wrong_contract'))
def test_invalid_campaign_cases(mutation):
 selection,campaign,cat=fixtures()
 if mutation=='missing':campaign['observations'].pop()
 elif mutation=='duplicate':campaign['observations'][-1]['query_id']='H36'
 elif mutation=='order':campaign['observations'][0],campaign['observations'][1]=campaign['observations'][1],campaign['observations'][0]
 elif mutation=='outside':campaign['observations'][-1]['query_id']='H25'
 elif mutation=='h38':campaign['observations'][-1]['query_id']='H38'
 elif mutation=='partition':campaign['observations'][0]['partition']='test_sealed'
 elif mutation=='not_frozen':campaign['observations'][0]['lifecycle_status']='approved'
 elif mutation=='camera_mismatch':campaign['observations'][0]['reference_asset']['image_id']='other'
 elif mutation=='wrong_contract':campaign['contract_version']='remote-mapillary-campaign-v1'
 with pytest.raises(ValueError):build_sidecar_v2(selection=selection,campaign=campaign,catalog=cat,source_hashes=EXPECTED)
def auth(root,status='OPERATOR_AUTHORIZED',approved=True,consumed=False):return {'status':status,'approved':approved,'consumed':consumed,'authorization_id':'atlas-three-variants-reference-access-successor-01','predecessor_manifest_sha256':'cd1b8cc4e97a88f34108999446a9905bae6e1334462dd77d702f11c2d9b03f37','predecessor_authorization_consumed':True,'allowed_query_ids':list(ALLOWED_IDS),'development_container_ids':list(DEVELOPMENT_IDS),'h38_h61_permitted':False,'metrics_permitted':False,'inference_permitted':False,'materialization_manifest_sha256':'5ec914a459300b98b34048742ece9f9b642224fa4ad92f28861ee235711640ef','source_hashes':EXPECTED,'materialized_root':str(root)}
@pytest.mark.parametrize(('status','approved','consumed'),[('PENDING_OPERATOR_AUTHORIZATION',False,False),('OPERATOR_AUTHORIZED',False,False),('OPERATOR_AUTHORIZED',True,True)])
def test_rejects_absent_pending_or_consumed_authorization(status,approved,consumed):
 with tempfile.TemporaryDirectory() as tmp:
  with pytest.raises(ValueError):validate_authorization_v2(auth(Path(tmp),status,approved,consumed),Path(tmp))
def test_rejects_consumed_predecessor_authorization_in_validate_only():
 old=Path('results/generated/dialogue-vpr-three-variants-three-lengths-reference-access-approved-v1.json')
 with tempfile.TemporaryDirectory() as tmp:
  output=Path(tmp)/'out.json';result=subprocess.run([sys.executable, '-m', 'fases.05_experimentos.Evaluacion_factorial.scripts.materialize_three_variants_reference_sidecar_successor','--mode','validate-only','--authorization',str(old),'--materialized-root','results/generated/dialogue-vpr-three-variants-three-lengths-gt-materialization-v1','--output',str(output)],capture_output=True,text=True);assert result.returncode!=0 and not output.exists()
