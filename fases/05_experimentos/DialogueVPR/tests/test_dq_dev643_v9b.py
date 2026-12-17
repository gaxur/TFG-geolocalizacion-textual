import hashlib,json
from pathlib import Path
import subprocess,sys
import pytest

from research.dialoguevpr_visual_v9b import NEUTRAL_ANSWER,VisualV9bError,build_prompt_v9b,materialize_v9b,schema_v9b,validate_v9b
from research.dialoguevpr_visual_worker_v12 import finalize_generated_v12
from research.visual_question_telemetry_v1 import TelemetryRecorder
from tests.freetext_historico import FreeTextDialogueExecutor
from importlib import import_module
VisualV9bQuestionPolicyAdapter = import_module("fases.05_experimentos.DialogueVPR.adaptadores_v9").VisualV9bQuestionPolicyAdapter

ROOT=Path(__file__).resolve().parents[4];FIX=ROOT/'fases/05_experimentos/DialogueVPR/tests/fixtures/visual_v9b';ALIASES=json.loads((FIX/'aliases.json').read_text());CONTEXT=json.loads((FIX/'context.json').read_text());VALID=json.loads((FIX/'raw-ask-valid.json').read_text());MODEL={'model_id':'fixture','revision':'cpu','real_model_inference':False};IDENTITY={'profile_sha256':'a'*64,'authorization_sha256':'b'*64,'request_id':'v9b-fixture'};REQUEST={'request_id':'v9b-fixture'}
def clone(value):return json.loads(json.dumps(value))
def recorder(root):
 r=TelemetryRecorder(root/'telemetry.json',profile_identity=IDENTITY,request_id='v9b-fixture',context_id=CONTEXT['context_id']);r.record_generation_limit(512);r.record_input(image_count=2);r.start_stage('generation');r.record_tokens(30);r.stream_ended();r.complete_stage('generation');return r
def finish(root,payload):return finalize_generated_v12(output_root=root,raw=json.dumps(payload,ensure_ascii=False),output_tokens=30,maximum_new_tokens=512,termination_reason='stop_token',identity=IDENTITY,request=REQUEST,context=CONTEXT,history=[],aliases=ALIASES,schema=schema_v9b(ALIASES),model=MODEL,recorder=recorder(root))

def test_valid_ask_has_internal_contrast_and_public_user_question():
 signal=validate_v9b(VALID,ALIASES,CONTEXT['description_original']);assert signal['deterministic_status']=='eligible_for_independent_pixel_review' and signal['neutral_answer_supported'] is True
 decision=materialize_v9b(VALID,ALIASES,MODEL);assert decision['question']==VALID['public_question'] and decision['question_origin']=='qwen3_vl_visual_v9b';assert decision['candidate_groups']['A']['candidates']==['C1'] and len(decision['selected_evidence'])==2

@pytest.mark.parametrize('mutate,reason',[
 (lambda p:p.update(public_question='¿En la primera imagen la fachada es curva o recta?'),'question:proxy_reference'),
 (lambda p:p.update(public_question='¿La calle tiene un coche o un autobús?'),'question:temporary_feature'),
 (lambda p:p.update(public_question='¿La farmacia tiene un cartel o un toldo?'),'question:mutable_commercial_feature'),
 (lambda p:p.update(public_question='¿La fachada a tu derecha es curva o recta?'),'question:camera_dependent_spatial_relation'),
 (lambda p:p['observations'][1].update(image='I1'),'grounding:image_mismatch'),
 (lambda p:p['groups']['B'].update(candidates=['C1']),'discrimination:overlapping_candidate_groups'),
 (lambda p:p['groups']['B'].update(answer='curva'),'discrimination:identical_answers'),
 (lambda p:p.update(public_question='¿La fachada tiene balcones?'),'discrimination:answers_not_in_question'),
 (lambda p:p.update(stable_feature={'kind':'FACADE_FORM','text':'calle pavimentada'}),'question:target_already_known'),
 (lambda p:p['observations'][0].update(reliability='LOW'),'grounding:observation_not_reliable_positive'),
 (lambda p:p['observations'][0].update(perspective_dependency='UNKNOWN'),'grounding:perspective_not_resolved'),
 (lambda p:p['observations'][0].update(osm_evidence=['O3']),'grounding:osm_mismatch'),
 (lambda p:p['observations'][0].update(osm_evidence=['O4']),'grounding:osm_feature_family_mismatch'),
])
def test_adversarial_questions_rejected(mutate,reason):
 payload=clone(VALID);mutate(payload)
 with pytest.raises(VisualV9bError) as error:validate_v9b(payload,ALIASES,CONTEXT['description_original'])
 assert reason in error.value.reasons

