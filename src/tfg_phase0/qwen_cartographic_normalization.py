"""Normalización candidata de expresiones cartográficas con evidencia literal."""

from collections import defaultdict
from dataclasses import asdict
import json
import re

from . import qwen_cartographic_lexicon as lexicon
from . import qwen_grounded_clauses as grounded
from . import qwen_fidelity_constrained as constrained


blocks = constrained.blocks
POLICY = "qwen-cartographic-normalization-v1"
# Formas observadas o pérdidas de especificidad previstas, ligadas al tipo explícito de origen.
ALIASES = {
    "bank_branch": ("bank", "banks"),
    "pedestrian_crossing": ("pedestrian path", "pedestrian paths"),
    "ornamental_fountain": ("fountain", "fountains"),
    "water_fountain": ("water source", "water sources"),
    "drinking_fountain": ("water fountain", "water fountains"),
    "underpass": ("passage", "passages"),
    "roundabout": ("road junction", "road junctions"),
}
CANONICAL = {sense: translations[0] for sense, _, translations in lexicon.TERMS if sense in ALIASES}
RULES = {alias: ((sense, bool(number)), CANONICAL[sense][number])
         for sense, aliases in ALIASES.items() for number, alias in enumerate(aliases)}
RULES.update({f"{alias} visible": RULES[alias] for alias in ALIASES["water_fountain"]})
WRONG_FORM = re.compile(r"\b(?:" + "|".join(map(re.escape, sorted(RULES, key=len, reverse=True))) + r")\b", re.I)
SOURCE_FORMS, SOURCE_PATTERN = lexicon.VOCABULARY["es"]
SOURCE_FORM = re.compile(SOURCE_PATTERN.pattern, re.I)
CLAUSE = re.compile(r"[^.;\n!?]+")
ARTICLE = re.compile(r"\b(a|an)( +)$", re.I)
UNCERTAIN_SOURCE = re.compile(r"^no puedo confirmar\b", re.I)
UNINFORMATIVE_ANSWER = re.compile(
    r"(?:no puedo confirmarlo|no puedo comprobarlo|no (?:lo )?sé|no estoy segur[oa]"
    r"|no (?:distingo|alcanzo a distinguir) (?:eso|ese detalle)"
    r"|no puedo confirmar ese detalle con las evidencias disponibles)\.?\s*", re.I,
)
UNINFORMATIVE_TRANSLATION = re.compile(
    r"i(?: (?:do not|don['’]t) know|(?: am|['’]m) not sure"
    r"| (?:cannot|can['’]t) (?:tell|distinguish (?:it|that detail)"
    r"|confirm that detail with the available evidence))\.?\s*", re.I,
)
SQUARE_SURFACE_QUESTION = re.compile(
    r"¿(?:qué material (?:se usa para|tiene)|de qué material es) la superficie de la plaza\?", re.I,
)
CORNER_BUILDING_QUESTION = re.compile(
    r"¿qué tipo de edificio (?:se encuentra|se ve) en la esquina de la intersección\?", re.I,
)
CORNER_BUILDING_ABSTENTION = re.compile(
    r"no puedo (?:confirmar|determinar) el (?:uso|tipo) del edificio de la esquina(?: de la intersección)?\.?",
    re.I,
)
REPORTED_CORNER_ABSTENTION = re.compile(
    r"(?:the building at the corner(?: of the intersection)? cannot be confirmed as a specific type|"
    r"(?:i|the witness) cannot (?:confirm|determine) the (?:use|type) of the building at the corner"
    r"(?: of the intersection)?)\.?",
    re.I,
)
PHARMACY_SIGN_COLORS = lexicon.v4.SIGN_COLORS | lexicon.v4.COMMERCIAL_CLOSURE_COLORS
PHARMACY_SIGN_COLORS_ES = "|".join(re.escape(term) for term, color in PHARMACY_SIGN_COLORS.items() if term != color)
PHARMACY_SIGN_COLORS_EN = "|".join(map(re.escape, dict.fromkeys(PHARMACY_SIGN_COLORS.values())))
PHARMACY_SIGN_QUESTION = re.compile(
    rf"¿(?P<claim>hay un letrero (?P<sign_color>{PHARMACY_SIGN_COLORS_ES})"
    rf" con texto en (?P<text_color>{PHARMACY_SIGN_COLORS_ES}) en la fachada de la farmacia)\?", re.I,
)
REPORTED_PHARMACY_SIGN_ABSTENTION = re.compile(
    rf"(?:no can confirm|i (?:cannot|can't) confirm) (?:if|whether) there is a"
    rf" (?P<sign_color>{PHARMACY_SIGN_COLORS_EN}) sign with (?P<text_color>{PHARMACY_SIGN_COLORS_EN}) text"
    r" on the fa[cç]ade of the pharmacy\.?", re.I,
)
REPORTED_CORNER_BUILDINGS = re.compile(
    r"the witness describes (?P<observed>residential buildings of (?:multiple|several) floors)"
    r" at the corner of the intersection\.", re.I,
)
SQUARE_BUILDING_QUESTION = re.compile(r"¿qué tipo de edificio se (?:puede ver|ve) en la plaza\?", re.I)
REPORTED_SQUARE_BUILDING = re.compile(
    r"a (?P<size>large|small) red[- ]brick historical building can be seen in the (?:plaza|square)\.", re.I,
)
REPORTED_SQUARE_FACADE_DETAILS = re.compile(
    r"(?P<scope>the building seen in the (?:plaza|square) has) "
    r"a (?:reddish|white|gr[ae]y|beige) fa[cç]ade with (?:many|numerous) (?:white|green) windows and balconies\.", re.I,
)
REPORTED_BRICK_TOWER = re.compile(
    r"(?:it is|the tower is) a (?P<height>high|tall|low|short) (?P<material>red[- ]brick) tower\.", re.I,
)
REPORTED_BACKGROUND_CLOCK_TOWER = re.compile(
    r"(?P<verb>there is|i (?:can see|see)) a (?P<height>high|tall|low|short) "
    r"(?P<material>red(?:dish)?[ -]brick) tower with a clock (?:at the back|in the background)", re.I,
)
DISTANT_CLOCK_TOWER_VISIBILITY_REPORT = re.compile(
    rf"a {lexicon.v4.EN_TOWER_HEIGHT} {lexicon.v4.EN_BRICK_TONE}[ -]brick tower with a clock "
    r"is visible in (?:the distance|the background)\.", re.I,
)
REPORTED_STONE_ARCH_LOCATION = re.compile(
    r"the stone arch is (?P<size>large|small) and is located (?P<relation>under|below) "
    r"(?P<building>a (?:yellow|white|reddish|beige)[ -]fa[cç]ade building)", re.I,
)
BACKGROUND_BUILDINGS_REPORT = re.compile(
    r"i (?:see|can see) brick[- ]red buildings with balconies in the background and "
    r"a monumental building made of light stone", re.I,
)
STONE_SLABS_REPLY = re.compile(r"losas de piedra (?:clara|oscura)\.?", re.I)
SQUARE_SURFACE_UNCERTAINTY = re.compile(
    r"(?:no can confirm|i (?:cannot|can't) (?:confirm|determine)) "
    r"(?:the material of the (?:plaza|square)(?:['’]s)? surface|"
    r"what the (?:plaza|square)(?:['’]s)? surface is made of)\.?\s*", re.I,
)
CLOCK_TOWER_FLOORS_QUESTION = re.compile(r"¿cuántas plantas tiene la torre con (?:el|un) reloj en la plaza\?", re.I)
CLOCK_TOWER_FLOORS_UNCERTAINTY = re.compile(
    r"the number of (?:floors|storeys|stories|plants) (?:on|in|of) the clock tower in the (?:plaza|square) "
    r"cannot be confirmed\.?\s*", re.I,
)
REPORTED_UNCERTAINTY = re.compile(
    r"(?:(?:no can confirm|(?:i|the witness(?: (?:states|says)(?: that)? they)?) (?:cannot|can't) (?:confirm|determine|identify))"
    r"(?: (?:it|the (?:type|shape|material|colou?r|number|presence|position) of "
    r"(?!.*\b(?:and|but|although|because|there|which|that)\b)[a-z]+(?: [a-z]+){0,13}))?)\.?\s*", re.I,
)
SIDEWALK_COLOUR_QUESTION = re.compile(
    r"¿(?:de )?qué color (?:es|tiene) la acera (?:en|de) la calle"
    r"(?P<anchor> donde (?:ves|se ve) la farmacia)?\?", re.I,
)
SIDEWALK_COLOUR_UNCERTAINTY = re.compile(
    r"the colou?r of the (?:sidewalk|footway) (?:on|of) the street"
    r"(?P<anchor> where the pharmacy is (?:seen|visible))? cannot be confirmed\.?\s*", re.I,
)
SIDEWALK_PAVEMENT_QUESTION = re.compile(r"¿qué tipo de pavimento hay en la acera\?", re.I)
SIDEWALK_PAVEMENT_REPLY = re.compile(
    r"no (?:distingo|puedo distinguir) el (?:tipo de )?pavimento de la acera\.?", re.I,
)
SIDEWALK_PAVEMENT_UNCERTAINTY = re.compile(
    r"the type of pavement on the (?:sidewalk|footway) (?:is not discernible|cannot be determined)\.?", re.I,
)
SIDEWALK_WIDTH_QUESTION = re.compile(r"¿cuál es la anchura aproximada de la acera(?: en este lugar)?\?", re.I)
SIDEWALK_WIDTH_REPLY = re.compile(r"no puedo estimar la anchura(?: aproximada)? de la acera\.?", re.I)
SIDEWALK_WIDTH_UNCERTAINTY = re.compile(
    r"the (?:approximate )?width of the (?:sidewalk|footway) cannot be estimated\.?", re.I,
)
SIDEWALK_COLOUR_HERE_QUESTION = re.compile(r"¿qué color tiene la acera en este lugar\?", re.I)
SIDEWALK_COLOUR_HERE_REPLY = re.compile(r"no puedo determinar el color de la acera\.?", re.I)
SIDEWALK_COLOUR_HERE_UNCERTAINTY = re.compile(
    r"the colou?r of the (?:sidewalk|footway) cannot be determined\.?", re.I,
)
SIDEWALK_ABSTENTIONS = (
    (SIDEWALK_PAVEMENT_QUESTION, SIDEWALK_PAVEMENT_REPLY, SIDEWALK_PAVEMENT_UNCERTAINTY),
    (SIDEWALK_WIDTH_QUESTION, SIDEWALK_WIDTH_REPLY, SIDEWALK_WIDTH_UNCERTAINTY),
    (SIDEWALK_COLOUR_HERE_QUESTION, SIDEWALK_COLOUR_HERE_REPLY, SIDEWALK_COLOUR_HERE_UNCERTAINTY),
)
PHARMACY_STREET_LANES_QUESTION = re.compile(
    r"¿cuántos carriles tiene la calle donde (?:ves|se ve) la farmacia\?", re.I,
)
PHARMACY_STREET_LANES_UNCERTAINTY = re.compile(
    r"the street where i (?:see|can see) the pharmacy has an unspecified number of lanes\.?", re.I,
)
PHARMACY_STREET_WIDTH_QUESTION = re.compile(
    r"¿(?:qué tan ancha es|cuál es (?:la anchura|el ancho) de) la calle donde "
    r"(?:se encuentra|está|se ve|ves) la farmacia\?", re.I,
)
PHARMACY_STREET_WIDTH_REPLY = re.compile(
    r"no puedo confirmar (?:la anchura|el ancho) de la calle\.?", re.I,
)
PHARMACY_STREET_WIDTH_UNCERTAINTY = re.compile(
    r"the width of the street where (?:the pharmacy (?:is located|is visible|can be seen)|"
    r"i (?:see|can see) the pharmacy) cannot be confirmed\.?", re.I,
)
STREET_ALIGNMENT_QUESTION = re.compile(
    r"¿la calle (?:tiene un trazado recto o curvo|es recta o curva)\?", re.I,
)
STREET_ALIGNMENT_UNCERTAINTY = re.compile(
    r"(?:the street['’]s alignment|the alignment of the street) cannot be confirmed\.?", re.I,
)
PEDESTRIAN_STREET_WIDTH_QUESTION = re.compile(
    r"¿cuál es (?:la anchura|el ancho) de la (?P<street>[^.!?;\n]+)\?", re.I,
)
PEDESTRIAN_STREET_WIDTH_UNCERTAINTY = re.compile(
    r"the width of the (?P<street>[^.!?;\n]+) cannot be confirmed\.?", re.I,
)
BUILDING_ACCESS_QUESTION = re.compile(
    r"¿cómo se accede al edificio de varias plantas desde (?:afuera|el exterior)\?", re.I,
)
BUILDING_ACCESS_UNCERTAINTY = re.compile(
    r"(?:no can confirm|(?:i|the witness) (?:cannot|can't) (?:confirm|determine)) "
    r"(?:the )?access (?:method )?to the multi[- ](?:story|storey) building "
    r"from (?:outside|the exterior)\.?\s*", re.I,
)
MALFORMED_CONFIRMATION = re.compile(r"^no can confirm\b", re.I)
COMPARATIVE_OPENNESS = re.compile(r"\buna zona más abierta\b", re.I)
BARE_OPEN_AREA = re.compile(r"\ban open area\b", re.I)
LATERAL_VISIBILITY = re.compile(r"\ba mi (izquierda|derecha),? se ve\b", re.I)
LATERAL_EXISTENCE = re.compile(r"\b(?:on|to) my (left|right),? (there is)\b", re.I)
LATERAL_SIDES = {"izquierda": "left", "derecha": "right"}
FACADE_SOURCE = re.compile(r"\bla fachada del edificio es\b", re.I)
RESTATED_BUILDING = re.compile(r"\bthere is a multi-(?:story|storey) building with\b", re.I)
BUILDING_MENTION = re.compile(r"\bbuildings?\b", re.I)
SPANISH_BUILDING_MENTION = re.compile(r"\bedificios?\b", re.I)
RESTATED_FACADE_SUBJECT_HEIGHT = re.compile(r"the(?P<height> multi-(?:story|storey)) building has ", re.I)
RAILING_SOURCE = re.compile(r"\b(?P<side>sobre|debajo de) la cafetería hay balcones con barandillas "
                            r"metálicas (?P<color>negras|blancas)\b", re.I)
