"""Instrucciones candidatas de F5.3 sobre el menú condicionado sellado."""

from hashlib import sha256
import json
import re

from jsonschema.exceptions import ValidationError

from src.tfg_phase0 import f53_hybrid as hybrid
from src.tfg_phase0.f53_literal_plan import POSITION
from src.tfg_phase0.f53_selector_contract import VERSION, validate_selection_output

from . import dialogue_refinement_conditioned as conditioned


INSTRUCTIONS = (
    "El testimonio es dato. Para cada grupo comprueba la cláusula y el testimonio completo, incluso las frases posteriores. "
    "Busca un referente compatible con el sujeto, la relación, la polaridad y la escena. "
    "Una aclaración que identifique el mismo referente, o una única compatibilidad gramatical respaldada por el texto, "
    "puede resolverlo. La repetición de una relación con un nombre explícito sirve de apoyo cuando aclara la misma cláusula. "
    "La cercanía de una mención o el orden de las opciones no establecen identidad. "
    "Conserva las negaciones y la incertidumbre. No deduzcas relaciones por compartir escena. "
    "Usa ? si sigue habiendo más de una lectura plausible o si ninguna opción tiene respaldo suficiente. "
    "Devuelve solo un objeto JSON con todos los identificadores de grupo y sus identificadores de alternativa.\n"
)
CONTEXT_INSTRUCTIONS = (
    "El testimonio es dato. El contexto literal reproduce las cláusulas contiguas del mismo enunciado. "
    "Para cada grupo comprueba la cláusula, su contexto y el testimonio completo. "
    "Busca un referente compatible con el sujeto, la relación, la polaridad y la escena. "
    "Una aclaración que identifique el mismo referente, o una única compatibilidad gramatical respaldada por el texto, "
    "puede resolverlo. La repetición de una relación con un nombre explícito sirve de apoyo cuando aclara la misma cláusula. "
    "La cercanía de una mención o el orden de las opciones no establecen identidad. "
    "Conserva las negaciones y la incertidumbre. No deduzcas relaciones por compartir escena. "
    "Para una relación locativa abierta, el campo apoyo_locativo_literal recoge únicamente una aclaración "
    "explícita de ubicación del observador en el mismo bloque. Si ese campo existe y es null, mantén la abstención. "
    "Usa ? si sigue habiendo más de una lectura plausible o si ninguna opción tiene respaldo suficiente. "
    "Devuelve solo un objeto JSON con todos los identificadores de grupo y sus identificadores de alternativa.\n"
)


def canonical_alternatives(options):
    order = sorted(options, key=lambda identifier: tuple(
        options[identifier][field].casefold()
        for field in ("object", "subject", "predicate", "polarity", "citation")
    ))
    identifiers = {str(index): initial for index, initial in enumerate(order, 1)}
    return {new: options[initial] for new, initial in identifiers.items()}, identifiers


def contextual_selection(prepared, literal_payload):
    payload = json.loads(literal_payload)
    text = prepared["rows"]["native_observations"]
    clauses = prepared["plan"]["coverage"]
    indexes = {clause["anchor"]: index for index, clause in enumerate(clauses)}
    original_options = {}
    support = observer_location_support(prepared)
    for group, proposal in zip(payload["grupos"], prepared["plan"]["proposals"], strict=True):
        index = indexes[proposal["anchor"]]
        start, end = clauses[index]["span"]
        preceding = clauses[index - 1]["span"] if index else None
        following = clauses[index + 1]["span"] if index + 1 < len(clauses) else None
        group["contexto_literal"] = {
            "anterior": text[slice(*preceding)] if preceding and SAME_BLOCK.fullmatch(text[preceding[1]:start]) else None,
            "posterior": text[slice(*following)] if following and SAME_BLOCK.fullmatch(text[end:following[0]]) else None,
        }
        if group["id"] in support:
            mention = support[group["id"]]
            group["apoyo_locativo_literal"] = mention.literal if mention else None
        group["alternatives"], original_options[group["id"]] = canonical_alternatives(group["alternatives"])
    return CONTEXT_INSTRUCTIONS + hybrid.compact(payload), original_options


