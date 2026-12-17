"""Prueba de integración de software, sin autoridad ni deducción de resultados de modelos."""
from copy import deepcopy
from dataclasses import replace
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import pytest
from tests.test_factorial_runtime_adapter import ordinary_store,job
from src.tfg_phase0.development_dialogue_profile import VERSION,TEXT,ENVIRONMENT,read_profile,file_sha
from src.tfg_phase0.factorial_observer import digest,PROTOCOL
from src.tfg_phase0.pgx_observer_session import operation_sha256,SessionObserverClient
from src.tfg_phase0.factorial_execution import CampaignPaused
from backend.atlas_api.dialogue_pgx import PGXQuestionBinding
from backend.atlas_api.dialogue_workers import Terminal
from backend.atlas_api.dialogue_panel import MISSING_REASON
from backend.atlas_api.dialogue_sessions import flexible_review_verdict
from backend.atlas_api.factorial_adapter import FactorialSessionAdapter,session_id_for
from scripts.pgx_publish_question_review import publish
from src.tfg_phase0.development_review_authority import review_request,fetch,OUTPUT,audit_completed
from src.tfg_phase0.pgx_supervisor_client import SupervisorClient
import os

class SyntheticSupervisor:
    """Respuesta de estado en memoria. El lector de la proyección es el de PGX."""
    read_released=SupervisorClient.read_released
    def __init__(self,dir):
        self.outbox=dir
        self.outbox.mkdir(mode=0o700)
        self.supervisor_uid=os.geteuid()
        self.statuses={}
        self.reads=0
    def call(self,action,*,session_id,operation_sha256):
        assert action=="status"
        self.reads+=1
        return deepcopy(self.statuses[session_id,operation_sha256])
    def register_fixture(self,record,scope,profile,code,basis):
        req=review_request(record,scope,profile)
        key=digest(req)
        sid=req["session_id"]
        origin=record["terminal"]["telemetry"]["supervisor_terminal"]
        self.statuses[sid,origin["operation_sha256"]]=deepcopy(origin)
        result={"contract":OUTPUT,"session_id":sid,"operation_sha256":key,
                "release_sha256":digest(["synthetic-review-release",key]),
                "native_terminal_sha256":digest(["synthetic-review-terminal",key]),
                "request":req,"ground_truth_used":False,"reviewer":req["reviewer"],
                "code":code,"basis":basis,"wall_seconds":0}
        target=self.outbox/(key+".json")
        target.write_text(json.dumps(result))
        target.chmod(0o600)
        receipt={"status":"SUCCEEDED","operation_sha256":key,"reservation_sha256":digest(["synthetic-review-reserve",key]),
                 "terminal_sha256":result["native_terminal_sha256"],"release_sha256":result["release_sha256"],
                 "output_sha256":sha256(target.read_bytes()).hexdigest()}
        receipt["sha256"]=digest(receipt)
        self.statuses[sid,key]=receipt
        return key,target


def load(p):return json.loads(p.read_bytes())

