from importlib import import_module
import json,subprocess,sys,tempfile
from pathlib import Path
import pytest
from src.tfg_phase0.crs import epsg25830_to_wgs84,wgs84_to_epsg25830
from tests.catalogo_sintetico import catalog

three_variants_geographic_evaluation = import_module("fases.05_experimentos.Evaluacion_factorial.three_variants_geographic_evaluation")
evaluate_ranking = three_variants_geographic_evaluation.evaluate_ranking
jaccard_at_k = three_variants_geographic_evaluation.jaccard_at_k
load_authorized_development_references = three_variants_geographic_evaluation.load_authorized_development_references
numeric_summary = three_variants_geographic_evaluation.numeric_summary
paired_binary = three_variants_geographic_evaluation.paired_binary
paired_numeric = three_variants_geographic_evaluation.paired_numeric
point_to_square_distance_m = three_variants_geographic_evaluation.point_to_square_distance_m
stage_pairs = three_variants_geographic_evaluation.stage_pairs

def ranking(exact_index=0):
 cat=catalog();order=list(range(253));order.remove(exact_index);order.insert(0,exact_index);return{'gallery_id':'madrid-50m','results':[{'rank':rank+1,'candidate_id':cat.candidates[index].candidate_id,'latitude':cat.candidates[index].latitude,'longitude':cat.candidates[index].longitude,'cosine_similarity':1-rank/1000} for rank,index in enumerate(order)]}
@pytest.mark.parametrize(('position','expected'),[(1,True),(5,True),(10,True),(11,False)])
def test_exact_candidate_at_positions(position,expected):
 cat=catalog();base=ranking(0);row=base['results'].pop(0);base['results'].insert(position-1,row)
 for index,item in enumerate(base['results'],1):item['rank']=index;item['cosine_similarity']=1-index/1000
 lat,lon=cat.candidates[0].latitude,cat.candidates[0].longitude;result=evaluate_ranking(ranking=base,latitude=lat,longitude=lon,catalog=cat);assert result['exact_rank']==position;assert result['recall_at_k']['10'] is expected;assert result['reciprocal_rank']==pytest.approx(1/position)
def test_absent_exact_identity_is_not_silently_false():
 cat=catalog();lat,lon=epsg25830_to_wgs84(439975,4474975);result=evaluate_ranking(ranking=ranking(),latitude=lat,longitude=lon,catalog=cat,assignment={'status':'boundary_ambiguous','candidate_id':None});assert result['exact_rank'] is None;assert result['recall_at_k']=={'1':None,'5':None,'10':None};assert result['reciprocal_rank'] is None
@pytest.mark.parametrize('threshold',[25.0,50.0,100.0])
def test_geometry_distance_exact_threshold_is_hit(threshold):
 cat=catalog();candidate=cat.candidates[0];reference=(candidate.center_easting_m+25+threshold,candidate.center_northing_m);assert point_to_square_distance_m(reference,candidate,50)==pytest.approx(threshold)
def test_projection_roundtrip_and_center_vs_geometry():
 lat,lon=40.416,-3.703;x,y=wgs84_to_epsg25830(lat,lon);back=epsg25830_to_wgs84(x,y);assert back[0]==pytest.approx(lat,abs=1e-7);assert back[1]==pytest.approx(lon,abs=1e-7);candidate=catalog().candidates[0];assert point_to_square_distance_m((candidate.center_easting_m,candidate.center_northing_m),candidate,50)==0
def test_jaccard_paired_and_summary():
 left=ranking(0);right=ranking(20);assert 0<jaccard_at_k(left,right)<1;assert paired_binary(False,True)=='failure_to_hit';assert paired_binary(True,False)=='hit_to_failure';assert paired_binary(None,True)=='not_available';assert paired_numeric(10,5)=='improved';assert paired_numeric(5,10)=='degraded';assert numeric_summary([1,3])['median']==2
