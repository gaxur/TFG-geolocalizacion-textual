"""Sella los controladores de DialogueVPR sobre el último perfil personal validado."""
from inspect import getsource
from pathlib import Path
import os
import subprocess

from personal_8080_case import (
    CONTROLLERS, DIALOGUE_ADDITIONAL_COHORT_TEMPLATE, DIALOGUE_ANSWERED_HISTORY_COHORT_TEMPLATE,
    DIALOGUE_ANSWERED_HISTORY_TEMPLATE, DIALOGUE_ANSWERED_HISTORY_TEMPLATES, DIALOGUE_BUFFER_REUSE_TEMPLATE,
    DIALOGUE_CPU_PRIOR_ROUND_TEMPLATE,
    DIALOGUE_CONCRETE_QUESTION_FINAL_TEMPLATE, DIALOGUE_CONCRETE_QUESTION_TEMPLATE, DIALOGUE_CONCRETE_QUESTION_TEMPLATES,
    DIALOGUE_GB10_TEMPLATE, DIALOGUE_NORMALIZED_RETRY_TEMPLATE, DIALOGUE_PREFAULT_TEMPLATE,
    DIALOGUE_REJECTION_TEMPLATE, DIALOGUE_SEMANTIC_RETRY_TEMPLATE, DIALOGUE_SIMPLE_RECOVERY_CLOSE_TEMPLATE,
    DIALOGUE_SIMPLE_RECOVERY_TEMPLATE, DIALOGUE_SELECTION_TEMPLATE, DIALOGUE_GB10_PROPERTY_TEMPLATE, DIALOGUE_GB10_LEDGER_TEMPLATE,
    DIALOGUE_DEVELOPMENT_LEDGER_TEMPLATES, DIALOGUE_GB10_LEDGER_REVIEW_TEMPLATE,
    DIALOGUE_GB10_OPEN_LEDGER_PROPOSED_TEMPLATE, DIALOGUE_GB10_OPEN_LEDGER_SEMANTIC_TEMPLATE,
    DIALOGUE_GB10_OUTDOOR_TEMPLATE, DIALOGUE_GB10_GROUPED_OUTDOOR_TEMPLATE, DIALOGUE_GB10_REVIEWED_OUTDOOR_TEMPLATE,
    DIALOGUE_GB10_SPATIAL_OUTDOOR_TEMPLATE, DIALOGUE_OPEN_LEDGER_TEMPLATES,
    DIALOGUE_OUTDOOR_COMPARISON, DIALOGUE_OUTDOOR_COMPARISON_A, DIALOGUE_OUTDOOR_COMPARISON_B,
    DIALOGUE_OUTDOOR_WITNESS_FRAME, DIALOGUE_OUTDOOR_INTENT, DIALOGUE_OUTDOOR_RETAINED,
    DIALOGUE_TEMPLATE, LITERAL_REFINEMENT_TEMPLATE,
    ROOT, binding, read, seal, substitute_once,
)
from src.tfg_phase0.dq_personal_observation import (
    POLICY, QUESTION_PREFIX, neutral_last_attempt, neutral_retry_lexicon, personal_observer_prompt, rejected_question_key,
    rejected_scene_qualifiers, rejected_type_openers,
)
from src.tfg_phase0 import dq_observation_ledger, dq_presence_selection, dq_property_choices
from src.tfg_phase0.dq_recovery_policy import CLAUSE_OBSERVATION_VERSION
from src.tfg_phase0.dialogue_text_blocks import digest
from src.tfg_phase0.private_photo_exclusion import PhotoExclusion
from backend.atlas_api.dialogue_panel import PERSONAL_VISUAL_TOKEN_BUDGET


def adapt_context(text, *, contingency=False, fallback_between_rounds=False):
    if contingency:
        text = substitute_once(text, '{"admitted_spans", "previous_rejections"}',
                               '{"admitted_spans", "previous_rejections", "contingency"}')
        text = substitute_once(text, 'or recovery["retry"] not in (None, "computational", "semantic")):',
            'or recovery["retry"] not in (None, "computational", "semantic")\n'
            '                or "contingency" in recovery and recovery["contingency"] is not True):')
        # Una ronda concluida por respaldo puede tener tres rechazos nativos.
        prior_round_limit = 3 if fallback_between_rounds else 2
        text = substitute_once(text, "len(rejections) > len(turns)",
            f'len(rejections) > {prior_round_limit} * len(turns) + (2 if recovery.get("contingency") else 0)')
    start = text.index("    focus = clause_observation(original, turns, recovery)", text.index("def clause_observer_prompt"))
    end = text.index("\ndef grounded_question_findings", start)
    text = text[:start] + """    focus = clause_observation(original, turns, recovery)
    context = render_observations(request) if turns else "Descripción inicial del testigo:\\n" + original
    return personal_observer_prompt(native, request, hints, context_text=context, focus=focus)


""" + getsource(neutral_last_attempt) + "\n\n" + getsource(personal_observer_prompt) + "\n" + text[end:]
    return substitute_once(text,
        '    grounded, _ = witness_fragments(original, turns)\n    observed = _words(" ".join(grounded)).split()',
        '    from src.tfg_phase0.dq_personal_observation import observer_side_conflict\n\n'
        '    grounded, _ = witness_fragments(original, turns)\n'
        '    if directed and observer_side_conflict(question, grounded):\n'
        '        return "grounded_options_or_neutral", []\n'
        '    observed = _words(" ".join(grounded)).split()')


def adapt_wire(text):
    text = substitute_once(
        text, '                if not release_path.exists() and result["status"]!="SUCCEEDED":\n',
        '                for _ in range(12):\n'
        '                    if release_path.exists() or result["status"] == "SUCCEEDED":\n'
        '                        break\n',
    )
    text = substitute_once(
        text, '                    result=supervisor.reconcile(expected,output=port.output)\n',
        '                    from time import sleep\n'
        '                    sleep(1)\n'
        '                    result = supervisor.reconcile(expected, output=port.output)\n',
    )
    text = substitute_once(
        text, '    recovered = recover_question_main(port.output, native, request, request_sha, post)\n',
        '    from src.tfg_phase0.dq_personal_observation import recover_question_envelope\n\n'
        '    recovered = (recover_question_main(port.output, native, request, request_sha, post)\n'
        '                 or recover_question_envelope(port.output, native, request, request_sha, post))\n',
    )
    text = substitute_once(
        text, '            from backend.atlas_api.dialogue_supervised import rejected_question_status\n'
        '            status = rejected_question_status(packet/"execution", pending["expected"]["input"]["request_sha256"]) or status\n',
        '            from backend.atlas_api.dialogue_supervised import rejected_question_issue\n'
        '            issue = rejected_question_issue(packet/"execution", pending["expected"]["input"]["request_sha256"])\n'
        '            if issue:\n'
        '                telemetry["question_issue"] = issue\n'
        '                status = "INVALID_QUESTION"\n',
    )
    anchor = '    stale = '
    text = substitute_once(
        text, anchor,
        """    source = replace(source,
        '            plan = dq.expected_plan(expected, files=files, image_id=None)',
        '            files["mvp_launcher"] = binding(mounted_launcher)["sha256"]\\n'
        '            plan = dq.expected_plan(expected, files=files, image_id=None)')
""" + anchor,
    )
    text = substitute_once(
        text, '                 api_recovery=retry==2,',
        '                 mounted_processor=bound(wave["historical_sources"]["scripts.check_dq_pilot53_processor"]), '
        'mounted_launcher=bound(wave["dq_launcher"]), api_recovery=retry==2,',
    )
    text = substitute_once(
        text, '                if label == "question_recovery_policy":',
        """                if label == "grouped_contract":
                    continue
                if label == "question_recovery_policy":""",
    )
    text = substitute_once(
        text,
        '            overlay_paths["src.tfg_phase0.dq_recovery_policy"] = str(overlay["question_recovery_policy"])',
        """            overlay_paths = {"research.dq_pilot_e1_multivisual": str(overlay["grouped_contract"]), **overlay_paths}
            overlay_paths["scripts.check_dq_pilot53_processor"] = str(mounted_processor)
            overlay_paths["src.tfg_phase0.dq_recovery_policy"] = str(overlay["question_recovery_policy"])""",
    )
    text = substitute_once(
        text,
        '                             for label, file in overlay.items() if label not in {"question_recovery_policy", "exact_question_repetition"}}',
        '                             for label, file in overlay.items() if label in v6.OVERLAYS}',
    )
    text = substitute_once(text, '    stale = ', r"""    source = replace(source,
        '            mounts["packets"] = str(path / "packets")',
        '            grouped_target = native_root / "research/dq_pilot_e1_multivisual.py"\n'
        '            bindings = mounts["profiles"]["dq-question"]["bindings"]\n'
        '            grouped, = (item for item in bindings if item["target"] == str(grouped_target))\n'
        '            grouped["source"] = str(overlay["grouped_contract"])\n'
        '            mounts["packets"] = str(path / "packets")')
    stale = """)
    text = substitute_once(
        text, '    overlay_files = {**files,"question_recovery_policy":Path(dq_recovery_policy.__file__)}',
        """    grouped = bound(wave["historical_sources"]["research.dq_pilot_e1_multivisual"])
    overlay_files = {**files, "question_recovery_policy": Path(dq_recovery_policy.__file__),
                     "grouped_contract": grouped}""",
    )
    return text


