"""Contratos del recuento v11. Los identificadores y textos son sintéticos."""
from copy import deepcopy
from uuid import uuid4

import pytest

from src.tfg_phase0.development_trajectory_receipts import account, VERSION, REVIEWER, digest


def make_state():
    sid=str(uuid4())
    def worker(stage,n):
        op=dict(stage=stage,round=n,operation_id=str(uuid4()),session_id=sid)
        term=dict(**op,status="SUCCEEDED",released=True)
        return dict(operation=op,status="SUCCEEDED",terminal=term)
    def question(n,level):
        row=worker("question",n)
        row["terminal"]["result"]=dict(main_question=f"Pregunta de prueba {n}",clarifications=[])
        row["question_admission"]=dict(level=level,reasons=["muestra"] if level=="C" else [])
        row["question_review"]=dict(receipt_sha256=digest(row),status="REJECTED" if level=="C" else "ACCEPTED",
                                    review_issue="muestra" if level=="C" else None)
        return row
    state=dict(id=sid,status="completed",round=3,question_policy=VERSION,question_reviewer=REVIEWER,
               question_maximum_attempts=3,interactive_modules=dict(dialogue=True),reserve_size=50,
               description="Descripción de prueba",queries=[dict(round=i) for i in range(4)],
               rankings=[dict(round=i,reserve=list(range(50))) for i in range(4)],
               turns=[],workers=[worker("text",0),worker("retrieval",0)],question_recoveries={})
    for i in range(3):
        state["workers"].extend([worker("panel",i),question(i,"A" if i==0 else "B"),
                                 worker("text",i+1),worker("retrieval",i+1)])
        state["turns"].append(dict(round=i+1,question=f"Pregunta de prueba {i}",answer="Prueba",clarifications=[]))
        state["question_recoveries"][str(i)]=[dict(category="semantic",code="INVALID_QUESTION",
                                             attempt=question(i,"C")) for _ in range(2)]
    return state


def test_separate_limit_does_not_authorize():
    state=make_state()
    proof=account(state)
    assert proof["slots"]==proof["maximum_slots"]==33 and proof["legacy_slots"]==18
    assert proof["issued_authorizations"]==0 and not proof["dispatch_allowed"] and not proof["legacy_supported"]
    for left,right in zip(proof["records"],proof["records"][1:]):
        assert left["chain"]==right["previous"]
    assert account(deepcopy(state))==proof
    state["turns"][1]["answer"]="Diferente"
    assert proof["chain_sha256"]!=account(state)["chain_sha256"]


def test_local_check_and_stop_still_count_slots():
    state=make_state()
    rejected,stop=state["question_recoveries"]["1"]
    del rejected['attempt']['question_review']['receipt_sha256']
    rejected['attempt']['question_review']['source']='question_structure'
    stop['category']='computational'
    stop['code']=stop['attempt']['status']=stop['attempt']['terminal']['status']='STOPPED_MEMORY'
    del stop['attempt']['question_review'],stop['attempt']['question_admission']
    proof=account(state)
    assert proof['slots']==31 and proof['notes']==dict(resource_stops=1,local_rejections=1)
    assert proof['logical_counts']['dq_pilot']==9 and proof['logical_counts']['review']==7


@pytest.mark.parametrize('bad', [
    "duplicates","status","round","different_query","source","missing_review","duplicate_review","third_retry",
    "wrong_status","no_panel","unreleased","not_answered","unpublished","external","no_reserve",
    "foreign_identity","wrong_round","mix","answer","changed_approval","too_many_clarifications","projected_launch",
    "groundless_veto","false_fallback","pending","prior_wrong_code"])
def test_divergence(bad):
    s=make_state()
    q=s['workers'][3]
    rejected=s['question_recoveries']['0'][0]
    prior=rejected['attempt']
    if bad=="duplicates":prior['operation']['operation_id']=q['operation']['operation_id']
    if bad=="status":s['status']='stopped'
    if bad=="round":s['round']=2
    if bad=="different_query":s["queries"][2]["round"]=3
    if bad=="source":s['prefix_reuse']={'base_session_id':'distinta'}
    if bad=="missing_review":del q['question_review']['receipt_sha256']
    if bad=="duplicate_review":prior['question_review']['receipt_sha256']=q['question_review']['receipt_sha256']
    if bad=="third_retry":s['question_recoveries']['0'].append(deepcopy(rejected))
    if bad=="wrong_status":q["status"]="FAILED"
    if bad=="no_panel":del s['workers'][2]
    if bad=="unreleased":prior['terminal']['released']=False
    if bad=="not_answered":s['turns'][0]['answer']=''
    if bad=="unpublished":s['turns'][0]['question']='nueva'
    if bad=="external":s["question_reviewer"]="otro"
    if bad=="no_reserve":s["rankings"][0]["reserve"].pop()
    if bad=="foreign_identity":q['operation']['session_id']=str(uuid4())
    if bad=="wrong_round":q['operation']['round']=2
    if bad=="mix":s["interactive_modules"]["dialogue"]=False
    if bad=="answer":s['turns'][0]['round']=2
    if bad=="changed_approval":q['question_admission']['level']='C'
    if bad=="too_many_clarifications":
        q['terminal']['result']['clarifications']=s['turns'][0]['clarifications']=['uno','dos','tres']
    if bad=="projected_launch":
        q['terminal']['telemetry']=dict(dq_projection=dict(new_native_launches=1,new_model_forwards=0,new_authorizations=0))
    if bad=="groundless_veto":prior['question_admission']['reasons']=[]
    if bad=="false_fallback":rejected["category"]="computational"
    if bad=="pending":prior["question_review"]["status"]="PENDING"
    if bad=="prior_wrong_code":rejected['code']="OTHER"
    with pytest.raises(ValueError):account(s)


