"""Contrato de comparación fuera de línea. No ejecuta modelos ni despachadores."""
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import pytest

from scripts import development_dq_shadow as dq


def request():
    expected = {"session_id": "dq-1"}
    req = {"session_id":"dq-1", "query_id":"ses-E0", "round_index":0,
           "generation": {"do_sample":False, "num_beams":1, "automatic_retries":0, "fallbacks":0},
           "question_recovery":{"version":"dq-flexible-admission-v11-variable-panel"},
           "history":{"prior_questions":[], "turn_count":0},
           "source_panel_sha256":"a"*64, "source_ranking_sha256":"b"*64,
           "images":[{"image_ref":"I1"},{"image_ref":"I4"}],
           "native_messages":[{"role":"user", "content":"Descripción"}]}
    req["request_id"]="dq-pilot13-round-request-sha256-"+dq.digest(req)
    return req, expected


@pytest.mark.parametrize("key,value", [
    ("session_id","otra"), ("query_id","ses-E1"), ("round_index",True),
    ("generation.do_sample",True), ("generation.num_beams",2),
    ("generation.automatic_retries",1), ("generation.fallbacks",1), ("question_recovery.version","v9"),
])
def test_incompatible(key,value):
    req, exp=request()
    row=req
    for part in key.split('.')[:-1]:
        row=row[part]
    row[key.split('.')[-1]]=value
    req.pop("request_id")
    req["request_id"]="dq-pilot13-round-request-sha256-"+dq.digest(req)
    with pytest.raises(dq.Mismatch):
        dq.strong_request(req,"ses",exp)


@pytest.mark.parametrize("key",["history","source_panel_sha256","source_ranking_sha256","images",
                              "native_messages","generation","question_recovery","extra"])
def test_blind_normalization_is_impossible(key):
    req,exp=request()
    before=dq.strong_request(req,"ses",exp)
    mutant=deepcopy(req)
    if key=="images":
        mutant[key].reverse()
    elif type(mutant.get(key)) is dict:
        mutant[key]["changed"]=1
    else:
        mutant[key]="cambio"
    with pytest.raises(dq.Mismatch):
        dq.strong_request(mutant,"ses",exp)
    mutant.pop("request_id")
    mutant["request_id"]="dq-pilot13-round-request-sha256-"+dq.digest(mutant)
    assert before != dq.strong_request(mutant,"ses",exp)


def closed():
    expected={"operation_id":"a", "session_id":"s", "component":"dq_pilot","mode":"real",
              "stage":"E0","configuration_sha256":"c","input_sha256":"i","model_revision":"r",
              "policy_sha256":"p"}
    op=dq.digest(expected)
    claim={k:expected[k] for k in ("operation_id","session_id","component","mode")}
    claim.update(operation_sha256=op,lease_id="1")
    post={"lease_operation_sha256":op,"policy_sha256":"p","cuda_pids":[],"stop_reason":None,
          "timed_out":False,"process":{"oom_killed":False},"worker_close_verified":True,
          "resource_release_verified":True,"exclusive_lease_verified":True,"policy_compliant":True}
    native=dict(expected,operation_sha256=op,ground_truth_used=False,status="SUCCEEDED",
        process={"execution_id":"2"},result={"status":"generated","ground_truth_used":False},
        release=dict(verified=True,policy_compliant=True,worker_released=True,cuda_released=True,policy_sha256="p"),
        evidence={"postflight_sha256":dq.digest(post)})
    decision={"terminal":native,"postflight":post}
    execution={"execution_id":"2","lease_id":"1"}
    release=dict(lease=deepcopy(claim),execution_id="2",terminal_sha256=dq.digest(native),
                 cgroup_state="removed",postflight_sha256=dq.digest(post))
    return dict(native=native,decision=decision,lease=claim,execution=execution,release=release,expected=expected)


@pytest.mark.parametrize("field,value",[
    ("native.ground_truth_used",True), ("native.result.ground_truth_used",True), ("native.mode","mock"),
    ("native.status","STOPPED_MEMORY"), ("native.release.worker_released",False),
    ("native.release.cuda_released",False), ("native.release.verified",False), ("native.release.policy_compliant",False),
    ("native.result.status","invalid"), ("native.configuration_sha256","otra"), ("native.model_revision","otra"),
    ("native.input_sha256","otro"), ("native.operation_sha256","otra"),
    ("lease.operation_sha256","otra"), ("lease.lease_id","x"), ("execution.execution_id","y"),
    ("release.cgroup_state","active"), ("release.terminal_sha256","x"),
    ("decision.postflight.stop_reason","memory"), ("decision.postflight.cuda_pids",[5]),
    ("decision.postflight.timed_out",True), ("decision.postflight.process.oom_killed",True),
    ("decision.postflight.exclusive_lease_verified",False), ("decision.postflight.worker_close_verified",False),
    ("decision.postflight.resource_release_verified",False),
])
def test_conformant_release(field,value):
    record=closed()
    dq.check_receipt(**record)
    row=record
    for part in field.split('.')[:-1]:
        row=row[part]
    row[field.split('.')[-1]]=value
    # Recalcular los sellos internos para comprobar también las condiciones semánticas.
    record["native"]["evidence"]["postflight_sha256"]=record["release"]["postflight_sha256"]=dq.digest(record["decision"]["postflight"])
    if field!="release.terminal_sha256":
        record["release"]["terminal_sha256"]=dq.digest(record["native"])
    with pytest.raises(dq.Mismatch):
        dq.check_receipt(**record)


def test_no_review_authority():
    req,exp=request()
    def packet(s,key="a"):
        return dq.Packet(Path(s),Path('lease'),{"input":{"request":req,"request_sha256":"a"*64,
           "pgx_session_id":s}},key,1,2)
    result=("<think>Contraste visible</think><question>¿Qué forma tiene el camino?</question>",
            "¿Qué forma tiene el camino?")
    with patch.object(dq,"released",return_value=result) as reader:
        with pytest.raises(dq.Mismatch):
            dq.project(packet("orig"),packet("dest","b"))
        with pytest.raises(dq.Mismatch):
            dq.project(packet("orig"),packet("orig"))
        reader.assert_not_called()
        out=dq.project(packet("orig"),packet("dest"))
        reader.assert_called_once_with(packet("orig"))
        assert out["public_question"]==result[1] and not out["automatic_approval"]
        assert out["semantic_review_required"] and out["perceptual_review_required"]


def test_on_disk_binding(tmp_path):
    p=tmp_path/"a"
    p.write_bytes(b"datos")
    sha=dq.sha256(b"datos").hexdigest()
    assert dq.binding(p,sha)==b"datos"
    link=tmp_path/"alias"
    link.symlink_to(p)
    with pytest.raises(dq.Mismatch):
        dq.binding(link,sha)
    p.write_bytes(b"otros")
    with pytest.raises(dq.Mismatch):
        dq.binding(p,sha)