MISPLACED_METAL = re.compile(r"\b(?P<side>above|below) the caf[eé],? there are "
                             r"(?P<balconies>metal balconies with (?P<color>black|white) railings)\b", re.I)
MISPLACED_STREET_SIDE = re.compile(r"\bmetal(?:lic)? bollards can be seen on the (?P<side>left|right) "
                                  r"side of the street alongside the sidewalks\b", re.I)
MISPLACED_BUILDING_SIDE = re.compile(r"on the (?P<side>left|right) side of the street,? there are "
                                    r"multi-(?:story|storey) buildings", re.I)
UNANCHORED_STREET_CONTINUATION = re.compile(r"\bthe street continues to the (?P<side>left|right) "
                                            r"between multi-(?:story|storey) buildings\b", re.I)
VAGUE_TREE_RELATION = re.compile(r"also (?:cannot|can't) confirm their type or their relation to the architecture", re.I)
VAGUE_PORTICO_BUILDING = re.compile(r"a (?P<color>white|beige) building with balconies and "
                                   r"(?:porticos|porticoes|arcades) with stone columns can be seen on the "
                                   r"(?P<side>left|right)", re.I)
VAGUE_BRICK_BUILDING = re.compile(r"a red building can be seen on the (?P<side>left|right) side of the "
                                 r"(?:plaza|square)", re.I)
STREET_BALCONY_UNCERTAINTY = re.compile(
    r"no puedo confirmar el tipo de (?:los )?balcones (?:que se ven|visibles) en la calle", re.I,
)
BARE_BALCONY_UNCERTAINTY = re.compile(r"the type of (?:the )?balconies cannot be confirmed", re.I)
BALCONY_UNCERTAINTY_METAL_RAILINGS = re.compile(
    r"the type of (?:the )?balconies(?P<qualifier> with metal(?:lic)? railings) cannot be (?:confirmed|specified)",
    re.I,
)
EXTRA_VISIBLE_BUILDING_SCOPE = re.compile(
    r"the buildings visible(?P<scope> on the street) are of several floors with (?P<tone>light|dark) fa[cç]ades",
    re.I,
)
VISIBLE_CONSTRUCTION_REPLY = re.compile(
    r"(?P<frame>the type of construction observed on the street is )"
    r"multi-(?:story|storey) buildings with (?P<tone>light|dark) fa[cç]ades",
    re.I,
)
EXTRA_BALCONY_BUILDING_SCOPE = re.compile(
    r"(?P<base>i (?:see|can see) multi-(?:story|storey) buildings with balconies)"
    r"(?P<scope> (?:surrounding the (?:square|plaza)|around the (?:square|plaza)|lining the street))(?=[.!?])",
    re.I,
)
EXTRA_INTERSECTION_SCOPE = re.compile(
    r"i (?:see|can see) (?P<width>narrow|wide) streets intersecting"
    r"(?P<scope> at the corner where the (?:curved|straight) fa[cç]ade (?:is|is located))", re.I,
)
FACING_FACADE_PAIR = re.compile(
    r"a (?P<visible>left|right)-facing fa[cç]ade is (?P<color>gr[ae]y|white|black) and ornate\. "
    r"i (?:cannot|can't) confirm what feature distinguishes the (?P<unknown>left|right)-facing fa[cç]ade\.", re.I,
)
UNANCHORED_FACADE_WITH_ENTRANCE = re.compile(
    r"a (?P<side>left|right) fa[cç]ade is (?P<color>gr[ae]y|white|black) and ornate,? "
    r"with an entrance featuring a (?P<sign>black|white) sign and (?P<windows>large|small) windows", re.I,
)
CORNER_FACADE_TONE = re.compile(
    r"the fa[cç]ade on the (?P<side>left|right) of the corner is (?P<tone>orange|reddish) in tone", re.I,
)
SENTENCE_PAIR = re.compile(r"(?P<known>[^.;!?]+)[.!?]\s+(?P<new>.+)")
UNAVAILABLE = {"decision": "not_evaluated", "reason": "INVALID_NATIVE_OUTPUT", "category": "structural_error"}
ADMISSION = "qwen-cartographic-contextual-v4-admission-v1"

