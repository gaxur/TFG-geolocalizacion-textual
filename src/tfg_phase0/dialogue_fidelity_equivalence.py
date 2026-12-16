"""Equivalencias candidatas para la admisión bilingüe compartida."""

from collections import Counter
from dataclasses import asdict, replace
from itertools import pairwise
import re

from . import dialogue_fidelity_candidate as baseline
from . import dialogue_observer_position as observer


POLICY = "dialogue-propositional-admission-candidate-v4"
LATERAL = {
    "es": re.compile(r"(?P<base>.+) a (?:mano |mi )(?P<side>izquierda|derecha)"),
    "en": re.compile(r"(?P<base>.+) (?:on|to) my (?P<side>left|right)"),
}
PREFIXED_LATERAL = {
    "es": re.compile(r"a (?:mi |mano )(?P<side>izquierda|derecha),? (?P<base>.+)"),
    "en": re.compile(r"(?:on|to) my (?P<side>left|right),? (?P<base>.+)"),
}
MULTISTOREY_BUILDING = {
    "es": re.compile(r"(?:veo|puedo ver) un edificio de varias plantas"),
    "en": re.compile(r"i (?:see|can see) a multi-(?:story|storey) building"),
}
BUILDING_GROUP_COUNTS = {
    language: "|".join(re.escape(form) for form, number in values.items() if number != "1")
    for language, values in baseline.grammar.NUMBERS.items()
}
EN_BUILDING_GROUP_COUNT = rf"(?:(?P<count>{BUILDING_GROUP_COUNTS['en']}) )?"
EN_BUILDING_FLOORS = rf"(?:multi|(?P<floors>{BUILDING_GROUP_COUNTS['en']}))[- ](?:story|storey)"
EN_BUILDING_FLOOR_COUNT = rf"(?:several|multiple|(?P<floors>{BUILDING_GROUP_COUNTS['en']})) floors"
EN_BUILDING_GROUP = (
    rf"{EN_BUILDING_GROUP_COUNT}(?:(?P<historic>historic(?:al)?) )?{EN_BUILDING_FLOORS} buildings",
    rf"{EN_BUILDING_GROUP_COUNT}{EN_BUILDING_FLOORS} (?P<historic>historic(?:al)?) buildings",
    rf"{EN_BUILDING_GROUP_COUNT}(?P<historic>historic(?:al)?) buildings of {EN_BUILDING_FLOOR_COUNT}",
)
VISIBLE_BUILDING_GROUP = {
    "es": (re.compile(rf"(?:veo|puedo ver|se ven) (?:(?P<count>{BUILDING_GROUP_COUNTS['es']}) )?edificios"
                      rf"(?P<historic> históricos)? de (?:varias|múltiples|(?P<floors>{BUILDING_GROUP_COUNTS['es']})) plantas"),),
    "en": tuple(re.compile(template.format(group=group)) for group in EN_BUILDING_GROUP for template in (
        r"i (?:see|can see) {group}", r"{group} (?:are visible|can be seen)",
    )),
}
OBSERVED_BUILDING_FEATURES = {
    "es": {"balcones": "balcony", "locales": "commercial_premises", "locales comerciales": "commercial_premises"},
    "en": {"balconies": "balcony", "shops": "commercial_premises", "commercial premises": "commercial_premises"},
}
BUILDING_FEATURE_EXISTENCE = {"es": ("hay ", " y "), "en": ("there are ", " and ")}
VISIBLE_RESIDENTIAL_BUILDINGS = {
    "es": re.compile(r"(?:veo|puedo ver) edificios residenciales de varias plantas"),
    "en": re.compile(r"i (?:see|can see) (?:multi-(?:story|storey) residential buildings"
                     r"|residential buildings of (?:multiple|several) floors)"),
}
VISIBLE_BUILDINGS_WITH_FACADES = {
    "es": re.compile(r"(?:veo|puedo ver) edificios de varias plantas con fachadas (?P<tone>claras|oscuras)"),
    "en": re.compile(r"(?:(?:the buildings visible are of several floors|i (?:see|can see) "
                     r"multi-(?:story|storey) buildings) with (?P<tone>light|dark)(?:-colored)? fa[cç]ades)"),
}
DESCRIBED_BUILDINGS_WITH_FACADES = {
    "es": re.compile(r"son edificios de varias plantas,? con fachadas (?P<tone>claras|oscuras)"),
    "en": re.compile(r"the buildings are (?:multi-(?:story|storey)|of several floors),? "
                     r"with (?P<tone>light|dark)(?:-colored)? fa[cç]ades"),
}
DESCRIBED_BRICK_TOWER = {
    "es": re.compile(r"es una torre (?P<height>alta|baja) de ladrillo rojizo"),
    "en": re.compile(r"(?:it is|the tower is) a (?P<height>high|tall|low|short) reddish[- ]brick tower"),
}
TOWER_HEIGHTS = {"alta": "high", "high": "high", "tall": "high", "baja": "low", "short": "low", "low": "low"}
ES_TOWER_HEIGHT = r"(?P<height>alta|baja)"
EN_TOWER_HEIGHT = r"(?P<height>high|tall|low|short)"
ES_BRICK_TONE = r"(?P<tone>rojizo|rojo)"
EN_BRICK_TONE = r"(?P<tone>reddish|red)"
BACKGROUND_CLOCK_TOWER = {
    "es": re.compile(rf"(?:veo|puedo ver) al fondo una torre {ES_TOWER_HEIGHT} "
                     rf"de ladrillo {ES_BRICK_TONE} con un reloj"),
    "en": re.compile(rf"i (?:see|can see) a {EN_TOWER_HEIGHT} {EN_BRICK_TONE}[ -]brick "
                     r"tower with a clock (?:at the back|in the background)"),
}
PROMINENT_BACKGROUND_CLOCK_TOWER = {
    "es": re.compile(rf"al fondo (?:sobresale|destaca) una torre {ES_TOWER_HEIGHT} "
                     rf"de ladrillo {ES_BRICK_TONE} con un reloj"),
    "en": re.compile(rf"a {EN_TOWER_HEIGHT} {EN_BRICK_TONE}[ -]brick tower with a clock stands out in the background"),
}
TOWER_SQUARE_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar (?:que esté|si está) (?:dentro de|en) la plaza"),
    "en": re.compile(r"i (?:cannot|can't) confirm (?:whether |if )?it is (?:within|inside|in) the (?:square|plaza)"),
}
TOWER_TONES = {"rojizo": "reddish", "rojo": "red", "red": "red", "reddish": "reddish"}
MULTISTOREY_BUILDINGS_WITH_RAILINGS = {
    "es": re.compile(r"(?:veo|puedo ver) edificios de varias plantas con balcones y barandillas (?P<color>negras|blancas)"),
    "en": re.compile(r"i (?:see|can see) multi-(?:story|storey) buildings with balconies and (?P<color>black|white) railings"),
}
RAILING_COLORS = {"negras": "black", "blancas": "white", "black": "black", "white": "white"}
MULTISTOREY_BALCONIES = {
    "es": re.compile(r"(?:veo|puedo ver) edificios de varias plantas con balcones"),
    "en": re.compile(r"i (?:see|can see) multi-(?:story|storey) buildings with balconies"),
}
BUILDING_GROUP_MEMBER = {
    "es": re.compile(r"uno(?: de ellos)? tiene (?:la|una) fachada (?P<facade>rojiza|blanca|gris|beige) "
                     r"y (?:numerosas|muchas) ventanas (?P<windows>blancas|negras|verdes)"),
    "en": re.compile(r"one(?: of them)? has a (?P<facade>reddish|white|gr[ae]y|beige) fa[cç]ade "
                     r"and (?:numerous|many) (?P<windows>white|black|green) windows"),
}
BUILDING_GROUP_COLORS = {**RAILING_COLORS, "rojiza": "reddish", "reddish": "reddish", "blanca": "white",
                         "gris": "gray", "gray": "gray", "grey": "gray", "beige": "beige",
                         "verdes": "green", "green": "green"}
VISIBLE_FACADE_WINDOWS_BALCONIES = {
    "es": re.compile(r"(?:veo|puedo ver) un edificio de fachada (?P<facade>rojiza|blanca|gris|beige)"
                     r",? con (?:numerosas|muchas) ventanas (?P<windows>blancas|verdes) y balcones"),
    "en": re.compile(r"i (?:see|can see) a building with a (?P<facade>reddish|white|gr[ae]y|beige) fa[cç]ade"
                     r",? (?:with )?(?:many|numerous) (?P<windows>white|green) windows and balconies"),
}
PORTICOS_ON_BOTH_SIDES = {
    "es": re.compile(r"a ambos lados hay soportales de (?P<material>piedra|ladrillo) "
                     r"(?:sobre|sostenidos por) columnas (?P<shape>robustas|delgadas)"),
    "en": re.compile(r"on both sides there are (?P<material>stone|brick) (?:porticos|porticoes|arcades) "
                     r"(?:supported by|resting on) (?P<shape>robust|sturdy|slender) columns"),
}
COLUMN_SHAPES = {"robustas": "robust", "robust": "robust", "sturdy": "robust",
                 "delgadas": "slender", "slender": "slender"}
