"""Políticas de admisión de observaciones para el MVP."""
from dataclasses import asdict, dataclass
import re


POLICY = "dialogue-plaza-observations-v1"

# Cada forma representa un referente, no una coincidencia de palabras de aprobación.
_ENTITIES = (
    ("trees", "árboles", "trees", r"árbol\w*|arbolado|vegetaci[oó]n|tree\w*|vegetation|foliage"),
    ("benches", "bancos", "benches", r"banco\w*|asiento\w*|bench\w*|seat\w*"),
    ("fountains", "fuentes", "fountains", r"fuente\w*|surtidor\w*|fountain\w*|water feature\w*"),
    ("lamps", "farolas", "street lamps", r"farol\w*|alumbrado|street\s*lamps?|lamp\w*|light\w*"),
)
_NUMBERS = {"dos": 2, "tres": 3, "cuatro": 4, "cinco": 5,
            "two": 2, "three": 3, "four": 4, "five": 5}
_SIZES = {"pequeños": "small", "pequeñas": "small", "medianos": "medium", "medianas": "medium",
          "grandes": "large", "small": "small", "medium-sized": "medium", "large": "large"}
_PREFIXES = {
    "es": {"hay": "present", "veo": "present", "no veo": "not_visible", "parece que hay": "uncertain"},
    "en": {"there are": "present", "i see": "present", "i cannot see": "not_visible",
           "there seem to be": "uncertain", "there appear to be": "uncertain"},
}


@dataclass(frozen=True)
class Observation:
    entity: str
    polarity: str
    count: int | None
    size: str | None
    scope: str = "plaza"


def _clauses(text):
    return [" ".join(part.casefold().split()) for part in re.split(r"[.\n]+", text) if part.strip()]


def _parse(clause, language):
    prefixes = _PREFIXES[language]
    prefix = "|".join(prefixes)
    number_es = r"(?:(dos|tres|cuatro|cinco) )?"
    number_en = r"(?:(two|three|four|five) )?"
    for entity, es, en, _ in _ENTITIES:
        if language == "es":
            pattern = rf"({prefix}) {number_es}{es}(?: (pequeñ[oa]s|median[oa]s|grandes))? en la plaza"
            match = re.fullmatch(pattern, clause)
        else:
            pattern = rf"({prefix}) {number_en}(?:(small|medium-sized|large) )?{en} in the plaza"
            match = re.fullmatch(pattern, clause)
        if match:
            verb, count, size = match.groups()
            return Observation(entity, prefixes[verb], _NUMBERS.get(count), _SIZES.get(size))
    return None


def _compatible(new, prior):
    return new.polarity == prior.polarity and all(
        a is None or b is None or a == b for a, b in ((new.count, prior.count), (new.size, prior.size))
    )


def assess(answer, units, prior_sources, active_units, questions):
    """Exige equivalencia en el fragmento completo y comprueba el contexto conocido."""
    source = [_parse(clause, "es") for clause in _clauses(answer)]
    target = [_parse(clause, "en") for text in units for clause in _clauses(text)]
    if not source or None in source or source != target or len({item.entity for item in source}) != len(source):
        return None
    scope_context = [*prior_sources, *active_units, *questions]
    if any(re.search(r"\b(?:otra plaza|otras plazas|dos plazas|varias plazas|other plaza|another plaza|"
                     r"two plazas|several plazas|other square|another square|two squares|several squares)\b",
                     text.casefold()) for text in scope_context):
        return None
    history = [
        (clause, _parse(clause, language))
        for texts, language in ((prior_sources, "es"), (active_units, "en"))
        for text in texts for clause in _clauses(text)
    ]
    if any(re.search(r"\b(?:nada|nothing|ning[uú]n[oa]s?|no hay|none|there (?:is|are) no|without|vac[ií][oa]s?|empty|despejad[oa]s?|clear)\b", clause)
           for clause, parsed in history if parsed is None):
        return None
    for new in source:
        alias = next(row[3] for row in _ENTITIES if row[0] == new.entity)
        relevant = [parsed for clause, parsed in history if re.search(rf"\b(?:{alias})\b", clause)]
        if any(prior is None or not _compatible(new, prior) for prior in relevant):
            return None
        if relevant:
            counts = {item.count for item in relevant if item.count is not None}
            sizes = {item.size for item in relevant if item.size is not None}
            if not ((new.count is not None and new.count not in counts)
                    or (new.size is not None and new.size not in sizes)):
                return None
    return [asdict(item) for item in source]


