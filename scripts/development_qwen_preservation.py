"""Instrumenta el perfil privado antes de sellarlo. No altera el perfil de referencia."""
from pathlib import Path


def bind(mirror, replace):
    base = Path(mirror) / "src/tfg_phase0"
    blocks = base / "dialogue_text_blocks.py"
    marker = '    return {**grounding, "variant": CARTOGRAPHIC, "task": "translate_en_cartographic",'
    source = replace(blocks.read_text(), marker, '''    if (version in OBSERVATION_VERSIONS and "observation_frames" not in grounding
            and "observation_action" not in grounding and not any(placeholders.values())):
        from .qwen_literal_preservation import reinforce
        prompt = reinforce(prompt, sources[0]["source"])
''' + marker)
    compile(source, str(blocks), "exec")
    blocks.write_text(source)
    comparator = base / "qwen_retrieval_continuity.py"
    marker = '    category, reason = observed.get("category"), observed.get("reason")'
    source = replace(comparator.read_text(), marker, '''    from .qwen_literal_preservation import annotate
    observed = annotate(observed, source, units)
''' + marker)
    compile(source, str(comparator), "exec")
    comparator.write_text(source)
    normalizer = base / "qwen_cartographic_normalization.py"
    source = normalizer.read_text()
    # El controlador personal ya reconoce abstenciones adicionales de desarrollo.
    current = (Path(__file__).resolve().parents[1] / "src/tfg_phase0" / normalizer.name).read_text()
    first, last = "UNINFORMATIVE_ANSWER = ", "SQUARE_SURFACE_QUESTION = "
    source = replace(source, source[source.index(first):source.index(last)],
                     current[current.index(first):current.index(last)])
    source = replace(source, "no puedo confirmarlo|no puedo comprobarlo",
                     "no puedo confirmarlo|no puedo comprobarlo|no puedo ver(?:lo|la)")
    source = replace(source, "(?:tell|distinguish (?:it|that detail)",
                     "(?:tell|see it|distinguish (?:it|that detail)")
    compile(source, str(normalizer), "exec")
    normalizer.write_text(source)
    supervisor = Path(mirror) / "scripts/qwen_gb10_supervised_text.py"
    source = replace(supervisor.read_text(), "        modules = (personal_text_confirmation, qwen_coverage_policy,",
                     "        from src.tfg_phase0 import qwen_literal_preservation\n"
                     "        modules = (qwen_literal_preservation, personal_text_confirmation, qwen_coverage_policy,")
    compile(source, str(supervisor), "exec")
    supervisor.write_text(source)