MULTILANE_STREET = {
    "es": re.compile(r"(?P<base>(?:veo|puedo ver|hay) una calle) con varios carriles"),
    "en": re.compile(r"(?P<base>(?:i (?:see|can see)|there is) a street) with (?:multiple|several) lanes"),
}
COLORED_STONE_BUILDING = {
    "es": re.compile(r"(?P<verb>veo|puedo ver|hay) un edificio de piedra (?P<color>gris|blanca|negra)"),
    "en": re.compile(r"(?P<verb>i (?:see|can see)|there is) a (?P<color>gr[ae]y|white|black) stone building"),
}
STONE_COLORS = {"gris": "gray", "gray": "gray", "grey": "gray", "blanca": "white",
                "white": "white", "negra": "black", "black": "black"}
VISIBLE_COLORED_FACADE = {
    "es": re.compile(r"(?:veo|puedo ver) una fachada (?P<color>beige|gris|blanca|negra)"),
    "en": re.compile(r"i (?:see|can see) a (?P<color>beige|gr[ae]y|white|black) fa[cç]ade"),
}
FACADE_GROUND_FLOOR = {
    "es": re.compile(r"(?:la fachada del edificio es|el edificio tiene (?:una )?fachada(?: de color)?) "
                     r"(?P<facade>beige|blanca)"
                     r"(?: y en la planta baja hay elementos de piedra (?P<stone>gris|blanca|negra)"
                     r"|(?:, con| y) elementos de piedra (?P<post_stone>gris|blanca|negra) en la planta baja)"),
    "en": re.compile(r"(?:the building has a (?P<facade>beige|white) fa[cç]ade (?:and|with) "
                     r"|the building['’]s fa[cç]ade is (?P<possessive_facade>beige|white), with )"
                     r"(?P<stone>gr[ae]y|white|black) stone elements on the ground floor"),
}
CAFE_SIGN_COLOR = {
    "es": re.compile(r"la cafetería tiene un letrero (?P<color>negro|blanco)"),
    "en": re.compile(r"the caf[eé] has a (?P<color>black|white) sign"),
}
BACKGROUND_BUILDINGS = {
    "es": re.compile(r"al fondo (?:veo|se ven) edificios de ladrillo rojizo con balcones y "
                     r"un edificio monumental de piedra clara"),
    "en": re.compile(r"in the background,? i (?:see|can see) reddish brick buildings with balconies "
                     r"and a monumental building made of light-colored stone"),
}
VISIBLE_HISTORIC_BRICK_BUILDING = {
    "es": re.compile(r"(?:se ve un gran edificio|se ve un edificio pequeño) histórico de ladrillo rojizo"),
    "en": re.compile(r"i (?:see|can see) a (?:large|small) historic building made of reddish brick"),
}
SIGN_COLORS = {"negro": "black", "blanco": "white", "black": "black", "white": "white"}
ARCH_BELOW_BUILDING = {
    "es": re.compile(r"es un arco (?P<size>grande|pequeño) bajo un edificio "
                     r"(?:de|con) fachada (?P<color>amarilla|blanca|rojiza|beige)"),
    "en": re.compile(r"it is a (?P<size>large|small) arch (?:under|below) "
                     r"(?:a (?P<color>yellow|white|reddish|beige)[ -]fa[cç]ade building"
                     r"|a building with a (?P<post_color>yellow|white|reddish|beige) fa[cç]ade)"),
}
ARCH_FACADE_COLORS = {"amarilla": "yellow", "blanca": "white", "rojiza": "reddish"}
SQUARE_VISIBLE_THROUGH_ARCH = {
    "es": re.compile(r"(?:a través del arco,? se ve la plaza|la plaza se ve a través del arco)"),
    "en": re.compile(r"(?:through the arch,? the (?:square|plaza) (?:can be seen|is visible)"
                     r"|the (?:square|plaza) (?:can be seen|is visible) through the arch)"),
}
BALCONIES_AT_CAFE = {
    "es": re.compile(r"(?P<side>sobre|debajo de) la cafetería hay balcones con barandillas "
                     r"(?:(?P<metal>metálicas) )?(?P<color>negras|blancas)"),
    "en": re.compile(r"(?P<side>above|below) the caf[eé],? there are balconies with "
                     r"(?P<color>black|white) (?:(?P<metal>metal) )?railings"),
}
LATERAL_PORTICO_BUILDING = {
    "es": re.compile(r"a mi (?P<side>izquierda|derecha) hay un edificio con fachada (?P<color>blanca|beige), "
                     r"balcones y soportales con columnas de piedra"),
    "en": re.compile(r"(?:to|on) my (?P<side>left|right),? there is a building with a "
                     r"(?P<color>white|beige) fa[cç]ade, balconies,? and (?:porticos|porticoes|arcades) with stone columns"),
}
LATERAL_BRICK_BUILDING = {
    "es": re.compile(r"a mi (?P<side>izquierda|derecha) se ve un edificio de ladrillo rojizo"),
    "en": re.compile(r"(?:to|on) my (?P<side>left|right),? i (?:can see|see) a reddish brick building"),
}
VISIBLE_STONE_FACADE_ON_SIDE = {
    "es": re.compile(r"a la (?P<side>izquierda|derecha) se ve una fachada de piedra (?P<color>gris|blanca|negra)"),
    "en": re.compile(r"a (?P<color>gr[ae]y|white|black) stone fa[cç]ade is visible on the (?P<side>left|right)"),
}
FLOOR_USE_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar el uso de las plantas superiores"),
    "en": re.compile(r"(?:i (?:cannot|can't) confirm the use of the upper floors"
                     r"|the use of the upper floors cannot be confirmed)"),
}
SIDEWALK_BOLLARDS = {
    "es": re.compile(r"la acera está separada de la calzada por (?P<size>pequeños )?bolardos (?:metálicos|de metal)"),
    "en": re.compile(r"the sidewalk is separated from the (?:road|roadway) by "
                     r"(?P<size>small )?metal(?:lic)? bollards"),
}
VISIBLE_CROSSING_SIGN = {
    "es": re.compile(r"(?:veo|puedo ver) una señal de (?:paso de peatones|paso peatonal)"),
    "en": re.compile(r"i (?:see|can see) a (?:pedestrian crossing|crosswalk) sign"),
}
EN_CROSSWALK_SUBJECT = r"a (?:pedestrian crossing|(?:pedestrian )?crosswalk)"
FRONT_CROSSWALK_STRIPES = {
    "es": re.compile(r"delante de mí hay un paso de peatones formado por franjas (?P<tone>blancas|amarillas)"),
    "en": re.compile(rf"(?:there is {EN_CROSSWALK_SUBJECT} in front of me,? "
                     rf"|in front of me,? there is {EN_CROSSWALK_SUBJECT} )"
                     r"marked by (?P<tone>white|yellow) stripes"),
}
STRIPE_TONES = {"blancas": "white", "amarillas": "yellow", "white": "white", "yellow": "yellow"}
VISIBLE_BOLLARDS_BETWEEN = {
    "es": re.compile(r"(?:veo|puedo ver) bolardos entre la acera y la calzada"),
    "en": re.compile(r"i (?:see|can see) bollards between the sidewalk and the (?:roadway|road)"),
}
STREET_STRETCH_BOLLARDS = {
    "es": re.compile(r"en el tramo de calle que continúa a mi (?P<side>izquierda|derecha) hay "
                     r"bolardos metálicos junto a las aceras"),
    "en": re.compile(r"there are metal(?:lic)? bollards (?:along|beside) the sidewalks "
                     r"in the stretch of street continuing to my (?P<side>left|right)"),
}
FRONTED_STREET_STRETCH_BOLLARDS = re.compile(
    r"in the (?:section|stretch) of (?:the )?street continuing to my (?P<side>left|right),? "
    r"there are metal(?:lic)? bollards (?:along|alongside|beside) the sidewalks",
)
PHARMACY_SIGN_TEXT = {
    "es": re.compile(r"la farmacia tiene (?P<count>\w+) letreros que indican «(?P<legend>[^\W\d_]+)»"),
    "en": re.compile(r"the pharmacy has (?P<count>\w+) signs indicating «(?P<legend>[^\W\d_]+)»"),
}
TREE_STREET_EXISTENCE = {
    "es": re.compile(r"no puedo confirmar si hay árboles en la calle"),
    "en": re.compile(r"i (?:cannot|can't) confirm (?:if|whether) there are trees (?:in|on) the street"),
}
TREE_ARCH_EXISTENCE = {
    "es": re.compile(r"no puedo confirmar si hay árboles cerca del arco de piedra en la plaza"),
    "en": re.compile(r"i (?:cannot|can't) confirm (?:if|whether) there are trees near the stone arch "
                     r"in the (?:square|plaza)"),
}
TREE_ATTRIBUTES_UNCERTAINTY = {
    "es": re.compile(r"tampoco puedo confirmar su tipo ni su posición respecto a los edificios"),
    "en": re.compile(r"(?:i )?also (?:cannot|can't) confirm their type or (?:their )?"
                     r"position (?:relative to|in relation to) the buildings"),
}
DISTANT_TREES = {
    "es": re.compile(r"al fondo se ven árboles"),
    "en": re.compile(r"trees (?:are visible|can be seen) in the distance"),
}
TREE_LINE_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar si están a lo largo de la calle"),
    "en": re.compile(r"i (?:cannot|can't) confirm (?:if|whether) they are along the street"),
}
VISIBLE_TREES_WITH_UNCONFIRMED_SIZE = {
    "es": re.compile(r"(?:veo|puedo ver) árboles, pero no puedo confirmar "
                     r"(?:que sean|si son) (?P<size>grandes|pequeños)"),
    "en": re.compile(r"i (?:see|can see) trees, but i (?:cannot|can't) confirm "
                     r"(?:that|if|whether) they are (?P<size>large|small)"),
}
TREE_SIZES = {"grandes": "large", "pequeños": "small", "large": "large", "small": "small"}
CAFE_RELATIONS = {"sobre": "above", "debajo de": "below", "above": "above", "below": "below"}
SIDES = {"izquierda": "left", "derecha": "right", "left": "left", "right": "right"}
MOISTURE = {
    "es": {"húmedo": "wet", "húmeda": "wet", "húmedos": "wet", "húmedas": "wet",
           "seco": "dry", "seca": "dry", "secos": "dry", "secas": "dry"},
    "en": {"wet": "wet", "dry": "dry"},
}
EXISTENTIAL_CONTRACTION = re.compile(r"^there['’]s ")
UNRESOLVED = re.compile(r"\b(?:detrás de|delante de|junto a|a la (?:izquierda|derecha) de) (él|ella)$")
INTRODUCTION = re.compile(r"^(?:veo|hay|puedo ver) (un|una|el|la) ([\wáéíóúüñ]+)\b")
PAVING = {
    "es": re.compile(r"(?:el suelo está (?P<affirmative>pavimentado|sin pavimentar)|el suelo no está pavimentado)"),
    "en": re.compile(r"the (?:ground|surface) is (?P<affirmative>paved|unpaved|not paved)"),
}
PAVED_SQUARE_AREA = {
    "es": re.compile(r"la (?:zona|parte) de la plaza que tengo (?:delante|enfrente) es (?P<size>amplia|estrecha) "
                     r"y está pavimentada con losas de piedra (?P<tone>clara|oscura)"),
    "en": re.compile(r"the area in the (?:plaza|square) (?:in front of me|ahead of me) is "
                     r"(?P<size>wide|spacious|narrow) and paved with (?P<tone>light|dark) stone slabs"),
}
AREA_SIZE = {"amplia": "wide", "spacious": "wide", "estrecha": "narrow", "wide": "wide", "narrow": "narrow"}
STONE_TONE = {"clara": "light", "oscura": "dark", "light": "light", "dark": "dark"}
SQUARE_SURFACE_STONE = {
    "es": re.compile(r"la superficie de la plaza está pavimentada con losas de piedra (?P<tone>clara|oscura)"),
    "en": re.compile(r"the (?:plaza|square)(?:'s)? surface is (?:made of|paved with) (?P<tone>light|dark) stone slabs"),
}
PAVING_UNCERTAINTY = {
    "es": re.compile(r"no puedo (?:distinguir|determinar) con seguridad el tipo de pavimento "
                     r"ni el material (?:del que está hecho|del que está hecha)"),
    "en": re.compile(r"i (?:cannot|can't) (?:distinguish|determine|identify) with certainty "
                     r"the type of pavement (?:or|nor) (?:the material it is made of|its material)"),
}
PAVING_CONJUNCTION = {"es": ", pero ", "en": ", but "}
NEARBY_EXISTENCE_AND_TYPE = {
    "es": re.compile(r"no puedo confirmar si hay (?P<entity>\w+) en el entorno cercano "
                     r"ni identificar su tipo con seguridad"),
    "en": re.compile(r"i (?:cannot|can't) confirm (?:if|whether) (?:there are (?P<existential>\w+)"
                     r"|(?P<entity>\w+) are present) in the (?:immediate|nearby) surroundings "
                     r"(?:or|nor) identify their type with certainty"),
}
OTHER_FEATURES_UNCERTAINTY = {
    "es": re.compile(r"no puedo identificar con seguridad otros elementos arquitectónicos u ornamentales en el entorno"),
    "en": re.compile(r"i (?:cannot|can't) identify with certainty other architectural or ornamental elements in the surroundings"),
}


