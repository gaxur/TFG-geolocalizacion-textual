import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
IDS=['H28','H29','H31','H33','H36','H37']
def test_campaign_preserves_ids_calls_and_method(archivo_dq):
 READY=archivo_dq("dq-dev620-ct2l-campaign-v2")
 m=json.loads((READY/'manifest.json').read_text());assert m['ordered_query_ids']==IDS and m['budget']=={'maximum_calls':6,'maximum_model_loads':6,'automatic_retries':0,'batching':False} and m['runtime']['candidate_count']==253 and m['runtime']['ranking_method']=='exhaustive_cosine' and m['runtime']['tie_break']=='candidate_id_ascending';assert all(row['call_id'].startswith('dialogue-call-sha256-') for row in m['records'])
def test_aggregate_request_is_pending_and_visual_forbidden(archivo_dq):
 READY=archivo_dq("dq-dev620-ct2l-campaign-v2")
 a=json.loads((READY/'authorization.request.json').read_text());assert a['status']=='PENDING_OPERATOR_AUTHORIZATION' and a['approved'] is False and a['gpu_authorized'] is False and a['maximum_calls']==6 and a['automatic_retries']==0 and a['visual_inference_permitted'] is False
def test_each_cloned_plan_has_new_output_and_parent_lineage(archivo_dq):
 READY=archivo_dq("dq-dev620-ct2l-campaign-v2")
 m=json.loads((READY/'manifest.json').read_text());assert m['historical_plans_reused_byte_exact'] is True and m['outputs_predeclared_and_absent'] is True
 for row in m['records']:assert Path(row['plan_path']).is_file() and row['output_absent'] is True and row['transition_id'].startswith('dialogue-transition-sha256-')
def test_runner_is_sequential_stop_on_failure():
 source=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/run_dq_dev620_ct2l_campaign.py').read_text();assert 'for row in derived' in source and 'if result.returncode:break' in source and "automatic_retries':0" in source
def test_finalizer_uses_v3_validator_and_objective_visual_selection():
 source=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/finalize_dq_dev620_rankings_and_cohort.py').read_text();assert 'validate_ranking(' in source and "ambiguity_status']!='spatially_unique'" in source and "quality_score']<.5" in source and "selection_by_question_difficulty':False" in source
