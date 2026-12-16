"""Prueba acotada de equivalencia de observaciones exteriores de desarrollo.

Consume por completo y en paralelo los dos textos. Nunca genera unidades para
el recuperador. Una regla desconocida, una referencia no única o una duda
no resuelta dejan intacto el diagnóstico conservador del comparador.
"""
import re

from .qwen_evidence_recovery import _ATTRIBUTE_FORMS, _MATERIALS, _NOUN_PAIRS, _PLURAL_PAIRS


# Inicio del alineador compartido. Se empaqueta en el inventario privado de Qwen.
ALIGNMENT_VERSION = "qwen-exterior-alignment-dev-v2"
_ALIGN_NOUN = {
    **_NOUN_PAIRS, **_PLURAL_PAIRS,
    "sendero": "trail|path", "construcción": "structure|building",
    "comercios": "shops|stores", "pasos de peatones": "pedestrian crossings|crosswalks",
    "cruce de calles": "street intersection|intersection of streets",
    "zona de césped": "grassy area|area of grass", "zona de agua": "water area|area of water",
    "aceras": "sidewalks", "plantas bajas": "ground floors", "balcones": "balconies",
    "vehículos": "vehicles", "coches": "cars", "plantas": "floors|storeys|stories",
}
_ALIGN_MOD = {
    **_ATTRIBUTE_FORMS, "pequeña": "small", "pequeño": "small", "alto": "tall",
    "alta": "tall", "más pequeño": "smaller", "más pequeña": "smaller",
}
_ALIGN_DET = {
    "un": "a|an", "una": "a|an", "el": "the", "la": "the", "los": "the", "las": "the",
    "varios": "several", "varias": "several", "algunos": "some", "algunas": "some",
    **{w: f"{v}|{n}" for n, (w, v) in enumerate(zip(
        "dos tres cuatro cinco seis siete ocho nueve diez once doce".split(),
        "two three four five six seven eight nine ten eleven twelve".split(), strict=True), 2)},
}
_ALIGN_LINK = {
    "estoy": "i am", "me encuentro": "i am", "hay": "there is|there are",
    "veo": "i see|i can see", "junto a": "next to|beside", "al lado de": "next to|beside",
    "en": "in|on", "con": "with", "y": "and", ",": ",", "a ambos lados": "on both sides",
    "cerca de": "near|close to", "lejos de": "far from", "a un lado": "on one side",
    "en uno de sus lados": "on one of its sides", "en otro": "on another",
    "enfrente": "in front|in front of me|opposite me", "alrededor": "around|all around",
    "a mi derecha": "on my right|to my right", "a mi izquierda": "on my left|to my left",
    "rodeado de": "surrounded by", "rodeada de": "surrounded by",
    "que se divide en": "that splits into|which splits into",
    "del parque": "in the park|of the park", "que la bordea": "bordering it|that borders it",
    "que lo bordea": "bordering it|that borders it",
    "desde los que se puede observar": "from which one can observe",
    "desde los que se puede ver": "from which one can see",
    "por la que circulan": "where", "tienen": "have", "tiene": "has",
    "forman": "form", "forma": "forms", "una y": "a y", "una v": "a v",
    "forma humana": "a human shape|a human form",
    "de distintos colores": "of different colors|of different colours|different colors",
    "están": "are", "está": "is", "en fila": "in a row", "en círculo": "in a circle", "es": "is", "son": "are",
    **{f"de {es}": f"made of {en}|of {en}" for es, en in _MATERIALS.items()},
}
_ALIGN_NUMBER = {key: value for key, value in _ALIGN_DET.items() if value[-1].isdigit()}
_ALIGN_FIELDS = {
    **{name: "shape" for name in ("straight", "curved", "rectangular", "round", "square", "oval", "circular")},
    "wide": "width", "narrow": "width", "tall": "height", "small": "size", "smaller": "size",
}


def _align_take(text, words):
    """El prefijo máximo debe consumir palabras enteras y la puntuación se coteja aparte."""
    for term in sorted(words, key=len, reverse=True):
        if text == term or text.startswith(term + " "):
            return term, text[len(term):].lstrip()
    return "", text


def _align_words(value):
    clean = value.strip().casefold().removesuffix(".")
    if not re.fullmatch(r"[a-záéíóúüñ0-9 ,]+", clean):
        return ""
    return " ".join(clean.replace(",", " , ").split())


