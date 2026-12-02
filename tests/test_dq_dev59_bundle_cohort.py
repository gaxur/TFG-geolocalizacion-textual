import hashlib,json
from pathlib import Path

ROOT=Path('/tmp/opencode/dq-dev59-h26-bundle-cohort-v1');IDS=['H27','H28','H29','H31','H33','H36','H37']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def test_h26_bundle_complete_aliases_and_no_gt():
 b=json.loads((ROOT/'bundle/bundle.json').read_text());assert b['status']=='H26_PRIMARY_ENDPOINT_COMPLETE' and b['query_id']=='H26' and b['rankings_frozen_before_reference_access'] is True and b['references_accessed'] is False and len(b['answers'])==3
 assert all(b['arms'][x]['status']=='AVAILABLE_VALIDATED' for x in ('A0','A1','A2','A3'));assert b['arms']['A1']['alias_of']=='A3/E0' and b['arms']['A1']['exact_reuse'] is True and b['arms']['A2']['rounds']['R0']['alias_of']=='A0/R0'
 assert b['missing']=={'R3':'NOT_IN_PRIMARY_ENDPOINT','E3':'NOT_GENERATED_BY_HISTORICAL_POLICY'} and all(v is False for v in b['restrictions'].values())
 for name in ('A0-R0','A2-R1','A2-R2','A3-E0','A3-E1','A3-E2'):assert (ROOT/f'bundle/rankings/{name}.json').is_file()
def test_cohort_has_no_invented_questions_answers_or_rankings():
 c=json.loads((ROOT/'cohort-completeness.json').read_text());records={x['query_id']:x for x in c['records']};assert records['H26']['status']=='PRIMARY_ENDPOINT_COMPLETE'
 for q in IDS:
  r=records[q];assert r['actual_turns']==r['actual_questions']==r['actual_answers']==r['frozen_questions']==0 and r['template_question_slots']==3 and r['human_answers_required']==3
  assert r['arms']['A0']['R0']=='PENDING_CT2L_REQUEST_READY' and r['arms']['A3']['E0']=='PENDING_QWEN_REQUEST_READY_CT2L_NOT_MATERIALIZABLE' and r['arms']['A2']['R1']=='BLOCKED_MISSING_ANSWER_1'
 assert c['ground_truth_used'] is False and c['references_opened'] is False
def test_pending_requests_are_isolated_specific_and_unapproved():
 call_ids=set();description_hashes=set()
 for q in IDS:
  plan=json.loads((ROOT/f'pending/{q}/A0-R0/plan.json').read_text());req=json.loads((ROOT/f'pending/{q}/A0-R0/authorization-ct2l.request.json').read_text());qwen=json.loads((ROOT/f'pending/{q}/A3-E0/qwen-request.json').read_text())
  assert plan['query_id']==q and req['call']['query_id']==q and req['status']=='PENDING_OPERATOR_AUTHORIZATION' and req['approved'] is False and req['call']['maximum_calls']==1 and req['call']['automatic_retries']==0
  assert qwen['query_id']==q and qwen['status']=='PENDING_OPERATOR_AUTHORIZATION' and qwen['approved'] is False and qwen['ct2l_request_created'] is False and qwen['shared_as_A1'] is True
  call_ids.add(req['call']['call_id']);description_hashes.add(plan['calls'][0]['input_sha256']);assert not (ROOT/f'pending/{q}/A3-E0/ct2l-request.json').exists()
 assert len(call_ids)==len(description_hashes)==7
def test_manifest_budgets_and_artifact_hashes():
 m=json.loads((ROOT/'manifest.json').read_text());e=json.loads((ROOT/'execution-plan.json').read_text());assert m['status']=='H26_BUNDLE_AND_COHORT_READY' and m['approved_count']==m['inferences_executed']==0 and m['pending_ct2l_requests']==m['pending_qwen_requests']==7
 assert e['remaining']=={'queries':7,'ct2l_calls':42,'qwen_calls':21,'human_answers':21} and e['first_transition']=='H27/A0-R0' and e['automatic_next_query'] is False and e['automatic_retries']==0
 for row in m['artifacts'].values():assert sha(ROOT/row['path'])==row['sha256']
 inventory=json.loads((ROOT/'artifact-inventory.json').read_text());assert len(inventory['records'])==m['inventoried_artifact_count'] and len(inventory['records'])>=30
 for row in inventory['records']:
  path=ROOT/row['path'];assert path.is_file() and sha(path)==row['sha256'] and path.stat().st_size==row['size_bytes']
