"""Evidencias exteriores ancladas en las palabras del testigo, por turno y mención."""
from dataclasses import dataclass, replace
import re

from .witness_spatial import SpatialObservation, _MARKERS, _NOUN_INDEX, _nominal, _spatial_parts, normalize

# Usar una mención como identificador evita unir dos objetos por compartir nombre.
WORDS = re.compile(r"[^\W\d_]+", re.UNICODE)
OTHER_HEADS = {
    key: kind for kind, forms in {
        "farmacia": ("farmacia", "farmacias"), "iglesia": ("iglesia", "iglesias"),
        "parque": ("parque", "parques"), "mercado": ("mercado", "mercados"),
        "hotel": ("hotel", "hoteles"), "torre": ("torre", "torres"),
        "cruce": ("cruce", "cruces"), "sendero": ("ramal", "ramales"),
        "soportal": ("soportal", "soportales"), "balcón": ("balcon", "balcones"),
        "mural": ("mural", "murales"), "fotografía": ("foto", "fotos", "fotografia", "fotografias"),
        "tronco": ("tronco", "troncos"), "copa": ("copa", "copas"), "adoquín": ("adoquin", "adoquines"),
        "escaparate": ("escaparate", "escaparates"),
        "marco": ("marco", "marcos"),
        "pintura": ("pintura", "pinturas", "cuadro", "cuadros"), "fila": ("hilera", "hileras", "fila", "filas"),
    }.items() for key in forms
}
# Canal cartográfico potencial, condicionado siempre a una geometría o etiqueta apropiada.
MAPPABLE = set("acera arco árbol banco bolardo calle calzada camino cruce edificio escalera estanque farmacia "
               "farola fuente hotel iglesia jardín mercado monumento mural muro parque paseo plaza puente "
               "puerta quiosco rampa reja sendero seto torre".split())
DEPICTION = r"(?:fotograf[ií]as?|fotos?|mural(?:es)?|pinturas?|cuadros?|dibujos?|ilustraci[oó]n(?:es)?|postal(?:es)?|im[aá]gen(?:es)?|mapas?)"
CONTENT_OF = re.compile(rf"\b{DEPICTION}\s+(?P<content>(?:(?:en (?:el|la) |donde |que )?"
                        r"(?:se (?:ve[n]?|representa[n]?)|aparece[n]?|muestra[n]?|representa[n]?|ilustra[n]?|"
                        r"retrata[n]?|reproduce[n]?|hay)|(?:con|de|del)\s+(?:(?:un[ao]?s?|el|la|los|las)\s+)?))", re.I)
IN_PICTURE = re.compile(rf"\b(?:en|dentro de|según|de) (?:el|la|ese|esa|un|una) {DEPICTION}\b|"
                        rf"\bdel {DEPICTION}\b|"
                        rf"\b(?:pintad[oa]s?|dibujad[oa]s?|fotografiad[oa]s?|representad[oa]s?) (?:en|sobre)\b", re.I)
ANAPHORIC_PICTURE = re.compile(r"^\s*(?:en (?:ella|él|la imagen)|(?:la escena|la imagen|el dibujo) "
                               r"(?:muestra|representa)|all[ií] (?:se representa|aparece))\b", re.I)
DEPICTIVE_SUBJECT = re.compile(r"\b(?:se (?:representa|dibuja|ilustra)|"
                              r"(?:hay|aparece[n]?|tiene[n]?|se ve[n]?) (?:pintad[oa]s?|dibujad[oa]s?|representad[oa]s?))\b", re.I)
INTERIOR = re.compile(r"\b(?:estoy|me encuentro) (?:dentro de(?:l)?|en el interior de(?:l)?) "
                      r"(?:(?:un[ao]?|el|la) )?(?:edificio|museo|tienda|iglesia|vivienda|hotel|casa)\b", re.I)
UNSEEN = re.compile(r"\b(?:no (?:alcanzo a |puedo |consigo |logro )?(?:disting\w*|ve[or]|leer|leo|apreci\w*)|"
                    r"no se (?:ve[n]?|lee[n]?|distingue[n]?))\b")
