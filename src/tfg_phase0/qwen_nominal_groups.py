"""Estructura bilingüe de conjuntos, piezas y complementos de nombre.

Los límites de la coordinación y los complementos se comprueban en ambas lenguas.
No se pueden intercambiar los nombres, desplazar un atributo ni ignorar un resto.
"""
from functools import lru_cache
import re
import json

from . import qwen_grounded_clauses as clauses


# Los sentidos simples los aporta el vocabulario cartográfico existente. Estas
# locuciones designan unidades indivisibles dentro de un grupo observado.
NOUNS = (
    ("avenue", ("avenida", "avenidas"), ("avenue", "avenues")),
    ("path", ("sendero", "senderos"), ("path", "paths")),
    ("bike_lane", ("carril bici", "carriles bici"), ("bike lane", "bike lanes")),
    ("paved_surface", ("pavimento", "pavimentos"), ("paved surface", "paved surfaces")),
    ("traffic_light", ("semáforo", "semáforos"), ("traffic light", "traffic lights")),
    ("fence", ("valla", "vallas"), ("fence", "fences")),
    ("garden", ("jardín", "jardines"), ("garden", "gardens")),
    ("hotel", ("hotel", "hoteles"), ("hotel", "hotels")),
    ("museum", ("museo", "museos"), ("museum", "museums")),
    ("house", ("casa", "casas"), ("house", "houses")),
    ("row", ("hilera", "hileras"), ("row", "rows")),
    ("ground_floor", ("planta baja", "plantas bajas"), ("ground floor", "ground floors")),
    ("floor", ("planta", "plantas"), ("floor", "floors")),
    ("grating", ("reja", "rejas"), ("grating", "gratings")),
    ("grating", ("reja", "rejas"), ("grille", "grilles")),
    ("commercial_premises", ("local comercial", "locales comerciales"), (None, "commercial premises")),
    ("commercial_establishment", ("establecimiento comercial", "establecimientos comerciales"),
     ("commercial establishment", "commercial establishments")),
    ("hair_salon", ("peluquería", "peluquerías"), ("hair salon", "hair salons")),
)
SIDES = {
    "es": {"a mi izquierda": "observer_left", "a mi derecha": "observer_right"},
    "en": {"to my left": "observer_left", "to my right": "observer_right",
           "on my left": "observer_left", "on my right": "observer_right"},
}
# No se confunde el sujeto de una observación con una pieza de ese sujeto.
ROOT_PREDICATES = {
    "es": {"hay": "exists", "se encuentran": "located", "se extiende": "extends",
           "se extienden": "extend_plural", "me encuentro frente a": "facing", "veo": "observe",
           "no veo": "not_visible", "no hay": "absent", "haya": "subjunctive_exists"},
    "en": {"there is": "exists_singular", "there are": "exists_plural", "extends": "extends",
           "extend": "extend_plural", "i am facing": "facing", "i see": "observe",
           "i do not see": "not_visible", "i don't see": "not_visible",
           "there may be": "possible_exists", "there may not be": "possible_absent",
           "there is not": "absent_singular", "there are not": "absent_plural"},
}
WITH = {"es": r",? con ", "en": r",? (?:with|featuring) "}
AND = {"es": r",? y |, ", "en": r",? and |, "}
FACADE = {"es": r" de (?=fachadas?\b)", "en": r" with (?=(?:a |an )?(?:[\w-]+ ){0,5}fa[cç]ades?\b)"}
ARCHITECTURE = {"building", "house", "tower", "hotel", "church", "shop", "museum", "station"}
PUNCT = re.compile(r'«([^»]+)»|“([^”]+)”|"([^"]+)"')


@lru_cache(maxsize=2)
def _vocabulary(lang):
    forms = clauses.vocabulary(lang)[0].copy()
    # Aquí se analiza un único nombre completo. «Bajo» puede ser adjetivo
    # en esta posición, aunque en una relación espacial sea preposición.
    for prop, value, es, en in clauses.PROPERTIES:
        for variant in (es if lang == "es" else en).split("|"):
            forms[clauses._words(variant)] = clauses.Symbol("attribute", (prop, value))
    for head, es, en in NOUNS:
        for i, phrase in enumerate(es if lang == "es" else en):
            if phrase:
                forms[clauses._words(phrase)] = clauses.Symbol("noun", (head, bool(i)))
    attrs = {
        "es": {"de esquina": ("site", "corner"), "otro|otra|otros|otras": ("identity", "other")},
        "en": {"corner": ("site", "corner"), "other": ("identity", "other"),
               "light": ("tone", "light"), "multiple": ("count", "several")},
    }
    for variants, value in attrs[lang].items():
        for variant in variants.split("|"):
            forms[clauses._words(variant)] = clauses.Symbol("attribute", value)
    return forms, max(map(len, forms))


