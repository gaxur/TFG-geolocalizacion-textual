"""Conserva el poseedor, la propiedad predicada, la deixis y los modificadores de grado."""
from dataclasses import dataclass
from functools import lru_cache
import re

from . import dialogue_observer_position as observer
from . import qwen_grounded_clauses as clauses
from . import qwen_nominal_groups as groups


DETERMINERS = {
    "es": {"este": ("proximal", False), "esta": ("proximal", False), "estos": ("proximal", True),
           "estas": ("proximal", True), "ese": ("distal", False), "esa": ("distal", False),
           "esos": ("distal", True), "esas": ("distal", True), "mi": ("my", False), "mis": ("my", True)},
    "en": {"this": ("proximal", False), "these": ("proximal", True), "that": ("distal", False),
           "those": ("distal", True), "my": ("my", None)},
}
FORMS = {
    "es": re.compile(r"(.+?) (no )?(es|son|está|están|tiene|tienen) (.+)"),
    "en": re.compile(r"(.+?) (is|are|has|have|does not have|do not have) (.+)"),
}
GRADABLE = {"size", "width", "height", "tone"}
INTRINSIC = GRADABLE | {"color", "direction", "shape", "material"}
STATE = {
    "es": {"abierto":"open", "abierta":"open", "abiertos":"open", "abiertas":"open",
           "cerrado":"closed", "cerrada":"closed", "cerrados":"closed", "cerradas":"closed"},
    "en": {"open":"open", "closed":"closed"},
}


def _nominal(text, lang):
    first, sep, body = text.partition(" ")
    marker = DETERMINERS[lang].get(first)
    if not marker:
        return groups._head(text, lang)
    base = groups._head(body, lang) if sep else None
    if not base or base.value[2] is not None:
        return None
    anchor, plural = marker
    if plural is not None and base.value[1] != plural:
        return None
    return clauses.Symbol("entity", (*base.value[:2], anchor, base.value[3]))


def _nominal_pattern(entity, initial):
    anchor = entity.value[2]
    if anchor not in {"proximal", "distal", "my"}:
        return groups._entity_pattern(entity, initial=initial)
    bare = clauses.Symbol("entity", (*entity.value[:2], None, entity.value[3]))
    phrase = groups._entity_pattern(bare)
    if not phrase:
        return None
    word = {"proximal": ("this","these"), "distal": ("that","those"), "my": ("my","my")}[anchor][int(entity.value[1])]
    return (word.capitalize() if initial else word) + " " + phrase


@lru_cache(maxsize=2)
def _materials(lang):
    values = dict(observer.PAVING_MATERIALS[lang])
    # La tabla general incluye realizaciones adjetivales. Aquí solo entran los
    # nombres de material que siguen literalmente a «de» o «made of».
    for kind, value, spanish, _ in clauses.PROPERTIES:
        if kind == "material":
            for phrase in spanish.split("|"):
                if phrase.startswith("de "):
                    values[phrase[3:] if lang == "es" else value] = value
    return values


def _property(tail, lang, transient):
    prefix = "muy " if lang == "es" else "very "
    degree = tail.startswith(prefix)
    bare = tail[len(prefix):] if degree else tail
    if bare in STATE[lang]:
        if degree or lang == "es" and not transient:
            return None
        return clauses.Symbol("attribute", ("state", STATE[lang][bare])), False
    if transient:
        return None
    material_prefix = "de " if lang == "es" else "made of "
    if bare.startswith(material_prefix):
        value = _materials(lang).get(bare[len(material_prefix):])
        if value and not degree:
            return clauses.Symbol("attribute", ("material", value)), False
    attr = groups._vocabulary(lang)[0].get(clauses._words(bare))
    if not attr or attr.kind != "attribute" or attr.value[0] not in INTRINSIC or degree and attr.value[0] not in GRADABLE:
        return None
    return attr, degree


@dataclass(frozen=True)
class Predication:
    subject: clauses.Symbol
    complement: clauses.Symbol
    has: bool
    negative: bool
    possible: bool
    intensive: bool

    def symbols(self):
        semantic = [clauses._op("possession" if self.has else "predicated_property"), self.subject, self.complement]
        if self.intensive:
            semantic.append(clauses._op("very"))
        if self.negative:
            semantic.insert(0, clauses._op("negated"))
        if self.possible:
            semantic.insert(0, clauses._op("possible"))
        return tuple(semantic)


def parse(literal, lang):
    text = literal.strip().removesuffix(".").removesuffix(";").casefold()
    if not text or len(text) > 1600 or (lang == "es" and clauses.lexicon._open_senses(text)):
        return None
    prefixes = ("quizá ", "quizás ", "tal vez ") if lang == "es" else ("perhaps ", "maybe ")
    marker = next((p for p in prefixes if text.startswith(p)), "")
    text = text[len(marker):]
    if lang == "en":
        text = re.sub(r"\b(is|are|does|do)n['’]t\b", r"\1 not", text)
    match = FORMS[lang].fullmatch(text)
    if not match:
        return None
    if lang == "es":
        subject, negative, verb, tail = match.groups()
        neg = bool(negative)
        plural = verb in {"son", "están", "tienen"}
        has = verb in {"tiene","tienen"}
    else:
        subject, verb, tail = match.groups()
        plural = verb in {"are","have","do not have"}
        has = verb.endswith(("has","have"))
        neg = " not " in verb or (not has and tail.startswith("not "))
        if not has and neg:
            tail = tail[4:]
    noun = _nominal(subject, lang)
    if not noun or noun.value[1] != plural:
        return None
    if has:
        obj = _nominal(tail, lang)
        return Predication(noun, obj, True, neg, bool(marker), False) if obj else None
    found = _property(tail, lang, verb in {"está","están"})
    return Predication(noun, found[0], False, neg, bool(marker), found[1]) if found else None


def english_pattern(event):
    subject = _nominal_pattern(event.subject, initial=not event.possible)
    if not subject:
        return None
    plural = event.subject.value[1]
    if event.has:
        value = _nominal_pattern(event.complement, initial=False)
        verb = ("do not have" if plural else "does not have") if event.negative else ("have" if plural else "has")
    else:
        kind, adjective = event.complement.value
        if kind == "material" and adjective in _materials("en"):
            value = "made of " + re.escape(adjective)
        elif kind == "state":
            value = adjective
        else:
            words = groups._english_forms().get(event.complement, ())
            value = groups._alternatives(map(re.escape, words)) if words else None
        verb = ("are" if plural else "is") + (" not" if event.negative else "")
    if not value:
        return None
    return ("Perhaps " if event.possible else "") + subject + " " + verb + (" very " if event.intensive else " ") + value + r"\."