UNCERTAIN = re.compile(r"\b(?:quizas?|parece[n]?|tal vez|creo|no se|no sabria|no estoy segur[oa]|podria[n]?)\b")
EXISTENCE = re.compile(r"\b(?:no (?:hay|existe[n]?)|sin)\b")
OBSERVED_HEAD = re.compile(r"(?:\b(?:veo|puedo ver|alcanzo a ver|hay|observo|distingo|tengo|se ve[n]?|se distingue[n]?|"
                           r"asoma[n]?|empieza[n]?|sale[n]?|se abre[n]?)|(?:estoy|me encuentro) (?:en|junto a|dentro de|en el interior de))"
                           r"\s+(?:(?:un[ao]?s?|otr[oa]s?|ningun[oa]?|el|la|los|las|varios|varias|dos|tres|cuatro|cinco|seis|\d+)\s+)?$")
COUNT = re.compile(r"\b(\d+|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|varios|varias|ambos|ambas)\s*$", re.I)
NAME = re.compile(r"\s+(?:(?i:de|del)\s+)?(?P<name>[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+(?:\s+(?:(?:de|del|la|los)\s+)*[A-ZÁÉÍÓÚÑ][\wáéíóúñ]+){0,4})")
ATTR_BRIDGE = re.compile(r"\s+(?:(?:no )?(?:es|son|está[n]?|se ve[n]?|tiene[n]?)\s+)?"
                         r"(?:(?:(?:hech[oa]s?|construid[oa]s?|pavimentad[oa]s?|revestid[oa]s?) )?"
                         r"(?:de(?: color)?|con)\s+)?", re.I)
DEFINITE_SUBJECT = re.compile(r"\s*(?:el|la|los|las)\s+(?:(?:dos|tres|cuatro|cinco|\d+)\s+)?", re.I)
QUALIFIED_PREDICATE = re.compile(
    r"(?P<qualifier>\s+(?:por (?:encima|debajo) de|(?:junto|frente) a|al lado de|de|del|sobre|bajo) "
    r"(?:(?:el|la|los|las) )?[^\W\d_]+(?: de enfrente(?: mismo)?)?)?"
    r"\s+(?P<verb>(?:no )?(?:es|son|está[n]?|se ve[n]?|tiene[n]?))\b", re.I)
UNKNOWN_ATTRIBUTE = re.compile(
    r"(?:no (?:puedo precisar|sabría decir|sé|puedo determinar)) de qué (?P<property>color|material|forma) "
    r"(?:es|son) (?:el|la|los|las) (?P<object>[^\W\d_]+)", re.I)
COLOR_SHADE = re.compile(r"\s+(?:clar[oa]s?|oscur[oa]s?)\b", re.I)
ROUTE_SHAPE = re.compile(r"(?i:(?:el|la) (?P<route>camino|sendero|calle|cruce|paseo|ramal) "
                         r"(?:forma una|tiene (?:la )?forma de(?: una)?)) (?P<letter>[YTXLU])")
COUNTED_COMPONENT = re.compile(r"(?:el|la) (?P<owner>banco|puente|farola) tiene "
                               r"(?P<count>dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|[1-9]\d*) "
                               r"(?P<part>patas|pilares|brazos)", re.I)
COMPONENT_KIND = {("banco", "patas"): "pata", ("puente", "pilares"): "pilar", ("farola", "brazos"): "brazo"}
ATTRIBUTES = ("material", "color", "forma", "anchura", "altura", "disposición", "tipo")
NON_VALUES = {"material", "materiales", "color", "tonos", "tono", "forma", "formas", "altura", "alturas"}
NAMED_PLACES = {"parque", "plaza", "calle", "puente", "mercado", "hotel", "iglesia"}
QUOTED = re.compile(r'«[^»]*»|“[^”]*”|"[^"]*"')
PHYSICAL_PART = re.compile(r"\b(?:con|tiene[n]?)\s+(?:(?:un[ao]?s?|el|la|los|las|varios|varias|dos|tres|cuatro|cinco|\d+)\s+)?$")
# «Con» también puede expresar compañía o proximidad. La lectura de componente
# exige una construcción posesiva y un par de tipos físicamente compatibles.
BUILDINGS = {"edificio", "torre", "hotel", "iglesia", "mercado"}
BUILDING_PARTS = {"entrada", "puerta", "ventana", "balcón", "fachada", "tejado", "soportal"}
FACADE_PARTS = {"entrada", "puerta", "ventana", "balcón", "soportal"}
COLLECTIVE = re.compile(r"\b(?P<group>fila|hilera|grupo|tramo|parte|copa)s? (?:de|del) "
                        r"(?:(?:el|la|los|las|varios|varias|dos|tres|cuatro|cinco|\d+) )?$")
