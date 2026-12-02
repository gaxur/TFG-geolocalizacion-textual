import json,subprocess
from pathlib import Path
REVIEW=Path('/tmp/opencode/dq-dev64-h26-panel-review-v1/human-review.json');GATE=Path('/tmp/opencode/dq-dev64-h26-panel-review-v1/panel-gate.json');AUTH=Path('/tmp/opencode/dq-dev64-h26-visual-authorization-v1/authorization.approved.json');RUN=Path('/tmp/opencode/dq-dev64-h26-visual-run-v1')
def test_user_review_recorded_exactly_without_invented_features():
 r=json.loads(REVIEW.read_text());assert r['status']=='REVIEWED' and len(r['records'])==4 and all(x['quality']=='acceptable' and x['representativeness']=='representative' and x['observable_features']=={'status':'not_evaluated','features':[]} and x['review_source']=='explicit_user_statement' and x['independent_system_visual_audit'] is False for x in r['records']);assert r['scope']['observable_features_reviewed'] is False and r['ground_truth_used'] is False
def test_panel_gate_approved_and_semantic_criteria_deferred():
 g=json.loads(GATE.read_text());assert g['status']=='H26_VISUAL_PANEL_APPROVED' and g['authorization_permitted'] is True and all(g['criteria'].values()) and set(g['deferred_post_question_criteria'])=={'visual_feature_grounding','osm_evidence_correspondence','in_situ_answerability','presupposition_safety','discriminative_utility'}
def test_authorization_consumed_by_failed_preimport_attempt_no_inference():
 a=json.loads(AUTH.read_text());f=json.loads((RUN/'failure.json').read_text());s=json.loads((RUN/'supervisor.json').read_text());assert a['approved'] is True and a['maximum_calls']==1 and a['automatic_retries']==0
 assert f['status']=='FAILED' and f['authorization_consumed'] is True and f['failure_stage']=='python_dependency_import_before_model_load' and f['model_loads']==f['physical_inferences']==0 and f['ask_stop_output'] is None and f['fallback_executed'] is False
 assert s['returncode']==1 and s['automatic_retries']==0 and not (RUN/'response.json').exists() and not (RUN/'commit.json').exists()
def test_atlas_stopped_zero_compute():
 states=subprocess.run(['docker','inspect','-f','{{.State.Status}}','f8d9f5e13bd5','01465c8a4c70','c924cd13ecd6'],capture_output=True,text=True,check=True).stdout.split();assert states==['exited']*3
 assert subprocess.run(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True).stdout.strip()==''