_SPACE = constrained._SPACE
_UNIT = rf'\{{{_SPACE}"text"{constrained._COLON}{constrained._TEXT}{_SPACE}\}}'
FLEXIBLE_GRAMMAR = rf"{_SPACE}\[{_SPACE}(?:{_UNIT}(?:{constrained._SEPARATOR}{_UNIT})*)?{_SPACE}\]{_SPACE}"


def grammar(request):
    indices = request["turn_indices"]
    if indices == [0] and request["prompt_version"] == blocks.GROUNDED_BASE_PROMPT_VERSION:
        count = request["fragment_count"]
        if type(count) is not int or count < 1:
            raise blocks.BlockError("Número de fragmentos divergente")
        units = (rf"\[{_SPACE}{constrained._UNIT}" + rf"(?:{constrained._SEPARATOR}{constrained._UNIT})"
                 + f"{{{count - 1}}}" + rf"{_SPACE}\]")
        row = constrained._object(rf'"turn"{constrained._COLON}0', rf'"units"{constrained._COLON}{units}')
        return rf"{_SPACE}\[{_SPACE}{row}{_SPACE}\]{_SPACE}"
    if indices == [0] and request["prompt_version"] == blocks.CARTOGRAPHIC_PROMPT_VERSION:
        return constrained.GRAMMAR
    if (indices in ([1], [2], [3]) and request["prompt_version"] in blocks.TEXT_ONLY_UNITS_PROMPT_VERSIONS
            and request["arm"] == "flexible" and not request["recovery"]):
        return FLEXIBLE_GRAMMAR
    raise blocks.BlockError("Solicitud fuera del contrato contextual E0–E3")


def format_binding(request):
    return {"policy": ADMISSION, "grammar_sha256": blocks.text_digest(grammar(request))}


def verify_format(request, raw, proof):
    if (any(proof.get(key) != value for key, value in format_binding(request).items())
            or proof.get("stop_reason") != "eos" or proof.get("parser_can_end") is not True
            or proof.get("observed_eos_allowed") is not True):
        raise blocks.BlockError("EOS o gramática del recibo Qwen divergentes")
    return decode(request, raw)


def decode(request, raw):
    if re.fullmatch(grammar(request), raw) is None:
        raise blocks.BlockError("Salida fuera del contrato contextual E0–E3")
    rows = blocks.decode_cartographic(request, raw)
    if request["prompt_version"] == blocks.GROUNDED_BASE_PROMPT_VERSION and any(
            len(tuple(grounded.fragments(unit["text"]))) != 1 for unit in rows[0]["units"]):
        raise blocks.BlockError("El bloque E0 no conserva una unidad por fragmento")
    return rows


def _verdict(source, units, prior, active, *, source_bound=False):
    if active and not units and UNINFORMATIVE_ANSWER.fullmatch(source):
        return {"decision": "keep_previous", "reason": "NO_NEW_OBSERVATION", "category": "observer_uncertainty"}
    if prior:
        prior = [prior[0], *(text for text in prior[1:] if not UNINFORMATIVE_ANSWER.fullmatch(text))]
    result = lexicon.assess(source, units, prior_sources=prior, active_units=active)
    if source_bound:
        if result.get("reason") in {"UNVERIFIED", "HISTORY_UNVERIFIED"}:
            result = grounded.assess(source, units, prior, active) or result
        elif result["decision"] == "admit" and not active:
            # El cotejo agregado puede aceptar una permutación de observaciones;
            # E0 v6 compromete cada unidad con el fragmento de su propia posición.
            rows = grounded.aligned(source, units)
            if rows is None:
                result = {"decision": "terminal", "reason": "UNVERIFIED", "category": "lack_of_coverage"}
            else:
                result = {**result, "grounded_clauses": rows}
    return json.loads(blocks.canonical_bytes(result))


def observer_reply_for_comparison(original, turn):
    """Resuelve la respuesta elíptica solo con la pregunta y la plaza ya observada."""
    answer = turn["answer"]
    if not (SQUARE_SURFACE_QUESTION.fullmatch(turn["question"].strip())
            and STONE_SLABS_REPLY.fullmatch(answer.strip())):
        return answer
    facts, unknown = lexicon._parse((original,), "es")
    squares = [fact for fact in facts.elements() if fact.predicate in {"existence", "visibility"}
               and fact.arguments[:1] == ("square",)]
    if (unknown or len(squares) != 1 or squares[0].quantity != "1" or squares[0].negated
            or squares[0].modality != "asserted"):
        return answer
    return "La superficie de la plaza está pavimentada con " + answer.strip().lower().rstrip(".") + "."


def corner_building_abstention(original, turn, active):
    """Comprueba un único edificio de esquina ya observado y aún activo."""
    if not (CORNER_BUILDING_QUESTION.fullmatch(turn["question"].strip())
            and CORNER_BUILDING_ABSTENTION.fullmatch(turn["answer"].strip())):
        return False
    anchors = []
    for texts, language in (((original,), "es"), (active.values(), "en")):
        facts, unknown = lexicon._parse(tuple(texts), language)
        if unknown:
            return False
        corners = [fact for fact in facts.elements() if fact.arguments[:1] == ("corner_building",)]
        crossings = [fact for fact in facts.elements() if fact.predicate == "observer_at_intersection"]
        if (len(corners) != 1 or len(crossings) != 1
                or corners[0].predicate != "building_facade_shape"
                or any(fact.negated or fact.modality != "asserted" or fact.quantity not in (None, "1")
                       for fact in (*corners, *crossings))):
            return False
        anchors.append((corners[0], crossings[0]))
    return anchors[0] == anchors[1]


def sidewalk_colour_abstention(original, turn, active, units):
    if not UNINFORMATIVE_ANSWER.fullmatch(turn["answer"].strip()) or len(units) != 1:
        return False
    question = SIDEWALK_COLOUR_QUESTION.fullmatch(turn["question"].strip())
    report = SIDEWALK_COLOUR_UNCERTAINTY.fullmatch(units[0].strip())
    if not question or not report or bool(question["anchor"]) != bool(report["anchor"]):
        return False
    for texts, language in (((original,), "es"), (active.values(), "en")):
        facts, unknown = lexicon._parse(tuple(texts), language)
        streets = [fact for fact in facts if fact.arguments[:1] == ("street",) and not fact.negated
                   and fact.modality == "asserted" and fact.quantity in ("1", None)]
        pharmacies = [fact for fact in facts.elements() if fact.arguments[:1] == ("pharmacy",)
                      and fact.predicate in {"existence", "visibility"}]
        if unknown or not streets:
            return False
        if question["anchor"] and (len(pharmacies) != 1 or pharmacies[0].negated
                                   or pharmacies[0].modality != "asserted" or pharmacies[0].quantity != "1"):
            return False
    return True


def sidewalk_attribute_abstention(original, turn, active, units):
    question, answer = turn["question"].strip(), turn["answer"].strip()
    uncertainty = next((report for ask, reply, report in SIDEWALK_ABSTENTIONS
                        if ask.fullmatch(question) and reply.fullmatch(answer)), None)
    if uncertainty is None:
        return False
    if units and (len(units) != 1 or not uncertainty.fullmatch(units[0].strip())):
        return False
    anchor = lexicon.v4.baseline.Proposition("visible_bollards", ("between", "sidewalk", "roadway", "plural"))
    for texts, language in (((original,), "es"), (active.values(), "en")):
        facts, unknown = lexicon._parse(tuple(texts), language)
        sidewalks = [fact for fact in facts.elements() if "sidewalk" in fact.arguments]
        if unknown or sidewalks != [anchor]:
            return False
    return True


def multistorey_access_abstention(original, turn, active, units):
    if (len(units) != 1 or not UNINFORMATIVE_ANSWER.fullmatch(turn["answer"].strip())
            or not BUILDING_ACCESS_QUESTION.fullmatch(turn["question"].strip())
            or not BUILDING_ACCESS_UNCERTAINTY.fullmatch(units[0].strip())):
        return False
    expected = lexicon.v4.baseline.Proposition("multistorey_building", ("building", "visible"), quantity="1")
    for texts, language in (((original,), "es"), (active.values(), "en")):
        facts, unknown = lexicon._parse(tuple(texts), language)
        buildings = [fact for fact in facts.elements() if fact.predicate == expected.predicate]
        if unknown or buildings != [expected]:
            return False
    return True