def _align_pair(es, en):
    """Alineación monótona. Solo se permutan adjetivo y nombre o se pospone «visible»."""
    left, right = _align_words(es), _align_words(en)
    if not left or not right:
        return None
    trace = []
    while left and right:
        source, remainder = _align_take(left, _ALIGN_LINK)
        noun = field = ""
        if source:
            translated, tail = _align_take(right, _ALIGN_LINK[source].split("|"))
            if source == "y" and not translated and right.startswith(", and "):
                translated, tail = ", and", right[6:]
            # El español puede omitir el segundo «hay». El inglés puede
            # repetirlo si la cláusula conserva el mismo marco y el singular.
            if (source == "en otro" and translated and tail.startswith("there is ")
                    and trace and trace[0][0] == "en uno de sus lados"
                    and len(trace) == 4 and trace[1][0] == "hay" and trace[-1][0] == "y"
                    and remainder.startswith(("un ", "una "))):
                translated += " there is"
                tail = tail.removeprefix("there is ")
            if source == "en" and translated:
                # La distinción interior/superficie no se resuelve por similitud.
                domain, _ = _align_take(remainder, _ALIGN_DET)
                place, _ = _align_take(remainder[len(domain):].strip(), _ALIGN_NOUN)
                preposition = {"calle": "on", "paseo": "on", "sendero": "on", "camino": "on",
                               "aceras": "on", "plantas bajas": "on", "plaza": "in", "parque": "in"}
                if preposition.get(place) != translated:
                    return None
            if source == "por la que circulan":
                # El verbo se desplaza detrás del sujeto en la relativa inglesa.
                subject, remainder = _align_take(remainder, _ALIGN_NOUN)
                if not translated or subject not in {"coches", "vehículos"}:
                    return None
                moving, tail = _align_take(tail, [v + " " + action for v in _ALIGN_NOUN[subject].split("|")
                                                for action in ("are circulating", "pass", "drive")])
                if not moving:
                    return None
                source += " " + subject
                translated += " " + moving
            if source in {"en fila", "en círculo", "una y", "una v"}:
                field = "layout"
            elif source in {"forma humana", "de distintos colores"}:
                field = "shape" if source == "forma humana" else "color"
            elif source.removeprefix("de ") in _MATERIALS:
                field = "material"
        else:
            visibility, rest = _align_take(left, ("se ve", "se ven"))
            det, rest = _align_take(rest, _ALIGN_DET)
            number = ""
            if det in {"los", "las"}:
                number, rest = _align_take(rest, _ALIGN_NUMBER)
            prefix, rest = _align_take(rest, _ALIGN_MOD)
            noun, rest = _align_take(rest, _ALIGN_NOUN)
            if not noun and (not prefix or det or visibility):
                return None
            suffix, remainder = _align_take(rest, _ALIGN_MOD) if noun and not prefix else ("", rest)
            adj = suffix or prefix
            source = left[:len(left)-len(remainder)].strip()
            parts = []
            if det:
                parts.append(_ALIGN_DET[det])
            if number:
                parts.append(_ALIGN_NUMBER[number])
            if adj:
                parts.append(_ALIGN_MOD[adj])
                field = _ALIGN_FIELDS.get(_ALIGN_MOD[adj], "color")
            if noun:
                parts.append(_ALIGN_NOUN[noun])
            if visibility:
                parts.append("is visible|can be seen" if visibility == "se ve" else "are visible|can be seen")
            tail = right
            for alternatives in parts:
                word, tail = _align_take(tail, alternatives.split("|"))
                if not word:
                    return None
            translated = right[:len(right)-len(tail)].strip()
            if noun == "plantas":
                if det not in _ALIGN_NUMBER:
                    return None
                field = "floors"
        if not translated or len(remainder) >= len(left) or len(tail) >= len(right):
            return None
        trace.append([source, translated, noun, field])
        left, right = remainder, tail
    return trace if not left and not right else None


def _align_fragments(source):
    # No descartar signos, modificadores o fragmentos que no entienda la gramática.
    items = re.split(r"(?<=\.)\s+", source.strip())
    return items if all(_align_words(item) for item in items) else []


