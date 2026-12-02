import json
from pathlib import Path


ROOT=Path('/tmp/opencode/dq-dev1-trajectory-preparation-v1')


def test_h26_plan_preserves_history_and_marks_new_work():
    plan=json.loads((ROOT/'H26-plan.json').read_text());assert plan['status']=='prepared_not_authorized' and plan['answers_reused_without_reasking'] is True and plan['primary_endpoint_round']==2
    assert plan['historical_inputs']['historical_a0_depth']==50 and plan['historical_inputs']['historical_a0_sufficient_for_protocol'] is False
    assert [row['task_id'] for row in plan['tasks']]==['H26-A0-R0','H26-A2-R1','H26-A2-R2']
    assert all(row['status']=='pending_authorization' for row in plan['tasks'])
    assert {row['task_id'] for row in plan['optional_extension_tasks']}=={'H26-A2-R3','H26-A3-E3-Qwen','H26-A3-E3-CT2L'}
    assert not any(plan['guards'].values())


def test_pending_queries_are_sequential_not_authorized_and_budgeted():
    plans=json.loads((ROOT/'pending-query-plans.json').read_text());auth=json.loads((ROOT/'authorization-requests.json').read_text());summary=plans['summary']
    assert summary=={'queries':7,'qwen_calls_A3_including_E0':21,'ct2l_A3_calls_including_E0':21,'ct2l_A2_additional_calls_R1_R2':14,'ct2l_A0_calls_reused_as_A2_R0':7,'total_ct2l_calls':42,'human_answers':21}
    assert len(plans['plans'])==7 and all(row['automatic_next_query'] is False and row['status']=='prepared_not_authorized' for row in plans['plans'])
    assert auth['approved_count']==0 and all(row['approved'] is False and row['automatic_retries']==0 and row['h38_h61_permitted'] is False and row['s2a_permitted'] is False for row in auth['requests'])