def _head(text, lang, *, vocabulary=None):
    words = clauses._words(text)
    forms, longest = vocabulary or _vocabulary(lang)
    pos, tokens = 0, []
    while pos < len(words):
        for size in range(min(longest, len(words)-pos), 0, -1):
            token = forms.get(words[pos:pos+size])
            if token:
                tokens.append(token)
                pos += size
                break
        else:
            return None
    parts = clauses._nominals(tokens, lang)
    if not parts or len(parts) != 1 or parts[0].kind != "entity":
        return None
    head, plural, article, attrs = parts[0].value
    if article and article.isdecimal() and plural != (int(article) != 1):
        return None
    if (article == "indef" and plural or not plural and any(a == "count" for a, _ in attrs)
            or ("site", "corner") in attrs and head not in ARCHITECTURE):
        return None
    return parts[0]


def owned_arguments(text, lang, physical_parts, physical_owners):
    """Resuelve los dos núcleos del genitivo con el mismo léxico que las descripciones."""
    body = text.strip()
    if lang == "es":
        body = re.sub(r"\bdel\b", "de el", body, flags=re.I)
    sep = " de " if lang == "es" else " of "
    pieces = re.split(sep, body, maxsplit=1, flags=re.I)
    if len(pieces) == 2:
        part, owner = pieces
    elif lang == "en" and (possessive := re.fullmatch(r"(.+?)['’]s (.+)", body, flags=re.I)):
        owner, part = possessive[1], "the " + possessive[2]
    else:
        return None
    container = _head(owner, lang)
    if not container or container.value[0] not in physical_owners:
        return None
    feature = _head(part, lang)
    # «Entrada» designa también un billete. Aquí la desambigua su poseedor físico.
    if feature is None:
        entrance = re.fullmatch(r"(?:la entrada|las entradas)" if lang == "es" else r"the entrances?", part, re.I)
        if entrance:
            feature = clauses.Symbol("entity", ("entrance", part.casefold().endswith("s"), "def", ()))
    if not feature or feature.value[0] not in physical_parts:
        return None
    return feature, clauses._op("of"), container


def _edge(role, *children):
    return [clauses._op(role), *children, clauses._op("end_" + role)]


def _feature(text, lang):
    """Una relación local solo puede tomar el sintagma que le precede como sujeto."""
    relations = {
        "es": (("protected_by", r" protegid[oa]s? por "), ("on_floor", r" en "),
               ("has_railing", r" (?:de|con) (?=barandilla)")),
        "en": (("protected_by", r" protected by "), ("on_floor", r" on "),
               ("has_railing", r" with (?=(?:[\w-]+ ){0,4}(?:railings?|balustrades?)\b)")),
    }
    for role, sep in relations[lang]:
        pieces = re.split(sep, text, maxsplit=1, flags=re.I)
        if len(pieces) == 2:
            subject, obj = (_head(s.strip(), lang) for s in pieces)
            if not subject or not obj:
                return None
            if role == "on_floor" and obj.value[0] not in {"ground_floor", "floor"}:
                return None
            if role == "has_railing" and obj.value[0] != "railing":
                return None
            return [subject, *_edge(role, obj)]
    subject = _head(text, lang)
    return [subject] if subject else None


def _features(text, lang):
    members = re.split(AND[lang], text, flags=re.I)
    features = []
    for member in members:
        feature = _feature(member.strip(), lang)
        if not feature:
            return None
        features.extend(_edge("item", *feature))
    return features