def _width_terms(source):
    """Solo una anchura en metros enteros, con sujeto y precisión expresos."""
    match = re.fullmatch(r"((?:el|la) ([a-záéíóúüñ]+)) mide (unos |aproximadamente )?"
                         r"([a-z]+|[1-9][0-9]?) metros de ancho", _align_words(source))
    if not match:
        return None
    subject, noun, approximation, amount = match.groups()
    if noun not in _NOUN_PAIRS:
        return None
    numbers = _ALIGN_NUMBER.get(amount, "").split("|")
    if amount.isdecimal() and int(amount) >= 2:
        numbers = next((v.split("|") for v in _ALIGN_NUMBER.values() if v.endswith("|" + amount)), [amount])
    if not numbers[0]:
        return None
    qualifiers = ("about ", "approximately ", "around ") if approximation else ("",)
    options = {f"{q}{n} {m} wide" for q in qualifiers for n in numbers for m in ("meters", "metres")}
    return subject, noun, options


def _width_alignment(source, unit):
    terms = _width_terms(source)
    if not terms:
        return None
    subject, noun, options = terms
    left = _align_words(source)
    right = _align_words(unit)
    label, rest = _align_take(right, ["the " + n for n in _ALIGN_NOUN[noun].split("|")])
    if not label or not rest.startswith("is ") or rest[3:] not in options:
        return None
    return [[subject, label, noun, ""], ["mide", "is", "", ""],
            [left.removeprefix(subject + " mide "), rest[3:], "", "width"]]


def _structural_alignment(source, units, prior, active):
    """Prueba completa de prefijo y turnos. Las abstenciones no aportan unidades."""
    if not units or not isinstance(active, dict) or bool(prior) != bool(active):
        return None
    history = [*prior, source]
    if len(history) > 4:
        return None
    spans, expected = [], []
    for turn, row in enumerate(history):
        abstained = turn and turn < len(prior) and re.fullmatch(
            r"no (?:distingo|alcanzo a distinguir) (?:eso|ese detalle)[.]?", row.strip(), re.I)
        group = [] if abstained else _align_fragments(row)
        if not group and not abstained:
            return None
        spans.append(group)
        if turn < len(prior):
            expected.extend(f"{turn}.{i+1}" for i in range(len(group)))
    if list(active) != expected or len(spans[-1]) != len(units):
        return None
    targets = iter([*active.values(), *units])
    records, seen, gloss, fields = [], {}, {}, set()
    for turn, group in enumerate(spans):
        for phrase in group:
            unit = next(targets)
            trace = _align_pair(phrase, unit)
            if not trace and turn:
                trace = _width_alignment(phrase, unit)
            if not trace:
                return None
            if turn:
                # Una sola atribución explícita a un referente único ya presente en E0.
                if (len(group) != 1 or len(trace) != 3 or trace[1][0] not in
                        {"es", "son", "tienen", "tiene", "forman", "forma", "están", "está", "mide"} or not trace[2][3]):
                    return None
                subject = trace[0][2]
                if (not subject or seen.get(subject) != 1 or trace[0][3]
                        or not re.fullmatch(r"(?:el|la|los|las) (?:(?:dos|tres|cuatro) )?" + re.escape(subject),
                                            trace[0][0])):
                    return None
                if trace[2][2] and trace[2][2] != "plantas":
                    return None
                if (subject, trace[2][3]) in fields:
                    return None
                fields.add((subject, trace[2][3]))
            for origin, target, noun, field in trace:
                if not noun:
                    continue
                names = [name for name in _ALIGN_NOUN[noun].split("|") if re.search(rf"\b{name}\b", target)]
                if len(names) != 1 or gloss.setdefault(noun, names[0]) != names[0]:
                    return None
                if any(other != noun and val == names[0] for other, val in gloss.items()):
                    return None
                if not turn:
                    # Un subconjunto de un grupo ("algunos X tienen…") no crea
                    # por sí mismo un grupo adicional al que vincular el turno.
                    if not (origin.startswith(("algunos ", "algunas ")) and seen.get(noun) == 1
                            and any(chunk[0] == "tienen" for chunk in trace)):
                        seen[noun] = seen.get(noun, 0) + 1
                    if field:
                        fields.add((noun, field))
            records.append(trace)
    # No resolver banco financiero/asiento por mera proximidad a una plaza.
    route_names = {}
    for noun, name in gloss.items():
        key, value = noun.removesuffix("s"), name.removesuffix("s")
        if key in {"paseo", "camino", "sendero"} and route_names.setdefault(value, key) != key:
            return None
    if "bancos" in seen and seen["bancos"] != 1:
        return None
    unresolved = []
    if "banco" in seen or ("bancos" in seen and not re.search(
            r"\bbancos desde los que se puede (?:ver|observar)\b", history[0], re.I)):
        unresolved.append("banco")
    if "paseo" in seen and not re.search(r"\b(?:un|el) paseo (?:ancho|estrecho|rodeado)\b", history[0], re.I):
        return None
    return {"policy": ALIGNMENT_VERSION, "segments": records, "prefix_units": len(active),
            "unresolved": unresolved}