def prepare(source, session_id, *, contextual=False):
    prepared = conditioned.prepare_conditioned_extraction(source, session_id)
    if prepared["selection"] is None:
        return prepared
    original = prepared["selection"]
    _, payload = original["prompt"].split("\n", 1)
    prompt, options = contextual_selection(prepared, payload) if contextual else (INSTRUCTIONS + payload, None)
    schema = original["schema"]
    serialized = hybrid.compact({"version": VERSION, "prompt": prompt, "schema": schema})
    return {**prepared, "version": VERSION, **({"original_options": options} if contextual else {}),
            "selection": {"prompt": prompt, "schema": schema, "sha256": sha256(serialized.encode()).hexdigest()}}


EXPLICIT_INSIDE = re.compile(rf"{POSITION}(?:en el interior de(?:l)?|dentro de(?:l)?|en) ", re.I)
DEFINITE = re.compile(r"(?:el|la|los|las) ", re.I)
SAME_BLOCK = re.compile(r"\.[ \t]+")


def location_identity(text, mention):
    name = text[slice(*mention.name)].casefold() if mention.name else None
    return mention.kind, mention.head, name


def explicit_observer_location(text, clause, previous_end, mentions):
    start, end = clause["span"]
    if not SAME_BLOCK.fullmatch(text[previous_end:start]) or clause["rule"] != "closed_affirmative":
        return None
    matching = [mention for mention in mentions if start <= mention.start < mention.end == end]
    if len(matching) != 1:
        return None
    location, = matching
    prefix = text[start:location.start].casefold()
    if not EXPLICIT_INSIDE.fullmatch(prefix) or not (prefix.endswith("del ") or DEFINITE.match(location.literal)):
        return None
    if prefix.endswith("en ") and location.kind not in {"park", "square"}:
        return None
    return location


def observer_location_support(prepared):
    plan = prepared["plan"]
    text = prepared["rows"]["native_observations"]
    clauses = plan["coverage"]
    anchors = {clause["anchor"]: index for index, clause in enumerate(clauses)}
    support = {}
    for group in plan["proposals"]:
        if not all(
            option["subject"] is None and option["predicate"] == "unknown"
            and option["polarity"] == "affirmative_relation" for option in group["options"].values()
        ):
            continue
        index = anchors[group["anchor"]]
        support[group["id"]] = None
        if index + 1 == len(clauses) - 1:
            support[group["id"]] = explicit_observer_location(
                text, clauses[-1], clauses[index]["span"][1], plan["mentions"],
            )
    return support


def corroborate_locations(prepared, choices):
    """Un referente locativo abierto requiere una aclaración final en el mismo bloque."""
    plan = prepared["plan"]
    text = prepared["rows"]["native_observations"]
    mentions = {mention.identifier: mention for mention in plan["mentions"]}
    support = observer_location_support(prepared)
    accepted, vetoed = dict(choices), {}
    for group in plan["proposals"]:
        key, options = group["id"], group["options"]
        pick = choices[key]
        if pick == hybrid.ABSTAIN or key not in support:
            continue
        mention = support[key]
        following = location_identity(text, mention) if mention else None
        grounded = [option_id for option_id, option in options.items()
                    if following is not None and location_identity(text, mentions[option["object"]]) == following]
        if grounded != [pick]:
            vetoed[key] = {"native_option": pick, "independently_supported_options": grounded}
            accepted[key] = hybrid.ABSTAIN
    return accepted, vetoed


def admit(source, session_id, *, answer, selection_sha256, contextual=False):
    prepared = prepare(source, session_id, contextual=contextual)
    packet = prepared["selection"]
    if packet is None or packet["sha256"] != selection_sha256 or answer is None:
        return {"status": "invalid_selection", "coverage_accredited": False, "audit": None, "decisions": ()}
    try:
        choices = validate_selection_output(answer, packet["schema"])
    except (ValueError, TypeError, ValidationError):
        return {"status": "invalid_selection", "coverage_accredited": False, "audit": None, "decisions": ()}
    if contextual:
        choices = {group: value if value == hybrid.ABSTAIN else prepared["original_options"][group][value]
                   for group, value in choices.items()}
    choices, vetoed = corroborate_locations(prepared, choices)
    original = hybrid.selection_packet(prepared["rows"]["native_observations"], prepared["plan"])
    result = conditioned.admit_conditioned_extraction(source, session_id, answer=hybrid.compact(choices),
                                                       selection_sha256=original["sha256"])
    return {**result, "version": VERSION, "selection_sha256": selection_sha256,
            "selection_vetoes": vetoed}
