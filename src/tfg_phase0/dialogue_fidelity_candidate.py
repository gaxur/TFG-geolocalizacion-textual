"""Admisión offline basada en proposiciones y sin intervención obligatoria."""

from collections import Counter
from dataclasses import asdict
import re
import unicodedata

from . import dialogue_general_admission_candidate as grammar
from .dialogue_propositions import Proposition, _conflict


POLICY = "dialogue-propositional-admission-candidate-v3"
ENTITIES = (
    ("building", "edificio edificios", "building buildings"),
    ("gate", "portón portones", "gate gates"),
    ("path", "sendero senderos", "path paths"),
    ("pond", "estanque estanques", "pond ponds"),
    ("fountain", "fuente fuentes", "fountain fountains"),
    ("pavilion", "pabellón pabellones", "pavilion pavilions"),
    ("street", "calle calles", "street streets"),
    ("lamp", "farola farolas", "lamp lamps"),
    ("balcony", "balcón balcones", "balcony balconies"),
    ("wall", "muro muros", "wall walls"),
)
MARKER = {
    "es": re.compile(r"^(?:corrijo|rectifico|me equivoqué)[.:,]\s*", re.I),
    "en": re.compile(r"^(?:correction|i was mistaken|i was wrong)[.:,]\s*", re.I),
}
PARAPHRASES = {
    "es": ((r"^desde aquí,? ", ""),
           (r"^no distingo ", "no veo "),
           (r"^no (?:sé|estoy segur[oa] de) si hay ", "no puedo confirmar si hay "),
           (r"^tal vez hay ", "quizá hay ")),
    "en": ((r"^from here,? ", ""),
           (r"^i (?:do not|don't) see ", "i cannot see "),
           (r"^(?:i am not|i'm not) sure (?:whether|if) there (is|are) ", r"i cannot confirm whether there \1 "),
           (r"^there is no (.+) visible$", r"i cannot see a \1"),
           (r"^there are no (.+) visible$", r"i cannot see \1")),
}


def _forms(language):
    forms = grammar._entity_forms(language)
    index = 1 if language == "es" else 2
    forms.update({form: (row[0], bool(plural)) for row in ENTITIES for plural, form in enumerate(row[index].split())})
    return forms


def _clauses(text, language):
    text = unicodedata.normalize("NFC", text.casefold())
    joiner = (r"\s+y (?=(?:veo|hay|no veo|no hay) )" if language == "es"
              else r"\s+and (?=(?:i see|i can|there is|there are) )")
    for raw in re.split(r"[.\n;]+|,?" + joiner, text):
        clause = " ".join(raw.split())
        if not clause:
            continue
        for pattern, replacement in PARAPHRASES[language]:
            clause = re.sub(pattern, replacement, clause)
        yield clause


def _object_number(fact, clause, forms):
    if fact.quantity is not None or fact.predicate not in {"existence", "visibility"}:
        return fact
    entity, referent, *rest = fact.arguments
    noun = next(word for word in clause.split() if word in forms and forms[word][0] == entity)
    return Proposition(fact.predicate, (entity, referent, *rest, "plural" if forms[noun][1] else "singular"),
                       fact.modality, fact.negated, fact.quantity)


def _modality(fact, clause):
    if fact.modality != "uncertain":
        return fact
    apparent = clause.startswith("parece que ") or bool(re.match(r"there (?:seems?|appears?) to be ", clause))
    return Proposition(fact.predicate, fact.arguments, "apparent" if apparent else "possible",
                       fact.negated, fact.quantity)


def _associated(clause, language, forms):
    joiner = " con " if language == "es" else " with "
    head, sep, tail = clause.partition(joiner)
    if not sep:
        return ()
    base = grammar._observation(head, language, forms)
    prefix = "hay " if language == "es" else "there are "
    attribute = grammar._observation(prefix + tail, language, forms)
    if (base is None or attribute is None or base.negated or base.modality != "asserted"
            or base.arguments[-1] or attribute.arguments[-1]):
        return ()
    subject = _object_number(base, head, forms)
    obj = _object_number(attribute, tail, forms)
    # El objeto asociado no constituye por sí solo evidencia de observación independiente.
    relationship = Proposition("associated_with", (*subject.arguments, subject.quantity or "", *obj.arguments),
                               quantity=obj.quantity)
    return subject, relationship


