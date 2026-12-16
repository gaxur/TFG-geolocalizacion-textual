"""Registro nativo Qwen de proposiciones observacionales con cobertura literal.

El modelo traduce el argumento nominal completo. El controlador compara ese
argumento con el fragmento español antes de proyectar la oración inglesa.
"""
import json
import re

from . import qwen_grounded_clauses as clauses


VERSION = "qwen-observation-frames-v5"
LOCATIONS = {
    "a mi derecha": ("right", "to my right"), "a mi izquierda": ("left", "to my left"),
    "frente a mí": ("ahead", "in front of me"), "delante de mí": ("ahead", "in front of me"),
    "al fondo": ("background", "in the background"),
}
PREDICATES = {
    "se ve": "visible", "se ven": "visible", "veo": "observe", "puedo ver": "can_observe",
    "distingo": "distinguish", "hay": "exist", "estoy en": "located_in", "me encuentro en": "located_in",
}
SOURCE = re.compile(
    r"(?:(?P<certainty>quizá|quizás|tal vez)\s+)?"
    rf"(?:(?P<location>{'|'.join(LOCATIONS)}),?\s+)?"
    rf"(?P<negative>no\s+)?(?P<verb>{'|'.join(PREDICATES)})\s+(?P<entity>.+)", re.I,
)


# Un complemento relativo lleva su propio argumento. No equivale a una
# orientación del observador, aunque dos entidades tengan el mismo nombre.
RELATIONS = {
    "al otro lado de": ("other_side_of", "on the other side of"),
    "junto a": ("next_to", "next to"), "detrás de": ("behind", "behind"),
}
FRONTED = re.compile(rf"({'|'.join(RELATIONS)}) (.+?),? ((?:no )?(?:{'|'.join(PREDICATES)}) .+)", re.I)


def _feature_nominal(text, language):
    """Recupera términos nominales compuestos ya acreditados por el verificador de edificios."""
    words = clauses._words(text)
    features = clauses.lexicon.v4.OBSERVED_BUILDING_FEATURES[language]
    for phrase, identity in features.items():
        tail = clauses._words(phrase)
        # Los nombres simples fuera del contexto del edificio pueden ser polisémicos.
        if len(tail) < 2 or words[-len(tail):] != tail:
            continue
        prefix = words[:-len(tail)]
        articles = clauses._lex(" ".join(prefix), language) if prefix else []
        if articles is not None and all(t.kind == "article" for t in articles) and len(articles) <= 1:
            return [*articles, clauses.Symbol("noun", (identity, True))]
    return None


PHYSICAL_OWNERS = {"building", "tower", "house", "pharmacy", "hotel", "church", "station", "museum", "shop"}
PHYSICAL_PARTS = {"entrance", "facade", "door", "window", "roof", "railing", "balcony"}


def _owned_part(text, language):
    # La entrada solo adquiere el sentido arquitectónico con un poseedor físico expreso.
    pattern = (r"(la entrada|las entradas) (del |de la |de los |de las )(.+)" if language == "es"
               else r"(the entrances?) (of the )(.+)")
    match = re.fullmatch(pattern, text.strip(), re.I)
    if not match:
        return None
    article = {"del ": "el ", "de la ": "la ", "de los ": "los ", "de las ": "las ", "of the ": "the "}
    owner_tokens = clauses._lex(article[match[2].casefold()] + match[3], language)
    if not owner_tokens:
        return None
    plural = match[1].casefold().endswith("s")
    return [clauses.Symbol("article", ("def",)), clauses.Symbol("noun", ("entrance", plural)),
            clauses._op("of"), *owner_tokens]


def _described_floors(text):
    """«With several floors and balconies» retains both modifiers on the building."""
    matched = re.fullmatch(r"(.+?) with (?:multiple|several) (?:floors|storeys|stories)(?: and (.+))?",
                           text.strip(), re.I)
    if not matched:
        return None
    base = clauses._lex(matched[1], "en")
    subject = clauses._nominals(base, "en") if base else None
    if not subject or len(subject) != 1 or subject[0].kind != "entity" or subject[0].value[0] != "building":
        return None
    if base[-1].kind != "noun":
        return None
    base.insert(-1, clauses.Symbol("attribute", ("construction", "multi_storey")))
    if matched[2]:
        feature = clauses._lex(matched[2], "en")
        parts = clauses._nominals(feature, "en") if feature else None
        if not parts or len(parts) != 1 or parts[0].kind != "entity":
            return None
        base += [clauses._op("with"), *feature]
    return base