def adapt_cpu(text):
    """Conecta el segundo intento CPU al mismo ciclo de autorización y liberación."""
    anchor = '    stale = '
    text = substitute_once(text, anchor, r"""    source = replace(source,
        '            plan = dq.expected_plan(expected, files=files, image_id=None)',
        '            if cpu_parent is not None:\n'
        '                files.pop("cuda_context_close", None)\n'
        '                files.pop("dq_supervised_close", None)\n'
        '                proof = path / "cpu-recovery.json"\n'
        '                write_once(proof, cpu_parent)\n'
        '                cpu_sources.update(cpu.cpu_assets(scope, cpu_worker, mounts), cpu_parent=proof)\n'
        '                files.update({key: binding(file)["sha256"] for key, file in cpu_sources.items()})\n'
        '            plan = cpu.build_plan(expected, files=files, image_id=None)')
    source = replace(source,
        '            grant = min(deadline, datetime.now(timezone.utc) + timedelta(minutes=10))',
        '            grant = min(deadline, datetime.now(timezone.utc) + timedelta(seconds=plan["timeout_seconds"] + 300))')
    source = replace(source, '            materializer.materialize(session=sid, profile="dq-question", expected=expected, plan=plan,',
        '            materialize = materializer.materialize if cpu_parent is None else partial(cpu.materialize_cpu, materializer)\n'
        '            materialize(session=sid, profile="dq-question", expected=expected, plan=plan,')
    source = replace(source, '            class Port(dq.Port):',
        '            base_port = dq.Port if cpu_parent is None else cpu.Port\n'
        '            class Port(base_port):')
    source = replace(source, '            port = Port(root=folder, expected=expected, plan=plan, lease=lease, cancelled=Event(),',
        '            options = {} if cpu_parent is None else {"cpu_sources":cpu_sources, "prepare_authorization":dq_preparer(scope)[0]}\n'
        '            port = Port(root=folder, expected=expected, plan=plan, lease=lease, cancelled=Event(), **options,')
    source = replace(source, '            supervisor = dq.Supervisor(state=path / "native-state", inbox=folder / "inbox", lease=lease, worker=port)',
        '            supervisor = cpu.Supervisor(state=path/"native-state", inbox=folder/"inbox", lease=lease, worker=port)')
""" + anchor)
    text = substitute_once(text, '    registered = getattr(store, "development_cases", {}).get(session["id"])',
        """    from functools import partial
    from scripts import personal_dq_cpu as cpu

    cpu_parent = cpu.recovery_parent(session, round_index, directory, store.workers.lease)
    cpu_worker = bound(wave["personal_dq_cpu_worker"])
    cpu_sources = {}
    registered = getattr(store, "development_cases", {}).get(session["id"])""")
    text = substitute_once(text,
        'mounted_policy=dq_recovery_policy.CLAUSE_OBSERVATION_VERSION, dispatch=dispatch)',
        'mounted_policy=dq_recovery_policy.CLAUSE_OBSERVATION_VERSION, dispatch=dispatch,\n'
        '                 cpu=cpu, cpu_parent=cpu_parent, cpu_worker=cpu_worker, cpu_sources=cpu_sources, partial=partial)')
    text = substitute_once(text, '        port.cancelled = event',
        '        if device.startswith("GB10") and cpu_parent is not None:\n'
        '            device = "CPU BF16, ram limitada, CUDA aislada"\n'
        '        port.cancelled = event')
    text = substitute_once(text, '        class Port(dq.Port):\n',
        """        prepare, _ = dq_preparer(scope)
        base_port = dq.Port
        options = {}
        if cpu_parent is not None:
            base_port = cpu.Port
            mounts = read(directory / "mounts.json")
            sources = cpu.cpu_assets(scope, cpu_worker, mounts)
            sources["cpu_parent"] = directory / "cpu-recovery.json"
            if read(sources["cpu_parent"]) != cpu_parent:
                raise ValueError("El veto que habilita CPU ha cambiado")
            options = {"cpu_sources": sources, "prepare_authorization": prepare}
        class Port(base_port):
""")
    text = substitute_once(text, '                  fingerprint=binding(packet/"mount.json")["sha256"])',
                           '                  fingerprint=binding(packet/"mount.json")["sha256"], **options)')
    text = substitute_once(text,
        '        supervisor=dq.Supervisor(state=directory/"native-state",inbox=packet/"inbox",lease=lease,worker=port)',
        '        supervisor=cpu.Supervisor(state=directory/"native-state",inbox=packet/"inbox",lease=lease,worker=port)')
    return text


def adapt_contingency(text, *, retry_on_global_psi=False, retry_on_isolated_pressure=False,
                      retain_gb10_after_semantic=False):
    text = substitute_once(text,
        "with handoff_preflight(store.workers.stability_monitor,supervisor,plan,approval,event,port.output.parent):",
        'with handoff_preflight(store.workers.stability_monitor,supervisor,plan,approval,event,port.output.parent,\n'
        '                                       window_attempts=None, wait_until=datetime.fromisoformat(wave["last_new_stage"])):')
    text = substitute_once(text, '    cpu_parent = cpu.recovery_parent(session, round_index, directory, store.workers.lease)',
        """    try:
        cpu_parent, contingency_parent = cpu.recovery_parent(
            session, round_index, directory, store.workers.lease, store.workers.root)
    except (OSError, ValueError, TypeError, KeyError) as error:
        return Terminal(**operation, status="PREFLIGHT_FAILED", released=True, reason=str(error))""")
    if retry_on_global_psi:
        text = substitute_once(text, "session, round_index, directory, store.workers.lease, store.workers.root)",
            "session, round_index, directory, store.workers.lease, store.workers.root,\n"
            "            retry_gb10_on_global_psi=True, "
            f"retry_gb10_on_isolated_pressure={retry_on_isolated_pressure!r},\n"
            f"            retain_gb10_after_semantic={retain_gb10_after_semantic!r})")
    text = substitute_once(text, 'cpu=cpu, cpu_parent=cpu_parent,',
                           'cpu=cpu, cpu_parent=cpu_parent, contingency_parent=contingency_parent,')
    text = substitute_once(text, 'physical["maximum_attempts_per_round"] == 2',
                           'physical["maximum_attempts_per_round"] == wave["bounds"]["question_per_round"] == 3')
    text = substitute_once(text, '"maximum_new_generations_per_question": 2',
                           '"maximum_new_generations_per_question": physical["maximum_attempts_per_round"]')
    text = substitute_once(text, 'retry not in (1,2)', 'not 1 <= retry <= physical["maximum_attempts_per_round"]')
    text = substitute_once(text, 'api_recovery=retry==2,', 'api_recovery=retry>=2,')
    text = substitute_once(text, r"""        '            if cpu_parent is not None:\n'""",
        r"""        '            if contingency_parent is not None:\n'
        '                contingency_proof = path / "contingency-recovery.json"\n'
        '                write_once(contingency_proof, contingency_parent)\n'
        '                cpu_sources["contingency_parent"] = contingency_proof\n'
        '                files["contingency_parent"] = binding(contingency_proof)["sha256"]\n'
        '            if cpu_parent is not None:\n'""")
    anchor = '        selected = {**overlay_files, "sequential_backend": bound(wave["dq_thp_candidate"]["candidate"])}'
    text = substitute_once(text, anchor, anchor + """
        if contingency_parent is not None:
            proof = directory / "contingency-recovery.json"
            if read(proof) != contingency_parent:
                raise ValueError("Los intentos que habilitan la contingencia han cambiado")
            selected["contingency_parent"] = proof""")
    text = substitute_once(text,
        r"""        '            class Port(base_port):')""",
        r"""        '            class Port(base_port):')
    source = replace(source, '                    return {**super().extra_assets(), **overlay}',
        '                    return {**super().extra_assets(), **overlay, **cpu_sources}')""")
    return text