def _forms(language):
    forms = baseline._forms(language)
    words = ("adoquín", "adoquines") if language == "es" else ("cobblestone", "cobblestones")
    forms.update({word: ("cobblestone", bool(index)) for index, word in enumerate(words)})
    forms.update(observer.forms_for(language))
    cafes = ("cafetería", "cafeterías") if language == "es" else ("café", "cafés", "cafe", "cafes")
    forms.update({term: ("cafe", bool(index % 2)) for index, term in enumerate(cafes)})
    clocks = ("reloj", "relojes") if language == "es" else ("clock", "clocks")
    forms.update({term: ("clock", bool(index)) for index, term in enumerate(clocks)})
    bins = ("papelera", "papeleras") if language == "es" else ("trash can", "trash cans", "litter bin", "litter bins")
    forms.update({term: ("litter_bin", bool(index % 2)) for index, term in enumerate(bins)})
    if language == "en":
        forms.update({"plaza": ("square", False), "plazas": ("square", True)})
    return forms


def _observation(clause, language, forms):
    fact = baseline.grammar._observation(clause, language, forms)
    if fact is None:
        return None
    return baseline._modality(baseline._object_number(fact, clause, forms), clause)


def _lateral(clause, language, forms):
    match = LATERAL[language].fullmatch(clause) or PREFIXED_LATERAL[language].fullmatch(clause)
    if match is None:
        return None
    base = match["base"]
    # La construcción egocéntrica expresa presencia. Los verbos de visión
    # conservan su propio predicado y una posición sin observador queda abierta.
    if language == "es":
        base = re.sub(r"^me quedan? ", "hay ", base)
        base = re.sub(r"^se ven? ", "veo ", base)
    else:
        base = EXISTENTIAL_CONTRACTION.sub("there is ", base)
    fact = _observation(base, language, forms)
    if fact is not None and not fact.arguments[3]:
        return replace(fact, arguments=(*fact.arguments, "observer_side", SIDES[match["side"]]))
    return None


def _moisture(clause, language, forms):
    words = clause.split()
    adjectives = MOISTURE[language]
    # El atributo debe modificar directamente al referente. La gramática
    # original comprueba el resto de la cláusula, incluida su modalidad.
    if language == "es":
        positions = [len(words) - 1] if len(words) >= 3 and words[-2] in forms else []
    else:
        positions = [index for index in range(len(words) - 1) if words[index + 1] in forms]
    for index in positions:
        if words[index] in adjectives:
            base = " ".join(words[:index] + words[index + 1:])
            if (fact := _observation(base, language, forms)) is not None:
                return replace(fact, arguments=(*fact.arguments, "moisture", adjectives[words[index]]))
    return None


def _street_or_stone_attribute(clause, language, forms):
    if match := MULTILANE_STREET[language].fullmatch(clause):
        fact = _observation(match["base"], language, forms)
        if fact is not None:
            return replace(fact, arguments=(*fact.arguments, "lanes", "multiple"))
    if match := COLORED_STONE_BUILDING[language].fullmatch(clause):
        building = "un edificio" if language == "es" else "a building"
        fact = _observation(f"{match['verb']} {building}", language, forms)
        if fact is not None:
            return replace(fact, arguments=(*fact.arguments, "stone_color", STONE_COLORS[match["color"]]))
    return None


def _architectural_details(clause, language):
    if VISIBLE_RESIDENTIAL_BUILDINGS[language].fullmatch(clause):
        return (baseline.Proposition("visible_multistorey_building_use", ("residential",), quantity="plural"),)
    if match := ARCH_BELOW_BUILDING[language].fullmatch(clause):
        size = {"grande": "large", "pequeño": "small"}.get(match["size"], match["size"])
        color = match["color"] or match["post_color"]
        facade = ARCH_FACADE_COLORS.get(color, color)
        return (baseline.Proposition("arch_below_building", ("arch", size, "building", "facade", facade)),)
    if SQUARE_VISIBLE_THROUGH_ARCH[language].fullmatch(clause):
        return (baseline.Proposition("visibility_through", ("square", "arch")),)
    if match := PHARMACY_SIGN_TEXT[language].fullmatch(clause):
        count = baseline.grammar.NUMBERS[language].get(match["count"])
        if count and count != "1":
            return (baseline.Proposition("displayed_sign_text", ("pharmacy", match["legend"]), quantity=count),)
    if match := VISIBLE_BUILDINGS_WITH_FACADES[language].fullmatch(clause):
        tone = {"claras": "light", "oscuras": "dark"}.get(match["tone"], match["tone"])
        return (baseline.Proposition("visible_multistorey_building_facades", ("building", "plural", tone)),)
    if match := DESCRIBED_BUILDINGS_WITH_FACADES[language].fullmatch(clause):
        tone = {"claras": "light", "oscuras": "dark"}.get(match["tone"], match["tone"])
        return (baseline.Proposition("multistorey_building_facades", ("building", "plural", tone)),)
    if match := VISIBLE_COLORED_FACADE[language].fullmatch(clause):
        color = STONE_COLORS.get(match["color"], match["color"])
        return (baseline.Proposition("visible_facade_color", (color,), quantity="1"),)
    if match := FACADE_GROUND_FLOOR[language].fullmatch(clause):
        facade = match["facade"] or match.groupdict().get("possessive_facade")
        facade = "white" if facade == "blanca" else facade
        stone = match["stone"] or match.groupdict().get("post_stone")
        component = ("building", "", "", "facade", "singular")
        return (baseline.Proposition("building_component", component, quantity="1"),
                baseline.Proposition("building_component_color", (*component, facade)),
                baseline.Proposition("floor_stone_elements", ("building", "ground", STONE_COLORS[stone])))
    if match := CAFE_SIGN_COLOR[language].fullmatch(clause):
        return (baseline.Proposition("establishment_sign_color", ("cafe", SIGN_COLORS[match["color"]]), quantity="1"),)
    if BACKGROUND_BUILDINGS[language].fullmatch(clause):
        return (
            baseline.Proposition("background_building_type", ("building", "brick", "reddish", "balconies"),
                                 quantity="plural"),
            baseline.Proposition("background_building_type", ("monumental_building", "stone", "light"),
                                 quantity="1"),
        )
    if VISIBLE_HISTORIC_BRICK_BUILDING[language].fullmatch(clause):
        size = "large" if {"gran", "large"}.intersection(clause.split()) else "small"
        return (baseline.Proposition("visible_historic_building", ("brick", "reddish", size), quantity="1"),)
    if match := BALCONIES_AT_CAFE[language].fullmatch(clause):
        color = {"blancas": "white", "negras": "black"}.get(match["color"], match["color"])
        return (baseline.Proposition("balcony_railings", ("cafe", CAFE_RELATIONS[match["side"]],
                                                        "plural", color, "metal" if match["metal"] else "")),)
    if match := LATERAL_PORTICO_BUILDING[language].fullmatch(clause):
        referent = ("building", "observer_side", SIDES[match["side"]])
        facade = "white" if match["color"] == "blanca" else match["color"]
        return (baseline.Proposition("building_facade", (*referent, facade)),
                baseline.Proposition("building_balconies", referent),
                baseline.Proposition("portico_columns", (*referent, "stone")))
    if match := LATERAL_BRICK_BUILDING[language].fullmatch(clause):
        return (baseline.Proposition("visible_brick_building", ("observer_side", SIDES[match["side"]], "reddish")),)
    if match := VISIBLE_STONE_FACADE_ON_SIDE[language].fullmatch(clause):
        return (baseline.Proposition("visible_facade_material", (SIDES[match["side"]], "stone",
                                                                 STONE_COLORS[match["color"]]), quantity="1"),)
    if FLOOR_USE_UNCERTAINTY[language].fullmatch(clause):
        return (baseline.Proposition("upper_floor_use", ("building",), modality="unconfirmed"),)
    if match := SIDEWALK_BOLLARDS[language].fullmatch(clause):
        return (baseline.Proposition("bollard_boundary", ("sidewalk", "roadway", "metal",
                                                          "small" if match["size"] else "")),)
    match = STREET_STRETCH_BOLLARDS[language].fullmatch(clause)
    if match is None and language == "en":
        match = FRONTED_STREET_STRETCH_BOLLARDS.fullmatch(clause)
    if match:
        return (baseline.Proposition("bollards_along_sidewalks", ("street_stretch", "observer_side",
                                                                SIDES[match["side"]], "metal")),)
    return ()


