import json
from pathlib import Path
import re

import pytest
from jsonschema import Draft202012Validator

from research.dialogue_visual_compact_d105 import (
    CompactDecisionError,
    build_alias_map,
    build_compact_prompt,
    compact_schema,
    validate_compact,
)

ROOT=Path(__file__).resolve().parents[4]

def context():
 return {'context_id':'ctx','description_original':'Veo una plaza.','description_effective':'I see a square.','history':[],'images':[{'image_id':f'image-real-{n}'} for n in range(1,5)],'candidates':[{'slot_id':f'candidate-{n:02d}','selected_image_ids':[f'image-real-{n}']} for n in range(1,5)]}
def ask(question='¿Ves arcos en la fachada? Si no lo sabes, indícalo.',slots=('C1','C2'),images=('I1','I2')):return {'a':'A','q':question,'c':list(slots),'i':list(images)}

def test_aliases_are_deterministic_allowlisted_and_not_real_ids():
 aliases=build_alias_map(context());assert aliases['slots']=={'C1':'candidate-01','C2':'candidate-02','C3':'candidate-03','C4':'candidate-04'};assert aliases['images']['I1']=='image-real-1';assert aliases['associations']=={'C1':['I1'],'C2':['I2'],'C3':['I3'],'C4':['I4']};assert build_alias_map(context())==aliases

@pytest.mark.parametrize('payload',[{'a':'S','r':'D'},ask(),ask('¿Puedes observar si la fachada principal tiene arcos claramente visibles? Si no lo sabes o no puedes comprobarlo desde tu posición, indícalo.',images=('I1','I2'))])
def test_valid_ask_stop_pass_schema_and_semantics(payload):
 ctx=context();aliases=build_alias_map(ctx);Draft202012Validator(compact_schema(aliases)).validate(payload);result=validate_compact(payload,ctx,aliases);assert result['action'] in {'ASK','STOP'};assert result['generation_contract']=='dialogue-visual-compact-decision-v1'

@pytest.mark.parametrize('payload',[
 {'a':'A','q':'¿Ves arcos?','c':['C1','C2'],'i':['I1','I2']},
 {'a':'A','q':'¿Ves arcos? Si no lo sabes, indícalo.','c':['C1','C2'],'i':['I9']},
 {'a':'A','q':'¿Ves arcos? Si no lo sabes, indícalo.','c':[],'i':['I1','I2']},
 {'a':'A','q':'¿Ves C1 o image-real-1? Si no lo sabes, indícalo.','c':['C1','C2'],'i':['I1','I2']},
 {'a':'A','q':'¿Está en 40.4167, -3.7058? Si no lo sabes, indícalo.','c':['C1','C2'],'i':['I1','I2']},
 {'a':'A','q':'¿Ves arcos? Si no lo sabes, indícalo.','c':['C1','C2'],'i':['I3','I4']},
 {'a':'S','r':'O'},
])
def test_invalid_outputs_fail_closed(payload):
 ctx=context();aliases=build_alias_map(ctx)
 with pytest.raises((CompactDecisionError,Exception)):validate_compact(payload,ctx,aliases)

def test_question_maximum_and_unknown_unobservable():
 ctx=context();aliases=build_alias_map(ctx);valid='¿'+('fachada con arcos visibles '*5)+'? Si no puedes comprobarlo, indícalo.';assert len(valid)<=180;assert validate_compact(ask(valid),ctx,aliases)['action']=='ASK';too_long='¿'+'x'*180+'? Si no lo sabes, indícalo.'
 with pytest.raises(CompactDecisionError):validate_compact(ask(too_long),ctx,aliases)

def test_incomplete_and_unclosed_json_are_rejected():
 for raw in ('{"a":"A"','{"a":"A","q":"sin cerrar}'):
  with pytest.raises(json.JSONDecodeError):json.loads(raw)

def test_repeated_question_is_rejected():
 ctx=context();question='¿Ves arcos en la fachada? Si no lo sabes, indícalo.';ctx['history']=[{'question':question,'answer_literal':'No lo sé.'}]
 with pytest.raises(CompactDecisionError):validate_compact(ask(question),ctx,build_alias_map(ctx))