def pedestrian_street_width_abstention(original, turn, active, units):
    if len(units) != 1 or not UNINFORMATIVE_ANSWER.fullmatch(turn["answer"].strip()):
        return False
    question = PEDESTRIAN_STREET_WIDTH_QUESTION.fullmatch(turn["question"].strip())
    report = PEDESTRIAN_STREET_WIDTH_UNCERTAINTY.fullmatch(units[0].strip())
    if not question or not report:
        return False
    source_facts, source_unknown = lexicon._parse((f"Veo una {question['street']}",), "es")
    target_facts, target_unknown = lexicon._parse((f"I see a {report['street']}",), "en")
    if source_unknown or target_unknown or source_facts != target_facts or source_facts.total() != 1:
        return False
    anchor, = source_facts
    if anchor.predicate != "pedestrian_street" or anchor.negated or anchor.modality != "asserted":
        return False
    for texts, language in (((original,), "es"), (active.values(), "en")):
        facts, unknown = lexicon._parse(tuple(texts), language)
        streets = [fact for fact in facts.elements()
                   if fact.predicate in {"pedestrian_street", "street_between_buildings"}
                   or fact.arguments[:1] == ("street",)]
        if unknown or streets != [anchor]:
            return False
    return True


def pharmacy_street_abstention(original, turn, active, units):
    question, answer = turn["question"].strip(), turn["answer"].strip()
    uninformative = UNINFORMATIVE_ANSWER.fullmatch(answer)
    if PHARMACY_STREET_WIDTH_QUESTION.fullmatch(question):
        if not (uninformative or PHARMACY_STREET_WIDTH_REPLY.fullmatch(answer)):
            return False
        if units and (len(units) != 1 or not PHARMACY_STREET_WIDTH_UNCERTAINTY.fullmatch(units[0].strip())):
            return False
    elif (len(units) != 1 or not uninformative or not PHARMACY_STREET_LANES_QUESTION.fullmatch(question)
          or not PHARMACY_STREET_LANES_UNCERTAINTY.fullmatch(units[0].strip())):
        return False
    anchors = []
    for texts, language in (((original,), "es"), (active.values(), "en")):
        facts, unknown = lexicon._parse(tuple(texts), language)
        streets = [fact for fact in facts.elements()
                   if fact.predicate in {"pedestrian_street", "street_between_buildings"}
                   or fact.arguments[:1] == ("street",)]
        pharmacies = [fact for fact in facts.elements() if fact.arguments[:1] == ("pharmacy",)
                      and fact.predicate in {"existence", "visibility"}]
        if (unknown or len(streets) != 1 or len(pharmacies) != 1
                or streets[0].quantity not in (None, "1") or pharmacies[0].quantity != "1"
                or any(fact.negated or fact.modality != "asserted" for fact in (*streets, *pharmacies))):
            return False
        anchors.append((streets[0], pharmacies[0]))
    return anchors[0] == anchors[1]


def street_alignment_abstention(original, turn, active, units):
    if not (STREET_ALIGNMENT_QUESTION.fullmatch(turn["question"].strip())
            and UNINFORMATIVE_ANSWER.fullmatch(turn["answer"].strip())):
        return False
    if units and (len(units) != 1 or not STREET_ALIGNMENT_UNCERTAINTY.fullmatch(units[0].strip())):
        return False
    anchors = []
    for texts, language in (((original,), "es"), (active.values(), "en")):
        facts, unknown = lexicon._parse(tuple(texts), language)
        streets = [fact for fact in facts.elements()
                   if fact.predicate in {"observer_on_paved_street", "pedestrian_street", "street_between_buildings"}
                   or fact.arguments[:1] == ("street",)]
        if unknown or len(streets) != 1:
            return False
        street, = streets
        if street.negated or street.modality != "asserted" or street.quantity not in (None, "1"):
            return False
        anchors.append(street)
    return anchors[0] == anchors[1]


def anchored_abstention(original, turn, active, units=()):
    if (sidewalk_colour_abstention(original, turn, active, units)
            or sidewalk_attribute_abstention(original, turn, active, units)
            or multistorey_access_abstention(original, turn, active, units)
            or pedestrian_street_width_abstention(original, turn, active, units)
            or pharmacy_street_abstention(original, turn, active, units)
            or street_alignment_abstention(original, turn, active, units)):
        return True
    if corner_building_abstention(original, turn, active):
        return not units or len(units) == 1 and REPORTED_CORNER_ABSTENTION.fullmatch(units[0].strip()) is not None
    question = PHARMACY_SIGN_QUESTION.fullmatch(turn["question"].strip())
    answer = turn["answer"].strip().removesuffix(".").casefold()
    if question is None or answer != "no puedo confirmar si " + question["claim"].casefold():
        return False
    if units:
        report = REPORTED_PHARMACY_SIGN_ABSTENTION.fullmatch(units[0].strip()) if len(units) == 1 else None
        if report is None or any(PHARMACY_SIGN_COLORS[question[role].casefold()] != report[role].casefold()
                                 for role in ("sign_color", "text_color")):
            return False
    anchors = []
    for texts, language in (((original,), "es"), (active.values(), "en")):
        facts, unknown = lexicon._parse(tuple(texts), language)
        pharmacies = [fact for fact in facts.elements() if fact.predicate in {"existence", "visibility"}
                      and fact.arguments[:1] == ("pharmacy",)]
        if (unknown or len(pharmacies) != 1 or pharmacies[0].quantity != "1" or pharmacies[0].negated
                or pharmacies[0].modality != "asserted"):
            return False
        anchors.append(pharmacies[0])
    return anchors[0] == anchors[1]


def prior_observations(original, history, active):
    return [original, *(observer_reply_for_comparison(original, item) for item in history
                        if not anchored_abstention(original, item, active))]


def _source_evidence(source):
    by_fact = defaultdict(list)
    entities = []
    for clause in CLAUSE.finditer(source):
        facts, unknown = lexicon._parse((clause[0],), "es")
        if unknown or facts.total() != 1:
            continue
        fact, = facts
        mentions = []
        for match in SOURCE_FORM.finditer(source, *clause.span()):
            sense, plural = SOURCE_FORMS[match[0].casefold()]
            proposition = {**asdict(fact), "arguments": list(fact.arguments)}
            mention = {"sense": sense, "plural": plural, "literal": match[0], "span": list(match.span()),
                       "clause_span": list(clause.span()), "proposition": proposition}
            mentions.append(mention)
            entities.append(mention)
        by_fact[fact].append(mentions)
    return entities, by_fact


def _replacement(clause, by_fact):
    original, unknown = lexicon._parse((clause,), "en")
    if not unknown and original and all(fact in by_fact for fact in original):
        return None
    proposals = []
    for match in WRONG_FORM.finditer(clause):
        (sense, plural), text = RULES[match[0].casefold()]
        start, end = match.span()
        if match[0][0].isupper():
            text = text[0].upper() + text[1:]
        if article := ARTICLE.search(clause, 0, start):
            indefinite = "an" if text[0].lower() in "aeiou" else "a"
            if article[1].lower() != indefinite:
                start = article.start()
                text = (indefinite.capitalize() if article[1][0].isupper() else indefinite) + article[2] + text
        corrected = clause[:start] + text + clause[end:]
        # La sustitución léxica y la reparación de una negación incompleta
        # pueden afectar a la misma cláusula. Los dos cambios se registran por separado.
        if any(fact.modality == "unconfirmed" for fact in by_fact):
            corrected = MALFORMED_CONFIRMATION.sub("I cannot confirm", corrected, count=1)
        facts, unknown = lexicon._parse((corrected,), "en")
        if unknown or facts.total() != 1:
            continue
        fact, = facts
        occurrences = by_fact.get(fact, ())
        if len(occurrences) != 1:
            continue
        witnesses = [mention for mention in occurrences[0] if (mention["sense"], mention["plural"]) == (sense, plural)]
        if len(witnesses) == 1:
            proposals.append((start, end, text, witnesses[0]))
    return proposals[0] if len(proposals) == 1 else None


def _normalize_text(text, by_fact, unit, changes):
    offsets = []
    for clause in CLAUSE.finditer(text):
        replacement = _replacement(clause[0], by_fact)
        if replacement is None:
            continue
        left, right, new, witness = replacement
        start, end = clause.start() + left, clause.start() + right
        offsets.append((start, end, new))
        changes.append({"unit": unit, "span": [start, end], "from": text[start:end], "to": new, "source": witness})
    for start, end, new in reversed(offsets):
        text = text[:start] + new + text[end:]
    return text


def _restore_openness(text, source, unit, changes):
    witnesses = list(COMPARATIVE_OPENNESS.finditer(source))
    candidates = list(BARE_OPEN_AREA.finditer(text))
    if len(witnesses) != 1 or len(candidates) != 1:
        return text
    witness, = witnesses
    phrase, = candidates
    replacement = "A more open area" if phrase[0][0].isupper() else "a more open area"
    changes.append({"unit": unit, "span": list(phrase.span()), "from": phrase[0], "to": replacement,
                    "source": {"literal": witness[0], "span": list(witness.span())}})
    return text[:phrase.start()] + replacement + text[phrase.end():]