def adapt_prior_round_cpu(text):
    text = substitute_once(text,
        'session, round_index, directory, store.workers.lease, store.workers.root)',
        'session, round_index, directory, store.workers.lease, store.workers.root,\n'
        '            cpu_from_prior_round=wave["personal_dq_cpu_prior_round"] is True)')
    assets = r"""        '                files.update({key: binding(file)["sha256"] for key, file in cpu_sources.items()})\n'"""
    text = substitute_once(text, assets,
        r"""        '                if "prior_round" in cpu_parent:\n'
        '                    cpu_sources["cpu_prior_round"] = proof\n'
""" + assets)
    return substitute_once(text,
        '            options = {"cpu_sources": sources, "prepare_authorization": prepare}',
        '            if "prior_round" in cpu_parent:\n'
        '                sources["cpu_prior_round"] = sources["cpu_parent"]\n'
        '            options = {"cpu_sources": sources, "prepare_authorization": prepare}')


def adapt_prior_round_cpu_worker(text):
    return substitute_once(text,
        '    admitted = ((recovery.get("retry") == "computational"',
        '''    prior_round_cpu = "cpu_prior_round" in plan["files"]
    if prior_round_cpu:
        proof_bytes = (folder.parents[1] / "cpu-recovery.json").read_bytes()
        proof = json.loads(proof_bytes)
        host.require(sha256(proof_bytes).hexdigest() == plan["files"]["cpu_prior_round"] == plan["files"]["cpu_parent"]
                     and proof["session"] == expected["input"]["pgx_session_id"]
                     and proof["attempt"] == 1 and proof["device"] == VARIANT
                     and proof["round"] == request["round_index"] + 1 and 1 <= proof["prior_round"] < proof["round"]
                     and proof["admission"] in {"A", "B"} and proof["cpu_success"]["status"] == "SUCCEEDED"
                     and proof["cpu_success"]["device"] == VARIANT
                     and proof["gb10_veto"]["status"] == "STOPPED_MEMORY"
                     and proof["gb10_veto"]["device"] == "gb10_ats_sequential"
                     and recovery.get("retry") is None and request["round_index"] in (1, 2),
                     "La ronda CPU carece de un antecedente autorizado")
    admitted = ((prior_round_cpu or recovery.get("retry") == "computational"''')


def adapt_attempt_budget(text):
    text = substitute_once(text, '    if len(attempts) != dq_recovery_policy.MAX_GENERATIONS:',
        '    if len(attempts) != session.get("question_maximum_attempts", dq_recovery_policy.MAX_GENERATIONS):')
    text = substitute_once(text, '        while len(previous) < dq_recovery_policy.MAX_GENERATIONS:',
        '        maximum = session.get("question_maximum_attempts", dq_recovery_policy.MAX_GENERATIONS)\n'
        '        while len(previous) < maximum:')
    text = substitute_once(text,
        '            if policy == dq_recovery_policy.CLAUSE_OBSERVATION_VERSION:\n                rejections =',
        '            if maximum == 3 and len(previous) == 2:\n'
        '                recovery["contingency"] = True\n'
        '            if policy == dq_recovery_policy.CLAUSE_OBSERVATION_VERSION:\n                rejections =')
    text = substitute_once(text, '                if rejections:\n                    recovery["previous_rejections"] = rejections',
        """                if recovery.get("contingency"):
                    rejections.extend(
                        review["rejected_literal"] for item in previous
                        if (review := item["attempt"].get("question_review", {})).get("status") == "REJECTED"
                        and dq_recovery_policy.valid_rejected_question(review.get("rejected_literal")))
                if rejections:
                    recovery["previous_rejections"] = list(dict.fromkeys(rejections))""")
    return text


def adapt_acquisition(text):
    text = substitute_once(
        text, 'from .camera_candidate_spatial import',
        'from .dq_personal_panels import complete_truncated_panel\nfrom .camera_candidate_spatial import',
    )
    if "views_per_candidate=1):" in text:
        text = substitute_once(text, "views_per_candidate=1):",
                               "views_per_candidate=1, recover_truncated=False):")
    else:
        text = substitute_once(
            text, 'allow_network=True, cancelled=None, refinement=False):',
            'allow_network=True, cancelled=None, refinement=False, recover_truncated=False):',
        )
    anchor = '        details = []'
    continuation = """        focused_pages = []
        if recover_truncated and can_query and sum(bool(options[c["candidate_id"]]) for c in candidates) < 9:
            def focused(bbox):
                nonlocal can_query
                try:
                    pace()
                    rows, more = self.client.local_page(bbox)
                except MapillaryCoverageError as error:
                    if any(mark in str(error) for mark in ("HTTP 429", "HTTP 401", "HTTP 403")):
                        can_query = False
                    return {"status": "error", "bbox": bbox, "error": str(error)}, can_query
                for row in rows:
                    if allowed(row):
                        inventory.setdefault(row["image_id"], row)
                    else:
                        excluded.add(row["image_id"])
                return {"status": "partial" if more else "complete", "bbox": bbox, "rows": len(rows)}, True

            focused_pages = complete_truncated_panel(
                network_candidates, self.cells, options, pages, maximum=MAX_METADATA,
                bounds=lambda cell: shape(cell).bounds, probe=focused)
            if focused_pages:
                geometry_rejections = defaultdict(int)
                options = photo_options(candidates, inventory, rejected=geometry_rejections)
        focused_errors = {page["candidate_id"] for page in focused_pages if page["status"] == "error"}
"""
    text = substitute_once(text, anchor, continuation + anchor)
    text = substitute_once(text, 'if state == "error"\n                    else "geometry_rejected"',
                           'if state == "error" or key in focused_errors\n                    else "geometry_rejected"')
    return substitute_once(text, '"local_pages": pages, "image_metadata_requests": views,',
                           '"local_pages": pages, "focused_pages": focused_pages, "image_metadata_requests": views,')


def bind_panel_sources(sources, write, *, review_exterior=False):
    for module, transform in (
        ("src.tfg_phase0.dq_personal_panels", lambda text: text),
        ("src.tfg_phase0.interactive_mapillary", adapt_acquisition),
        ("backend.atlas_api.dialogue_expansion_native", lambda text: substitute_once(
            text, 'reference=reference, cancelled=cancelled)',
            'reference=reference, cancelled=cancelled, recover_truncated=True)')),
    ):
        source = ROOT.joinpath(*module.split(".")).with_suffix(".py")
        data = transform(source.read_text())
        if review_exterior and module == "backend.atlas_api.dialogue_expansion_native":
            data = substitute_once(data, '                    return original_selector(payload, selected_views=selected)',
                '''                    from .dialogue_panel import review_outdoor_panel
                    panel = original_selector(payload, selected_views=selected)
                    return review_outdoor_panel(panel, directory / "exterior" / f"E{payload['round']}", cancelled, atomic)''')
        compile(data, str(source), "exec")
        sources[module] = write(source.name, data.encode())


