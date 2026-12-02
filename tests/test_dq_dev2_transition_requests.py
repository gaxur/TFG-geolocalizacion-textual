import json
from pathlib import Path


ROOT=Path('/tmp/opencode/dq-dev2-transition-requests-v1')
def test_three_h26_requests_are_specific_pending_and_distinct():
    manifest=json.loads((ROOT/'manifest.json').read_text());assert manifest['status']=='prepared_not_authorized' and manifest['approved_count']==0 and len(manifest['h26_requests'])==3
    plans=[];calls=[]
    for row in manifest['h26_requests']:
        base=ROOT/'H26'/row['task_id'];plan=json.loads((base/'plan.json').read_text());request=json.loads((base/'authorization-ct2l.request.json').read_text());plans.append(plan['transition_id']);calls.append(request['call']['call_id']);assert request['approved'] is False and request['status']=='PENDING_OPERATOR_AUTHORIZATION' and request['call']['maximum_calls']==1 and request['call']['automatic_retries']==0;assert all(value is False for value in request['restrictions'].values());assert plan['candidate_universe']['candidate_count']==253 and plan['candidate_universe_hash']==request['candidate_universe_hash'];assert set(plan['runtime_identity'])=={'runtime_config_sha256','region_config_sha256','clip_weights_sha256','cvg_utils_sha256'} and plan['runtime_identity']==request['runtime_identity']
    assert len(set(plans))==3 and len(set(calls))==3
def test_pending_templates_cover_seven_and_never_auto_start():
    value=json.loads((ROOT/'pending-transition-templates.json').read_text());assert len(value['templates'])==7 and all(row['automatic_next_query'] is False and row['automatic_retries']==0 for row in value['templates'])
