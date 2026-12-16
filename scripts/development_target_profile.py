"""Empaquetado optativo de la selección previa, con cotejo independiente del turno."""
from pathlib import Path

from src.tfg_phase0.dq_semantic_targets import target_context_source


def controller_source(source, replace):
    """Recalcula el único objetivo a partir del mismo prefijo y panel al publicar."""
    marker = "        observed, issue = ledger.generative_check(main, bounded_open=True, premise_control=True)"
    source = replace(source, marker, marker + '''
        if (recovery.get("version") == "dq-flexible-admission-v11-variable-panel"
                and not recovery.get("contingency")):
            target = dq_iterative_context.selected_target({
                "iterative_context": {"original": question_input["original"], "turns": question_input["history"]},
                "images": [{"image_ref": f"I{item['rank']}", "sha256": item["sha256"]}
                           for item in question_input["panel"]["images"]], "question_recovery": recovery})
            if target:
                from dataclasses import asdict
                reason = dq_iterative_context.target_issue(ledger, target, main)
                if clarifications:
                    reason = "additional_request"
                session["workers"][-1]["semantic_target"] = {**asdict(target), "issue": reason}
                if reason and not issue:
                    issue = "grounded_options_or_neutral"''')
    # El supervisor ya publicó el terminal. Conservarlo en workers y
    # salir del bucle de reintentos antes de abrir otra ranura.
    marker = "                category = dq_recovery_policy.recovery_category(error.code, released=terminal.get(\"released\"))"
    source = replace(source, marker,
        '                if (policy == "dq-flexible-admission-v11-variable-panel"\n'
        '                        and error.code in {"STOPPED_MEMORY", "GB10_UNSAFE", "TIMED_OUT", "FAILED"}):\n'
        '                    raise\n' + marker)
    return replace(source, '                if catalogue is not None:\n                    record["selection_candidates"]',
                   '                if record.get("semantic_target"):\n'
                   '                    record["question_origin"] = "dq_generated_guided"\n'
                   '                if catalogue is not None:\n                    record["selection_candidates"]')


def cumulative_rejections(source, replace):
    # En el perfil conservado se descartaban los vetos de rondas cerradas.
    # El contexto de tres intentos ya valida hasta tres rechazos por ronda.
    return replace(source, "                rejections = []\n",
                         """                rejections = [
                    review["rejected_literal"] for k in range(session["round"])
                    for item in retries.get(str(k), ())
                    if item["category"] == "semantic"
                    and item["attempt"].get("semantic_target", {}).get("issue") != "unsupported_modifier"
                    and (review := item["attempt"].get("question_review", {})).get("status") == "REJECTED"
                    and dq_recovery_policy.valid_rejected_question(review.get("rejected_literal"))]
""")


def bind_target_profile(scope, context, write, replace, binding):
    if scope["campaign_authorized"] is not False or scope["ground_truth_used"] is not False:
        raise ValueError("Objetivos limitados al desarrollo exterior")
    sources = scope["historical_sources"]
    key = "backend.atlas_api.dialogue_sessions"
    path = Path(sources[key]["path"])
    if binding(path) != sources[key]:
        raise ValueError("Controlador ajeno al perfil")
    controller = cumulative_rejections(path.read_text(), replace)
    controller = controller_source(controller, replace)
    compile(controller, path.name, "exec")
    sources[key] = write("target-validation.py", controller.encode())
    scope["development_literal_reserve"] = "observable-templates/v1"
    scope["development_semantic_targets"] = "dq-preselected-target-v2"
    return target_context_source(context)


def parallel_review_assets(directory):
    """Verifica todos los bytes y conserva el orden. Nunca guarda un resultado entre reservas."""
    from concurrent.futures import ThreadPoolExecutor

    manifest = directory / "assets.sha256"
    raw = manifest.read_bytes()
    if sha256(raw).hexdigest() != ASSETS_SHA:
        raise ValueError("Manifiesto de pesos o ejecutables del revisor divergente")
    rows = [line.split("  ", 1) for line in raw.decode().splitlines()]
    names = [name for _, name in rows]
    if not rows or len(set(names)) != len(names):
        raise ValueError("Inventario vacío o duplicado")

    def identity(name):
        path = directory / name
        if not path.resolve(strict=True).is_relative_to(directory.resolve(strict=True)):
            raise ValueError("Activo fuera del inventario")
        item = path.stat()
        return item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns, item.st_ctime_ns

    before = [identity(name) for name in names]
    with ThreadPoolExecutor(max_workers=2) as pool:
        observed = list(pool.map(fingerprint, [directory / name for name in names]))
    if (observed != [expected for expected, _ in rows] or before != [identity(name) for name in names]
            or manifest.read_bytes() != raw):
        raise ValueError("Activo del revisor divergente")
    return dict(zip(names, observed, strict=True))