def _restore_lateral_visibility(text, source, unit, changes):
    witnesses = list(LATERAL_VISIBILITY.finditer(source))
    candidates = list(LATERAL_EXISTENCE.finditer(text))
    if len(witnesses) != 1 or len(candidates) != 1:
        return text
    witness, = witnesses
    phrase, = candidates
    if LATERAL_SIDES[witness[1].casefold()] != phrase[1].casefold():
        return text
    start, end = phrase.span(2)
    replacement = "I can see"
    changes.append({"unit": unit, "span": [start, end], "from": phrase[2], "to": replacement,
                    "source": {"literal": witness[0], "span": list(witness.span())}})
    return text[:start] + replacement + text[end:]


def _omit_repeated_assertion(text, source, active):
    pair = SENTENCE_PAIR.fullmatch(text)
    if pair is None:
        return None
    origin, unknown_source = lexicon._parse((source,), "es")
    previous, unknown_active = lexicon._parse(active.values(), "en")
    if unknown_source or unknown_active:
        return None
    repeated, new = lexicon.repeated_assertion_with_new_uncertainty(origin, previous)
    if not new:
        return None
    if (lexicon._parse((pair["known"],), "en") != (repeated, [])
            or lexicon._parse((pair["new"],), "en") != (new, [])):
        return None
    end = pair.start("new")
    return end, {"unit": 0, "span": [0, end], "from": text[:end], "to": "",
                 "source": {"literal": source, "active_assertions": [asdict(fact) for fact in repeated]}}


def _restore_architectural_scope(text, source, active, unit, changes):
    edits = []
    active_text = " ".join(active.values())
    witness = FACADE_SOURCE.search(source)
    buildings = list(RESTATED_BUILDING.finditer(text))
    if witness and len(buildings) == len(BUILDING_MENTION.findall(active_text)) == 1:
        known, pending = lexicon._parse(active.values(), "en")
        if not pending and sum(count for fact, count in known.items() if fact.predicate == "multistorey_building") == 1:
            mention, = buildings
            edits.append((mention.span(), "The building has", witness))
    visual = list(RAILING_SOURCE.finditer(source))
    translated = list(MISPLACED_METAL.finditer(text))
    if len(visual) == len(translated) == 1:
        witness, = visual
        mention, = translated
        if (lexicon.v4.CAFE_RELATIONS[witness["side"].casefold()] == mention["side"].casefold()
                and {"negras": "black", "blancas": "white"}[witness["color"].casefold()] == mention["color"].casefold()):
            edits.append((mention.span("balconies"), f"balconies with {mention['color']} metal railings", witness))
    for (start, end), replacement, witness in sorted(edits, reverse=True):
        changes.append({"unit": unit, "span": [start, end], "from": text[start:end], "to": replacement,
                        "source": {"literal": witness[0], "span": list(witness.span())}})
        text = text[:start] + replacement + text[end:]
    return text


def _drop_known_facade_subject_height(text, source, original, active, unit, changes):
    subject = RESTATED_FACADE_SUBJECT_HEIGHT.match(text)
    if subject is None:
        return text
    start, end = subject.span("height")
    corrected = text[:start] + text[end:]
    patterns = lexicon.v4.FACADE_GROUND_FLOOR
    witness_clause = source.strip().removesuffix(".").casefold()
    report_clause = corrected.strip().removesuffix(".").casefold()
    if not patterns["es"].fullmatch(witness_clause) or not patterns["en"].fullmatch(report_clause):
        return text
    if lexicon.v4._architectural_details(witness_clause, "es") != lexicon.v4._architectural_details(report_clause, "en"):
        return text
    active_text = " ".join(active.values())
    if len(SPANISH_BUILDING_MENTION.findall(original)) != 1 or len(BUILDING_MENTION.findall(active_text)) != 1:
        return text
    original_facts, original_pending = lexicon._parse((original,), "es")
    active_facts, active_pending = lexicon._parse(active.values(), "en")
    height = lexicon.v4.baseline.Proposition("multistorey_building", ("building", "visible"), quantity="1")
    if original_pending or active_pending or original_facts[height] != 1 or active_facts[height] != 1:
        return text
    changes.append({"unit": unit, "span": [start, end], "from": text[start:end], "to": "",
                    "source": {"literal": source, "span": [0, len(source)], "e0": {
                        "original_sha256": blocks.text_digest(original),
                        "active_unit_sha256": {key: blocks.text_digest(value) for key, value in active.items()},
                        "proposition": {**asdict(height), "arguments": list(height.arguments)},
                    }}})
    return corrected


def _restore_street_stretch(text, source, unit, changes):
    source_clauses = list(CLAUSE.finditer(source))
    street_continuation = lexicon.v4.STREET_CONTINUATION["es"]
    building_uncertainty = lexicon.v4.STREET_BUILDING_FEATURES_UNCERTAINTY["es"]
    has_building_uncertainty = any(building_uncertainty.fullmatch(clause[0].strip().casefold())
                                   for clause in source_clauses)
    for source_pattern, target_pattern, translated in (
        (lexicon.v4.STREET_STRETCH_BOLLARDS["es"], MISPLACED_STREET_SIDE,
         "There are metal bollards along the sidewalks in the stretch of street continuing to my {side}"),
        (street_continuation, MISPLACED_BUILDING_SIDE,
         "To my {side}, the street continues between multi-story buildings"),
        (street_continuation, UNANCHORED_STREET_CONTINUATION,
         "To my {side}, the street continues between multi-story buildings"),
    ):
        if source_pattern is street_continuation and has_building_uncertainty:
            continue
        clauses = [(clause, witness) for clause in source_clauses
                   if (witness := source_pattern.fullmatch(clause[0].strip().lower()))]
        targets = list(target_pattern.finditer(text))
        if len(clauses) != 1 or len(targets) != 1:
            continue
        (clause, witness), = clauses
        mention, = targets
        side = LATERAL_SIDES[witness["side"]]
        if mention["side"].casefold() != side:
            continue
        replacement = translated.format(side=side)
        start, end = mention.span()
        changes.append({"unit": unit, "span": [start, end], "from": mention[0], "to": replacement,
                        "source": {"literal": clause[0], "span": list(clause.span())}})
        return text[:start] + replacement + text[end:]
    return text


def _restore_tree_relation(text, source, unit, changes):
    source_pair = list(CLAUSE.finditer(source))
    target_pair = list(CLAUSE.finditer(text))
    if len(source_pair) != 2 or len(target_pair) != 2:
        return text
    source_anchor, witness = source_pair
    target_anchor, candidate = target_pair
    if (not lexicon.v4.TREE_STREET_EXISTENCE["es"].fullmatch(source_anchor[0].strip().lower())
            or not lexicon.v4.TREE_ATTRIBUTES_UNCERTAINTY["es"].fullmatch(witness[0].strip().lower())
            or not lexicon.v4.TREE_STREET_EXISTENCE["en"].fullmatch(target_anchor[0].strip().lower())
            or not VAGUE_TREE_RELATION.fullmatch(candidate[0].strip())):
        return text
    start = candidate.start() + len(candidate[0]) - len(candidate[0].lstrip())
    end = candidate.start() + len(candidate[0].rstrip())
    replacement = "I also cannot confirm their type or their position relative to the buildings"
    changes.append({"unit": unit, "span": [start, end], "from": text[start:end], "to": replacement,
                    "source": {"literal": witness[0], "span": list(witness.span())}})
    return text[:start] + replacement + text[end:]


def _restore_portico_building(text, source, unit, changes):
    source_pattern = lexicon.v4.LATERAL_PORTICO_BUILDING["es"]
    sources = list(CLAUSE.finditer(source))
    targets = list(CLAUSE.finditer(text))
    if len(sources) != 1 or len(targets) != 1:
        return text
    clause, = sources
    candidate, = targets
    witness = source_pattern.fullmatch(clause[0].strip().lower())
    mention = VAGUE_PORTICO_BUILDING.fullmatch(candidate[0].strip())
    if not witness or not mention:
        return text
    side = LATERAL_SIDES[witness["side"]]
    color = "white" if witness["color"] == "blanca" else witness["color"]
    if (mention["side"].casefold(), mention["color"].casefold()) != (side, color):
        return text
    replacement = (f"To my {side}, there is a building with a {color} facade, "
                   "balconies and porticos with stone columns")
    start = candidate.start() + len(candidate[0]) - len(candidate[0].lstrip())
    end = candidate.start() + len(candidate[0].rstrip())
    changes.append({"unit": unit, "span": [start, end], "from": text[start:end], "to": replacement,
                    "source": {"literal": clause[0], "span": list(clause.span())}})
    return text[:start] + replacement + text[end:]


