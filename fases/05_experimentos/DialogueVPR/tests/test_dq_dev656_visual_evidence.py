import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];ART=Path('/tmp/opencode/dq-dev656-visual-evidence-v1')
def test_catalogue_is_gt_free_and_does_not_claim_contrast():
 d=json.loads((ART/'catalogue.json').read_text());assert d['status']=='NO_CONFIRMED_TWO_CANDIDATE_CONTRAST_YET' and d['confirmed_positive_candidates']==1 and d['contrast_ready'] is False
 assert d['protocol']=={'ground_truth_used':False,'rankings_modified':False,'missing_coverage_is_neutral':True,'incomplete_raw_reused':False,'historical_claims_auto_promoted':False}
def test_h27_increment_uses_untried_accepted_ranks_and_exact_reuse():
 d=json.loads((ART/'catalogue.json').read_text());rows=d['host_associations'];assert [(rows[x]['candidate_rank'],rows[x]['image_id']) for x in ('I1','I2')]==[(1,'1077819482712344'),(2,'633353605560805')]
 assert all(row['d112_final_accept'] and row['reuse_status']=='requires_perception' for row in rows.values())
 reuse=d['reused_perceptions'][0];assert reuse['candidate_rank']==12 and reuse['reuse_status']=='schema_exact_valid_reuse' and len(reuse['observations'])==2
 path=Path(reuse['perception_path']);assert hashlib.sha256(path.read_bytes()).hexdigest()==reuse['perception_sha256']
def test_perception_requests_have_no_candidate_rank_score_osm_or_gt():
 for alias in ('I1','I2'):
  request=json.loads((ART/f'{alias}.request.json').read_text());encoded=json.dumps(request).casefold();assert request['image_alias']==alias and request['generation']['max_new_tokens']==384
  assert all(token not in encoded for token in ('candidate_id','candidate_rank','candidate_score','cosine_similarity','ground_truth','latitude','longitude','osm_'))
def test_campaign_blocks_generation_until_real_contrast_and_budget_is_zero():
 m=json.loads((ART/'manifest.json').read_text());a=json.loads((ART/'authorization.request.json').read_text());assert m['generation_request_status']=='BLOCKED_PENDING_REAL_CONTRAST' and m['effective_authorized_budget']=={'model_loads':0,'physical_inferences':0}
 assert a['approved'] is False and a['gpu_authorized'] is False and a['effective_budget']=={'model_loads':0,'physical_inferences':0}
 assert m['budget']=={'maximum_model_loads':1,'maximum_new_perception_inferences':2,'maximum_generation_inferences':1,'maximum_physical_inferences':3,'maximum_perception_tokens_each':384,'maximum_generation_tokens':384,'maximum_total_new_tokens':1152,'automatic_retries':0,'fallback':False,'batching':False}
def test_disallowed_or_incomplete_material_is_not_promoted():
 d=json.loads((ART/'catalogue.json').read_text());by_id={row['query_id']:row for row in d['cases']};assert by_id['H33']['accepted_candidates']==1 and by_id['H33']['status']=='INSUFFICIENT_ACCEPTED_COVERAGE'
 for query_id in ('H30','H32','H34','H35'):assert by_id[query_id]['status']=='INELIGIBLE'
 assert by_id['H26']['compatible_positive_candidates']==by_id['H37']['compatible_positive_candidates']==0
