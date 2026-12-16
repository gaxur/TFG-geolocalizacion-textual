import os
from functools import lru_cache
import copy,json,sys
from pathlib import Path
import pytest
from research.dialoguevpr_qwen3_vl_visual_questions_v1 import POLICY_ID,ScriptedVisualQuestioner,VisualQuestionPolicyError,build_prompt,run_policy
from research.dialoguevpr_visual_evidence_v1 import build_from_frozen_panel
from importlib import import_module

dialoguevpr_visual_iterative_v1 = import_module("fases.05_experimentos.DialogueVPR.research.dialoguevpr_visual_iterative_v1")
VisualDialogueOrchestrator = dialoguevpr_visual_iterative_v1.VisualDialogueOrchestrator
from src.tfg_phase0.interactive_dialogue import F3EvidenceIndex

ROOT = Path(__file__).resolve().parents[5]


@lru_cache(maxsize=1)
def historical_inputs():
    root = Path(os.environ.get("TFG_DQ_ARCHIVE", "/tmp/opencode"))
    pilot = root / "d109-questioner-pilot-v1/package.json"
    ranking = root / "dq-dev55-a0-recovery-v1/run/ranking.json"
    if "TFG_DQ_ARCHIVE" not in os.environ and not pilot.exists() and not ranking.exists():
        pytest.skip("El contraste histórico requiere el panel D10.9 y el ranking DQ-DEV 5.5")
    panel = next(x for x in json.loads(pilot.read_bytes())["panels"] if x["query_id"] == "H26")
    order = json.loads(ranking.read_bytes())
    index = F3EvidenceIndex.load_bundle(ROOT / "data/processed/osm/osm-madrid-pilot-osmxml-sha256-f2152555c742ab5fbe54b02fe7145c144757d00ed3941695856db9a52b983141/f3-madrid-pilot-associations-sha256-5f4af89b9349de792d3a60752a15f227d49b96cdb688a671504e4cf30bf68453")
    features = {
        row["candidate_id"]: [
            {"feature": f.feature, "source_refs": list(f.source_refs), "ambiguous": f.ambiguous}
            for f in index.features(row["candidate_id"])
        ] for row in panel["candidates"]
    }
    return panel, order, features


def fixture(history=()):
    panel, order, features = historical_inputs()
    return build_from_frozen_panel(panel=panel, ranking=order, history=history, cache_root=ROOT/"data/cache/mapillary",
                                   f3_features=features, round_index=len(history))


def test_evidence_selection_is_reproducible_gt_free_and_conservative():
 c,a,p=fixture();c2,a2,p2=fixture();assert c==c2 and a==a2 and p==p2 and len(c['candidates'])==len(c['images'])==3 and c['selection']['ground_truth_used'] is False and c['selection']['pixels_used_for_selection'] is False
 excluded={x['candidate_ref']:x['reason_codes'] for x in c['selection']['excluded']};assert 'S2' in excluded and 'spatially_ambiguous' in excluded['S2'];assert len({x['sequence_id'] for x in c['images']})==3
def test_vlm_selects_pair_question_type_images_osm_and_host_only_suffix():
 c,a,p=fixture();decision={'action':'ASK','question':'¿Puedes observar un rótulo comercial de color rojo?','question_type':'text_or_signage','candidates':['C1','C3'],'images':['I1','I3'],'osm_evidence':list(a['osm'])[:1],'justification':'El rótulo visible distingue las dos evidencias.'};q=ScriptedVisualQuestioner(decision);run=run_policy(context=c,aliases=a,questioner=q,image_paths=p);d=run['decision'];assert d['status']=='ask' and d['question_origin']=='qwen3_vl_visual' and d['question_core']==decision['question'] and d['question'].endswith('Si no lo sabes o no puedes comprobarlo, indícalo.') and d['question_type']=='text_or_signage' and len(q.calls)==1 and run['ranking_unchanged'] is True
 prompt=run['request']['prompt'];assert all(x not in prompt for x in [*[y['candidate_id'] for y in c['candidates']],*[y['image_id'] for y in c['images']]]) and 'cosine_similarity' not in prompt and 'rank' not in prompt.casefold()