def adapt_decoder(text, *, reject_previous=False, ignore_generic_location=False, neutral_recovery=False,
                  concrete_questions=False, simple_recovery=False, retain_history=False):
    text = substitute_once(
        text, '        self.opening_masked_steps = 0',
        '        self.opening_masked_steps = 0\n        self.question_prefix = ()',
    )
    text = substitute_once(
        text, '        self.rejected_question = self.rejected_presence_key = None',
        f"""        if recovery and recovery.get("version") == {POLICY!r}:
            self.question_prefix = self.tokenizer.encode({QUESTION_PREFIX!r}, add_special_tokens=False)
            if (self.tokenizer.decode(self.question_prefix, skip_special_tokens=True,
                                      clean_up_tokenization_spaces=False) != {QUESTION_PREFIX!r}
                    or any(token in self.special for token in self.question_prefix)):
                raise ValueError("El tokenizer no reproduce el prefijo de pregunta")
""" + '        self.rejected_question = self.rejected_presence_key = None',
    )
    text = substitute_once(text, '        endings = {}',
        '        return self._compile_reference_tokens(phrases)\n\n'
        '    def _compile_reference_tokens(self, phrases):\n'
        '        endings = {}')
    text = substitute_once(text, '            self.reference_tokens.clear()',
        f'''            if recovery.get("version") == {POLICY!r}:
                photo_references = (phrase for phrase in _PHYSICAL_REFERENCES
                                    if phrase.endswith(("foto", "fotos", "fotografía", "imagen", "imágenes")))
                self.reference_tokens = self._compile_reference_tokens(photo_references)
            else:
                self.reference_tokens.clear()''')
    if reject_previous:
        text = substitute_once(text, '            self.previous.clear()\n            self.presence_probe = False',
            f'''            self.previous.clear()
            if recovery.get("version") == {POLICY!r}:
                rejected = (recovery.get("rejected_question"), *recovery.get("previous_rejections", ()))
                self.previous.update(
                    b" ".join(question.encode("utf-8").split()) for question in rejected
                    if dq_recovery_policy.valid_rejected_question(question))
            self.presence_probe = False''')
    if ignore_generic_location:
        tokenizer_import = "from transformers.convert_slow_tokenizer import bytes_to_unicode\n"
        text = substitute_once(text, tokenizer_import, tokenizer_import + "\n\n"
                               + getsource(rejected_question_key) + "\n\n" + getsource(rejected_type_openers))
        text = substitute_once(text, "        self.question_prefix = ()",
            "        self.question_prefix = ()\n        self.personal_rejected_keys = set()")
        text = substitute_once(text, "        self.rejected_question = self.rejected_presence_key = None",
            "        self.personal_rejected_keys.clear()\n        self.rejected_question = self.rejected_presence_key = None")
        text = substitute_once(text, "                    if dq_recovery_policy.valid_rejected_question(question))",
            "                    if dq_recovery_policy.valid_rejected_question(question))\n"
            "                self.personal_rejected_keys.update(map(rejected_question_key, self.previous))")
        text = substitute_once(text, "            if question in self.previous or question == self.rejected_question:",
            "            if (question in self.previous or question == self.rejected_question\n"
            "                    or self.personal_rejected_keys and rejected_question_key(question) in self.personal_rejected_keys):")
        text = substitute_once(text, "                self.reference_tokens = self._compile_reference_tokens(photo_references)",
            "                phrases = (*photo_references, *rejected_type_openers(recovery))\n"
            "                self.reference_tokens = self._compile_reference_tokens(phrases)")
        text = substitute_once(text, "        openings = []",
            "        openings = []\n        self.premature_tag_tokens = []")
        text = substitute_once(text, "            if raw.startswith(_APERTURA[1:]):",
            '            if b"<" in raw.partition(b"?")[0]:\n'
            "                self.premature_tag_tokens.append(token)\n"
            "            if raw.startswith(_APERTURA[1:]):")
        text = substitute_once(text, "[*self.end_tokens, *self.malformed_closers]",
            "[*self.end_tokens, *self.malformed_closers, *self.premature_tag_tokens]")
    if neutral_recovery:
        imports = "from transformers.convert_slow_tokenizer import bytes_to_unicode\n"
        text = substitute_once(text, imports, imports + "\n\n"
                               + getsource(neutral_last_attempt) + "\n\n" + getsource(rejected_scene_qualifiers))
        text = substitute_once(text, "                phrases = (*photo_references, *rejected_type_openers(recovery))",
            "                phrases = (*photo_references, *rejected_type_openers(recovery), *rejected_scene_qualifiers(recovery))")
        # Los prefijos ya se limitan a preguntas de presencia y se cargan una vez.
        start = text.index("        if presence_probe:\n")
        end = text.index("\n        openings = []", start)
        body = text[start:end].splitlines(keepends=True)[1:]
        text = text[:start] + "".join(line[4:] for line in body) + text[end:]
        text = substitute_once(text, "            self.presence_probe = False\n            return",
            "            self.presence_probe = self.physical_question and neutral_last_attempt(recovery)\n            return")
    if concrete_questions:
        text = substitute_once(text, "                self.reference_tokens = self._compile_reference_tokens(phrases)",
            '''                self.reference_tokens = self._compile_reference_tokens(
                    (*phrases, "¿qué tipo", "¿qué clase"))''')
    if simple_recovery:
        imports = "from transformers.convert_slow_tokenizer import bytes_to_unicode\n"
        text = substitute_once(text, imports, imports + "\n\n" + getsource(neutral_retry_lexicon))
        text = substitute_once(text, "    def bind_semantic_retry(self, recovery):",
            "    def bind_semantic_retry(self, recovery, request=None):")
        text = substitute_once(text, "                    (*phrases, \"¿qué tipo\", \"¿qué clase\"))",
            """                    (*phrases, "¿qué tipo", "¿qué clase"))
                if request is not None and neutral_last_attempt(recovery):
                    qualifiers = (" al fondo", " detrás de", " detrás del", " delante de", " delante del",
                                  " entre los", " entre las", " junto a", " junto al", " al lado de",
                                  " al lado del", " a la izquierda", " a la derecha")
                    known = neutral_retry_lexicon(request, self.presence_endings)
                    for prefix, tokens in self._compile_reference_tokens((*known, *qualifiers)).items():
                        self.reference_tokens.setdefault(prefix, []).extend(tokens)""")
    if retain_history:
        text = substitute_once(text, "        self.rejected_question = None",
            "        self.answered_questions = frozenset(self.previous)\n        self.rejected_question = None")
        text = substitute_once(text, '                rejected = (recovery.get("rejected_question"),',
            '                self.previous.update(self.answered_questions)\n'
            '                rejected = (recovery.get("rejected_question"),')
    return substitute_once(text, '        allowed, extra = None, []',
        """        if self.observed_tokens < len(self.question_prefix):
            next_token = self.question_prefix[self.observed_tokens]
            score = scores[0, next_token].clone()
            scores[0].fill_(float("-inf"))
            scores[0, next_token] = score
            self.opening_masked_steps += 1
            return scores
        allowed, extra = None, []""")


def gb10_only_wire(text):
    text = substitute_once(text, "cpu_parent, contingency_parent = cpu.recovery_parent(",
                           "cpu_parent, contingency_parent, blocked = cpu.recovery_parent(")
    text = substitute_once(text, "retain_gb10_after_semantic=True)", "gb10_only=True)")
    text = substitute_once(text, '    cpu_worker = bound(wave["personal_dq_cpu_worker"])',
        """    if blocked is not None:
        return Terminal(**operation, status="GB10_UNSAFE", released=True, reason="Veto MemoryGuard comprobado",
                        telemetry={"gb10_unsafe":{"released_attempts":blocked}})
    cpu_worker = None""")
    text = substitute_once(text, "window_attempts=None", "window_attempts=3")
    return substitute_once(text, '    except StabilityVeto as error:\n        return Terminal(**operation,status="PREFLIGHT_FAILED",released=True,reason=str(error))',
        """    except StabilityVeto as error:
        packet, = (directory/"packets").iterdir()
        key = packet.name
        if ((error.window_invalidated or error.window_wait_elapsed) and not event.is_set()
                and not store.workers.lease.owner.exists() and not any(
                    (store.workers.lease.root / f"{key}.{kind}.json").exists()
                    for kind in ("claim", "execution", "release"))):
            return Terminal(**operation, status="GB10_UNSAFE", released=True, reason=str(error),
                            telemetry={"gb10_unsafe":{"unclaimed": key}})
        return Terminal(**operation,status="PREFLIGHT_FAILED",released=True,reason=str(error))""")


