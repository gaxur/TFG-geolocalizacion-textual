"""Construcciones bilingües de escena para el comparador offline de historial."""

import re
import unicodedata

from .dialogue_propositions import Proposition, _parse


TERMS = {
    "size": {"ampli[ao]": "wide", "anch[ao]": "wide", "estrech[ao]": "narrow",
             "wide": "wide", "spacious": "wide", "narrow": "narrow"},
    "colour": {"rojiz[ao]s?": "reddish", "blanc[ao]s?": "white",
               "reddish": "reddish", "white": "white"},
    "material": {"ladrillo": "brick", "brick": "brick", "piedra": "stone",
                 "stone": "stone", "hierro": "iron", "iron": "iron", "madera": "wood", "wood": "wood",
                 "adoquines": "cobblestones", "cobblestones": "cobblestones"},
    "decor": {"ornamentad[ao]": "ornate", "decorad[ao]": "ornate", "sobri[ao]": "plain",
              "ornate": "ornate", "decorated": "ornate", "plain": "plain"},
    "degree": {"muy poca": "very_little", "very little": "very_little",
               "poca": "little", "little": "little", "abundante": "abundant", "abundant": "abundant"},
    "surface": {"suelo": "ground", "superficie": "ground", "ground": "ground", "surface": "ground"},
    "area": {"zona peatonal": "pedestrian_area", "espacio peatonal": "pedestrian_area",
             "pedestrian area": "pedestrian_area", "pedestrian space": "pedestrian_area",
             "plaza": "square", "square": "square", "patio": "courtyard", "courtyard": "courtyard"},
}


def _group(kind, name=None):
    return rf"(?P<{name or kind}>{'|'.join(TERMS[kind])})"


def _term(kind, literal):
    return next(value for pattern, value in TERMS[kind].items() if re.fullmatch(pattern, literal))


def normalize(text):
    return unicodedata.normalize("NFC", " ".join(text.casefold().replace("’", "'").split()))


def _area(clause, language):
    area, size, colour, facade, balcony = (
        _group("area"), _group("size"), _group("colour"), _group("material", "facade"), _group("material", "balcony")
    )
    location = {
        "es": rf"(?:me encuentro|estoy) en (?:una |un ){area} {size}",
        "en": rf"i am (?:located )?in a {size} {area}",
    }
    surroundings = {
        "es": rf", rodead[ao] de edificios de varias plantas con fachadas de {facade} {colour} y balcones de {balcony}",
        "en": rf", surrounded by (?:multi-story|multi-storey) buildings with {colour} {facade} facades and {balcony} balconies",
    }
    match = re.fullmatch(location[language] + rf"(?:{surroundings[language]})?", clause)
    if not match:
        return ()
    facts = [Proposition("witness_area", ("scene", _term("area", match["area"]))),
             Proposition("area_size", ("scene", _term("size", match["size"])))]
    if match["facade"]:
        buildings = "buildings_around_scene"
        facts.extend((
            Proposition("surrounded_by", ("scene", buildings)),
            Proposition("storeys", (buildings,), quantity="multiple"),
            Proposition("facade_material", (buildings, _term("material", match["facade"]))),
            Proposition("facade_colour", (buildings, _term("colour", match["colour"]))),
            Proposition("balcony_material", (buildings, _term("material", match["balcony"]))),
        ))
    return tuple(facts)


def _ground_floor(clause, language):
    patterns = {
        "es": r"en la planta baja de los edificios hay soportales con arcos(?: y (?P<business>varios establecimientos|varias tiendas))?",
        "en": r"on the ground floor of the buildings there are (?:porticos with arches|arched porticos)"
              r"(?: and (?P<business>several establishments|several shops))?",
    }
    match = re.fullmatch(patterns[language], clause)
    if not match:
        return ()
    floor = "ground_floor_of_buildings"
    facts = [Proposition("has_porticos", (floor, "arched"))]
    if match["business"]:
        kind = "shops" if match["business"] in {"varias tiendas", "several shops"} else "establishments"
        facts.append(Proposition("has_businesses", (floor, kind), quantity="several"))
    return tuple(facts)


