from importlib import import_module
import json
from pathlib import Path
import pytest
from research.dialoguevpr_visual_contract_v6 import schema_v6
from research.dialoguevpr_visual_v9a import VisualV9aError,build_prompt_v9a,redundancy_signal,validate_v9a
from research.dialoguevpr_visual_worker_v11 import finalize_generated_v11
from research.visual_question_telemetry_v1 import TelemetryRecorder
from src.tfg_phase0.question_policy_outcome_v2 import build_outcome,from_v10_artifacts,legacy_projection
from src.tfg_phase0.question_policy import QuestionPolicyDecision,normalize_visual_outcome_v2
from tests.freetext_historico import FreeTextDialogueExecutor

visual_evidence_v9a = import_module("fases.05_experimentos.DialogueVPR.visual_evidence_v9a")
audit_coverage = visual_evidence_v9a.audit_coverage
select_adaptive_v9a = visual_evidence_v9a.select_adaptive_v9a
ROOT = Path(__file__).resolve().parents[4]


@pytest.fixture
def lote_v9a(archivo_dq):
    folder = archivo_dq("dq-dev615-h27-v8-readiness-v1")
    return tuple(json.loads((folder / name).read_text(encoding="utf-8"))
                 for name in ("aliases.json", "context.json", "request.json"))


def ask(aliases, question):
    evidence = []
    for candidate in list(aliases["candidates"])[:2]:
        selected = [k for k, row in aliases["osm_descriptions"].items() if row["candidate_alias"] == candidate]
        evidence.append(dict(candidate=candidate, image=aliases["candidate_images"][candidate][0], osm_evidence=selected[:1]))
    return dict(action="ASK", question=question, selected_evidence=evidence)


def finish(root, payload, lote):
    aliases, context, request = lote
    identity = dict(profile_sha256="a"*64, authorization_sha256="b"*64, request_id=request["request_id"])
    recorder = TelemetryRecorder(root / "telemetry.json", profile_identity=identity,
                                 request_id=request["request_id"], context_id=context["context_id"])
    recorder.record_generation_limit(512)
    recorder.record_input(image_count=2)
    recorder.start_stage("generation")
    recorder.record_tokens(20)
    recorder.stream_ended()
    recorder.complete_stage("generation")
    return finalize_generated_v11(
        output_root=root, raw=json.dumps(payload, ensure_ascii=False), output_tokens=20, maximum_new_tokens=512,
        termination_reason="stop_token", identity=identity, request=request, context=context, history=[],
        aliases=aliases, schema=schema_v6(aliases), model=dict(model_id="fixture", revision="cpu", real_model_inference=False),
        recorder=recorder,
    )


def test_outcome_v2_matrix():
 ask_out=build_outcome(execution={'status':'SUCCEEDED','completed_stage':'publication','error':None},generation={'action':'ASK','raw_output_sha256':'a'*64,'raw_question':'¿Rampa?','raw_preserved':True},validation={'status':'PASSED','stage':'grounding_v9a','reason_codes':[]},publication={'action':'ASK','question':'¿Rampa?','question_sha256':__import__('hashlib').sha256('¿Rampa?'.encode()).hexdigest(),'reason':None},final_outcome='PUBLISHED_ASK',lineage={});assert legacy_projection(ask_out)['action']=='ASK'
 for action in ('STOP','ABSTAIN'):
  out=build_outcome(execution={'status':'SUCCEEDED','completed_stage':'publication','error':None},generation={'action':action,'raw_output_sha256':'a'*64,'raw_question':None,'raw_preserved':True},validation={'status':'NOT_APPLICABLE','stage':None,'reason_codes':[]},publication={'action':action,'question':None,'question_sha256':None,'reason':'reason'},final_outcome=action,lineage={});assert legacy_projection(out)['action']==action
 rejected=from_v10_artifacts(raw_document={'raw_output':json.dumps({'action':'ASK','question':'¿X?'}),'raw_output_sha256':'a'*64},failure={'failure_stage':'post_raw_persistence_validation','reasons':['question:unsafe']},telemetry={});assert rejected['final_outcome']=='VALIDATION_REJECTED' and legacy_projection(rejected)['action']=='ERROR'
 technical=from_v10_artifacts(failure={'failure_stage':'model_load','reasons':[]},telemetry={});assert technical['final_outcome']=='TECHNICAL_FAILURE'