DEPICTIVE_VERB = re.compile(r"\b(?:muestra[n]?|representa[n]?|ilustra[n]?|retrata[n]?|reproduce[n]?)\b", re.I)
FRONTED_VIEWPOINT = re.compile(
    r"(?:^|\by\s+)(?P<position>detrás|delante|a la izquierda|a la derecha)\s+"
    r"(?:del\s+|de\s+(?:(?:el|la|los|las|un|una)\s+)?)(?P<landmark>[^\W\d_]+)"
    r"\s+(?:se ven?|veo|observo|distingo|hay)\s+"
    r"(?:(?P<determiner>un[ao]?s?|el|la|los|las|varios|varias|dos|tres|cuatro|cinco|\d+)\s+)?"
    r"(?P<subject>[^\W\d_]+)\b", re.I)
VIEWPOINT_VALUES = {"detrás": "behind", "delante": "in_front_of", "a la izquierda": "left_of",
                    "a la derecha": "right_of"}


def depicted_ranges(text):
    """El prefijo puede afirmar un soporte físico. El contenido tiene otro referente."""
    if IN_PICTURE.search(text) or DEPICTIVE_SUBJECT.search(text):
        return [(0, len(text))]
    if found := CONTENT_OF.search(text):
        if re.match(r"de\s+(?:piedra|ladrillo|madera|metal|cerámica|bronce)\b",
                    text[found.start("content"):], re.I):
            verb = DEPICTIVE_VERB.search(text, found.end("content"))
            return [(verb.start(), len(text))] if verb else []
        return [(found.start("content"), len(text))]
    return []


@dataclass(frozen=True)
class Mention:
    id: str
    kind: str
    start: int
    end: int
    literal: str


def _mentions(text, turn, offset):
    projected = QUOTED.sub(lambda match: " " * len(match[0]), text)
    for word in WORDS.finditer(projected):
        spelling = normalize(word[0])
        entry = _NOUN_INDEX.get(spelling)
        kind = entry[0].split(":")[0] if entry else OTHER_HEADS.get(spelling)
        if kind:
            start, end = offset + word.start(), offset + word.end()
            yield Mention(f"E{turn}:{start}-{end}", kind, start, end, word[0])


def _channels(kind, prop, frame):
    osm = kind in MAPPABLE and (prop in {"presencia", "topónimo", "material", "color", "plantas"} or
                               prop == "relación" and frame in {"object", "cardinal"})
    vlm = prop != "topónimo" and frame != "cardinal"
    return [name for name, enabled in (("OSM", osm), ("VLM", vlm)) if enabled]


_QUESTION_ATTRIBUTE = re.compile(
    r"^(?:de que (?P<a>color|material|forma) (?:es|son|parece[n]?)|"
    r"que (?P<b>color|material|forma|altura|anchura) (?:tiene[n]?|presenta[n]?)|"
    r"(?P<count>cuantos|cuantas)) (?:(?:el|la|los|las) )?(?P<subject>[a-z]+)(?: (?:ves|observas))?$")
_QUALIFIED_SHAPE = re.compile(r"^como (?:describirias|describes) la forma (?:de la|del) (?P<subject>[a-z]+)"
                              r"(?: (?P<width>estrech[oa]|anch[oa]))?(?: a tu (?P<side>izquierda|derecha))?$")


