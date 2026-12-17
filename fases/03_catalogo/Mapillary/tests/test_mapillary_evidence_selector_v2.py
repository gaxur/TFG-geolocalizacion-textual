from importlib import import_module
import copy
import ast
import json
from pathlib import Path

import pytest

mapillary_evidence_selector_v2 = import_module("fases.03_catalogo.Mapillary.mapillary_evidence_selector_v2")
MapillaryEvidenceSelectorV2Error = mapillary_evidence_selector_v2.MapillaryEvidenceSelectorV2Error
digest = mapillary_evidence_selector_v2.digest
select_mapillary_evidence_v2 = mapillary_evidence_selector_v2.select_mapillary_evidence_v2
validate_policy = mapillary_evidence_selector_v2.validate_policy


ROOT=Path(__file__).resolve().parents[4]
POLICY=json.loads((ROOT/'fases/03_catalogo/Mapillary/config/mapillary_evidence_selector_v2_d112.json').read_text())


def candidate(value):return {'candidate_id':value}
def opportunity(cid,iid,*,sha=None,inside=True,distance=0,angle=0,classification=None,ambiguity='spatially_unique',warnings=(),quality=.5,pixels=100):
 return {'candidate_id':cid,'image_id':iid,'image_sha256':sha or iid.zfill(64)[-64:],'inside_interior':inside,'on_boundary':False,'position_relation':'interior' if inside else 'outside','classification':classification or ('camera_inside_candidate' if inside else 'camera_outside_view_compatible'),'ambiguity_status':ambiguity,'surface_distance_m':distance,'center_distance_m':distance+1,'fov_basis':'hypothetical_policy','circular_difference_degrees':angle,'automatic_warnings':list(warnings),'quality_score':quality,'source_pixels':pixels,'sequence_id':'s-'+iid}
def annotation(row,**changes):
 value={'candidate_id':row['candidate_id'],'image_id':row['image_id'],'image_sha256':row['image_sha256'],'technical_quality':'acceptable','relevance':'relevant_stable_environment','representativeness':'representative','geometry_compatibility':'supported','final_decision':'accept','signal_source':'human_fixture','source_sha256':'a'*64};value.update(changes);return value
def run(candidates,opportunities,annotations,policy=POLICY):
 hashes={'candidate_scope_sha256':digest(sorted(x['candidate_id'] for x in candidates)),'opportunities_sha256':digest(sorted(opportunities,key=lambda x:(x['candidate_id'],x['image_id']))),'annotations_sha256':digest(sorted(annotations,key=lambda x:(x['candidate_id'],x['image_id']))),'policy_sha256':'b'*64}
 return select_mapillary_evidence_v2(candidates=candidates,opportunities=opportunities,annotations=annotations,policy=policy,input_hashes=hashes)


def test_policy_is_offline_s2_and_second_view_disabled():
 validate_policy(POLICY);assert POLICY['primary']['exterior_maximum_surface_distance_m']==15;assert 'development_guard' in POLICY['primary']['exterior_guard_status'];assert POLICY['second_view']['enabled'] is False


def test_interior_requires_verified_signals_not_geometry_alone():
 row=opportunity('c','1');result=run([candidate('c')],[row],[]);record=result['records'][0];assert record['status']=='insufficient_visual_evidence';assert 'missing_required_annotation' in record['reason_codes']
 for field,value,reason in [('technical_quality','limited','technical_quality_not_accepted'),('representativeness','partially_representative','representativeness_not_accepted'),('final_decision','review','final_decision_not_accept')]:
  result=run([candidate('c')],[row],[annotation(row,**{field:value})]);assert result['records'][0]['status']=='insufficient_visual_evidence';assert reason in result['records'][0]['reason_codes']


def test_interior_preferred_without_heading_or_uniqueness_requirement():
 interior=opportunity('c','1',inside=True,angle=170,ambiguity='spatially_ambiguous',quality=.1);exterior=opportunity('c','2',inside=False,distance=2,angle=10,quality=1)
 result=run([candidate('c')],[exterior,interior],[annotation(exterior),annotation(interior)]);assert result['records'][0]['primary']['image_id']=='1';assert result['records'][0]['primary']['evidence_role']=='strict_interior'


@pytest.mark.parametrize('distance,selected',[(15,True),(15.000001,False)])
def test_exterior_development_guard_boundary(distance,selected):
 row=opportunity('c','1',inside=False,distance=distance,angle=90);result=run([candidate('c')],[row],[annotation(row)]);assert (result['records'][0]['status']=='selected') is selected


def test_exterior_requires_unique_orientation_clean_and_human_acceptance():
 variants=[opportunity('c','1',inside=False,distance=5,ambiguity='spatially_ambiguous'),opportunity('c','2',inside=False,distance=5,angle=91),opportunity('c','3',inside=False,distance=5,warnings=('blur_screen',)),opportunity('c','4',inside=False,distance=5)]
 annotations=[annotation(row) for row in variants];annotations[-1]['final_decision']='reject';result=run([candidate('c')],variants,annotations);assert result['summary']['selected']==0;reasons=result['records'][0]['reason_codes'];assert 'only_ambiguous_exterior_view' in reasons and 'exterior_orientation_failed' in reasons and 'exterior_technical_warning' in reasons and 'final_decision_not_accept' in reasons