def _street_furniture(clause, language):
    if VISIBLE_CROSSING_SIGN[language].fullmatch(clause):
        return baseline.Proposition("visible_crossing_sign", ("pedestrian_crossing",), quantity="1")
    if VISIBLE_BOLLARDS_BETWEEN[language].fullmatch(clause):
        return baseline.Proposition("visible_bollards", ("between", "sidewalk", "roadway", "plural"))
    return None


def _paving(clause, language):
    if match := SQUARE_SURFACE_STONE[language].fullmatch(clause):
        return (baseline.Proposition("surface_paving", ("square_surface", "stone", "slabs", STONE_TONE[match["tone"]])),)
    if match := PAVED_SQUARE_AREA[language].fullmatch(clause):
        referent = ("square_area", "observer_front")
        return (baseline.Proposition("area_size", (*referent, AREA_SIZE[match["size"]])),
                baseline.Proposition("surface_paving", (*referent, "stone", "slabs", STONE_TONE[match["tone"]])))
    surface, joiner, qualification = clause.partition(PAVING_CONJUNCTION[language])
    match = PAVING[language].fullmatch(surface)
    if match is None or (joiner and not PAVING_UNCERTAINTY[language].fullmatch(qualification)):
        return ()
    paved = match["affirmative"] in {"paved", "pavimentado"}
    observation = baseline.Proposition("surface_paved", ("ground",), negated=not paved)
    if joiner and paved:
        uncertainty = baseline.Proposition("surface_properties", ("ground", "pavement_type", "material"),
                                           modality="unconfirmed")
        return observation, uncertainty
    return () if joiner else (observation,)


def _nearby_existence_and_type(clause, language, forms):
    match = NEARBY_EXISTENCE_AND_TYPE[language].fullmatch(clause)
    if match is None:
        return ()
    term = match["entity"] or match["existential"]
    entity, plural = forms.get(term, (None, False))
    if not plural:
        return ()
    location = "immediate_surroundings"
    return (
        baseline.Proposition("existence", (entity, "", "", location, "plural"), modality="unconfirmed"),
        baseline.Proposition("observable_type", (entity, location, "plural"), modality="unconfirmed"),
    )


COORDINATION = {
    "es": (re.compile(r"(?P<verb>veo|puedo ver|hay) (?P<objects>.+)"), " y ", " con "),
    "en": (re.compile(r"(?P<verb>i see|i can see|there is|there are) (?P<objects>.+)"), " and ", " with "),
}

BUILDING_COMPONENTS = {
    "es": re.compile(r"el (?P<subject>\w+)(?: (?P<visible>que se ve|visible))? "
                     r"(?:(?:en la|en el) (?P<scope>\w+) )?tiene (?P<components>.+)"),
    "en": re.compile(r"the (?P<subject>\w+)(?: (?P<visible>seen|visible|that can be seen))? "
                     r"(?:in the (?P<scope>\w+) )?has (?P<components>.+)"),
}
INTRODUCED_BUILDING_COMPONENTS = {
    "es": re.compile(r"(?:veo|puedo ver|distingo) un (?P<subject>edificio|pabellón) con (?P<components>.+)"),
    "en": re.compile(r"i (?:see|can see|distinguish) a (?P<subject>building|pavilion) with (?P<components>.+)"),
}
EXPLICIT_FACADE_COLOR = re.compile(r"(?:la |una )?fachada de color (?P<color>\w+)")
COMPONENT_TERMS = {
    "es": {"fachada": ("facade", False), "fachadas": ("facade", True)},
    "en": {"facade": ("facade", False), "facades": ("facade", True),
           "façade": ("facade", False), "façades": ("facade", True)},
}
COMPONENT_COLORS = {
    "es": {"rojiza": "reddish", "rojizas": "reddish", "roja": "red", "rojas": "red",
           "blanca": "white", "blancas": "white", "blanco": "white", "blancos": "white",
           "negra": "black", "negras": "black", "negro": "black", "negros": "black", "beige": "beige"},
    "en": {"reddish": "reddish", "red": "red", "white": "white", "black": "black", "beige": "beige"},
}
COMPONENT_AMOUNTS = {
    "es": {"numerosas": "many", "numerosos": "many", "varias": "several", "varios": "several"},
    "en": {"numerous": "many", "many": "many", "several": "several"},
}
BALCONY_RAILING = {
    "es": re.compile(r"el balcón (?:que está )?(?P<position>encima|debajo) del (?P<anchor>arco|puente) "
                     r"tiene una barandilla (?P<color>\w+)"),
    "en": re.compile(r"the balcony (?:that is )?(?P<position>above|below) the (?P<anchor>arch|bridge) "
                     r"has a (?P<color>\w+) railing"),
}
WINDOW_WITH_BALCONY = {
    "es": re.compile(r"(?P<position>encima|debajo) del (?P<anchor>arco|puente) hay una ventana "
                     r"con balcón y barandilla (?P<color>\w+)"),
    "en": re.compile(r"(?P<position>above|below) the (?P<anchor>arch|bridge),? there is a window "
                     r"with a balcony and a (?P<color>\w+) railing"),
}
WROUGHT_IRON_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar que sea de hierro forjado"),
    "en": re.compile(r"i (?:cannot|can't) confirm that it is wrought iron"),
}
VISIBLE_METAL_RAILINGS = {
    "es": re.compile(r"(?:veo|puedo ver) balcones con barandillas (?:metálicas|de metal)"),
    "en": re.compile(r"i (?:see|can see) balconies with metal(?:lic)? railings"),
}
BALCONY_TYPE_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar el tipo de (?:los )?balcones del edificio "
                     r"(?:que se ve|visible) en (?:la|el) (?P<scope>\w+)"),
    "en": re.compile(r"i (?:cannot|can't) confirm the type of (?:the )?balconies (?:on|of) the building "
                     r"(?:seen|visible|that can be seen) in the (?P<scope>\w+)"),
}
STREET_BALCONY_TYPE_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar el tipo de (?:los )?balcones (?:que se ven|visibles) en la calle"),
    "en": re.compile(r"(?:i (?:cannot|can't) confirm the type of (?:the )?balconies visible on the street"
                     r"|the type of (?:the )?balconies visible on the street cannot be confirmed)"),
}
BALCONY_TYPE_UNSCOPED = {
    "es": re.compile(r"no puedo (?:confirmar|precisar) el tipo (?:de balcón|del balcón|de (?:los )?balcones)"),
    "en": re.compile(r"the type of (?:the )?balcon(?:y|ies) cannot be (?:confirmed|specified)"),
}
TRAFFIC_SIGN_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar si se ve una señal de tráfico ni si es de prohibición de entrada"),
    "en": re.compile(r"i (?:cannot|can't) confirm (?:if|whether) a traffic sign (?:is visible|can be seen) "
                     r"or (?:if|whether) it is (?:an entry prohibition sign|a no-entry sign)"),
}
VERTICAL_POSITION = {"encima": "above", "debajo": "below", "above": "above", "below": "below"}
STREET_BUILDINGS = {
    "es": re.compile(r"veo una calle (?P<width>estrecha|ancha) y (?P<surface>asfaltada|adoquinada) "
                     r"entre edificios de varias plantas con balcones"),
    "en": re.compile(r"a (?P<width>narrow|wide),? (?P<surface>asphalted|cobbled) street is visible "
                     r"between (?:multi-story|multi-storey) buildings with balconies"),
}
STREET_CONTINUATION = {
    "es": re.compile(r"a mi (?P<side>izquierda|derecha),? la calle continúa entre edificios de varias plantas"),
    "en": re.compile(r"(?:to|on) my (?P<side>left|right),? the street continues between "
                     r"(?:multi-story|multi-storey) buildings"),
}
EN_STREET_CONTINUATION_WITH_SIDE = re.compile(
    r"the street continues to my (?P<side>left|right) between "
    r"(?:multi-stor(?:y|ey) buildings|buildings of (?:multiple|several) (?:floors|storeys|stories))",
)
STREET_BUILDING_FEATURES_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar (?:que alguno(?: de ellos)? tenga|si alguno(?: de ellos)? tiene) "
                     r"exactamente (?P<count>\w+) plantas,? ventanas (?P<size>grandes|pequeñas) y balcones"),
    "en": re.compile(r"i (?:cannot|can't) confirm (?:that|whether|if) any of them (?:have|has) "
                     r"exactly (?P<count>\w+) (?:floors|storeys|stories),? (?P<size>large|small) windows,? and balconies"),
}
STREET_SLOPE = {
    "es": re.compile(r"delante, (?P<direction>sube|baja) hacia una zona con árboles"),
    "en": re.compile(r"ahead, it (?P<direction>ascends|descends) towards? an area with trees"),
}
STREET_WIDTHS = {"estrecha": "narrow", "ancha": "wide", "narrow": "narrow", "wide": "wide"}
STREET_INTERSECTION = {
    "es": re.compile(r"(?:estoy|me encuentro) en una intersección de calles (?P<width>estrecha|ancha)s"),
    "en": re.compile(r"i am at an intersection of (?P<width>narrow|wide) streets"),
}
VISIBLE_STREET_INTERSECTION = {
    "es": re.compile(r"(?:veo|distingo|puedo ver) (?:un cruce|una intersección) de calles (?P<width>estrecha|ancha)s"),
    "en": re.compile(r"i (?:see|can see) (?:an intersection of (?P<noun_width>narrow|wide) streets"
                     r"|(?P<verb_width>narrow|wide) streets intersecting)"),
}
OBSERVER_PAVED_STREET = {
    "es": re.compile(r"(?:estoy|me encuentro) en una calle (?P<width>estrecha|ancha) y "
                     r"(?P<surface>asfaltada|adoquinada)"),
    "en": re.compile(r"i am (?:on|in) a (?P<width>narrow|wide),? (?:and )?"
                     r"(?P<surface>asphalted|asphalt|cobbled|cobblestone) street"),
}
STREET_SURFACE = {
    "es": re.compile(r"la calle (?:es|está) (?P<surface>asfaltada|adoquinada)"),
    "en": re.compile(r"the street is (?P<surface>asphalted|asphalt|cobbled|cobblestone)"),
}
INTERSECTION_BRANCHES = {
    "es": re.compile(r"de la intersección (?:salen|parten) varias calles"),
    "en": re.compile(r"(?:the intersection has several streets branching out|several streets branch out "
                     r"from the intersection)"),
}
INTERSECTION_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar el tipo exacto de (?:cruce|intersección) ni los ángulos entre las calles"),
    "en": re.compile(r"i (?:cannot|can't) confirm the exact type of (?:crossing|intersection|junction) "
                     r"or the angles between the streets"),
}
CORNER_FACADE = {
    "es": re.compile(r"delante(?: de mí)?,? un edificio de esquina tiene (?:la|una) fachada "
                     r"(?P<shape>curva|recta)"),
    "en": re.compile(r"(?:ahead|in front of me),? a corner building has a (?P<shape>curved|straight) "
                     r"fa(?:c|ç)ade"),
}
VISIBLE_FACADE_AT_CORNER = {
    "es": re.compile(r"(?:veo|puedo ver) una fachada (?P<shape>curva|recta) en una esquina"),
    "en": re.compile(r"i (?:see|can see) a (?P<shape>curved|straight) fa(?:c|ç)ade (?:at|in|on) a corner"),
}
FACADE_SHAPES = {"curva": "curved", "recta": "straight", "curved": "curved", "straight": "straight"}
STREET_SURFACES = {"asfaltada": "asphalt", "adoquinada": "cobblestone",
                   "asphalted": "asphalt", "asphalt": "asphalt", "cobbled": "cobblestone", "cobblestone": "cobblestone"}
