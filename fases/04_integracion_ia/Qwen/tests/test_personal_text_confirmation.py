"""Prueba de la rama del observador, sin Qwen ni operaciones de GPU."""
from copy import deepcopy
import json
from uuid import uuid4

import pytest

from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0 import qwen_cartographic_normalization as norm
from src.tfg_phase0.personal_text_confirmation import (
    QWEN, confirm_personal_text, personal_review_offer, verified_personal_admission,
)

SOURCE = "Veo una puerta roja. Distingo una voluta irisada."
EN = ["I see a red door.", "I distinguish an iridescent volute."]


def fixture(original=SOURCE):
    parent,public = str(uuid4()),str(uuid4())
    session = {"id":parent,"mode":"normal","source":"supervised","description":original,
               "text_state":blocks.begin_cartographic(parent,original),"cartographic_fidelity":norm.ADMISSION,
               "rankings":[],"queries":[],"workers":[],"text_proposals":[],"text_admissions":{},"turns":[],
               "round":0,"status":"stopped","stop_code":"TEXT_UNVERIFIED","flexible_units_only":True,
               "qwen_units_prompt_version":blocks.GROUNDED_UNITS_PROMPT_VERSION}
    return session,{"source_session_id":parent,"session_id":public,"original_sha256":blocks.text_digest(original)}


def native(session,units):
    n=session["round"]
    latest=session["turns"][-1] if n else None
    turns=[blocks.literal_turn(" ".join([latest["question"],*latest["clarifications"]]),latest["answer"])] if n else []
    state=session["text_state"]
    req=blocks.cartographic_request(state,turns,arm="flexible" if n else "common", units_only=bool(n),
                                     units_prompt_version=blocks.GROUNDED_UNITS_PROMPT_VERSION)
    inp={"state":state,"turns":turns,"request":req}
    encoded=[{"text":t} if n else {"text":t,"replaces":[]} for t in units]
    raw=json.dumps(encoded if n else [{"turn":0,"units":encoded}],ensure_ascii=False)
    proof={**norm.format_binding(req),"stop_reason":"eos","parser_can_end":True,"observed_eos_allowed":True}
    out={"raw_output":raw,"producer":QWEN,"format_proof":proof}
    op={"session_id":session["id"],"operation_id":str(uuid4()),"source":"supervised",
        "stage":"text","round":n,"input_sha256":blocks.digest(inp)}
    sup={"operation_sha256":blocks.digest(op),"operation_id":op["operation_id"],"stage":f"E{n}","component":"qwen",
         "ground_truth_used":False,"status":"SUCCEEDED","process":{"execution_id":str(uuid4())},
         "release":dict.fromkeys(("verified","policy_compliant","worker_released","cuda_released"),True),
         "result":{**out,"model":{"model_id":QWEN}}}
    dispatch={"status":"SUCCEEDED","terminal_sha256":blocks.digest(sup),"release_sha256":blocks.digest(op)}
    terminal={**op,"status":"SUCCEEDED","released":True,"result":out,
              "telemetry":{"dispatch_release":dispatch,"supervisor_terminal":sup}}
    session["workers"].append({"operation":op,"terminal":terminal,"status":"SUCCEEDED"})
    session["text_admissions"][str(n)]=norm.assess_verified(inp,raw,proof)
    return inp


def approve(session,scope):
    before=deepcopy(session)
    offer=personal_review_offer(session,scope=scope)
    assert offer is not None, session["text_admissions"][str(session["round"])]
    result=confirm_personal_text(session,{"offer_sha256":offer["offer_sha256"],"confirmed":True},scope=scope)
    assert session==before
    session.setdefault("personal_branch",{"id":scope["session_id"],"parent_id":scope["source_session_id"]})
    session.setdefault("personal_confirmations",[]).append(result["receipt"])
    session["text_state"]=result["state"]
    session["text_proposals"].append({"proposal":result["proposal"],"review":result["review"]})
    session["queries"].append(blocks.prepare_retrieval(result["state"],lambda text:len(text.split())))
    session["rankings"].append({})
    admission=verified_personal_admission(session,session["round"],scope=scope)
    assert admission and admission["admitted_units"]==offer["units_en"]
    assert session["text_admissions"][str(session["round"])]["admitted_units"] is None
    assert personal_review_offer(session,scope=scope) is None
    return result


