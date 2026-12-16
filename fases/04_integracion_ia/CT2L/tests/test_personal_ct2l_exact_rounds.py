"""Condiciones adicionales de reutilización en E1–E3 de desarrollo."""
from copy import deepcopy
import pytest
from scripts.personal_ct2l_exact_rounds import same_clip_prefix, digest, text_digest


def history(last):
    text = {"events":[], "query_id":"fixture"}
    state = {"id":"fixture", "text_state":text, "round":last, "reserve_size":50,
             "queries":[], "text_admissions":{}, "rankings":[]}
    for i in range(last+1):
        verdict = {"decision":"keep_previous" if i else "admit"}
        units = [] if i else ["base"]
        admission = {"turn":i,"admitted_units":units,"final_verdict":verdict,"raw_output":str(units)}
        state["text_admissions"][str(i)] = admission
        text["events"].append({"review":{"verdict":deepcopy(verdict)}, "proposal":{
            "origin":{"native_output_sha256":text_digest(str(units))}, "output":[{"turn":i,"units":units}]}})
        query = {"query_id":"fixture", "contract":"test","round":i,"variant":"en_cartographic",
                 "status":"READY_FOR_CT2L","text":"base","text_sha256":text_digest("base"),
                 "state_sha256":digest(text),"context_positions":300,"active_unit_ids":["0.1"],
                 "effective_token_ids_sha256":"a"*64,"accumulated":{"content_tokens":1,
                                                                   "special_tokens":2,"positions":3}}
        state["queries"].append(query)
        state["rankings"].append({"query":deepcopy(query),"round":i,"reserve":list(range(50)),
                                  "ranking":list(range(10)), "catalog_identity":"fixture"})
    return state


@pytest.mark.parametrize("source,dest",[(0,1),(0,2),(1,2),(0,3),(1,3),(2,3)])
def test_prior_and_replayed_receipt(source,dest):
    state = history(dest)
    assert same_clip_prefix(state,source,dest)
    state["rankings"].pop()
    assert same_clip_prefix(state,source,dest)
    assert not same_clip_prefix(state,dest,source)


@pytest.mark.parametrize("field,value",[
    ("effective_token_ids_sha256","b"*64), ("text","different"),("active_unit_ids",["1.1"]),
    ("state_sha256","0"*64),("context_positions",301),("variant","raw"),
    ("status","BLOCKED_TEXT_BUDGET"),("query_id","other"),
    ("accumulated",{"positions":301,"special_tokens":2,"content_tokens":299}),
])
def test_intervening_round_changed(field,value):
    state=history(3)
    state["queries"][2][field]=value
    state["rankings"][2]["query"][field]=value
    assert not same_clip_prefix(state,0,3)


@pytest.mark.parametrize("change",["admission","raw","unit","reserve","catalog","review","top"])
def test_same_string_is_not_sufficient(change):
    s=history(3)
    if change=="admission":
        s["text_admissions"]["1"]["final_verdict"]["decision"]="continue_with_warning"
    if change=="raw":
        s["text_admissions"]["1"]["raw_output"]="changed"
    if change=="unit":
        s["text_admissions"]["1"]["admitted_units"]=["new"]
    if change=="reserve":
        s["rankings"][1]["reserve"].reverse()
    if change=="catalog":
        s["rankings"][2]["catalog_identity"]="other"
    if change=="review":
        s["text_state"]["events"][1]["review"]["verdict"]["decision"]="terminal"
    if change=="top":
        s["rankings"][3]["ranking"].reverse()
    assert not same_clip_prefix(s,0,3)