STREET_SLOPES = {"sube": "up", "baja": "down", "ascends": "up", "descends": "down"}
PEDESTRIAN_STREET = {
    "es": re.compile(r"veo una calle peatonal con adoquines (?P<tone>claros|oscuros) y edificios de varias plantas"),
    "en": re.compile(r"(?P<observer>i (?:see|can see) )?a pedestrian street with "
                     r"(?P<tone>light|dark)-colored (?:paving stones|cobblestones) and "
                     r"(?:multi-story|multi-storey) buildings(?(observer)| is visible)"),
}
DISTANT_AREA = {
    "es": re.compile(r"al fondo,? se ve una zona (?P<comparative>más )?abierta y un mural"),
    "en": re.compile(r"in the distance,? (?:an open area|a (?P<comparative>more )open area) and a mural can be seen"),
}
FAR_END_FACADE_MURAL = {
    "es": re.compile(r"al fondo de la calle hay un mural (?P<literal>grande|pequeño) en una fachada"),
    "en": re.compile(r"(?:(?:a feature distinguishing the walls of the fa[cç]ade is a (?P<descriptive>large|small) mural"
                     r"|there is a (?P<literal>large|small) mural on a fa[cç]ade) at the (?:back|far end) of the street"
                     r"|a prominent visual feature at the (?:back|far end) of the street is a "
                     r"(?P<presented>large|small) mural on a fa[cç]ade)"),
}
MURAL_SIZES = {"grande": "large", "pequeño": "small", "large": "large", "small": "small"}
PAVEMENT_TONES = {"claros": "light", "oscuros": "dark", "light": "light", "dark": "dark"}
PAVER_TYPE_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar el tipo de adoquines de la calle(?: (?P<pedestrian>peatonal))?"),
    "en": re.compile(r"i (?:cannot|can't) confirm the type of (?:paving stones|cobblestones) in the "
                     r"(?:(?P<pedestrian>pedestrian) )?street"),
}
SQUARE_SURFACE_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar cómo es la superficie del suelo de la plaza"),
    "en": re.compile(r"i (?:cannot|can't) confirm (?:how the surface of the floor in the (?:square|plaza) is"
                     r"|what the surface of the (?:square|plaza) is like)"),
}
SHOP_WINDOW_TYPE_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar qué tipo de escaparate se ve"),
    "en": re.compile(r"i (?:cannot|can't) confirm what type of (?:shop|store) window is visible"),
}
ORNAMENTAL_FACADE_PLAQUE = {
    "es": re.compile(r"en la fachada se ve una placa ornamental"),
    "en": re.compile(r"(?:a physical feature that stands out on the building's facade is an ornamental plaque"
                     r"|an ornamental plaque is visible on the (?:building's )?facade)"),
}
ORNATE_FACADE_POSITION = {
    "es": re.compile(r"a mi (?P<side>izquierda|derecha) se ve una fachada (?P<color>gris|blanca|negra) ornamentada"),
    "en": re.compile(r"to my (?P<side>left|right),? an ornate (?P<color>gr[ae]y|white|black) fa[cç]ade is visible"),
}
ORNATE_FACADE_WITH_ENTRANCE = {
    "es": re.compile(r"a (?:la|mi) (?P<side>izquierda|derecha) se ve una fachada "
                     r"(?P<color>gris|blanca|negra) ornamentada,? con una entrada con "
                     r"(?:un )?cartel (?P<sign>negro|blanco) y ventanas (?P<windows>grandes|pequeñas)"),
    "en": re.compile(r"to my (?P<side>left|right),? an ornate (?P<color>gr[ae]y|white|black) fa[cç]ade "
                     r"is visible,? with an entrance with a (?P<sign>black|white) sign and "
                     r"(?P<windows>large|small) windows"),
}
WINDOW_SIZES = {"grandes": "large", "pequeñas": "small", "large": "large", "small": "small"}
FACADE_APPEARANCE_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar cómo es la (?:fachada )?de (?:la|mi) (?P<side>izquierda|derecha)"),
    "en": re.compile(r"i (?:cannot|can't) confirm the appearance of the (?P<side>left|right) fa[cç]ade"),
}
FACADE_FEATURE_UNCERTAINTY = {
    "es": re.compile(r"no puedo confirmar qué rasgo destaca en la fachada de mi (?P<side>izquierda|derecha)"),
    "en": re.compile(r"i (?:cannot|can't) confirm what feature stands out on the fa[cç]ade to my (?P<side>left|right)"),
}
DEICTIC_FACADE_TONE = {
    "es": re.compile(r"la fachada del edificio a mi (?P<side>izquierda|derecha) es de tono (?P<tone>anaranjado|rojizo)"),
    "en": re.compile(r"the fa[cç]ade of the building to my (?P<side>left|right) is (?P<tone>orange|reddish) in tone"),
}
DEICTIC_FACADE_TONES = {"anaranjado": "orange", "rojizo": "reddish", "orange": "orange", "reddish": "reddish"}
GROUND_FLOOR_COMMERCIAL_CLOSURE = {
    "es": re.compile(r"en la planta baja, a mi (?P<side>izquierda|derecha), veo un local comercial con un cierre "
                     r"metálico (?P<color>verde|azul)"),
    "en": re.compile(r"on the ground floor, to my (?P<side>left|right), i see a commercial unit with a "
                     r"(?P<color>green|blue) metal closure"),
}
COMMERCIAL_CLOSURE_COLORS = {"verde": "green", "azul": "blue", "green": "green", "blue": "blue"}
COVERED_PASSAGE_WITH_COLUMNS = {
    "es": re.compile(r"delante, ligeramente a la (?P<side>izquierda|derecha), hay un pasaje cubierto "
                     r"con columnas de (?P<material>piedra|ladrillo)"),
    "en": re.compile(r"there is a covered passage slightly to the (?P<side>left|right) in front,? "
                     r"with (?P<material>stone|brick) columns"),
}
PASSAGE_COLUMN_MATERIALS = {"piedra": "stone", "stone": "stone", "ladrillo": "brick", "brick": "brick"}