def test_replay_boundaries_and_complete_handoff():
    from src.tfg_phase0.development_trajectory_receipts import replay_checkpoint, resume_replay
    state = make_state()
    profile = digest({"development": True})
    cursor = replay_checkpoint(state, 0, profile_sha256=profile)
    for n in range(34):
        assert cursor["through"] == len(cursor["consumed"]) == n
        assert cursor["issued_authorizations"] == 0 and not cursor["dispatch_allowed"]
        cursor = resume_replay(state, cursor, archive_sha256=digest(state),
                               checkpoint_sha256=digest(cursor), profile_sha256=profile)
    assert cursor is None
    for value in (True, -1, 34, 3.5):
        with pytest.raises(ValueError):
            replay_checkpoint(state, value, profile_sha256=profile)


@pytest.mark.parametrize("fault", ["insert", "skip", "query", "reserve", "response", "operation",
                                   "profile", "session", "grant", "chain", "switch", "stale"])
def test_snapshot_cannot_change_history_or_authorize(fault):
    from src.tfg_phase0.development_trajectory_receipts import replay_checkpoint, resume_replay
    s = make_state()
    key = digest("profile")
    cursor = replay_checkpoint(s, 15, profile_sha256=key)
    archive, receipt = digest(s), digest(cursor)
    if fault == "insert": cursor["consumed"].append(cursor["consumed"][-1])
    if fault == "skip": cursor["through"] += 1
    if fault == "query": s["queries"][0]["text"] = "otra"
    if fault == "reserve": s["rankings"][0]["reserve"].reverse()
    if fault == "response": s["turns"][0]["answer"] += "!"
    if fault == "operation": s["workers"][0]["terminal"]["altered"] = 1
    if fault == "profile": key = digest("profile2")
    if fault == "session": cursor["session"] = str(uuid4())
    if fault == "grant": cursor["dispatch_allowed"] = True
    if fault == "chain": cursor["chain"] = digest("otro")
    if fault == "switch": s["interactive_modules"]["osm"] = True
    if fault == "stale": cursor = replay_checkpoint(s, 14, profile_sha256=key)
    with pytest.raises(ValueError):
        resume_replay(s, cursor, archive_sha256=archive, checkpoint_sha256=receipt, profile_sha256=key)
    if fault != "stale":
        with pytest.raises(ValueError):
            resume_replay(s, cursor, archive_sha256=digest(s), checkpoint_sha256=digest(cursor), profile_sha256=key)


def test_stopped_retrieval_cannot_be_resumed_or_reused():
    from src.tfg_phase0.development_trajectory_receipts import stopped_boundary
    sid = str(uuid4())
    op = dict(stage="retrieval", round=0, source="supervised", session_id=sid,
              input_sha256="b"*64, operation_id=str(uuid4()))
    lease = dict(component="crosstext2loc", operation_id=op["operation_id"],
                 session_id=sid, operation_sha256="a"*64)
    native = dict(status="STOPPED_MEMORY", ground_truth_used=False, operation_sha256=lease["operation_sha256"],
                  operation_id=op["operation_id"], release_verified=True, postflight_sha256="c"*64,
                  ranking_sha256=None)
    rel = dict(lease=lease, cgroup_state="removed", postflight_sha256="c"*64, terminal_sha256=digest(native))
    terminal = dict(**op, released=True, status=native["status"], result={},
                    telemetry=dict(supervisor_terminal=native))
    state = dict(status="stopped", stop_code=native["status"], id=sid, round=0, final_ranking=None,
                 turns=[], queries=[{}], rankings=[], workers=[dict(operation=op, terminal=terminal,
                                                                   status=native["status"])])
    def check():
        return stopped_boundary(state, rel, archive_sha256=digest(state), release_sha256=digest(rel))
    result = check()
    assert result["consumed"] == lease["operation_sha256"]
    assert not any(result[k] for k in ("reuse_allowed", "resume_allowed", "dispatch_allowed", "complete"))
    for data, key, invalid in ((state, "rankings", [{}]), (state, "status", "completed"),
                               (terminal, "released", False), (lease, "session_id", str(uuid4())),
                               (rel, "cgroup_state", "active"), (rel, "postflight_sha256", "d"*64),
                               (rel, "terminal_sha256", "e"*64), (terminal, "result", {"new": True})):
        old = data[key]
        data[key] = invalid
        with pytest.raises(ValueError):
            check()
        data[key] = old
    with pytest.raises(ValueError):
        stopped_boundary(state, rel, archive_sha256="a"*64, release_sha256=digest(rel))