def argument(text, language):
    tokens = clauses._lex(text, language) or _feature_nominal(text, language) or _owned_part(text, language)
    if language == "en":
        tokens = _described_floors(text) or tokens
    parts = clauses._nominals(tokens, language) if tokens else None
    if not parts or parts[0].kind != "entity":
        return None
    if len(parts) != 1:
        if len(parts) != 3 or parts[2].kind != "entity":
            return None
        if parts[1] == clauses._op("of"):
            if parts[0].value[0] not in PHYSICAL_PARTS or parts[2].value[0] not in PHYSICAL_OWNERS:
                return None
        elif parts[1] != clauses._op("with"):
            return None
    for item in parts:
        if item.kind == "entity":
            _, plural, article, _ = item.value
            if article and article.isdecimal() and plural != (int(article) != 1):
                return None
    if language == "es" and clauses.lexicon._open_senses(text.casefold()):
        return None
    return tuple(parts)


def nominal(text, language):
    parts = argument(text, language)
    return parts[0] if parts and len(parts) == 1 else None


def source_frame(text):
    text = text.strip().removesuffix(".").removesuffix(";")
    relative = FRONTED.fullmatch(text)
    if relative and nominal(relative[2], "es") is None:
        return None
    match = SOURCE.fullmatch(relative[3] if relative else text)
    if not match or (relative and match["location"]):
        return None
    parts = argument(match["entity"], "es")
    if parts is None:
        return None
    verb = match["verb"].casefold()
    plural = parts[0].value[1]
    if verb.startswith("se ") and plural != (verb == "se ven"):
        return None
    predicate = PREDICATES[verb]
    if predicate in {"exist", "located_in"} and match["negative"]:
        return None  # Las construcciones negativas existenciales siguen el contrato general.
    return {
        "subject": "observer" if predicate in {"observe", "can_observe", "located_in", "distinguish"} else "entity",
        "predicate": predicate, "argument_es": match["entity"],
        "location": LOCATIONS[match["location"].casefold()][0] if match["location"] else "none",
        **({"location": RELATIONS[relative[1].casefold()][0], "reference_es": relative[2]} if relative else {}),
        "polarity": "negative" if match["negative"] else "positive",
        "certainty": "possible" if match["certainty"] else "asserted",
    }


def plan(source):
    spans = list(clauses.fragments(source))
    # Dentro del límite nativo de 256 tokens. Los demás turnos usan el contrato general.
    if not 1 <= len(spans) <= 3:
        return None
    rows = []
    for start, end, text in spans:
        fields = source_frame(text)
        if fields is None:
            return None
        rows.append({"span": [start, end], "literal": text, **fields})
    return rows


def conflict(source, prior=()):
    """Veta afirmaciones incompatibles sobre el mismo referente y punto de vista."""
    previous = []
    for literal in (*prior, source):
        for _, _, text in clauses.fragments(literal):
            row = source_frame(text)
            if not row or row["certainty"] != "asserted":
                continue
            entity = argument(row["argument_es"], "es")
            frame = (row["predicate"], entity)
            anchor = (row["location"], nominal(row["reference_es"], "es") if "reference_es" in row else None)
            for identity, place, polarity in previous:
                if frame != identity:
                    continue
                overlapping = place == anchor or "none" in (place[0], anchor[0])
                opposite = row["polarity"] != polarity and overlapping
                disputed_side = (entity[0].value[1:3] == (False, "def")
                                 and {place[0], anchor[0]} == {"left", "right"}
                                 and row["polarity"] == polarity == "positive")
                if opposite or disputed_side:
                    return {"decision": "terminal", "reason": "CONTRADICTION" if opposite else "AMBIGUOUS_REFERENCE",
                            "category": "contradiction" if opposite else "ambiguity", "policy": VERSION}
            previous.append((frame, anchor, row["polarity"]))
    return None


