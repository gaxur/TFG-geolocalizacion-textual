"""Recuento verificable de posiciones del perfil exterior v11. Solo desarrollo.

El contraste con las 18 posiciones históricas no genera un permiso o un
terminal de Atlas. Cada rechazo consume la posición. La revisión local de
estructura se distingue de una decisión del revisor independiente.
"""
from collections import Counter
from uuid import UUID

from .development_dialogue_profile import REVIEWER, VERSION
from .pgx_supervisor_dispatch import digest, valid_sha
from .pgx_trajectory_scope import COUNTS

EXPECTED = {"qwen":4,"ct2l":4,"panel":3,"dq_pilot":9,"review":9,"observer":3,"handoff":1}


def require(ok, label):
    if not ok:
        raise ValueError(f"Secuencia exterior inconsistente en {label}")


def account(state):
    """Reconstruye E0–E3 cronológicamente sin incluir las ramas de refinamiento."""
    sid=state["id"]
    require(str(UUID(sid)) == sid and state["status"]=="completed" and state["round"]==3
            and state["question_policy"]==VERSION and state["question_reviewer"]==REVIEWER
            and state["question_maximum_attempts"]==3 and state["interactive_modules"]["dialogue"] is True
            and len(state["turns"])==3 and len(state["queries"])==len(state["rankings"])==4
            and state["reserve_size"]==50 and not state.get("prefix_reuse"),"alcance")
    live=[row for row in state["workers"] if row["operation"]["stage"] not in ("osm","vlm")]
    expected=[("text",0),("retrieval",0)]
    for i in range(3):
        expected.extend([("panel",i),("question",i),("text",i+1),("retrieval",i+1)])
    require([(r["operation"]["stage"],r["operation"]["round"]) for r in live]==expected, "orden de E0 a E3")
    old=state.get("question_recoveries",{})
    require(set(old)<={"0","1","2"},"ronda de rechazo")
    counts=Counter()
    physical=Counter()
    seen=set()
    decisions=set()
    materials=[]
    chain=digest({"scope":"v11-software-check","id":sid,"profile":state.get("dialogue_profile_sha256"),
                  "description":state["description"]})

    def add(kind,label,body):
        nonlocal chain
        counts[kind]+=1
        require(counts[kind]<=EXPECTED[kind], "límite de "+kind)
        previous=chain
        chain=digest({"slot":label,"evidence":digest(body),"previous":chain})
        materials.append(dict(slot=label,previous=previous,evidence=digest(body),chain=chain))

    def released(row,stage,index,status="SUCCEEDED"):
        op=row["operation"]
        key=op["operation_id"]
        terminal=row["terminal"]
        require(str(UUID(key))==key and key not in seen and op["session_id"]==sid
                and op["stage"]==stage and type(op["round"]) is int and op["round"]==index
                and row["status"]==terminal["status"]==status and terminal["released"] is True
                and all(terminal[k]==v for k,v in op.items()),"operación única y liberada")
        seen.add(key)
        return terminal

    for row in live:
        op=row["operation"]
        index=op["round"]
        stage=op["stage"]
        if stage!="question":
            t=released(row,stage,index)
            name={"text":"qwen","retrieval":"ct2l","panel":"panel"}[stage]
            label="panel-q"+str(index+1) if stage=="panel" else f"{name}-e{index}"
            if stage=="text":
                require(state["queries"][index]["round"]==index,"consulta")
            if stage=="retrieval":
                require(state["rankings"][index]["round"]==index and
                        len(state["rankings"][index]["reserve"])==50,"reserva")
            add(name,label,t)
            continue
        recoveries=old.get(str(index),[])
        require(len(recoveries)<3, "tres intentos por ronda")
        memory_stops=0
        for n,event in enumerate([*recoveries,{"attempt":row}],1):
            entry=event["attempt"]
            accepted=n==len(recoveries)+1
            label=f"q{index+1}-intento{n}"
            if not accepted and event["category"]=="computational":
                memory_stops+=1
                require(memory_stops==1 and event["code"]=="STOPPED_MEMORY" and "question_review" not in entry
                        and "question_admission" not in entry,"veto de recursos")
                veto=released(entry,"question",index,"STOPPED_MEMORY")
                require(not veto.get("telemetry",{}).get("dq_projection"),"proyección de un fallo")
                add("dq_pilot","dq-"+label,veto)
                physical["resource_stops"]+=1
                continue
            if not accepted:
                require(event["category"]=="semantic" and event["code"]=="INVALID_QUESTION","tipo de reintento")
            if not accepted and entry["status"]=="INVALID_QUESTION":
                # Fallo de estructura ya consumido. No es una salida válida ni
                # una revisión independiente. El recuento no habilita ejecución.
                veto=released(entry,"question",index,"INVALID_QUESTION")
                meta=veto.get("telemetry",{})
                issue=meta.get("question_issue")
                require(veto.get("result")=={}
                        and not meta.get("dq_projection")
                        and entry.get("question_admission")=={"level":"C","reasons":[issue]}
                        and entry.get("question_review")=={"status":"REJECTED","review_issue":issue,
                                                           "source":"question_structure"},"veto de estructura")
                if veto.get("source")=="simulation" and state.get("source")=="simulation":
                    require(issue=="internal_or_ambiguous_reference" and set(meta)=={"question_issue"},
                            "simulación sin autoridad")
                elif "pgx_authority_sha256" in meta:
                    # El puerto protegido entrega el recibo compacto. El cierre
                    # vuelve a leerlo del supervisor mediante el ticket original.
                    from .pgx_supervisor_client import verify_terminal
                    native=meta.get("supervisor_terminal",{})
                    require(state.get("source")==veto.get("source")=="supervised"
                            and set(meta)=={"supervisor_terminal","question_issue","pgx_authority_sha256"}
                            and valid_sha(meta["pgx_authority_sha256"]) and isinstance(native,dict)
                            and valid_sha(native.get("operation_sha256"))
                            and native.get("status")=="INVALID_QUESTION"
                            and native.get("question_issue")==issue,"rechazo protegido de pregunta")
                    verify_terminal(native,native["operation_sha256"])
                else:
                    native=meta.get("supervisor_terminal",{})
                    release=native.get("release",{})
                    require(issue=="internal_or_ambiguous_reference"
                            and veto.get("source")=="supervised" and state.get("source")=="supervised"
                            and native.get("component")=="dq_pilot" and native.get("stage")==f"E{index}"
                            and native.get("status")=="FAILED" and native.get("result") is None
                            and native.get("ground_truth_used") is False
                            and native.get("operation_id")==veto["operation_id"]
                            and valid_sha(native.get("operation_sha256"))
                            and valid_sha(native.get("evidence",{}).get("postflight_sha256"))
                            and all(release.get(k) is True for k in ("verified","worker_released","cuda_released")),
                            "terminal fallido liberado")
                add("dq_pilot","dq-"+label,entry)
                physical["local_rejections"]+=1
                physical["native_invalid"]+=1
                continue
            t=released(entry,"question",index)
            proof=t.get("telemetry",{}).get("dq_projection")
            if proof:
                require(proof["new_native_launches"]==proof["new_model_forwards"]==proof["new_authorizations"]==0
                        and not t["telemetry"].get("supervisor_terminal"),"procedencia de proyección")
                physical["projected_dq"]+=1
            review=entry["question_review"]
            assessment=entry["question_admission"]
            if accepted:
                require(review["status"]=="ACCEPTED" and assessment["level"] in ("A","B")
                        and assessment["reasons"]==[],"admisión")
            else:
                require(review["status"]=="REJECTED" and assessment["level"]=="C" and assessment["reasons"]
                        and review.get("review_issue") in assessment["reasons"],"rechazo")
            add("dq_pilot","dq-"+label,{"terminal":t,"assessment":assessment,"review":review})
            if "receipt_sha256" in review:
                key=review["receipt_sha256"]
                require(valid_sha(key) and key not in decisions,"dictamen independiente")
                decisions.add(key)
                add("review","revision-"+label,review)
            else:
                require(not accepted and review.get("source") in {"question_structure","question_repetition"},
                        "falta dictamen")
                physical["local_rejections"]+=1
            if accepted:
                turn=state["turns"][index]
                require(turn["round"]==index+1 and turn["question"]==t["result"]["main_question"]
                        and turn["clarifications"]==t["result"]["clarifications"]
                        and len(turn["clarifications"])<=2 and isinstance(turn["answer"],str) and turn["answer"].strip(),
                        "respuesta vinculada")
                add("observer","respuesta-q"+str(index+1),turn)
    add("handoff","handoff",dict(text=state["queries"][-1],reserve=state["rankings"][-1]["reserve"]))
    require(all(counts[k]==v for k,v in EXPECTED.items() if k not in ("dq_pilot","review")),"trayectoria")
    require(counts["dq_pilot"] == counts["review"] + physical["local_rejections"] + physical["resource_stops"],
            "denominadores")
    return dict(software_only=True,issued_authorizations=0,dispatch_allowed=False,legacy_slots=sum(COUNTS.values()),
                legacy_supported=False,slots=sum(counts.values()),logical_counts=dict(counts),
                notes=dict(physical),maximum_slots=sum(EXPECTED.values()),maximum_counts=EXPECTED.copy(),
                session=sid,chain_sha256=chain,records=materials)


