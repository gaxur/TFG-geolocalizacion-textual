import json
from pathlib import Path
ART=Path('/tmp/opencode/dq-dev666-h37-direct-v2-preparation-v1')
def test_prompt_has_pixels_and_no_description_or_history():
 r=json.loads((ART/'request.json').read_text());m=json.loads((ART/'manifest.json').read_text());assert len(r['images'])==2 and m['prompt_audit']['description_in_model_prompt'] is False and m['prompt_audit']['history_in_model_prompt'] is False
 assert 'Me encuentro en una calle peatonal' not in r['prompt'] and 'No tienes descripción previa' in r['prompt']
def test_description_is_host_only_for_novelty():
 r=json.loads((ART/'request.json').read_text());assert r['validation_context']['description_original'].startswith('Me encuentro en una calle peatonal') and r['validation_context']['ground_truth_used'] is False
def test_budget_zero_and_hypothesis_falsifiable():
 m=json.loads((ART/'manifest.json').read_text());a=json.loads((ART/'authorization.request.json').read_text());assert m['effective_budget']=={'model_loads':0,'multimodal_inferences':0} and a['approved'] is a['gpu_authorized'] is False
 assert 'evidence_A_equals_or_paraphrases_evidence_B' in m['falsification'] and m['budget']['maximum_multimodal_inferences']==1
def test_review_requires_semantic_pixel_decisions():
 s=json.loads((ART/'perceptual-review.schema.json').read_text());assert {'difference_real','practically_exclusive','perspective_safe','alternatives_unambiguous'}<=set(s['required'])
