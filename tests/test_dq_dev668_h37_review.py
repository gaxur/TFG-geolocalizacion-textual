import json
from pathlib import Path
ART=Path('/tmp/opencode/dq-dev668-h37-review-v1')
def test_blind_package_has_no_sensitive_or_model_context():
 d=json.loads((ART/'blind/package.json').read_text());encoded=json.dumps(d).casefold();assert d['status']=='PENDING_HUMAN_PIXEL_REVIEW' and d['contents']==['pixels','instructions','review_fields']
 assert all(x not in encoded for x in ('h37','candidate_id','rank','score','mapillary','ground_truth','persona caminando','calle peatonal pavimentada'))
def test_two_images_are_byte_exact_and_opaque():
 d=json.loads((ART/'blind/package.json').read_text());assert [x['view_alias'] for x in d['views']]==['VIEW-A','VIEW-B']
 import hashlib
 for row in d['views']:assert hashlib.sha256((ART/'blind'/row['logical_path']).read_bytes()).hexdigest()==row['sha256']
def test_review_requires_positive_bilateral_evidence_and_coexistence():
 d=json.loads((ART/'blind/package.json').read_text());fields=set(d['difference_fields']);assert {'evidence_A_es','evidence_B_es','same_referent_es','may_coexist','potentially_discriminative','uncertainty_es'}<=fields
def test_private_lineage_is_separate_and_gt_free():
 blind=json.dumps(json.loads((ART/'blind/package.json').read_text()));private=json.loads((ART/'private-lineage.json').read_text());assert private['query_id']=='H37' and private['ground_truth_used'] is False and private['mappings']['VIEW-A']['candidate_rank']==1 and private['mappings']['VIEW-A']['candidate_id'] not in blind
