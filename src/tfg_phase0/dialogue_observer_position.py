"""Construcciones bilingües acotadas de posición y soporte."""

from dataclasses import replace
import re

from . import dialogue_fidelity_candidate as baseline


ENTITIES = (
    ("area", ("área", "áreas", "espacio", "espacios"), ("area", "areas", "space", "spaces")),
    ("cross", ("cruz", "cruces"), ("cross", "crosses")),
    ("pedestal", ("pedestal", "pedestales"), ("pedestal", "pedestals")),
)
LOCATION = {
    "es": re.compile(r"(?:yo )?(?P<negative>no )?(?:estoy|me encuentro) en (?P<place>.+)"),
    "en": re.compile(r"(?:i am|i['’]m)(?P<negative> not)? (?:located )?in (?P<place>.+)"),
}
BELOW = {
    "es": re.compile(r"(?:yo )?(?P<negative>no )?(?:estoy|me encuentro) (?:bajo|debajo de) (?P<place>.+)"),
    "en": re.compile(r"(?:i am|i['’]m)(?P<negative> not)? (?:located )?(?:under|beneath) (?P<place>.+)"),
}
SURFACE = {
    "es": re.compile(r"(?P<place>.+) (?P<surface>pavimentad[oa]s?|sin pavimentar)"),
    "en": re.compile(r"(?P<det>(?:a|an|the) )?(?P<surface>paved|unpaved) (?P<place>.+)"),
}
ORIENTATION = {
    "es": re.compile(r"(?P<direction>delante|detrás)(?: de mí)?,? (?P<body>.+)"),
    "en": re.compile(r"(?P<direction>in front of me|behind me),? (?P<body>.+)"),
}
EN_ORIENTATION_SUFFIX = re.compile(r"(?P<body>.+) (?P<direction>in front of me|behind me)")
EN_PRESENTATION_IN_PLACE = re.compile(r"(?P<entity>.+?) (?:stands?|rises?)(?P<rest> (?:on|atop) .+)?")
DIRECTION = {"delante": "front", "in front of me": "front", "detrás": "back", "behind me": "back"}
PRESENTATION = {
    "es": re.compile(r"^(?:se alza(?:n)?|se levanta(?:n)?|se erige(?:n)?) "),
    "en": re.compile(r"^(?:stands?|rises?) "),
}
SUPPORT = {
    "es": re.compile(r"(?P<figure>.+?) (?:sobre|encima de) (?P<base>.+)"),
    "en": re.compile(r"(?P<figure>.+?) (?:on|atop) (?P<base>.+)"),
}
EXISTENTIAL = {"es": "hay ", "en": "there is "}

PAVED_PLACEMENT = {
    "es": re.compile(r"(?P<subject>.+?) (?P<negative>no )?(?:se encuentra|está) en "
                     r"(?:un |una )(?P<site>ensanchamiento|área|espacio) con pavimento de (?P<material>\w+)"),
    "en": re.compile(r"(?P<subject>.+?) is (?P<negative>not )?(?:located )?(?:in|on) "
                     r"(?:a |an )(?P<material>\w+)[- ]paved (?P<site>expansion|widening|widened area|area|space)"),
}
PAVED_SITES = {
    "es": {"ensanchamiento": "widening", "área": "area", "espacio": "area"},
    "en": {"expansion": "widening", "widening": "widening", "widened area": "widening",
           "area": "area", "space": "area"},
}
PAVING_MATERIALS = {
    "es": {"piedra": "stone", "ladrillo": "brick", "hormigón": "concrete", "asfalto": "asphalt"},
    "en": {name: name for name in ("stone", "brick", "concrete", "asphalt")},
}


def forms_for(language):
    index = 1 if language == "es" else 2
    return {word: (row[0], bool(number % 2))
            for row in ENTITIES for number, word in enumerate(row[index])}


def _entity(text, language, forms):
    clause = EXISTENTIAL[language] + text
    fact = baseline.grammar._observation(clause, language, forms)
    if fact is None or fact.arguments[3]:
        return None
    return baseline._object_number(fact, clause, forms)


def _location(clause, language, forms):
    match = LOCATION[language].fullmatch(clause)
    if match is None:
        return None
    place, surface = match["place"], ""
    if attribute := SURFACE[language].fullmatch(place):
        place = (attribute.groupdict().get("det") or "") + attribute["place"]
        surface = "unpaved" if attribute["surface"] in {"unpaved", "sin pavimentar"} else "paved"
    if fact := _entity(place, language, forms):
        return replace(fact, predicate="observer_in", negated=bool(match["negative"]),
                       arguments=(*fact.arguments, surface))
    return None


def _oriented(clause, language, forms):
    match = ORIENTATION[language].fullmatch(clause)
    if match is None and language == "en":
        match = EN_ORIENTATION_SUFFIX.fullmatch(clause)
    if match is None:
        return None
    body = PRESENTATION[language].sub(EXISTENTIAL[language], match["body"])
    if language == "en" and (in_place := EN_PRESENTATION_IN_PLACE.fullmatch(body)):
        if _entity(in_place["entity"], language, forms) is not None:
            body = EXISTENTIAL[language] + in_place["entity"] + (in_place["rest"] or "")
    split = SUPPORT[language].fullmatch(body)
    head = split["figure"] if split else body
    fact = baseline.grammar._observation(head, language, forms)
    if fact is None or fact.arguments[3]:
        return None
    fact = baseline._modality(baseline._object_number(fact, head, forms), head)
    arguments = (*fact.arguments, "observer_depth", DIRECTION[match["direction"]])
    if split:
        support = _entity(split["base"], language, forms)
        if support is None:
            return None
        arguments = (*arguments, "supported_on", *support.arguments, support.quantity or "")
    return replace(fact, arguments=arguments)


def _paved_placement(clause, language, forms):
    match = PAVED_PLACEMENT[language].fullmatch(clause)
    if match is None or match["material"] not in PAVING_MATERIALS[language]:
        return None
    if fact := _entity(match["subject"], language, forms):
        site = PAVED_SITES[language][match["site"]]
        material = PAVING_MATERIALS[language][match["material"]]
        return replace(fact, predicate="located_in_paved_area", negated=bool(match["negative"]),
                       arguments=(*fact.arguments, site, material))
    return None


def parse(clause, language, forms):
    if match := BELOW[language].fullmatch(clause):
        if fact := _entity(match["place"], language, forms):
            return replace(fact, predicate="observer_below", negated=bool(match["negative"]))
    return (_location(clause, language, forms) or _oriented(clause, language, forms)
            or _paved_placement(clause, language, forms))
