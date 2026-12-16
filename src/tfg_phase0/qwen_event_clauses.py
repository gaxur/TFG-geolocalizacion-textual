"""Observaciones con argumentos espaciales y alcance explícito de la incertidumbre."""
from dataclasses import dataclass, replace
import re

from . import qwen_grounded_clauses as clauses
from . import qwen_nominal_groups as groups

# Cada relación se interpreta desde el sujeto. «Left of the door» y
# «to my left» tienen referencias distintas aunque compartan la dirección.
RELATIONS = (
    ("left_of", "a la izquierda de", "to the left of"),
    ("right_of", "a la derecha de", "to the right of"),
    ("other_side_of", "al otro lado de", "on the other side of"),
    ("next_to", "junto a", "next to"), ("next_to", "al lado de", "beside"),
    ("behind", "detrás de", "behind"), ("in_front_of", "delante de", "in front of"),
    ("under", "debajo de", "under"), ("above", "encima de", "above"),
    ("near", "cerca de", "near"), ("near", "cerca de", "close to"),
)
OBSERVERS = {
    "es": {"veo": "observe", "no veo": "not_visible", "puedo ver": "can_observe",
           "hay": "exists", "se ve": "visible_sg", "se ven": "visible_pl",
           "se aprecia": "visible_sg", "se aprecian": "visible_pl"},
    "en": {"I see": "observe", "I do not see": "not_visible", "I can see": "can_observe",
           "there is": "exists_sg", "there are": "exists_pl", "there may be": "possible_exists"},
}
PROPERTIES = {
    "es": {"de qué color es": "color", "de qué material es": "material"},
    "en": {"what color": "color", "what colour": "color", "what material": "material"},
}
OPEN = {"es": {"abierto":"open", "abierta":"open", "abiertos":"open", "abiertas":"open",
               "cerrado":"closed", "cerrada":"closed", "cerrados":"closed", "cerradas":"closed"},
        "en": {"open":"open", "closed":"closed"}}


@dataclass(frozen=True)
class Event:
    predicate: str
    subject: clauses.Symbol
    relation: str | None = None
    reference: clauses.Symbol | None = None
    third: clauses.Symbol | None = None
    possible: bool = False
    feature: str | None = None
    attitude: str | None = None
    viewpoint: str | None = None

    def symbols(self):
        if self.predicate == "observer_position":
            items = [clauses._op(self.predicate), clauses._op(self.relation), self.subject]
        else:
            predicate = "impersonal_visible" if self.predicate == "visible" else self.predicate
            items = [clauses._op(predicate), self.subject]
            if self.relation:
                items.extend([clauses._op(self.relation), self.reference])
        if self.third:
            items.extend([clauses._op("from"), self.third])
        if self.feature:
            items.append(clauses.Symbol("attribute", ("examined", self.feature)))
        if self.viewpoint:
            items.extend([clauses._op("viewpoint"), clauses._op(self.viewpoint)])
        if self.possible:
            items.insert(0, clauses._op("possible"))
        if self.attitude:
            items.insert(0, clauses._op(self.attitude))
        return items


def _nominal(text, lang):
    return groups._head(text.strip(), lang)


def _prefixed(text, words):
    for word in sorted(words, key=len, reverse=True):
        if text.casefold().startswith(word.casefold() + " "):
            return words[word], text[len(word)+1:]
    return None, text


def _observed(text, lang):
    kind, body = _prefixed(text, OBSERVERS[lang])
    if not kind and lang == "en":
        visible = re.fullmatch(r"(.+) (is|are) visible", text, re.I)
        if visible:
            body, verb = visible.groups()
            kind = "visible_pl" if verb.lower() == "are" else "visible_sg"
    if not kind:
        return None
    obj = _nominal(body, lang)
    if kind == "not_visible":
        # Bajo negación, «ninguna puerta» y «any doors» cuantifican sobre
        # el mismo conjunto vacío. Un numeral explícito sigue siendo distinto.
        prefixes = {"es": ("ningún", "ninguna", "ninguno"), "en": ("any",)}
        any_word, rest = _prefixed(body, dict.fromkeys(prefixes[lang], True))
        if any_word:
            item = _nominal(rest, lang)
            if not item or item.value[2] is not None or (lang == "es" and item.value[1]):
                return None
            head, _, _, attrs = item.value
            obj = clauses.Symbol("entity", (head, False, "any", attrs))
    if not obj:
        return None
    if kind.endswith(("_sg", "_pl")):
        if obj.value[1] != kind.endswith("_pl"):
            return None
        kind = kind[:-3]
    return kind, obj