def test_neutral_answer_is_structural_and_free_text_compatible():
 assert VALID['neutral_answer']==NEUTRAL_ANSWER and 'no puedo comprobarlo' in VALID['neutral_answer'].casefold();assert VALID['public_question'].endswith('?')

@pytest.mark.parametrize('payload',[
 {'action':'STOP','reason':'NO_SAFE_DISCRIMINATIVE_FEATURE'},
 {'action':'ABSTAIN','reason':'GROUNDING_UNVERIFIABLE'},
])
def test_terminal_decisions_are_valid(payload):assert validate_v9b(payload,ALIASES,CONTEXT['description_original'])['action']==payload['action']

def test_prompt_keeps_comparison_internal_and_user_does_not_see_proxies():
 prompt=build_prompt_v9b(CONTEXT,ALIASES);assert 'persona NO ve las imágenes' in prompt and 'Compara internamente' in prompt and 'No hay cuota mínima' in prompt and CONTEXT['description_original'] in prompt

def test_worker_v12_raw_first_publishes_valid_and_preserves_rejection(tmp_path):
 accepted=finish(tmp_path/'accepted',VALID);assert accepted['outcome']['final_outcome']=='PUBLISHED_ASK' and (tmp_path/'accepted/commit.json').is_file() and (tmp_path/'accepted/raw-output.json').is_file()
 invalid=clone(VALID);invalid['public_question']='¿En la segunda imagen la fachada es curva o recta?';rejected=finish(tmp_path/'rejected',invalid);assert rejected['outcome']['final_outcome']=='VALIDATION_REJECTED' and (tmp_path/'rejected/raw-output.json').is_file() and not (tmp_path/'rejected/commit.json').exists()

class Qwen:
 def transform(self,**kwargs):return {'text':'en'}
class Retriever:
 def __init__(self):self.calls=0
 def retrieve(self,**kwargs):self.calls+=1;return {'gallery_id':'madrid-50m','results':[{'rank':i,'candidate_id':f'n{i:03d}','cosine_similarity':1-i/1000} for i in range(1,254)]}
class Builder:
 def __call__(self,**kwargs):return {'stage':kwargs['stage'],'ranking_top1':kwargs['ranking']['results'][0]['candidate_id'],'history_count':len(kwargs['literal_history'])}
class Invoke:
 def __init__(self):self.calls=[]
 def __call__(self,request):
  self.calls.append(request);stage=request['stage'];question=f'¿La fachada observada en {stage} es curva o recta?';outcome={'schema_version':'1.0','contract_version':'question-policy-outcome-v2','outcome_id':'fixture','execution':{'status':'SUCCEEDED','completed_stage':'publication','error':None},'generation':{'action':'ASK','raw_output_sha256':'a'*64,'raw_question':question,'raw_preserved':True},'validation':{'status':'PASSED','stage':'grounding_v9b','reason_codes':[]},'publication':{'action':'ASK','question':question,'question_sha256':hashlib.sha256(question.encode()).hexdigest(),'reason':None},'final_outcome':'PUBLISHED_ASK','legacy_projection':{'action':'ASK','error_kind':None},'lineage':{}}
  return {'outcome':outcome,'response':{'decision':{'question_type':'free_text_visual_contrast','stable_feature':{'kind':'FACADE_FORM'},'candidate_groups':{'A':['n001'],'B':['n002']},'selected_evidence':[{'candidate_ref':'C1','image_ref':'I1'}]}},'raw':{'literal':question},'telemetry':{'fixture':True}}

def test_v9b_adapter_runs_after_each_updated_ranking_and_preserves_literals():
 invoke=Invoke();policy=VisualV9bQuestionPolicyAdapter(identity={'policy_id':'v9b-fixture'},context_builder=Builder(),invoke=invoke);retriever=Retriever();core=FreeTextDialogueExecutor(qwen=Qwen(),retriever=retriever,question_policy=policy);state=core.start(query_id='NDEV-LOOP',description='Descripción independiente')
 first=state['turns'][0]['question']['literal'];state=core.answer(state=state,answer_literal='No puedo determinarlo.');assert len(invoke.calls)==2 and retriever.calls==2 and invoke.calls[1]['literal_history'][0]['answer']['literal']=='No puedo determinarlo.' and state['stages'][1]['stage']=='E1' and state['turns'][0]['question']['literal']==first