def test_abstention_failure_and_explicit_deterministic_fallback_are_distinct():
 c,a,p=fixture();stop=run_policy(context=c,aliases=a,questioner=ScriptedVisualQuestioner({'action':'STOP','reason':'AMBIGUOUS_PROXY_EVIDENCE','justification':'Las evidencias proxy no permiten una diferencia segura.'}),image_paths=p);assert stop['decision']['status']=='abstained' and stop['decision']['question_origin']=='vlm_model_abstention' and stop['call_count']==1
 failed=run_policy(context=c,aliases=a,questioner=ScriptedVisualQuestioner(RuntimeError('worker failed')),image_paths=p);assert failed['decision']['status']=='failed' and failed['decision']['question_origin']=='technical_failure' and failed['automatic_retries']==0
 fallback={'status':'ask','question':'Pregunta determinista? Si no lo sabes o no puedes comprobarlo, indícalo.','question_sha256':'x','question_type':'fallback','candidate_refs':[],'image_refs':[],'osm_refs':[]};fb=run_policy(context=c,aliases=a,questioner=ScriptedVisualQuestioner(RuntimeError('x')),image_paths=p,deterministic_fallback=fallback);assert fb['decision']['question_origin']=='deterministic_fallback' and fb['decision']['fallback']['reason']=='vlm_technical_failure'
def test_leaks_repetition_invalid_refs_gt_and_sealed_sets_fail_closed():
 c,a,p=fixture();base={'action':'ASK','question':'¿Puedes observar una fachada con balcones?','question_type':'visual_attribute','candidates':['C1','C3'],'images':['I1','I3'],'osm_evidence':[],'justification':'Las fachadas presentan rasgos visuales distintos.'}
 for mutate in ('alias','image_word','bad_ref','repeat'):
  d=copy.deepcopy(base);context=copy.deepcopy(c)
  if mutate=='alias':d['question']='¿Puedes observar C1?'
  if mutate=='image_word':d['question']='¿Qué aparece en la imagen?'
  if mutate=='bad_ref':d['images']=['I1','I2']
  if mutate=='repeat':context['history']=[{'question':d['question'],'answer_literal':'sí'}]
  run=run_policy(context=context,aliases=a,questioner=ScriptedVisualQuestioner(d),image_paths=p);assert run['decision']['status']=='failed'
 contaminated=copy.deepcopy(c);contaminated['ground_truth']={'candidate':'x'}
 with pytest.raises(VisualQuestionPolicyError):run_policy(context=contaminated,aliases=a,questioner=ScriptedVisualQuestioner(base),image_paths=p)
 contaminated=copy.deepcopy(c);contaminated['note']='H38'
 with pytest.raises(VisualQuestionPolicyError):run_policy(context=contaminated,aliases=a,questioner=ScriptedVisualQuestioner(base),image_paths=p)
def test_iterative_flow_accumulates_literal_answer_and_refreshes_ranking():
 panel, ranking, _ = historical_inputs()
 contexts=[]
 class Text:
  def __init__(self):self.calls=[]
  def update(self,**kw):self.calls.append(kw);return {'text':f"EN{kw['round_index']}",'ranking':ranking,'ranking_sha256':str(kw['round_index'])}
 class Visual:
  def build(self,**kw):
   history=[{'question':x['question']['literal'],'answer_literal':x['answer']['literal']} for x in kw['turns'] if x.get('answer')];return fixture(history)
 decisions=[{'action':'ASK','question':'¿Puedes observar un rótulo rojo?','question_type':'text_or_signage','candidates':['C1','C3'],'images':['I1','I3'],'osm_evidence':[],'justification':'El rótulo distingue visualmente los candidatos.'},{'action':'ASK','question':'¿Puedes observar balcones con barandillas negras?','question_type':'visual_attribute','candidates':['C1','C2'],'images':['I1','I2'],'osm_evidence':[],'justification':'Las barandillas son un atributo visual contrastable.'},{'action':'ASK','question':'¿Puedes observar una fachada de piedra clara?','question_type':'visual_attribute','candidates':['C2','C3'],'images':['I2','I3'],'osm_evidence':[],'justification':'El material aparente separa las evidencias visuales.'}];text=Text();questioner=ScriptedVisualQuestioner(decisions);o=VisualDialogueOrchestrator(text_retrieval=text,visual_context=Visual(),questioner=questioner);s=o.start(query_id='H26-visual-pilot',description=panel['description_es']);s=o.answer(s,'Veo un rótulo rojo junto a una puerta.');assert len(text.calls)==2 and text.calls[1]['turns'][0]['answer']['literal']=='Veo un rótulo rojo junto a una puerta.' and len(s['stages'])==2 and all(x['question_run']['ranking_unchanged'] for x in s['stages'])
 s=o.answer(s,'No puedo distinguir otro rótulo.');s=o.answer(s,'Veo balcones negros.');assert s['status']=='completed' and s['stop_reason']=='max_questions_reached_after_final_ranking' and len(s['stages'])==4 and len(questioner.calls)==3 and s['stages'][-1]['question_run'] is None
def test_policy_import_does_not_load_model_frameworks():
 assert 'torch' not in sys.modules and 'transformers' not in sys.modules