# Una localización predicada de un objeto tiene su propio sujeto. El artículo
# y el número son parte del argumento, igual que en los verbos de percepción.
LOCATION_VERBS = {
    "es": {"está": False, "están": True, "queda": False, "quedan": True,
           "se encuentra": False, "se encuentran": True, "se sitúa": False, "se sitúan": True},
    "en": {"is": False, "are": True, "is located": False, "are located": True,
           "is situated": False, "are situated": True},
}


def _located(text, lang):
    for verb, plural in LOCATION_VERBS[lang].items():
        suffix = " " + verb
        if text.casefold().endswith(suffix):
            noun = _nominal(text[:-len(suffix)], lang)
            if noun and noun.value[1] == plural:
                return "located", noun
    return None


STANDING_VERBS = {
    "es": {"se alza": False, "se alzan": True, "se levanta": False, "se levantan": True},
    "en": {"stands": False, "stand": True, "rises": False, "rise": True},
}


def _standing(text, lang, *, fronted):
    # La lectura espacial de «se levanta» exige un edificio explícito. Una
    # persona, un vehículo o un fenómeno atmosférico pueden estar en movimiento.
    for verb, plural in STANDING_VERBS[lang].items():
        if fronted and text.casefold().startswith(verb + " "):
            literal = text[len(verb)+1:]
        elif not fronted and text.casefold().endswith(" " + verb):
            literal = text[:-(len(verb)+1)]
        else:
            continue
        noun = _nominal(literal, lang)
        if noun and noun.value[0] in groups.ARCHITECTURE and noun.value[1] == plural:
            return "standing", noun
    return None


def _with_reference(observation, relation, reference, possible):
    predicate, noun = observation
    if predicate == "possible_exists":
        if possible:
            return None
        predicate, possible = "exists", True
    return Event(predicate, noun, relation, reference, possible=possible)


def _relative(text, lang, possible):
    # Aceptar una sola referencia local. Un adjunto pospuesto a un sintagma
    # ya compuesto puede tener dos antecedentes y queda fuera de esta prueba.
    relations = (*RELATIONS, ("behind", "tras", "behind")) if lang == "es" else RELATIONS
    for key, es, en in relations:
        phrase = es if lang == "es" else en
        match = re.fullmatch(r"(.+?) " + re.escape(phrase) + r" (.+)", text, re.I)
        if match:
            ref = _nominal(match[2], lang)
            observer = {"es": {"estoy", "me encuentro"}, "en": {"i am", "i am located"}}
            if ref and match[1].casefold() in observer[lang]:
                return Event("observer_position", ref, key, possible=possible)
            obs = _standing(match[1], lang, fronted=False)
            if phrase != "tras" and obs is None:
                obs = _observed(match[1], lang) or _located(match[1], lang)
            if obs and ref:
                return _with_reference(obs, key, ref, possible)
        if text.casefold().startswith(phrase + " "):
            rest = text[len(phrase)+1:]
            for boundary in re.finditer(r",?\s+", rest):
                ref = _nominal(rest[:boundary.start()], lang)
                if not ref:
                    continue
                clause = rest[boundary.end():]
                obs = _standing(clause, lang, fronted=True)
                if phrase != "tras" and obs is None:
                    obs = _observed(clause, lang)
                if obs:
                    return _with_reference(obs, key, ref, possible)
    return None


def _unknown(text, lang):
    prefix = {"es": {"no distingo": "discern", "no puedo determinar": "determine"},
              "en": {"I cannot tell": "discern", "I cannot make out":"discern", "I cannot determine": "determine"}}
    verb, rest = _prefixed(text, prefix[lang])
    if not verb:
        return None
    prop, body = _prefixed(rest, PROPERTIES[lang])
    if prop:
        if lang == "en":
            if not body.lower().endswith(" is"):
                return None
            body = body[:-3]
        obj = _nominal(body, lang)
        return Event("unresolved_" + verb, obj, feature=prop) if obj else None
    conjunction = "si" if lang == "es" else "whether"
    _, body = _prefixed(rest, {conjunction: True})
    if body == rest:
        return None
    copula = r" (está|están) " if lang == "es" else r" (is|are) "
    parts = re.split(copula, body, flags=re.I)
    if len(parts) != 3:
        return None
    noun, be, state = parts
    obj = _nominal(noun, lang)
    value = OPEN[lang].get(state.casefold())
    if not value or not obj or obj.value[1] != (be.lower() in {"están","are"}):
        return None
    return Event("unresolved_" + verb, obj, feature="whether_" + value)


ATTITUDES = {
    "es": {"creo que": "observer_believes", "no sé si": "observer_does_not_know_whether"},
    "en": {"I think that": "observer_believes", "I think": "observer_believes",
           "I do not know whether": "observer_does_not_know_whether",
           "I don't know whether": "observer_does_not_know_whether"},
}
VIEWPOINT = {"es": "desde aquí", "en": "from here"}