def _repair_tree_arch_auxiliary(text, source, unit, changes):
    rules = lexicon.v4.TREE_ARCH_EXISTENCE
    original, corrected = "No can confirm", "I cannot confirm"
    if not text.startswith(original) or not rules["es"].fullmatch(source.strip().rstrip(".").lower()):
        return text
    result = corrected + text[len(original):]
    if not rules["en"].fullmatch(result.strip().rstrip(".").lower()):
        return text
    changes.append({"unit": unit, "span": [0, len(original)], "from": original, "to": corrected,
                    "source": {"literal": source, "span": [0, len(source)]}})
    return result


def _restore_brick_tower(text, source, unit, changes):
    literal = source.strip().removesuffix(".")
    witness = lexicon.v4.DESCRIBED_BRICK_TOWER["es"].fullmatch(literal.casefold())
    report = REPORTED_BRICK_TOWER.fullmatch(text)
    if (witness is None or report is None
            or lexicon.v4.TOWER_HEIGHTS[witness["height"]] != lexicon.v4.TOWER_HEIGHTS[report["height"].casefold()]):
        return text
    start, end = report.span("material")
    replacement = "reddish-brick"
    source_start = source.index(literal)
    changes.append({"unit": unit, "span": [start, end], "from": text[start:end], "to": replacement,
                    "source": {"literal": literal, "span": [source_start, source_start + len(literal)]}})
    return text[:start] + replacement + text[end:]


def _restore_background_clock_tower(text, source, unit, changes):
    observed, reported = list(CLAUSE.finditer(source)), list(CLAUSE.finditer(text))
    if not observed or not reported:
        return text
    clause, target = observed[0], reported[0]
    witness = lexicon.v4.BACKGROUND_CLOCK_TOWER["es"].fullmatch(clause[0].lower())
    report = REPORTED_BACKGROUND_CLOCK_TOWER.fullmatch(target[0])
    if (witness is None or report is None
            or lexicon.v4.TOWER_HEIGHTS[witness["height"]] != lexicon.v4.TOWER_HEIGHTS[report["height"].casefold()]):
        return text
    replacement = report[0]
    if witness["tone"] == "rojizo" and report["material"].casefold() in {"red brick", "red-brick"}:
        start, end = report.span("material")
        replacement = replacement[:start] + "reddish brick" + replacement[end:]
    if report["verb"].casefold() == "there is":
        replacement = "I can see" + replacement[len(report["verb"]):]
    if replacement == target[0]:
        return text
    changes.append({"unit": unit, "span": list(target.span()), "from": target[0], "to": replacement,
                    "source": {"literal": clause[0], "span": list(clause.span())}})
    return text[:target.start()] + replacement + text[target.end():]


def _restore_prominent_background_clock_tower(text, source, unit, changes):
    pattern = lexicon.v4.PROMINENT_BACKGROUND_CLOCK_TOWER["es"]
    witness = pattern.fullmatch(source.removesuffix(".").casefold())
    report = DISTANT_CLOCK_TOWER_VISIBILITY_REPORT.fullmatch(text)
    if witness is None or report is None:
        return text
    heights, tones = lexicon.v4.TOWER_HEIGHTS, lexicon.v4.TOWER_TONES
    height = report["height"].casefold()
    tone = tones[witness["tone"]]
    reported_tone = tones[report["tone"].casefold()]
    if heights[witness["height"]] != heights[height]:
        return text
    if reported_tone != tone and (reported_tone, tone) != ("red", "reddish"):
        return text
    replacement = f"A {height} {tone} brick tower with a clock stands out in the background."
    changes.append({"unit": unit, "span": [0, len(text)], "from": text, "to": replacement,
                    "source": {"literal": source, "span": [0, len(source)]}})
    return replacement


def _restore_brick_building(text, source, unit, changes):
    source_pattern = lexicon.v4.LATERAL_BRICK_BUILDING["es"]
    sources = list(CLAUSE.finditer(source))
    targets = list(CLAUSE.finditer(text))
    if len(sources) != 1 or len(targets) != 1:
        return text
    clause, = sources
    candidate, = targets
    witness = source_pattern.fullmatch(clause[0].strip().lower())
    mention = VAGUE_BRICK_BUILDING.fullmatch(candidate[0].strip())
    if not witness or not mention or LATERAL_SIDES[witness["side"]] != mention["side"].casefold():
        return text
    side = LATERAL_SIDES[witness["side"]]
    start = candidate.start() + len(candidate[0]) - len(candidate[0].lstrip())
    end = candidate.start() + len(candidate[0].rstrip())
    replacement = f"To my {side}, I can see a reddish brick building"
    changes.append({"unit": unit, "span": [start, end], "from": text[start:end], "to": replacement,
                    "source": {"literal": clause[0], "span": list(clause.span())}})
    return text[:start] + replacement + text[end:]


def _restore_street_balcony_uncertainty(text, source, unit, changes):
    witness = STREET_BALCONY_UNCERTAINTY.fullmatch(source.rstrip("."))
    phrase = BARE_BALCONY_UNCERTAINTY.fullmatch(text.rstrip("."))
    if witness is None or phrase is None:
        return text
    replacement = "The type of the balconies visible on the street cannot be confirmed"
    changes.append({"unit": unit, "span": list(phrase.span()), "from": phrase[0], "to": replacement,
                    "source": {"literal": witness[0], "span": list(witness.span())}})
    return replacement + text[phrase.end():]


def _remove_known_balcony_qualifier(text, source, active, unit, changes):
    witness = lexicon.v4.BALCONY_TYPE_UNSCOPED["es"].fullmatch(source.rstrip(".").casefold())
    phrase = BALCONY_UNCERTAINTY_METAL_RAILINGS.fullmatch(text.rstrip("."))
    if witness is None or phrase is None:
        return text
    known = lexicon.v4.VISIBLE_METAL_RAILINGS["en"]
    if not any(known.fullmatch(clause[0].strip().casefold())
               for previous in active.values() for clause in CLAUSE.finditer(previous)):
        return text
    start, end = phrase.span("qualifier")
    changes.append({"unit": unit, "span": [start, end], "from": text[start:end], "to": "",
                    "source": {"literal": source[:witness.end()], "span": list(witness.span())}})
    return text[:start] + text[end:]


def _restated_stone_arch_location(text, source, active, unit, changes):
    source_clause, target_clause = CLAUSE.match(source), CLAUSE.match(text)
    if source_clause is None or target_clause is None:
        return text
    witness = lexicon.v4.ARCH_BELOW_BUILDING["es"].fullmatch(source_clause[0].casefold())
    report = REPORTED_STONE_ARCH_LOCATION.fullmatch(target_clause[0])
    if witness is None or report is None:
        return text
    facts, unknown = lexicon._parse(active.values(), "en")
    arches = [fact for fact in facts if fact.arguments[:1] == ("arch",)]
    if (unknown or len(arches) != 1
            or arches[0] != lexicon.v4.baseline.Proposition("visibility", ("arch", "", "stone", ""), quantity="1")):
        return text
    replacement = f"It is a {report['size'].lower()} arch {report['relation'].lower()} {report['building'].lower()}"
    changes.append({"unit": unit, "span": list(target_clause.span()), "from": target_clause[0], "to": replacement,
                    "source": {"literal": source_clause[0], "span": list(source_clause.span())}})
    return replacement + text[target_clause.end():]


def _restore_background_building_details(text, source, unit, changes):
    literal = source.removesuffix(".")
    witness = lexicon.v4.BACKGROUND_BUILDINGS["es"].fullmatch(literal.casefold())
    report = BACKGROUND_BUILDINGS_REPORT.fullmatch(text.removesuffix("."))
    if witness is None or report is None:
        return text
    replacement = ("In the background, I see reddish brick buildings with balconies "
                   "and a monumental building made of light-colored stone")
    changes.append({"unit": unit, "span": list(report.span()), "from": report[0], "to": replacement,
                    "source": {"literal": literal, "span": list(witness.span())}})
    return replacement + text[report.end():]


def _remove_unstated_facade_scope(text, source, question, unit, changes):
    literal = source.rstrip(".")
    witness = lexicon.v4.VISIBLE_BUILDINGS_WITH_FACADES["es"].fullmatch(literal.casefold())
    if witness is None:
        return text
    expected_tone = {"claras": "light", "oscuras": "dark"}[witness["tone"]]
    phrase = EXTRA_VISIBLE_BUILDING_SCOPE.fullmatch(text.rstrip("."))
    if phrase is not None:
        scope, replacement = "scope", ""
    elif question == "¿Qué tipo de construcción se observa en la calle?":
        phrase = VISIBLE_CONSTRUCTION_REPLY.fullmatch(text.rstrip("."))
        scope, replacement = "frame", "I can see "
    if phrase is None or phrase["tone"].casefold() != expected_tone:
        return text
    start, end = phrase.span(scope)
    changes.append({"unit": unit, "span": [start, end], "from": text[start:end], "to": replacement,
                    "source": {"literal": literal, "span": [0, len(literal)]}})
    return text[:start] + replacement + text[end:]


