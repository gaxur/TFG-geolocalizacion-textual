"""Cotejo contextual de una posición relativa y de un aspecto que no se distingue."""
import re

from . import qwen_grounded_clauses as clauses
from .qwen_observation_frames import nominal


# Los patrones consumen toda la cláusula para preservar los dos argumentos.
RELATIONS = (
    ("opposite_side", "al otro lado de", "on the other side of"),
    ("beside", "al lado de|junto a", "next to|beside"),
    ("behind", "detrás de", "behind"),
    ("in_front_of", "delante de", "in front of"),
)
RELATIVE = {
    lang: [(kind, re.compile(rf"(.+?) {verb} (?:{phrase}) (.+)", re.I))
           for kind, es, en in RELATIONS for phrase in [es if lang == "es" else en]]
    for lang, verb in (("es", "está"), ("en", "is"))
}
APPEARANCE = {
    "es": re.compile(r"no distingo cómo es su (.+)", re.I),
    "en": re.compile(r"i (?:cannot|can't) (?:distinguish|make out) (?:how its (.+?) looks|what its (.+?) looks like)", re.I),
}
# La entrada designa aquí una parte física. «acceso» solo delimita el tema
# de la pregunta. Nunca se introduce como observación.
PARTS = {"entrada": "entrance", "entrance": "entrance"}
TOPIC = {"acceso": "entrance", **PARTS}


def part(text, lang):
    if text.casefold() in PARTS:
        return PARTS[text.casefold()] if (text.casefold() == "entrada") == (lang == "es") else None
    token = nominal(text, lang)
    if token and token.value[1:] == (False, None, ()) and token.value[0] in {
            "facade", "door", "window", "roof", "railing", "balcony"}:
        return token.value[0]
    return None


def relation(sentence, lang):
    text = sentence.strip().removesuffix(".")
    for kind, matcher in RELATIVE[lang]:
        match = matcher.fullmatch(text)
        if match:
            a, b = [nominal(noun, lang) for noun in match.groups()]
            if a and b and a.value[1:3] == (False, "def") and a.value != b.value:
                return kind, a, b
    return None


def uncertain_part(sentence, lang):
    match = APPEARANCE[lang].fullmatch(sentence.strip().removesuffix("."))
    if match:
        return part(next(noun for noun in match.groups() if noun is not None), lang)
    return None


def question_topic(question):
    match = re.fullmatch(r"¿qué (?:tipo de )?([\wáéíóú]+)(?: exterior)? (?:tiene|presenta) (.+?)(?: en la ciudad)?\?",
                         question.strip(), re.I)
    if match:
        noun = match[1].casefold()
        return TOPIC.get(noun) or part(noun, "es"), nominal(match[2], "es")
    return None, None


def assess(source, units, prior, active, question):
    """Solo acepta la actualización si el poseedor tiene introducción singular inequívoca."""
    origin = list(clauses.fragments(source))
    if len(origin) != 2 or len(units) != 2 or not question or not prior:
        return None
    es_relation = relation(origin[0][2], "es")
    if es_relation is None or relation(units[0], "en") != es_relation:
        return None
    kind, owner, landmark = es_relation
    feature = uncertain_part(origin[1][2], "es")
    if not feature or feature != uncertain_part(units[1], "en") or question_topic(question) != (feature, owner):
        return None
    previous = clauses.aligned(" ".join(prior), active.values())
    if not previous or not all(row["structure"] for row in previous):
        return None
    matches = [row["structure"] for row in previous if owner.value[0] in clauses._scope(row)]
    if len(matches) != 1 or len(matches[0]) != 2 or matches[0][0] not in (["operator", "exists"], ["operator", "observe"]):
        return None
    obj = matches[0][1]
    if obj[:4] != ["entity", owner.value[0], False, "indef"] or owner.value[3] or obj[4]:
        return None
    witnesses = []
    for (a,b,es), en in zip(origin,units,strict=True):
        witnesses.append({"source_span":[a,b],"source":es,"target":en})
    return {"decision":"admit","category":"faithful_translation","policy":"linked-location-appearance-v1",
            "owner":owner.value[0],"relation":kind,"landmark":list(landmark.value),"unresolved_feature":feature,
            "grounded_clauses":witnesses}


def owned_detail(source, units, prior, active, question):
    """Una parte definida puede aportar una observación nueva de un único edificio ya introducido."""
    from . import qwen_observation_frames as frames

    if not prior or not question or len(units) != 1:
        return None
    planned = frames.plan(source)
    if not planned or len(planned) != 1:
        return None
    row, = planned
    parts = frames.argument(row["argument_es"], "es")
    if (row["predicate"] != "distinguish" or row["certainty"] != "asserted" or row["location"] != "none"
            or len(parts) != 3 or parts[1] != clauses._op("of")):
        return None
    feature, _, owner = parts
    if feature.value[1:3] != (False, "def") or owner.value[1:] != (False, "def", ()):
        return None
    topic = re.fullmatch(r"¿cómo es (?:la|el) (\w+)\?", question.strip(), re.I)
    if not topic or part(topic[1], "es") != feature.value[0]:
        return None
    current = clauses.aligned(source, units)
    previous = clauses.aligned(" ".join(prior), active.values())
    if not current or not previous or not all(item["structure"] for item in previous):
        return None
    if frames.structure(source, "es") != frames.structure(units[0], "en"):
        return None
    mentions = [entry for entry in previous if owner.value[0] in clauses._scope(entry)]
    if len(mentions) != 1 or any(feature.value[0] in clauses._scope(entry) for entry in previous):
        return None
    structure = mentions[0]["structure"]
    introduced = [item for item in structure if item[0] == "entity" and item[1] == owner.value[0]]
    if (len(introduced) != 1 or structure[:1] not in ([["operator", "exists"]], [["operator", "observe"]],
                                                     [["operator", "impersonal_visible"]])
            or structure[1] != introduced[0] or introduced[0][2:4] != [False, "indef"]):
        return None
    return {"decision": "admit", "category": "faithful_translation", "policy": "observed-part-of-owner-v1",
            "owner": owner.value[0], "feature": feature.value[0], "grounded_clauses": current}