def _event(text, lang):
    attitude, body = _prefixed(text, ATTITUDES[lang])
    anchor = None
    where = VIEWPOINT[lang]
    if body.casefold().endswith(" " + where):
        body, anchor = body[:-(len(where)+1)], "observer_here"
    else:
        front = re.fullmatch(re.escape(where) + r",? (.+)", body, flags=re.I)
        if front:
            body, anchor = front[1], "observer_here"
    event = _core_event(body, lang)
    if not event and (attitude or anchor):
        observed = _observed(body, lang)
        if observed:
            predicate, obj = observed
            if predicate == "possible_exists":
                event = Event("exists", obj, possible=True)
            else:
                event = Event(predicate, obj)
    if anchor and (not event or event.predicate not in {"observe","not_visible","can_observe","visible"}):
        return None
    return replace(event, attitude=attitude, viewpoint=anchor) if event else None


def _core_event(text, lang):
    if lang == "es":
        text = re.sub(r"\bdel\b", "de el", text, flags=re.I)
        text = re.sub(r"(?<=junto )al\b", "a el", text, flags=re.I)
    possibles = ("quizá", "quizás", "tal vez") if lang == "es" else ("perhaps", "maybe")
    possible, body = _prefixed(text, dict.fromkeys(possibles, True))
    relative = _relative(body, lang, bool(possible))
    if relative:
        return relative
    if possible:
        return None
    mobile = {"es":{"camino por":"walk_along","ando por":"walk_along"},
              "en":{"I walk along":"walk_along","I am walking along":"walk_along","I am walking on":"walk_along"}}
    kind, body = _prefixed(text,mobile[lang])
    if kind:
        obj = _nominal(body,lang)
        return Event(kind,obj) if obj else None
    connector = r" (separa|separan) (.+?) de (.+)" if lang == "es" else r" (separates|separate) (.+?) from (.+)"
    split = re.fullmatch(r"(.+?)" + connector, text, re.I)
    if split:
        a,verb,b,c=split.groups()
        subject,first,last=(_nominal(term,lang) for term in (a,b,c))
        if subject and first and last and subject.value[1] == (verb.casefold() in {"separan","separate"}):
            return Event("separates",subject,"between",first,last)
    return _unknown(text,lang)


def events(text, lang):
    body = text.strip().removesuffix(".").removesuffix(";")
    if len(body) > 1600 or (lang == "es" and clauses.lexicon._open_senses(body.casefold())):
        return None
    separator = r",? pero " if lang == "es" else r",? but "
    parts = re.split(separator, body, flags=re.I)
    if len(parts)>2 or (len(parts)>1 and _prefixed(parts[0], ATTITUDES[lang])[0]):
        return None
    values = tuple(_event(part,lang) for part in parts)
    return values if all(values) else None


def structure(text, lang):
    from . import qwen_path_events as paths

    path = paths.parse(text, lang)
    if path:
        return path.symbols()
    from . import qwen_property_clauses as properties
    proposition = properties.parse(text, lang)
    if proposition:
        return proposition.symbols()
    rows = events(text,lang)
    if not rows:
        return None
    result = rows[0].symbols()
    if len(rows)>1:
        result.extend([clauses._op("but"), *rows[1].symbols()])
    return tuple(result)


def _expression(event, initial):
    prefixes = {"observer_believes": "I think (?:that )?", "observer_does_not_know_whether": "I do not know whether "}
    expression = _core_expression(event, initial and not event.attitude)
    if expression is None:
        return None
    if event.viewpoint:
        expression += " from here"
    return prefixes.get(event.attitude, "") + expression