def replay_checkpoint(state, through, *, profile_sha256):
    """Proyección retrospectiva del prefijo v11, sin tickets ni reserva en Atlas.

    La huella del expediente completo queda fuera del cursor. Solo puede
    reabrirse una traza ya cerrada cuyo sello se conserva por separado.
    """
    proof = account(state)
    require(valid_sha(profile_sha256) and state.get("dialogue_profile_sha256") in (None, profile_sha256),
            "fuentes de diálogo")
    require(type(through) is int and 0 <= through <= proof["slots"], "corte")
    rows = proof["records"][:through]
    labels = [r["slot"] for r in rows]
    completed = sum(label.startswith("respuesta-") for label in labels)
    retrieved = sum(label.startswith("ct2l-") for label in labels)
    translated = sum(label.startswith("qwen-") for label in labels)
    # El terminal de recuperación y el ranking persistido son dos documentos.
    # El de texto y la consulta activa también. Sellar ambos en cada prefijo.
    context = {
        "id": state["id"], "profile": profile_sha256, "description": state["description"],
        "arms": state["interactive_modules"], "turns": state["turns"][:completed],
        "queries": state["queries"][:translated], "rankings": state["rankings"][:retrieved],
    }
    return {
        "format": "development-v11-replay-1", "dispatch_allowed": False, "issued_authorizations": 0,
        "session": state["id"], "through": through, "profile": profile_sha256,
        "prefix_sha256": digest(context), "consumed": labels, "max_slots": sum(EXPECTED.values()),
        "chain": rows[-1]["chain"] if rows else proof["records"][0]["previous"],
    }


