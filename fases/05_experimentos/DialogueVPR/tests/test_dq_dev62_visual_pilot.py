import hashlib,json,subprocess,sys
from pathlib import Path
from backend.atlas_api.visual_question_policy import public_question_decision
ROOT=Path('/tmp/opencode/dq-dev62-h26-visual-pilot-v1');PROJECT=Path(__file__).resolve().parents[4]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def test_pilot_is_h26_a3e0_pending_and_does_not_reuse_historical_answers():
 p=json.loads((ROOT/'plan.json').read_text());profile=json.loads((ROOT/'profile.json').read_text());auth=json.loads((ROOT/'authorization.request.json').read_text());context=json.loads((ROOT/'context.json').read_text())
 assert p['status']=='PREPARED_NOT_AUTHORIZED' and p['initial_inputs']['ranking_sha256']=='00b79c9e8b09026629d1b58dc5074a47b95261ab83b1814acb8270081059f7fe' and p['inferences_executed']==0 and p['ground_truth_used'] is False
 assert profile['status']=='PENDING_OPERATOR_AUTHORIZATION' and profile['approved'] is False and profile['gpu_inference_permitted'] is False and profile['pilot']['historical_answers_reused'] is False and profile['pilot']['deterministic_fallback_enabled'] is False
 assert auth['status']=='PENDING_OPERATOR_AUTHORIZATION' and auth['approved'] is False and auth['maximum_calls']==1 and auth['automatic_retries']==0
 assert context['history']==[] and context['question_budget']=={'maximum':3,'used':0,'remaining':3} and context['provenance']['reference_images_used'] is False
def test_panel_evidence_is_unique_cached_and_no_gt():
 c=json.loads((ROOT/'context.json').read_text());cache=json.loads((ROOT/'cache-manifest.json').read_text());aliases=json.loads((ROOT/'aliases.json').read_text());assert len(c['candidates'])==len(c['images'])==4 and len({x['sequence_id'] for x in c['images']})==4 and all(x['association']['ambiguity_status']=='spatially_unique' and x['quality_score']>=.5 for x in c['images'])
 assert c['selection']['ground_truth_used'] is False and c['selection']['pixels_used_for_selection'] is False and c['selection']['rank_scores_sent_to_vlm'] is False and all((Path('/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/data/cache/mapillary')/x['logical_path']).is_file() for x in cache['assets'].values())
 assert set(aliases['candidates'])=={'C1','C2','C3','C4'} and set(aliases['images'])=={'I1','I2','I3','I4'}
def test_profile_hashes_and_validate_only_no_model(tmp_path):
 profile=json.loads((ROOT/'profile.json').read_text());assert profile['worker_sha256']==sha(PROJECT/'scripts/qwen3_vl_visual_question_worker_v1.py') and profile['policy_module_sha256']==sha(PROJECT/'research/dialoguevpr_qwen3_vl_visual_questions_v1.py') and profile['evidence_module_sha256']==sha(PROJECT/'research/dialoguevpr_visual_evidence_v1.py')
 command=[sys.executable,str(PROJECT/'scripts/qwen3_vl_visual_question_worker_v1.py'),'--profile',str(ROOT/'profile.json'),'--authorization',str(ROOT/'authorization.request.json'),'--root',str(ROOT),'--authorized-images','/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/data/cache/mapillary','--model-root','/home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8','--output-root',str(tmp_path/'out'),'--validate-only'];result=subprocess.run(command,capture_output=True,text=True,check=True);out=json.loads(result.stdout);assert out['status']=='VALIDATION_PASS' and out['gpu_used'] is False and out['torch_imported'] is False and out['models_loaded'] is False and not (tmp_path/'out').exists()
def test_public_contract_distinguishes_origins():
 ask=public_question_decision({'status':'ask','question':'¿Ves arcos? Si no lo sabes o no puedes comprobarlo, indícalo.','question_sha256':'a'*64,'question_origin':'qwen3_vl_visual','question_type':'visual_attribute','candidate_refs':['C1','C2'],'image_refs':['I1','I2'],'osm_refs':[],'fallback':None});assert ask['question_origin']=='qwen3_vl_visual'
 stop=public_question_decision({'status':'abstained','question':None,'question_origin':'vlm_model_abstention','question_type':None,'abstention_reason':'NO_SAFE_DISCRIMINATIVE_FEATURE'});assert stop['status']=='abstained'
def test_runtime_not_registered_and_atlas_stays_stopped():
 main=(PROJECT/'backend/atlas_api/main.py').read_text();assert 'visual_question_policy' not in main and 'dialoguevpr_qwen3_vl_visual_questions_v1' not in main
 d098=json.loads((PROJECT/'config/freetext_application_approval_d098.json').read_text());assert d098['constraints']['vlm_permitted'] is False
 states=subprocess.run(['docker','inspect','-f','{{.State.Status}}','f8d9f5e13bd5','01465c8a4c70','c924cd13ecd6'],capture_output=True,text=True,check=True).stdout.split();assert states==['exited']*3
