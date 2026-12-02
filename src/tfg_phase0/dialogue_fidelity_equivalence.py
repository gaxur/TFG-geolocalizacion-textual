"""Equivalencias candidatas para la admisión bilingüe compartida."""

from collections import Counter
from dataclasses import asdict, replace
import re

from . import dialogue_fidelity_candidate as baseline


POLICY = "dialogue-propositional-admission-candidate-v4"
LATERAL = {
    "es": re.compile(r"(?P<base>.+) a (?:mano |mi )(?P<side>izquierda|derecha)"),
    "en": re.compile(r"(?P<base>.+) (?:on|to) my (?P<side>left|right)"),
}
SIDES = {"izquierda": "left", "derecha": "right", "left": "left", "right": "right"}
MOISTURE = {
    "es": {"húmedo": "wet", "húmeda": "wet", "húmedos": "wet", "húmedas": "wet",
           "seco": "dry", "seca": "dry", "secos": "dry", "secas": "dry"},
    "en": {"wet": "wet", "dry": "dry"},
}
EXISTENTIAL_CONTRACTION = re.compile(r"^there['’]s ")
UNRESOLVED = re.compile(r"\b(?:detrás de|delante de|junto a|a la (?:izquierda|derecha) de) (él|ella)$")
INTRODUCTION = re.compile(r"^(?:veo|hay|puedo ver) (un|una|el|la) ([\wáéíóúüñ]+)\b")


def _forms(language):
    forms = baseline._forms(language)
    words = ("adoquín", "adoquines") if language == "es" else ("cobblestone", "cobblestones")
    forms.update({word: ("cobblestone", bool(index)) for index, word in enumerate(words)})
    return forms


def _observation(clause, language, forms):
    fact = baseline.grammar._observation(clause, language, forms)
    if fact is None:
        return None
    return baseline._modality(baseline._object_number(fact, clause, forms), clause)


def _lateral(clause, language, forms):
    if (match := LATERAL[language].fullmatch(clause)) is None:
        return None
    base = match["base"]
    # La construcción egocéntrica expresa presencia. Los verbos de visión
    # conservan su propio predicado y una posición sin observador queda abierta.
    if language == "es":
        base = re.sub(r"^me quedan? ", "hay ", base)
    else:
        base = EXISTENTIAL_CONTRACTION.sub("there is ", base)
    fact = _observation(base, language, forms)
    if fact is not None and not fact.arguments[3]:
        return replace(fact, arguments=(*fact.arguments, "observer_side", SIDES[match["side"]]))
    return None


def _moisture(clause, language, forms):
    words = clause.split()
    adjectives = MOISTURE[language]
    # El atributo debe modificar directamente al referente. La gramática
    # original comprueba el resto de la cláusula, incluida su modalidad.
    if language == "es":
        positions = [len(words) - 1] if len(words) >= 3 and words[-2] in forms else []
    else:
        positions = [index for index in range(len(words) - 1) if words[index + 1] in forms]
    for index in positions:
        if words[index] in adjectives:
            base = " ".join(words[:index] + words[index + 1:])
            if (fact := _observation(base, language, forms)) is not None:
                return replace(fact, arguments=(*fact.arguments, "moisture", adjectives[words[index]]))
    return None


def _parse(texts, language):
    original, unknown = baseline._parse(texts, language)
    forms = _forms(language)
    facts, pending = list(original), []
    paraphrase = False
    for clause in unknown:
        fact = _lateral(clause, language, forms) or _moisture(clause, language, forms)
        if fact is not None:
            facts.append(fact)
            paraphrase |= fact.arguments[-2] == "observer_side"
        elif (fact := _observation(clause, language, forms)) is not None:
            facts.append(fact)
        else:
            pending.append(clause)
    return facts, pending, paraphrase