def test_prompt_uses_only_aliases_and_preserves_free_answer_semantics():
 ctx=context();aliases=build_alias_map(ctx);prompt=build_compact_prompt(ctx,aliases);assert 'C1=I1' in prompt;assert 'image-real' not in prompt;assert 'candidate-01' not in prompt;assert 'no lo sé' in prompt;assert 'JSON compacta' in prompt

def test_static_schema_matches_dynamic_four_slot_schema():
    static=json.loads((ROOT/'schemas/dialogue_visual_compact_decision_d105.schema.json').read_text());dynamic=compact_schema(build_alias_map(context()));assert static==dynamic


def test_xgrammar_real_tokenizer_accepts_compact_ask_stop_and_rejects_incomplete():
 xgr=pytest.importorskip('xgrammar');model='/home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8';
 if not Path(model).is_dir():pytest.skip('tokenizer local ausente')
 from transformers import AutoTokenizer
 from src.tfg_phase0.xgrammar_guidance import build_xgrammar_profile,compile_json_schema
 tokenizer=AutoTokenizer.from_pretrained(model,local_files_only=True);schema=compact_schema(build_alias_map(context()));compiled=compile_json_schema(build_xgrammar_profile(tokenizer=tokenizer,vocab_size=151936,stop_token_ids=(151643,151645)),schema)
 for payload in ({'a':'S','r':'D'},ask()):
  matcher=xgr.GrammarMatcher(compiled)
  for token in tokenizer.encode(json.dumps(payload,ensure_ascii=False,separators=(',',':')),add_special_tokens=False):assert matcher.accept_token(token)
  assert matcher.is_completed();assert matcher.accept_token(151645);assert matcher.is_terminated()
 matcher=xgr.GrammarMatcher(compiled)
 for token in tokenizer.encode('{"a":"A","q":"sin cerrar',add_special_tokens=False):
  if not matcher.accept_token(token):break
 assert not matcher.is_completed();assert not matcher.accept_token(151645)


def test_xgrammar_blocks_extra_property_and_accepts_cross_field_tokenization():
 xgr=pytest.importorskip('xgrammar');model='/home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8'
 if not Path(model).is_dir():pytest.skip('tokenizer local ausente')
 from transformers import AutoTokenizer
 from src.tfg_phase0.xgrammar_guidance import build_xgrammar_profile,compile_json_schema
 tokenizer=AutoTokenizer.from_pretrained(model,local_files_only=True);compiled=compile_json_schema(build_xgrammar_profile(tokenizer=tokenizer,vocab_size=151936,stop_token_ids=(151643,151645)),compact_schema(build_alias_map(context())))
 valid=json.dumps(ask(),ensure_ascii=False,separators=(',',':'));assert '.\",\"' in valid;matcher=xgr.GrammarMatcher(compiled)
 for token in tokenizer.encode(valid,add_special_tokens=False):assert matcher.accept_token(token)
 assert matcher.is_completed()
 invalid=json.dumps({**ask(),'extra':1},ensure_ascii=False,separators=(',',':'));matcher=xgr.GrammarMatcher(compiled);blocked=False
 for token in tokenizer.encode(invalid,add_special_tokens=False):
  if not matcher.accept_token(token):blocked=True;break
 assert blocked or not matcher.is_completed()


def test_compact_prompt_hash_is_authoritative_in_prepared_request():
 root=Path('/tmp/opencode/d105-compact-questioner-v1')
 if not (root/'request.json').is_file():pytest.skip('paquete D105 aún no materializado')
 request=json.loads((root/'request.json').read_text());import hashlib;assert hashlib.sha256(request['prompt'].encode()).hexdigest()==request['prompt_sha256'];source=(ROOT/'fases/05_experimentos/DialogueVPR/scripts/qwen3_vl_compact_question_worker_d105.py').read_text();assert "request['prompt']" in source;assert 'build_compact_prompt(' not in source
