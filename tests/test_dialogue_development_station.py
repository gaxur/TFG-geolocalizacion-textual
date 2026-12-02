import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.atlas_api.dialogue_development_main import create_development_app
from backend.atlas_api.dialogue_development_sessions import DevelopmentDialogueError, DevelopmentDialogueSessionService, digest


def cohort(path):
    queries=[]
    for qid in ("H26","H27","H28","H29","H31","H33","H36","H37"):
        text=f"Descripción {qid}";queries.append({"query_id":qid,"scene_stratum":f"estrato {qid}","description_es":text,"description_sha256":hashlib.sha256(text.encode()).hexdigest(),"reference_image":{"sha256":"a"*64}})
    value={"contract_version":"dialogue-development-cohort-v1","cohort_id":"cohort","queries":queries};path.write_text(json.dumps(value));return path
def ranking():return {"gallery_id":"madrid-50m","results":[{"rank":i,"candidate_id":f"c{i:03d}","latitude":40+i/10000,"longitude":-3-i/10000,"cosine_similarity":1-i/300} for i in range(1,254)]}
def checkpoint(qid="H27",awaiting=True):
    r=ranking();question="¿Qué ves?";return {"query_id":qid,"status":"awaiting_answer" if awaiting else "completed","stop_reason":None,"rankings_frozen_before_reference_access":True,"turns":[{"index":1,"question":{"question":question,"question_sha256":hashlib.sha256(question.encode()).hexdigest(),"intent_id":"q1"},"answer":None if awaiting else {"literal":"Nada","sha256":hashlib.sha256(b'Nada').hexdigest()}}],"rounds":[{"round":0,"ranking":r}]}


def test_station_is_disabled_by_default_and_catalogue_has_exact_cohort(tmp_path):
    service=DevelopmentDialogueSessionService(cohort_path=cohort(tmp_path/'cohort.json'),session_root=tmp_path/'sessions')
    assert service.catalogue()["available"] is False
    assert [x["query_id"] for x in service.catalogue()["queries"]]==["H26","H27","H28","H29","H31","H33","H36","H37"]
    with pytest.raises(DevelopmentDialogueError):service.prepare("H27")


def test_prepare_import_resume_and_blind_answer_are_atomic(tmp_path):
    service=DevelopmentDialogueSessionService(cohort_path=cohort(tmp_path/'cohort.json'),session_root=tmp_path/'sessions',enabled=True);session=service.prepare("H27");cp=checkpoint();session=service.import_checkpoint(session["session_id"],cp,checkpoint_sha256=digest(cp));assert session["status"]=="waiting_user" and len(session["stage_snapshots"])==1
    blind=service.public(session,operator_view=False);assert blind["stage_snapshots"]==[]
    updated=service.submit_answer(session["session_id"],turn_index=1,question_sha256=session["current_question"]["question_sha256"],answer_literal="Respuesta literal",operation_id="op-1");assert updated["status"]=="answer_submitted_pending_authorized_transition" and updated["inference_calls"]==0 and updated["references_opened"] is False
    assert service.submit_answer(session["session_id"],turn_index=1,question_sha256=session["current_question"]["question_sha256"],answer_literal="Respuesta literal",operation_id="op-1")["session_sha256"]==updated["session_sha256"]
    assert service.load(session["session_id"])["pending_answer"]["literal"]=="Respuesta literal"


def test_arm_bundle_requires_all_arms_same_universe_and_freeze(tmp_path):
    service=DevelopmentDialogueSessionService(cohort_path=cohort(tmp_path/'cohort.json'),session_root=tmp_path/'sessions',enabled=True);session=service.prepare("H27");r=ranking();row={"stage":"R0","ranking":r,"ranking_sha256":digest(r),"historical":False,"reconstructed":True};bundle={"contract_version":"dq-dev1-paired-arm-bundle-v1","query_id":"H27","rankings_frozen_before_reference_access":True,"arms":{arm:[{**row,"stage":("R0" if arm in {"A0","A2"} else "E0")}] for arm in ("A0","A1","A2","A3")}};updated=service.import_arm_bundle(session["session_id"],bundle,bundle_sha256=digest(bundle));assert set(updated["arms"])=={"A0","A1","A2","A3"};assert len(updated["stage_snapshots"])==4;assert len({x["stage"] for x in updated["stage_snapshots"]})==4


def test_isolated_api_never_executes_models_and_answer_hides_rankings(tmp_path):
    app=create_development_app(cohort_path=cohort(tmp_path/'cohort.json'),session_root=tmp_path/'sessions',enabled=True)
    with TestClient(app) as client:
        assert client.get('/api/v1/dialogue-development/queries').json()['queries'][1]['query_id']=='H27'
        session=client.post('/api/v1/dialogue-development/sessions',json={'query_id':'H27'}).json();cp=checkpoint();session=client.post(f"/api/v1/dialogue-development/sessions/{session['session_id']}/checkpoints",json={'checkpoint':cp,'checkpoint_sha256':digest(cp)}).json();assert len(session['stage_snapshots'])==1
        answer={'turn_index':1,'question_sha256':session['current_question']['question_sha256'],'answer_literal':'Humana','client_operation_id':'op-http'};response=client.post(f"/api/v1/dialogue-development/sessions/{session['session_id']}/answers",json=answer).json();assert response['stage_snapshots']==[] and response['pending_answer'] is True and response['inference_calls']==0


def test_real_h26_checkpoint_imports_without_modifying_or_reasking(tmp_path):
    cohort_path=Path('/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/results/generated/dialogue-development-h26-h37-v3/cohort.json');checkpoint_path=Path('/home/dataai/Projects/TFG_Marcos/TFG-geolocalizacion-textual/results/generated/dialogue-development-h26-corrected-v1/H26-final-state.json')
    if not cohort_path.is_file() or not checkpoint_path.is_file():pytest.skip('artefactos H26 locales ausentes')
    service=DevelopmentDialogueSessionService(cohort_path=cohort_path,session_root=tmp_path/'sessions',enabled=True);session=service.prepare('H26');checkpoint=json.loads(checkpoint_path.read_text());session=service.import_checkpoint(session['session_id'],checkpoint,checkpoint_sha256=digest(checkpoint));public=service.public(session)
    assert public['status']=='completed' and len(public['turns'])==3 and len(public['stage_snapshots'])==3
    assert [row['stage'] for row in public['stage_snapshots']]==['E0','E1','E2']
    assert all(row['historical'] for row in public['stage_snapshots']) and public['inference_calls']==0