def _core_expression(event, initial):
    def noun(item, leading=False):
        return groups._entity_pattern(item, initial=leading and initial)
    def start(word):
        return word[0].upper()+word[1:] if initial else word
    subject = noun(event.subject)
    if subject is None:
        return None
    p = event.predicate
    if p == "not_visible" and event.subject.value[2] == "any":
        head, _, article, attributes = event.subject.value
        plural = clauses.Symbol("entity", (head, True, article, attributes))
        plural_form = noun(plural)
        if plural_form:
            subject = groups._alternatives([subject, plural_form])
    if p == "walk_along":
        return "I (?:walk|am walking) along " + subject
    if p == "separates":
        a,b = noun(event.reference),noun(event.third)
        if a and b:
            return noun(event.subject,True) + (" separate " if event.subject.value[1] else " separates ") + a + " from " + b
        return None
    if p.startswith("unresolved_"):
        verb = "I cannot " + ("(?:tell|make out) " if p=="unresolved_discern" else "determine ")
        if event.feature.startswith("whether_"):
            copula = " are " if event.subject.value[1] else " is "
            return verb+"whether "+subject+copula+event.feature.removeprefix("whether_")
        return verb+"what "+event.feature+" "+subject+" is"
    position = next((en for k,_,en in RELATIONS if k==event.relation), None)
    if p == "observer_position":
        return (start("perhaps") + " " if event.possible else "") + "I am " + position + " " + subject
    suffix = ""
    if event.relation:
        ref = noun(event.reference)
        if not position or not ref:
            return None
        suffix = " " + position + " " + ref
    maybe = event.possible
    if p == "standing":
        head = (start("perhaps") + " " + subject) if maybe else noun(event.subject, True)
        verbs = "(?:stand|rise)" if event.subject.value[1] else "(?:stands|rises)"
        return head + " " + verbs + suffix
    if p == "located":
        clause = (start("perhaps") + " " + subject) if maybe else noun(event.subject, True)
        clause += " are " if event.subject.value[1] else " is "
        return clause + "(?:(?:located|situated) )?" + suffix.lstrip()
    if p == "exists":
        clause = start("there") + (" may be " if maybe else " are " if event.subject.value[1] else " is ") + subject
    elif p=="visible":
        clause = (start("perhaps")+" "+subject if maybe else noun(event.subject,True)) + (" are" if event.subject.value[1] else " is")+" visible"
    else:
        clause = (start("perhaps")+" " if maybe else "") + {"observe":"I see ","not_visible":"I do not see ","can_observe":"I can see "}[p] + subject
    return clause + suffix


def english_pattern(text):
    from . import qwen_path_events as paths

    path = paths.parse(text, "es")
    if path:
        return paths.english_pattern(path)
    from . import qwen_property_clauses as properties
    proposition = properties.parse(text, "es")
    if proposition:
        return properties.english_pattern(proposition)
    rows=events(text,"es")
    if not rows:
        return None
    expressions=[_expression(row,i==0) for i,row in enumerate(rows)]
    return ", but ".join(expressions)+r"\." if all(expressions) else None



def movement_pattern(literal):
    from . import qwen_spatial_predicates as spatial

    symbols = spatial._movement(literal, "es")
    if not symbols:
        return None
    # El origen puede incluir su propio complemento «con». Solo la coma
    # separa el hito de orientación del predicado de movimiento completo.
    main = spatial._movement(literal.partition(",")[0], "es")
    if not main or symbols[:len(main)] != main:
        return None
    start = main.index(clauses._op("from"))
    end = len(main)

    def nominal(parts, *, initial=False):
        result = []
        for i, part in enumerate(parts):
            if part.kind == "entity":
                entity = groups._entity_pattern(part, initial=initial and i == 0)
                if not entity:
                    return None
                result.append(entity)
            elif part in (clauses._op("of"), clauses._op("with")):
                result.append(part.value[0])
            else:
                return None
        return " ".join(result)

    subject = nominal(symbols[1:start], initial=True)
    origin = nominal(symbols[start+1:end])
    if not subject or not origin:
        return None
    verb = "(?:emerge from|come out of)" if symbols[1].value[1] else "(?:emerges from|comes out of)"
    sentence = subject + " " + verb + " " + origin
    if end < len(symbols):
        extra = nominal(symbols[end+1:-1])
        where = {"behind":"behind", "in_front":"in front", "background":"in the background"}.get(symbols[-1].value[0])
        if not extra or not where:
            return None
        sentence += ", with " + extra + " " + where
    return sentence + r"\."

def units_grammar(request):
    """Genera una unidad por fragmento de origen y conserva el envoltorio propio del turno."""
    from . import qwen_fidelity_constrained as constrained

    roles = request.get("source_roles", ())
    if not roles:
        return None
    count = request["fragment_count"]
    if type(count) is not int or count < 1:
        raise ValueError("Número de fragmentos divergente")
    patterns = {row["fragmento"]: (groups.english_pattern(row["literal"]) or english_pattern(row["literal"])
                                    or movement_pattern(row["literal"]) or groups.frame_sentence_pattern(row["literal"]))
                for row in roles}
    if not any(patterns.values()):
        return None
    space, colon = constrained._SPACE, constrained._COLON
    base = request["turn_indices"] == [0]
    units = []
    for i in range(1, count+1):
        pattern = patterns.get(i)
        value = '"' + pattern + '"' if pattern else constrained._TEXT
        text = '"text"' + colon + value
        if base:
            units.append(constrained._object(text, rf'"replaces"{colon}\[{space}\]'))
        else:
            units.append(rf"\{{{space}{text}{space}\}}")
    content = constrained._SEPARATOR.join(units)
    if base:
        array = rf"\[{space}{content}{space}\]"
        row = constrained._object(rf'"turn"{colon}0', rf'"units"{colon}{array}')
        return rf"{space}\[{space}{row}{space}\]{space}"
    # El cotejo semántico decide si el turno realmente puede conservar el estado anterior.
    return rf"{space}\[{space}(?:{content})?{space}\]{space}"
