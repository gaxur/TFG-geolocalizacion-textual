"""Activación optativa de la lectura exacta, previa al sellado del expediente nuevo."""
from pathlib import Path
from scripts import development_dq_shadow, development_dq_projection


def edit_source(filename, source, replace):
    if filename == "dialogue_sessions_personal.py":
        fragment = '        telemetry = record["terminal"]["telemetry"]\n        terminal = telemetry["supervisor_terminal"]\n        native = terminal["result"]'
        source = replace(source, fragment, '''        if "dq_projection" in record["terminal"]["telemetry"]:
            from scripts.development_dq_projection import verified_projection
            return verified_projection(root,record,payload)
''' + fragment)
    elif filename == "personal_dq_cpu.py":
        fragment = '    terminal = dq.read(prior / "native.json")'
        source = replace(source, fragment, '''    if "dq_projection" in recorded["terminal"]["telemetry"]:
        from scripts.development_dq_projection import recovery_proof
        return recovery_proof(session,round_index,recorded,prior,lease,statuses)
''' + fragment)
    elif filename == "review-question.py":
        fragment = '    native = telemetry["supervisor_terminal"]'
        source = replace(source, fragment, '''    if "dq_projection" in telemetry:
        from scripts.development_dq_projection import verified_projection
        root = ACTIVE / "expanded/operations" / operation["operation_id"]
        ready = root / "question-review.json"
        current = read(root / "question-review.request.json")
        projection, _, images = verified_projection(root,record)
        expected_images = [{k:row[k] for k in ("image_ref","logical_path","sha256")} for row in images]
        if (ready != Path(state["pending"]["ready_file"]) or current["projection"] != projection
                or operation["round"] != state["round"] or operation["session_id"] != session_id
                or current["operation_id"] != operation["operation_id"] or current["ground_truth_used"] is not False
                or current["images"] != expected_images or current["round_sha256"] != blocks.digest(projection)):
            raise ValueError("La revisión proyectada diverge del expediente")
        return state,current,ready
''' + fragment)
    elif filename == "wire-questions.py":
        fragment = '    compile(source,str(path),"exec")'
        grant = '            grant = min(deadline, datetime.now(timezone.utc) + timedelta(seconds=plan["timeout_seconds"] + 300))'
        hook = '            before_grant(folder, mounted_lease, mounted_event)\n'
        source = replace(source,fragment, f'    source = replace(source, {grant!r}, {(hook+grant)!r})\n'+fragment)
        fragment = '    try:\n        if reuse_packet:\n            run_prepared()'
        source = replace(source,fragment,'''    from scripts.development_dq_projection import Projected, before_grant, finish
    local.update(before_grant=before_grant, mounted_lease=store.workers.lease, mounted_event=event)
''' + fragment)
        fragment = '    except StabilityVeto as error:'
        source = replace(source,fragment,'''    except Projected as match:
        require(not event.is_set() and datetime.now(timezone.utc)<datetime.fromisoformat(wave["last_new_stage"]),
                "Proyección fuera de la ventana de desarrollo")
        return finish(match,directory,operation,payload,store,Terminal,write_once)
''' + fragment)
    else:
        raise ValueError("No hay adaptación de caché para ese archivo")
    compile(source,filename,"exec")
    return source.encode()


def install(pc, index):
    seal, bind = pc.seal, pc.bind_question_reviewer
    if not index["entries"] or index["contract"] != development_dq_projection.VERSION:
        raise ValueError("Índice de origen DQ no verificable")

    def adapt(path,value):
        if (path.parent.name in pc.CONTROLLERS and path.name in {
                "dialogue_sessions_personal.py", "personal_dq_cpu.py", "wire-questions.py","review-question.py"}):
            value = edit_source(path.name, value.decode(), pc.substitute_once)
        return seal(path,value)

    def bind_projection(scope,write):
        if scope["campaign_authorized"] is not False or scope["ground_truth_used"] is not False:
            raise ValueError("Proyección fuera del ámbito de desarrollo")
        scope["development_dq_index"] = write("dq-index.json",index)
        for mod in (development_dq_shadow, development_dq_projection):
            path = Path(mod.__file__)
            scope["historical_sources"][mod.__name__] = write(path.name,path.read_bytes())
        return bind(scope,write)

    pc.seal, pc.bind_question_reviewer = adapt, bind_projection