def exterior_alignment(source, units, prior, active):
    """Solo acepta una prueba completa que no deje ambigüedades léxicas."""
    proof = _structural_alignment(source, units, prior, active)
    if proof:
        return proof if not proof["unresolved"] else None
    return _literal_alignment(source, units, prior, active)


def _literal_alignment(source, units, prior, active):
    """Verifica una única cita de E0. Nunca decide el sentido del sustantivo.

    Se usa una glosa temporal solo para localizar el mismo hueco sintáctico
    en ambos idiomas. La prueba publicada conserva el texto realmente citado.
    """
    initial = prior[0] if prior else source
    mentions = re.findall(r"\bbancos?\b", initial, re.I)
    if len(mentions) != 1 or any(re.search(r"\bbancos?\b", s, re.I) for s in [*prior, source][1:]):
        return None
    term = mentions[0]
    quoted = f'"{term}"'
    gloss = _ALIGN_NOUN[term.lower()]
    targets = [*active.values(), *units]
    if (sum(t.count(quoted) for t in targets) != 1
            or sum(t.count('"') for t in targets) != 2):
        return None
    if any(re.search(r"\b(?:banks?|bench(?:es)?)\b", t, re.I) for t in targets):
        return None
    shadow = {key: t.replace(quoted, gloss) for key, t in active.items()}
    proof = _structural_alignment(source, [t.replace(quoted, gloss) for t in units], prior, shadow)
    if not proof or proof["unresolved"] != ["banco"]:
        return None
    slots = [slot for row in proof["segments"] for slot in row if slot[2] == term.lower()]
    if len(slots) != 1 or slots[0][3]:
        return None
    slots[0][1] = re.sub(rf"\b{gloss}\b", quoted, slots[0][1])
    return {**proof, "unresolved": [], "preserved_ambiguity": [term]}


def literal_restitution(source, units, excluded):
    """Devuelve una edición con offsets originales solo si el bloque completo se alinea."""
    nouns = list(re.finditer(r"\bbancos?\b", source, re.I))
    senses = [(i, m) for i, en in enumerate(units)
              for m in re.finditer(r"\b(?:banks?|bench(?:es)?)\b", en, re.I)]
    if len(nouns) != 1 or len(senses) != 1:
        return None
    noun, (i, sense) = nouns[0], senses[0]
    if i in excluded or noun[0].lower().endswith("s") != sense[0].lower().endswith("s"):
        return None
    cited = f'"{noun[0]}"'
    candidate = list(units)
    candidate[i] = units[i][:sense.start()] + cited + units[i][sense.end():]
    if not _literal_alignment(source, candidate, [], {}):
        return None
    return candidate, dict(unit=i, span=list(sense.span()), reason="preserve_ambiguity", to=cited,
                           source=dict(span=list(noun.span()), literal=noun[0]), **{"from": sense[0]})


# Cada familia contiene valores incompatibles entre sí. Las alternativas
# de un mismo valor (p. ej. dos traducciones de «sendero») se agrupan.
_CONTRASTS = {
    "orientation": (("enfrente", "in front|in front of me|opposite me"),
                    ("detrás de mí", "behind me"), ("a mi izquierda", "on my left|to my left"),
                    ("a mi derecha", "on my right|to my right"), ("a un lado", "on one side"),
                    ("en otro", "on another"), ("a ambos lados", "on both sides")),
    "proximity": (("cerca de", "near|close to"), ("lejos de", "far from"),
                  ("junto a", "next to|beside")),
    "spatial_relation": (("que la bordea", "bordering it|that borders it"),
                         ("que lo bordea", "bordering it|that borders it"), ("que cruza", "crossing it")),
    "amount": (("varios", "several"), ("varias", "several"), ("algunos", "some"),
               ("algunas", "some"), ("todos", "all"), ("todas", "all"), *_ALIGN_NUMBER.items()),
    "arrangement": (("en fila", "in a row"), ("en círculo", "in a circle"), ("una y", "a Y"), ("una v", "a V")),
    "shape": (("forma humana", "a human shape|a human form"), ("forma redonda", "a round shape"),
              ("forma cuadrada", "a square shape")),
    "appearance": (("de distintos colores", "of different colors|of different colours|different colors"),
                   ("del mismo color", "of the same color|of the same colour")),
    "modifier": (*_ALIGN_MOD.items(), ("más grande", "larger")),
    "material": tuple(_MATERIALS.items()),
    "referent": (*_ALIGN_NOUN.items(), ("plátano de sombra", "plane tree"), ("pinos", "pines"),
                 ("casa", "house"), ("torre", "tower"), ("carretera", "road"), ("bancos financieros", "banks")),
}