def resume_replay(state, checkpoint, *, archive_sha256, checkpoint_sha256, profile_sha256):
    """Comprueba ambos sellos externos antes de avanzar una posición lógica."""
    require(digest(state) == archive_sha256 and digest(checkpoint) == checkpoint_sha256, "sello de reanudación")
    at = checkpoint.get("through")
    expected = replay_checkpoint(state, at, profile_sha256=profile_sha256)
    require(digest(expected) == checkpoint_sha256, "prefijo reconstruido")
    if at == account(state)["slots"]:
        return None
    return replay_checkpoint(state, at + 1, profile_sha256=profile_sha256)


def stopped_boundary(state, release, *, archive_sha256, release_sha256):
    """Cierra un fallo de texto o recuperación sin transformar el veto en un cursor.

    El recibo de desarrollo de CT2L resume el postflight. El de texto conserva
    la sesión nativa con prefijo dq-iterative. Ambos sellan el terminal exacto.
    """
    require(digest(state) == archive_sha256 and digest(release) == release_sha256, "sellos del veto")
    sid = state["id"]
    turn = state["round"]
    require(str(UUID(sid)) == sid and type(turn) is int and 0 <= turn <= 3
            and state["status"] == "stopped" and state["stop_code"] == "STOPPED_MEMORY"
            and state.get("final_ranking") is None and len(state["turns"]) == turn, "parada terminal")
    end = state["workers"][-1]
    op, terminal = end["operation"], end["terminal"]
    stage = op["stage"]
    require(stage in {"text", "retrieval"} and op["round"] == turn and op["session_id"] == sid
            and op["source"] == "supervised" and all(terminal[k] == op[k] for k in (
                "input_sha256", "operation_id", "session_id", "stage", "round", "source"))
            and end["status"] == terminal["status"] == "STOPPED_MEMORY"
            and terminal["released"] is True and terminal["result"] == {}, "operación vetada")
    require(len(state["queries"]) == turn + (stage == "retrieval") and len(state["rankings"]) == turn,
            "sin resultados de la operación vetada")
    native = terminal["telemetry"]["supervisor_terminal"]
    lease = release["lease"]
    require(digest(native) == release["terminal_sha256"] and native["ground_truth_used"] is False
            and release["cgroup_state"] == "removed" and valid_sha(lease["operation_sha256"])
            and lease["operation_id"] == native["operation_id"] == op["operation_id"]
            and lease["operation_sha256"] == native["operation_sha256"]
            and native["status"] == "STOPPED_MEMORY", "retirada del worker")
    if stage == "text":
        require(lease["component"] == native["component"] == "qwen"
                and lease["session_id"] == native["session_id"] == "dq-iterative-" + sid
                and native["stage"] == f"E{turn}" and native["result"] is None, "Qwen")
    else:
        require(lease["component"] == "crosstext2loc" and lease["session_id"] == sid
                and native["release_verified"] is True and native["ranking_sha256"] is None
                and native["postflight_sha256"] == release["postflight_sha256"], "CT2L")
    return {"session": sid, "failed_round": turn, "failed_stage": stage, "consumed": lease["operation_sha256"],
            "release_digest": release_sha256, "archive_digest": archive_sha256, "dispatch_allowed": False,
            "issued_authorizations": 0, "resume_allowed": False, "reuse_allowed": False, "complete": False}
