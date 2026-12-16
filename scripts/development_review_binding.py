"""Instalación optativa de la caché en copias selladas de desarrollo."""
from pathlib import Path
from textwrap import indent

from scripts import development_review_cache as exact


def review_source(source, replace):
    # La salida DQ, su liberación y la identidad de las fotos siempre se verifican.
    dispatch = '''            result, proof = infer(work, session=sid, scope_hash=blocks.digest(scope), worker=worker,
                                  deadline=auth["last_new_stage"], live=live)'''
    candidate = replace(source, dispatch, '''            from scripts.development_review_cache import project_review
            match = project_review(case, sid, scope, work, make_receipt)
            live()
            if match is None:
                result, proof = infer(work, session=sid, scope_hash=blocks.digest(scope), worker=worker,
                                      deadline=auth["last_new_stage"], live=live)
            else:
                result, proof = match''')
    start = candidate.index('                key = receipt["runtime"]["operation_sha256"]')
    end = candidate.index('                flexible_review_verdict(scope,receipt)', start)
    old = candidate[start:end]
    check = '''                if "projection" in receipt["runtime"]:
                    from scripts.development_review_cache import project_review
                    from tempfile import TemporaryDirectory
                    case = self.root.parent.parent
                    helper = runpy.run_path(str(case / "review-question.py"))
                    state, current, expected_ready = helper["released_request"](sid)
                    if (current != scope or ready != expected_ready
                            or scope["operation_id"] != session["workers"][-1]["operation"]["operation_id"]):
                        raise ValueError("Reanudación de otra salida DQ")
                    work = ready.parent / "revision-local"
                    data = project_dialogue(scope, state)
                    if (work / "input/dialogue.json").read_bytes() != native_bytes(data):
                        raise ValueError("Historial distinto durante la reanudación")
                    with TemporaryDirectory(dir=work) as temporary:
                        sheet = Path(temporary) / "panel.jpg"
                        helper["build_sheet"](state,scope,sheet)
                        if fingerprint(sheet) != fingerprint(work / "input/panel.jpg"):
                            raise ValueError("Panel distinto durante la reanudación")
                    match = project_review(case, sid, scope, work, make_receipt)
                    if match is None or receipt != make_receipt(scope, *match, receipt["wall_seconds"]):
                        raise ValueError("Recibo sin proyección exacta")
                else:
'''
    candidate = replace(candidate, old, check + indent(old, '    '))
    compile(candidate, "dialogue_personal_question_review.py", "exec")
    return candidate.encode()


def with_review_index(bind, index, replace):
    """El índice queda incluido en el alcance y en el manifiesto del controlador."""
    def wrapped(scope, write):
        if scope["campaign_authorized"] is not False or scope["ground_truth_used"] is not False:
            raise ValueError("La caché solo admite desarrollo sin GT")
        if not index:
            raise ValueError("Falta el lote de origen")
        from scripts.development_review_recovery import bind_release_checker
        bind_release_checker(scope,write,replace)
        data = {"contract":exact.VERSION, "development_only":True, "ground_truth_used":False,
                "campaign_authorized":False, "entries":index}
        scope["development_review_cache"] = write("review-cache.json", data)
        scope["historical_sources"]["scripts.development_review_cache"] = write(
            "development_review_cache.py", Path(exact.__file__).read_bytes())

        def transform(name, payload):
            if name == "dialogue_personal_question_review.py":
                payload = review_source(payload.decode(), replace)
            return write(name, payload)
        return bind(scope, transform)
    return wrapped