def selection_context(text, *, properties=False, ledger=False, open_generation=False, semantic_context=False,
                      premise_control=False, guided_exploration=False, structured_intent=False, corrective_feedback=False):
    text = substitute_once(text, "    if focus:\n        instructions.append(",
        r"""    if recovery.get("contingency"):
        alternatives = list(native_presence_choices(request).values())
        instructions = ["Elige la pregunta de presencia más útil entre estas alternativas completas.",
                        *alternatives]
        task = "\n".join(instructions)
        content[-1]["text"] = f"{context_text}\n\n{task}"
        return task
    if recovery.get("retry"):
        instructions.append("Pide una propiedad física sencilla que el testigo todavía desconozca.")
    else:
        instructions.append("Prioriza un detalle observable que permita distinguir los lugares posibles.")
    if focus:
        instructions.append(""")
    if properties:
        text = text.replace("native_presence_choices", "native_property_choices").replace(
            "pregunta de presencia más útil", "pregunta más útil sobre una propiedad pendiente")
        if ledger:
            if open_generation:
                text = substitute_once(text, '    recovery = request["question_recovery"]\n    native["messages"][0]["content"] = (',
                    '    recovery = request["question_recovery"]\n'
                    '    if not recovery.get("contingency"):\n'
                    f'        return open_observer_prompt(native, request, hints, semantic_context={semantic_context!r}, '
                    f'premise_control={premise_control!r}, guided_exploration={guided_exploration!r}, '
                    f'structured_intent={structured_intent!r}, corrective_feedback={corrective_feedback!r})\n'
                    '    native["messages"][0]["content"] = (')
            text = substitute_once(text, "    if focus:\n        instructions.append(",
                """    pending = native_property_choices(request)
    if pending:
        subjects = "; ".join(k.replace(":plural", " (plural)").replace("|", ", ") for k in pending)
        instructions.append("Redacta en español una pregunta física de un solo dato. "
                            "Elige un referente y una propiedad entre estos pares comprobados: " + subjects
                            + ". Nombra el referente sin añadir relaciones ni referentes de las fotos.")
    if focus and not pending:
        instructions.append(""")
            if premise_control:
                text = substitute_once(text, '"Elige la pregunta más útil sobre una propiedad pendiente entre estas alternativas completas.",',
                                       '"Elige la pregunta más útil sobre una propiedad pendiente entre estas alternativas completas.", EXTERIOR_SCOPE,')
            from scripts.personal_review_ledger import standalone_ledger
            return text + "\n" + standalone_ledger()
        return text + "\n" + getsource(dq_property_choices)
    return text + "\n" + getsource(dq_presence_selection)


def selection_decoder(text, *, properties=False, ledger=False, free_question=False):
    text = substitute_once(text, "        self.question_prefix = ()",
                           "        self.catalogue = None\n        self.question_prefix = ()")
    text = substitute_once(text, "        self.personal_rejected_keys.clear()",
        """        if recovery and recovery.get("contingency") and request is not None:
            self.catalogue = CompleteQuestionChoices(self.tokenizer, native_presence_choices(request).values())
        self.personal_rejected_keys.clear()""")
    if free_question:
        text = substitute_once(text, "        self.personal_rejected_keys.clear()",
            """        if recovery and recovery.get("version") == dq_recovery_policy.CLAUSE_OBSERVATION_VERSION:
            # La gramática conserva la envoltura. El contenido se evalúa después de generar.
            self.reference_tokens.clear()
            self.previous.clear()
            self.presence_probe = False
            return
        self.personal_rejected_keys.clear()""")
    text = substitute_once(text, "        self.observed_tokens += 1",
        """        if self.catalogue is not None and self.observed_tokens >= len(self.question_prefix):
            self.catalogue.observe(token)
        self.observed_tokens += 1""")
    text = substitute_once(text, "        allowed, extra = None, []",
        """        if self.catalogue is not None:
            allowed = self.catalogue.allowed()
            if not allowed:
                raise ValueError("La generación continuó después de cerrar la pregunta")
            chosen = scores[0, allowed].clone()
            scores[0].fill_(float("-inf"))
            scores[0, allowed] = chosen
            return scores
        allowed, extra = None, []""")
    if ledger:
        return text.replace("native_presence_choices", "native_property_choices") + "\n" + (
            "from src.tfg_phase0.dq_iterative_context import native_property_choices\n"
        ) + getsource(dq_presence_selection)
    if properties:
        text = text.replace("native_presence_choices", "native_property_choices")
        return text + "\n" + getsource(dq_presence_selection) + "\n" + getsource(dq_property_choices)
    return text + "\n" + getsource(dq_presence_selection)


def enable_intent_decoder(text):
    """Solo acota la cabecera. La primera interrogativa tras el foco conserva sus logits libres."""
    text = substitute_once(text, "        self.catalogue = None",
                           "        self.intent = None\n        self.catalogue = None")
    marker = '        if recovery and recovery.get("contingency") and request is not None:'
    text = substitute_once(text, marker, '''        if recovery and request is not None and not recovery.get("contingency"):
            from src.tfg_phase0.dq_iterative_context import INTENT_PREFIX, intent_headers
            self.question_prefix = self.tokenizer.encode(INTENT_PREFIX, add_special_tokens=False)
            self.intent = CompleteQuestionChoices(self.tokenizer, intent_headers(request), suffix="</think>\\n<question>")
''' + marker)
    marker = '        if self.catalogue is not None and self.observed_tokens >= len(self.question_prefix):'
    text = substitute_once(text, marker, '''        if self.intent is not None and self.observed_tokens >= len(self.question_prefix):
            self.intent.observe(token)
            if not self.intent.allowed():
                self.intent = None
''' + marker)
    marker = '        if self.catalogue is not None:\n            allowed = self.catalogue.allowed()'
    return substitute_once(text, marker, '''        if self.intent is not None or self.catalogue is not None:
            allowed = (self.intent or self.catalogue).allowed()''')


def enable_intent_review(text):
    # La revisión local ya coteja solicitud, terminal y hash del bruto antes de esta proyección.
    marker = '        request = expected["input"]["request"]\n        version ='
    text = substitute_once(text, marker, '''        if not payload.get("question_recovery", {}).get("contingency"):
            witness = dq_iterative_context.ObservationLedger(payload["original"], payload["history"])
            intent, issue = dq_iterative_context.check_native_intent(raw["raw_output"], projection["main_question"], witness)
            record["question_intent"] = {"declaration": intent, "issue": issue}
''' + marker)
    marker = '        current_prompt = version in dq_iterative_context.SUPERVISED_OBSERVER_VERSIONS'
    text = substitute_once(text, marker, '''        if not payload.get("question_recovery", {}).get("contingency"):
            if "question_intent" not in record:
                raise StageStopped("INVALID_TERMINAL", "Falta el cotejo del foco en la salida nativa.")
            if issue := record["question_intent"]["issue"]:
                self.record_question_rejection(session, issue, question["main_question"])
                raise StageStopped("INVALID_QUESTION", "El foco declarado diverge de la pregunta.")
''' + marker)
    return text


def current_round_rejections(text):
    start = text.index('                rejections = [review["rejected_literal"]')
    stop = text.index('                if recovery.get("contingency"):', start)
    return text[:start] + "                rejections = []\n" + text[stop:]


def selection_sessions(text, *, properties=False, ledger=False, open_generation=False, bounded_open=False,
                       premise_control=False, guided_exploration=False):
    anchor = "            try:\n                return self.validated_question(session, event, request)"
    text = substitute_once(text, anchor,
        """            catalogue = None
            if recovery.get("contingency"):
                catalogue = presence_choices(payload["original"], payload["history"],
                                            recovery.get("previous_rejections", ()))
                if not catalogue:
                    raise StageStopped("NO_ELIGIBLE_QUESTION", "Se agotaron los temas de presencia.")
            try:
                question, clarifications = self.validated_question(session, event, request)
                if catalogue is not None and question not in catalogue.values():
                    raise StageStopped("INVALID_TERMINAL", "La pregunta nativa difiere del repertorio.")
                record = session["workers"][-1]
                record["question_origin"] = "dq_selected" if catalogue is not None else "dq_generated"
                if catalogue is not None:
                    record["selection_candidates"] = catalogue
                return question, clarifications""")
    if properties:
        if guided_exploration:
            text = substitute_once(text, '                if catalogue is not None:\n                    record["selection_candidates"]',
                '                if catalogue is None and dq_iterative_context.uses_guided_exploration(recovery):\n'
                '                    record["question_origin"] = "dq_generated_guided"\n'
                '                if catalogue is not None:\n                    record["selection_candidates"]')
        text = text.replace("presence_choices", "property_choices").replace(
            "Se agotaron los temas de presencia.", "Se agotaron las propiedades pendientes con referente confirmado.")
        if ledger:
            text = substitute_once(text,
                '                    raise StageStopped("NO_ELIGIBLE_QUESTION", "Se agotaron las propiedades pendientes con referente confirmado.")',
                '''                    session.setdefault("question_catalogue_exhaustions", {})[index] = {
                        "attempt":len(previous) + 1, "options":0, "native_launched":False}
                    self.save(session)
                    raise StageStopped("NO_ELIGIBLE_QUESTION", "El tercer intento agotó su repertorio de propiedades.")''')
            text = substitute_once(text,
                "        try:\n            reviewed_clarifications = self.review_question",
                """        recovery = question_input.get("question_recovery", {})
        ledger = dq_iterative_context.ObservationLedger(
            question_input["original"], question_input["history"],
            [*recovery.get("previous_rejections", ()), recovery.get("rejected_question", "")])
        observed, issue = ledger.check(main)
        session["workers"][-1]["observation_check"] = {**ledger.evidence(observed),
            "relations":ledger.spatial_evidence(main), "issue":issue, "literal":main}
        if issue:
            self.record_question_rejection(session, issue, main)
            raise StageStopped("INVALID_QUESTION", "La pregunta no corresponde a una propiedad pendiente del testimonio")
        try:
            reviewed_clarifications = self.review_question""")
            if open_generation:
                text = substitute_once(text, '        observed, issue = ledger.check(main)',
                    f'        observed, issue = ledger.generative_check(main, bounded_open={bounded_open!r}, '
                    f'premise_control={premise_control!r})')
            return text + "\nfrom src.tfg_phase0.dq_iterative_context import property_choices\n"
        return text + "\n" + getsource(dq_property_choices)
    return text + "\n" + getsource(dq_presence_selection.presence_choices) + "\n" + (
                    "import unicodedata\nPRESENCE_FAMILIES = " + repr(dq_presence_selection.PRESENCE_FAMILIES) + "\n")


