import json,re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
ARCHIVE = Path(__file__).resolve().parents[1]

def load(name):
    return json.loads((ARCHIVE / name).read_text(encoding='utf-8'))

def test_ndev_requirements_have_no_eligible_or_historical_aliases():
 document=load('ndev_v9b_cohort_requirements.json');assert document['status']=='BLOCKED_NO_ELIGIBLE_CASES' and document['target_cases']==6 and document['current_inventory']['eligible_cases']==0
 assert re.fullmatch(document['case_id_pattern'],'NDEV-001') and not re.fullmatch(document['case_id_pattern'],'H30') and not re.fullmatch(document['case_id_pattern'],'I01')
 assert {'H11-H37','H38-H61','I01-I20_reserved_independent_evaluation','synthetic_descriptions'}<=set(document['forbidden_sources'])
 assert document['required_per_case']['ranking']['candidate_count']==253 and document['required_per_case']['ranking']['ground_truth_used'] is False

def test_ct2l_request_has_zero_effective_budget_and_exact_future_scope():
 document=load('ndev_v9b_ct2l_ranking_authorization.request.json');assert document['approved'] is document['gpu_authorized'] is False and document['query_ids']==[] and document['cohort_manifest_sha256'] is None
 assert document['effective_authorized_budget']=={'model_loads':0,'ct2l_calls':0};future=document['proposed_future_limits_not_authorized'];assert future['maximum_model_loads']==1 and future['maximum_ct2l_calls']==6 and future['candidate_count']==253 and future['automatic_retries']==0 and future['fallback'] is future['batching'] is False
 assert document['constraints']['ground_truth_permitted'] is document['constraints']['qwen_text_permitted'] is document['constraints']['vlm_permitted'] is False

def test_review_protocol_separates_question_quality_from_geographic_effect():
 document=load('ndev_v9b_perceptual_review_protocol.json');assert document['status']=='PREPARED_PENDING_REAL_OUTPUTS' and document['reviewers_per_output']==2 and document['adjudication_required_on_disagreement'] is True
 assert {'ASK_GENERATED','ASK_CONTRACT_VALID','ASK_PERCEPTUALLY_APPROVED','ASK_POTENTIALLY_DISCRIMINATIVE'}<=set(document['classification'])
 assert 'claim_geographic_improvement_before_human_answer_and_E1' in document['prohibitions'] and document['blinding']['hide_ground_truth'] is True

def test_no_real_ndev_packages_were_materialized():
 roots=[Path('/tmp/opencode/dq-dev644-v9b-pilot'),ROOT/'results/generated/ndev-v9b-pilot']
 assert all(not root.exists() for root in roots)

def test_report_records_exact_blocker_and_no_gpu_claim():
 text=(ROOT/'fases/05_experimentos/DialogueVPR/DQ_DEV644_NDEV_V9B_COHORT_AND_PILOT_READINESS.md').read_text();assert 'NDEV elegibles 0/6' in text and 'rankings elegibles 0/6' in text and 'packages V9b 0/6' in text and 'GPU calls 0' in text and 'H38-H61 sealed' in text
