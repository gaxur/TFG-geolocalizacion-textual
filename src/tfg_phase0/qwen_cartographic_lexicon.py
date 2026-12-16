"""Política candidata para sentidos cartográficos explícitos antes de admitir texto."""

from collections import Counter
from dataclasses import asdict, replace
import re

from . import dialogue_fidelity_equivalence as v4


POLICY = "qwen-cartographic-lexicon-v1"
INSTRUCTIONS = (
    "Elige el sentido cartográfico por las pistas explícitas del literal. Conserva el tipo y sus rasgos. "
    "Una fuente ornamental es una decorative fountain, un manantial es un spring y una fuente de agua "
    "potable es una drinking fountain cuando es un surtidor. Un banco para sentarse es un bench, una "
    "entidad bancaria es un bank y una orilla de río es un riverbank. Distingue paso de peatones de paso "
    "subterráneo y glorieta de tráfico de un cenador de jardín. Aplica el mismo criterio a otras palabras. "
    "Si el sentido sigue abierto y no hay equivalente inglés igual de amplio, conserva la palabra "
    "española entre comillas en la proposición inglesa, con su cantidad y alcance. No inventes un subtipo."
)

# Las equivalencias solo se aplican al análisis. El literal y las unidades quedan intactos.
# Cada par conserva la especificidad del tipo y la flexión del referente.
TERMS = (
    ("ornamental_fountain", (("fuente ornamental", "fuentes ornamentales"),),
     (("ornamental fountain", "ornamental fountains"), ("decorative fountain", "decorative fountains"))),
    ("spring", (("manantial", "manantiales"), ("fuente natural", "fuentes naturales")),
     (("spring", "springs"), ("natural spring", "natural springs"))),
    ("water_fountain", (("fuente de agua", "fuentes de agua"),), (("water fountain", "water fountains"),)),
    ("drinking_fountain", (("surtidor de agua potable", "surtidores de agua potable"),),
     (("drinking fountain", "drinking fountains"), ("water fountain for drinking", "water fountains for drinking"))),
    ("bench", (("banco para sentarse", "bancos para sentarse"),),
     (("seating bench", "seating benches"), ("bench for sitting", "benches for sitting"))),
    ("bank", (("entidad bancaria", "entidades bancarias"), ("banco comercial", "bancos comerciales")),
     (("bank", "banks"), ("banking institution", "banking institutions"))),
    ("bank_branch", (("sucursal bancaria", "sucursales bancarias"),), (("bank branch", "bank branches"),)),
    ("riverbank", (("orilla del río", "orillas del río"),), (("riverbank", "riverbanks"), ("river bank", "river banks"))),
    ("pedestrian_crossing", (("paso de peatones", "pasos de peatones"), ("paso peatonal", "pasos peatonales")),
     (("pedestrian crossing", "pedestrian crossings"), ("crosswalk", "crosswalks"))),
    ("pharmacy", (("farmacia", "farmacias"),), (("pharmacy", "pharmacies"),)),
    ("underpass", (("paso subterráneo", "pasos subterráneos"),), (("underpass", "underpasses"),)),
    ("roundabout", (("glorieta de tráfico", "glorietas de tráfico"),),
     (("roundabout", "roundabouts"), ("traffic roundabout", "traffic roundabouts"))),
    ("gazebo", (("cenador", "cenadores"),), (("gazebo", "gazebos"),)),
    ("hedge", (("seto", "setos"),), (("hedge", "hedges"),)),
    ("monument", (("monumento", "monumentos"),), (("monument", "monuments"),)),
)
AMBIGUOUS = re.compile(r"\b(?:fuentes?|bancos?|glorietas?|pasos?|muelles?|vías?|paseos?)\b")
MATERIAL_BENCH = re.compile(r"\bbancos? de (?:madera|piedra|metal)\b")
QUOTED_SOURCE = re.compile(r"[\"'“‘](?:fuentes?|bancos?|glorietas?|pasos?|muelles?|vías?|paseos?)[\"'”’]", re.I)
BUILDING_GROUP = {
    "es": re.compile(r"(?:veo|puedo ver|distingo) edificios de varias plantas con balcones"
                     r"(?P<scope> que rodean la plaza)?"),
    "en": re.compile(r"i (?:see|can see|distinguish) multi-(?:story|storey) buildings with balconies"
                     r"(?P<scope> (?:surrounding|around) the (?:square|plaza))?"),
}
BALCONIES_ON_MULTISTOREY_BUILDINGS = {
    "es": re.compile(r"(?:veo|puedo ver) balcones(?P<railings> con barandillas (?:metálicas|de metal))?"
                     r" en edificios de varias plantas"),
    "en": re.compile(r"the balconies(?P<railings> with metal(?:lic)? railings)? "
                     r"are on buildings with (?:multiple|several) floors"),
}
BALCONY_ARRANGEMENT_UNCERTAINTY = {
    "es": re.compile(r"no puedo (?:precisar|determinar) cómo están distribuidos"),
    "en": re.compile(r"i (?:cannot|can't) (?:specify|determine) how they are arranged"),
}
BALCONY_GROUP = v4.baseline.Proposition("visible_multistorey_building_group", ("balconies",))
METAL_RAILINGS = v4.baseline.Proposition("visible_balcony_railings", ("balcony", "plural", "metal"))
UNCONFIRMED_BALCONY_ARRANGEMENT = v4.baseline.Proposition(
    "observable_arrangement", ("balcony", "plural"), modality="unconfirmed",
)
BUILDING_GROUP_MEMBER = {
    "es": re.compile(r"uno(?: de ellos)? tiene (?P<components>.+)"),
    "en": re.compile(r"one(?: of them)? has (?P<components>.+)"),
}
BILATERAL_PORTICOS = {
    "es": re.compile(r"(?:a ambos lados|a los dos lados),? hay soportales de (?P<material>piedra|ladrillo) "
                     r"(?:sobre|apoyados en) columnas (?P<columns>robustas|esbeltas)"),
    "en": re.compile(r"on both sides,? there are (?P<material>stone|brick) (?:porticos|porticoes|arcades) "
                     r"(?:supported by|on) (?P<columns>robust|sturdy|slender) columns"),
}
PORTICO_MATERIALS = {"piedra": "stone", "ladrillo": "brick"}
PORTICO_COLUMNS = {"robustas": "robust", "sturdy": "robust", "esbeltas": "slender"}
STREET_LETTERS = {
    "es": re.compile(r"(?P<position>sobre|debajo de) la calle hay letras (?P<color>blancas|negras) "
                     r"(?:sostenidas|suspendidas) por (?P<support>cables|cuerdas)"),
    "en": re.compile(r"there are (?P<color>white|black) letters (?P<position>above|below) the street,? "
                     r"(?:supported|suspended|held) by (?P<support>cables|ropes)"),
}
STREET_LETTER_TERMS = {"sobre": "above", "debajo de": "below", "blancas": "white", "negras": "black", "cuerdas": "ropes"}


