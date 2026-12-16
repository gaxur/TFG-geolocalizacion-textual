"""Materializa las correcciones funcionales sobre el perfil de diálogo conservado."""

from pathlib import Path


def bind_sources(scope, decoder, write, *, parallel_verification=False, semantic_targets=False):
    from personal_8080_case import ROOT, binding, read, substitute_once
    from scripts.personal_review_ledger import reviewer_source, standalone_ledger

    if parallel_verification:
        from scripts.development_parallel_verification import bind_verification, render_qwen_probe, bind_qwen_worker

        if scope["campaign_authorized"] is not False or scope["ground_truth_used"] is not False:
            raise ValueError("La verificación paralela requiere un expediente de desarrollo sin GT.")
        bind_verification(scope, write, substitute_once, binding)

    sources = scope["historical_sources"]
    spatial = ROOT / "src/tfg_phase0/witness_spatial.py"
    sources["src.tfg_phase0.witness_spatial"] = write(spatial.name, spatial.read_bytes())
    ledger = ROOT / "src/tfg_phase0/dq_observation_ledger.py"
    sources["src.tfg_phase0.dq_observation_ledger"] = write(ledger.name, ledger.read_bytes())

    context_module = "src.tfg_phase0.dq_iterative_context"
    context = Path(sources[context_module]["path"])
    if binding(context) != sources[context_module] or decoder["context_source"] != sources[context_module]:
        raise ValueError("El contexto de DialogueVPR difiere del perfil conservado.")
    embedded = context.read_text()
    marker = ledger.read_text().splitlines()[0]
    if embedded.count(marker) != 1:
        raise ValueError("El contexto conservado requiere un registro incrustado.")
    patched_context = embedded[:embedded.index(marker)] + standalone_ledger()
    if semantic_targets:
        from scripts.development_target_profile import bind_target_profile

        patched_context = bind_target_profile(scope, patched_context, write, substitute_once, binding)
    compile(patched_context, context.name, "exec")
    decoder["context_source"] = sources[context_module] = write(context.name, patched_context.encode())

    key = "src.tfg_phase0.qwen_cartographic_normalization"
    historical = sources[key]
    base = Path(historical["path"])
    if binding(base) != historical:
        raise ValueError("El normalizador Qwen del perfil conservado ha cambiado.")
    # El trabajador y el controlador usan el mismo patrón de abstención.
    start, end = "UNINFORMATIVE_ANSWER = ", "SQUARE_SURFACE_QUESTION = "
    current = (ROOT / "src/tfg_phase0/qwen_cartographic_normalization.py").read_text()
    legacy = base.read_text()
    patched = substitute_once(legacy, legacy[legacy.index(start):legacy.index(end)],
                              current[current.index(start):current.index(end)])
    compile(patched, base.name, "exec")
    profile = scope["qwen_profile"]
    origin = Path(profile["sources"]["path"])
    if binding(origin) != profile["sources"]:
        raise ValueError("El manifiesto de módulos Qwen ha cambiado.")
    modules = read(origin)
    if modules[key] != historical:
        raise ValueError("El manifiesto Qwen discrepa de su normalizador.")
    # El supervisor exige el mismo árbol contextual para todos sus imports.
    # Duplicar el árbol pequeño preserva esa comprobación en ambos procesos.
    archive = base.parents[2]
    replacements = {}
    for module, receipt in modules.items():
        path = Path(receipt["path"])
        if not path.is_relative_to(archive) or binding(path) != receipt or sources.get(module) != receipt:
            raise ValueError(f"El módulo contextual {module} discrepa del perfil.")
        destination = Path("qwen-functional") / path.relative_to(archive)
        contents = patched.encode() if module == key else path.read_bytes()
        if semantic_targets:
            from scripts.development_target_profile import literal_source
            contents = literal_source(module, contents, substitute_once)
        sources[module] = replacements[str(path)] = write(str(destination), contents)
    support = {}
    for dependency in sorted((archive / "scripts").glob("*.py")):
        if str(dependency) not in replacements:
            payload = dependency.read_bytes()
            if parallel_verification and dependency.name == "run_gb10_ats_probe.py":
                if payload != (ROOT / "scripts" / dependency.name).read_bytes():
                    raise ValueError("Las sondas ATS del controlador y de la vista difieren.")
                payload = render_qwen_probe(payload.decode(), substitute_once)
            support[str(dependency)] = write(str(Path("qwen-functional/scripts") / dependency.name), payload)
    independent = archive / "scripts/f53_independent_runtime.py"
    if str(independent) not in support:
        raise ValueError("Falta el auxiliar del runtime independiente de Qwen.")
    profile["sources"] = write("qwen-functional-sources.json", {module: sources[module] for module in modules})
    for refs in (scope["language_admission_sources"], scope["qwen_mlp_candidate"]["changed_sources"]):
        refs[:] = [replacements.get(ref["path"], ref) for ref in refs]

    worker = ROOT / "scripts/personal_review_worker.py"
    reviewer = reviewer_source(worker.read_text(), spatial=True, bounded_open=True, premise_control=True,
                               exterior_evidence=True, strict_review=True)
    compile(reviewer, worker.name, "exec")
    scope["personal_dq_observation_reviewer"] = write("functional-review-ledger.py", reviewer.encode())

    def rebind_qwen_file(filename, source):
        for old_path, successor in replacements.items():
            source = substitute_once(source, repr(old_path), repr(successor["path"]))
        if filename == "pgx_native_qwen_candidato.py":
            if parallel_verification:
                source = bind_qwen_worker(source, substitute_once)
            for module, ref in modules.items():
                if ref["sha256"] != sources[module]["sha256"]:
                    source = substitute_once(source, repr(ref["sha256"]), repr(sources[module]["sha256"]))
        else:
            source = substitute_once(source, repr(str(independent)), repr(support[str(independent)]["path"]))
        compile(source, filename, "exec")
        return source

    return rebind_qwen_file