def _description(text, lang):
    # Un conjunto selecciona el grupo entero y mantiene su determinación.
    collection = re.fullmatch(r"(.+?) " + ("de" if lang == "es" else "of") + r" (.+)", text, re.I)
    if collection:
        noun = _head(collection[1], lang)
        if noun and noun.value[0] == "row":
            contents = _description(collection[2], lang)
            if contents and contents[0].value[1]:
                return [noun, *_edge("members", *contents)]
            return None
    # El límite «de fachada» inicia la descripción de piezas de un edificio.
    # En ambos idiomas conservamos el orden y las relaciones de cada pieza.
    pieces = re.split(FACADE[lang], text, maxsplit=1, flags=re.I)
    if len(pieces) == 2:
        owner = _head(pieces[0], lang)
        if not owner or owner.value[0] not in ARCHITECTURE:
            return None
        # «Balconies with black railings» es un miembro de la lista.
        # El segundo «with» no introduce una pieza independiente del edificio.
        divider = WITH["es"] if lang == "es" else r",? featuring |, with "
        tail = re.split(divider, pieces[1], maxsplit=1, flags=re.I)
        features = _features(tail[0], lang)
        more = _features(tail[1], lang) if len(tail) == 2 else []
        if not features or more is None:
            return None
        facade = features[1]
        if facade.value[0] != "facade":
            return None
        # «De fachada gris» introduce una pieza singular sin artículo en español.
        if lang == "es" and facade.value[1:3] == (False, None):
            features[1] = clauses.Symbol("entity", ("facade", False, "indef", facade.value[3]))
        return [owner, *_edge("features", *features, *more)]
    parts = re.split(WITH[lang], text, maxsplit=1, flags=re.I)
    if len(parts) == 2:
        owner = _head(parts[0], lang)
        features = _features(parts[1], lang)
        if owner and features:
            return [owner, *_edge("features", *features)]
        return None
    return _feature(text, lang)


def _prefixed(text, choices):
    for prefix in sorted(choices, key=len, reverse=True):
        value = choices[prefix]
        match = re.match(re.escape(prefix) + r",?\s+", text, re.I)
        if match:
            return value, text[match.end():]
    return None, text


def _predicate(text, lang):
    qualifiers = dict.fromkeys(("quizá", "quizás", "tal vez") if lang == "es" else ("perhaps", "maybe"), "possible")
    possible, body = _prefixed(text, qualifiers)
    side, body = _prefixed(body, SIDES[lang])
    if side and not possible:
        possible, body = _prefixed(body, qualifiers)
    pred, body = _prefixed(body, ROOT_PREDICATES[lang])
    if not pred or not body:
        return None
    group = _description(body, lang)
    if not group:
        return None
    plural = group[0].value[1]
    if ((pred in {"exists_singular", "absent_singular", "extends"} and plural)
            or (pred in {"exists_plural", "absent_plural", "extend_plural", "located"} and not plural)):
        return None
    if pred.startswith("possible_"):
        if possible:
            return None
        possible, pred = "possible", pred.removeprefix("possible_")
    if pred == "subjunctive_exists":
        if not possible:
            return None
        pred = "exists"
    if pred == "located":
        if not side:
            return None
        pred = "exists"
    pred = {"exists_singular": "exists", "exists_plural": "exists", "absent_singular": "absent",
            "absent_plural": "absent", "extend_plural": "extends"}.get(pred, pred)
    return [*([clauses._op("possible")] if possible else []), clauses._op(pred), *group,
            *([clauses._op(side)] if side else [])]


def structure(text, lang):
    """El análisis consume el literal completo, incluida la inscripción si existe."""
    body = text.strip().removesuffix(".").removesuffix(";")
    if len(body) > 1600 or (lang == "es" and clauses.lexicon._open_senses(body.casefold())):
        return None
    inclusion = r", (?:entre (?:ellos|ellas)|incluyendo) " if lang == "es" else r", (?:including|among them) "
    main, *extra = re.split(inclusion, body, maxsplit=1, flags=re.I)
    group = _predicate(main, lang)
    if not group or not extra:
        return tuple(group) if group and not extra else None
    # El miembro introducido conserva su propio identificador y el texto literal del cartel.
    sep = r" identificad[oa]s? por " if lang == "es" else r" identified by "
    member, *identifier = re.split(sep, extra[0], maxsplit=1, flags=re.I)
    obj = _head(member, lang)
    if not obj:
        return None
    member_parts = [obj]
    if identifier:
        sep = r" que (?:pone|dice) " if lang == "es" else r" (?:that reads|reading) "
        label = re.split(sep, identifier[0], maxsplit=1, flags=re.I)
        if len(label) != 2:
            return None
        sign, quote = _head(label[0], lang), PUNCT.fullmatch(label[1])
        if not sign or sign.value[0] != "sign" or not quote:
            return None
        literal = next(v for v in quote.groups() if v is not None)
        member_parts += _edge("identified_by", sign, *_edge("reads", clauses.Symbol("inscription", (literal,))))
    return tuple([*group, *_edge("including", *member_parts)])


