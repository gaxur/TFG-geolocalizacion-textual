import json,subprocess
from pathlib import Path

AUDIT=Path('/tmp/opencode/dq-dev63-h26-panel-audit-v1/audit.json');BLOCK=Path('/tmp/opencode/dq-dev63-h26-panel-audit-v1/block.json');REVIEW=Path('/tmp/opencode/dq-dev63-h26-blind-review-v1/fixture.json');PILOT=Path('/tmp/opencode/dq-dev62-h26-visual-pilot-v1')
def test_cpu_audit_does_not_claim_human_visual_validity():
 audit=json.loads(AUDIT.read_text());assert audit['status']=='CPU_AUDIT_COMPLETE_HUMAN_REVIEW_REQUIRED' and audit['summary']=={'images':4,'exact_duplicates':0,'near_duplicate_diagnostic_pairs':0,'automatic_quality_pass':4,'human_review_complete':False};assert 'automatic_metrics_do_not_establish_discriminative_utility' in audit['limitations']
def test_blind_review_pending_and_panel_blocked_before_gpu():
 review=json.loads(REVIEW.read_text());block=json.loads(BLOCK.read_text());assert review['status']=='PENDING_HUMAN_REVIEW' and review['ground_truth_visible'] is False and review['candidate_ids_visible'] is False and review['rankings_visible'] is False
 assert block['status']=='H26_VISUAL_E0_BLOCKED_BY_PANEL' and block['blocked_before_gpu'] is True and block['authorization_consumed'] is False and block['gpu_inferences']==0
def test_pilot_authorization_stays_pending_and_no_run():
 auth=json.loads((PILOT/'authorization.request.json').read_text());profile=json.loads((PILOT/'profile.json').read_text());assert auth['approved'] is False and auth['gpu_authorized'] is False and profile['approved'] is False and profile['gpu_inference_permitted'] is False
 assert not Path('/tmp/opencode/dq-dev63-h26-visual-pilot-run-v1').exists()
def test_atlas_stopped_and_no_compute():
 states=subprocess.run(['docker','inspect','-f','{{.State.Status}}','f8d9f5e13bd5','01465c8a4c70','c924cd13ecd6'],capture_output=True,text=True,check=True).stdout.split();assert states==['exited']*3
 assert subprocess.run(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True).stdout.strip()==''
