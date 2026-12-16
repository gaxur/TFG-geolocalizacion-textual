import json
from pathlib import Path
import pytest
from research.dialoguevpr_visual_grounding_v3 import VisualGroundingValidationError
from research.dialoguevpr_visual_materialization_v4 import JUSTIFICATION_MAX,QUESTION_MAX,decision_schema_v4,legacy_v1_projection,materialize_direct_v3,validate_text_integrity
ALIASES=json.loads(Path('/tmp/opencode/dq-dev69-h26-visual-pilot-v1/aliases.json').read_text());CONTEXT=json.loads(Path('/tmp/opencode/dq-dev69-h26-visual-pilot-v1/context.json').read_text());MODEL={'model_id':'fixture','revision':'x','real_model_inference':False}
def payload(question='¿Ves fachadas curvas o rectas, ambas, ninguna o no puedes comprobarlo?',justification='La pregunta contrasta formas arquitectónicas que pueden distinguir ambos entornos.'):
 return {'action':'ASK','question':question,'question_type':'object_presence','selected_evidence':[{'candidate':'C1','image':'I1','osm_evidence':['O1','O2','O3','O4']},{'candidate':'C4','image':'I4','osm_evidence':['O9','O10','O11','O12','O13']}],'justification':justification}
def test_direct_v3_materializes_nine_osm_losslessly():
 d=materialize_direct_v3(payload(),CONTEXT,ALIASES,MODEL);assert len(d['osm_refs'])==9 and d['compatibility_projection']=={'contract':'visual-question-flat-refs-v1','lossless':True,'osm_ref_count':9};assert d['selected_evidence'][0]['osm_refs']==['O1','O2','O3','O4'] and d['selected_evidence'][1]['osm_refs']==['O9','O10','O11','O12','O13']
def test_existing_flat_consumer_fields_are_preserved():
 d=materialize_direct_v3(payload(),CONTEXT,ALIASES,MODEL);assert d['candidate_refs']==['C1','C4'] and d['image_refs']==['I1','I4'] and d['question_origin']=='qwen3_vl_visual'
def test_legacy_projection_rejects_loss_instead_of_truncating():
 d=materialize_direct_v3(payload(),CONTEXT,ALIASES,MODEL)
 with pytest.raises(VisualGroundingValidationError,match='lossy_conversion_required'):legacy_v1_projection(d)
def test_complete_text_above_old_limits_passes():
 q='¿Puedes indicar si predominan fachadas curvas o edificios rectos y, si no encaja ninguna opción, responder ambas, ninguna o no puedes comprobarlo?';j='La pregunta contrasta la forma general de las fachadas y la presencia de balcones, rasgos arquitectónicos que podrían ayudar a distinguir ambos entornos sin asumir que sean visibles desde la posición exacta.';assert len(q)>140 and len(j)>140;validate_text_integrity(payload(q,j))
def test_schema_uses_controlled_300_500_limits():
 schema=decision_schema_v4(ALIASES);ask=schema['oneOf'][0];assert ask['properties']['question']['maxLength']==QUESTION_MAX==300 and ask['properties']['justification']['maxLength']==JUSTIFICATION_MAX==500
@pytest.mark.parametrize('field,value',[('question','¿Ves fachadas curvas o rectas, ambas, ninguna o no puedes comprobarlo'),('question','¿Ves fachadas curvas o edificios con un acabado de tonos n?'),('justification','La pregunta contrasta fachadas curvas y edificios con')])
def test_incomplete_or_fragmented_text_rejected(field,value):
 p=payload();p[field]=value
 with pytest.raises(Exception):validate_text_integrity(p)
def test_comparative_requires_neutral_answer_options():
 with pytest.raises(Exception,match='comparative_missing_neutral_answer'):validate_text_integrity(payload('¿Ves fachadas curvas o edificios rectos?'))
def test_noncomparative_presence_question_remains_valid():validate_text_integrity(payload('¿Ves algún edificio con fachada curva?'))
def test_stop_and_abstention_materialize():
 p={'action':'STOP','reason':'AMBIGUOUS_PROXY_EVIDENCE','justification':'La evidencia no permite distinguir ambos entornos.'};d=materialize_direct_v3(p,CONTEXT,ALIASES,MODEL);assert d['status']=='abstained' and d['abstention_reason']=='AMBIGUOUS_PROXY_EVIDENCE'
def test_dq69_real_raw_passes_grounding_but_fails_text_integrity():
 p=json.loads(json.loads(Path('/tmp/opencode/dq-dev69-h26-visual-run-v1/worker/raw-output.json').read_text())['raw_output'])
 with pytest.raises(Exception):materialize_direct_v3(p,CONTEXT,ALIASES,MODEL)