def generation_notes(source):
    """Expone al generador las dependencias verificadas y el fragmento que las originó."""
    from . import qwen_spatial_predicates as spatial

    notes = []
    has_structure = False
    for index, (_, _, literal) in enumerate(clauses.fragments(source), 1):
        from . import qwen_event_clauses
        group = structure(literal, "es")
        tree = group if group and clauses._op("features") in group else qwen_event_clauses.structure(literal, "es")
        if tree:
            has_structure = True
            # El cotejo del paquete compara la estructura en memoria con el
            # JSON leído del disco. Los atributos anidados también son arrays.
            serialized = []
            for symbol in tree:
                if symbol.kind == "entity":
                    head, plural, article, attrs = symbol.value
                    serialized.append(["entity", head, plural, article, [list(a) for a in attrs]])
                else:
                    serialized.append([symbol.kind, *symbol.value])
            notes.append({"fragmento": index, "literal": literal, "estructura": serialized})
        elif spatial._movement(literal, "es"):
            has_structure = True
            body, _, extra = literal.strip().removesuffix(".").removesuffix(";").partition(",")
            match = spatial._ES_SOURCE_FIRST.fullmatch(body) or spatial._ES_SUBJECT_FIRST.fullmatch(body)
            notes.append({"fragmento": index, "literal": literal, "sujeto_que_emerge": match["subject"],
                          "origen": match["contracted"] or match["plain"], "observacion_adicional": extra.strip()})
        elif frame_sentence_pattern(literal):
            from . import qwen_observation_frames as frames
            has_structure = True
            notes.append({"fragmento": index, "literal": literal, "marco": frames.source_frame(literal)})
        else:
            # La guía cubre también las posiciones libres. Dejar solo los
            # fragmentos reconocidos en el prompt inducía duplicaciones.
            notes.append({"fragmento": index, "literal": literal})
    return notes if has_structure else []


def _alternatives(phrases):
    variants = sorted(set(phrases))
    if not variants:
        raise ValueError("Nombre sin realización inglesa")
    return variants[0] if len(variants) == 1 else "(?:" + "|".join(variants) + ")"


@lru_cache(maxsize=1)
def _english_forms():
    by_symbol = {}
    for words, symbol in _vocabulary("en")[0].items():
        by_symbol.setdefault(symbol, []).append(" ".join(words))
    return by_symbol


def _entity_pattern(entity, *, initial=False, vocabulary=None):
    head, plural, article, attributes = entity.value
    english = vocabulary or _english_forms()
    order = ("identity", "count", "quantity", "size", "width", "height", "shape", "tone", "color", "material", "site")
    attrs = sorted(attributes, key=lambda a: order.index(a[0]) if a[0] in order else len(order))
    symbols = [clauses.Symbol("attribute", attr) for attr in attrs] + [clauses.Symbol("noun", (head, plural))]
    options = [english.get(symbol) for symbol in symbols]
    if not all(options):
        return None
    if article == "indef":
        options[0] = [("an " if term[0] in "aeiou" else "a ") + term for term in options[0]]
    elif article is not None:
        alternatives = ["any"] if article == "any" else english.get(clauses.Symbol("article", (article,)))
        if not alternatives:
            return None
        options.insert(0, alternatives)
    if initial:
        options[0] = [term[:1].upper() + term[1:] for term in options[0]]
    return " ".join(_alternatives(map(re.escape, phrases)) for phrases in options)