def test_outcome_impossible_invariants_rejected():
 with pytest.raises(ValueError):build_outcome(execution={'status':'SUCCEEDED','completed_stage':'generation','error':None},generation={'action':'ASK','raw_output_sha256':'a'*64,'raw_question':'x','raw_preserved':True},validation={'status':'REJECTED','stage':'gate','reason_codes':['x']},publication={'action':'ASK','question':'¿X?','question_sha256':__import__('hashlib').sha256('¿X?'.encode()).hexdigest(),'reason':None},final_outcome='VALIDATION_REJECTED',lineage={})
@pytest.mark.parametrize('q',['¿Hay una torre a mi izquierda?','¿Hay una rampa a mi derecha?','¿Hay un arco delante de mí?','¿Hay columnas detrás de mí?'])
def test_v9a_rejects_egocentric_variants(q, lote_v9a):
 A, C, _ = lote_v9a
 with pytest.raises(Exception,match='camera_dependent_spatial_relation'):validate_v9a(ask(A, q),A,'Veo una calle')
def test_v9a_rejects_redundancy_but_respects_negation(lote_v9a):
 A, C, _ = lote_v9a
 q='¿Hay una rampa de piedra con dos señales circulares?';d='Veo una rampa de piedra con dos señales circulares.';assert redundancy_signal(q,d)['redundant_user_fact'] is True
 with pytest.raises(VisualV9aError,match='redundant_with_user_description'):validate_v9a(ask(A, q),A,d)
 assert redundancy_signal('¿Hay una rampa de piedra?','No hay una rampa de piedra.')['redundant_user_fact'] is False
def test_prompt_has_single_description_and_separates_evidence(lote_v9a):
 A, C, _ = lote_v9a
 context={**C,'description_original':'DESCRIPCION_UNICA','history':[],'candidates':[]};p=build_prompt_v9a(context,A);assert p.count('DESCRIPCION_UNICA')==1 and 'NO EVIDENCIA VISUAL' in p and 'exactamente una pregunta nueva' in p
def test_worker_v11_publishes_valid_and_classifies_rejection(tmp_path, lote_v9a):
 A, C, _ = lote_v9a
 valid=finish(tmp_path/'valid',ask(A, '¿Hay una rampa de piedra con dos señales circulares?'), lote_v9a);assert valid['outcome']['final_outcome']=='PUBLISHED_ASK' and (tmp_path/'valid/commit.json').is_file()
 rejected=finish(tmp_path/'reject',ask(A, "¿Hay una farmacia a mi izquierda con un cartel que dice 'Farmacia'?"), lote_v9a);assert rejected['outcome']['final_outcome']=='VALIDATION_REJECTED';assert (tmp_path/'reject/raw-output.json').is_file() and (tmp_path/'reject/outcome.json').is_file() and not (tmp_path/'reject/commit.json').exists()
def ranking():return {'results':[{'rank':i,'candidate_id':f'c{i:03d}','cosine_similarity':1-i/1000} for i in range(1,254)]}
def test_adaptive_selector_expands_top10_top20_top50(tmp_path):
 cache=tmp_path/'images';cache.mkdir();accepted={};inventory={}
 for rank in (12,14,17,29):
  cid=f'c{rank:03d}';data=f'i{rank}'.encode();path=cache/f'{rank}.jpg';path.write_bytes(data);accepted[cid]={'image_id':str(rank),'image_sha256':__import__('hashlib').sha256(data).hexdigest(),'logical_path':f'images/{rank}.jpg','size_bytes':len(data),'sequence_id':f's{rank}','geometry_compatibility':'supported','evidence_role':'strict_interior'};inventory[cid]=[{'cache_status':'cached_verified','human_reviewed':True,'review_status':'accept'}]
 audit=audit_coverage(ranking=ranking(),inventory_by_candidate=inventory,accepted_by_candidate=accepted);assert audit['windows']['10']['accepted']==0 and audit['windows']['20']['accepted']==3 and audit['windows']['50']['accepted']==4
 selected=select_adaptive_v9a(ranking=ranking(),accepted_by_candidate=accepted,cache_root=tmp_path);assert selected['selected_window']==50 and len(selected['selected'])==4 and [x['rank'] for x in selected['selected']]==[12,14,17,29]