def test_owner_can_continue_native_blocks_e0_to_e3_with_replay_and_budget():
    session,scope=fixture()
    turns=[("Hay una ménsula tallada.",["There is a carved corbel."]),
           ("Distingo un friso ondulado.",["I see a wavy frieze."]),
           ("Veo una dovela moteada.",["I see a speckled voussoir."])]
    native(session,EN)
    approve(session,scope)
    for n,(literal,units) in enumerate(turns,1):
        previous=blocks.active_units(json.loads(json.dumps(session["text_state"])))
        session["round"]=n
        session["turns"].append({"round":n,"question":"¿Qué más distingue?","clarifications":[],"answer":literal})
        inp=native(session,units)
        assert all(t in inp["request"]["prompt"] for t in previous.values())
        approve(session,scope)
        assert session["queries"][-1]["text"]==" ".join([*previous.values(),*units])
    assert [verified_personal_admission(session,i,scope=scope)["round"] for i in range(4)]==list(range(4))
    session["personal_confirmations"][0]["offer"]["source_es"]="cambiado"
    assert verified_personal_admission(session,0,scope=scope) is None
    assert verified_personal_admission(session,3,scope=scope) is None


@pytest.mark.parametrize("original,units",[
    (SOURCE,["I see a blue door.",EN[1]]),
    (SOURCE,["I do not see a red door.",EN[1]]),
    ("Veo una puerta roja y una voluta irisada.",["I see a green door and an iridescent volute."]),
    ("Veo una voluta irisada y una puerta roja.",["I see an iridescent volute and a green door."]),
    ("Veo una puerta roja y una ventana verde. Distingo una voluta irisada.",
     ["I see a green door and a red window.",EN[1]]),
    ("Veo una puerta roja. No veo una puerta roja. Distingo una voluta irisada.",
     ["I see a red door.","I do not see a red door.",EN[1]]),
    ("Distingo una voluta con la inscripción «UNO».",["I distinguish a volute with the inscription «DOS»."]),
    ("Hay un banco. Distingo una voluta irisada.",["There is a bank.",EN[1]]),
])
def test_known_incompatibility_blocks_even_when_other_clause_is_opaque(original,units):
    s,scope=fixture(original)
    native(s,units)
    assert personal_review_offer(s,scope=scope) is None
    with pytest.raises(blocks.BlockError):
        confirm_personal_text(s,{"offer_sha256":"a"*64,"confirmed":True},scope=scope)


def test_refuses_stale_or_cross_session_permission_and_non_native_evidence():
    s,scope=fixture()
    native(s,EN)
    offer=personal_review_offer(s,scope=scope)
    assert offer and offer["original_es"]==SOURCE
    assert offer["source_sha256"]==blocks.text_digest(SOURCE)
    approval={"offer_sha256":offer["offer_sha256"],"confirmed":True}
    for change in ({"confirmed":False},{"confirmed":1},{"offer_sha256":"x"*64},{"new_text":"edited"}):
        with pytest.raises(blocks.BlockError):
            confirm_personal_text(s,{**approval,**change},scope=scope)
    different={**scope,"session_id":str(uuid4())}
    with pytest.raises(blocks.BlockError):
        confirm_personal_text(s,approval,scope=different)
    for path,value in (
        (("id",),str(uuid4())),(("status",),"cancelled"),(("stop_code",),"STOPPED_MEMORY"),
        (("text_admissions","0","final_verdict","reason"),"SEMANTIC_MISMATCH"),
        (("workers",0,"terminal","released"),False),
        (("workers",0,"terminal","result","format_proof","parser_can_end"),False),
        (("workers",0,"terminal","result","producer"),"other"),
        (("workers",0,"terminal","result","raw_output"),"[]"),
        (("workers",0,"terminal","telemetry","dispatch_release","terminal_sha256"),"b"*64),
        (("workers",0,"operation","input_sha256"),"b"*64),
        (("description",),"Otro original.")):
        other=deepcopy(s)
        dest=other
        for key in path[:-1]:
            dest=dest[key]
        dest[path[-1]]=value
        assert personal_review_offer(other,scope=scope) is None


def test_conflicting_update_does_not_override_manually_confirmed_history():
    session,scope=fixture()
    native(session,EN)
    approve(session,scope)
    session["round"]=1
    session["turns"].append({"round":1,"question":"¿Qué observa?","clarifications":[],
                             "answer":"No veo una puerta roja. Distingo un friso ondulado."})
    native(session,["I do not see a red door.","I see a wavy frieze."])
    assert personal_review_offer(session,scope=scope) is None