def prefault_mapped_shards(model, shards, layout, phase):
    """Prepara las PTE de los pesos ATS de solo lectura bajo vigilancia DQ56."""
    import ctypes
    import mmap
    import os
    from time import perf_counter
    from scripts.dq_gb10_ats_q1 import current_name

    advice = 22  # MADV_POPULATE_READ, Linux UAPI.
    block = 64 * 1024**2
    madvise = ctypes.CDLL(None, use_errno=True).madvise
    madvise.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
    madvise.restype = ctypes.c_int
    phase("weights_prefault_started", step_bytes=block)
    before = perf_counter()
    for name, shard in shards.items():
        shard.check()
        key, _, offset, _ = layout[name][0]
        mapped = model.get_parameter(current_name(key)).data_ptr() - offset
        if mapped <= 0 or mapped % mmap.PAGESIZE:
            raise ValueError("Dirección de shard ATS fuera de la alineación de página")
        length = shard.info[2]
        for start in range(0, length, block):
            shard.check_lease()
            if madvise(mapped + start, min(block, length - start), advice):
                error = ctypes.get_errno()
                raise OSError(error, os.strerror(error), name)
        shard.check()
        phase("weight_shard_prefaulted", shard=name, size_bytes=length)
    phase("weights_prefault_finished", elapsed_ms=(perf_counter() - before) * 1000)


def adapt_generation(runtime, *, stage_visuals=False):
    """Conserva la secuencia completa sin duplicar imágenes ni retener la caché KV."""
    for previous, replacement in (
        ('images[row["image_ref"]] = image.convert("RGB").copy()', 'images[row["image_ref"]] = image.convert("RGB")'),
        ("output = self.model.generate(**inputs", "sequences = self.model.generate(**inputs"),
        ("return_dict_in_generate=True, **stop_options", "return_dict_in_generate=False, **stop_options"),
        ("output.sequences.device.type", "sequences.device.type"),
        ("output.sequences[0, input_tokens:]", "sequences[0, input_tokens:]"),
        ("del output, inputs, messages, images", "del sequences, inputs, messages, images"),
    ):
        runtime = substitute_once(runtime, previous, replacement)
    if stage_visuals:
        runtime = substitute_once(runtime, "            inputs = inputs.to(self.execution_device)",
            "            # El encoder secuencial transfiere cada vista al consumirla.\n"
            '            pixels = inputs.pop("pixel_values", None)\n'
            "            inputs = inputs.to(self.execution_device)\n"
            "            if pixels is not None:\n"
            '                inputs["pixel_values"] = pixels\n'
            "            del pixels")
    return runtime


