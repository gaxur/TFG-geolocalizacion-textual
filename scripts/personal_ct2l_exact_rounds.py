"""Extiende al primer turno la proyección CT2L CPU del perfil personal."""


from inspect import getsource

from src.tfg_phase0.dialogue_text_blocks import digest, text_digest
from src.tfg_phase0.pgx_supervisor_dispatch import valid_sha


def same_clip_prefix(session, first, last):
    """Exige un prefijo íntegro, sin hechos nuevos entre el origen físico y el destino."""
    if (type(first) is not int or type(last) is not int or not 0 <= first < last <= 3
            or session["reserve_size"] != 50 or session["round"] != last):
        return False
    queries = session["queries"]
    text = session["text_state"]
    if (len(queries) != last+1 or len(text["events"]) != last+1 or text["query_id"] != session["id"]
            or len(session["rankings"]) not in (last, last+1)):
        return False
    base = queries[first]
    tokens = base["accumulated"]
    count = tokens["content_tokens"]
    if (not valid_sha(base["effective_token_ids_sha256"]) or not base["active_unit_ids"]
            or type(count) is not int or not 0 < count <= 298
            or tokens["positions"] != count+2 or tokens["special_tokens"] != 2):
        return False
    for i in range(first,last+1):
        query = queries[i]
        if (query["query_id"] != session["id"] or query["round"] != i or query["variant"] != "en_cartographic"
                or query["status"] != "READY_FOR_CT2L" or query["context_positions"] != 300
                or query["text_sha256"] != text_digest(query["text"])
                or query["state_sha256"] != digest({**text,"events":text["events"][:i+1]})
                or any(base[k] != query[k] for k in ("contract", "active_unit_ids", "text",
                                                     "accumulated", "effective_token_ids_sha256"))):
            return False
        if i < len(session["rankings"]):
            observed = session["rankings"][i]
            source = session["rankings"][first]
            if (observed["round"] != i or observed["query"] != query or
                    any(observed[k] != source[k] for k in ("ranking","reserve","catalog_identity"))):
                return False
        if i != first:
            admission = session["text_admissions"][str(i)]
            event = text["events"][i]
            if (admission["turn"] != i or admission["admitted_units"] != []
                    or admission["final_verdict"].get("decision") != "keep_previous"
                    or event["review"]["verdict"] != admission["final_verdict"]
                    or event["proposal"]["output"] != [{"turn":i,"units":[]}]
                    or event["proposal"]["origin"]["native_output_sha256"] != text_digest(admission["raw_output"])):
                return False
    return True


def render(source, substitute_once):
    # La generación carga las mismas funciones de cotejo de activos, ranking y
    # StageLease del perfil conservado. El cambio amplía la ronda de destino.
    changes = (
        ('"ct2l-e2").exists()', 'f"ct2l-e{operation[\'round\']}").exists()'),
        ('has_native_e2_records', 'has_native_ct2l_records'),
        ('(operation["round"] == 2 and allow_e2 and e2_parent_verifier)',
         '(operation["round"] in (1, 2) and allow_e2 and e2_parent_verifier)'),
        ('if operation["round"] == 2 and has_native_ct2l_records(',
         'if has_native_ct2l_records('),
        ('                if operation["round"] == 2 and record["operation"]["round"] != 1:\n'
         '                    continue\n', ''),
        ('        if session["id"] != session_id or session["round"] != 2:',
         '        round_index = session["round"]\n'
         '        if session["id"] != session_id or round_index not in (1, 2):'),
        ('and row["operation"]["round"] == 2 and row["status"] == "SUCCEEDED")',
         'and row["operation"]["round"] == round_index and row["status"] == "SUCCEEDED")'),
        ('        if origin["operation"]["round"] != 1:\n'
         '            raise ValueError("Q3 requiere un origen E1 físico")\n',
         '        if origin["operation"]["round"] >= round_index:\n'
         '            raise ValueError("La pregunta requiere un origen CT2L físico anterior")\n'),
        ('session["rankings"][2]["ranking"]', 'session["rankings"][round_index]["ranking"]'),
    )
    for before, after in changes:
        if before == 'has_native_e2_records':
            if source.count(before) != 3:
                raise ValueError("La guardia de despachos CT2L difiere del perfil conservado.")
            source = source.replace(before, after)
        else:
            source = substitute_once(source, before, after)
    for before, after in (
        ("Candidata privada de proyección E2/E3", "Proyección de desarrollo E1–E3"),
        ("Conserva E3 y habilita E2 si el consumidor local verifica su prueba de origen.",
         "Proyecta rondas con una admisión vacía y un origen físico verificable."),
        ("Liga Q3 al recibo proyectado E2 y relee su único origen físico E1.",
         "Liga la pregunta al recibo proyectado y relee su origen físico."),
        ("La proyección E2 tiene registros de despacho", "La proyección tiene registros de despacho"),
        ("Q3 protegido requiere un origen físico de la ronda actual", "La pregunta protegida requiere un origen físico"),
        ("Terminal E2 presenta origen físico y proyección", "Terminal presenta origen físico y proyección"),
        ("Linaje de la proyección E2 divergente del ranking Q3", "El linaje de la proyección difiere del ranking de la pregunta"),
    ):
        source = source.replace(before, after)
    # Una observación nueva sigue el mismo despacho físico y acredita su
    # continuidad para poder reutilizar ese resultado en la ronda posterior.
    anchor = '            for record in reversed(state["workers"]):'
    source = substitute_once(source, anchor, """            admitted = state.get("text_admissions", {}).get(str(operation["round"]), {})
            unchanged_text = (admitted.get("admitted_units") == []
                              and admitted.get("final_verdict", {}).get("decision") == "keep_previous")
            for record in reversed(state["workers"] if unchanged_text else ()):
                prior = record["operation"]
                if prior["stage"] != "retrieval" or not same_clip_prefix(state, prior["round"], operation["round"]):
                    continue""")
    marker = "        reproduced = from_physical(operation, payload, expected, origin,"
    source = substitute_once(source, marker,
        '        if not same_clip_prefix(session, origin["operation"]["round"], round_index):\n'
        '            raise ValueError("El prefijo CLIP proyectado ha cambiado")\n' + marker)
    return source + "\n" + getsource(same_clip_prefix)
