import ast,hashlib,json
from pathlib import Path
from src.tfg_phase0.visual_quality_gate import quality_prompt,quality_schema
ROOT=Path(__file__).resolve().parents[4]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_request_is_exact_pending_protocol():
 path=ROOT/'fases/05_experimentos/VLM/config/d1132_qwen_quality_protocol.request.json';doc=json.loads(path.read_text());assert sha(path)=='63be3e851ed1474d16637029a7af9c8c8c4578d88ce4690dc5c21016f3e5b28e';assert doc['scope']['maximum_model_loads']==1 and doc['scope']['maximum_inferences']==50 and doc['scope']['retries']==0;assert doc['scope']['quality_only'] is True and doc['scope']['relevance_permitted'] is False and doc['scope']['representativeness_permitted'] is False
def test_quality_prompt_has_no_query_candidate_geometry_rank_score_or_gt():
 text=quality_prompt().casefold();assert 'calidad técnica' in text and 'no recibes descripción, claim, candidato, ranking, coordenadas ni ground truth' in text
 assert all(token not in text for token in ('candidate_id=', 'image_id=', 'latitude=', 'longitude=', 'cosine_similarity='))
def test_quality_schema_is_compact_and_strict():
 schema=quality_schema();assert schema['additionalProperties'] is False and set(schema['required'])=={'decision','reason_codes'};assert set(schema['properties']['decision']['enum'])=={'ACCEPT','REVIEW','REJECT'}
def test_worker_has_no_human_reference_or_selector_imports():
 tree=ast.parse((ROOT/'fases/05_experimentos/VLM/scripts/run_d1132_qwen_quality_worker.py').read_text());imports=set()
 for node in ast.walk(tree):
  if isinstance(node,ast.ImportFrom):imports.add(node.module or '')
 assert not any(name.startswith(('research.mapillary_evidence_review_d111','research.mapillary_evidence_selector_v2','backend')) for name in imports)
 assert not any(isinstance(n, ast.Constant) and n.value in ('fases.03_catalogo.Mapillary.mapillary_evidence_review_d111', 'fases.03_catalogo.Mapillary.mapillary_evidence_selector_v2') for n in ast.walk(tree))
 text=(ROOT/'fases/05_experimentos/VLM/scripts/run_d1132_qwen_quality_worker.py').read_text();assert 'phase1' not in text and 'phase2' not in text and 'maximum_inferences' in text
 assert "any(fixture['privacy'].values())" in text
def test_evaluator_mapping_is_fail_closed():
 text=(ROOT/'fases/05_experimentos/VLM/scripts/evaluate_d1132_qwen_quality.py').read_text();assert "{'ACCEPT':'PASS','REJECT':'FAIL','REVIEW':'ABSTAIN'}" in text;assert "status']=='error'" in text and "decision='ERROR'" in text