STRICT = "strict"
BOUNDED = "bounded"
GENERAL = "general"
MODES = {STRICT, BOUNDED, GENERAL}
GENERAL_POLICY = "dialogue-general-append-v1"

_CORRECTION = re.compile(
    r"\b(?:me (?:equivoqué|he equivocado|corrijo)|rectifico|correcci[oó]n|"
    r"en realidad|quise decir|donde dije|lo que dije antes|no .+? sino|"
    r"i was (?:wrong|mistaken)|i meant|correction|actually)\b", re.I,
)
_AMBIGUOUS = re.compile(
    r"^(?:(?:s[ií]|no)[.!]?$|(?:ese|esa|esos|esas|eso|esto|aquel(?:la|los|las)?|"
    r"all[ií]|ah[ií]|el otro|la otra|ambos|ambas|lo mismo|it|they|that one|"
    r"those|there,|both|the other|same)\b)|\b(?:no s[eé]|ni idea|no estoy segur[oa]|"
    r"i don.t know|not sure)\b", re.I,
)
_UNCERTAIN = {
    "es": r"\b(?:parece|parecen|quiz[aá]s?|tal vez|creo|puede que|podr[ií]a|"
          r"posiblemente|probablemente|aparentemente|es posible que)\b",
    "en": r"\b(?:seems?|appears?|may|might|could|possibly|probably|apparently|"
          r"perhaps|maybe|looks? like|i think|likely|possible)\b",
}
_NEGATION = {
    "es": r"\b(?:no|sin|ning[uú]n[oa]?s?|tampoco|ni)\b",
    "en": r"\b(?:no|not|without|neither|nor|never|none|cannot|[a-z]+n't)\b",
}
_POLARITY = (
    re.compile(r"^(?:(no) hay|(no) veo|hay|veo) (.+)$"),
    re.compile(r"^(?:there (?:is|are)( no)?|i (?:can see|see)|(i can(?:not|'t) see)) (.+)$"),
    re.compile(r"^(.+?) (no )?(está|están|es|son|tiene|tienen) (.+)$"),
    re.compile(r"^(.+?) (is|are|has|have|does|do)( not)? (.+)$"),
)


def _polarity(clause):
    for index, pattern in enumerate(_POLARITY):
        match = pattern.fullmatch(clause)
        if match:
            if index < 2:
                negative_presence, negative_visibility, subject = match.groups()
                scope = "visibility" if negative_visibility or clause.startswith(("veo ", "i ")) else "presence"
                return (scope, subject), bool(negative_presence or negative_visibility)
            if index == 2:
                subject, negative, verb, value = match.groups()
            else:
                subject, verb, negative, value = match.groups()
            return (verb, subject, value), bool(negative)
    return None


def _conflicts(current, prior, language):
    previous = [fact for clause in prior if (fact := _polarity(clause)) is not None]
    previous.extend(fact for clause in current if (fact := _polarity(clause)) is not None)
    facts = [item for clause in prior + current if (item := _parse(clause, language)) is not None]
    for clause in current:
        fact = _polarity(clause)
        if fact and (fact[0], not fact[1]) in previous:
            return True
        observation = _parse(clause, language)
        if observation and any(
            item.entity == observation.entity and item.scope == observation.scope
            and not _compatible(observation, item) for item in facts
        ):
            return True
    return False


def general_checks(answer, units, prior_sources, active_units):
    """Devuelve señales conservadoras, sin inferir semántica entre idiomas."""
    source = _clauses(answer)
    target = [clause for unit in units for clause in _clauses(unit)]
    if any(_CORRECTION.search(clause) for clause in source):
        return "explicit_correction", "literal_correction_marker"
    if _conflicts(source, [clause for text in prior_sources for clause in _clauses(text)], "es") or _conflicts(
        target, [clause for text in active_units for clause in _clauses(text)], "en"
    ):
        return "detected_conflict", "incompatible_patterns"
    if not target:
        return "human_review", "empty_output_unverified"
    if any("?" in clause or _AMBIGUOUS.search(clause) for clause in source) or any(
        _AMBIGUOUS.search(clause) for clause in target
    ):
        return "human_review", "ambiguous_reference_or_answer"
    for label, patterns in (("uncertainty", _UNCERTAIN), ("negation", _NEGATION)):
        source_marker = any(re.search(patterns["es"], clause) for clause in source)
        target_marker = any(re.search(patterns["en"], clause) for clause in target)
        if source_marker != target_marker:
            return "human_review", f"{label}_marker_mismatch"
    return "admitted", None
