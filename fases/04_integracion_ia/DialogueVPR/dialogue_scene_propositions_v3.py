"""Gramática bilingüe candidata para hechos de escena, sin referencia esperada."""

import re

from src.tfg_phase0 import dialogue_scene_propositions as legacy
from src.tfg_phase0.dialogue_propositions import Proposition


# Las claves identifican tipos, no nombres propios. El léxico es extensible
# sin cambiar las construcciones ni el cotejo de polaridad y modalidad.
LANDMARKS = {
    "es": {
        "estanque": "pond", "lago": "lake", "puente": "bridge", "torre": "tower",
        "fuente": "fountain", "muro": "wall", "estatua": "statue", "jardín": "garden",
        "quiosco": "kiosk", "arco": "arch",
    },
    "en": {
        "pond": "pond", "lake": "lake", "bridge": "bridge", "tower": "tower",
        "fountain": "fountain", "wall": "wall", "statue": "statue", "garden": "garden",
        "kiosk": "kiosk", "arch": "arch",
    },
}
ORIGINS = {
    "es": {"agua": "water", "tierra": "soil", "arena": "sand", "estanque": "pond",
           "lago": "lake", "fuente": "fountain", "chimenea": "chimney", "suelo": "ground"},
    "en": {"water": "water", "soil": "soil", "sand": "sand", "pond": "pond",
           "lake": "lake", "fountain": "fountain", "chimney": "chimney", "ground": "ground"},
}
# Un origen que nombra una entidad individual puede competir por la anáfora.
MASS_ORIGINS = frozenset({"water", "soil", "sand"})
FOREGROUND = {
    "es": {
        "chorro": "jet", "chorro de agua": "water_jet", "columna de agua": "water_jet",
        "columna de humo": "smoke_column", "columna de vapor": "steam_column",
    },
    "en": {
        "jet": "jet", "jet of water": "water_jet", "water jet": "water_jet",
        "column of water": "water_jet", "column of smoke": "smoke_column",
        "plume of smoke": "smoke_column", "column of steam": "steam_column",
        "plume of steam": "steam_column",
    },
}
BACKGROUND = {
    "es": {"árboles": "trees", "bancos": "benches", "arbustos": "shrubs", "edificios": "buildings"},
    "en": {"trees": "trees", "benches": "benches", "shrubs": "shrubs", "buildings": "buildings"},
}
QUANTITIES = {"es": {"dos": "2", "tres": "3", "varios": "several"},
              "en": {"two": "2", "three": "3", "several": "several"}}
HEIGHT = {"alto": "tall", "alta": "tall", "bajo": "short", "baja": "short",
          "tall": "tall", "high": "tall", "short": "short", "low": "short"}
DIRECTION = {"detrás": "behind", "behind": "behind",
             "delante": "in_front_of", "in front of": "in_front_of"}


def _alternatives(terms):
    return "|".join(re.escape(term) for term in sorted(terms, key=len, reverse=True))


def _named(name, terms):
    return rf"(?P<{name}>{_alternatives(terms)})"


def _near(clause, lang):
    target = _named("target", LANDMARKS[lang])
    spec = {
        "es": rf"(?P<maybe>quizá |quizás |tal vez )?(?P<no>no )?(?:estoy|esté|me encuentro) "
              rf"(?:(?:junto a|al lado de) (?:un|una|la)|junto al|al lado del) {target}",
        "en": rf"(?P<maybe>perhaps |maybe )?i (?:am (?P<no>not )?|(?P<modal>may) (?P<modal_no>not )?be )"
              rf"(?:next to|beside) (?:a|an|the) {target}",
    }
    match = re.fullmatch(spec[lang], clause)
    if not match:
        return ()
    fields = match.groupdict()
    modality = "epistemic" if fields["maybe"] or fields.get("modal") else "asserted"
    negated = bool(fields["no"] or fields.get("modal_no"))
    return (Proposition("next_to", tuple(sorted(("observer", LANDMARKS[lang][match["target"]]))),
                        modality, negated),)


def _foreground(kind, origin):
    # El chorro sin complemento se identifica como agua solo si su origen
    # está expresado literalmente como agua. No se presupone el mecanismo.
    return "water_jet" if kind == "jet" and origin == "water" else kind


def _event_spec(lang):
    origin = _named("origin", ORIGINS[lang])
    if lang == "es":
        nouns = ("chorro", "columna")
        height = _named("height", ("alta", "alto", "baja", "bajo"))
        subject = (rf"(?:un|una) {_named('form', nouns)}(?: {height})?"
                   r"(?: de (?P<material>agua|humo|vapor))?")
        verb = r"(?P<no>no )?(?:sale|salga|surge|surja|emerge|emerja)"
        source = rf"(?:del|de la) {origin}"
        start = r"(?P<maybe>quizá |quizás |tal vez )?"
        return (start + rf"{source} {verb} {subject}", start + rf"{subject} {verb} {source}",
                start + rf"{verb} {subject} {source}")
    height = _named("height", ("tall", "high", "short", "low"))
    subject = rf"(?:a|an) (?:{height} )?{_named('form', FOREGROUND['en'])}"
    verb = r"(?:(?P<no>does not) (?:rise|emerge)|rises|emerges)"
    source = rf"(?:from|out of) the {origin}"
    return (r"(?P<maybe>perhaps |maybe )?" + rf"{subject} {verb} {source}",)


