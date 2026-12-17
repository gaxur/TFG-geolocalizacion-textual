"""Contraste HTTP de la rama en directorios temporales; H30 se lee sin confirmarlo."""
from importlib import import_module
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
import pytest

from backend.atlas_api import dialogue_native as native_api
from backend.atlas_api.dialogue_personal_branch import PersonalBranch, install_personal_api
from backend.atlas_api.dialogue_sessions import DialogueSessions, atomic
from backend.atlas_api.dialogue_workers import SequentialWorkers, StageStopped
from research.dq_pilot_stage_lease_v1 import StageLease
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0.personal_text_confirmation import verified_personal_admission
_personal_text_confirmation_fixtures = import_module("fases.04_integracion_ia.Qwen.tests.test_personal_text_confirmation")
EN = _personal_text_confirmation_fixtures.EN
text_fixture = _personal_text_confirmation_fixtures.fixture
native_fixture = _personal_text_confirmation_fixtures.native

REPO = Path(__file__).resolve().parents[4]
PREFIX = "/api/v1/dialogue/sessions/"
HEADERS = {"origin":"http://127.0.0.1:8123","x-forwarded-host":"127.0.0.1:8123","sec-fetch-site":"same-origin"}


def deadline():
    return (datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat()


@pytest.fixture
def local(tmp_path,monkeypatch):
    s,scope=text_fixture()
    s.update(interactive_modules=dict(dialogue=True,osm=True,vlm=True),events=[],
             reserve_size=50,search_area={"catalog_identity":{"fixture":"synthetic-only"}})
    native_fixture(s,EN)
    parent_base,root,leases=(tmp_path/"original",tmp_path/"copy/sessions",tmp_path/"lease")
    parent_base.mkdir(); leases.mkdir()
    t=s["workers"][0]["terminal"]
    nat=t["telemetry"]["supervisor_terminal"]
    key=nat["operation_sha256"]
    release_path=leases/(key+".release.json")
    release={"terminal_sha256":blocks.digest(nat),"cgroup_state":"removed","lease":{"operation_sha256":key},
             "execution_id":nat["process"]["execution_id"]}
    atomic(release_path,release)
    t["telemetry"]["dispatch_release"]["release_sha256"]=sha256(release_path.read_bytes()).hexdigest()
    original=parent_base/(scope["source_session_id"]+".json")
    atomic(original,s)
    branch=PersonalBranch(parent_root=parent_base,scope=scope,last_stage=deadline())
    workers=SequentialWorkers("supervised",{},lambda state: native_api.audit_clip(state,tmp_path/"audit.json"))
    workers.lease=StageLease(leases)
    clip_python = REPO / ".venv-cvgtext/bin/python"
    if not clip_python.exists():
        pytest.skip("Este contraste de integración requiere el runtime local de CLIP.")
    monkeypatch.setenv("ATLAS_DIALOGUE_CLIP_PYTHON", str(clip_python))
    store=DialogueSessions(root,workers,s["search_area"])
    queued=[]
    def enqueue(session):
        queued.append(session["round"])
        store.transition(session,"queued")
    monkeypatch.setattr(store,"enqueue",enqueue)
    api=FastAPI()
    api.state.dialogue=SimpleNamespace(expanded=store)
    @api.post(PREFIX+"{sid}/answers")
    async def answer_route(sid:str,request:Request):
        body=await request.json()
        return store.answer(sid,body["round"],body["answer"])
    install_personal_api(api,branch)
    try:
        with TestClient(api) as client:
            yield SimpleNamespace(client=client,store=store,branch=branch,original=original,
                                  scope=scope,release=release_path,queued=queued,audit=tmp_path/"audit.json")
    finally:
        store.close()


def offer_and_body(local):
    shown=local.client.get(PREFIX+local.branch.parent).json()["personal_review"]
    assert shown["source"] and shown["raw_output"] and shown["units"] == EN
    return {**{k:shown[k] for k in ("round","source_sha256","output_sha256","offer_sha256")},"confirm":True}


def test_branch_matches_only_its_sealed_variant(local):
    session = json.loads(local.original.read_bytes())
    for mask in range(8):
        modules = {key: bool(mask & bit) for key, bit in (("dialogue", 4), ("vlm", 2), ("osm", 1))}
        branch = PersonalBranch(parent_root=local.original.parent, scope={**local.scope, "modules": modules},
                                last_stage=deadline())
        assert branch.matches({**session, "interactive_modules": modules})
        assert not branch.matches({**session, "interactive_modules": {**modules, "osm": not modules["osm"]}})


def test_parallel_confirmation_writes_one_branch_without_touching_original_and_binds_retrieval(local):
    before=local.original.read_bytes()
    body=offer_and_body(local)
    path=PREFIX+local.branch.parent+"/personal-review"
    def post():
        return local.client.post(path,json=body,headers=HEADERS)
    with ThreadPoolExecutor(max_workers=2) as pool:
        a,b=[f.result(timeout=60) for f in (pool.submit(post),pool.submit(post))]
    assert a.status_code==b.status_code==202, (a.text,b.text)
    assert a.json()["id"]==b.json()["id"]==local.branch.branch
    assert local.queued==[0] and local.original.read_bytes()==before
    s=local.store.load(local.branch.parent)
    assert len(s["personal_review_log"])==len(s["text_proposals"])==len(s["queries"])==1
    assert s["text_admissions"]==json.loads(before)["text_admissions"]
    assert s["workers"]==json.loads(before)["workers"]
    pred=lambda _: pytest.fail("La ronda personal requiere el recibo humano")
    payload=local.branch.retrieval(local.store,s,pred)
    confirmed=verified_personal_admission(s,0,scope=local.scope)
    assert payload["text_admission_sha256"]==blocks.digest(confirmed)
    assert payload["qwen_terminal_sha256"]==blocks.digest(s["workers"][0]["terminal"]["telemetry"]["supervisor_terminal"])
    assert payload["interpretation_sha256"]==blocks.digest(s["text_proposals"][0])
    assert payload["query"]["text"]==" ".join(EN)
    assert payload["query"]["state_sha256"]==blocks.digest(s["text_state"])
    assert json.loads(local.audit.read_bytes())["result"]["effective_token_ids_sha256"]==payload["query"]["effective_token_ids_sha256"]
    assert payload["query"]["accumulated"]["positions"]<=payload["query"]["context_positions"]
    s["personal_review_log"][0]["receipt_sha256"]="f"*64
    with pytest.raises(StageStopped):
        local.branch.retrieval(local.store,s,pred)
    s=local.store.load(local.branch.parent)
    s.update(status="awaiting_answer",stop_code=None)
    s["turns"].append({"round":1,"question":"¿Qué distingue cerca?","clarifications":[],"answer":None})
    local.store.save(s)
    response=local.client.post(PREFIX+local.branch.branch+"/answers",json={"round":1,"answer":"Un relieve."},headers=HEADERS)
    assert response.status_code==200 and response.json()["id"]==local.branch.branch
    assert local.store.load(local.branch.parent)["turns"][0]["answer"]=="Un relieve."
    assert local.queued==[0,1] and local.original.read_bytes()==before


def test_wrong_hash_missing_authorization_and_release_block_publication(local):
    before=local.original.read_bytes()
    body=offer_and_body(local); path=PREFIX+local.branch.parent+"/personal-review"
    for field in ("source_sha256","output_sha256","offer_sha256","confirm"):
        response=local.client.post(path,json={**body,field:False if field=="confirm" else "0"*64},headers=HEADERS)
        assert response.status_code==409
    assert local.client.post(path,json=body).status_code==403
    evidence=json.loads(local.release.read_bytes())
    atomic(local.release,{**evidence,"cgroup_state":"present"})
    assert "personal_review" not in local.client.get(PREFIX+local.branch.parent).json()
    assert local.client.post(path,json=body,headers=HEADERS).status_code==409
    assert local.queued==[] and not (local.store.root/(local.branch.parent+".json")).exists()
    assert local.original.read_bytes()==before


def test_h30_archived_offer_replays_physical_release_read_only():
    parents=REPO/".runtime/mvp-general-development/observaciones-v6-dq9/h30-referentes/expanded/sessions"
    archive_name_sha256 = "be12c65ec9174be7449049337febaf0e27f6c1afc14d8c71152862d403c5a3c5"
    path = next((p for p in parents.glob("*.json") if sha256(p.name.encode()).hexdigest() == archive_name_sha256), None)
    if path is None or path.is_symlink() or not path.is_file():
        pytest.skip("El archivo H30 local no está presente")
    before=path.read_bytes()
    s=json.loads(before)
    scope={"session_id":str(uuid4()),"source_session_id":s["id"],"original_sha256":blocks.text_digest(s["description"])}
    branch=PersonalBranch(parent_root=parents,scope=scope,last_stage=deadline())
    workers=SequentialWorkers("supervised",{},lambda _: pytest.fail("La consulta del archivo solo lee"))
    workers.lease=StageLease(REPO/".runtime/stagelease",host=True)
    store=DialogueSessions(parents,workers,s["search_area"],read_only=True)
    original=store.load(s["id"])
    assert branch.verified_release(store,original,0)=="024e054253b786276bbabee1c376e861092fe5b778ad365903a9741e49fee1ee"
    offered=branch.offer(store,original)
    assert offered and len(offered["units_en"])==2 and offered["original_es"]==s["description"]
    assert path.read_bytes()==before
