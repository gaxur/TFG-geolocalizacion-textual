"""Empaqueta el cotejo estructurado junto al revisor autónomo de CPU."""
from inspect import getsource

from src.tfg_phase0 import dq_observation_ledger, witness_spatial


def standalone_ledger():
    """Incluye los tipos compartidos en los dos contenedores con fuentes aisladas."""
    source = getsource(dq_observation_ledger)
    for symbol in (dq_observation_ledger.normalize, dq_observation_ledger.SpatialObservation):
        source = source.replace("from .witness_spatial import " + symbol.__name__, getsource(symbol).rstrip())
    shared = getsource(witness_spatial)
    for line in source.splitlines():
        if line.startswith("from .witness_spatial import "):
            first = line.split(" import ")[1].split(",")[0]
            region = {"_NOUNS": "lexicon", "_NEGATED": "negation", "_UNOBSERVABLE": "spatial",
                      "_observation_state": "parse"}[first]
            body = shared.split("# region " + region + "\n", 1)[1].split("\n# endregion " + region, 1)[0]
            source = source.replace(line, body)
    return source


def retry_cited_novelty(classify, instruction, context, sources):
    """Repite el cotejo cuando el primer veto no aporta una cita literal."""
    result = classify(
        instruction + "\nCopia una cita exacta y continua del relato o de un turno anterior para justificar "
        "una repetición. Si falta esa cita, devuelve repetido=false y una cita vacía.",
        context,
        {"repetido": {"type": "boolean"}, "cita_anterior": {"type": "string", "maxLength": 240}},
        timeout=35,
    )
    if type(result.get("repetido")) is not bool or not isinstance(result.get("cita_anterior"), str):
        raise ValueError("El segundo dictamen de novedad está incompleto")
    citation = result["cita_anterior"].strip()
    if not result["repetido"]:
        return result, "", False
    if not citation or not any(citation in source for source in sources):
        raise ValueError("El segundo veto de novedad no cita el testimonio recibido")
    return result, citation, True


def reviewer_source(source, *, spatial=False, bounded_open=False, premise_control=False, exterior_evidence=False,
                    strict_review=False):
    """Conserva el dictamen original y resuelve solo las premisas ya acreditadas."""
    before = '            if code == "B":\n                novelty_input'
    after = f'''            if grounding := literal_review_correction(request, code, spatial={spatial!r}, premise_control={premise_control!r}, exterior_evidence={exterior_evidence!r}):
                premise_correction = {{"original_code":code,"original_basis":basis,"evidence":grounding}}
                code, basis = "B", "El testimonio y la forma de la pregunta sustentan su alcance observable."
            if code == "B":
                novelty_input'''
    suffix = '              "observaciones_visuales":visual, "comprobacion_novedad":novelty}'
    changed_suffix = '              "observaciones_visuales":visual, "comprobacion_novedad":novelty,\n              "correccion_premisa":premise_correction}'
    marker = 'if __name__ == "__main__":'
    for text in (before, suffix, marker):
        if source.count(text) != 1:
            raise ValueError("La fuente del revisor personal ha cambiado")
    candidate = source.replace(before, after).replace(suffix, changed_suffix)
    candidate = candidate.replace("            novelty = None", "            novelty = None\n            premise_correction = None")
    if premise_control:
        candidate = candidate.replace('            text = classify(VALIDITY, quoted, validity_fields)', '''            ledger = ObservationLedger(request["description"], request["turns"])
            veto, _ = ledger.premise_check(request["question"])
            instruction = VALIDITY + "\\n" + EXTERIOR_SCOPE + (
                "\\nIdentify the exact subject requested and each separate landmark. Do not equate entities "
                "of the same kind or infer a new entity from a change in a known object's appearance. "
                "A known landmark does not establish that new subjects are visible there. A singular subject "
                "elsewhere does not establish a plural group here. The questioner addresses the witness, "
                "who is the only person present at the site. "
                "Accept a clear open question about a bounded, observable feature or asking whether another object exists.")
            # Una cita de existencia resuelve solo esa premisa. El clasificador
            # aún ha de verificar la ubicación y el alcance del atributo.
            kind = _KIND_SCOPE.fullmatch(normalize(request["question"]).strip("¿?"))
            if not veto and kind and kind["head"] in _NOUN_INDEX:
                subject = ledger.entities.get(_NOUN_INDEX[kind["head"]][0])
                if subject and subject.confirmed and subject.spans:
                    instruction += ("\\nThe witness explicitly mentions the subject in this quotation. "
                                    "Check any added position separately. Existence alone does not give its type. "
                                    + repr(subject.spans[0][1]))
            text = classify(instruction, quoted, validity_fields) if not veto else {
                "dictamen": veto, "explicacion": "El cotejo independiente detectó una premisa inválida "
                "o un detalle que requiere acceso al interior."}''')
        candidate = candidate.replace('                    if supported and not presence_citation_for_type(request["question"], citation):',
            '''                    scope = premise_correction and premise_correction['evidence']
                    anchor_only = (scope and 'landmark' in scope and any(
                        normalize(citation.strip('.')) in normalize(item['literal']) for item in scope['evidence']))
                    if anchor_only and scope.get('surface'):
                        anchor_only = not re.search(r'\\b(suelo|pavimento|firme)\\b', normalize(citation))
                    if supported and not anchor_only and not presence_citation_for_type(request["question"], citation):''')
    if spatial:
        ledger_source = '' if premise_control else '            ledger = ObservationLedger(request["description"], request["turns"])\n'
        veto_branch = '''            if veto:
                pass
            elif observation_issue == "nonredundant":''' if premise_control else '''            if observation_issue == "nonredundant":'''
        candidate = candidate.replace('            if refers_to_private_view(request["question"]):', f'''{ledger_source}            _, observation_issue = ledger.generative_check(request["question"], bounded_open={bounded_open!r})
{veto_branch}
                relations = ledger.spatial_evidence(request["question"])
                code, basis = "R", ("El testigo ya indicó «" + relations[0]["literal"] + "».") if relations else (
                    "El testimonio ya trata el referente y la propiedad solicitados.")
            elif observation_issue == "grounded_options_or_neutral":
                code, basis = "G", "La atribución contradice las observaciones literales del testigo."
            elif refers_to_private_view(request["question"]):''')
    if strict_review:
        marker_novelty = '                    supported = citation and any(citation in source for source in sources)\n'
        if candidate.count(marker_novelty) != 1:
            raise ValueError("La comprobación de novedad del revisor personal ha cambiado")
        candidate = candidate.replace(marker_novelty, marker_novelty +
            '                    if not supported:\n'
            '                        initial_novelty = novelty\n'
            '                        novelty, citation, supported = retry_cited_novelty(\n'
            '                            classify, NOVELTY, novelty_input, sources)\n'
            '                        novelty = {**novelty, "veto_sin_cita_inicial": initial_novelty}\n')
        candidate = candidate.replace('                    visual = {"vistas": refs, "estado": "contraste_no_acreditado", "error": type(error).__name__}',
                                      '                    raise RuntimeError("Falló la revisión de las vistas") from error')
    retry_source = getsource(retry_cited_novelty) + "\n" if strict_review else ""
    return candidate.replace(marker, standalone_ledger() + "\n\n" + retry_source + marker)
