"""Trayectos físicos en presente con sujeto, sentido, origen y destino independientes."""
from dataclasses import dataclass
from functools import lru_cache
import re

from . import qwen_grounded_clauses as clauses
from . import qwen_nominal_groups as groups


# Estos nombres solo se interpretan con sentido físico dentro del marco del trayecto.
TERMS = (
    ("ramp", ("rampa", "rampas"), ("ramp", "ramps")),
    ("staircase", ("escalera", "escaleras"), ("staircase", "staircases")),
    ("path", ("camino", "caminos"), ("path", "paths")),
    ("market", ("mercado", "mercados"), ("market", "markets")),
    ("river", ("río", "ríos"), ("river", "rivers")),
    ("station", ("estación", "estaciones"), ("station", "stations")),
)
WAYS = {"ramp", "staircase", "path", "street", "bridge", "sidewalk", "roadway", "avenue", "tunnel", "bike_lane"}
# El presente y el número del verbo se verifican antes de asignar el sujeto.
VERBS = {
    "up": (("sube", "suben"), ("ascends", "ascend")),
    "down": (("baja", "bajan"), ("descends", "descend")),
    "reach": (("llega", "llegan"), ("reaches", "reach")),
}
DEPARTURE = {"es": " desde ", "en": " from "}
ARRIVAL = {"es": " hasta ", "en": " to "}


@lru_cache(maxsize=2)
def _vocabulary(lang):
    forms = groups._vocabulary(lang)[0].copy()
    for head, spanish, english in TERMS:
        for plural, surface in enumerate(spanish if lang == "es" else english):
            forms[clauses._words(surface)] = clauses.Symbol("noun", (head, bool(plural)))
    return forms, max(map(len, forms))


@lru_cache(maxsize=1)
def _english_forms():
    mapped = {}
    for words, symbol in _vocabulary("en")[0].items():
        mapped.setdefault(symbol, []).append(" ".join(words))
    return mapped


def _nominal(text, lang):
    return groups._head(text, lang, vocabulary=_vocabulary(lang))


def _landmark(text, lang):
    from . import qwen_observation_frames as frames

    head = _nominal(text, lang)
    if head:
        return (head,)
    # «La puerta del mercado» fija la parte y su poseedor físico. Un genitivo
    # ambiguo o un segundo complemento dejan el trayecto sin acreditar.
    sep = " de " if lang == "es" else " of "
    pieces = text.split(sep)
    if len(pieces) != 2:
        return None
    part, owner = (_nominal(piece, lang) for piece in pieces)
    if not part or not owner or part.value[0] not in frames.PHYSICAL_PARTS:
        return None
    if owner.value[0] not in frames.PHYSICAL_OWNERS | {"market", "station"}:
        return None
    return part, clauses._op("of"), owner


@dataclass(frozen=True)
class PathEvent:
    subject: clauses.Symbol
    motion: str
    start: tuple
    end: tuple
    possible: bool
    negative: bool

    def symbols(self):
        polarity = [clauses._op("negated")] if self.negative else []
        certainty = [clauses._op("possible")] if self.possible else []
        return tuple([*certainty, *polarity, clauses._op("path_" + self.motion), self.subject,
                      clauses._op("origin"), *self.start, clauses._op("endpoint"), *self.end])


def parse(literal, lang):
    text = literal.strip().removesuffix(".").removesuffix(";").casefold()
    if not text or len(text) > 1600 or (lang == "es" and clauses.lexicon._open_senses(text)):
        return None
    if lang == "es":
        text = re.sub(r"\bdel\b", "de el", text)
    prefixes = ("quizá ", "quizás ", "tal vez ") if lang == "es" else ("perhaps ", "maybe ")
    marker = next((p for p in prefixes if text.startswith(p)), "")
    body = text[len(marker):]
    if lang == "es":
        match = re.fullmatch(r"(.+?) (no )?(sube|suben|baja|bajan|llega|llegan) (.+)", body)
    else:
        match = re.fullmatch(r"(.+?) ((?:does|do) not )?(ascends?|descends?|reaches|reach) (.+)", body)
    if not match:
        return None
    noun, neg, finite, tail = match.groups()
    who = _nominal(noun, lang)
    if not who or who.value[0] not in WAYS:
        return None
    plural = who.value[1]
    if lang == "en" and neg and neg != ("do not " if plural else "does not "):
        return None
    motion = next((key for key, verbs in VERBS.items()
                   if finite == verbs[0 if lang == "es" else 1][int(plural or bool(neg and lang == "en"))]), None)
    if not motion:
        return None
    origin = ()
    if motion == "reach":
        if lang == "es":
            if not tail.startswith("hasta "):
                return None
            tail = tail[len("hasta "):]
    else:
        # Tanto el origen como el destino deben estar expresos en los dos idiomas.
        departure = DEPARTURE[lang].strip() + " "
        if not tail.startswith(departure):
            return None
        bounds = tail[len(departure):].split(ARRIVAL[lang])
        if len(bounds) != 2:
            return None
        origin = _landmark(bounds[0], lang)
        if not origin:
            return None
        tail = bounds[1]
    end = _landmark(tail, lang)
    return PathEvent(who, motion, origin, end, bool(marker), bool(neg)) if end else None


def english_pattern(event):
    vocabulary = _english_forms()
    subject = groups._entity_pattern(event.subject, initial=not event.possible, vocabulary=vocabulary)
    if not subject:
        return None

    def landmark(parts):
        forms = []
        for term in parts:
            surface = "of" if term == clauses._op("of") else groups._entity_pattern(term, vocabulary=vocabulary)
            if not surface:
                return None
            forms.append(surface)
        return " ".join(forms)

    start = landmark(event.start)
    end = landmark(event.end)
    if not end or event.start and not start:
        return None
    plural = event.subject.value[1]
    neg = (" do not " if plural else " does not ") if event.negative else " "
    verb = VERBS[event.motion][1][int(plural or event.negative)]
    path = " from " + start + " to " if start else " "
    return ("Perhaps " if event.possible else "") + subject + neg + verb + path + end + r"\."