def english_pattern(literal):
    """Decodificación del grupo español en orden, con opciones léxicas por núcleo.

    Cada marcador de apertura introduce un complemento inglés. Los cierres de
    cada miembro fijan los límites de la enumeración. La admisión vuelve a
    analizar la salida generada, independientemente de este realizador.
    """
    parsed = structure(literal, "es")
    if not parsed or clauses._op("features") not in parsed:
        return None
    side = next((s.value[0] for s in parsed if s in (clauses._op("observer_left"), clauses._op("observer_right"))), None)
    if side:
        parsed = tuple(s for s in parsed if s != clauses._op(side))
    possible = parsed[0] == clauses._op("possible")
    if possible:
        parsed = parsed[1:]
    op = parsed[0].value[0]
    plural = parsed[1].value[1]
    be = "are" if plural else "is"
    predicate = {"exists": "there " + be + " ", "absent": "there " + be + " not ",
                 "observe": "I see ", "not_visible": "I do not see ", "facing": "I am facing ",
                 "extends": "extend " if plural else "extends "}
    if possible:
        predicate.update(exists="there may be ", absent="there may not be ",
                         observe="perhaps I see ", not_visible="perhaps I do not see ", facing="perhaps I am facing ")
        # Con un verbo léxico en inversión no hay proyección modal calificada.
        predicate.pop("extends")
    if op not in predicate or (op == "extends" and not side):
        return None
    start = predicate[op]
    if side:
        start = "(?:To|On) my " + side.removeprefix("observer_") + ",? " + start
    else:
        start = start[0].upper() + start[1:]
    argument = _group_pattern(parsed[1:])
    return start + argument + r"\." if argument else None


def _group_pattern(parsed, *, initial=False):
    """Realiza las aristas del grupo sin introducir un nuevo predicado."""
    pieces = []
    edges = {"members": " of ", "features": " with ", "protected_by": " protected by ",
             "on_floor": " on ", "has_railing": " with ", "including": ", including ",
             "identified_by": " identified by ", "reads": " that reads "}
    for i, symbol in enumerate(parsed):
        if symbol.kind == "entity":
            noun = _entity_pattern(symbol, initial=initial and i == 0)
            if noun is None:
                return None
            pieces.append(noun)
        elif symbol.kind == "inscription":
            value = json.dumps("«" + symbol.value[0] + "»", ensure_ascii=False)[1:-1]
            pieces.append(re.escape(value))
        else:
            name = symbol.value[0]
            if name in edges:
                pieces.append(edges[name])
            elif name == "item" and parsed[i-1] == clauses._op("end_item"):
                final = clauses._op("item") not in parsed[i+1:]
                pieces.append("(?:,? and )" if final else ", ")
            elif name != "item" and not name.startswith("end_"):
                return None
    return "".join(pieces)


def framed_group(text, lang):
    """Conserva todo grupo con complementos y comparte el contrato simple de «con»."""
    if len(text) > 1600:
        return None
    group = _description(text, lang)
    if not group or clauses._op("features") not in group:
        return None
    if (len(group) == 6 and group[1:3] == [clauses._op("features"), clauses._op("item")]
            and group[3].kind == "entity" and group[4:] == [clauses._op("end_item"), clauses._op("end_features")]):
        return group[0], clauses._op("with"), group[3]
    return tuple(group)


def frame_argument_pattern(source, *, initial=False):
    """Restringe el nombre o la referencia cuando sus rasgos tienen formas inglesas verificables."""
    from . import qwen_observation_frames as frames

    terms = frames.argument(source, "es")
    if not terms:
        return None
    if clauses._op("features") in terms:
        return _group_pattern(terms, initial=initial)
    pattern = []
    for index, term in enumerate(terms):
        if term.kind == "entity":
            surface = _entity_pattern(term, initial=initial and index == 0)
            if surface is None:
                return None
            pattern.append(surface)
        elif term in (clauses._op("with"), clauses._op("of")):
            pattern.append(term.value[0])
        else:
            return None
    return " ".join(pattern)


def frame_sentence_pattern(literal):
    """Reutiliza la proyección verificada de un marco dentro de una descripción mixta."""
    from . import qwen_observation_frames as frames

    frame = frames.source_frame(literal)
    if frame is None:
        return None
    terms = frames.argument(frame["argument_es"], "es")
    reference = "refslot" if "reference_es" in frame else None
    sentence = frames.render(frame, "argslot", terms[0].value[1], reference)
    pieces = re.split(r"(argslot|refslot)", sentence, flags=re.I)
    output = []
    for piece in pieces:
        if piece.lower() in {"argslot", "refslot"}:
            field = "argument_es" if piece.lower() == "argslot" else "reference_es"
            pattern = frame_argument_pattern(frame[field], initial=piece[0].isupper())
            if pattern is None:
                return None
            output.append(pattern)
        else:
            output.append(re.escape(piece))
    return "".join(output)