def answer_fact(question, clause, history):
    """Una respuesta breve aporta el valor. La pregunta solo desambigua su referente."""
    prompt = normalize(question).strip("¿? ")
    simple = _QUESTION_ATTRIBUTE.fullmatch(prompt)
    qualified = _QUALIFIED_SHAPE.fullmatch(prompt)
    focus = simple or qualified
    if not focus or clause.reason in {"depicted_content", "interior_observer", "question_without_assertion",
                                      "superseded_by_correction", "unasserted_object",
                                      "unresolved_correction_or_alternative"}:
        return None
    prop = (simple["a"] or simple["b"] or "cantidad") if simple else "forma"
    mention = focus["subject"]
    prior = {f["source"]: f for f in history if f["property"] == "presencia" and
             normalize(f["subject_literal"]) == mention and f["turn"] < clause.turn}
    if len(prior) != 1:
        return None
    ref, = prior.values()
    if ref["status"] != "observado":
        return None
    active = [f for f in history if f["source"] == ref["source"] and f["verifiers"]]
    if qualified:
        if qualified["width"] and not any(f["property"]=="anchura" and normalize(f["value"])==qualified["width"] for f in active):
            return None
        side = {"izquierda":"left_of","derecha":"right_of"}.get(qualified["side"])
        if side and not any(f["property"]=="relación" and f["target"]=="@observer" and f["value"]==side for f in active):
            return None
    text = clause.text
    value = normalize(text).strip(" .")
    if re.fullmatch(r"no (?:lo se|sabria decirlo|se distingue|lo distingo|puedo distinguirlo)", value):
        state = "desconocido" if "se" == value.split()[-1] or "sabria" in value else "no_observable"
    else:
        shape = re.match(r"(?:tiene (?:la )?forma de|forma un[ao]?) ([YTXLU])(?=\s+con\b|$)", text, re.I) if prop == "forma" else None
        if shape:
            value, state = shape[1], "observado"
            text = text[:shape.end()]
        else:
            match = re.fullmatch(r"(?:(?P<negative>no) )?(?:(?:es|son|parece[n]?) )?(?:de (?:color )?)?(?P<val>[a-z]+|\d+)", value)
            if not match or not _MARKERS[prop].fullmatch(match["val"]) or match["val"] in NON_VALUES:
                return None
            state = ("incierto" if clause.reason == "uncertain_or_hypothetical" or "parece" in value else
                     "negado" if match["negative"] else "observado")
            value = text.split()[-1].strip(" .,")
    return {"turn": clause.turn, "provenance": "answer", "source": ref["source"],
            "subject_literal": ref["subject_literal"], "subject_type": ref["subject_type"], "target": None,
            "property": prop, "value": value, "frame": "object", "status": state,
            "polarity": {"observado": "positive", "negado": "negative"}.get(state),
            "certainty": "asserted" if state in {"observado", "negado"} else state,
            "span": [clause.start, clause.start+len(text)], "literal": text, "context_question": question,
            "antecedent_literal": ref["literal"], "antecedent_turn": ref["turn"],
            "verifiers": _channels(ref["subject_type"], prop, "object") if state == "observado" else []}


def _endpoint(phrase, mentions):
    if phrase.startswith("@"):
        return phrase
    term = _nominal(phrase)
    if term:
        head = term[2].split()[0]
        matches = [m.id for m in mentions if normalize(m.literal) == head]
        if len(matches) == 1:
            return matches[0]
    return None