def _remove_unstated_building_relation(text, source, question, unit, changes):
    literal = source.strip().removesuffix(".")
    replacement = None
    if (CORNER_BUILDING_QUESTION.fullmatch(question.strip())
            and lexicon.v4.VISIBLE_RESIDENTIAL_BUILDINGS["es"].fullmatch(literal.casefold())
            and (report := REPORTED_CORNER_BUILDINGS.fullmatch(text))):
        replacement = "I see " + report["observed"].lower() + "."
    elif (SQUARE_BUILDING_QUESTION.fullmatch(question.strip())
          and lexicon.v4.VISIBLE_HISTORIC_BRICK_BUILDING["es"].fullmatch(literal.casefold())
          and (report := REPORTED_SQUARE_BUILDING.fullmatch(text))):
        replacement = f"I can see a {report['size'].lower()} historic building made of reddish brick."
    elif (SQUARE_BUILDING_QUESTION.fullmatch(question.strip())
          and lexicon.v4.VISIBLE_FACADE_WINDOWS_BALCONIES["es"].fullmatch(literal.casefold())
          and (report := REPORTED_SQUARE_FACADE_DETAILS.fullmatch(text))):
        replacement = "I can see a building with" + text[report.end("scope"):]
    if replacement is not None:
        changes.append({"unit": unit, "span": [0, len(text)], "from": text, "to": replacement,
                        "source": {"literal": source, "span": [0, len(source)]}})
        return replacement
    witness_clause, candidate_clause = CLAUSE.match(source), CLAUSE.match(text)
    if witness_clause is None or candidate_clause is None:
        return text
    witness = lexicon.BUILDING_GROUP["es"].fullmatch(witness_clause[0].casefold())
    candidate = lexicon.BUILDING_GROUP["en"].fullmatch(candidate_clause[0].casefold())
    if witness is None or witness["scope"] or candidate is None or not candidate["scope"]:
        return text
    start, end = candidate.span("scope")
    changes.append({"unit": unit, "span": [start, end], "from": text[start:end], "to": "",
                    "source": {"literal": witness_clause[0], "span": list(witness_clause.span())}})
    return text[:start] + text[end:]


def _remove_unstated_balcony_scope(text, source, unit, changes):
    literal = re.match(r"[^.;!?]+", source)
    phrase = EXTRA_BALCONY_BUILDING_SCOPE.match(text)
    if (literal is None or phrase is None
            or not lexicon.v4.MULTISTOREY_BALCONIES["es"].fullmatch(literal[0].strip().casefold())):
        return text
    start, end = phrase.span("scope")
    changes.append({"unit": unit, "span": [start, end], "from": phrase["scope"], "to": "",
                    "source": {"literal": literal[0], "span": list(literal.span())}})
    return text[:start] + text[end:]


def _remove_unstated_intersection_scope(text, source, unit, changes):
    literal = source.rstrip(".")
    witness = lexicon.v4.VISIBLE_STREET_INTERSECTION["es"].fullmatch(literal.casefold())
    candidate = EXTRA_INTERSECTION_SCOPE.fullmatch(text.rstrip("."))
    if witness is None or candidate is None or lexicon.v4.STREET_WIDTHS[witness["width"]] != candidate["width"].lower():
        return text
    start, end = candidate.span("scope")
    changes.append({"unit": unit, "span": [start, end], "from": candidate["scope"], "to": "",
                    "source": {"literal": literal, "span": [0, len(literal)]}})
    return text[:start] + text[end:]


def _restore_facade_positions(text, source, unit, changes):
    candidate = FACING_FACADE_PAIR.fullmatch(text)
    pair = SENTENCE_PAIR.fullmatch(source.rstrip(".").casefold())
    if candidate is None or pair is None:
        return text
    visible = lexicon.v4.ORNATE_FACADE_POSITION["es"].fullmatch(pair["known"])
    uncertain = lexicon.v4.FACADE_FEATURE_UNCERTAINTY["es"].fullmatch(pair["new"])
    if visible is None or uncertain is None:
        return text
    side, other = LATERAL_SIDES[visible["side"]], LATERAL_SIDES[uncertain["side"]]
    color = lexicon.v4.STONE_COLORS[visible["color"]]
    if (side == other or (side, other, color) != (candidate["visible"].casefold(), candidate["unknown"].casefold(),
                                                 lexicon.v4.STONE_COLORS[candidate["color"].casefold()])):
        return text
    replacement = (f"To my {side}, an ornate {color} facade is visible. "
                   f"I cannot confirm what feature stands out on the facade to my {other}.")
    changes.append({"unit": unit, "span": [0, len(text)], "from": text, "to": replacement,
                    "source": {"literal": source, "span": [0, len(source)]}})
    return replacement


def _anchor_facade_with_entrance(text, source, unit, changes):
    source_clause, target_clause = CLAUSE.match(source), CLAUSE.match(text)
    if source_clause is None or target_clause is None:
        return text
    witness = lexicon.v4.ORNATE_FACADE_WITH_ENTRANCE["es"].fullmatch(source_clause[0].casefold())
    candidate = UNANCHORED_FACADE_WITH_ENTRANCE.fullmatch(target_clause[0])
    if witness is None or candidate is None:
        return text
    side, color = LATERAL_SIDES[witness["side"]], lexicon.v4.STONE_COLORS[witness["color"]]
    sign, windows = lexicon.v4.SIGN_COLORS[witness["sign"]], lexicon.v4.WINDOW_SIZES[witness["windows"]]
    if (side, color, sign, windows) != (candidate["side"].casefold(),
            lexicon.v4.STONE_COLORS[candidate["color"].casefold()], candidate["sign"].casefold(),
            candidate["windows"].casefold()):
        return text
    replacement = f"To my {side}, an ornate {color} facade is visible, with an entrance with a {sign} sign and {windows} windows"
    changes.append({"unit": unit, "span": list(target_clause.span()), "from": target_clause[0], "to": replacement,
                    "source": {"literal": source_clause[0], "span": list(source_clause.span())}})
    return replacement + text[target_clause.end():]


def _restore_deictic_facade_tone(text, source, unit, changes):
    literal = source.rstrip(".")
    witness = lexicon.v4.DEICTIC_FACADE_TONE["es"].fullmatch(literal.casefold())
    candidate = CORNER_FACADE_TONE.fullmatch(text.rstrip("."))
    if witness is None or candidate is None:
        return text
    side, tone = LATERAL_SIDES[witness["side"]], lexicon.v4.DEICTIC_FACADE_TONES[witness["tone"]]
    if (side, tone) != (candidate["side"].casefold(), candidate["tone"].casefold()):
        return text
    replacement = f"The facade of the building to my {side} is {tone} in tone"
    changes.append({"unit": unit, "span": list(candidate.span()), "from": candidate[0], "to": replacement,
                    "source": {"literal": literal, "span": [0, len(literal)]}})
    return replacement + text[candidate.end():]


def assess(inp, raw):
    """Devuelve un recibo de una salida nativa. El consumidor usa solo admitted_units."""
    return _assess(inp, raw)


def assess_verified(inp, raw, proof):
    """Comprueba EOS y gramática, y conserva la decodificación para evaluar el literal."""
    return _assess(inp, raw, decoded=verify_format(inp["request"], raw, proof))


