"""Continuación de desarrollo cuando el cotejo bilingüe carece de cobertura."""
from . import personal_text_confirmation as personal
from . import qwen_event_clauses as events
from . import qwen_grounded_clauses as grounded
from . import qwen_nominal_groups as groups
from . import qwen_observation_frames as frames
from . import qwen_spatial_predicates as spatial


POLICY = "qwen-development-coverage-warning-v1"
WARNABLE = {"UNVERIFIED", "HISTORY_UNVERIFIED"}


def _stop(reason, category):
    return {"decision": "terminal", "reason": reason, "category": category, "policy": POLICY}


def _parts(texts):
    return [literal for text in texts for _, _, literal in grounded.fragments(text)]


def _quotes(texts):
    return [next(s for s in match.groups() if s is not None)
            for text in texts for match in grounded._QUOTED.finditer(text)]


def _structure_mismatch(es, en):
    for parse in (frames.structure, spatial.structure, events.structure, groups.structure, grounded.parse):
        left, right = parse(es, "es"), parse(en, "en")
        if left is not None and right is not None:
            return left != right
    return False


def decide(strict, source, units, prior, active, assess_clause):
    """Un aviso solo permite incorporar unidades nativas nuevas con el historial intacto."""
    if strict.get("category") != "lack_of_coverage" or strict.get("decision") != "terminal":
        return strict
    if strict.get("reason") == "CORRECTION_UNVERIFIED":
        return _stop("UNRESOLVED_CORRECTION", "ambiguity")
    if strict.get("reason") not in WARNABLE or not units:
        return strict
    es, en = _parts([source]), _parts(units)
    if not es or len(es) != len(en):
        return _stop("SOURCE_UNIT_COUNT_MISMATCH", "structural_error")
    if _quotes(es) != _quotes(en):
        return _stop("QUOTED_LITERAL_MISMATCH", "semantic_error")
    conflict = frames.conflict(source, prior)
    if conflict:
        return conflict
    for s, t in zip(es, en, strict=True):
        local = assess_clause(s, [t], [], {}, source_bound=True)
        if local["decision"] == "admit":
            continue
        if local.get("category") != "lack_of_coverage" or local.get("reason") not in WARNABLE:
            return local
        if _structure_mismatch(s, t):
            return _stop("SEMANTIC_MISMATCH", "semantic_error")
        try:
            personal._check_known_constituents(s, t)
        except personal.blocks.BlockError:
            return _stop("SEMANTIC_MISMATCH", "semantic_error")
    for lang, current, previous in (("es", es, _parts(prior)), ("en", en, _parts(active.values()))):
        lexicon = grounded.lexicon
        if any(lexicon.v4.baseline.MARKER[lang].match(part) for part in current):
            return _stop("UNRESOLVED_CORRECTION", "ambiguity")
        past, _ = lexicon._parse(previous, lang)
        facts, _ = lexicon._parse(current, lang)
        if any(lexicon.v4._conflict(f, old) for f in facts for old in (past | facts)):
            return _stop("CONTRADICTION", "contradiction")
        rows = [{"structure": [[p.kind, *p.value] for p in structure]}
                for part in [*previous, *current] if (structure := grounded.parse(part, lang))]
        if grounded._conflicting_statements(rows):
            return _stop("CONTRADICTION", "contradiction")
    return {"decision": "continue_with_warning", "reason": strict["reason"], "category": "lack_of_coverage",
            "policy": POLICY, "warning": "SEMANTIC_COVERAGE_UNVERIFIED", "comparator": strict}