def clause_facts(clause):
    """La cita y sus índices son siempre locales al turno, incluidos los casos sin apoyo."""
    if clause.reason == "superseded_by_correction":
        return [{**f, "status": "sustituido", "certainty": "sustituido", "verifiers": [],
                 "qualification": clause.reason} for f in clause_facts(replace(clause, reason=None))]
    if clause.reason in {"question_without_assertion", "depicted_content", "interior_observer", "unasserted_object",
                         "unresolved_correction_or_alternative"}:
        return []
    text = clause.text
    norm = normalize(text)
    found = list(_mentions(text, clause.turn, clause.start))
    facts = []
    direct_subjects = set()
    component_owners = {}

    def add(ref, prop, value, left, right, *, frame="object", target=None, state=None, polarity=None):
        status = state or ("incierto" if clause.reason == "uncertain_or_hypothetical" else "observado")
        polar = polarity if polarity else {"observado": "positive", "negado": "negative"}.get(status)
        facts.append({"turn": clause.turn, "provenance": "answer" if clause.turn else "description",
                      "source": ref.id, "subject_literal": ref.literal, "subject_type": ref.kind, "target": target,
                      "property": prop, "value": value, "frame": frame, "status": status, "polarity": polar,
                      "certainty": "asserted" if status in {"observado", "negado"} else status,
                      "span": [left, right], "literal": text[left-clause.start:right-clause.start],
                      "verifiers": _channels(ref.kind, prop, frame) if status == "observado" else []})

    position = re.match(r"(?P<who>(?:yo )?(?:estoy|me encuentro|me sitúo)) "
                        r"(?P<rel>en el interior de|dentro de|cerca de|junto a|en)(?:l| (?:un|una|el|la))?\s+",
                        text, re.I)
    if position and not clause.reason:
        place = next((r for r in found if r.start == clause.start + position.end()), None)
        if place and place.kind in {"parque", "jardín", "plaza", "calle", "paseo", "camino", "acera", "puente"}:
            where = normalize(position["rel"])
            relation = {"en el interior de": "inside", "dentro de": "inside", "cerca de": "near",
                        "junto a": "adjacent", "en": "at"}[where]
            finish = place.end-clause.start
            name = NAME.match(text[finish:])
            if name:
                finish += name.end("name")
            anchor = Mention("@observer", "observador", clause.start, clause.start + position.end("who"), position["who"])
            add(anchor, "relación", relation, clause.start, clause.start+finish, target=place.id)
            facts[-1].update(target_literal=place.literal, target_type=place.kind, verifiers=["OSM"])
            if name:
                facts[-1]["target_name_literal"] = text[place.start-clause.start:finish]

    route_shape = ROUTE_SHAPE.fullmatch(text)
    if route_shape and not clause.reason and len(found) == 1 and found[0].start == clause.start + route_shape.start("route"):
        add(found[0], "forma", route_shape["letter"], clause.start, clause.end)
        return facts

    component = COUNTED_COMPONENT.fullmatch(text)
    if component and not clause.reason:
        owner = next((r for r in found if r.start == clause.start + component.start("owner")), None)
        kind = COMPONENT_KIND.get((component["owner"].casefold(), component["part"].casefold()))
        if owner and kind:
            left = clause.start + component.start("part")
            part = Mention(f"E{clause.turn}:{left}-{clause.end}", kind, left, clause.end, component["part"])
            add(part, "cantidad", component["count"], clause.start, clause.end)
            add(part, "relación", "part_of", clause.start, clause.end, target=owner.id)
            facts[-1]["target_literal"] = owner.literal
            return facts

    unknown = UNKNOWN_ATTRIBUTE.fullmatch(text)
    if unknown and len(found) == 1 and found[0].start == clause.start + unknown.start("object"):
        add(found[0], unknown["property"].casefold(), None, clause.start, clause.end, state="desconocido")
        return facts

    for i, ref in enumerate(found):
        start, end = ref.start-clause.start, ref.end-clause.start
        before = text[:start]
        after = text[end:(found[i+1].start-clause.start) if i+1 < len(found) else len(text)]
        name = NAME.match(after) if ref.kind in NAMED_PLACES else None
        attribute_start = ref.end
        if name:
            attribute_start += name.end()
            after = after[name.end():]
        prefix = normalize(before) + " "
        state = ("no_observable" if UNSEEN.search(prefix) else "incierto" if (
                 UNCERTAIN.search(prefix) or clause.reason == "uncertain_or_hypothetical") else
                 "negado" if EXISTENCE.search(prefix) else "observado")
        observed = OBSERVED_HEAD.search(prefix)
        qualifier = None
        owner = None
        if i and found[i-1].id in direct_subjects:
            previous = found[i-1]
            gap = normalize(text[previous.end-clause.start:start]) + " "
            possessive = PHYSICAL_PART.search(gap)
            part = possessive or re.search(
                r"\by (?:un[ao]?s?|otr[oa]s?|dos|tres|varios|varias) $", gap)
            modifiers = gap[:part.start()].strip().rstrip(",").split() if part else ()
            if part and all(any(_MARKERS[p].fullmatch(word) for p in ATTRIBUTES) or
                            (word=="y" and 0 < j < len(modifiers)-1)
                            for j,word in enumerate(modifiers)):
                observed = True
                owner = previous if possessive else component_owners.get(previous.id)
        group = COLLECTIVE.search(prefix)
        if group and (OBSERVED_HEAD.search(prefix[:group.start("group")]) or
                      re.search(r"\b(?:asoma[n]?|se ve[n]?) (?:la|una) $", prefix[:group.start("group")])):
            observed = True
            qualifier = group["group"]
        denied_here = re.search(r"\bsin\s+(?:(?:un[ao]?|el|la)\s+)?$", prefix)
        if observed or denied_here:
            add(ref, "presencia", ref.literal, clause.start, ref.end, state=state)
            if qualifier:
                facts[-1]["visible_as"] = qualifier
                if qualifier in {"hilera", "fila", "grupo"} and state == "observado":
                    add(ref, "disposición", qualifier, clause.start, ref.end)
            if name and state != "observado":
                add(ref, "topónimo", name["name"], clause.start, attribute_start, state=state)
            if state == "observado":
                direct_subjects.add(ref.id)
                if owner and not clause.reason and (
                        (owner.kind in BUILDINGS and ref.kind in BUILDING_PARTS) or
                        (owner.kind == "fachada" and ref.kind in FACADE_PARTS) or
                        (owner.kind in {"ventana","puerta","entrada"} and ref.kind == "marco")):
                    component_owners[ref.id] = owner
                    add(ref, "relación", "part_of", owner.start, ref.end, target=owner.id)
                    facts[-1]["target_literal"] = owner.literal
        finite_subject = DEFINITE_SUBJECT.fullmatch(before) and QUALIFIED_PREDICATE.match(
            text[attribute_start-clause.start:])
        if state != "observado" or not (observed or finite_subject) or (
                clause.reason and not (clause.reason == "local_negation" and finite_subject)):
            continue
        if count := COUNT.search(before):
            add(ref, "cantidad", count[1], clause.start + count.start(1), ref.end)
        if name:
            add(ref, "topónimo", name['name'], ref.start, ref.end + name.end('name'))
        if finite_subject and finite_subject["qualifier"]:
            # El predicado sigue teniendo como sujeto el núcleo inicial.
            # «La fachada sobre los arcos es de piedra» atribuye la piedra a la fachada.
            skip = finite_subject.end("qualifier")
            attribute_start += skip
            after = text[attribute_start-clause.start:]
        if not (link := ATTR_BRIDGE.match(after)):
            continue
        pos = link.end()
        modifier_start = pos
        intensity = re.match(r"(?:más|muy|algo|bastante|poco)\s+", after[pos:], re.I)
        if intensity:
            pos += intensity.end()
        while token := WORDS.match(after, pos):
            folded = normalize(token[0])
            prop = next((p for p in ATTRIBUTES if _MARKERS[p].fullmatch(folded)), None)
            if prop is None or folded in NON_VALUES:
                break
            value = after[modifier_start:token.end()] if intensity else token[0]
            finish = token.end()
            if prop == "color" and not re.fullmatch(r"clar[oa]s?|oscur[oa]s?", folded):
                shade = COLOR_SHADE.match(after, finish)
                if shade:
                    finish = shade.end()
                    value = after[modifier_start if intensity else token.start():finish]
            if prop == "material":
                extra = re.match(r"\s+([^\W\d_]+)", after[finish:])
                if extra and (_MARKERS["color"].fullmatch(normalize(extra[1])) or re.fullmatch(
                        r"compactad[oa]s?|pulid[oa]s?|labrad[oa]s?|barnizad[oa]s?", normalize(extra[1]))):
                    finish += extra.end()
                    value = after[token.start():finish]
            add(ref, prop, value, ref.start, attribute_start+finish,
                state="negado" if re.search(r"\bno\b", normalize(link[0])) else "observado")
            intensity = None
            if prop == "material":
                # El adjetivo siguiente puede describir el material y no el objeto entero.
                break
            space = re.match(r"\s+(?:y\s+)?", after[finish:])
            if not space:
                break
            pos = finish+space.end()
    parts = _spatial_parts(norm)
    if not parts:
        # Conservar sujeto y hito también en construcciones de posición antepuesta.
        construction = re.fullmatch(r"(?P<place>.+?)\s+(?:sale[n]?|parte[n]?|empieza[n]?|tengo|queda[n]?)\s+(?P<subject>.+)", norm)
        if construction:
            parts = _spatial_parts(construction["place"] + " hay " + construction["subject"])
    if not parts:
        front = re.match(r"(?:(?:casi|justo) )?(?P<position>enfrente|a mano (?:izquierda|derecha)) "
                         r"(?:veo|hay|tengo|observo|distingo) "
                         r"(?P<subject>(?:un[ao]?s?|el|la|los|las|varios|varias) [a-z]+)\b", norm)
        if front:
            pos = front["position"].split()[-1]
            relation = {"enfrente": "in_front_of", "izquierda": "left_of", "derecha": "right_of"}[pos]
            parts = (front["subject"], relation, "viewpoint", "@observer", "observado")
    if not parts:
        # Los numerales escritos también pueden introducir un sujeto espacial.
        quantified = re.sub(r"\b(dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez) (?=\w)", "varios ", norm)
        if quantified != norm:
            parts = _spatial_parts(quantified)
    if parts:
        source, relation, frame, target, status = parts
        if clause.reason == "uncertain_or_hypothetical" and status == "observado":
            status = "incierto"
        sid, tid = _endpoint(source, found), _endpoint(target, found)
        subject = next((ref for ref in found if ref.id == sid), None)
        if subject and tid and sid != tid:
            edge = SpatialObservation(sid, tid, relation, frame, status, clause.turn, text)
            add(subject, "relación", relation, clause.start, clause.end, frame=frame, target=tid,
                state=status, polarity=edge.polarity)
            facts[-1]["target_literal"] = next((ref.literal for ref in found if ref.id == tid), tid)
    if not clause.reason:
        # Una segunda proposición puede situar a otro sujeto. El pronombre solo
        # recupera un antecedente afirmado, único y con artículo concordante.
        by_start = {m.start: m for m in found}
        existing = {(f["source"], f["value"], f["target"]) for f in facts if f["property"] == "relación"}
        for match in FRONTED_VIEWPOINT.finditer(text):
            subject = by_start.get(clause.start + match.start("subject"))
            if not subject or subject.id not in direct_subjects:
                continue
            entry = _NOUN_INDEX.get(normalize(subject.literal))
            if not match["determiner"] and not (entry and entry[0].endswith(":plural")):
                continue
            left = clause.start + match.start("position")
            anchor = by_start.get(clause.start + match.start("landmark"))
            landmark = match["landmark"].casefold()
            if landmark in {"él", "ella"}:
                before = [m for m in found if m.end <= left]
                if len(before) != 1 or before[0].id not in direct_subjects:
                    continue
                anchor = before[0]
                article = r"(?:el|un)" if landmark == "él" else r"(?:la|una)"
                head = text[:anchor.start-clause.start]
                tail = normalize(text[anchor.end-clause.start:match.start()])
                if (not re.fullmatch(r"(?:(?:casi |justo )?enfrente )?(?:veo|tengo|distingo|observo|hay) "
                                     + article + r"\s+", head, re.I) or
                        tail and not re.fullmatch(r"(?:(?:un poco|algo|justo) )?a (?:mi|la) (?:izquierda|derecha)", tail)):
                    continue
                left = anchor.start
            relation = VIEWPOINT_VALUES[match["position"].casefold()]
            if anchor and (subject.id, relation, anchor.id) not in existing:
                add(subject, "relación", relation, left, subject.end, frame="viewpoint", target=anchor.id)
                facts[-1]["target_literal"] = anchor.literal
                existing.add((subject.id, relation, anchor.id))
    return facts
