import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];READY=Path('/tmp/opencode/dq-dev621-v7-campaign-v2');IDS=['H28','H29','H31','H33','H36','H37']
def test_campaign_pins_frozen_cohort_and_six_queries():
 m=json.loads((READY/'manifest.json').read_text());assert m['ordered_query_ids']==IDS and m['rankings_manifest_sha256']=='94324000e452e0a7c60bf8edae6097fb2e7eea2eccbb53c9c6b80c4e45acfdb9' and m['cohort_sha256']=='57fecb72a9074c5ec5454cbb7d032f0011daff09f27b20358d441e22599c84bc' and m['budget']=={'maximum_calls':6,'maximum_model_loads':6,'automatic_retries':0,'fallback':False,'batching':False,'maximum_new_tokens':512}
def test_each_package_uses_v7_v9_and_frozen_ranking():
 cohort=json.loads(Path('/tmp/opencode/dq-dev620-v7-cohort-v1/cohort.json').read_text());rank={x['query_id']:x['ranking_sha256'] for x in cohort['records']}
 for q in IDS:
  profile=json.loads((READY/q/'profile.json').read_text());request=json.loads((READY/q/'request.json').read_text());context=json.loads((READY/q/'context.json').read_text());assert profile['policy_version']=='7.0.0' and profile['contract_version'].endswith('v9') and request['prompt_version']=='dialoguevpr-qwen3-vl-visual-answerability-v7' and context['ranking']['ranking_sha256']==rank[q] and context['ranking']['candidate_count']==253
def test_authorization_request_is_pending_and_strict():
 a=json.loads((READY/'authorization.request.json').read_text());assert a['status']=='PENDING_OPERATOR_AUTHORIZATION' and a['approved'] is False and a['gpu_authorized'] is False and a['maximum_calls']==6 and a['automatic_retries']==0 and a['fallback'] is False and a['batching'] is False
def test_runner_is_sequential_one_call_and_stop_on_technical_failure():
 s=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/run_dq_dev621_visual_campaign.py').read_text();assert "HOME=/tmp/dq66-home" in s and "HF_HOME=/tmp/dq66-huggingface" in s and "TORCHINDUCTOR_CACHE_DIR=/tmp/dq66-torchinductor" in s and "sys.path.insert(0,str(ROOT))" in s and 'for row in manifest' in s and "maximum_calls':1" in s and "if status=='TECHNICAL_FAILED':break" in s and '>240' in s
def test_finalizer_keeps_denominator_and_perceptual_pending():
 s=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/finalize_dq_dev621_visual_campaign.py').read_text();assert "'denominator':6" in s and "'not_executed'" in s and "PERCEPTUAL_REVIEW_PENDING" in s and "'perceptually_verified':0" in s and "'recall_claimed':False" in s
def test_supersession_only_before_any_run():
 s=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/supersede_dq_dev621_authorization.py').read_text();assert "(a.campaign_root/'runs').exists()" in s and 'supersedes_unconsumed_authorization_sha256' in s and 'pre_execution_pythonpath_bootstrap_fix_no_attempt_created' in s