def _alternatives(text):
    return {item.casefold() for item in text.split("|")}


def _single_contrasts(es, en):
    # Una discrepancia de medida solo se prueba si el resto del enunciado y
    # del prefijo coincide. El ejemplo de cotejo no se usa como traducción.
    if terms := _width_terms(es):
        measure = re.fullmatch(
            r"the [a-z]+ is ((?:(?:about|approximately|around|exactly|at least|at most|"
            r"(?:no )?(?:more|less) than|over|under|up to) )?"
            r"(?:[0-9]+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve) "
            r"(?:met(?:er|re)s?|centimet(?:er|re)s?|kilomet(?:er|re)s?|feet|yards?)"
            r"(?: wide| high| tall| long| deep)?)\.?", en, re.I)
        if measure and measure[1].casefold() not in terms[2]:
            yield "width", *measure.span(1), min(terms[2])
    for kind, family in _CONTRASTS.items():
        expected = {}
        for literal, value in family:
            if re.search(rf"(?<!\w){re.escape(literal)}(?!\w)", es, re.I):
                for candidate in _alternatives(value):
                    expected.setdefault(candidate, set()).update(_alternatives(value))
        if not expected:
            continue
        words = {word for _, value in family for word in _alternatives(value)}
        pattern = "|".join(re.escape(term) for term in sorted(words, key=lambda x: (-len(x), x)))
        for match in re.finditer(rf"(?<!\w)(?:{pattern})(?!\w)", en, re.I):
            for alternative in sorted(expected):
                if match[0].casefold() not in expected[alternative]:
                    yield kind, match.start(), match.end(), alternative
    # La ausencia de un cuantificador también se localiza por su sustantivo.
    for det in ("varios", "varias", "algunos", "algunas"):
        if not re.search(rf"\b{det}\b", es, re.I):
            continue
        for noun in _ALIGN_NOUN:
            if not re.search(rf"\b{det} {re.escape(noun)}\b", es, re.I):
                continue
            for form in sorted(_alternatives(_ALIGN_NOUN[noun])):
                for match in re.finditer(rf"\b{re.escape(form)}\b", en, re.I):
                    yield "missing_quantifier", match.start(), match.start(), _ALIGN_DET[det] + " "


def exterior_conflict(source, units, prior, active):
    """Busca una discrepancia localizada sin generar una traducción para CT2L.

    La prueba negativa exige que todo el resto del prefijo corresponda.
    Ante cobertura insuficiente no se deduce una contradicción. El contraste
    no selecciona sentidos ambiguos ni autoriza a sustituir la salida nativa.
    """
    if (not units or len(units) > 8 or sum(map(len, units)) > 2400
            or len(source) > 2400 or len(_align_fragments(source)) != len(units)
            or _structural_alignment(source, units, prior, active)):
        return None
    tests = 0
    for i, (es, en) in enumerate(zip(_align_fragments(source), units, strict=True)):
        if not _align_words(en):
            continue
        for kind, a, b, alternative in _single_contrasts(es, en):
            tests += 1
            if tests > 160:
                return None
            hypothetical = list(units)
            hypothetical[i] = en[:a] + alternative + en[b:]
            proof = (_structural_alignment(source, hypothetical, prior, active)
                     or _literal_alignment(source, hypothetical, prior, active))
            if not proof:
                continue
            if "banco" in proof["unresolved"] and {en[a:b].casefold(), alternative} & {"banks", "benches"}:
                continue
            return dict(kind="bilingual_conflict", feature=kind, unit=i, span=[a,b],
                        observed=en[a:b], source=es, comparison=alternative.strip(),
                        applied=False, unresolved=proof["unresolved"])
    return None