def prepare(destination=DIALOGUE_GB10_TEMPLATE, *, minimum=0, cpu=True, maximum_attempts=3,
            cpu_from_prior_round=False, exclusions=None):
    open_generation = destination in DIALOGUE_OPEN_LEDGER_TEMPLATES
    structured_intent = destination == DIALOGUE_OUTDOOR_INTENT
    current_context = structured_intent or destination == DIALOGUE_OUTDOOR_RETAINED
    exterior_evidence = current_context or destination in (*DIALOGUE_OUTDOOR_COMPARISON, DIALOGUE_OUTDOOR_WITNESS_FRAME)
    guided_exploration = current_context or destination in (DIALOGUE_OUTDOOR_COMPARISON_B, DIALOGUE_OUTDOOR_WITNESS_FRAME)
    review_exterior = exterior_evidence or destination in (
        DIALOGUE_GB10_REVIEWED_OUTDOOR_TEMPLATE, DIALOGUE_GB10_SPATIAL_OUTDOOR_TEMPLATE)
    premise_control = review_exterior or destination in (DIALOGUE_GB10_OUTDOOR_TEMPLATE, DIALOGUE_GB10_GROUPED_OUTDOOR_TEMPLATE)
    semantic_context = premise_control or destination == DIALOGUE_GB10_OPEN_LEDGER_SEMANTIC_TEMPLATE
    observation_reviewer = destination in DIALOGUE_DEVELOPMENT_LEDGER_TEMPLATES
    ledger = observation_reviewer or destination == DIALOGUE_GB10_LEDGER_TEMPLATE
    properties = ledger or destination == DIALOGUE_GB10_PROPERTY_TEMPLATE
    if properties:
        cpu = False
    if maximum_attempts not in (2, 3) or maximum_attempts == 3 and not (cpu or properties):
        raise ValueError("Presupuesto personal de preguntas inválido")
    if cpu_from_prior_round and (destination != DIALOGUE_CPU_PRIOR_ROUND_TEMPLATE or maximum_attempts != 3):
        raise ValueError("El despacho CPU de una ronda posterior requiere la plantilla privada del piloto")
    os.umask(0o077)
    if semantic_context:
        # La serie sucesora conserva la exclusión fotográfica completa de los doce expedientes.
        reference = (DIALOGUE_GB10_OPEN_LEDGER_SEMANTIC_TEMPLATE if premise_control else
                     DIALOGUE_GB10_OPEN_LEDGER_PROPOSED_TEMPLATE) / CONTROLLERS[0]
        subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=reference, check=True)
        prior_exclusion = read(reference / "scope.json")["exclusion"]
        prior_exclusion_path = Path(prior_exclusion["path"])
        if binding(prior_exclusion_path)["sha256"] != prior_exclusion["sha256"]:
            raise ValueError("La exclusión del perfil de generación abierta ha cambiado")
        exclusions = exclusions or prior_exclusion_path
    concrete_questions = destination in DIALOGUE_CONCRETE_QUESTION_TEMPLATES
    simple_recovery = destination in (
        DIALOGUE_SIMPLE_RECOVERY_TEMPLATE, DIALOGUE_SIMPLE_RECOVERY_CLOSE_TEMPLATE, *DIALOGUE_ANSWERED_HISTORY_TEMPLATES,
    )
    neutral_recovery = concrete_questions or destination == DIALOGUE_ADDITIONAL_COHORT_TEMPLATE
    ignore_generic_location = neutral_recovery or destination == DIALOGUE_NORMALIZED_RETRY_TEMPLATE
    retain_gb10_after_semantic = ignore_generic_location or destination == DIALOGUE_SEMANTIC_RETRY_TEMPLATE
    reuse_vision_cache = retain_gb10_after_semantic or destination == DIALOGUE_BUFFER_REUSE_TEMPLATE
    prefault = reuse_vision_cache or destination == DIALOGUE_PREFAULT_TEMPLATE
    gb10_profile = prefault or destination == DIALOGUE_GB10_TEMPLATE
    for name in CONTROLLERS:
        parent, dest = LITERAL_REFINEMENT_TEMPLATE / name, destination / name
        subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=parent, check=True)
        (dest / "expanded").mkdir(parents=True, exist_ok=True)
        refs = {}

        def put(filename, value):
            refs[filename] = seal(dest / filename, value)
            return refs[filename]

        scope = read(parent / "scope.json")
        protocol = read(parent / "protocol.json")
        decoder = read(parent / "decoder-scope.json")
        if exclusions is not None:
            baseline = prior_exclusion if semantic_context else scope["exclusion"]
            original = Path(baseline["path"])
            if binding(original)["sha256"] != baseline["sha256"]:
                raise ValueError("La exclusión histórica ha cambiado")
            base, extended = read(original), read(exclusions)
            PhotoExclusion.load(exclusions, digest(extended))
            if any(row not in extended[key] for key in base if key != "contract" for row in base[key]):
                raise ValueError("La exclusión sucesora ha perdido activos protegidos")
            scope["exclusion"] = {**put("photo-exclusion.json", extended), "canonical_sha256": digest(extended)}
        scope["dq_launcher"] = binding(ROOT / "backend/atlas_api/dialogue_native.py")
        scope["question_policy"] = protocol["question_policy"] = POLICY
        protocol["expected_profile"]["dq_recovery_policy"] = POLICY
        protocol["expected_profile"]["panel_minimum"] = minimum
        scope["personal_dq_panel_minimum"] = minimum
        if gb10_profile:
            scope["personal_dq_visual_token_budget"] = PERSONAL_VISUAL_TOKEN_BUDGET
        if ledger:
            scope["personal_dq_observation_ledger"] = True
        if structured_intent:
            scope["personal_dq_structured_intent"] = True
        if current_context:
            scope["personal_dq_contextual_retries"] = True
        if observation_reviewer:
            from scripts.personal_review_ledger import reviewer_source
            worker = ROOT / "scripts/personal_review_worker.py"
            reviewer = reviewer_source(worker.read_text(), spatial=open_generation, bounded_open=semantic_context,
                                       premise_control=premise_control, exterior_evidence=exterior_evidence,
                                       strict_review=current_context)
            compile(reviewer, worker.name, "exec")
            scope["personal_dq_observation_reviewer"] = put(worker.name, reviewer.encode())
        if prefault:
            scope["personal_dq_prefault"] = "madvise-populate-read"
        if reuse_vision_cache:
            scope["personal_dq_vision_cache"] = "reuse-until-release"
        scope["bounds"]["question_per_round"] = maximum_attempts
        decoder["maximum_attempts_per_round"] = maximum_attempts
        protocol["maximum_attempts_per_round"] = maximum_attempts
        scope["qualified_dq_sequential"] = binding(ROOT / "scripts/dq_gb10_sequential_backend.py")
        backend = Path(read(DIALOGUE_TEMPLATE / name / "scope.json")["dq_thp_candidate"]["candidate"]["path"])
        sequential = substitute_once(backend.read_text(), '    require(request["session_id"]',
            f'    minimum = 0 if request.get("question_recovery", {{}}).get("version") == {POLICY!r} else 9\n'
            '    require(request["session_id"]')
        sequential = substitute_once(sequential, 'len(request["images"]) in (9, 10)',
                                    'minimum <= len(request["images"]) <= 10')
        sequential = substitute_once(sequential, 'pixels = inputs.pop("pixel_values")',
                                    'pixels = inputs.pop("pixel_values", None)')
        sequential = substitute_once(sequential, '                    inputs["pixel_values"] = pixels',
                                    '                    if pixels is not None:\n                        inputs["pixel_values"] = pixels')
        if gb10_profile:
            sequential = substitute_once(sequential, "PREFILL_MLP_TOKENS = 512", "PREFILL_MLP_TOKENS = 256")
            sequential = substitute_once(sequential, "reuse_gate_buffer_blocks_512", "reuse_gate_buffer_blocks_256")
            sequential = substitute_once(sequential, "            inputs = apply_template(*args, **kwargs)",
                "            self.phase.mark('image_text_preparation_started', **self.resource_snapshot())\n"
                "            inputs = apply_template(*args, **kwargs)\n"
                "            grid = inputs.get('image_grid_thw')\n"
                "            visual_tokens = sum(t*h*w//4 for t, h, w in grid.tolist()) if grid is not None else 0\n"
                "            self.phase.mark('image_text_preparation_finished', visual_tokens=visual_tokens,\n"
                "                            input_tokens=int(inputs.input_ids.shape[1]), **self.resource_snapshot())")
        if prefault:
            sequential = substitute_once(sequential, "class SequentialATSBackend(TransformersGB10Backend):",
                getsource(prefault_mapped_shards) + "\n\nclass SequentialATSBackend(TransformersGB10Backend):")
            anchor = "        load_mapper(torch, self.model, self.shards, layout, self.mappings, self.owners)"
            sequential = substitute_once(sequential, anchor, anchor +
                "\n        prefault_mapped_shards(self.model, self.shards, layout, self.phase.mark)")
        if reuse_vision_cache:
            sequential = substitute_once(sequential,
                "            before = cuda.memory_reserved(0)\n"
                "            cuda.empty_cache()\n"
                '            self.phase.mark("vision_cache_released", reserved_before_bytes=before, **self.resource_snapshot())',
                '            self.phase.mark("vision_cache_retained", **self.resource_snapshot())')
            start = sequential.index("            transfer = inputs.to\n")
            end = sequential.index("            inputs.to = transfer_text\n", start)
            sequential = sequential[:start] + sequential[end + len("            inputs.to = transfer_text\n"):]
        compile(sequential, str(backend), "exec")
        scope["dq_thp_candidate"]["candidate"] = put("dq_gb10_sequential_backend.py", sequential.encode())
        scope["historical_sources"]["scripts.dq_gb10_sequential_backend"] = scope["dq_thp_candidate"]["candidate"]
        runtime_source = ROOT / "research/dq_pilot_gb10_runtime_v1.py"
        runtime = runtime_source.read_text()
        if gb10_profile:
            runtime = adapt_generation(runtime, stage_visuals=reuse_vision_cache)
        if simple_recovery:
            runtime = substitute_once(runtime, 'exact_repeat.bind_semantic_retry(request.get("question_recovery"))',
                                      'exact_repeat.bind_semantic_retry(request.get("question_recovery"), request)')
        compile(runtime, str(runtime_source), "exec")
        decoder["runtime"] = put(runtime_source.name, runtime.encode())
        sources = scope["historical_sources"]
        for module, transform in (
            ("dq_iterative_context", lambda text: adapt_context(text, contingency=maximum_attempts == 3,
                                                               fallback_between_rounds=open_generation)),
            ("dq_recovery_policy", lambda text: substitute_once(text, CLAUSE_OBSERVATION_VERSION, POLICY)),
        ):
            key = "src.tfg_phase0." + module
            old = Path(sources[key]["path"])
            if binding(old) != sources[key]:
                raise ValueError(f"Fuente de DialogueVPR divergente: {module}")
            adapted = transform(old.read_text())
            if (properties or destination == DIALOGUE_SELECTION_TEMPLATE) and module == "dq_iterative_context":
                adapted = selection_context(adapted, properties=properties, ledger=ledger,
                                            open_generation=open_generation, semantic_context=semantic_context,
                                            premise_control=premise_control, guided_exploration=guided_exploration,
                                            structured_intent=structured_intent, corrective_feedback=current_context)
            sources[key] = put(module + ".py", adapted.encode())
        bind_panel_sources(sources, put, review_exterior=review_exterior)
        for module in ("research.dq_pilot_e1_multivisual", "backend.atlas_api.dialogue_panel",
                       "scripts.check_dq_pilot53_processor"):
            source = ROOT.joinpath(*module.split(".")).with_suffix(".py")
            data = source.read_text()
            if module == "scripts.check_dq_pilot53_processor":
                data = substitute_once(data, """                    input_tokens=int(inputs.input_ids.shape[1]), pixel_values_shape=list(inputs.pixel_values.shape),
                    image_grid_thw=inputs.image_grid_thw.tolist())""", """                    input_tokens=int(inputs.input_ids.shape[1]),
                    pixel_values_shape=list(inputs["pixel_values"].shape) if "pixel_values" in inputs else [],
                    image_grid_thw=inputs["image_grid_thw"].tolist() if "image_grid_thw" in inputs else [])""")
            sources[module] = put(source.name, data.encode())
        if maximum_attempts == 3:
            module = "backend.atlas_api.dialogue_sessions"
            sessions = Path(sources[module]["path"])
            if binding(sessions) != sources[module]:
                raise ValueError("Fuente histórica de sesiones divergente")
            session_source = adapt_attempt_budget(sessions.read_text())
            if properties or destination == DIALOGUE_SELECTION_TEMPLATE:
                session_source = selection_sessions(session_source, properties=properties, ledger=ledger,
                                                    open_generation=open_generation, bounded_open=semantic_context,
                                                    premise_control=premise_control, guided_exploration=guided_exploration)
            if structured_intent:
                session_source = enable_intent_review(session_source)
            if current_context:
                session_source = current_round_rejections(session_source)
            compile(session_source, "dialogue_sessions_three_attempts.py", "exec")
            sources[module] = put("dialogue_sessions_three_attempts.py", session_source.encode())
        if cpu:
            cpu_worker = (ROOT / "scripts/run_ordinary_dq_cpu.py").read_text()
            if cpu_from_prior_round:
                scope["personal_dq_cpu_prior_round"] = True
                cpu_worker = adapt_prior_round_cpu_worker(cpu_worker)
                compile(cpu_worker, "run_ordinary_dq_cpu.py", "exec")
            scope["personal_dq_cpu_worker"] = put(
                "run_ordinary_dq_cpu.py", cpu_worker.encode())
        if cpu or properties:
            sources["scripts.personal_dq_cpu"] = put(
                "personal_dq_cpu.py", (ROOT / "scripts/personal_dq_cpu.py").read_bytes())
        decoder["context_source"] = sources["src.tfg_phase0.dq_iterative_context"]
        old_decoder = ROOT / decoder["decoder"]["path"]
        if binding(old_decoder)["sha256"] != decoder["decoder"]["sha256"]:
            raise ValueError("El decodificador base diverge del alcance")
        decoding = adapt_decoder(old_decoder.read_text(),
                                 reject_previous=gb10_profile or destination == DIALOGUE_REJECTION_TEMPLATE,
                                 ignore_generic_location=ignore_generic_location,
                                 neutral_recovery=neutral_recovery, concrete_questions=concrete_questions,
                                 simple_recovery=simple_recovery,
                                 retain_history=destination in DIALOGUE_ANSWERED_HISTORY_TEMPLATES)
        if properties or destination == DIALOGUE_SELECTION_TEMPLATE:
            decoding = selection_decoder(decoding, properties=properties, ledger=ledger, free_question=semantic_context)
        if structured_intent:
            decoding = enable_intent_decoder(decoding)
        compile(decoding, old_decoder.name, "exec")
        decoder["decoder"] = put("dq_exact_question_repetition.py", decoding.encode())
        from src.tfg_phase0 import dq_personal_observation
        sources["src.tfg_phase0.dq_personal_observation"] = put(
            "dq_personal_observation.py", Path(dq_personal_observation.__file__).read_bytes())
        scope["predeclared_protocol"] = put("protocol.json", protocol)
        if name == CONTROLLERS[1]:
            branch = read(parent / "permiso-rama.json")
            branch["parent"] = binding(destination / CONTROLLERS[0] / "scope.json")
            scope["personal_review"] = scope["authority_source"] = put("permiso-rama.json", branch)
        decoder["parent"] = put("scope.json", scope)
        new_decoder = put("decoder-scope.json", decoder)
        for line in (parent / "SHA256SUMS").read_text().splitlines():
            _, filename = line.split("  ", 1)
            if filename in refs:
                continue
            data = (parent / filename).read_bytes()
            # Las fuentes Qwen y de refinamiento mantienen sus huellas de origen.
            if filename in {"wire-questions.py", "arrancar.sh", "serve.py", "review-question.py",
                            "qwen-preparador-candidato.py", "pgx_native_qwen_candidato.py"}:
                data = data.replace(str(parent).encode(), str(dest).encode())
            if filename == "wire-questions.py":
                data = substitute_once(data, binding(parent / "decoder-scope.json")["sha256"].encode(),
                                       new_decoder["sha256"].encode())
                wire = adapt_wire(data.decode())
                if cpu or properties:
                    wire = adapt_cpu(wire)
                if maximum_attempts == 3:
                    wire = adapt_contingency(wire, retry_on_global_psi=prefault,
                                             retry_on_isolated_pressure=reuse_vision_cache,
                                             retain_gb10_after_semantic=retain_gb10_after_semantic)
                if properties:
                    wire = gb10_only_wire(wire)
                if cpu_from_prior_round:
                    wire = adapt_prior_round_cpu(wire)
                data = wire.encode()
            if filename == "serve.py" and maximum_attempts == 3:
                data = substitute_once(data, b'"question_per_round":2', b'"question_per_round":3')
                anchor = b'        session = super().new_session(session_id, description, mode, modules)'
                data = substitute_once(data, anchor, anchor +
                    b'\n        session["question_maximum_attempts"] = authorized["bounds"]["question_per_round"]')
            if filename == "serve.py":
                data = substitute_once(data, b'        super().__init__(path, workers, *args, **kwargs)',
                    b'        kwargs["visual_minimum"] = authorized["personal_dq_panel_minimum"]\n'
                    b'        super().__init__(path, workers, *args, **kwargs)')
                if gb10_profile:
                    anchor = b"    def view(self, session_id):"
                    data = substitute_once(data, anchor,
                        b"    def question_panel(self, session, event, payload):\n"
                        b"        return super().question_panel(session, event, {**payload,\n"
                        b'            "visual_token_budget": authorized["personal_dq_visual_token_budget"]})\n\n'
                        + anchor)
            if filename == "arrancar.sh":
                data = substitute_once(data, CLAUSE_OBSERVATION_VERSION.encode(), POLICY.encode())
                data = substitute_once(data, b".profile.panel_minimum == 9", f".profile.panel_minimum == {minimum}".encode())
            if filename.endswith(".py"):
                compile(data, filename, "exec")
            put(filename, data)
        seal(dest / "SHA256SUMS", "".join(f"{r['sha256']}  {f}\n" for f, r in refs.items()).encode())
        subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=dest, check=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    profiles = {"compact": DIALOGUE_GB10_TEMPLATE, "prefault": DIALOGUE_PREFAULT_TEMPLATE,
                "vision-cache": DIALOGUE_BUFFER_REUSE_TEMPLATE,
                "semantic-retry": DIALOGUE_SEMANTIC_RETRY_TEMPLATE,
                "normalized-retry": DIALOGUE_NORMALIZED_RETRY_TEMPLATE,
                "normalized-retry-cohort": DIALOGUE_ADDITIONAL_COHORT_TEMPLATE,
                "concrete-questions": DIALOGUE_CONCRETE_QUESTION_TEMPLATE,
                "concrete-questions-final": DIALOGUE_CONCRETE_QUESTION_FINAL_TEMPLATE,
                "simple-recovery": DIALOGUE_SIMPLE_RECOVERY_TEMPLATE,
                "simple-recovery-close": DIALOGUE_SIMPLE_RECOVERY_CLOSE_TEMPLATE,
                "answered-history": DIALOGUE_ANSWERED_HISTORY_TEMPLATE,
                "answered-history-cohort": DIALOGUE_ANSWERED_HISTORY_COHORT_TEMPLATE,
                "presence-selection": DIALOGUE_SELECTION_TEMPLATE,
                "property-selection-gb10": DIALOGUE_GB10_PROPERTY_TEMPLATE,
                "observation-ledger-gb10": DIALOGUE_GB10_LEDGER_TEMPLATE,
                "observation-ledger-review-gb10": DIALOGUE_GB10_LEDGER_REVIEW_TEMPLATE,
                "observation-ledger-open-gb10": DIALOGUE_GB10_OPEN_LEDGER_PROPOSED_TEMPLATE,
                "observation-ledger-open-v5.1-gb10": DIALOGUE_GB10_OPEN_LEDGER_SEMANTIC_TEMPLATE,
                "observation-ledger-open-v6-gb10": DIALOGUE_GB10_OUTDOOR_TEMPLATE,
                "observation-ledger-open-v6.1-gb10": DIALOGUE_GB10_GROUPED_OUTDOOR_TEMPLATE,
                "observation-ledger-open-v6.2-gb10": DIALOGUE_GB10_REVIEWED_OUTDOOR_TEMPLATE,
                "observation-ledger-open-v6.3-gb10": DIALOGUE_GB10_SPATIAL_OUTDOOR_TEMPLATE,
                "punto4-comparacion-a": DIALOGUE_OUTDOOR_COMPARISON_A,
                "punto4-comparacion-b": DIALOGUE_OUTDOOR_COMPARISON_B,
                "punto4-exterior-perspectiva": DIALOGUE_OUTDOOR_WITNESS_FRAME,
                "punto4-exterior-intencion": DIALOGUE_OUTDOOR_INTENT,
                "punto4-exterior-conservado": DIALOGUE_OUTDOOR_RETAINED}
    parser.add_argument("--profile", choices=profiles, default="compact")
    parser.add_argument("--exclusions", type=Path, help="Manifiesto acumulativo de exclusión fotográfica")
    options = parser.parse_args()
    prepare(profiles[options.profile], exclusions=options.exclusions)
