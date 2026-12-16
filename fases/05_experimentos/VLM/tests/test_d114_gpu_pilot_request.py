import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def test_d114_gpu_request_is_pending_bounded_and_separate():
 path=ROOT/'config/d114_quality_gpu_pilot.request.json';doc=json.loads(path.read_text());assert doc['status']=='pending_explicit_authorization' and doc['approved'] is False and doc['gpu_authorized'] is False
 assert doc['sample']['maximum_views']==12 and doc['generation']['maximum_model_loads']==1 and doc['generation']['maximum_inferences']==12 and doc['generation']['retries']==0
 assert doc['acceptance']['invalid_outputs_allowed']==0 and doc['acceptance']['feed_to_d112'] is False and doc['acceptance']['automatic_promotion'] is False
 assert all(doc['constraints'][key] is False for key in doc['constraints'])
def test_d114_gpu_request_budget_and_persistence_are_explicit():
 doc=json.loads((ROOT/'config/d114_quality_gpu_pilot.request.json').read_text());assert doc['budget_estimate']['maximum_wall_seconds']==300 and doc['budget_estimate']['network_bytes']==0;assert doc['persistence']=={'raw_output_required':True,'raw_mode':'0600','diagnostic_required':True,'commit_required':True,'no_semantic_repair':True}
