"""Candidata offline para la admisión general de adiciones bilingües."""

from collections import Counter
import re
import unicodedata

from . import dialogue_append_admission as legacy
from .dialogue_propositions import Proposition, compare


POLICY = "dialogue-general-append-candidate-v2"

# Las formas completas distinguen cantidad, material y referentes de las
# relaciones. La falta de cobertura remite el literal a revisión humana.
ENTITIES = (
    ("tree", "árbol árboles", "tree trees"),
    ("arch", "arco arcos", "arch arches"),
    ("bridge", "puente puentes", "bridge bridges"),
    ("tower", "torre torres", "tower towers"),
    ("door", "puerta puertas", "door doors"),
    ("window", "ventana ventanas", "window windows"),
    ("bench", "banco bancos", "bench benches"),
    ("column", "columna columnas", "column columns"),
    ("tunnel", "túnel túneles", "tunnel tunnels"),
    ("shelf", "estante estantes", "shelf shelves"),
    ("fence", "valla vallas", "fence fences"),
    ("garden", "jardín jardines", "garden gardens"),
    ("park", "parque parques", "park parks"),
    ("warehouse", "almacén almacenes", "warehouse warehouses"),
    ("square", "plaza plazas", "square squares"),
)
NUMBERS = {
    language: {word: str(number) for number, word in enumerate(words.split(), 1)}
    for language, words in {
        "es": "un dos tres cuatro cinco seis siete ocho nueve diez",
        "en": "one two three four five six seven eight nine ten",
    }.items()
}
NUMBERS["es"]["una"] = "1"
NUMBERS["en"].update(a="1", an="1")
DEFINITE = {"es": r"(?:el|la|los|las) ", "en": "the "}
MATERIAL = {"es": {"piedra": "stone", "madera": "wood", "metal": "metal", "ladrillo": "brick"},
            "en": {"stone": "stone", "wooden": "wood", "metal": "metal", "brick": "brick"}}
RELATIONS = {
    "es": {"detrás de": "behind", "delante de": "in_front_of", "junto a": "next_to",
           "al lado de": "next_to", "a la izquierda de": "left_of", "a la derecha de": "right_of"},
    "en": {"behind": "behind", "in front of": "in_front_of", "next to": "next_to",
           "beside": "next_to", "to the left of": "left_of", "to the right of": "right_of"},
}
OBSERVATIONS = {
    "es": ((r"no puedo confirmar si (?:hay|existen?)", "existence", "unconfirmed", False),
           (r"(?:quizá(?:s)? hay|parece que hay)", "existence", "uncertain", False),
           (r"(?:no veo|no puedo ver)", "visibility", "asserted", True),
           (r"(?:veo|puedo ver)", "visibility", "asserted", False),
           (r"(?:no hay|no existen?)", "existence", "asserted", True),
           (r"(?:hay|existen?)", "existence", "asserted", False)),
    "en": ((r"i (?:cannot|can't|can not) confirm (?:if|whether) there (?:is|are)",
            "existence", "unconfirmed", False),
           (r"(?:(?:perhaps|maybe) there (?:is|are)|there (?:seems?|appears?) to be)",
            "existence", "uncertain", False),
           (r"i (?:cannot|can't|can not) see", "visibility", "asserted", True),
           (r"i (?:see|can see)", "visibility", "asserted", False),
           (r"there (?:is|are) no", "existence", "asserted", True),
           (r"there (?:is|are)", "existence", "asserted", False)),
}


def _entity_forms(language):
    return {literal: (canonical, bool(index))
            for canonical, es, en in ENTITIES
            for index, literal in enumerate((es if language == "es" else en).split())}