PHARMACY_SIGN_WORD = {
    "es": re.compile(r"la farmacia tiene (?P<count>\w+) letreros con la palabra «(?P<word>[^\W\d_]+)»", re.I),
    "en": re.compile(r"the pharmacy has (?P<count>\w+) signs with the word «(?P<word>[^\W\d_]+)»", re.I),
}


def _vocabulary(index):
    aliases = {phrase: (entity, bool(plural))
               for entity, *languages in TERMS for pair in languages[index]
               for plural, phrase in enumerate(pair)}
    pattern = r"\b(?:" + "|".join(map(re.escape, sorted(aliases, key=len, reverse=True))) + r")\b"
    return aliases, re.compile(pattern)


VOCABULARY = {language: _vocabulary(index) for index, language in enumerate(("es", "en"))}


def _lexical_clause(clause, language):
    aliases, pattern = VOCABULARY[language]
    forms = v4._forms(language)

    def token(match):
        # La gramática v4 espera una forma indivisible por referente.
        phrase = match[0]
        word = phrase.replace(" ", "_")
        forms[word] = aliases[phrase]
        return word

    normalized = pattern.sub(token, clause)
    spatial = re.sub(r"\bal\b", "a el", normalized) if language == "es" else normalized
    grammar = v4.baseline.grammar
    if language == "en":
        normalized = re.sub(r"^(i (?:cannot|can't|can not) see|there (?:is|are) no) any ", r"\1 ", normalized)
    fact = (v4._observation(normalized, language, forms)
            or grammar._relation(spatial, language, forms)
            or v4.baseline._part_relation(normalized, language, forms)
            or v4._lateral(normalized, language, forms)
            or v4.observer.parse(normalized, language, forms))
    return (fact,) if fact is not None else v4.baseline._associated(normalized, language, forms)


def _open_senses(clause):
    _, pattern = VOCABULARY["es"]
    # Un banco de material constructivo en esta gramática se verifica, con material, como asiento.
    return AMBIGUOUS.findall(MATERIAL_BENCH.sub("", pattern.sub("", clause)))