def _street_continuation_side(clause, language):
    if match := STREET_CONTINUATION[language].fullmatch(clause):
        return SIDES[match["side"]]
    if language == "en" and (match := EN_STREET_CONTINUATION_WITH_SIDE.fullmatch(clause)):
        return SIDES[match["side"]]
    return None


def _street_building_uncertainty(before, clause, language):
    match = STREET_BUILDING_FEATURES_UNCERTAINTY[language].fullmatch(clause)
    if match is None:
        return ()
    side = _street_continuation_side(before, language)
    count = baseline.grammar.NUMBERS[language].get(match["count"])
    if side is None or count is None or count == "1":
        return ()
    return (baseline.Proposition("street_building_feature_combination", (
        side, "exact_floor_count", count, "windows", WINDOW_SIZES[match["size"]], "balconies",
    ), modality="unconfirmed", quantity="some"),)


def _anchored_street_building_uncertainties(texts, language):
    anchored = {}
    for text in texts:
        for before, after in pairwise(baseline._clauses(text, language)):
            if facts := _street_building_uncertainty(before, after, language):
                anchored.setdefault(after, []).append(facts[0])
    return anchored


def _street(clause, language):
    if side := _street_continuation_side(clause, language):
        return (baseline.Proposition("street_continuation", ("observer_side", side, "multistorey")),)
    if match := STREET_INTERSECTION[language].fullmatch(clause):
        return (baseline.Proposition("observer_at_intersection", ("streets", STREET_WIDTHS[match["width"]])),)
    if match := VISIBLE_STREET_INTERSECTION[language].fullmatch(clause):
        width = next(value for value in match.groups() if value is not None)
        return (baseline.Proposition("visible_street_intersection", ("streets", STREET_WIDTHS[width])),)
    if match := OBSERVER_PAVED_STREET[language].fullmatch(clause):
        return (baseline.Proposition("observer_on_paved_street",
                                     (STREET_WIDTHS[match["width"]], STREET_SURFACES[match["surface"]])),)
    if match := STREET_SURFACE[language].fullmatch(clause):
        return (baseline.Proposition("street_surface", ("street", STREET_SURFACES[match["surface"]])),)
    if INTERSECTION_BRANCHES[language].fullmatch(clause):
        return (baseline.Proposition("intersection_branches", ("streets",), quantity="several"),)
    if INTERSECTION_UNCERTAINTY[language].fullmatch(clause):
        return (baseline.Proposition("intersection_type", ("exact",), modality="unconfirmed"),
                baseline.Proposition("intersection_street_angles", ("between_streets",), modality="unconfirmed"))
    if match := CORNER_FACADE[language].fullmatch(clause):
        return (baseline.Proposition("building_facade_shape", ("corner_building", "ahead", FACADE_SHAPES[match["shape"]])),)
    if match := VISIBLE_FACADE_AT_CORNER[language].fullmatch(clause):
        return (baseline.Proposition("visible_facade_shape", ("at_corner", FACADE_SHAPES[match["shape"]])),)
    if match := STREET_BUILDINGS[language].fullmatch(clause):
        return (baseline.Proposition("street_between_buildings", (
            STREET_WIDTHS[match["width"]], STREET_SURFACES[match["surface"]], "visible", "multistorey", "balconies",
        )),)
    if match := PEDESTRIAN_STREET[language].fullmatch(clause):
        return (baseline.Proposition("pedestrian_street", ("pavers", PAVEMENT_TONES[match["tone"]], "multistorey")),)
    if match := DISTANT_AREA[language].fullmatch(clause):
        openness = "more_open" if match["comparative"] else "open"
        return (baseline.Proposition("area_openness", ("in_distance", openness)),
                baseline.Proposition("visible_mural", ("in_distance",)))
    if match := FAR_END_FACADE_MURAL[language].fullmatch(clause):
        size = match[match.lastgroup]
        return (baseline.Proposition("facade_mural", ("street_far_end", MURAL_SIZES[size]), quantity="1"),)
    if match := PAVER_TYPE_UNCERTAINTY[language].fullmatch(clause):
        scope = "pedestrian_street" if match["pedestrian"] else "street"
        return (baseline.Proposition("paver_type", (scope,), modality="unconfirmed"),)
    return ()


def _anchored_street_slopes(texts, language):
    # A null subject or "it" may refer to the street only in the same literal unit.
    slopes = Counter()
    for text in texts:
        clauses = list(baseline._clauses(text, language))
        for before, after in zip(clauses, clauses[1:]):
            if STREET_BUILDINGS[language].fullmatch(before) and STREET_SLOPE[language].fullmatch(after):
                slopes[after] += 1
    return slopes


def _anchored_tree_followups(texts, language):
    matches = Counter()
    for text in texts:
        for before, current in pairwise(baseline._clauses(text, language)):
            if ((TREE_STREET_EXISTENCE[language].fullmatch(before)
                    and TREE_ATTRIBUTES_UNCERTAINTY[language].fullmatch(current))
                    or (DISTANT_TREES[language].fullmatch(before)
                        and TREE_LINE_UNCERTAINTY[language].fullmatch(current))):
                matches[current] += 1
    return matches


def _anchored_building_members(texts, language):
    return Counter(current for text in texts for previous, current in pairwise(baseline._clauses(text, language))
                   if MULTISTOREY_BALCONIES[language].fullmatch(previous)
                   and BUILDING_GROUP_MEMBER[language].fullmatch(current))


def _tree_followup(clause, language, anchored):
    if not anchored[clause]:
        return ()
    anchored[clause] -= 1
    if TREE_LINE_UNCERTAINTY[language].fullmatch(clause):
        return (baseline.Proposition("tree_position", ("in_distance", "along_street"), modality="unconfirmed"),)
    return (baseline.Proposition("tree_type", ("street",), modality="unconfirmed"),
            baseline.Proposition("tree_position", ("street", "buildings"), modality="unconfirmed"))


def _window_with_balcony(clause, language):
    match = WINDOW_WITH_BALCONY[language].fullmatch(clause)
    if match is None or (color := COMPONENT_COLORS[language].get(match["color"])) is None:
        return None
    anchor = "arch" if match["anchor"] in {"arco", "arch"} else "bridge"
    return baseline.Proposition("window_with_balcony_and_railing", (
        VERTICAL_POSITION[match["position"]], anchor, color,
    ), quantity="1")


def _anchored_iron_uncertainties(texts, language):
    return Counter(fact.arguments for text in texts
                   for previous, current in pairwise(baseline._clauses(text, language))
                   if WROUGHT_IRON_UNCERTAINTY[language].fullmatch(current)
                   if (fact := _window_with_balcony(previous, language)) is not None)


def _balcony(clause, language, forms):
    if VISIBLE_METAL_RAILINGS[language].fullmatch(clause):
        return (baseline.Proposition("visible_balcony_railings", ("balcony", "plural", "metal")),)
    if STREET_BALCONY_TYPE_UNCERTAINTY[language].fullmatch(clause):
        return (baseline.Proposition("observable_type", ("balcony", "street", "visible", "plural"),
                                     modality="unconfirmed"),)
    if BALCONY_TYPE_UNSCOPED[language].fullmatch(clause):
        return (baseline.Proposition("observable_type", ("balcony",), modality="unconfirmed"),)
    if match := BALCONY_RAILING[language].fullmatch(clause):
        color = COMPONENT_COLORS[language].get(match["color"])
        if color:
            anchor = "arch" if match["anchor"] in {"arco", "arch"} else "bridge"
            return (baseline.Proposition("building_component_color", (
                "balcony", VERTICAL_POSITION[match["position"]], anchor, "railing", "singular", color,
            )),)
    if match := BALCONY_TYPE_UNCERTAINTY[language].fullmatch(clause):
        scope, plural = forms.get(match["scope"], (None, False))
        if scope and not plural:
            return (baseline.Proposition("observable_type", ("balcony", "building", scope, "visible", "plural"),
                                         modality="unconfirmed"),)
    return ()