def _ambiguous(source, unknown):
    pronouns = {match[1] for clause in unknown if (match := UNRESOLVED.search(clause))}
    if not pronouns:
        return False
    possible = {"él": set(), "ella": set()}
    forms = _forms("es")
    for clause in (clause for text in source for clause in baseline._clauses(text, "es")):
        if (match := INTRODUCTION.match(clause)) and match[2] in forms:
            pronoun = "él" if match[1] in {"un", "el"} else "ella"
            possible[pronoun].add(forms[match[2]][0])
    return any(len(possible[pronoun]) > 1 for pronoun in pronouns)


def _terminal(reason, category, **details):
    return {"policy": POLICY, "decision": "terminal", "reason": reason, "category": category, **details}


def _verdict(result, paraphrase):
    reason = result.get("reason")
    categories = {"admit": "valid_paraphrase" if paraphrase else "faithful_translation",
                  "apply_correction": "explicit_correction", "keep_previous": "redundant_turn"}
    category = categories.get(result["decision"])
    if category is None:
        category = ("lack_of_coverage" if reason in {"UNVERIFIED", "HISTORY_UNVERIFIED", "CORRECTION_UNVERIFIED",
                                                     "DUPLICATE_OR_MIXED_TURN"} else "semantic_error")
    return {**result, "policy": POLICY, "category": category}


def assess(source, units, *, prior_sources=(), active_units=None):
    """Aplica la misma decisión offline a los literales del frontend y del factorial."""
    units, prior_sources = tuple(units), tuple(prior_sources)
    active_units = {} if active_units is None else active_units
    result = baseline.assess(source, units, prior_sources=prior_sources, active_units=active_units)
    paraphrase = any(re.search(pattern, text, re.I) for language, texts in (("es", (source,)), ("en", units))
                     for text in texts for pattern, _ in baseline.PARAPHRASES[language])
    if result.get("reason") != "UNVERIFIED":
        return _verdict(result, paraphrase)
    # La extensión nunca cambia un veredicto dentro de la cobertura anterior.
    if baseline.MARKER["es"].match(source) or any(baseline.MARKER["en"].match(unit) for unit in units):
        return _verdict(result, paraphrase)
    origin, unknown_source, lateral_source = _parse([source], "es")
    target, unknown_target, lateral_target = _parse(units, "en")
    old_es, unknown_history, _ = _parse(prior_sources, "es")
    old_en, unknown_active, _ = _parse(active_units.values(), "en")
    if _ambiguous([*prior_sources, source], unknown_source):
        return _terminal("AMBIGUOUS_REFERENCE", "ambiguity", unparsed_source=unknown_source)
    if not origin or unknown_source or unknown_target or unknown_history or unknown_active:
        return _terminal("UNVERIFIED", "lack_of_coverage", unparsed_source=unknown_source, unparsed_target=unknown_target)
    if Counter(old_es) != Counter(old_en):
        return _terminal("HISTORY_UNVERIFIED", "lack_of_coverage")
    for facts, previous in ((origin, old_es), (target, old_en)):
        if any(baseline._conflict(fact, other) for fact in facts for other in (*previous, *facts)):
            return _terminal("CONTRADICTION", "semantic_error")
    added, missing = Counter(target) - Counter(origin), Counter(origin) - Counter(target)
    if not Counter(origin) - Counter(old_en) and (not target or not (added or missing)):
        return _verdict({"decision": "keep_previous", "reason": "REDUNDANT_TURN"}, False)
    if added or missing:
        return _terminal("SEMANTIC_MISMATCH", "semantic_error", missing=[asdict(fact) for fact in missing.elements()],
                         added=[asdict(fact) for fact in added.elements()])
    if len(set(origin)) != len(origin) or set(origin) & set(old_en):
        return _terminal("DUPLICATE_OR_MIXED_TURN", "lack_of_coverage")
    return _verdict({"decision": "admit", "facts": [asdict(fact) for fact in origin]},
                    paraphrase or lateral_source or lateral_target)