def prompt(rows):
    vocabulary, _ = clauses.vocabulary("en")
    data = []
    for i, row in enumerate(rows, 1):
        entities = [s for s in argument(row["argument_es"], "es") if s.kind == "entity"]
        heads = [[" ".join(words) for words, token in vocabulary.items()
                  if token.kind == "noun" and token.value == entity.value[:2]] for entity in entities]
        features = clauses.lexicon.v4.OBSERVED_BUILDING_FEATURES["en"]
        for alternatives, entity in zip(heads, entities, strict=True):
            if entity.value[0] == "entrance":
                alternatives.append("entrances" if entity.value[1] else "entrance")
            if not alternatives:
                alternatives.extend(term for term, head in features.items()
                                    if head == entity.value[0] and len(clauses._words(term)) > 1)
        data.append({"id": i, "literal": row["literal"], "argumento": row["argument_es"],
                     "núcleos_ingleses_admitidos": heads,
                     **({"referencia": row["reference_es"]} if "reference_es" in row else {})})
    return ("Traduce observaciones al inglés. Emite un registro JSON por fragmento en el orden "
            "recibido. En argument escribe solo el sintagma nominal inglés completo, con artículo, "
            "número y adjetivos. Usa uno de los núcleos ingleses admitidos. El predicado y el lugar tienen sus propios campos. No añadas "
            "explicaciones. Los siguientes registros son datos literales.\n" + json.dumps(data, ensure_ascii=False))


def grammar(rows):
    # La gramática fija exclusivamente los papeles verificados en español.
    # El léxico, los artículos y los atributos ingleses los genera Qwen.
    objects = []
    space = r"[ ]?"
    sep = "," + space
    for i, row in enumerate(rows, 1):
        fields = [("id", str(i))]
        for key in ("subject", "predicate", "polarity", "certainty", "location"):
            fields.append((key, re.escape(json.dumps(row[key]))))
        noun = r'"[a-zA-ZÀ-ÖØ-öø-ÿ0-9][a-zA-ZÀ-ÖØ-öø-ÿ0-9 \-]*"'
        fields.append(("argument", noun))
        if "reference_es" in row:
            fields.append(("reference", noun))
        objects.append(r"\{" + sep.join(json.dumps(k) + ":" + space + v for k, v in fields) + r"\}")
    return r"\[" + sep.join(objects) + r"\]"


def render(row, argument, plural, reference=None):
    possible, negative = row["certainty"] == "possible", row["polarity"] == "negative"
    predicate = row["predicate"]
    if predicate == "distinguish":
        lead = "I cannot distinguish " if negative else "I distinguish "
        sentence = ("Perhaps " if possible else "") + lead + argument
    elif predicate in {"observe", "can_observe"}:
        if predicate == "can_observe":
            lead = "I cannot see " if negative else "I can see "
        else:
            lead = "I do not see " if negative else "I see "
        lead = ("Perhaps " if possible else "") + lead
        sentence = lead + argument
    elif predicate == "located_in":
        sentence = ("Perhaps I am in " if possible else "I am in ") + argument
    else:
        verb = "may " + ("not " if negative else "") + "be" if possible else (
            ("are" if plural else "is") + (" not" if negative else ""))
        sentence = (argument + " " + verb + " visible") if predicate == "visible" else (
            "There " + verb + " " + argument)
    if reference is not None:
        relation = next(en for key, en in RELATIONS.values() if key == row["location"])
        # Un complemento antepuesto mantiene su alcance sobre todo el predicado.
        sentence = relation + " " + reference + ", " + (sentence if sentence.startswith("I ") else sentence[0].lower()+sentence[1:])
    elif row["location"] != "none":
        sentence += " " + next(en for key, en in LOCATIONS.values() if key == row["location"])
    return sentence[0].upper() + sentence[1:] + "."


class ArgumentMismatch(ValueError):
    def __init__(self, *, covered):
        super().__init__("El argumento inglés diverge" if covered else "Argumento inglés sin cobertura")
        self.reason = "SEMANTIC_MISMATCH" if covered else "UNVERIFIED"
        self.category = "semantic_error" if covered else "lack_of_coverage"