def test_stage_pairs_handles_missing_later_stages_without_invention():
 tasks=[{'task_id':'q:short:freetext_v1:E0','query_id':'q','length':'short','arm':'freetext_v1','stage':'E0','dependencies':[]},{'task_id':'q:short:freetext_v1:E1','query_id':'q','length':'short','arm':'freetext_v1','stage':'E1','dependencies':['q:short:freetext_v1:E0']}];assert stage_pairs(tasks)==[(tasks[0]['task_id'],tasks[1]['task_id'])]
def test_gt_loader_rejects_pending_before_reading_missing_files():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);auth=root/'auth.json';auth.write_text(json.dumps({'status':'PENDING_OPERATOR_AUTHORIZATION','approved':False}));missing=root/'missing.json'
  with pytest.raises(ValueError,match='autorización'):load_authorized_development_references(authorization_path=auth,campaign_path=missing,selection_path=missing)
def test_gt_loader_synthetic_isolated_scope_only():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);ids=[f'H{i:02d}' for i in range(26,38)];selection={'partition':'development','query_ids':ids,'protocol':{'reserved_records_parsed':False}};campaign={'partition':'development','query_ids':ids,'forbidden_content':['other_partition_records'],'observations':[{'query_id':qid,'partition':'development','reference_asset':{'position':{'reported_latitude':40.416,'reported_longitude':-3.703,'crs':'EPSG:4326','coordinate_source':'computed_geometry','accuracy_status':'unknown','observer_position_estimate':'reference_camera_coordinate','evaluation_policy':'approximate_reference_with_sensitivity_analysis'}}} for qid in ids]};cp=root/'campaign.json';sp=root/'selection.json';cp.write_text(json.dumps(campaign));sp.write_text(json.dumps(selection));import hashlib;digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();auth={'status':'OPERATOR_AUTHORIZED','approved':True,'consumed':False,'allowed_query_ids':['H26','H27','H28','H29','H31','H33','H36','H37'],'h38_h61_permitted':False,'inference_permitted':False,'campaign_sha256':digest(cp),'selection_sha256':digest(sp)};ap=root/'auth.json';ap.write_text(json.dumps(auth));refs=load_authorized_development_references(authorization_path=ap,campaign_path=cp,selection_path=sp);assert list(refs)==auth['allowed_query_ids'];assert all(not x['official_f54'] for x in refs.values())
def test_schedule_pairing_same_transcript_and_expected_stage_transitions(calendario_tres_variantes):
 schedule=json.loads(calendario_tres_variantes.read_text());tasks=schedule['tasks'];by={(x['query_id'],x['length'],x['arm'],x['stage']):x for x in tasks};pairs=0
 for query in ('H27','H28','H29','H31','H33','H36','H37'):
  for length in ('short','medium','long'):
   stages={x['stage'] for x in tasks if x['query_id']==query and x['length']==length and x['arm']=='freetext_v1'}
   for stage in stages:assert by[(query,length,'freetext_v1',stage)]['input_sha256']==by[(query,length,'freetext_v2',stage)]['input_sha256'];pairs+=1
 assert pairs==57;assert len(stage_pairs(tasks))==72;assert all(x['stage']=='E0' for x in tasks if x['arm']=='baseline_en_cartographic')
def test_validate_only_opens_no_gt_and_creates_no_output(calendario_tres_variantes):
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);auth=root/'pending.json';auth.write_text(json.dumps({'status':'PENDING_OPERATOR_AUTHORIZATION','approved':False}));output=root/'out';command=[sys.executable,'-m', 'fases.06_analisis_documentacion.Metricas.scripts.evaluate_three_variants_geographic_postfreeze','--mode','validate-only','--schedule',str(calendario_tres_variantes),'--authorization',str(auth),'--output-root',str(output)];result=subprocess.run(command,capture_output=True,text=True);assert result.returncode==0 and 'NO_GT' in result.stdout and not output.exists()
  result=subprocess.run([*command,'--campaign',str(root/'missing.json')],capture_output=True,text=True);assert result.returncode!=0 and not output.exists()