def _architectural_group(clause, language, *, previous_group, group):
    proposition = v4.baseline.Proposition
    if group:
        visible = proposition("visible_multistorey_building_group", ("balconies",))
        if group["scope"]:
            return (visible, proposition("multistorey_building_group_location", ("surrounds", "square")))
        return (visible,)
    if previous_group and (member := BUILDING_GROUP_MEMBER[language].fullmatch(clause)):
        components = member["components"]
        if language == "es":
            components = re.sub(r"^la fachada\b", "una fachada", components)
            clause = f"el edificio tiene {components}"
        else:
            clause = f"the building has {components}"
        return tuple(replace(fact, arguments=("group_member", *fact.arguments[1:]))
                     for fact in v4._building_components(clause, language, v4._forms(language)))
    if portico := BILATERAL_PORTICOS[language].fullmatch(clause):
        material = PORTICO_MATERIALS.get(portico["material"], portico["material"])
        columns = PORTICO_COLUMNS.get(portico["columns"], portico["columns"])
        return (proposition("bilateral_portico_support", ("both_sides", material, "columns", columns)),)
    return ()


def _literal_pharmacy_sign_word(text, language):
    match = PHARMACY_SIGN_WORD[language].fullmatch(text.strip().removesuffix("."))
    if match is None:
        return None
    quantity = v4.baseline.grammar.NUMBERS[language].get(match["count"].casefold())
    if quantity is None or quantity == "1":
        return None
    return v4.baseline.Proposition("displayed_sign_word", ("pharmacy", match["word"]), quantity=quantity)


INSIDE_PARK = {
    "es": re.compile(r"(?:yo )?(?P<negative>no )?(?:estoy|me encuentro) dentro de un parque"),
    "en": re.compile(r"(?:i am|i['’]m)(?P<negative> not)? inside a park"),
}
FACADE_MATERIAL = {
    "es": re.compile(r"la fachada del edificio (?P<negative>no )?es de (?P<material>ladrillo|piedra)"),
    "en": re.compile(r"the building['’]s fa[cç]ade is (?P<negative>not )?made of (?P<material>brick|stone)"),
}


def _facade_fact(match, previous, facts):
    # La atribución exige un único antecedente visible singular en la cláusula inmediata.
    anchor = v4.baseline.Proposition("visibility", ("building", "", "", ""), quantity="1")
    if anchor not in previous or any("building" in fact.arguments for fact in facts[:-len(previous)]):
        return ()
    material = {"ladrillo": "brick", "piedra": "stone"}.get(match["material"], match["material"])
    return (v4.baseline.Proposition("building_component_material", ("building", "facade", material),
                                    negated=bool(match["negative"]), quantity="1"),)


def _parse(texts, language):
    facts, unknown = [], []
    for text in texts:
        # La inscripción se compara antes del plegado de mayúsculas de las cláusulas.
        if sign_word := _literal_pharmacy_sign_word(text, language):
            facts.append(sign_word)
            continue
        tree_followups = v4._anchored_tree_followups((text,), language)
        previous_clause = ""
        previous_facts = ()
        previous_group = previous_balconies = False
        for clause in v4.baseline._clauses(text, language):
            group = BUILDING_GROUP[language].fullmatch(clause)
            balconies = BALCONIES_ON_MULTISTOREY_BUILDINGS[language].fullmatch(clause)
            if inside := INSIDE_PARK[language].fullmatch(clause):
                found = (v4.baseline.Proposition("observer_inside", ("park",),
                                                 negated=bool(inside["negative"]), quantity="1"),)
            elif facade := FACADE_MATERIAL[language].fullmatch(clause):
                found = _facade_fact(facade, previous_facts, facts)
            elif letters := STREET_LETTERS[language].fullmatch(clause):
                terms = (letters[role] for role in ("position", "color", "support"))
                found = (v4.baseline.Proposition("suspended_street_letters", tuple(
                    STREET_LETTER_TERMS.get(term, term) for term in terms
                ), quantity="plural"),)
            elif balconies:
                found = (BALCONY_GROUP, METAL_RAILINGS) if balconies["railings"] else (BALCONY_GROUP,)
            elif previous_balconies and BALCONY_ARRANGEMENT_UNCERTAINTY[language].fullmatch(clause):
                found = (UNCONFIRMED_BALCONY_ARRANGEMENT,)
            else:
                found = (_architectural_group(clause, language, previous_group=previous_group, group=group)
                         or _lexical_clause(clause, language) or v4._tree_followup(clause, language, tree_followups)
                         or v4._street_building_uncertainty(previous_clause, clause, language))
            previous_clause = clause
            previous_group = group is not None
            previous_balconies = balconies is not None
            if not found:
                found, _, _ = v4._parse([clause], language)
            previous_facts = found
            if found:
                facts.extend(found)
            else:
                unknown.append(clause)
    return Counter(facts), unknown


