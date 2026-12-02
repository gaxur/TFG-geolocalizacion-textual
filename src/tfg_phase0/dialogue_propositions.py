"""Cotejo offline de proposiciones ES/EN para la admisión textual."""

from collections import Counter
from dataclasses import asdict, dataclass
import re
import unicodedata


POLICY = "dialogue-proposition-comparison-v1"

# Los patrones cubren la frase completa. Los valores conservan los referentes
# y los modificadores que afectan a la interpretación de la proposición.
VOCABULARY = {
    "es": {
        "objeto": {"árbol": "tree", "árboles": "trees", "bancos": "benches",
                   "la torre": "the tower", "el puente": "the bridge", "el jardín": "the garden",
                   "la fuente": "the fountain", "el arco": "the arch", "la plaza": "the square",
                   "la calle": "the street", "las calles": "the streets"},
        "cantidad": {"un": "1", "una": "1", "dos": "2", "tres": "3", "cuatro": "4",
                     "varias": "several", "algunos": "some"},
        "relación": {"a el lado de": "next_to", "junto a": "next_to", "detrás de": "behind",
                     "delante de": "in_front_of"},
        "origen": {"desde este espacio": "this_space", "desde la plaza": "the_square",
                   "desde el jardín": "the_garden"},
        "destino": {"varias calles más estrechas": "several_narrower_streets",
                    "la plaza": "the_square", "el jardín": "the_garden"},
        "vía": {"el arco": "the_arch", "el puente": "the_bridge",
                "distintos pasos entre los edificios": "various_passages_between_buildings",
                "distintos pasos detrás de los edificios": "various_passages_behind_buildings"},
        "cruce": {"un cruce convencional de cuatro calles": "conventional_four_way",
                  "un cruce de tres calles": "three_way"},
        "disposición": {"de manera irregular": "irregular", "de manera regular": "regular"},
        "ubicación": {"entre los edificios": "between_buildings",
                      "detrás de los edificios": "behind_buildings"},
    },
    "en": {
        "objeto": {name: name for name in ("tree", "trees", "benches", "the tower", "the bridge",
                                         "the garden", "the fountain", "the arch", "the square",
                                         "the street", "the streets")},
        "cantidad": {"a": "1", "one": "1", "two": "2", "three": "3", "four": "4",
                     "several": "several", "some": "some"},
        "relación": {"next to": "next_to", "beside": "next_to", "behind": "behind",
                     "in front of": "in_front_of"},
        "origen": {"from this space": "this_space", "from the square": "the_square",
                   "from the garden": "the_garden"},
        "destino": {"several narrower streets": "several_narrower_streets",
                    "the square": "the_square", "the garden": "the_garden"},
        "vía": {"the arch": "the_arch", "the bridge": "the_bridge",
                "various passageways between the buildings": "various_passages_between_buildings",
                "various passageways behind the buildings": "various_passages_behind_buildings"},
        "cruce": {"a conventional four-way intersection": "conventional_four_way",
                  "a three-way intersection": "three_way"},
        "disposición": {"irregularly": "irregular", "regularly": "regular"},
        "ubicación": {"among the buildings": "between_buildings", "between the buildings": "between_buildings",
                      "behind the buildings": "behind_buildings"},
    },
}


@dataclass(frozen=True)
class Proposition:
    predicate: str
    arguments: tuple[str, ...]
    modality: str = "asserted"
    negated: bool = False
    quantity: str | None = None


def _values(language, group):
    return "|".join(re.escape(value) for value in VOCABULARY[language][group])


def _capture(language, group, name=None):
    return f"(?P<{name or group}>{_values(language, group)})"


def _value(language, match, group, name=None):
    return VOCABULARY[language][group].get(match[name or group])