def exercise_arms(tmp_path,monkeypatch, *, reject_color=False, long_recovery=False, report=None, private_fixture=None,
                  share=True, capture=None):
    if not share:
        assert private_fixture is None and not long_recovery and not reject_color
    root=Path(__file__).resolve().parents[1]
    seal=file_sha(root/'config/dialogue-exterior-development.json')
    for key,value in dict(**ENVIRONMENT,ATLAS_DEVELOPMENT_DIALOGUE_SHA256=seal).items():monkeypatch.setenv(key,value)
    read_profile(root,expected=seal,environment=ENVIRONMENT)
    saved=load(root/"tests/fixtures/factorial_c3_development.json")
    assert saved["simulation"]
    text=saved["text"]
    choices={0:saved["questions"][:2],1:saved["questions"][2:3],2:saved["questions"][3:]}
    review_count=3
    if reject_color:
        # Otro literal de la misma ronda archivada. El rechazo P se simula
        # para probar la recuperación. No cambia la anotación independiente.
        shape = "¿Cómo es la forma del edificio?"
        choices[2].append(shape)
        saved["turns"][2]["question"] = shape
        review_count += 1
    if long_recovery:
        # Tres fallos estructurales más, incluidos dos intentos que abren
        # el catálogo. Se conservan 8 preguntas, 4 revisiones y 27 posiciones.
        assert reject_color
        choices[1][:0] = ["¿Cómo están dispuestos los pasos?", "¿Cuántas aceras ves?"]
        choices[2][1:] = [saved["questions"][1], "¿Qué forma tiene el edificio?"]
        saved["turns"][2]["question"] = choices[2][-1]
    desc=saved['description']
    desc_sha=sha256(desc.encode()).hexdigest()
    location="H31" if capture is not None else "fixture"
    observer=dict(protocol=PROTOCOL,runner_uid=994,observer_uid=995,custody_only=False,model="fixture-only",
                  document_bindings={location:desc_sha})
    observer['sha256']=digest(observer)
    if private_fixture is not None:
        assert not reject_color and not long_recovery
        observer=private_fixture.initialize(saved)
    calls=Counter()
    class SyntheticClient(SessionObserverClient):
        def _call(self,body):
            envelope=body["request"]
            message=envelope["request"]
            i=message["question"]["round"]-1
            turn=saved["turns"][i]
            assert turn["question"]==message["question"]["question"]
            calls["answers"]+=1
            if private_fixture is not None:
                result=private_fixture.respond(envelope)
                assert result["answer"]==turn["answer"]
                return result
            return dict(observer_sha256=observer['sha256'],prompt_version=PROTOCOL,session_id=envelope["session_id"],
                request_sha256=digest(message),answer=turn["answer"],operation_sha256=operation_sha256(envelope),
                receipt_sha256=digest({"fixture":message}),elapsed_seconds=0,cached=False,model="fixture-only")
    class SyntheticLink:
        def __call__(self,state,request):
            calls["answer_requests"]+=1
            return self.released_envelope(state,request)
        released_envelope=PGXQuestionBinding.released_envelope
    supervisor=SyntheticSupervisor(tmp_path/'outbox')
    invalid=Counter()
    restarts=Counter()
    def open_store():
        st,profile=ordinary_store(tmp_path/'runtime')
        st.development_review_client=supervisor
        st.visual_minimum=0
        workers=st.workers
        workers.root=tmp_path/'runtime/operations'
        workers.root.mkdir(exist_ok=True)
        workers.flexible_units_only=workers.cartographic_fidelity=workers.protected_dispatch=True
        workers.qwen_units_prompt_version=TEXT
        workers.question_recovery_policy=VERSION
        return st,profile,workers.ports["panel"]
    st,profile,base_panel=open_store()
    def reopen(phase):
        nonlocal st,profile,base_panel
        checkpoint=st.load(sid)
        counts=dict(calls)
        st.close()
        st,profile,base_panel=open_store()
        st.workers.ports.update(panel=panel,question=scripted,text=scripted)
        assert st.load(sid)==checkpoint and counts==calls
        restarts[phase]+=1
    def panel(op,payload,event):
        calls['panel']+=1
        assert payload["visual_token_budget"]==2000
        reference=saved["panels"][op["round"]]
        active=len(reference["images"])
        out=base_panel(op,payload,event)
        result=deepcopy(out.result)
        result.update(minimum_images=0,image_count=active,images=result['images'][:active])
        for row in result["candidates"][active:]:
            row.update(visual_status="unavailable",image_ref=None,missing_reason=MISSING_REASON,association=None)
        for row in result["images"]:
            row["source_sha256"]=row["sha256"]=digest(["synthetic",row['rank']])
        return replace(out,result=result)
    def scripted(op,payload,_event):
        k=op["round"]
        stage=op["stage"]
        calls[stage]+=1
        if stage=="text":
            return Terminal(**op,status="SUCCEEDED",released=True,result=deepcopy(text[k]))
        recovery=payload['question_recovery']
        assert recovery["version"]==VERSION
        slot=2 if recovery.get("contingency") else int(bool(recovery["retry"]))
        result={"main_question":choices[k][slot]}
        # Terminal de prueba del mismo contrato usado por los tests PGX. No se publica fuera de tmp_path.
        receipt={"status":"SUCCEEDED",**{key+"_sha256":digest(["synthetic",key,op]) for key in
                          ("operation","reservation","terminal","release","output")}}
        receipt["sha256"]=digest(receipt)
        return Terminal(**op,status="SUCCEEDED",released=True,result=dict(main_question=result["main_question"],
                    clarifications=[],validated=True,panel_sha256=digest(payload['panel'])),
                    telemetry=dict(supervisor_terminal=receipt,pgx_authority_sha256=digest(["synthetic"])))
    st.workers.ports.update(panel=panel,question=scripted,text=scripted)
    campaign=digest(["software-fixture",seal] if share else ["separate-software-fixture",seal])
    if capture is not None:
        from src.tfg_phase0 import factorial_execution as fx
        cohort=[dict(location_id=location, region="centro", description_length="short", description=desc)]
        runtime={"simulation_only":True, "profile":seal, **({"prefix_reuse":fx.PREFIX_REUSE} if share else {})}
        plan=dict(cohort=cohort, catalog=profile.ids, runtime=runtime, development=True)
        campaign=fx.plan_campaign(**plan)[0]["sha256"]
        closed={}
    client=SyntheticClient(None,observer)
    def adapter():
        return FactorialSessionAdapter(st,profile,campaign_sha=campaign,observer=client,observer_binding=SyntheticLink(),
                                answer_receipts=tmp_path/'answers',reuse_prefixes=share,interval=.005)
    arms={}
    states=[]
    try:
        for index in range(8):
            row=job(bool(index&4),bool(index&1),bool(index&2))
            row["location_id"]=location
            row["description_sha256"]=desc_sha
            sid=session_id_for(campaign,row)
            execute=adapter().execute
            for _ in range(12):
                try:
                    final=execute(row,desc)
                    break
                except CampaignPaused as paused:
                    reopen("review_pending")
                    state=st.load(sid)
                    assert paused.detail["status"]=="awaiting_question_review",paused.detail
                    file=Path(state["pending"]["ready_file"])
                    scope=load(file.with_name('question-review.request.json'))
                    level,code=("B",[]),"B"
                    literal = scope["projection"]["main_question"]
                    if reject_color and literal == saved["questions"][-1]:
                        level,code=("C",["grounded_options_or_neutral"]),"P"
                    else:
                        assert literal==saved["turns"][state["round"]]["question"]
                        if reject_color and state["round"] == 1:
                            level,code=("A",[]),"A"
                    record=state["workers"][-1]
                    key,proj=supervisor.register_fixture(record,scope,seal,code,"Detalle visible sin presuposición adicional.")
                    v=fetch(supervisor,record,scope,seal)
                    assert v["reviewer"]==scope["reviewer"]
                    dst=tmp_path/'revision.json'
                    def send():
                        return publish(st.root,sid,dst,review_client=supervisor)
                    def deny(label,action):
                        with pytest.raises(ValueError): action()
                        invalid[label]+=1
                        assert not file.exists()
                    dst.write_text(json.dumps(v))
                    dst.chmod(0o600)
                    deny("without_authority",lambda:publish(st.root,sid,dst))
                    for change in ("reviewer","runtime","ground_truth_used","review_request_sha256","round_sha256",
                                   "wall_seconds","interrogatives","checks"):
                        dst.write_text(json.dumps({**v,change:"incorrecto"}))
                        deny(change,send)
                    dst.write_text(json.dumps(v))
                    data=proj.read_bytes()
                    proj.write_bytes(data+b" ")
                    deny("outbox_changed",send)
                    proj.write_bytes(data)
                    ref=supervisor.statuses[sid,key]
                    for field in ("reservation_sha256","terminal_sha256","release_sha256","output_sha256"):
                        other=record["terminal"]["telemetry"]["supervisor_terminal"][field]
                        r={k:v for k,v in ref.items() if k!="sha256"}
                        r[field]=other
                        r["sha256"]=digest(r)
                        supervisor.statuses[sid,key]=r
                        deny("same_"+field,send)
                    supervisor.statuses[sid,key]=ref
                    dq=record["terminal"]["telemetry"]["supervisor_terminal"]
                    supervisor.statuses[sid,dq["operation_sha256"]]={}
                    deny("dq_unverified",send)
                    supervisor.statuses[sid,dq["operation_sha256"]]=dq
                    supervisor.statuses[sid,key]={"operation_sha256":key,"status":"PENDING"}
                    deny("review_pending",send)
                    supervisor.statuses[sid,key]=ref
                    result=send()
                    assert (result["level"],result["reasons"])==level
                    assert send()==result
                    calls['reviews']+=1
                    reopen("review_written")
                    execute=adapter().resume
            else:raise AssertionError('No se alcanza el cierre')
            state=st.load(sid)
            assert state["source"]=="simulation" and state["status"]=="completed"
            assert len(final["final_order"])==50 and len(state["final_ranking"]["results"])==10
            assert len(state["rankings"])==(4 if index>=4 else 1)
            assert [r["text"] for r in state["queries"]]==[r["text"] for r in saved["queries"]][:len(state["queries"])]
            if index>=4:assert state["turns"]==saved["turns"]
            if index>=4:
                budget=audit_completed(st,state)
                assert budget["slots"]==15+sum(map(len,choices.values()))+review_count and budget["maximum_slots"]==33, (budget["logical_counts"], calls)
                assert not budget["dispatch_allowed"] and budget["issued_authorizations"]==0
                raw=proj.read_bytes()
                proj.write_bytes(raw+b" ")
                with pytest.raises(ValueError):adapter().resume(row,desc)
                invalid["resume_tampered_projection"]+=1
                proj.write_bytes(raw)
            if index>=4:
                states.append(state)
                if index==4: variant=row["variant"]
            reopen("completed")
            count=dict(calls)
            replay=adapter().resume(row,desc)
            assert replay['final_order']==final['final_order'] and calls==count
            if capture is not None:
                capture(index,st.load(sid),replay)
                closed[row["variant"]]=replay
            arms["V%02d"%(index+1)]=dict(modules=state["interactive_modules"],rounds=state["round"],
                            prefix=bool(state.get('prefix_reuse')),top10=10,reserve=50,reopened=True)
        if capture is not None:
            # Persistir los terminales obtenidos. Ningún trabajador vuelve a ejecutarse.
            def write(row, text):
                assert text == desc
                return closed[row["variant"]]
            assert fx.run_campaign(tmp_path/"closed", **plan, execute=write)["new"]==8
            assert fx.run_campaign(tmp_path/"closed", **plan, execute=write)["new"]==0 and calls==count
        if not share:
            assert calls==dict(answers=12,answer_requests=12,panel=12,text=20,question=16,reviews=12)
            assert restarts=={"review_pending":12,"review_written":12,"completed":8}
            assert not any(row["prefix"] for row in arms.values())
            return dict(calls=calls,restarts=restarts)
        assert calls==dict(answers=3,answer_requests=3,panel=3,text=1+len(text),question=sum(map(len,choices.values())),reviews=review_count)
        from src.tfg_phase0.development_continuity import audit_dialogue_branches
        receipts=[load(tmp_path/"answers"/states[0]["id"]/f"Q{i}.json") for i in [1,2,3]]
        def audit():
            return audit_dialogue_branches(states, receipts=receipts, observer=observer,
                         location=location, variant=variant, profile_sha256=seal)
        assert restarts=={"review_pending":review_count, "review_written":review_count, "completed":8}
        b11=audit()
        if private_fixture is not None:
            private_fixture.check_after_reopen(variant,receipts)
        assert b11["slots"]==(27 if long_recovery else 24 if reject_color else 22) and b11["certifies_b11"] is False
        assert b11["dispatch_allowed"] is False and b11["issued_authorizations"]==0
        # Cada mutación es independiente, se deshace también si falla el diagnóstico.
        def mutate(label, record, field, new):
            original=record[field]
            assert original!=new
            record[field]=new
            try:
                with pytest.raises(ValueError):
                    audit()
                invalid["b11."+label]+=1
            finally:
                record[field]=original
        base=states[0]
        for i in range(4):
            mutate("qwen.raw",base["text_admissions"][str(i)],"raw_output","")
            mutate("qwen.source",base["text_admissions"][str(i)],"source","")
            mutate("query",base["queries"][i],"text","")
            mutate("reserve",base["rankings"][i],"reserve",[])
            mutate("ranking",base["rankings"][i]["ranking"],"exhaustive",False)
            mutate("profile",states[i],"dialogue_profile_sha256","z"*64)
            mutate("final",states[i]["final_ranking"],"results",[])
            if i==3:continue
            mutate("panel",base["panels"][i],"image_count",-1)
            mutate("request",receipts[i],"session_id",states[i+1]["id"])
            mutate("answer",receipts[i]["result"],"answer","Respuesta ajena")
            mutate("turn",base["turns"][i],"answer","")
            mutate("prefix",states[i+1]["prefix_reuse"],"handoff_sha256","a"*64)
            mutate("module",states[i+1]["interactive_modules"],"dialogue",False)
        mutate("isolation",observer,"observer_uid",observer["runner_uid"])
        mutate("custody",base["refinement_handoff"]["provenance"],"ground_truth_used",True)
        mutate("transfer",base["refinement_handoff"]["refinement_result"],"reserve_top_n",[])
        mutate("projection",base["refinement_handoff"]["refinement_result"]["last_valid_ranking"]["results"][200],
               "cosine_similarity",-1.02)
        mutate("reused_osm",states[3]["workers"][-2]["terminal"]["result"],"candidate_order",[])
        mutate("vlm",states[3]["workers"][-1]["terminal"],"released",False)
        assert audit()==b11
        if report is None:
            report = tmp_path / "factorial-integrado.json"
        report.write_text(json.dumps(dict(profile=seal,calls=calls,arms=arms,
                 b11=b11,restarts=restarts,mode="simulation",release_checks=invalid,synthetic_gallery=256,protected_runs=0,model_calls=0,ground_truth_used=False),
                 ensure_ascii=False,indent=2)+'\n')
    finally:
        st.close()
    return dict(calls=calls,restarts=restarts)