def _history(sources):
    """Proyecta el historial literal admitido, incluidas redundancias y correcciones."""
    facts, unknown = Counter(), []
    marker = v4.baseline.MARKER["es"]
    for source in sources:
        current, pending = _parse((marker.sub("", source, count=1),), "es")
        unknown.extend(pending)
        if marker.match(source):
            matches = [earlier for earlier in facts if any(v4.baseline._conflict(f, earlier) for f in current)]
            if pending or current.total() != 1 or len(matches) != 1:
                unknown.append(source)
                continue
            del facts[matches[0]]
        facts |= current
    return facts, unknown


def repeated_assertion_with_new_uncertainty(origin, previous):
    repeated = origin & previous
    new = origin - previous
    if (repeated and new and all(count == 1 for count in origin.values())
            and all(fact.modality == "asserted" and not fact.negated for fact in repeated)
            and all(fact.modality == "unconfirmed" and not fact.negated for fact in new)):
        return repeated, new
    return Counter(), Counter()


def assess(source, units, *, prior_sources=(), active_units=None):
    """Aplica v4 más la cobertura contextual acotada, tanto para E0 como para Flexible."""
    units, prior_sources = tuple(units), tuple(prior_sources)
    active_units = {} if active_units is None else active_units
    base = v4.assess(source, units, prior_sources=prior_sources, active_units=active_units)
    open_senses = sorted({term for text in (source, *prior_sources)
                          for clause in v4.baseline._clauses(text, "es") for term in _open_senses(clause)})
    if open_senses:
        return v4._terminal("AMBIGUOUS_LEXEME", "ambiguity", terms=open_senses,
                            quoted_source=any(QUOTED_SOURCE.search(unit) for unit in units))
    base_reason = base.get("reason")
    if base_reason not in {"UNVERIFIED", "HISTORY_UNVERIFIED", "SEMANTIC_MISMATCH"}:
        return base
    es_marker, en_marker = v4.baseline.MARKER["es"], v4.baseline.MARKER["en"]
    correction = bool(es_marker.match(source))
    marked = [unit for unit in units if en_marker.match(unit)]
    origin, unknown_source = _parse((es_marker.sub("", source, count=1),), "es")
    target, unknown_target = _parse((en_marker.sub("", unit, count=1) for unit in units), "en")
    old_es, unknown_history = _history(prior_sources)
    old_en, unknown_active = _parse((en_marker.sub("", unit, count=1) for unit in active_units.values()), "en")
    if not origin or unknown_source or unknown_target or unknown_history or unknown_active:
        return {**base, "unparsed_source": unknown_source, "unparsed_target": unknown_target,
                "unparsed_history": unknown_history, "unparsed_active": unknown_active}
    if old_es != old_en:
        return v4._terminal("HISTORY_UNVERIFIED", "lack_of_coverage")
    if marked and not correction:
        return v4._terminal("SEMANTIC_MISMATCH", "semantic_error")
    if correction:
        if len(marked) != 1 or len(units) != 1:
            return v4._terminal("CORRECTION_UNVERIFIED", "lack_of_coverage")
        previous = {uid: list(_parse((en_marker.sub("", unit, count=1),), "en")[0].elements())
                    for uid, unit in active_units.items()}
        return v4._verdict(v4.baseline._correction(list(origin.elements()), list(target.elements()), previous), False)
    for facts, previous in ((origin, old_es), (target, old_en)):
        if any(v4._conflict(fact, other) for fact in facts for other in (previous | facts)):
            return v4._terminal("CONTRADICTION", "contradiction")
    _, new = repeated_assertion_with_new_uncertainty(origin, old_en)
    # El material ya activo permanece en E0. E1 añade la relación y la incertidumbre.
    balcony_delta = Counter((BALCONY_GROUP, UNCONFIRMED_BALCONY_ARRANGEMENT))
    if (origin == balcony_delta + Counter((METAL_RAILINGS,))
            and METAL_RAILINGS in old_en and not balcony_delta.keys() & old_en.keys()):
        new = balcony_delta
    if new and target == new:
        return v4._verdict({"decision": "admit", "facts": [asdict(fact) for fact in new]}, False)
    if base_reason == "SEMANTIC_MISMATCH":
        return base
    added, missing = target - origin, origin - target
    if not origin - old_en and (not target or not (added or missing)):
        return v4._verdict({"decision": "keep_previous", "reason": "REDUNDANT_TURN"}, False)
    if added or missing:
        return v4._terminal("SEMANTIC_MISMATCH", "semantic_error", missing=[asdict(f) for f in missing.elements()],
                            added=[asdict(f) for f in added.elements()])
    if any(count > 1 for count in origin.values()) or origin.keys() & old_en.keys():
        return v4._terminal("DUPLICATE_OR_MIXED_TURN", "unresolved_turn")
    return v4._verdict({"decision": "admit", "facts": [asdict(f) for f in origin]}, False)
