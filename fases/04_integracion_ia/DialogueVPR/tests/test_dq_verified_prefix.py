"""Respaldo solo con el bloque de Qwen y el Top-50 del mismo turno."""
from importlib import import_module
from hashlib import sha256
import json
from threading import Event

import pytest

from backend.atlas_api.dialogue_workers import StageStopped
from scripts import personal_dq_fallback as recovery
from src.tfg_phase0.dialogue_text_blocks import digest
simulator = import_module("fases.05_experimentos.Rendimiento.tests.test_development_resource_reserve").simulator


def build(tmp_path, monkeypatch):
    store, state, payload, *_ = simulator(tmp_path, monkeypatch, "GB10_UNSAFE")
    scope = tmp_path / "scope.json"
    scope.write_text(json.dumps({**json.loads(scope.read_bytes()), "development_selection": {"strategy":"dq-preselected-target-v2"}}))
    raw = "I see a building."
    seal = sha256(raw.encode()).hexdigest()
    verdict = dict(decision="admit")
    proposal = dict(output=[dict(turn=0,units=[dict(text=raw,replaces=[])])], turns=[],
                    origin=dict(native_output_sha256=seal))
    review = dict(decision="admitted",verdict=verdict,proposal_sha256=digest(proposal))
    original = state["description"]
    text = dict(query_id="s",variant="en_cartographic",events=[dict(review=review,proposal=proposal)],
                original=dict(literal=original,sha256=sha256(original.encode()).hexdigest()))
    admission = dict(raw_output=raw,source=original,turn=0,admitted_units=[raw],final_verdict=verdict)
    query = dict(text=raw, text_sha256=seal, state_sha256=digest(text), effective_token_ids_sha256="b"*64,
                 query_id="s",round=0,variant="en_cartographic",status="READY_FOR_CT2L",context_positions=300,
                 accumulated=dict(positions=7,special_tokens=2,content_tokens=5))
    rows = [dict(candidate_id=str(i),rank=i,latitude=0,longitude=0,cosine_similarity=1/(i+1)) for i in range(1,53)]
    native = dict(ranking=rows,query=dict(text=raw),text_sha256=seal,reserve_top50=[r["candidate_id"] for r in rows[:50]],
                  ground_truth_used=False)
    results = [dict(candidate_id=str(i),rank=i,lat=0,lon=0,score=1/(i+1)) for i in range(1,53)]
    ranking = dict(results=results,native_ranking=native,exhaustive=True)
    state.update(queries=[query], text_state=text, source="supervised", reserve_size=50,
                 text_admissions={"0":admission}, rankings=[dict(query=query,round=0,ranking=ranking,reserve=results[:50])])
    state["panels"][0]["ranking_sha256"] = digest(ranking)
    payload.update(ranking=ranking, accumulated_description=raw)
    for stage in ("text","retrieval"):
        operation = dict(stage=stage,session_id="s",operation_id=stage,round=0)
        data = dict(status="SUCCEEDED",ground_truth_used=False)
        if stage == "text":
            data.update(result=dict(stage="E0",raw_output=raw,variant="en_cartographic"))
        else:
            data.update(release_verified=True,ranking_sha256=digest(dict(
                rows=rows,reserve=rows[:50],top_k=rows[:10],text_sha256=seal)))
        term = dict(**operation, status="SUCCEEDED",released=True,telemetry=dict(supervisor_terminal=data),
                    result=dict(raw_output=raw) if stage=="text" else ranking)
        state["workers"].insert(0,dict(operation=operation,status="SUCCEEDED",terminal=term))
    store.question_retrieval_hash = lambda current: "b"*64
    return store, state, payload


@pytest.mark.parametrize("damage", ["none","failed","stale","missing","displaced","wrong_rank","301","raw","unreleased",
                                    "injected","moved_score","stopped","inactive","tampered","locked","hardlink"])
def test_selected_controller_checks_whole_prefix_twice(tmp_path, monkeypatch, damage):
    store,state,payload = build(tmp_path,monkeypatch)
    assert recovery.verified_question_prefix(store,state,payload,digest)
    path = tmp_path / "question-work/s/respaldo-q1/decision.json"
    if damage=="failed":
        state["workers"][1]["status"]="FAILED"
    elif damage=="stale":
        store.question_retrieval_hash=lambda current:"e"*64
    elif damage=="missing":
        state["text_admissions"].clear()
    elif damage=="displaced":
        state["rankings"][0]["query"]={}
    elif damage=="wrong_rank":
        state["rankings"][0]["reserve"].pop()
    elif damage=="301":
        state["queries"][0]["accumulated"].update(positions=301,content_tokens=299)
    elif damage=="raw":
        state["workers"][1]["terminal"]["result"]["raw_output"]=""
    elif damage=="unreleased":
        state["workers"][0]["terminal"]["released"]=False
    elif damage=="injected":
        state["workers"][0]["terminal"]["telemetry"]["supervisor_terminal"]["ground_truth_used"]=True
    elif damage=="moved_score":
        state["rankings"][0]["ranking"]["results"][0]["score"] = 0.01
        state["panels"][0]["ranking_sha256"] = digest(payload["ranking"])
    elif damage=="stopped":
        state["workers"][1]["terminal"]["telemetry"]["supervisor_terminal"]["status"]="STOPPED_MEMORY"
    elif damage=="inactive":
        state["queries"][0]["effective_token_ids_sha256"]=""
    elif damage=="tampered":
        state["workers"][0]["terminal"]["telemetry"]["supervisor_terminal"]["ranking_sha256"]="c"*64
    elif damage=="locked":
        store.sync_cancellation=lambda session: session["queries"][0].update(status="FAILED")
    elif damage=="hardlink":
        store.generate_question(state,Event(),payload)
        assert path.exists()
        (tmp_path/"alias").hardlink_to(path)
    else:
        assert store.generate_question(state,Event(),payload) == ("¿Cuántas plantas tiene el edificio?", [])
        return
    with pytest.raises(StageStopped):
        store.generate_question(state,Event(),payload)
    if damage!="hardlink":
        assert not path.exists() and not state.get("development_fallbacks")