def test_invalid_structure_counts_failed_attempt_without_credit():
    state = make_state()
    state["source"] = "supervised"
    row = state["question_recoveries"]["0"][0]["attempt"]
    op = row["operation"]
    op["source"] = state["source"]
    issue = "internal_or_ambiguous_reference"
    native = dict(component="dq_pilot", stage="E0", status="FAILED", result=None,
                  ground_truth_used=False, operation_id=op["operation_id"], operation_sha256=digest(op),
                  evidence={"postflight_sha256":digest([op])},
                  release=dict(verified=True, worker_released=True, cuda_released=True, policy_compliant=False))
    row.update(status="INVALID_QUESTION",
               terminal=dict(**op,status="INVALID_QUESTION",result={},released=True,
                             telemetry=dict(question_issue=issue,supervisor_terminal=native)),
               question_review=dict(status="REJECTED",review_issue=issue,source="question_structure"),
               question_admission=dict(level="C",reasons=[issue]))
    proof = account(state)
    assert proof["slots"] == 32 and proof["logical_counts"]["review"] == 8
    assert proof["notes"]["native_invalid"] == 1 and not proof["dispatch_allowed"]
    for field, value in (("stage","E1"), ("status","SUCCEEDED"), ("ground_truth_used",True),
                         ("release",{}), ("operation_id",str(uuid4())), ("result",{})):
        old = native[field]
        native[field] = value
        with pytest.raises(ValueError):
            account(state)
        native[field] = old
    row["question_admission"]["level"] = "B"
    with pytest.raises(ValueError):
        account(state)


@pytest.mark.parametrize("issue", [
    "invalid_output", "single_question", "nonredundant", "incomplete_question",
    "internal_or_ambiguous_reference", "physical_environment",
])
def test_rechazo_pgx_exige_el_terminal_de_su_ticket(issue):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from src.tfg_phase0.development_review_authority import verify_rejected_dispatch
    from backend.atlas_api.dialogue_workers import StagePending

    state = make_state()
    state["source"] = "supervised"
    row = state["question_recoveries"]["0"][0]["attempt"]
    op = row["operation"]
    op.update(source="supervised", input_sha256=digest("input"))
    authority, key = digest("authority"), digest(op)
    receipt = dict(operation_sha256=key, reservation_sha256=digest("reservation"),
                   terminal_sha256=digest("terminal"), release_sha256=digest("release"),
                   status="INVALID_QUESTION", question_issue=issue)
    receipt["sha256"] = digest(receipt)
    telemetry = dict(question_issue=issue, supervisor_terminal=receipt, pgx_authority_sha256=authority)
    row.update(status="INVALID_QUESTION",
               terminal=dict(**op,status="INVALID_QUESTION",result={},released=True,telemetry=telemetry),
               question_review=dict(status="REJECTED",review_issue=issue,source="question_structure"),
               question_admission=dict(level="C",reasons=[issue]))
    proof = account(state)
    assert proof["notes"]["native_invalid"] == 1 and proof["logical_counts"]["review"] == 8
    assert proof["logical_counts"]["dq_pilot"] == 9 and not proof["dispatch_allowed"]
    ticket = dict(operation=op, authority_sha256=authority, operation_sha256=key)
    port = SimpleNamespace(_ticket=Mock(return_value=ticket), client=SimpleNamespace(call=Mock(return_value=receipt)))
    assert verify_rejected_dispatch(port, row) == key
    port.client.call.assert_called_once_with("status", session_id=state["id"], operation_sha256=key)
    for field in ("reservation_sha256", "terminal_sha256", "release_sha256", "question_issue"):
        port.client.call.return_value = dict(receipt, **{field:digest("otro")})
        with pytest.raises(ValueError):
            verify_rejected_dispatch(port, row)
    port.client.call.reset_mock()
    for field in ("authority_sha256", "operation_sha256"):
        port._ticket.return_value = dict(ticket, **{field:digest("otro")})
        with pytest.raises(ValueError):
            verify_rejected_dispatch(port, row)
    port._ticket.side_effect = StagePending("awaiting_authorization", None)
    with pytest.raises(ValueError):
        verify_rejected_dispatch(port, row)
    port.client.call.assert_not_called()
    for field in ("sha256", "status", "question_issue", "reservation_sha256"):
        telemetry["supervisor_terminal"] = dict(receipt, **{field:digest("otro")})
        with pytest.raises(ValueError):
            account(state)
