import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];ART=Path('/tmp/opencode/dq-dev664-h37-direct-preparation-v1')
def test_joint_multimodal_request_contains_two_real_images_without_gt_scores_or_coordinates():
 r=json.loads((ART/'request.json').read_text());assert len(r['images'])==2 and [x['image_alias'] for x in r['images']]==['I1','I2'];assert all(set(x)=={'image_alias','sha256','size_bytes','logical_path'} for x in r['images']);assert r['constraints']['ground_truth_used'] is False and r['constraints']['scores_used'] is False
 encoded=json.dumps({'images':r['images'],'prompt':r['prompt']}).casefold();assert all(x not in encoded for x in ('candidate_id','candidate_rank','candidate_score','cosine_similarity','latitude','longitude','ground_truth'))
def test_host_associations_are_exact_and_not_sent_as_prompt_payload():
 h=json.loads((ART/'host-associations.json').read_text());assert h['associations']['C1']['candidate_rank']==1 and h['associations']['C2']['candidate_rank']==2
 assert h['associations']['C1']['image_alias']=='I1' and h['associations']['C2']['image_alias']=='I2' and all(x['d112_final_accept'] for x in h['associations'].values())
def test_budget_zero_and_review_separated_from_automatic_grounding():
 m=json.loads((ART/'manifest.json').read_text());a=json.loads((ART/'authorization.request.json').read_text());assert m['effective_budget']=={'model_loads':0,'multimodal_inferences':0} and a['approved'] is a['gpu_authorized'] is False
 assert m['validation_stages'][:3]==['schema','deterministic_grounding','independent_pixel_review'] and m['worker_requirements']['joint_multimodal_images']==2
def test_review_schema_requires_pixel_grounding_and_exclusivity():
 s=json.loads((ART/'perceptual-review.schema.json').read_text());required=set(s['required']);assert {'evidence_A_grounded','evidence_B_grounded','same_referent','practically_exclusive','observable_by_user','question_clear','decision'}<=required