def _building_components(clause, language, forms):
    introduced = INTRODUCED_BUILDING_COMPONENTS[language].fullmatch(clause)
    match = introduced or BUILDING_COMPONENTS[language].fullmatch(clause)
    if match is None:
        return ()
    subject, plural = forms.get(match["subject"], (None, False))
    scope_term = match.groupdict().get("scope")
    scope, scope_plural = forms.get(scope_term, ("", False))
    if (subject not in {"building", "tower", "pavilion"} or plural or scope_plural
            or (scope_term and not scope)):
        return ()
    visibility = "introduced_visible" if introduced else "visible" if match["visible"] else ""
    features = {**forms, **COMPONENT_TERMS[language]}
    amounts = {**baseline.grammar.NUMBERS[language], **COMPONENT_AMOUNTS[language]}
    colors = COMPONENT_COLORS[language]
    conjunction = "y" if language == "es" else "and"
    props = []
    for item in re.split(rf",\s*(?:{conjunction} )?| {conjunction} ", match["components"]):
        if language == "es" and (explicit_color := EXPLICIT_FACADE_COLOR.fullmatch(item)):
            item = f"una fachada {explicit_color['color']}"
        words = item.split()
        amount = amounts.get(words[0]) if words else None
        if amount is not None:
            words = words[1:]
        color_index = -1 if language == "es" else 0
        color = colors.get(words[color_index]) if len(words) == 2 else None
        if color is not None:
            words.pop(color_index)
        if len(words) != 1:
            return ()
        feature, plural_feature = features.get(words[0], (None, False))
        if (feature not in {"facade", "window", "balcony", "door", "column"}
                or (amount is not None and (amount != "1") != plural_feature)):
            return ()
        arguments = (subject, scope, visibility, feature,
                     "plural" if plural_feature else "singular")
        quantity = amount if plural_feature else "1"
        props.append(baseline.Proposition("building_component", arguments, quantity=quantity))
        if color is not None:
            props.append(baseline.Proposition("building_component_color", (*arguments, color)))
    return props


def _coordinated_observations(clause, language, forms):
    expression, conjunction, association = COORDINATION[language]
    match = expression.fullmatch(clause)
    if not match:
        return ()
    objects = match["objects"].split(conjunction)
    if len(objects) == 3:
        # La conjunción interna une los dos límites de la posición.
        remainder = conjunction.join(objects[1:])
        if VISIBLE_BOLLARDS_BETWEEN[language].fullmatch(f"{match['verb']} {remainder}"):
            objects = [objects[0], remainder]
    # Si el primer objeto tiene un complemento, la conjunción puede
    # pertenecer al complemento en vez de coordinar dos objetos observados.
    if len(objects) != 2 or association in objects[0]:
        return ()
    observations = []
    for obj in objects:
        phrase = f"{match['verb']} {obj}"
        if fact := _observation(phrase, language, forms) or _street_furniture(phrase, language):
            observations.append(fact)
        elif facts := baseline._associated(phrase, language, forms):
            observations.extend(facts)
        else:
            return ()
    return observations


def _visible_building_group(clause, language):
    numbers = baseline.grammar.NUMBERS[language]
    for pattern in VISIBLE_BUILDING_GROUP[language]:
        if match := pattern.fullmatch(clause):
            floors = ("exact_floor_count", numbers[match["floors"]]) if match["floors"] else ("multistorey",)
            age = ("historic",) if match["historic"] else ()
            return baseline.Proposition("visible_building_group", (*age, *floors),
                                        quantity=numbers[match["count"]] if match["count"] else None)
    return None


def _observed_building_features(clause, language):
    prefix, conjunction = BUILDING_FEATURE_EXISTENCE[language]
    if not clause.startswith(prefix):
        return ()
    vocabulary = OBSERVED_BUILDING_FEATURES[language]
    forms = clause.removeprefix(prefix).split(conjunction)
    if not 1 <= len(forms) <= 2 or not all(form in vocabulary for form in forms):
        return ()
    return tuple(baseline.Proposition("existence", (vocabulary[form], "", "", "", "plural")) for form in forms)


def _parse(texts, language):
    texts = tuple(texts)
    original, unknown = baseline._parse(texts, language)
    forms = _forms(language)
    facts, pending = list(original), []
    paraphrase = False
    street_slopes = _anchored_street_slopes(texts, language)
    street_building_uncertainties = _anchored_street_building_uncertainties(texts, language)
    tree_followups = _anchored_tree_followups(texts, language)
    building_members = _anchored_building_members(texts, language)
    visible_groups = {clause: group for clause in unknown if (group := _visible_building_group(clause, language))}
    iron_uncertainties = _anchored_iron_uncertainties(texts, language)
    tower_uncertainties = Counter(current for text in texts
                                 for previous, current in pairwise(baseline._clauses(text, language))
                                 if BACKGROUND_CLOCK_TOWER[language].fullmatch(previous)
                                 and TOWER_SQUARE_UNCERTAINTY[language].fullmatch(current))
    for clause in unknown:
        if clause in visible_groups:
            facts.append(visible_groups[clause])
            continue
        if visible_groups and (features := _observed_building_features(clause, language)):
            facts.extend(features)
            continue
        if observation := _window_with_balcony(clause, language):
            facts.append(observation)
            continue
        if WROUGHT_IRON_UNCERTAINTY[language].fullmatch(clause) and iron_uncertainties.total() == 1:
            anchor, = iron_uncertainties
            facts.append(baseline.Proposition("material_of_preceding_observation", (*anchor, "wrought_iron"),
                                              modality="unconfirmed"))
            iron_uncertainties.clear()
            continue
        if MULTISTOREY_BUILDING[language].fullmatch(clause):
            facts.append(baseline.Proposition("multistorey_building", ("building", "visible"), quantity="1"))
            continue
        if crossing := FRONT_CROSSWALK_STRIPES[language].fullmatch(clause):
            facts.append(baseline.Proposition("crosswalk_stripes", ("ahead", STRIPE_TONES[crossing["tone"]]),
                                              quantity="1"))
            continue
        if buildings := MULTISTOREY_BUILDINGS_WITH_RAILINGS[language].fullmatch(clause):
            facts.append(baseline.Proposition("visible_multistorey_buildings",
                                              ("balconies", "railings", RAILING_COLORS[buildings["color"]])))
            continue
        if MULTISTOREY_BALCONIES[language].fullmatch(clause):
            facts.append(baseline.Proposition("visible_multistorey_buildings", ("balconies",)))
            continue
        if building_members[clause]:
            member = BUILDING_GROUP_MEMBER[language].fullmatch(clause)
            facts.append(baseline.Proposition("one_visible_building_details", (
                BUILDING_GROUP_COLORS[member["facade"]], "many_windows", BUILDING_GROUP_COLORS[member["windows"]],
            ), quantity="1"))
            building_members[clause] -= 1
            continue
        if building := VISIBLE_FACADE_WINDOWS_BALCONIES[language].fullmatch(clause):
            facts.append(baseline.Proposition("visible_building_facade_details", (
                BUILDING_GROUP_COLORS[building["facade"]], "many_windows",
                BUILDING_GROUP_COLORS[building["windows"]], "balconies",
            ), quantity="1"))
            continue
        if porticos := PORTICOS_ON_BOTH_SIDES[language].fullmatch(clause):
            facts.append(baseline.Proposition("porticos_on_both_sides", (
                PASSAGE_COLUMN_MATERIALS[porticos["material"]], "supported_by", COLUMN_SHAPES[porticos["shape"]],
            )))
            continue
        if street_slopes[clause]:
            match = STREET_SLOPE[language].fullmatch(clause)
            facts.append(baseline.Proposition("street_slope", ("ahead", STREET_SLOPES[match["direction"]], "trees")))
            street_slopes[clause] -= 1
            continue
        if anchored := street_building_uncertainties.get(clause):
            facts.append(anchored.pop(0))
            continue
        if TREE_STREET_EXISTENCE[language].fullmatch(clause):
            facts.append(baseline.Proposition("existence", ("tree", "", "", "street", "plural"),
                                              modality="unconfirmed"))
            continue
        if TREE_ARCH_EXISTENCE[language].fullmatch(clause):
            facts.append(baseline.Proposition("tree_presence_near_arch", ("stone", "square"), modality="unconfirmed"))
            continue
        if tower := DESCRIBED_BRICK_TOWER[language].fullmatch(clause):
            facts.append(baseline.Proposition("described_brick_tower", (TOWER_HEIGHTS[tower["height"]], "reddish"),
                                              quantity="1"))
            continue
        if tower := BACKGROUND_CLOCK_TOWER[language].fullmatch(clause):
            facts.append(baseline.Proposition("visible_background_clock_tower", (
                TOWER_HEIGHTS[tower["height"]], TOWER_TONES[tower["tone"]],
            ), quantity="1"))
            continue
        if tower := PROMINENT_BACKGROUND_CLOCK_TOWER[language].fullmatch(clause):
            facts.append(baseline.Proposition("prominent_background_clock_tower", (
                TOWER_HEIGHTS[tower["height"]], TOWER_TONES[tower["tone"]],
            ), quantity="1"))
            continue
        if tower_uncertainties[clause]:
            facts.append(baseline.Proposition("clock_tower_position", ("in_square",), modality="unconfirmed"))
            tower_uncertainties[clause] -= 1
            continue
        if trees := VISIBLE_TREES_WITH_UNCONFIRMED_SIZE[language].fullmatch(clause):
            facts.extend((
                baseline.Proposition("observable_presence", ("tree", "visible", "plural")),
                baseline.Proposition("tree_size", (TREE_SIZES[trees["size"]],), modality="unconfirmed"),
            ))
            continue
        if TRAFFIC_SIGN_UNCERTAINTY[language].fullmatch(clause):
            facts.extend((
                baseline.Proposition("observable_presence", ("traffic_sign", "visible"), modality="unconfirmed"),
                baseline.Proposition("observable_type", ("traffic_sign", "no_entry"), modality="unconfirmed"),
            ))
            continue
        if SQUARE_SURFACE_UNCERTAINTY[language].fullmatch(clause):
            facts.append(baseline.Proposition("surface_properties", ("square",), modality="unconfirmed"))
            continue
        if SHOP_WINDOW_TYPE_UNCERTAINTY[language].fullmatch(clause):
            facts.append(baseline.Proposition("observable_type", ("shop_window", "visible"), modality="unconfirmed"))
            continue
        if ORNAMENTAL_FACADE_PLAQUE[language].fullmatch(clause):
            facts.append(baseline.Proposition("facade_plaque", ("ornamental", "visible"), quantity="1"))
            continue
        if facade := ORNATE_FACADE_POSITION[language].fullmatch(clause):
            facts.append(baseline.Proposition("visible_ornate_facade", (SIDES[facade["side"]], STONE_COLORS[facade["color"]]),
                                              quantity="1"))
            continue
        if facade := ORNATE_FACADE_WITH_ENTRANCE[language].fullmatch(clause):
            facts.append(baseline.Proposition("visible_ornate_facade_with_entrance", (
                SIDES[facade["side"]], STONE_COLORS[facade["color"]],
                SIGN_COLORS[facade["sign"]], WINDOW_SIZES[facade["windows"]],
            ), quantity="1"))
            continue
        if facade := FACADE_APPEARANCE_UNCERTAINTY[language].fullmatch(clause):
            facts.append(baseline.Proposition("facade_appearance", (SIDES[facade["side"]],), modality="unconfirmed"))
            continue
        if facade := FACADE_FEATURE_UNCERTAINTY[language].fullmatch(clause):
            facts.append(baseline.Proposition("facade_distinguishing_feature", (SIDES[facade["side"]],),
                                              modality="unconfirmed"))
            continue
        if facade := DEICTIC_FACADE_TONE[language].fullmatch(clause):
            facts.append(baseline.Proposition("facade_tone_by_observer_side",
                                              (SIDES[facade["side"]], DEICTIC_FACADE_TONES[facade["tone"]])))
            continue
        if shop := GROUND_FLOOR_COMMERCIAL_CLOSURE[language].fullmatch(clause):
            facts.append(baseline.Proposition("visible_commercial_unit_with_closure", (
                "ground", "observer_side", SIDES[shop["side"]], "metal", COMMERCIAL_CLOSURE_COLORS[shop["color"]],
            ), quantity="1"))
            continue
        if passage := COVERED_PASSAGE_WITH_COLUMNS[language].fullmatch(clause):
            facts.extend((
                baseline.Proposition("existence", ("covered_passage", "", "", "", "ahead", "slightly",
                                                   SIDES[passage["side"]]), quantity="1"),
                baseline.Proposition("passage_column_material", (PASSAGE_COLUMN_MATERIALS[passage["material"]],)),
            ))
            continue
        if DISTANT_TREES[language].fullmatch(clause):
            facts.append(baseline.Proposition("visible_trees", ("in_distance",), quantity=None))
            continue
        if observations := _tree_followup(clause, language, tree_followups):
            facts.extend(observations)
            continue
        if observations := (_paving(clause, language) or _nearby_existence_and_type(clause, language, forms)
                            or _coordinated_observations(clause, language, forms)
                            or _building_components(clause, language, forms) or _balcony(clause, language, forms)
                            or _street(clause, language) or _architectural_details(clause, language)
                            or baseline._associated(clause, language, forms)):
            facts.extend(observations)
            continue
        if OTHER_FEATURES_UNCERTAINTY[language].fullmatch(clause):
            facts.append(baseline.Proposition("observable_type", ("other_architectural_or_ornamental_elements",
                                                                  "surroundings"), modality="unconfirmed"))
            continue
        if furniture := _street_furniture(clause, language):
            facts.append(furniture)
            continue
        fact = (_lateral(clause, language, forms) or _moisture(clause, language, forms)
                or _street_or_stone_attribute(clause, language, forms)
                or observer.parse(clause, language, forms))
        if fact is not None:
            facts.append(fact)
            paraphrase |= fact.arguments[-2] == "observer_side"
        elif (fact := _observation(clause, language, forms)) is not None:
            facts.append(fact)
        else:
            pending.append(clause)
    return facts, pending, paraphrase