def _access(clause, language):
    origin, destination, route = (_capture(language, key) for key in ("origen", "destino", "vía"))
    prefix = rf"(?:(?:{origin}),? )?"
    patterns = {
        "es": (
            rf"(?P<no>no )?se puede (?:acceder|entrar|llegar)(?:(?: a| en) {destination})? (?:a través de|por) {route}",
        ),
        "en": (
            rf"access to {destination} is (?P<no>not )?possible (?:through|via) {route}",
            rf"access (?:through|via) {route} is (?P<no>not )?possible",
            rf"one can(?P<no>not)? (?:reach|enter) {destination} (?:through|via) {route}",
        ),
    }
    for pattern in patterns[language]:
        match = re.fullmatch(prefix + pattern, clause)
        if match:
            arguments = tuple(VOCABULARY[language][key].get(match.groupdict().get(key), "")
                              for key in ("origen", "destino", "vía"))
            return (Proposition("access", arguments, "physical", bool(match["no"])),)
    return ()


def _street_context(clause, language):
    patterns = {
        "es": r"las calles son (?P<width>estrechas|anchas) y (?:desembocan en|llegan a) "
              r"(?P<place>el espacio peatonal|la plaza) desde (?P<directions>distintas direcciones|la misma dirección)",
        "en": r"the streets are (?P<width>narrow|wide) and (?:open into|lead to) "
              r"(?P<place>the pedestrian space|the square) from (?P<directions>various directions|the same direction)",
    }
    match = re.fullmatch(patterns[language], clause)
    if match:
        width = "narrow" if match["width"] in {"estrechas", "narrow"} else "wide"
        place = "the square" if match["place"] in {"la plaza", "the square"} else "the pedestrian space"
        directions = "various" if match["directions"] in {"distintas direcciones", "various directions"} else "same"
        return (Proposition("width", ("the streets", width)),
                Proposition("open_into", ("the streets", place, directions)))
    return ()


def _contrast(clause, language, antecedent):
    intersection, distribution, location = (
        _capture(language, key) for key in ("cruce", "disposición", "ubicación")
    )
    patterns = {
        "es": rf"(?:(?P<subject>las calles) )?no forman {intersection}, sino que sus accesos están distribuidos {distribution} {location}",
        "en": rf"(?P<subject>the streets|they) do not form {intersection}, but their accesses are distributed {distribution} {location}",
    }
    match = re.fullmatch(patterns[language], clause)
    explicit = "las calles" if language == "es" else "the streets"
    if match and (match["subject"] == explicit or antecedent == "the streets"):
        crossing, layout, place = (_value(language, match, key) for key in ("cruce", "disposición", "ubicación"))
        return (Proposition("form_intersection", ("the streets", crossing), negated=True),
                Proposition("access_distribution", ("the streets", layout, place)))
    return ()


def _presence(clause, language):
    count = _capture(language, "cantidad")
    thing = _capture(language, "objeto")
    patterns = {
        "es": rf"(?P<guess>quizás |tal vez )?(?P<no>no )?(?:hay|haya) (?:{count} )?{thing}",
        "en": rf"(?P<guess>perhaps |maybe )?there (?:is|are) (?P<no>no )?(?:{count} )?{thing}",
    }
    match = re.fullmatch(patterns[language], clause)
    if match:
        entity = _value(language, match, "objeto")
        quantity = _value(language, match, "cantidad")
        if match["no"] and quantity is not None:
            return ()
        if entity == "trees":
            entity = "tree"
        return (Proposition("exists", (entity,), "epistemic" if match["guess"] else "asserted",
                            bool(match["no"]), quantity),)
    return ()


def _relation(clause, language):
    subject = _capture(language, "objeto", "subject")
    relation = _capture(language, "relación")
    target = _capture(language, "objeto", "target")
    patterns = {
        "es": rf"{subject} (?P<no>no )?está {relation} {target}",
        "en": rf"{subject} is (?P<no>not )?{relation} {target}",
    }
    match = re.fullmatch(patterns[language], clause)
    if match:
        relation_type = _value(language, match, "relación")
        participants = (_value(language, match, "objeto", "subject"), _value(language, match, "objeto", "target"))
        if relation_type == "next_to":
            participants = tuple(sorted(participants))
        return (Proposition(relation_type, participants, negated=bool(match["no"])),)
    return ()