def _background_spec(lang, *, attached):
    background = _named("background", BACKGROUND[lang])
    quantity = _named("quantity", QUANTITIES[lang])
    if lang == "es":
        direction = _named("direction", ("detrás", "delante"))
        explicit = _named("explicit", FOREGROUND["es"])
        referent = (rf"(?: (?:del|de la) {explicit}| (?P<pronoun>de él|de ella))?"
                    if attached else rf" (?:del|de la) {explicit}")
        start = r",? con " if attached else r"(?P<maybe>quizá |quizás |tal vez )?(?P<no>no )?(?:hay|haya) "
    else:
        direction = _named("direction", ("behind", "in front of"))
        explicit = _named("explicit", FOREGROUND["en"])
        referent = (rf"(?: the {explicit}| (?P<pronoun>it))"
                    if attached else rf" the {explicit}")
        start = r",? with " if attached else r"(?P<maybe>perhaps |maybe )?there (?:are|may be) (?P<no>no )?"
    return rf"{start}(?:{quantity} )?{background} {direction}{referent}"


def _relative_fact(row, lang, foreground, *, implicit_safe):
    details = row.groupdict()
    explicit = details.get("explicit")
    if explicit:
        named = FOREGROUND[lang][explicit]
        if named != foreground and not (named == "jet" and foreground == "water_jet"):
            return None
    elif not implicit_safe:
        return None
    modality = (
        "epistemic"
        if details.get("maybe") or (lang == "en" and row[0].startswith("there may be "))
        else "asserted"
    )
    return Proposition(DIRECTION[row["direction"]], (BACKGROUND[lang][row["background"]], foreground),
                       modality, bool(details.get("no")), QUANTITIES[lang].get(row["quantity"]))


def _emergence(clause, lang):
    for pattern in _event_spec(lang):
        match = re.match(pattern, clause)
        if not match:
            continue
        row = match.groupdict()
        name = " de ".join(part for part in (row["form"], row.get("material")) if part)
        if name not in FOREGROUND[lang]:
            continue
        origin = ORIGINS[lang][row["origin"]]
        foreground = _foreground(FOREGROUND[lang][name], origin)
        modality = "epistemic" if row["maybe"] else "asserted"
        height = HEIGHT.get(row["height"], "unspecified")
        fact = Proposition("emerges_from", (foreground, origin, height), modality, bool(row["no"]))
        tail = clause[match.end():]
        if not tail:
            return (fact,)
        adjunct = re.fullmatch(_background_spec(lang, attached=True), tail)
        if adjunct and modality == "asserted" and not row["no"]:
            relation = _relative_fact(adjunct, lang, foreground, implicit_safe=origin in MASS_ORIGINS)
            if relation is not None:
                return fact, relation
    return ()


def parse(units, language, turn):
    """Extiende solo tramos no resueltos por v2. Los residuos se conservan."""
    found, unknown = legacy.parse(units, language, turn)
    gaps, pending, foregrounds = [], [], {}
    for span in unknown:
        literal = legacy.normalize(span["literal"].removesuffix("."))
        facts = _near(literal, language) or _emergence(literal, language)
        if not facts and (relation := re.fullmatch(_background_spec(language, attached=False), literal)):
            pending.append((span, relation))
            continue
        if not facts:
            gaps.append(span)
            continue
        if facts[0].predicate == "emerges_from":
            entity = facts[0].arguments[0]
            key = "jet" if entity == "water_jet" else entity
            foregrounds.setdefault(key, []).append((facts, span))
        else:
            found.extend((fact, span.copy()) for fact in facts)
    for occurrences in foregrounds.values():
        if len(occurrences) == 1:
            facts, span = occurrences[0]
            found.extend((fact, span.copy()) for fact in facts)
        else:
            gaps.extend(span for _, span in occurrences)
    for span, relation in pending:
        kind = FOREGROUND[language][relation["explicit"]]
        key = "jet" if kind == "water_jet" else kind
        occurrences = foregrounds.get(key, [])
        if len(occurrences) != 1:
            gaps.append(span)
            continue
        event = occurrences[0][0][0]
        fact = _relative_fact(relation, language, event.arguments[0], implicit_safe=False)
        if event.modality == "asserted" and not event.negated and fact is not None:
            found.append((fact, span.copy()))
        else:
            gaps.append(span)
    order = lambda span: (span["unit"], span["start"])
    return sorted(found, key=lambda row: order(row[1])), sorted(gaps, key=order)