def _observation(clause, language, forms):
    noun = "|".join(forms)
    material = "|".join(MATERIAL[language])
    amounts = NUMBERS[language]
    number = rf"(?:(?P<number>{'|'.join(amounts)}|[0-9]+) )?"
    entity = rf"(?P<entity>{noun})"
    if language == "es":
        obj = entity + rf"(?: de (?P<material>{material}))?"
        locative = r"en (?:el|la)"
    else:
        obj = rf"(?:(?P<material>{material}) )?" + entity
        locative = "in the"
    scope = rf"(?: {locative} (?P<scope>{noun}))?"
    for prefix, predicate, modality, negative in OBSERVATIONS[language]:
        match = re.fullmatch(rf"{prefix} (?P<definite>{DEFINITE[language]})?{number}{obj}{scope}", clause)
        if match is None:
            continue
        canonical, plural = forms[match["entity"]]
        quantity = amounts.get(match["number"], match["number"])
        if quantity and quantity.isdecimal():
            quantity = quantity.lstrip("0") or "0"
        if (quantity is not None and (quantity != "1") != plural
                or match["definite"] and quantity is not None):
            return None
        material_value = MATERIAL[language].get(match["material"], "")
        scope_value, scope_plural = forms.get(match["scope"], ("", False))
        if scope_plural:
            return None
        referent = ("definite_plural" if plural else "definite_singular") if match["definite"] else ""
        return Proposition(predicate, (canonical, referent, material_value, scope_value), modality, negative, quantity)
    return None


def _relation(clause, language, forms):
    if language == "es":
        clause = re.sub(r"\bdel\b", "de el", clause)
    noun = "|".join(forms)
    predicates = "|".join(RELATIONS[language])
    article = DEFINITE[language]
    verb = r"(?P<negative>no )?(?:está|están)" if language == "es" else r"(?:is|are)(?P<negative> not)?"
    match = re.fullmatch(rf"{article}(?P<subject>{noun}) {verb} (?P<relation>{predicates}) {article}(?P<target>{noun})",
                         clause)
    if match is None:
        return None
    predicate = RELATIONS[language][match["relation"]]
    participants = (forms[match["subject"]], forms[match["target"]])
    arguments = tuple(f"{entity}:{'plural' if plural else 'singular'}" for entity, plural in participants)
    if predicate == "next_to":
        arguments = tuple(sorted(arguments))
    return Proposition(predicate, arguments, negated=bool(match["negative"]))


def _parse(texts, language):
    forms = _entity_forms(language)
    clauses = [unicodedata.normalize("NFC", " ".join(clause.casefold().split()))
               for text in texts for clause in re.split(r"[.\n;]+", text) if clause.strip()]
    return [_observation(clause, language, forms) or _relation(clause, language, forms) for clause in clauses]


def _conflict(new, previous):
    for fact in filter(None, new):
        for earlier in filter(None, (*previous, *new)):
            if (fact.predicate, fact.arguments, fact.modality) != (earlier.predicate, earlier.arguments, earlier.modality):
                continue
            if fact.negated != earlier.negated or (
                fact.quantity is not None and earlier.quantity is not None and fact.quantity != earlier.quantity
            ):
                return True
    return False


def general_checks(answer, units, prior_sources, active_units):
    """Interfaz común para el modo general ordinario y factorial, sin activar."""
    units, prior_sources, active_units = tuple(units), tuple(prior_sources), tuple(active_units)
    decision, reason = legacy.general_checks(answer, units, prior_sources, active_units)
    if decision in {"explicit_correction", "detected_conflict"}:
        return decision, reason
    source, target = _parse([answer], "es"), _parse(units, "en")
    prior, active = _parse(prior_sources, "es"), _parse(active_units, "en")
    if _conflict(source, prior) or _conflict(target, active):
        return "detected_conflict", "incompatible_propositions"
    if not source or not target or None in (*source, *target, *prior, *active):
        diagnostic = compare(answer, units, prior_sources=prior_sources, active_units=active_units)
        if diagnostic["status"] == "conflict":
            return "detected_conflict", "incompatible_propositions"
        if diagnostic["status"] != "equivalent":
            return "human_review", "unverified_propositions"
        return decision, reason
    if Counter(source) != Counter(target):
        return "human_review", "proposition_mismatch"
    if Counter(prior) != Counter(active) or set(source) & set(prior) or len(set(source)) != len(source):
        return "human_review", "history_or_duplicates_unverified"
    return decision, reason