def review_runtime_source(source, replace):
    from inspect import getsource

    marker = "    files = verified_assets(model)"
    source = replace(source, marker, "    files = parallel_review_assets(model)")
    source = replace(source, "    for attempt in (1, 2):", "    for attempt in (1,):")
    source += "\n" + getsource(parallel_review_assets)
    compile(source, "personal_review_runtime.py", "exec")
    return source


def literal_source(module, contents, replace):
    """Sella la misma versión en el trabajador, el controlador y el comprobador."""
    if module == "src.tfg_phase0.dialogue_text_blocks":
        marker = '    return {**grounding, "variant": CARTOGRAPHIC, "task": "translate_en_cartographic",'
        source = replace(contents.decode(), marker, '''    if (version in OBSERVATION_VERSIONS and "observation_frames" not in grounding
            and "observation_action" not in grounding and not any(placeholders.values())):
        from .qwen_retrieval_continuity import reinforce, evidence_prompt
        text = sources[0]["source"]
        prompt = evidence_prompt(reinforce(prompt, text), text, inputs["original_context"], active)
''' + marker)
    elif module == "src.tfg_phase0.qwen_cartographic_lexicon":
        # El perfil parte del normalizador archivado. Actualizar solo el léxico
        # contrastado y mantener la misma huella en las dos ramas generadas.
        from hashlib import sha256
        original = "8b9fef438f69525e8ce7f52e20705d581c72b4b44bfdea41dcba4792518284b0"
        qualified = "0b3baa27c0759777abf65d89546c643e3a6d35bddde8cd8b99322acb33b83c67"
        path = Path(__file__).resolve().parents[1] / "src/tfg_phase0/qwen_cartographic_lexicon.py"
        if path.resolve(strict=True) != path or sha256(contents).hexdigest() not in {original, qualified}:
            raise ValueError("Léxico de partida sin verificar")
        target = path.read_bytes()
        if sha256(target).hexdigest() != qualified:
            raise ValueError("Léxico de desarrollo sin recalificar")
        source = target.decode()
    elif module == "src.tfg_phase0.qwen_cartographic_normalization":
        marker = "        effective = coverage.decide(initial, comparison, units, prior, active, _verdict)"
        source = replace(contents.decode(), marker, '''        if (units and comparison == source and not any(unit["replaces"] for unit in row["units"])
                and initial.get("category") not in {"contradiction", "redundant_turn"}):
            ambiguous = (initial.get("reason") == "AMBIGUOUS_LEXEME"
                         and initial.get("terms") in (["banco"], ["bancos"]))
            candidate = coverage.corrected_observation(
                request, raw, source, units, prior, active, turn=turn,
                preserve_literal=coverage.literal_restitution if ambiguous else None)
            if candidate:
                amended, evidence = candidate
                proposed, = decode(request, amended)
                revised = [unit["text"] for unit in proposed["units"]]
                if (revised != evidence["units"] or any(unit["replaces"] for unit in proposed["units"])
                        or any(value.casefold() == old.casefold() for value in revised for old in active.values())):
                    raise blocks.BlockError("Restitución de unidades divergente o repetida")
                for unit in proposed["units"]:
                    blocks._check_unit(unit)
                strict = _verdict(comparison, revised, prior, active, source_bound=source_bound,
                                  question=turns[0]["question"] if turn else None)
                checked = coverage.decide(strict, comparison, revised, prior, active, _verdict)
                receipt.update(proposed_output=amended, changes_proposed=evidence["changes"],
                               recovery_policy=evidence["policy"], final_verdict=checked)
                anchored = coverage.independent_ambiguity(initial, strict, evidence, source)
                reasons = {c["reason"] for c in evidence["changes"]}
                if reasons & {"preserve_ambiguity", "partitive_side"}:
                    if (turn or checked["decision"] != "admit"
                            or not checked.get("alignment")
                            or ("preserve_ambiguity" in reasons
                                and not checked["alignment"].get("preserved_ambiguity"))):
                        receipt["final_verdict"] = {"decision": "terminal", "reason": "UNVERIFIED",
                                                    "category": "semantic_error", "previous": checked}
                        return receipt
                    anchored = True
                if any(c["reason"] == "unspecified_view" for c in evidence["changes"]):
                    # La elipsis solo se recupera con equivalencia completa de los dos prefijos.
                    if (not checked.get("alignment") or checked["decision"] != "admit"
                            or len(evidence["changes"]) != 1 or turn):
                        receipt["final_verdict"] = coverage.decide(initial, comparison, units, prior, active, _verdict)
                        if receipt["final_verdict"]["decision"] in {"admit", "continue_with_warning"}:
                            receipt["admitted_units"] = units
                        return receipt
                    anchored = True
                if (checked["decision"] in {"admit", "continue_with_warning"}
                        and checked.get("category") not in {"contradiction", "redundant_turn"}
                        and ("ambiguity" not in (initial.get("category"), checked.get("category")) or anchored)):
                    receipt.update(corrected_output=amended, changes_applied=True, admitted_units=revised)
                return receipt
''' + marker)
        source = replace(source, '        if effective["decision"] == "continue_with_warning":',
                         '        if (effective["decision"] == "continue_with_warning" or\n'
                         '                effective.get("alignment") and effective["decision"] == "admit"):')
    elif module == "src.tfg_phase0.qwen_retrieval_continuity":
        marker = '    category, reason = observed.get("category"), observed.get("reason")'
        source = replace(contents.decode(), marker, '''    collisions = reference_conflicts(prior, active, source, units)
    if collisions:
        return {"decision":"terminal", "reason":"UNVERIFIED", "category":"semantic_error",
                "policy":"qwen-reference-continuity-dev-v1", "literal_review":collisions,
                "previous":observed}
    issues = compare(source, units)
    critical = {"quantity_or_unit", "attribution", "negation", "uncertainty", "visibility_scope",
                "finish_as_structure", "specificity", "direction", "deictic", "adjacency"}
    if any(item["kind"] in critical for item in issues):
        return {"decision":"terminal", "reason":"UNVERIFIED", "category":"semantic_error",
                "policy":VERSION, "literal_review":issues, "previous":observed}
    if (strict.get("decision") == "terminal" and
            ((observed.get("decision") == "continue_with_warning"
              and observed.get("category") == "lack_of_coverage"
              and strict.get("reason") in coverage.WARNABLE)
             or (observed == strict and strict.get("reason") == "AMBIGUOUS_LEXEME"
                 and strict.get("terms")
                 and set(strict["terms"]) <= {"paseo", "banco", "bancos"}))
            and all(item["kind"] == "attribute_review" for item in issues)):
        matched = exterior_alignment(source, units, prior, active)
        if matched and (not strict.get("quoted_source") or matched.get("preserved_ambiguity")):
            return {"decision":"admit", "policy":ALIGNMENT_VERSION,
                    "alignment":matched, "comparator":strict, "literal_review":issues}
    if conflict := exterior_conflict(source, units, prior, active):
        return {"decision":"terminal", "reason":"SEMANTIC_MISMATCH", "category":"semantic_error",
                "policy":ALIGNMENT_VERSION, "literal_review":[conflict], "previous":observed}
    if (strict.get("reason") == "AMBIGUOUS_LEXEME"
            and any(re.search(r'"bancos?"', unit, re.I) for unit in (*active.values(), *units))):
        return {"decision":"terminal", "reason":"UNVERIFIED", "category":"semantic_error",
                "policy":ALIGNMENT_VERSION, "previous":observed}
    observed = annotate(observed, source, units) if issues else observed
''' + marker)
        # El inventario nativo es cerrado. La política forma parte de un
        # módulo ya incluido en los tres inventarios, bajo una huella nueva.
        source += "\n" + (Path(__file__).resolve().parents[1] /
                          "src/tfg_phase0/qwen_literal_preservation.py").read_text()
        # Se incorpora al mismo módulo sellado, sin abrir el inventario de imports.
        from inspect import getsource
        from src.tfg_phase0.qwen_reference_continuity import reference_conflicts
        source += "\n" + getsource(reference_conflicts)
        from src.tfg_phase0 import qwen_evidence_recovery
        shared = getsource(qwen_evidence_recovery)
        source += "\nimport json\n" + shared[shared.index("# Inicio del código compartido"):]
        from src.tfg_phase0 import qwen_bilingual_alignment
        verifier = getsource(qwen_bilingual_alignment)
        source += "\n" + verifier[verifier.index("# Inicio del alineador compartido"):]
    else:
        return contents
    compile(source, module, "exec")
    return source.encode()