def test_global_matching_maximizes_coverage_before_interior_preference():
 shared_a=opportunity('a','1',sha='1'*64,inside=True);fallback_a=opportunity('a','2',sha='2'*64,inside=False,distance=5);shared_b=opportunity('b','1',sha='1'*64,inside=True)
 opportunities=[shared_a,fallback_a,shared_b];result=run([candidate('a'),candidate('b')],opportunities,[annotation(x) for x in opportunities]);selected={r['candidate_id']:r['primary']['image_id'] for r in result['records']};assert selected=={'a':'2','b':'1'};assert result['summary']['selected']==2


def test_permutation_invariance_and_deterministic_identity():
 opportunities=[opportunity('a','1'),opportunity('a','2'),opportunity('b','3')];annotations=[annotation(x) for x in opportunities];candidates=[candidate('a'),candidate('b')]
 left=run(candidates,opportunities,annotations);right=run(list(reversed(candidates)),list(reversed(opportunities)),list(reversed(annotations)));assert left==right


def test_forbidden_rank_score_gt_and_text_are_rejected():
 row=opportunity('c','1');ann=annotation(row)
 for target,key,value in [('candidate','rank',1),('opportunity','cosine_similarity',.4),('annotation','ground_truth',True),('candidate','description_es','x')]:
  c=[candidate('c')];o=[copy.deepcopy(row)];a=[copy.deepcopy(ann)];{'candidate':c[0],'opportunity':o[0],'annotation':a[0]}[target][key]=value
  with pytest.raises(MapillaryEvidenceSelectorV2Error,match='prohibido'):run(c,o,a)


def test_result_keeps_all_candidates_and_has_no_ranking_output():
 good=opportunity('a','1');result=run([candidate('a'),candidate('b')],[good],[annotation(good)]);assert [x['candidate_id'] for x in result['records']]==['a','b'];assert result['records'][1]['status']=='insufficient_visual_evidence';assert all('rank' not in row and 'score' not in row for row in result['records']);assert result['protocol']['ranking_modified'] is False and result['protocol']['ranking_score_used'] is False


def test_quality_score_is_only_late_tie_break():
 close=opportunity('c','1',distance=0,quality=.1);far=opportunity('c','2',distance=0,quality=.9);far['center_distance_m']=2;close['center_distance_m']=1
 result=run([candidate('c')],[far,close],[annotation(far),annotation(close)]);assert result['records'][0]['primary']['image_id']=='1'


def test_second_view_always_absent_in_d112():
 rows=[opportunity('c','1'),opportunity('c','2')];result=run([candidate('c')],rows,[annotation(x) for x in rows]);assert result['records'][0]['secondary'] is None;assert result['summary']['secondary_views']==0


def test_real_d111_result_reproduces_s2_coverage_and_expected_candidates():
 path=Path('/tmp/opencode/d112-mapillary-selector-v2-release-v2/result.json')
 if not path.exists():pytest.skip('resultado D112 local no materializado')
 result=json.loads(path.read_text());assert result['summary']=={'candidates':18,'selected':13,'insufficient':5,'strict_interior':11,'proxy_external':2,'secondary_views':0}
 selected={row['candidate_id'] for row in result['records'] if row['status']=='selected'};insufficient={row['candidate_id'] for row in result['records'] if row['status']=='insufficient_visual_evidence'}
 assert len(selected)==13 and insufficient=={'MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0004_C0005','MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0004_C0006','MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0010_C0002','MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0001','MADP_MADRID_PILOT_GRID_V1_GA467049559FD_S050_L050_R0013_C0005'}
 assert all(row['secondary'] is None and row['ranking_effect']=='none' for row in result['records'])


def test_core_has_no_model_pixel_network_backend_or_runtime_imports():
 path=ROOT/'fases/03_catalogo/Mapillary/mapillary_evidence_selector_v2.py';tree=ast.parse(path.read_text());imports=set()
 for node in ast.walk(tree):
  if isinstance(node,ast.Import):imports.update(alias.name for alias in node.names)
  elif isinstance(node,ast.ImportFrom):imports.add(node.module or '')
 forbidden=('torch','transformers','PIL','requests','urllib','backend','src.tfg_phase0.crosstext2loc_runtime')
 assert not any(name.startswith(forbidden) for name in imports)


def test_d112_evidence_projection_cannot_change_d109_ranking_rows():
 d109=json.loads(Path('/tmp/opencode/d109-questioner-pilot-v1/package.json').read_text());result=json.loads(Path('/tmp/opencode/d112-mapillary-selector-v2-final-v2/result.json').read_text())
 evidence={row['candidate_id']:row for row in result['records']};before=[];after=[]
 for panel in d109['panels']:
  for row in panel['candidates']:
   scientific={key:row[key] for key in ('candidate_id','ct2l_rank','ct2l_score')};before.append(scientific);after.append({**scientific,'evidence_status':evidence[row['candidate_id']]['status']})
 assert [{k:r[k] for k in ('candidate_id','ct2l_rank','ct2l_score')} for r in after]==before