def _covered_access(clause, language, access_context):
    count = _capture(language, "cantidad")
    patterns = {
        "es": rf"{count} accesos están cubiertos por arcos",
        "en": rf"{count} accesses are covered by arches",
    }
    match = re.fullmatch(patterns[language], clause)
    if match and access_context:
        return (Proposition("covered_accesses", ("the streets", "arches"),
                            quantity=_value(language, match, "cantidad")),)
    return ()


def _parse(texts, language):
    found, unknown = [], []
    antecedent, access_context = None, False
    for unit, text in enumerate(texts, 1):
        for match in re.finditer(r"[^.?!;\n]+[.?!;]?|[.?!;]", text):
            excerpt = match[0].strip()
            if not excerpt:
                continue
            start = match.start() + len(match[0]) - len(match[0].lstrip())
            span = {"unit": unit, "start": start, "end": start + len(excerpt), "literal": excerpt}
            clause = unicodedata.normalize("NFC", " ".join(excerpt.removesuffix(".").casefold().split()))
            if language == "es":
                clause = re.sub(r"\b(?:al|del)\b", lambda m: {"al": "a el", "del": "de el"}[m[0]], clause)
            facts = (_access(clause, language) or _street_context(clause, language) or
                     _contrast(clause, language, antecedent) or _covered_access(clause, language, access_context) or
                     _presence(clause, language) or _relation(clause, language))
            found.extend((fact, span) for fact in facts)
            if not facts:
                unknown.append(span)
            antecedent = "the streets" if any(fact.arguments[0] == "the streets" for fact in facts) else None
            access_context = any(fact.predicate in {"access_distribution", "covered_accesses"} for fact in facts)
    return found, unknown


def _conflict(left, right):
    if (left.predicate, left.arguments, left.modality) != (right.predicate, right.arguments, right.modality):
        return False
    return left.negated != right.negated or (
        left.quantity is not None and right.quantity is not None and left.quantity != right.quantity
    )


def compare(source, units, *, prior_sources=(), active_units=()):
    """Coteja cobertura y alcance mediante los dos literales y su historia activa."""
    origin, unknown_origin = _parse([source], "es")
    target, unknown_target = _parse(units, "en")
    previous_es, unknown_previous_es = _parse(prior_sources, "es")
    previous_en, unknown_previous_en = _parse(active_units, "en")
    source_facts = Counter(fact for fact, _ in origin)
    target_facts = Counter(fact for fact, _ in target)
    prior_es_facts = Counter(fact for fact, _ in previous_es)
    prior_en_facts = Counter(fact for fact, _ in previous_en)
    missing, unsupported = source_facts - target_facts, target_facts - source_facts
    known_conflict = any(_conflict(new, old) for new, _ in origin for old, _ in previous_es + origin)
    known_conflict |= any(_conflict(new, old) for new, _ in target for old, _ in previous_en + target)
    prior_aligned = prior_es_facts == prior_en_facts
    uncertain = not origin or not prior_aligned or any(
        (unknown_origin, unknown_target, unknown_previous_es, unknown_previous_en)
    )
    duplicate = (bool(source_facts & prior_es_facts or target_facts & prior_en_facts)
                 or any(count > 1 for count in (*source_facts.values(), *target_facts.values())))
    if known_conflict:
        status = "conflict"
    elif uncertain:
        status = "unresolved"
    elif missing or unsupported or duplicate:
        status = "mismatch"
    else:
        status = "equivalent"
    return {
        "policy": POLICY,
        "status": status,
        "source": [{"proposition": asdict(fact), "span": span} for fact, span in origin],
        "target": [{"proposition": asdict(fact), "span": span} for fact, span in target],
        "unparsed_source": unknown_origin,
        "unparsed_target": unknown_target,
        "unparsed_prior_sources": unknown_previous_es,
        "unparsed_active_units": unknown_previous_en,
        "missing": [asdict(fact) for fact in missing.elements()],
        "unsupported": [asdict(fact) for fact in unsupported.elements()],
        "duplicate": duplicate,
        "parsed_prior_aligned": prior_aligned,
    }
