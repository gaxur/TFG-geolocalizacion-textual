import json
from pathlib import Path
ROOT=Path('/tmp/opencode/dq-dev613-v6-evaluation-v4')
def load(name):return json.loads((ROOT/name).read_text())
def test_cohort_is_frozen_objectively_and_excludes_missing_rankings():
 c=load('cohort.json');assert c['ordered_query_ids']==['H27'] and c['selection_frozen_before_v6_inference'] is True and c['ground_truth_used'] is False and c['h38_h61_opened'] is False;row=c['records'][0];assert row['ranking_sha256']=='ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f' and row['eligible_images']==3 and len(set(row['image_sha256']))==len(set(row['sequence_ids']))==3;assert all(x['reason']=='frozen_ranking_not_materialized' for x in c['excluded'])
def test_protocol_has_complete_denominator_and_one_call_budget():
 p=load('protocol.json');m=load('metrics-plan.json');assert p['status']=='PREPARED_NOT_AUTHORIZED' and p['gpu_budget']=={'maximum_model_loads':1,'maximum_physical_calls':1,'calls_per_query':1,'automatic_retries':0,'fallback':False,'estimated_upper_bound_seconds':240};assert m['denominator']=='all_ordered_query_ids' and {'ask','stop','abstain','technical_failure','geographically_useful_question','temporary_feature_question','correct_grounding'}<=set(m['rates']) and m['separation']['recall_claimed'] is False
def test_legacy_mapillary_authorization_is_explicitly_insufficient_for_8b():
 p=load('protocol.json');a=load('authorization.request.json');assert p['legacy_mapillary_authorization']['allows_qwen3_vl_8b'] is False and p['legacy_mapillary_authorization']['sufficient_for_future_run'] is False;assert a['approved'] is False and a['gpu_authorized'] is False and a['status']=='PENDING_NEW_EXPLICIT_AUTHORIZATION'
def test_review_is_blind_to_gt_and_requests_no_answer():
 r=load('review-rubric.json');assert {'ground_truth','coordinates','ranking_scores','correct_candidate'}<=set(r['blind_to']) and r['human_answer_requested'] is False and set(r['criteria'])=={'comprehensibility','grounding','temporal_stability','discriminative_capacity','observability','presupposition_safety','semantic_safety'}
def test_manifest_reports_zero_gpu_and_v5_untouched():
 m=load('manifest.json');assert m['status']=='VISUAL_V6_READY_FOR_AUTHORIZED_EVALUATION' and m['gpu_inferences']==m['model_loads']==0 and m['v5_historical_modified'] is False and m['h26_used_for_selection'] is False