def test_selector_abstains_when_less_than_two(tmp_path):
 assert select_adaptive_v9a(ranking=ranking(),accepted_by_candidate={},cache_root=tmp_path)['status']=='INSUFFICIENT_VISUAL_COVERAGE'
def test_v8_v10_hashes_unchanged():
 import hashlib
 assert hashlib.sha256((ROOT/'research/dialoguevpr_visual_grounding_v8.py').read_bytes()).hexdigest()=='3b259666eb183763b2561290150c566c4607511a0eb128202ed6d024223e4a73'
 assert hashlib.sha256((ROOT/'scripts/qwen3_vl_visual_question_worker_v10.py').read_bytes()).hexdigest()=='3a255be5d56ed84904c5c8b0f794cee814509233a9d9c60bb7026849c4d95546'
def test_outcome_v2_projection_distinguishes_rejection_and_technical():
 rejected=from_v10_artifacts(raw_document={'raw_output':json.dumps({'action':'ASK','question':'¿X?'}),'raw_output_sha256':'a'*64},failure={'failure_stage':'post_raw_persistence_validation','reasons':['question:unsafe']},telemetry={});rp=normalize_visual_outcome_v2({'outcome':rejected});assert rp['action']=='ERROR' and rp['lineage']['final_outcome']=='VALIDATION_REJECTED' and rp['question_origin']=='validation_rejection'
 technical=from_v10_artifacts(failure={'failure_stage':'model_load','reasons':[]},telemetry={});tp=normalize_visual_outcome_v2({'outcome':technical});assert tp['action']=='ERROR' and tp['lineage']['final_outcome']=='TECHNICAL_FAILURE' and tp['question_origin']=='technical_failure'
class FakeTextQwen:
 def transform(self,**kwargs):return {'text':'en'}
class FakeRankingRetriever:
 def retrieve(self,**kwargs):return {'results':[{'rank':i,'candidate_id':f'c{i}','cosine_similarity':1-i/1000} for i in range(1,254)]}
class Policy:
 identity={'policy_id':'v9a'}
 def __init__(self,outcome):self.outcome=outcome
 def decide(self,**kwargs):
  p=normalize_visual_outcome_v2({'outcome':self.outcome});return QuestionPolicyDecision(action=p['action'],policy_id='v9a',question=p.get('question'),reason=p.get('reason'),question_origin=p.get('question_origin'),lineage=p.get('lineage'),error=p.get('error')).validate()
def test_freetext_validation_rejection_is_terminal_not_technical():
 outcome=from_v10_artifacts(raw_document={'raw_output':json.dumps({'action':'ASK','question':'¿X?'}),'raw_output_sha256':'a'*64},failure={'failure_stage':'post_raw_persistence_validation','reasons':['question:unsafe']},telemetry={});state=FreeTextDialogueExecutor(qwen=FakeTextQwen(),retriever=FakeRankingRetriever(),question_policy=Policy(outcome)).start(query_id='X',description='Descripción');assert state['status']=='completed' and state['stop_reason']=='question_policy_validation_rejected' and state['turns']==[]
def test_freetext_technical_failure_remains_failed():
 outcome=from_v10_artifacts(failure={'failure_stage':'model_load','reasons':[]},telemetry={});state=FreeTextDialogueExecutor(qwen=FakeTextQwen(),retriever=FakeRankingRetriever(),question_policy=Policy(outcome)).start(query_id='X',description='Descripción');assert state['status']=='failed' and state['stop_reason']=='question_policy_technical_error'
