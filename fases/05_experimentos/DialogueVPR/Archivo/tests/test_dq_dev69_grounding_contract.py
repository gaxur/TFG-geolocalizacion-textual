import json
from pathlib import Path
import pytest
from jsonschema import Draft202012Validator
from research.dialoguevpr_visual_grounding_v3 import VisualGroundingValidationError,decision_schema_v3,validate_and_adapt_v3
from research.dialoguevpr_visual_semantic_v2 import VisualSemanticValidationError
ALIASES=json.loads(Path('/tmp/opencode/dq-dev68-h26-visual-pilot-v1/aliases.json').read_text())
def ask(rows=None,justification='La pregunta contrasta rasgos que pueden distinguir ambos entornos.'):
 return {'action':'ASK','question':'¿Ves un edificio de esquina con fachada curva?','question_type':'object_presence','selected_evidence':rows or [{'candidate':'C1','image':'I1','osm_evidence':['O1','O4']},{'candidate':'C3','image':'I3','osm_evidence':['O5','O8']}],'justification':justification}
def test_schema_branches_restrict_image_and_osm_per_candidate():
 schema=decision_schema_v3(ALIASES);ask_branch=schema['oneOf'][0];branches=ask_branch['properties']['selected_evidence']['items']['oneOf'];c1=next(x for x in branches if x['properties']['candidate']['const']=='C1');assert c1['properties']['image']['enum']==['I1'] and set(c1['properties']['osm_evidence']['items']['enum'])=={'O1','O2','O3','O4'}
def test_valid_grounding_adapts_without_rewriting_text():
 payload=ask();result=validate_and_adapt_v3(payload,ALIASES);assert result['candidates']==['C1','C3'] and result['images']==['I1','I3'] and result['question']==payload['question'] and result['justification']==payload['justification']
def test_third_candidate_osm_rejected_by_schema_and_host():
 payload=ask([{'candidate':'C1','image':'I1','osm_evidence':['O1','O5']},{'candidate':'C2','image':'I2','osm_evidence':[]}]);assert list(Draft202012Validator(decision_schema_v3(ALIASES)).iter_errors(payload))
 with pytest.raises(VisualGroundingValidationError,match='osm_mismatch'):validate_and_adapt_v3(payload,ALIASES)
def test_wrong_image_duplicate_candidates_and_osm_rejected():
 cases=[ask([{'candidate':'C1','image':'I2','osm_evidence':['O1']},{'candidate':'C3','image':'I3','osm_evidence':['O5']}]),ask([{'candidate':'C1','image':'I1','osm_evidence':['O1']},{'candidate':'C1','image':'I1','osm_evidence':['O2']}]),ask([{'candidate':'C1','image':'I1','osm_evidence':['O1']},{'candidate':'C3','image':'I3','osm_evidence':['O1']}])]
 for payload in cases:
  with pytest.raises(VisualGroundingValidationError):validate_and_adapt_v3(payload,ALIASES)
def test_structured_aliases_allowed_but_justification_alias_rejected():
 validate_and_adapt_v3(ask(),ALIASES)
 with pytest.raises(VisualSemanticValidationError):validate_and_adapt_v3(ask(justification='C1/I1 contrasta con C3/I3.'),ALIASES)
def test_missing_or_repeated_refs_and_unclear_utility():
 bad=ask();bad['selected_evidence'][0]['osm_evidence']=['O1','O1'];assert list(Draft202012Validator(decision_schema_v3(ALIASES)).iter_errors(bad))
 with pytest.raises(VisualGroundingValidationError,match='duplicate_osm'):validate_and_adapt_v3(bad,ALIASES)
 with pytest.raises(VisualGroundingValidationError,match='discriminative_utility_unclear'):validate_and_adapt_v3(ask(justification='La pregunta se basa en rasgos visuales.'),ALIASES)
def test_stop_valid_and_no_selected_evidence_required():assert validate_and_adapt_v3({'action':'STOP','reason':'AMBIGUOUS_PROXY_EVIDENCE','justification':'La evidencia aproximada no permite distinguir los entornos.'},ALIASES)['action']=='STOP'
def test_dq68_regression_cannot_satisfy_v3_schema():
 payload=json.loads(json.loads(Path('/tmp/opencode/dq-dev68-h26-visual-run-v1/worker/raw-output.json').read_text())['raw_output']);assert list(Draft202012Validator(decision_schema_v3(ALIASES)).iter_errors(payload))
