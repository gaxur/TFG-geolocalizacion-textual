import hashlib,json
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from research.dialogue_visual_compact_d105 import build_alias_map
from research.dialogue_visual_uncertainty_d106 import CORE_MAX,FINAL_MAX,POLICY_ID,UNCERTAINTY_SUFFIX,UncertaintyPolicyError,build_prompt,core_schema,materialize,strip_host_suffix

def context():return {'context_id':'ctx','description_original':'Veo una plaza.','description_effective':'I see a square.','history':[],'images':[{'image_id':f'image-{n}'} for n in range(1,5)],'candidates':[{'slot_id':f'candidate-{n:02d}','selected_image_ids':[f'image-{n}']} for n in range(1,5)]}
def ask(q='¿Ves arcos en la fachada?',c=('C1','C2'),i=('I1','I2')):return {'a':'A','q':q,'c':list(c),'i':list(i)}

def test_host_adds_uncertainty_without_changing_core_or_grounding():
 ctx=context();aliases=build_alias_map(ctx);result=materialize(ask(),ctx,aliases);assert result['question_core']=='¿Ves arcos en la fachada?';assert result['question']==f"¿Ves arcos en la fachada? {UNCERTAINTY_SUFFIX}";assert result['grounding']['slot_refs']==['C1','C2'];assert result['grounding']['resolved_image_ids']==['image-1','image-2'];assert result['materialization_policy']==POLICY_ID;assert result['question_core_sha256']==hashlib.sha256(result['question_core'].encode()).hexdigest();assert len(result['question'])<=FINAL_MAX

def test_existing_exact_suffix_is_not_duplicated():
 ctx=context();aliases=build_alias_map(ctx);payload=ask(f"¿Ves arcos en la fachada? {UNCERTAINTY_SUFFIX}");result=materialize(payload,ctx,aliases);assert result['question'].count(UNCERTAINTY_SUFFIX)==1;assert result['question_core']=='¿Ves arcos en la fachada?'

@pytest.mark.parametrize('payload',[ask('¿C1 tiene arcos?'),ask('¿Está en 40.4167, -3.7058?'),ask('texto sin interrogación'),ask('¿?'),ask(c=('C1','C2'),i=('I3','I4'))])
def test_invalid_core_or_refs_fail(payload):
 with pytest.raises(UncertaintyPolicyError):materialize(payload,context(),build_alias_map(context()))

def test_core_and_final_length_boundaries():
 ctx=context();aliases=build_alias_map(ctx);core='¿'+('x'*(CORE_MAX-2))+'?';result=materialize(ask(core),ctx,aliases);assert len(result['question'])<=FINAL_MAX
 too='¿'+('x'*(CORE_MAX-1))+'?'
 with pytest.raises(UncertaintyPolicyError):materialize(ask(too),ctx,aliases)

def test_repetition_compares_core_not_common_suffix():
 ctx=context();ctx['history']=[{'question':f"¿Ves arcos en la fachada? {UNCERTAINTY_SUFFIX}",'answer_literal':'No lo sé.'}];aliases=build_alias_map(ctx)
 with pytest.raises(UncertaintyPolicyError):materialize(ask('¿Ves arcos en la fachada?'),ctx,aliases)
 assert materialize(ask('¿La fachada tiene columnas?'),ctx,aliases)['action']=='ASK'

def test_stop_has_no_question_or_suffix():
 result=materialize({'a':'S','r':'D'},context(),build_alias_map(context()));assert result['action']=='STOP';assert result['question'] is None;assert 'uncertainty_clause' not in result

def test_json_incomplete_and_materialization_failure():
 with pytest.raises(json.JSONDecodeError):json.loads('{"a":"A","q":"sin cerrar')
 with pytest.raises(UncertaintyPolicyError):materialize({'a':'A','q':'¿Ves arcos?','c':['C1','C2'],'i':['I9']},context(),build_alias_map(context()))

def test_prompt_explicitly_assigns_suffix_to_host_and_is_hashable():
 prompt=build_prompt(context(),build_alias_map(context()));assert 'host la añadirá' in prompt;assert UNCERTAINTY_SUFFIX not in prompt;assert 'C1=I1' in prompt;assert hashlib.sha256(prompt.encode()).hexdigest()

def test_static_and_dynamic_schema_match():
 root=Path(__file__).resolve().parents[4];static=json.loads((root/'schemas/dialogue_visual_core_decision_d106.schema.json').read_text());assert static==core_schema(build_alias_map(context()));Draft202012Validator(static).validate(ask())

def test_materialized_decision_hash_and_policy_are_stable():
 ctx=context();aliases=build_alias_map(ctx);first=materialize(ask(),ctx,aliases);second=materialize(ask(),ctx,aliases);assert first==second;copy=dict(first);digest=copy.pop('decision_sha256');import hashlib;from research.dialogue_visual_uncertainty_d106 import canonical;assert digest==hashlib.sha256(canonical(copy)).hexdigest();assert first['uncertainty_clause']=={'text':UNCERTAINTY_SUFFIX,'added_by':'host','version':'v1'}

def test_policy_file_matches_constants():
 root=Path(__file__).resolve().parents[4];policy=json.loads((root/'fases/05_experimentos/DialogueVPR/config/dialogue_visual_uncertainty_d106_v1.json').read_text());assert policy['policy_id']==POLICY_ID;assert policy['question']['suffix']==UNCERTAINTY_SUFFIX;assert policy['question']['core_max_characters']==CORE_MAX;assert policy['question']['final_max_characters']==FINAL_MAX;assert policy['fixture']['max_new_tokens']==96;assert policy['constraints']['gpu_inference_permitted'] is False