def test_v8_v9a_v10_v11_remain_unmodified():
 assert hashlib.sha256((ROOT/'research/dialoguevpr_visual_grounding_v8.py').read_bytes()).hexdigest()=='3b259666eb183763b2561290150c566c4607511a0eb128202ed6d024223e4a73'
 assert hashlib.sha256((ROOT/'research/dialoguevpr_visual_v9a.py').read_bytes()).hexdigest()=='4a24a6a45f0f881e267f5aa1b6d7ab2bb5801579e64998efbc1efe41972a6352'
 assert hashlib.sha256((ROOT/'scripts/qwen3_vl_visual_question_worker_v10.py').read_bytes()).hexdigest()=='3a255be5d56ed84904c5c8b0f794cee814509233a9d9c60bb7026849c4d95546'
 assert hashlib.sha256((ROOT/'scripts/qwen3_vl_visual_question_worker_v11.py').read_bytes()).hexdigest()=='57d9cbc1a15a00a30d9ce2ba7cd5896ae6338364df5892b66d390cbbd52e0a8f'

def test_worker_v12_is_explicit_raw_first_and_gates_before_torch():
 source=(ROOT/'scripts/qwen3_vl_visual_question_worker_v12.py').read_text();support=(ROOT/'research/dialoguevpr_visual_worker_v12.py').read_text();assert 'import torch' in source and source.index('validate_inputs(a)')<source.index('import torch') and 'exec(compile' not in source and 'finalize_generated_v12' in source;assert support.index('persist_raw_v8(output_root=')<support.index('validate_v9b(payload') and 'automatic_retries": 0' in support

def pilot_inputs(tmp_path):
 cache=tmp_path/'cache/images';cache.mkdir(parents=True);accepted={};features={}
 ranking={'gallery_id':'madrid-50m','results':[{'rank':i,'candidate_id':f'n{i:03d}','cosine_similarity':1-i/1000} for i in range(1,254)]}
 for index in (1,2):
  data=f'image-{index}'.encode();path=cache/f'i{index}.jpg';path.write_bytes(data);accepted[f'n{index:03d}']={'image_id':f'ndev-img-{index}','image_sha256':hashlib.sha256(data).hexdigest(),'logical_path':f'images/i{index}.jpg','size_bytes':len(data),'sequence_id':f'seq-{index}','geometry_compatibility':'supported','evidence_role':'strict_interior'};features[f'n{index:03d}']=[{'feature':'facade','source_refs':[f'way/fixture-{index}'],'ambiguous':False}]
 paths={}
 for name,doc in (('ranking.json',ranking),('accepted.json',accepted),('features.json',features)):
  paths[name]=tmp_path/name;paths[name].write_text(json.dumps(doc))
 return paths,cache.parent

def test_pilot_preparation_is_ndev_only_zero_budget_and_no_model_output(tmp_path):
 paths,cache=pilot_inputs(tmp_path);out=tmp_path/'pilot';cmd=[sys.executable,'-m', 'fases.05_experimentos.DialogueVPR.scripts.prepare_dq_dev643_v9b_pilot','--query-id','NDEV-001','--description','Veo edificios junto a una calle.','--ranking',str(paths['ranking.json']),'--accepted-evidence',str(paths['accepted.json']),'--f3-features',str(paths['features.json']),'--cache-root',str(cache),'--output-root',str(out)];result=subprocess.run(cmd,capture_output=True,text=True);assert result.returncode==0,result.stderr
 auth=json.loads((out/'authorization.request.json').read_text());manifest=json.loads((out/'manifest.json').read_text());assert auth['maximum_calls']==auth['maximum_model_loads']==auth['maximum_physical_inferences']==0 and auth['approved'] is False and manifest['models_loaded']==manifest['physical_inferences']==0 and not (out/'worker').exists()

def test_pilot_preparation_rejects_h28_before_output(tmp_path):
 paths,cache=pilot_inputs(tmp_path);out=tmp_path/'forbidden';cmd=[sys.executable,'-m', 'fases.05_experimentos.DialogueVPR.scripts.prepare_dq_dev643_v9b_pilot','--query-id','H28','--description','Descripción','--ranking',str(paths['ranking.json']),'--accepted-evidence',str(paths['accepted.json']),'--f3-features',str(paths['features.json']),'--cache-root',str(cache),'--output-root',str(out)];result=subprocess.run(cmd,capture_output=True,text=True);assert result.returncode!=0 and 'NDEV' in result.stderr and not out.exists()