def _part_relation(clause, language, forms):
    noun = "|".join(forms)
    article = grammar.DEFINITE[language]
    if language == "es":
        clause = re.sub(r"\bdel\b", "de el", clause)
        verb = r"(?P<no>no )?forman? parte de"
    else:
        verb = r"(?:is|are) (?P<no>not )?part of"
    match = re.fullmatch(rf"{article}(?P<part>{noun}) {verb} {article}(?P<whole>{noun})", clause)
    if match is None:
        return None
    arguments = tuple(f"{entity}:{'plural' if plural else 'singular'}"
                      for entity, plural in (forms[match["part"]], forms[match["whole"]]))
    return Proposition("part_of", arguments, negated=bool(match["no"]))


def _parse(texts, language):
    forms = _forms(language)
    facts, unknown = [], []
    for text in texts:
        for clause in _clauses(text, language):
            spatial = re.sub(r"\bal\b", "a el", clause) if language == "es" else clause
            known = (grammar._observation(clause, language, forms) or grammar._relation(spatial, language, forms)
                     or _part_relation(clause, language, forms))
            if known is not None:
                facts.append(_modality(_object_number(known, clause, forms), clause))
                continue
            compound = _associated(clause, language, forms)
            if compound:
                facts.extend(compound)
            else:
                unknown.append(clause)
    return facts, unknown


def _terminal(reason, **evidence):
    return {"policy": POLICY, "decision": "terminal", "reason": reason, **evidence}


def _correction(source, target, active):
    if len(source) != 1 or source != target or source[0].quantity is None:
        return _terminal("CORRECTION_UNVERIFIED")
    new, = source
    matches = [uid for uid, facts in active.items() if len(facts) == 1 and _conflict(new, facts[0])
               and facts[0].quantity is not None and facts[0].negated == new.negated]
    if len(matches) != 1 or any(new in facts for facts in active.values()):
        return _terminal("CORRECTION_UNVERIFIED")
    return {"policy": POLICY, "decision": "apply_correction", "replace": matches, "fact": asdict(new)}


def assess(source, units, *, prior_sources=(), active_units=None):
    """Compara solo literales y hechos activos con sus IDs. El resultado no ejecuta acciones."""
    active_units = {} if active_units is None else active_units
    units = tuple(units)
    correction = bool(MARKER["es"].match(source))
    target_has_marker = any(MARKER["en"].match(text) for text in units)
    origin, unknown_source = _parse([MARKER["es"].sub("", source, count=1)], "es")
    target, unknown_target = _parse([MARKER["en"].sub("", text, count=1) for text in units], "en")
    old_es, unknown_history = _parse(prior_sources, "es")
    active = {uid: _parse([text], "en") for uid, text in active_units.items()}
    if not origin or unknown_source or unknown_target or unknown_history or any(rest for _, rest in active.values()):
        return _terminal("UNVERIFIED", unparsed_source=unknown_source, unparsed_target=unknown_target)
    previous = {uid: facts for uid, (facts, _) in active.items()}
    old_en = [fact for facts in previous.values() for fact in facts]
    if Counter(old_es) != Counter(old_en):
        return _terminal("HISTORY_UNVERIFIED")
    if target_has_marker and not correction:
        return _terminal("SEMANTIC_MISMATCH")
    if correction:
        if not target_has_marker:
            return _terminal("CORRECTION_UNVERIFIED")
        return _correction(origin, target, previous)
    for new, old in ((origin, old_es), (target, old_en)):
        if any(_conflict(fact, earlier) for fact in new for earlier in (*old, *new)):
            return _terminal("CONTRADICTION")
    already_covered = not (Counter(origin) - Counter(old_en))
    if already_covered and (not target or Counter(target) == Counter(origin)):
        return {"policy": POLICY, "decision": "keep_previous", "reason": "REDUNDANT_TURN"}
    missing, added = Counter(origin) - Counter(target), Counter(target) - Counter(origin)
    if missing or added:
        return _terminal("SEMANTIC_MISMATCH", missing=[asdict(fact) for fact in missing.elements()],
                         added=[asdict(fact) for fact in added.elements()])
    if len(set(origin)) != len(origin) or set(origin) & set(old_en):
        return _terminal("DUPLICATE_OR_MIXED_TURN")
    return {"policy": POLICY, "decision": "admit", "facts": [asdict(fact) for fact in origin]}
