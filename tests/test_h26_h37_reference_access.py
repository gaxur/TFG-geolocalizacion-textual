import json,tempfile
from pathlib import Path
import pytest
from src.tfg_phase0.crs import epsg25830_to_wgs84
from src.tfg_phase0.f3_inputs import CandidateInput,CatalogInput
from src.tfg_phase0.h26_h37_reference_access import ALLOWED_IDS,DEVELOPMENT_IDS,EXPECTED,build_sidecar,consume_and_publish,validate_authorization
def catalog():
 candidates=[]
 for index in range(253):
  x=440000+index*50;y=4475000;lat,lon=epsg25830_to_wgs84(x,y);candidates.append(CandidateInput(f'c{index:03d}',lat,lon,x,y,0,index,()))
 return CatalogInput(Path('fixture'),0,'a'*64,'fixture','madrid_pilot','v',50,50,'EPSG:4326','EPSG:25830','g',{'south':39,'north':42,'west':-5,'east':-1},{},tuple(candidates))
def fixtures():
 cat=catalog();refs=[];obs=[]
 for index,qid in enumerate(DEVELOPMENT_IDS):
  candidate=cat.candidates[index];image=f'image-{qid}';refs.append({'query_id':qid,'partition':'development','reference':{'image_id':image}});obs.append({'query_id':qid,'partition':'development','lifecycle_status':'frozen','reference_asset':{'image_id':image,'position':{'reported_latitude':candidate.latitude,'reported_longitude':candidate.longitude,'crs':'EPSG:4326','coordinate_source':'computed_geometry','reported_accuracy_m':None,'accuracy_status':'unknown','observer_position_estimate':'reference_camera_coordinate','evaluation_policy':'approximate_reference_with_sensitivity_analysis'}},'human_review':{'status':'approved','rankings_seen':False,'vlm_outputs_seen':False},'freeze':{'canonical_sha256':f'{index:064x}'}})
 return {'partition':'development','query_ids':list(DEVELOPMENT_IDS),'references':refs},{'partition':'development','query_ids':list(DEVELOPMENT_IDS),'observations':obs},cat
def test_sidecar_exact_eight_unique_and_no_metrics():
 selection,campaign,cat=fixtures();sidecar=build_sidecar(selection=selection,campaign=campaign,catalog=cat,source_hashes=EXPECTED);assert [x['query_id'] for x in sidecar['records']]==list(ALLOWED_IDS);assert len({x['mapillary_reference_id'] for x in sidecar['records']})==8;assert sidecar['controls']['metrics_computed'] is False;assert all(x['validation']['nearest_center_used_as_exact_identity'] is False for x in sidecar['records'])
def test_rejects_duplicate_reference_and_heldout():
 selection,campaign,cat=fixtures();campaign['observations'][1]['reference_asset']['image_id']=campaign['observations'][0]['reference_asset']['image_id'];selection['references'][1]['reference']['image_id']=selection['references'][0]['reference']['image_id']
 with pytest.raises(ValueError,match='reutilizada'):build_sidecar(selection=selection,campaign=campaign,catalog=cat,source_hashes=EXPECTED)
 selection,campaign,cat=fixtures();campaign['query_ids'][-1]='H38';campaign['observations'][-1]['query_id']='H38'
 with pytest.raises(ValueError):build_sidecar(selection=selection,campaign=campaign,catalog=cat,source_hashes=EXPECTED)
def test_rejects_invalid_coordinate_and_freeze():
 selection,campaign,cat=fixtures();campaign['observations'][0]['reference_asset']['position']['reported_latitude']=float('nan')
 with pytest.raises(ValueError,match='coordenada'):build_sidecar(selection=selection,campaign=campaign,catalog=cat,source_hashes=EXPECTED)
 selection,campaign,cat=fixtures();campaign['observations'][0]['human_review']['rankings_seen']=True
 with pytest.raises(ValueError,match='freeze'):build_sidecar(selection=selection,campaign=campaign,catalog=cat,source_hashes=EXPECTED)
def test_pending_authorization_rejected_before_materialized_root_read():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);auth={'status':'PENDING_OPERATOR_AUTHORIZATION','approved':False}
  with pytest.raises(ValueError,match='autorización'):validate_authorization(auth,root/'missing')
def test_authorization_scope_is_exact():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);auth={'status':'OPERATOR_AUTHORIZED','approved':True,'consumed':False,'allowed_query_ids':list(ALLOWED_IDS),'development_container_ids':list(DEVELOPMENT_IDS),'h38_h61_permitted':False,'metrics_permitted':False,'inference_permitted':False,'materialization_manifest_sha256':'5ec914a459300b98b34048742ece9f9b642224fa4ad92f28861ee235711640ef','source_hashes':EXPECTED,'materialized_root':str(root)};validate_authorization(auth,root);auth['metrics_permitted']=True
  with pytest.raises(ValueError,match='scope'):validate_authorization(auth,root)
