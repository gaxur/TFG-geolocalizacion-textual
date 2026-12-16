import json
from pathlib import Path
ROOT=Path('/tmp/opencode/dq-dev619-v7-readiness-v4')
def load(name):return json.loads((ROOT/name).read_text())
def test_rankings_are_blocked_and_predeclared_outside_h26_h27():
 p=load('ranking-plan.json');assert p['status']=='BLOCKED_PENDING_SEPARATE_CT2L_AUTHORIZATION' and p['ordered_query_ids']==['H28','H29','H31','H33','H36','H37'] and p['historical_top100_acceptable_substitute'] is False and all(x['candidate_count']==253 and x['call_id'].startswith('dialogue-call-sha256-') for x in p['records'])
def test_ct2l_authorization_is_pending_and_visual_forbidden():
 a=load('ranking-authorization.request.json');assert a['status']=='PENDING_EXPLICIT_CT2L_AUTHORIZATION' and a['approved'] is False and a['gpu_authorized'] is False and a['maximum_calls']==6 and a['automatic_retries']==0 and a['visual_inference_permitted'] is False
def test_cohort_selection_is_objective_and_after_rankings():
 c=load('cohort-plan.json');assert c['predeclared_query_ids']==['H28','H29','H31','H33','H36','H37'] and c['selection_after_all_rankings_frozen'] is True and c['selection_by_question_difficulty'] is False and c['ground_truth_used'] is False
def test_protocol_separates_rankings_cohort_visual_review():
 p=load('protocol.json');assert p['status']=='BLOCKED_BY_RANKING_PREPARATION' and p['phases']==['R_rankings_separate_authorization','C_cohort_freeze_without_gt','V_visual_one_call_per_selected_query','P_independent_perceptual_review'] and p['historical_top100_not_used'] is True and {'H26','H27','H38_H61','ground_truth','E1'}<=set(p['prohibitions'])
def test_manifest_has_zero_models_and_no_h26_h27_calibration():
 m=load('manifest.json');assert m['status']=='VISUAL_V7_BLOCKED_BY_RANKING_PREPARATION' and m['gpu_inferences']==m['model_loads']==0 and m['h26_h27_used_for_calibration'] is False and m['ground_truth_used'] is False
def test_transport_fixture_is_not_future_cohort():
 p=load('transport-profile.json');assert p['constraints']['transport_fixture_not_evaluation_case'] is True and p['status']=='CPU_DOCKER_VALIDATE_ONLY' and p['approved'] is False