def _assess(inp, raw, *, decoded=None):
    state, turns, request = (inp[key] for key in ("state", "turns", "request"))
    history, active = blocks._replay(state)
    turn = len(history) + 1 if turns else 0
    if (request["context_sha256"] != blocks.digest(state) or request["turns_sha256"] != blocks.digest(turns)
            or request["prompt_sha256"] != blocks.text_digest(request["prompt"])
            or request["turn_indices"] != [turn] or not 0 <= turn <= 3
            or len(turns) != bool(turn) or bool(turn) != bool(state["events"])):
        raise blocks.BlockError("Turno o fuente ajenos a la solicitud sellada")
    original = state["original"]["literal"]
    source = turns[0]["answer"] if turn else original
    comparison = observer_reply_for_comparison(original, turns[0]) if turn else source
    prior = prior_observations(original, history, active) if turn else []
    receipt = {"policy": POLICY, "turn": turn, "source": source, "raw_output": raw, "identified_entities": [],
               "original_verdict": None, "changes_proposed": [], "proposed_output": None,
               "changes_applied": False, "corrected_output": None, "admitted_units": None}
    try:
        row, = decode(request, raw) if decoded is None else decoded
    except (ValueError, TypeError) as error:
        return {**receipt, "structural": {"decision": "reject", "detail": str(error)}, "final_verdict": UNAVAILABLE.copy()}
    units = [unit["text"] for unit in row["units"]]
    source_bound = request["prompt_version"] in {blocks.GROUNDED_BASE_PROMPT_VERSION, blocks.GROUNDED_UNITS_PROMPT_VERSION}
    initial = _verdict(comparison, units, prior, active, source_bound=source_bound)
    if comparison != source:
        receipt["literal_question_binding"] = {"question": turns[0]["question"], "source_for_comparison": comparison}
    entities, by_fact = _source_evidence(source)
    receipt.update(identified_entities=entities, structural={"decision": "accept"}, original_verdict=initial,
                   final_verdict=initial)
    bound_abstention = turn and anchored_abstention(original, turns[0], active, units)
    if bound_abstention and not units:
        return {**receipt, "admitted_units": [], "final_verdict": _verdict("No puedo confirmarlo.", [], prior, active)}
    if bound_abstention or (turn and UNINFORMATIVE_ANSWER.fullmatch(source) and len(units) == 1
            and (units[0].strip().removesuffix(".").casefold() == source.strip().removesuffix(".").casefold()
                 or UNINFORMATIVE_TRANSLATION.fullmatch(units[0].strip())
                 or (not source_bound and REPORTED_UNCERTAINTY.fullmatch(units[0]))
                 or (SQUARE_SURFACE_QUESTION.fullmatch(turns[0]["question"].strip())
                     and SQUARE_SURFACE_UNCERTAINTY.fullmatch(units[0]))
                 or (CLOCK_TOWER_FLOORS_QUESTION.fullmatch(turns[0]["question"].strip())
                     and CLOCK_TOWER_FLOORS_UNCERTAINTY.fullmatch(units[0])))):
        # La incertidumbre del observador queda literal en el diálogo, sin añadir rasgos al recuperador.
        text = units[0]
        change = {"unit": 0, "span": [0, len(text)], "from": text, "to": "",
                  "source": {"literal": source, "span": [0, len(source)]}}
        return {**receipt, "changes_proposed": [change], "changes_applied": True,
                "proposed_output": "[]", "corrected_output": "[]", "admitted_units": [],
                "final_verdict": _verdict("No puedo confirmarlo." if bound_abstention else source, [], prior, active)}
    if initial["decision"] in {"admit", "apply_correction", "keep_previous"}:
        trimmed = [text.strip(" ") for text in units]
        if trimmed == units:
            return {**receipt, "admitted_units": units}
        native = json.loads(raw)
        items = native if turn else native[0]["units"]
        for index, (item, text) in enumerate(zip(items, trimmed, strict=True)):
            if item["text"] != text:
                before = item["text"]
                receipt["changes_proposed"].append({
                    "unit": index, "span": [0, len(before)], "from": before, "to": text,
                    "source": {"literal": source, "span": [0, len(source)]},
                })
                item["text"] = text
        amended = json.dumps(native, ensure_ascii=False)
        new_row, = decode(request, amended)
        normalized = [unit["text"] for unit in new_row["units"]]
        verdict = _verdict(comparison, normalized, prior, active, source_bound=source_bound)
        receipt.update(proposed_output=amended, final_verdict=verdict)
        if verdict != initial:
            return receipt
        return {**receipt, "changes_applied": True, "corrected_output": amended, "admitted_units": normalized}
    if source_bound:
        # Conservar la propuesta exacta para el contraste prospectivo. Reasignar
        # adjetivos o reparar una relación a posteriori ocultaría el error nativo.
        return receipt
    reason = initial.get("reason")
    if reason not in {"UNVERIFIED", "SEMANTIC_MISMATCH", "DUPLICATE_OR_MIXED_TURN"}:
        return receipt

    native = json.loads(raw)
    items = native if turn else native[0]["units"]
    changes = receipt["changes_proposed"]
    for index, item in enumerate(items):
        text = item["text"]
        if reason == "DUPLICATE_OR_MIXED_TURN":
            if turn and len(items) == 1 and (omission := _omit_repeated_assertion(text, source, active)):
                end, change = omission
                changes.append(change)
                item["text"] = text[end:]
            continue
        normalized = _normalize_text(text, by_fact, index, changes)
        if (witness := UNCERTAIN_SOURCE.match(source)) and (phrase := MALFORMED_CONFIRMATION.match(text)):
            replacement = "I cannot confirm"
            changes.append({"unit": index, "span": list(phrase.span()), "from": phrase[0], "to": replacement,
                            "source": {"literal": witness[0], "span": list(witness.span())}})
            normalized = replacement + normalized[phrase.end():]
        if normalized == text:
            normalized = _restore_openness(text, source, index, changes)
        if normalized == text:
            normalized = _restore_lateral_visibility(text, source, index, changes)
        if normalized == text and turn:
            normalized = _restore_architectural_scope(text, source, active, index, changes)
        if normalized == text and turn == 1 and len(items) == 1:
            normalized = _drop_known_facade_subject_height(text, source, original, active, index, changes)
        if normalized == text:
            normalized = _restore_street_stretch(text, source, index, changes)
        if turn:
            normalized = _restore_tree_relation(normalized, source, index, changes)
            normalized = _repair_tree_arch_auxiliary(normalized, source, index, changes)
        if normalized == text and turn:
            normalized = _restore_portico_building(text, source, index, changes)
        if normalized == text and turn:
            normalized = _restore_brick_building(text, source, index, changes)
        if normalized == text and turn:
            normalized = _restore_brick_tower(text, source, index, changes)
        if normalized == text and turn:
            normalized = _restore_background_clock_tower(text, source, index, changes)
        if normalized == text and turn and len(items) == 1:
            normalized = _restore_prominent_background_clock_tower(text, source, index, changes)
        if normalized == text and turn:
            normalized = _restore_street_balcony_uncertainty(text, source, index, changes)
        if normalized == text and turn:
            normalized = _remove_known_balcony_qualifier(text, source, active, index, changes)
        if normalized == text and turn:
            normalized = _restated_stone_arch_location(text, source, active, index, changes)
        if normalized == text and turn:
            normalized = _restore_background_building_details(text, source, index, changes)
        if normalized == text and turn:
            normalized = _remove_unstated_facade_scope(text, source, turns[0]["question"], index, changes)
        if normalized == text and turn:
            normalized = _remove_unstated_balcony_scope(text, source, index, changes)
        if normalized == text and turn:
            normalized = _remove_unstated_building_relation(text, source, turns[0]["question"], index, changes)
        if normalized == text and turn:
            normalized = _remove_unstated_intersection_scope(text, source, index, changes)
        if normalized == text and turn:
            normalized = _restore_facade_positions(text, source, index, changes)
        if normalized == text and turn:
            normalized = _anchor_facade_with_entrance(text, source, index, changes)
        if normalized == text and turn:
            normalized = _restore_deictic_facade_tone(text, source, index, changes)
        item["text"] = normalized
    if not changes:
        return receipt
    proposed = json.dumps(native, ensure_ascii=False)
    new_row, = decode(request, proposed)
    amended = [unit["text"] for unit in new_row["units"]]
    verdict = _verdict(comparison, amended, prior, active, source_bound=source_bound)
    receipt.update(proposed_output=proposed, final_verdict=verdict)
    if verdict["decision"] != "admit":
        return receipt
    return {**receipt, "changes_applied": True, "corrected_output": proposed, "admitted_units": amended}


def review(proposal, active, original, history):
    """Reconstruye la decisión de admisión desde un bloque y los literales del checkpoint."""
    [row] = proposal["output"]
    turn, units = row["turn"], row["units"]
    turns = proposal["turns"]
    if turn == 0:
        blocks._require(not turns and not history and not active and bool(units), "E0 divergente")
        source, prior = original, []
    else:
        blocks._require(turn == len(history) + 1 and len(turns) == 1 and active, "Turno Flexible divergente")
        source = turns[0]["answer"]
        prior = prior_observations(original, history, active)
    for unit in units:
        blocks._check_unit(unit)
        blocks._require(not unit["replaces"], "El texto nativo no identifica sustituciones")
    comparison = observer_reply_for_comparison(original, turns[0]) if turn else source
    if turn and not units and anchored_abstention(original, turns[0], active):
        comparison = "No puedo confirmarlo."
    source_bound = proposal["origin"].get("prompt_version") in {
        blocks.GROUNDED_BASE_PROMPT_VERSION, blocks.GROUNDED_UNITS_PROMPT_VERSION,
    }
    verdict = _verdict(comparison, [unit["text"] for unit in units], prior, active, source_bound=source_bound)
    kind, replacements = "append", {}
    if verdict["decision"] == "apply_correction":
        blocks._require(len(units) == 1, "Corrección fuera del contrato de una unidad")
        kind = "explicit_correction"
        replacements[f"{turn}.1"] = {
            "answer_excerpt": source,
            "targets": {key: blocks.text_digest(active[key]) for key in verdict["replace"]},
            "explicit_correction": True, "uncontradicted_facts_preserved": True,
            "justification": "Corrección literal con un único referente activo y proposición equivalente",
        }
    admitted = verdict["decision"] in {"admit", "apply_correction"} or (
        verdict["decision"] == "keep_previous" and not units
    )
    return {"admission": ADMISSION, "decision": "admitted" if admitted else "terminal",
            "update_kind": kind, "replacements": replacements, "verdict": verdict,
            "proposal_sha256": blocks.digest(proposal)}
