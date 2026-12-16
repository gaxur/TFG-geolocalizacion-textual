import copy,hashlib,json,math,subprocess
from pathlib import Path
import pytest
from tests.catalogo_sintetico import catalog
from research.ct2l_supervisor_v3 import candidate_id_set_sha256,ranking_order_sha256,run_once,validate_ranking
from research.dialogue_transition_runner_dqdev2 import DialogueTransitionError,canonical

ROOT = Path(__file__).resolve().parents[4]
HIST = ROOT / "results/generated/dialogue-development-h26-corrected-v1/H26-final-state.json"
INDEX = ROOT / (
    "data/embeddings/f4-madrid-embeddings-sha256-"
    "199dae0e3eb38b206004557f20fae0ef98f620621458fc64c2dfa3f7ef7f84c1/"
    "embeddings/candidate_ids.jsonl"
)
# Los contratos de orden, empates y reanudación solo necesitan identidades distintas.
IDS = [candidate.candidate_id for candidate in catalog().candidates]
SET_HASH=candidate_id_set_sha256(IDS)
def valid(ids=None):
 values=ids or list(reversed(IDS));return {'call_id':'call','gallery_id':'madrid-50m','ranking_method':'exhaustive_cosine','candidate_count':253,'results':[{'rank':i,'candidate_id':cid,'latitude':40.0,'longitude':-3.0,'cosine_similarity':1-i/254} for i,cid in enumerate(values,1)]}
def rejects(doc,text):
 with pytest.raises(DialogueTransitionError,match=text):validate_ranking(doc,call_id='call',expected_candidate_set_sha256=SET_HASH)
def test_set_hash_permutation_invariant_and_order_hash_sensitive():
 assert candidate_id_set_sha256(IDS)==candidate_id_set_sha256(list(reversed(IDS))) and ranking_order_sha256(IDS)!=ranking_order_sha256(list(reversed(IDS)))
def test_valid_reordered_full_universe_and_positions():
 result=validate_ranking(valid(),call_id='call',expected_candidate_set_sha256=SET_HASH);assert result['candidate_id_set_sha256']==SET_HASH and result['ranking_order_sha256']==ranking_order_sha256(list(reversed(IDS))) and len(result['positions'])==253
def test_missing_duplicate_unknown_and_short_candidates_rejected():
 short=valid();short['results'].pop();short['candidate_count']=252;rejects(short,'candidate_count')
 duplicate=valid();duplicate['results'][-1]['candidate_id']=duplicate['results'][0]['candidate_id'];rejects(duplicate,'candidate IDs')
 unknown=valid();unknown['results'][-1]['candidate_id']='unknown';rejects(unknown,'universo')
def test_rank_duplicates_and_gaps_rejected():
 for value in (1,0,254):
  doc=valid();doc['results'][1]['rank']=value;rejects(doc,'ranks')
@pytest.mark.parametrize('value',[None,'0.5',True,float('nan'),float('inf'),float('-inf'),2.0])
def test_invalid_scores_rejected(value):
 doc=valid();doc['results'][3]['cosine_similarity']=value;rejects(doc,'score')
def test_missing_score_and_increasing_scores_rejected():
 doc=valid();del doc['results'][2]['cosine_similarity'];rejects(doc,'score')
 doc=valid();doc['results'][20]['cosine_similarity']=doc['results'][19]['cosine_similarity']+.001;rejects(doc,'monótonos')
def test_exact_valid_and_invalid_ties_and_near_tie():
 doc=valid(sorted(IDS));doc['results'][1]['cosine_similarity']=doc['results'][0]['cosine_similarity'];assert validate_ranking(doc,call_id='call',expected_candidate_set_sha256=SET_HASH)['exact_tie_count']==1
 doc=valid(sorted(IDS,reverse=True));doc['results'][1]['cosine_similarity']=doc['results'][0]['cosine_similarity'];rejects(doc,'tie-break')
 doc=valid(sorted(IDS,reverse=True));doc['results'][1]['cosine_similarity']=math.nextafter(doc['results'][0]['cosine_similarity'],-math.inf);assert validate_ranking(doc,call_id='call',expected_candidate_set_sha256=SET_HASH)['exact_tie_count']==0
def test_historical_a3_e0_valid_without_byte_change():
 if any(p.resolve()!=p for p in (HIST, INDEX)):
  raise ValueError("El expediente de desarrollo debe ser local")
 if not HIST.exists() or not INDEX.exists():
  pytest.skip("Faltan el estado histórico H26 o los identificadores originales de 50 m")
 ids = [json.loads(row)["candidate_id"] for row in INDEX.read_text().splitlines() if row]
 expected = candidate_id_set_sha256(ids)
 before=HIST.read_bytes();state=json.loads(before);ranking=copy.deepcopy(state['rounds'][0]['ranking']);ranking['call_id']='historical';ranking['candidate_count']=253;result=validate_ranking(ranking,call_id='historical',expected_candidate_set_sha256=expected)
 assert result['candidate_count']==253 and result['candidate_id_set_sha256']==expected and HIST.read_bytes()==before and hashlib.sha256(before).hexdigest()=='4ada2986657d4646ed3f99c41ce953513c4a3c299ef1aaa9ffb62031d1ea59fb'
def test_corruption_is_observable_and_success_idempotent(tmp_path):
 request=tmp_path/'request.json';request.write_text('{}');attempt={'attempt_id':'a','call_id':'call','authorization_sha256':'a'*64,'request_sha256':hashlib.sha256(request.read_bytes()).hexdigest(),'request_path':str(request)};output=tmp_path/'ranking.json';output.write_text(json.dumps(valid()))
 executor=lambda *a,**k:subprocess.CompletedProcess(a[0],0,'ok','');first=run_once(root=tmp_path,attempt=attempt,command=['double'],ranking_path=output,expected_candidate_set_sha256=SET_HASH,executor=executor);second=run_once(root=tmp_path,attempt=attempt,command=['never'],ranking_path=output,expected_candidate_set_sha256=SET_HASH,executor=lambda *a,**k:(_ for _ in()).throw(AssertionError()))
 assert first==second and first['status']=='SUCCEEDED' and first['validation']['scores_finite'] is True