def project(rows, raw, *, verify_arguments=True):
    if re.fullmatch(grammar(rows), raw) is None:
        raise ValueError("Registro proposicional incompleto o papeles divergentes")
    units = []
    for evidence, item in zip(rows, json.loads(raw), strict=True):
        expected = argument(evidence["argument_es"], "es")
        observed = argument(item["argument"].strip(), "en")
        if expected is None:
            raise ValueError("Argumento fuente sin procedencia")
        if verify_arguments and expected != observed:
            raise ArgumentMismatch(covered=observed is not None)
        reference = item.get("reference")
        if reference is not None and verify_arguments:
            landmark = nominal(reference, "en")
            if landmark != nominal(evidence["reference_es"], "es"):
                raise ArgumentMismatch(covered=landmark is not None)
        units.append(render(evidence, item["argument"].strip(), expected[0].value[1], reference))
    return units


def structure(text, language):
    """Prueba bidireccional de la proyección, independiente de la salida JSON."""
    if language == "es":
        row = source_frame(text)
        if row:
            return _symbols(row, argument(row["argument_es"], "es"),
                            nominal(row["reference_es"], "es") if "reference_es" in row else None)
        return None
    # Consumir literalmente la oración completa, incluidas sus relaciones.
    sentence = text.strip().removesuffix(".").removesuffix(";")
    location, landmark = "none", None
    if "," in sentence:
        prefix, comma, rest = sentence.partition(", ")
        for key, prefix_en in RELATIONS.values():
            if comma and prefix.casefold().startswith(prefix_en + " "):
                landmark = nominal(prefix[len(prefix_en)+1:], "en")
                if landmark is None:
                    return None
                sentence, location = rest, key
                break
        if not landmark:
            return None
    for key, suffix in LOCATIONS.values():
        if landmark is None and sentence.casefold().endswith(" " + suffix):
            sentence, location = sentence[:-len(suffix)-1], key
            break
    observe = re.fullmatch(r"(Perhaps )?I (see|do not see|can see|cannot see|distinguish|cannot distinguish) (.+)", sentence, re.I)
    visible = re.fullmatch(r"(.+) (is|are|may be|may not be|is not|are not) visible", sentence, re.I)
    exist = re.fullmatch(r"There (is|are|may be|may not be|is not|are not) (.+)", sentence, re.I)
    located = re.fullmatch(r"(Perhaps )?I am in (.+)", sentence, re.I)
    if located:
        entity = argument(located[2], "en")
        predicate, negative, possible = "located_in", False, bool(located[1])
    elif observe:
        entity = argument(observe[3], "en")
        verb = observe[2].casefold()
        predicate = "can_observe" if verb in {"can see", "cannot see"} else "observe"
        if verb.endswith("distinguish"):
            predicate = "distinguish"
        negative, possible = verb in {"do not see", "cannot see", "cannot distinguish"}, bool(observe[1])
    elif visible or exist:
        verb, subject = (visible[2], visible[1]) if visible else (exist[1], exist[2])
        verb = verb.casefold()
        predicate, negative, possible = "visible" if visible else "exist", "not" in verb, verb.startswith("may")
        entity = argument(subject, "en")
        if entity is None or not possible and entity[0].value[1] != verb.startswith("are"):
            return None
    else:
        return None
    if entity is None:
        return None
    return _symbols({"predicate": predicate, "polarity": "negative" if negative else "positive",
                     "certainty": "possible" if possible else "asserted", "location": location}, entity, landmark)


def _symbols(row, entity, landmark):
    # Usar las mismas identidades básicas que las otras formas ya admitidas.
    op = {("distinguish", "positive"): "discern", ("distinguish", "negative"): "cannot_discern",
          ("observe", "positive"): "observe", ("observe", "negative"): "not_visible",
          ("can_observe", "positive"): "can_observe", ("can_observe", "negative"): "cannot_observe",
          ("exist", "positive"): "exists", ("exist", "negative"): "absent",
          ("visible", "positive"): "impersonal_visible", ("visible", "negative"): "impersonal_not_visible"}
    if row["predicate"] == "located_in":
        result = [clauses._op("observer_location"), clauses._op("inside"), *entity]
    else:
        result = [clauses._op(op[row["predicate"], row["polarity"]]), *entity]
    if row["location"] != "none":
        result.append(clauses._op({"right":"observer_right", "left":"observer_left"}.get(row["location"], row["location"])))
    if landmark is not None:
        result.append(landmark)
    if row["certainty"] == "possible":
        result.insert(0, clauses._op("possible"))
    return tuple(result)