def _surface_or_vegetation(clause, language):
    surface, material, degree = _group("surface"), _group("material"), _group("degree")
    patterns = {
        "es": (rf"(?:el|la) {surface} está pavimentad[oa] con {material}(?: y (?P<little>apenas hay vegetación))?",
               rf"(?:veo |observo |hay ){degree} vegetación", r"apenas hay vegetación"),
        "en": (rf"the {surface} is paved with {material}(?: and (?P<little>there is little vegetation))?",
               rf"(?:i see |i can see |there is ){degree} vegetation", r"there is hardly any vegetation"),
    }
    paving, abundance, sparse = patterns[language]
    if match := re.fullmatch(paving, clause):
        facts = [Proposition("paving", ("scene", _term("material", match["material"])))]
        if match["little"]:
            facts.append(Proposition("vegetation_amount", ("visible_scene", "little")))
        return tuple(facts)
    if match := re.fullmatch(abundance, clause):
        return (Proposition("vegetation_amount", ("visible_scene", _term("degree", match["degree"]))),)
    if re.fullmatch(sparse, clause):
        return (Proposition("vegetation_amount", ("visible_scene", "little")),)
    return ()


def _architecture(clause, language, focus):
    colour, material, decor = _group("colour"), _group("material"), _group("decor")
    patterns = {
        "es": (
            rf"destaca un edificio de fachada {colour}(?: con elementos decorativos de {material} clara "
            r"alrededor de (?P<features>las ventanas y los balcones|las ventanas|los balcones))?",
            rf"su diseño es (?P<comparator>más|menos) {decor} que el de los edificios contiguos",
        ),
        "en": (
            rf"a building with a {colour} facade stands out(?: in this area)?(?:, featuring decorative elements "
            rf"of light {material} around (?P<features>the windows and balconies|the windows|the balconies))?",
            rf"its design is (?P<comparator>more|less) {decor} than that of the adjacent buildings",
        ),
    }
    description, comparison = patterns[language]
    if match := re.fullmatch(description, clause):
        facts = [Proposition("stands_out", ("described_building", "scene")),
                 Proposition("facade_colour", ("described_building", _term("colour", match["colour"])))]
        if match["features"]:
            features = match["features"]
            material = _term("material", match["material"])
            for word, part in (("ventanas" if language == "es" else "windows", "windows"),
                               ("balcones" if language == "es" else "balconies", "balconies")):
                if word in features:
                    facts.append(Proposition("decorative_surround", ("described_building", part, "light", material)))
        return tuple(facts)
    if focus and (match := re.fullmatch(comparison, clause)):
        direction = "more" if match["comparator"] in {"más", "more"} else "less"
        return (Proposition("relative_design", ("described_building", "adjacent_buildings",
                                                direction, _term("decor", match["decor"]))),)
    return ()


def _uncertainty(clause, language):
    patterns = {
        "es": r"no puedo confirmar si hay árboles(?P<kind> ni decir de qué tipo son)?",
        "en": r"i (?:cannot|can't) confirm (?:if|whether) there are trees(?P<kind> or specify their type)?",
    }
    if match := re.fullmatch(patterns[language], clause):
        facts = [Proposition("identification_status", ("tree", "existence"), "unconfirmed")]
        if match["kind"]:
            facts.append(Proposition("identification_status", ("tree", "type"), "unconfirmed"))
        return tuple(facts)
    return ()


def parse(units, language, turn, *, subject=None):
    """Devuelve proposiciones con sus tramos y conserva el residuo sin interpretar."""
    known, unknown = _parse(units, language)
    pieces = {(span["unit"], span["start"]): (span, []) for span in unknown}
    for fact, span in known:
        pieces.setdefault((span["unit"], span["start"]), (span, []))[1].append(fact)
    found, remainder = [], []
    focus = False
    for _, (span, parsed) in sorted(pieces.items()):
        clause = normalize(span["literal"].removesuffix("."))
        facts = (parsed or _area(clause, language) or _ground_floor(clause, language)
                 or _surface_or_vegetation(clause, language) or _architecture(clause, language, focus)
                 or _uncertainty(clause, language))
        if not facts and subject and language == "es" and clause.startswith(("está ", "no está ")):
            facts = [fact for fact, _ in _parse([f"{subject} {clause}"], language)[0]]
        if not facts:
            remainder.append(span)
        focus = any(fact.predicate == "stands_out" for fact in facts)
        for fact in facts:
            # La referencia local admite distintas divisiones de unidades en ambos idiomas.
            entity = f"building_at_{turn}"
            arguments = tuple(entity if arg == "described_building" else arg for arg in fact.arguments)
            found.append((Proposition(fact.predicate, arguments, fact.modality, fact.negated, fact.quantity), span.copy()))
    return found, remainder
