"""Afirmaciones literales de posición admitidas por el piloto OSM."""

import re

SOURCE = "deterministic-observer-es/v1"
AREA_TAGS = {
    "plaza": ("square", ("place", "square")),
    "parque": ("park", ("leisure", "park")),
    "jardín": ("park", ("leisure", "garden")),
}

_SUBJECT = r"(?:yo\s+)?(?:estoy(?:\s+situad[oa])?|me\s+encuentro|me\s+sitúo)"
_LOCATION = r"(?P<position>cerca\s+de|dentro\s+de|en\s+el\s+interior\s+de|en)"
_NOUN = r"(?P<entity>una\s+plaza|un\s+(?:parque|jardín))"
_MODIFIER = r"(?:pequeñ[oa]|grande|ampli[oa]|pavimentad[oa]|peatonal|abiert[oa]|cerrad[oa]|cercad[oa])"
_MATERIAL = r"(?:piedra|ladrillo|adoquines?|losas(?:\s+de\s+piedra)?)(?:\s+(?:clar[oa]s?|oscur[oa]s?))?"
# Los modificadores se cierran antes de aceptar la afirmación. Así, una alternativa,
# una subordinada locativa o un segundo referente nunca quedan absorbidos como texto libre.
_CLAUSE = re.compile(
    rf"{_SUBJECT}\s+{_LOCATION}\s+{_NOUN}"
    rf"(?:\s+{_MODIFIER}(?:\s+y\s+{_MODIFIER})?)?(?:\s+con\s+{_MATERIAL})?",
    re.IGNORECASE,
)
_SENTENCE = re.compile(r"(?:^|(?<=\.))\s*([^.!?\n]+)(?=\.|$)")
_NEGATION = re.compile(r"\b(?:no|sin|nunca|ningun[oa]|tampoco|ni)\b", re.IGNORECASE)
_UNCERTAINTY = re.compile(r"\b(?:creo|parece|quizá(?:s)?|tal vez|podría|supongo|puede que)\b", re.IGNORECASE)
_REVISION = re.compile(
    r"\b(?:corrijo|rectifico|quise decir|en realidad|me equivoqué|antes dije|"
    r"hipótesis|supongamos|imaginemos|ejemplo|cita textual)\b", re.IGNORECASE,
)
_CORRECTION = re.compile(
    r"\b(?:no|sí|tampoco|allí|ahí|fuera|salí|esa|ese|ella|dentro|cerca|ahora|"
    r"llegué|volví|moví|cambié|estaba|estoy|encuentro|plaza|parque|jardín)\b", re.IGNORECASE,
)
_BARE_UNCERTAINTY = re.compile(r"(?:no puedo confirmarlo|no lo sé)\.?", re.IGNORECASE)
_VISIBLE_DETAIL_QUESTION = re.compile(
    r"¿(?:qué (?:hay en el (?:centro|borde) de (?:la plaza|el parque|el jardín)"
    r"|tipo de (?:vegetación|pavimento|mobiliario urbano|edificio) "
    r"se (?:ve|puede ver|observa) en (?:la plaza|el parque|el jardín))"
    r"|(?:cuántas plantas tiene|cómo es la forma de) la torre(?: con un reloj)? en (?:la plaza|el parque|el jardín))\?",
    re.IGNORECASE,
)


def observer_clause(text):
    """Analiza una oración afirmativa y cerrada con un área inequívoca."""
    return _CLAUSE.fullmatch(text.strip())


def original_observer_clause(original, answers, *, questions=None):
    if any(mark in original for mark in ('"', "'", '«', '»', '“', '”', '‘', '’', '?', '\n')):
        return None
    if any(pattern.search(original) for pattern in (_NEGATION, _UNCERTAINTY, _REVISION)):
        return None
    for index, answer in enumerate(answers):
        if not any(pattern.search(answer) for pattern in (_CORRECTION, _UNCERTAINTY, _REVISION)):
            continue
        if (questions is None or len(questions) != len(answers)
                or not _BARE_UNCERTAINTY.fullmatch(answer.strip())
                or not _VISIBLE_DETAIL_QUESTION.fullmatch(questions[index].strip())):
            return None
    matches = [match for sentence in _SENTENCE.finditer(original)
               if (match := observer_clause(sentence[1])) is not None]
    if len(matches) != 1:
        return None
    match, = matches
    # Una segunda localización del observador que queda fuera de la gramática
    # puede cambiar el sentido del primer hecho. Se conserva la abstención.
    if len(re.findall(rf"\b{_SUBJECT}\b", original, re.IGNORECASE)) != 1:
        return None
    return match