def compare_arms(tmp_path, monkeypatch):
    """Contraste de software sin acceso a los canales de inferencia ni a GT."""
    from importlib import import_module
    from time import monotonic
    from src.tfg_phase0.factorial_execution import sealed
    latency=import_module("fases.06_analisis_documentacion.latencia_factorial")
    output={}
    rows={}
    for mode in ("separate", "projected"):
        folder=tmp_path/mode
        folder.mkdir(mode=0o700)
        results={}
        snapshots={}
        initial={}
        def capture(index, state, terminal):
            code=f"V{index+1:02d}"
            results[code]=terminal
            if code in ("V01","V05"):
                initial[code]=state
            assert state["source"]=="simulation" and state["status"]=="completed"
            assert terminal["runtime"]["session_sha256"]==digest(state)
            steps=[]
            for n,entry in enumerate(state["rankings"]):
                query=state["queries"][n]
                ranking=entry["ranking"]["results"]
                assert entry["query"]==query and len(ranking)==256
                assert entry["reserve"]==ranking[:50]
                assert query["text_sha256"]==sha256(query["text"].encode()).hexdigest()
                steps.append(digest([n,query["text"],query["accumulated"]["positions"],
                                     entry["catalog_identity"],ranking,entry["reserve"]]))
            assert [row["candidate_id"] for row in state["final_ranking"]["results"]]==terminal["final_order"][:10]
            snapshots[code]=dict(steps=steps,turns=digest(state["turns"]),
                                 final=digest(terminal["final_order"]),reserve=digest(terminal["reserve_order"]),
                                 refiners=[(w["stage"],w["result_sha256"]) for w in terminal["runtime"]["workers"]
                                           if w["stage"] in ("osm","vlm")])
        start=monotonic()
        observed=exercise_arms(folder,monkeypatch,share=mode=="projected",capture=capture)
        elapsed=monotonic()-start
        baseline=latency.contrast_e0(initial["V01"],initial["V05"])
        assert all(baseline["equal"].values())
        assert not any(baseline["equal_requests"].values()) and not baseline["authorizes_reuse"]
        assert baseline["different_policies"]==["dialogue_continuation_policy"]
        assert not baseline["equal_native_tokens"]  # La simulación no acredita tokenización nativa.
        for change in (
            lambda x:x["queries"][0].update(state_sha256="0"*64),
            lambda x:x["text_state"]["events"][0]["review"].update(proposal_sha256="0"*64),
            lambda x:x["workers"][1]["terminal"].update(released=False),
            lambda x:x["rankings"][0]["ranking"]["native_ranking"].update(ground_truth_used=True),
        ):
            damaged=deepcopy(initial["V05"])
            change(damaged)
            with pytest.raises(ValueError):
                latency.contrast_e0(initial["V01"],damaged)
        trail=set()
        counts=latency.trace_block(results, seen=trail)
        with pytest.raises(ValueError, match="entre ubicaciones"):
            latency.trace_block(results, seen=trail)
        persisted=latency.analyze(folder/"closed")["complete_block_accounting"]
        assert persisted["all_blocks_traced"] and persisted["traced_blocks"]==1
        for key in ("owned","projected","answers","question_attempts","refinement_fallbacks","released_visual_vetoes"):
            assert counts[key]==persisted[key]
        assert counts["owned"]["text"]==counts["owned"]["retrieval"]==observed["calls"]["text"]
        assert counts["answers"]["declared_new"]==observed["calls"]["answers"]
        assert counts["owned"]["vlm"]==4 and not counts["projected"].get("vlm")
        assert counts["owned"]["osm"]==(4 if mode=="separate" else 2)
        assert counts["question_attempts"]["owned"]==observed["calls"]["question"]
        assert counts["projected"].get("text",0)==(0 if mode=="separate" else 15)
        assert counts["answers"].get("projected",0)==(0 if mode=="separate" else 9)
        rows[mode]=snapshots
        output[mode]=dict(observed,accounting=counts,initial=baseline,wall_s=elapsed,
                          stored_bytes=sum(p.stat().st_size for p in folder.rglob("*") if p.is_file()))
    for code, comparison in rows["separate"].items():
        for key,value in comparison.items():
            assert value==rows["projected"][code][key],(code,key)
    # Alteraciones de recibos en memoria, sin ninguna nueva ejecución.
    projected=results["V08"]["runtime"]
    retry=deepcopy(projected["workers"][-1])
    retry.update(operation_id="simulated-veto",status="PREFLIGHT_FAILED",result_sha256=None)
    projected["workers"].insert(-1,retry)
    assert latency.trace_block(results)["released_visual_vetoes"]==1
    retry["released"]=False
    with pytest.raises(ValueError,match="Veto visual"):
        latency.trace_block(results)
    projected["workers"].pop(-2)
    for row,key,value in (
        (projected["workers"][0],"elapsed_seconds",0.5),
        (projected["workers"][-1],"round",1),
        (projected["question_attempts"][0],"attempt",0),
        (results["V05"]["ct2l_e0"][0],"cosine_similarity",2.0),
        (results["V02"],"final_order",results["V02"]["final_order"][:49]),
        (projected["workers"][0],"terminal_sha256","1"*64),
        (projected["prefix_reuse"],"campaign_sha256","0"*64),
        (projected["observer_answers"][1],"new_codex_inference",True),
        (projected["observer_answers"][0],"source_receipt_sha256","4"*64),
        (projected["workers"][-1],"operation_id",results["V07"]["runtime"]["workers"][-1]["operation_id"]),
    ):
        old=row[key]
        row[key]=value
        try:
            with pytest.raises(ValueError):
                latency.trace_block(results)
        finally:
            row[key]=old
    assert latency.trace_block(results)==output["projected"]["accounting"]
    return sealed(dict(contract="factorial-synthetic-comparison/v1",**output,
                       arms_equal=len(rows["projected"]),rankings_equal=sum(len(r["steps"]) for r in rows["projected"].values()),
                       synthetic_candidates=256,protected_runs=0,model_calls=0,ground_truth_used=False,
                       authorizes_reuse=False,dispatch_allowed=False))