def _ambiguous(source, unknown):
    pronouns = {match[1] for clause in unknown if (match := UNRESOLVED.search(clause))}
    if not pronouns:
        return False
    possible = {"él": set(), "ella": set()}
    forms = _forms("es")
    for clause in (clause for text in source for clause in baseline._clauses(text, "es")):
        if (match := INTRODUCTION.match(clause)) and match[2] in forms:
            pronoun = "él" if match[1] in {"un", "el"} else "ella"
            possible[pronoun].add(forms[match[2]][0])
    return any(len(possible[pronoun]) > 1 for pronoun in pronouns)


def _terminal(reason, category, **details):
    return {"policy": POLICY, "decision": "terminal", "reason": reason, "category": category, **details}


def _verdict(result, paraphrase):
    reason = result.get("reason")
    categories = {"admit": "valid_paraphrase" if paraphrase else "faithful_translation",
                  "apply_correction": "explicit_correction", "keep_previous": "redundant_turn"}
    category = categories.get(result["decision"])
    if category is None:
        category = {"CONTRADICTION": "contradiction", "DUPLICATE_OR_MIXED_TURN": "unresolved_turn"}.get(reason)
    if category is None:
        category = ("lack_of_coverage" if reason in {"UNVERIFIED", "HISTORY_UNVERIFIED", "CORRECTION_UNVERIFIED"}
                    else "semantic_error")
    return {**result, "policy": POLICY, "category": category}


def _conflict(left, right):
    if baseline._conflict(left, right):
        return True
    if (left.predicate == right.predicate == "surface_paving"
            and left.arguments[:-1] == right.arguments[:-1] == ("square_surface", "stone", "slabs")):
        return left.arguments[-1] != right.arguments[-1]
    return (left.predicate == right.predicate == "building_component_color"
            and left.modality == right.modality == "asserted"
            and not left.negated and not right.negated
            and left.arguments[:-1] == right.arguments[:-1]
            and left.arguments[-2] == "singular" and left.arguments[-1] != right.arguments[-1])


def _introduced_streets(facts):
    return [fact for fact in facts if not fact.negated and fact.modality == "asserted"
            and (fact.predicate in {"pedestrian_street", "street_between_buildings"}
                 or fact.arguments[:1] == ("street",))]


def _bind_paver_scope(facts):
    return [replace(fact, arguments=("pedestrian_street",))
            if fact.predicate == "paver_type" and fact.arguments == ("street",) else fact for fact in facts]


def assess(source, units, *, prior_sources=(), active_units=None):
    """Aplica la misma decisión offline a los literales del frontend y del factorial."""
    units, prior_sources = tuple(units), tuple(prior_sources)
    active_units = {} if active_units is None else active_units
    result = baseline.assess(source, units, prior_sources=prior_sources, active_units=active_units)
    paraphrase = any(re.search(pattern, text, re.I) for language, texts in (("es", (source,)), ("en", units))
                     for text in texts for pattern, _ in baseline.PARAPHRASES[language])
    if result.get("reason") != "UNVERIFIED":
        return _verdict(result, paraphrase)
    # La extensión nunca cambia un veredicto dentro de la cobertura anterior.
    if baseline.MARKER["es"].match(source) or any(baseline.MARKER["en"].match(unit) for unit in units):
        return _verdict(result, paraphrase)
    origin, unknown_source, lateral_source = _parse([source], "es")
    target, unknown_target, lateral_target = _parse(units, "en")
    old_es, unknown_history, _ = _parse(prior_sources, "es")
    old_en, unknown_active, _ = _parse(active_units.values(), "en")
    if _ambiguous([*prior_sources, source], unknown_source):
        return _terminal("AMBIGUOUS_REFERENCE", "ambiguity", unparsed_source=unknown_source)
    if not origin or unknown_source or unknown_target or unknown_history or unknown_active:
        return _terminal("UNVERIFIED", "lack_of_coverage", unparsed_source=unknown_source, unparsed_target=unknown_target)
    streets = _introduced_streets(old_es)
    if (len(streets) == 1 and streets[0].predicate == "pedestrian_street"
            and streets == _introduced_streets(old_en) and not _introduced_streets(origin + target)):
        origin, target, old_es, old_en = map(_bind_paver_scope, (origin, target, old_es, old_en))
    if Counter(old_es) != Counter(old_en):
        return _terminal("HISTORY_UNVERIFIED", "lack_of_coverage")
    for facts, previous in ((origin, old_es), (target, old_en)):
        if any(_conflict(fact, other) for fact in facts for other in (*previous, *facts)):
            return _terminal("CONTRADICTION", "contradiction")
    added, missing = Counter(target) - Counter(origin), Counter(origin) - Counter(target)
    if not Counter(origin) - Counter(old_en) and (not target or not (added or missing)):
        return _verdict({"decision": "keep_previous", "reason": "REDUNDANT_TURN"}, False)
    if added or missing:
        return _terminal("SEMANTIC_MISMATCH", "semantic_error", missing=[asdict(fact) for fact in missing.elements()],
                         added=[asdict(fact) for fact in added.elements()])
    if len(set(origin)) != len(origin) or set(origin) & set(old_en):
        return _terminal("DUPLICATE_OR_MIXED_TURN", "unresolved_turn")
    return _verdict({"decision": "admit", "facts": [asdict(fact) for fact in origin]},
                    paraphrase or lateral_source or lateral_target)
