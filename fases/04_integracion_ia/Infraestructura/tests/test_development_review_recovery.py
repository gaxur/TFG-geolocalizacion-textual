"""Reintentos tras el veto de una revisión validada por equivalencia."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from backend.atlas_api import dialogue_sessions
from backend.atlas_api.dialogue_personal_question_review import make_receipt
from scripts import development_review_cache as exact
from scripts.development_review_recovery import recovery_source
from scripts.personal_8080_case import substitute_once
from src.tfg_phase0.dialogue_text_blocks import digest
from scripts.personal_review_worker import IDENTITY


def binding(path):
    return {"path":str(path),"sha256":sha256(path.read_bytes()).hexdigest()}


def load(p):
    return json.loads(p.read_bytes())


def save(p, data):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(data))


@pytest.fixture
def ready(tmp_path, monkeypatch):
    text=(Path(__file__).resolve().parents[4]/"scripts/personal_dq_cpu.py").read_text()
    ast_tree=ast.parse(recovery_source(text,substitute_once))
    function,=[item for item in ast_tree.body if getattr(item,'name',None)=='_review_release']
    ns=dict(binding=binding,dq=SimpleNamespace(require=exact.require,digest=digest,read=load,
            host=SimpleNamespace(CGROUPS=tmp_path/'cgroups')))
    exec(compile(ast.Module([function],[]),'_review_release','exec'),ns)
    operations=tmp_path/'expanded/operations'
    lease=SimpleNamespace(root=tmp_path/'lease',owner=tmp_path/'lease/owner.json')
    op=dict(operation_id=str(uuid4()),stage="question",session_id=str(uuid4()))
    literal="¿De qué color es el muro?"
    scope=dict(operation_id=op['operation_id'],projection=dict(main_question=literal,clarifications=[]),round_sha256="b"*64)
    folder=operations/op['operation_id']
    save(folder/'question-review.request.json',scope)
    key="a"*64
    terminal=dict(operation_sha256=key,status="SUCCEEDED")
    path=lease.root/f"{key}.release.json"
    save(path,dict(terminal_sha256=digest(terminal),lease=dict(operation_sha256=key,lease_id="lease"),cgroup_state="removed",execution_id="exec"))
    save(lease.root/f"{key}.execution.json",dict(cgroup_path="/retired",execution_id="exec",lease_id="lease"))
    entry=dict(decision=dict(terminal=terminal))
    save(tmp_path/'review-cache.json',dict(entries={"match":entry}))
    proof=dict(projection=exact.VERSION,entry_sha256=digest(entry),match_sha256="match",
               source_release_sha256=binding(path)["sha256"],source_review_operation=key)
    result=dict(code="P",reviewer=IDENTITY,basis="El muro no está localizado.")
    receipt=make_receipt(scope,result,proof,1.3)
    save(folder/'question-review.json',receipt)
    record=dict(operation=op,terminal=dict(result=scope["projection"],status="SUCCEEDED",released=True),
                question_review=dict(receipt_sha256=binding(folder/'question-review.json')["sha256"],status="REJECTED"),
                question_admission=dict(level="C",reasons=["grounded_options_or_neutral"]))
    monkeypatch.setattr(exact,'project_review',lambda *args:(result,proof))
    monkeypatch.setattr(dialogue_sessions,'flexible_review_verdict',lambda *_:("C",["grounded_options_or_neutral"]))
    def apply():
        return ns['_review_release'](record,lease,operations,status="REJECTED")
    return apply,lease,record,path,folder,proof


def test_recovery_reuses_only_original_release(ready):
    apply,lease,record,path,folder,proof=ready
    assert apply()==binding(path)
    assert not (folder/'revision-local/state').exists()


def test_physical_path_keeps_native_review_checks(ready):
    apply,lease,record,path,folder,proof=ready
    entry=load(folder.parents[2]/'review-cache.json')['entries']['match']
    key=proof['source_review_operation']
    save(folder/'revision-local/state'/key/'decision.json',entry['decision'])
    receipt=load(folder/'question-review.json')
    receipt['runtime']=dict(operation_sha256=key,release_sha256=binding(path)['sha256'])
    save(folder/'question-review.json',receipt)
    record['question_review']['receipt_sha256']=binding(folder/'question-review.json')['sha256']
    assert apply()==binding(path)


@pytest.mark.parametrize('bad',["release","group","session_occupied","entry","verdict","changed","target","unreleased","moved","miss"])
def test_recovery_fails_closed(ready,monkeypatch,bad):
    apply,lease,record,path,folder,proof=ready
    if bad=="release":
        path.write_text(path.read_text()+' ')
    elif bad=="group":
        (folder.parents[2]/'cgroups/retired').mkdir(parents=True)
    elif bad=="session_occupied":
        save(lease.owner,{})
    elif bad=="entry":
        save(folder.parents[2]/'review-cache.json',dict(entries={"match":{}}))
    elif bad=="verdict":
        record["question_admission"]["level"]="A"
    elif bad=="changed":
        record["terminal"]["result"]["main_question"]="Otra pregunta"
    elif bad=="target":
        value=load(folder/'question-review.json')
        value["round_sha256"]="6"*64
        save(folder/'question-review.json',value)
    elif bad=="unreleased":
        record["terminal"]["released"]=False
    elif bad=="moved":
        record["operation"]["stage"]="text"
    else:
        monkeypatch.setattr(exact,'project_review',lambda *_:None)
    with pytest.raises(ValueError):apply()
