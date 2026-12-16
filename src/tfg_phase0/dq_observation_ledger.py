"""Registro de referentes, atributos y preguntas apoyado en fragmentos del testigo."""
from dataclasses import dataclass, field
import re
import unicodedata


from .witness_spatial import normalize


from .witness_spatial import _NOUNS, make_noun_index, _NOUN_INDEX, _NOMINAL, _KNOWN_VALUES, _MARKERS
_FORMS = {
    "iluminación": (r"como (?:esta|estan) iluminad[oa]s?", "", "", ""),
    "color": (r"(?:que color (?:es|son)|de que color (?:es|son|se ve|se ven)|que color(?:es)? (?:tiene|tienen|presenta|presentan))", "¿De qué color", "es", "son"),
    "material": (r"(?:de que material (?:es|son|esta hech[oa]|estan hech[oa]s|parece hech[oa])|que material(?:es)? (?:tiene|tienen|presenta|presentan))", "¿De qué material", "es", "son"),
    "forma": (r"(?:que forma (?:tiene|tienen|presenta|presentan)|de que forma (?:es|son))", "¿Qué forma", "tiene", "tienen"),
    "anchura": (r"(?:que anchura(?: aproximada)? (?:tiene|tienen)|que tan anch[oa]s? (?:es|son)|como de anch[oa]s? (?:es|son))", "¿Qué anchura", "tiene", "tienen"),
    "altura": (r"(?:que altura(?: aproximada)? (?:tiene|tienen)|que tan alt[oa]s? (?:es|son)|como de alt[oa]s? (?:es|son))", "¿Qué altura aproximada", "tiene", "tienen"),
    "disposición": (r"como (?:esta(?:n)? (?:dispuest[oa]s?|organizad[oa]s?|colocad[oa]s?|distribuid[oa]s?)|se (?:distribuye|distribuyen|dispone|disponen|organiza|organizan))", "¿Cómo", "está dispuesto", "están dispuestos"),
    "plantas": (r"cuantas (?:plantas|alturas) tiene|cuantos pisos tiene", "¿Cuántas plantas", "tiene", "tienen"),
}
_SUPPORTED = {
    "anchura": set("acera arco camino sendero calle calzada escalera paseo paso puente puerta rampa".split()),
    "altura": set("arco barandilla columna cubierta edificio escalera escultura fachada farol farola muro pedestal pilar puerta reja seto ventana".split()),
    "material": set("abertura acera arco banco barandilla bolardo calle calzada camino sendero cartel columna cubierta edificio escalera escalón escultura estanque fachada farol farola figura fuente jardinera monumento muro panel papelera pared paseo paso pavimento pedestal pilar placa portal puente puerta quiosco rampa reja remate señal tejado ventana".split()),
    "plantas": {"edificio"},
}
_SUPPORTED["forma"] = _SUPPORTED["material"] - {"escalón", "farol", "farola", "paso", "figura"}
_ORDINAL = r"primer[oa]?|segund[oa]|tercer[oa]?|cuart[oa]|quint[oa]|siguientes?|ultim[oa]s?|\d+[.ºª]"
_DISTINCT = rf"(?:{_ORDINAL}|otr[oa]s?|restantes?)"
_ARTICLE = r"(?:el|la|los|las|un|una|unos|unas|algun|alguna|varios|varias|ambos|ambas|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|muchos|muchas|sus|su|otro|otra|otros|otras|\d+)"
_MENTION = re.compile(rf"\b(?:(?P<article>{_ARTICLE}) (?:(?P<order>{_DISTINCT}) )?)?(?P<noun>{_NOMINAL})\b")
_ANCHOR = re.compile(
    r"\b(?:veo|hay|distingo|observo|se (?:ve|ven|distingue|distinguen)|camino por|"
    r"(?:estoy|me encuentro|me paro) (?:junto a|ante|frente a|en)|"
    r"miro (?:hacia (?:arriba|abajo|delante) )?junto a|tengo delante|alcanzo a ver)(?: ni)?\s*$"
)
_UNCERTAIN = re.compile(r"\b(?:no|ni|quizas?|parec\w*|creo|puede que|tal vez|supongo|si|posible|sin)\b")
from .witness_spatial import _NEGATED
_CORRECTION = re.compile(r"\b(?:corrijo|rectifico|me equivoque|me he girado|me gire)\b")
_RELATION = re.compile(r"\b(junto a(?:l)?|al lado d[el]+|detras d[el]+|delante d[el]+|encima d[el]+|debajo d[el]+|sobre|bajo|en|de|con|entre|por)\s*$")
_RELATIVE = re.compile(r"\b(?:al fondo|a la (?:izquierda|derecha)|a mi (?:izquierda|derecha)|que hace esquina|de la esquina|de esquina|junto al borde)\b")
_BOUNDARY = re.compile(r"[.;!?\n]+|\s+(?:pero|aunque|mientras que)\s+|\s+y\s+(?=(?:veo|hay|distingo|observo|se ve|se ven)\b)", re.I)
_FIXED = set("arbol banco bolardo cartel columna escalera escalon escultura farol farola fuente muro papelera puente quiosco rampa reja senal seto".split())
_PRESENCE = re.compile(rf"(?:ves|hay|se (?:ve|distingue)|puedes (?:ver|distinguir)) (?:algun|alguna|un|una) (?P<noun>{_NOMINAL})")
_COUNT = re.compile(rf"cuant[oa]s (?P<noun>{_NOMINAL}) (?:(?:hay|ves|se (?:ven|distinguen)))")
_TYPE = re.compile(rf"que (?:tipo|clase) de (?P<noun>{_NOMINAL})(?: (?:hay|ves|se (?:ve|ven|distingue|distinguen)))?")
_OPEN_LOCATION = re.compile(r"que (?:ves|hay|observas|se (?:ve|observa|distingue)|se puede (?:ver|observar|distinguir|apreciar))\b")
_GENERIC_AREA = re.compile(r"(?:en|por|detras|delante|encima|debajo|alrededor|cerca|junto|sobre|bajo|entre)\b")
_OBSERVER_LOCATION = re.compile(r"(?:en (?:la|esta) (?:zona|escena)|a tu alrededor|desde (?:aqui|donde estas))$")
_DEICTIC_END = re.compile(r" (?:en (?:la|esta) (?:zona|escena)(?: (?:principal|actual))?|en este lugar|a tu alrededor)\?$")
_FINAL_NOMINAL = re.compile(rf"\b(?:el|la|los|las) (?P<noun>{_NOMINAL})$")
_LOCATIVE_PREFIX = re.compile(
    rf"^(?P<location>en (?:el|la|los|las) (?:{_NOMINAL})|al fondo|a mi (?:izquierda|derecha))"
    r"(?:,)? (?=(?:veo|hay|distingo|observo|se (?:ve|ven|distingue|distinguen))\b)"
)
_GROUP = re.compile(r"\b(?P<group>(?:(?:un[ao]|vari[ao]s|dos|tres|\d+) )?"
                    r"(?:filas?|hileras?|grupos?|conjuntos?)) de$")
_OWNER = re.compile(r"(?:del|de (?:la|los|las)) (?P<noun>" + _NOMINAL + r")$")
from .witness_spatial import _UNOBSERVABLE, _UNKNOWN, _HEDGE, _SPATIAL, _SPATIAL_EDGE, _SPATIAL_VERB, _SPATIAL_EGO, _EGO_KINDS, _INVERSE, _SYMMETRIC, _DETERMINER, _NOMINAL_END, _NEGATIVE_RELATION
_OTHER = re.compile(rf"\b(?:el|la|los|las) (?P<order>{_DISTINCT}) (?P<head>(?!lado\b)[^\W\d_]+)\b")
_KIND_SCOPE = re.compile(r"que (?:tipo|clase) de (?P<head>[^\W\d_]+) (?P<scope>.+)")
_DESCRIBE_SCOPE = re.compile(
    r"(?:como (?:es|son|describirias)|que aspecto (?:tiene|tienen)) (.+)"
)
_POSITION_MODIFIER = re.compile(
    r"^(?:que (?:hay|ves|observas|se (?:ve|ven|encuentra[n]?|halla[n]?)|esta[n]?|queda[n]?) )?"
    r"(?:(?:situad|ubicad|colocad)[ao]s? )?"
)
_TYPE_LOCATIVE = re.compile(r"(?:hay|ves|observas|se (?:ve|ven|observa|observan|distingue|distinguen)) (.+)")
# En un lugar compuesto, atribuir color o material al conjunto no
# determina si se pregunta por el firme, las fachadas o el mobiliario.
_COMPOSITE_PLACES = {"plaza", "jardín", "calle", "paseo"}
_AREA_SURFACES = {"acera", "calle", "calzada", "camino", "sendero", "entrada", "jardín", "paso", "paseo", "plaza", "rampa", "puente"}
_PRESENCE_OTHER = re.compile(r"(?:ves|observas|hay|se (?:ve|ven|distingue)|puedes (?:ver|observar|distinguir)) "
                             r"(?:(?:algun[oa]s?|un[oa]s?) )?(?:otr[oa]s|otr[oa]) (?P<head>[^\W\d_]+)")
_ACCESS = re.compile(r"\b(?:entra(?:r|s)?|accedes|acceder|baja(?:r|s)?|pasa(?:r|s)?) "
                     r"(?:a(?:l)? |dentro de |por dentro de ).+|\b(?:desde el interior|una vez dentro|por dentro)\b")
_INTERIOR_ATTRIBUTE = re.compile(r"\b(?:distribucion interior|decoracion interior|habitaciones|cuartos interiores|"
                                 r"paredes interiores|estancias interiores|mobiliario interior)\b")
_EXTERIOR_VIEW = re.compile(r"\b(?:desde (?:fuera|la calle|la acera|el exterior)|a traves (?:de|del)|"
                            r"por (?:el escaparate|la ventana|el cristal))\b")
_QUOTED_TEXT = re.compile(r'«[^»]*»|"[^"]*"|“[^”]*”')
_QUESTIONER_VIEW = re.compile(
    r"\b(?:puedo (?:ver|observar|distinguir|apreciar)|veo|observo|distingo|aprecio|"
    r"mi (?:izquierda|derecha)|a mi (?:alrededor|lado)|(?:delante|detras|frente) (?:a|de) mi|"
    r"desde donde (?:estoy|me encuentro))\b"
)
_ENCLOSED_VIEW = re.compile(r"\b(?:dentro del|dentro de la|en el interior del|en el interior de la) "
                            r"(?:edificio|vivienda|casa|museo|oficina|tienda|local|iglesia|estacion|establecimiento|piso)\b")
EXTERIOR_SCOPE = ("El testigo está en un espacio exterior. Pide solo detalles observables desde esa posición, "
                  "incluidos los visibles en fachadas o escaparates. Las vistas son de ubicaciones candidatas "
                  "y no confirman objetos, cantidades ni relaciones del lugar del testigo.")


from .witness_spatial import _observation_state, _nominal, _relative_tail, _spatial_parts


from .witness_spatial import SpatialObservation


@dataclass
class Referent:
    noun: str
    article: str
    spans: list = field(default_factory=list)
    status: set = field(default_factory=set)
    properties: dict = field(default_factory=dict)
    property_observations: list = field(default_factory=list)
    qualifiers: set = field(default_factory=set)
    containers: set = field(default_factory=set)
    introduced_at: set = field(default_factory=set)

    def add_property(self, key, status, evidence, turn, value=None, *, instance=None):
        self.properties.setdefault(key, set()).add((status, evidence))
        row = {"property": key, "status": status, "value": value, "turn": turn, "literal": evidence,
               "provenance": "answer" if turn else "description", "entity": instance}
        if row not in self.property_observations:
            self.property_observations.append(row)

    @property
    def confirmed(self):
        return "observado" in self.status and not self.status.intersection({"negado", "incierto", "ambiguo"})


@dataclass(frozen=True)
class Question:
    entity: str
    property: str
    qualifier: str = ""
    additional: bool = False


def _match_entity(phrase):
    match = _MENTION.match(phrase)
    if not match:
        return None
    entity, _, _ = _NOUN_INDEX[match["noun"]]
    return entity, phrase[match.end():].strip()


def parse_question(literal):
    text = normalize(literal)
    if not text.startswith("¿") or not text.endswith("?") or text.count("?") != 1 or text.count("¿") != 1:
        return None
    content = text[1:-1]
    # Propiedad nominal de un único objeto. Mantener el complemento para
    # comprobarlo contra las relaciones y la identidad del testimonio.
    if match := re.fullmatch(r"cual es la anchura(?: aparente| aproximada)? (del|de) (.+)", content):
        subject = ("el " if match[1] == "del" else "") + match[2]
        if match[1] == "de" and not subject.startswith(("la ", "los ", "las ")):
            return None
        target = _match_entity(subject)
        return Question(target[0], "anchura", target[1]) if target else None
    if match := re.fullmatch(r"(?:cual|como) es (el color|el material|la forma)(?: predominante)? (del|de) (.+)", content):
        subject = ("el " if match[2] == "del" else "") + match[3]
        if match[2] == "de" and not subject.startswith(("la ", "los ", "las ")):
            return None
        target = _match_entity(subject)
        return Question(target[0], match[1].split()[-1], target[1]) if target else None
    if match := re.fullmatch(r"que (color|material|forma) (?:predomina|es (?:el |la )?predominante|predominante se puede ver) en (.+)", content):
        target = _match_entity(match[2])
        return Question(target[0], match[1], target[1]) if target else None
    if match := _PRESENCE_OTHER.fullmatch(content):
        entity = _NOUN_INDEX.get(match['head'], (match['head'],))[0]
        return Question(entity, "presencia", additional=True)
    if match := _PRESENCE.fullmatch(content):
        return Question(_NOUN_INDEX[match["noun"]][0], "presencia")
    if content.endswith(" alrededor") and (match := _COUNT.fullmatch(content.removesuffix(" alrededor"))):
        return Question(_NOUN_INDEX[match["noun"]][0], "cantidad", "alrededor")
    if area := re.fullmatch(rf"(.+) (en (?:la|el) (?:{_NOMINAL}))", content):
        if match := _COUNT.fullmatch(area[1]):
            return Question(_NOUN_INDEX[match["noun"]][0], "cantidad", area[2])
    if match := _COUNT.fullmatch(content):
        return Question(_NOUN_INDEX[match["noun"]][0], "cantidad")
    if match := _TYPE.fullmatch(content):
        return Question(_NOUN_INDEX[match["noun"]][0], "tipo")
    for prop, (opening, *_canonical) in _FORMS.items():
        match = re.fullmatch(rf"(?:{opening}) (.+)", content)
        if match and (target := _match_entity(match[1])):
            return Question(target[0], prop, target[1])
    return None


def _compatible(entity, prop):
    plain = entity.split(":")[0]
    if prop in {"material", "color"} and plain in _COMPOSITE_PLACES:
        return False
    if prop in _SUPPORTED:
        return plain in _SUPPORTED[prop] and (prop != "plantas" or ":" not in entity)
    if prop in {"disposición", "cantidad"}:
        return ":" in entity or prop == "disposición" and plain in {"panel", "cartel", "placa", "banco"}
    if prop == "color" and plain in _AREA_SURFACES - _SUPPORTED["material"]:
        return False
    return True


def _intent_key(literal):
    """Equivalencias léxicas que conservan el número, el hito y el marco espacial."""
    text = normalize(literal)
    text = re.sub(r"\bque clase de\b", "que tipo de", text)
    text = re.sub(r"\bse (?:pueden (?:observar|ver|distinguir)|observan|distinguen)\b", "se ven", text)
    return re.sub(r"\bse (?:puede (?:observar|ver|distinguir)|observa|distingue)\b",
                  "se ve", text)


class ObservationLedger:
    def __init__(self, original, turns=(), rejected=()):
        self.original = original
        self.turns = tuple(turns)
        self.entities = {}
        self.instances = {}
        self.relations = []
        self.asked = set()
        self.literals = set()
        self.history = []
        self.corrected = False
        self.add_statement(original, 0)
        for i, turn in enumerate(self.turns, 1):
            question = self.add_question(turn["question"], "preguntada", i)
            for clarification in turn.get("clarifications", ()):
                self.add_question(clarification, "preguntada", i)
            if turn.get("answer"):
                self.add_statement(turn["answer"], i, question)
        for literal in rejected:
            self.add_question(literal, "descartada", None)

    def _instance(self, phrase, *, origin=None, state=None):
        if phrase.startswith("@"):
            return phrase
        parsed = _nominal(phrase)
        if parsed is None:
            return None
        entity, article, label = parsed
        rows = self.instances.get(entity, ())
        _, _, descriptor = label.partition(" ")
        definite = article in {"el", "la", "los", "las"}
        matches = [row for row in rows if not descriptor or descriptor == row["descriptor"]]
        if origin is None or definite:
            if len(matches) == 1:
                row = matches[0]
                self._mention_instance(row, origin, state)
                return row["id"]
            if origin is None or rows:
                return None
        else:
            occurrence = (article, origin, descriptor)
            for row in matches:
                if occurrence == (row["introducer"], row["mentions"][0], row["descriptor"]):
                    self._mention_instance(row, origin, state)
                    return row["id"]
        ident = f"{entity}#{len(rows) + 1}"
        row = {"id": ident, "class": entity, "label": label, "introducer": article,
               "descriptor": descriptor, "mentions": [], "observations": []}
        self._mention_instance(row, origin, state)
        self.instances.setdefault(entity, []).append(row)
        return ident

    @staticmethod
    def _mention_instance(row, origin, state):
        if origin is None:
            return
        if origin not in row['mentions']:
            row['mentions'].append(origin)
        turn, literal = origin
        observation = {"turn": turn, "literal": literal, "provenance": "answer" if turn else "description",
                       "status": state or "ambiguo", "polarity": {"observado": "positive", "negado": "negative"}.get(state),
                       "certainty": "asserted" if state in {"observado", "negado"} else state or "ambiguo"}
        if observation not in row['observations']:
            row['observations'].append(observation)

    def _add_spatial(self, text, literal, turn, target):
        parts = _spatial_parts(text)
        if parts:
            left, kind, frame, right, state = parts
            source = self._instance(left, origin=(turn, literal), state=state)
            # La negación de una relación se aplica al enlace, no al destino.
            dest = self._instance(right, origin=(turn, literal), state=state if state == 'observado' else None)
            if source and dest and source != dest:
                self.relations.append(SpatialObservation(source, dest, kind, frame, state, turn, literal))
        elif isinstance(target, str) and (parts := _spatial_parts(normalize(target), question=True)):
            fact = self._resolve_spatial(parts)
            if fact and re.match(r"(?:si|no|tal vez|quizas?)\b", text):
                state = _observation_state(text)
                self.relations.append(SpatialObservation(*fact, state, turn, literal))

    def _resolve_spatial(self, parts):
        left, kind, frame, right, _ = parts
        source, dest = self._instance(left), self._instance(right)
        return (source, dest, kind, frame) if source and dest and source != dest else None

    def _matching_relations(self, fact):
        left, right, kind, frame = fact
        reverse = kind if kind in _SYMMETRIC else _INVERSE.get(kind)
        for row in self.relations:
            if row.frame != frame:
                continue
            if (left, right) == (row.source, row.target) and (
                    kind == row.relation or kind == "inside" and row.relation == "center_of" and row.status == "observado"):
                yield row
            if (right, left) == (row.source, row.target) and reverse == row.relation:
                yield row

    def add_question(self, literal, status, turn):
        if not literal:
            return None
        parsed = parse_question(literal)
        self.literals.add(normalize(literal))
        if parsed and not parsed.additional:
            self.asked.add((parsed.entity, parsed.property))
        self.history.append({"turn":turn,"status":status,"literal":literal,"target":parsed})
        return parsed or literal

    def add_statement(self, literal, turn, target=None):
        clauses = [c.strip() for c in _BOUNDARY.split(literal) if c.strip()]
        recent = ()
        previous_clause = None
        for clause in clauses:
            text = normalize(clause)
            if _CORRECTION.search(text):
                self.corrected = True
                previous_clause = None
                recent = ()
                continue
            if isinstance(target, Question):
                self._shared_surface(text, clause, turn, target)
            self._add_spatial(text, clause, turn, target)
            for supplemental in _OTHER.finditer(text):
                if supplemental['head'] in _NOUN_INDEX:
                    continue
                before = text[:supplemental.start()]
                if not before or _ANCHOR.search(before):
                    article = supplemental[0].split()[0]
                    self._instance(f"{article} {supplemental['head']} {supplemental['order']}",
                                   origin=(turn, clause), state=_observation_state(text))
            if (state := _observation_state(text)) in {"desconocido", "no_observable"}:
                # El predicado de percepción toma la propiedad y su poseedor como argumentos.
                if previous_clause and re.fullmatch(r"no (?:distingo|alcanzo a distinguir) (?:bien )?su color", text):
                    self._unseen_surface_color(previous_clause, literal, turn, state)
                form = re.search(r"\b(?:el|la) (color|material|forma|anchura|altura|disposicion) de(?:l | )(.+)$", text)
                if form and (owner := _match_entity(form[2])) and not owner[1] and owner[0] in self.entities:
                    key = "disposición" if form[1] == "disposicion" else form[1]
                    self.entities[owner[0]].add_property(key, state, clause, turn)
            if isinstance(target, str):
                parsed_target = None
            else:
                parsed_target = target
            if len(recent) == 1 and re.match(r"(?:no )?(?:es|son|parece|parecen|tiene|tienen|esta|estan)\b", text):
                # La elipsis se vincula solo cuando la cláusula anterior tiene un único sujeto.
                for prop, marker in _MARKERS.items():
                    if value := marker.search(text):
                        self.entities[recent[0]].add_property(prop, _observation_state(text), clause, turn, value[0])
            recent = self._add_clause(text, clause, turn, parsed_target)
            if parsed_target and parsed_target.property == "material":
                self._answered_material(text, clause, turn, parsed_target)
            previous_clause = clause

    def _answered_material(self, text, literal, turn, target):
        """Bloquea la repetición sobre el núcleo de «la parte del objeto es de …».

        La respuesta a una pregunta de material puede concretar un componente
        del referente. Se mantiene la cita sin certificar un material desconocido
        ni atribuirlo a la totalidad del objeto.
        """
        matches = list(_MENTION.finditer(text))
        if not matches or len(matches) > 2 or matches[0].start() != 0:
            return
        head = _NOUN_INDEX[matches[0]["noun"]][0]
        if len(matches) == 2:
            if (text[matches[0].end():matches[1].start()].strip() not in ("de", "del")
                    or _NOUN_INDEX[matches[1]["noun"]][0] != target.entity):
                return
        elif head != target.entity:
            return
        predicate = re.fullmatch(
            r"(?:de (?:enfrente|delante|detras|arriba|abajo) )?(?:no )?"
            r"(?:(?:es|son)|(?:esta|estan) hech[oa]s?) de (.+)", text[matches[-1].end():].strip())
        ref = self.entities.get(head)
        if not predicate or not ref or not ref.confirmed or not _compatible(head, "material"):
            return
        if _MARKERS["color"].search(predicate[1]) and not _MARKERS["material"].search(predicate[1]):
            return
        instances = self._confirmed_instances(head)
        if len(instances) == 1 and "material" not in ref.properties:
            ref.add_property("material", "respondido", literal, turn, instance=instances[0]["id"])

    def _unseen_surface_color(self, previous, literal, turn, status):
        """Conserva la incertidumbre del firme de una vía identificada."""
        entities = {_NOUN_INDEX[mention["noun"]][0] for mention in _MENTION.finditer(normalize(previous))}
        if len(entities) != 1:
            return
        entity, = entities
        ref = self.entities.get(entity)
        if entity not in {"calle", "calzada", "acera", "camino", "sendero", "paseo"} or ref is None:
            return
        instances = {row["entity"] for row in ref.property_observations
                     if row["turn"] == turn and row["literal"] == previous and row["property"] == "material"
                     and row["status"] == "observado" and row["entity"] and re.fullmatch(
                         r"adoquines?|baldosas?|losas?|asfalto|grava", row["value"] or "")}
        if len(instances) == 1:
            instance, = instances
            ref.add_property("color", status, literal, turn, instance=instance)

    def _shared_surface(self, text, literal, turn, target):
        """Vincula una respuesta sobre el firme común solo a la vía preguntada."""
        if target.entity not in {"camino", "sendero", "calle", "paseo", "calzada"} or target.qualifier:
            return
        ref = self.entities.get(target.entity)
        instances = self._confirmed_instances(target.entity)
        if not ref or not ref.confirmed or len(instances) != 1:
            return
        common = re.fullmatch(
            r"(?:ambos|los dos|todos los) (?:ramales|tramos|brazos) "
            r"(?:son de|tienen (?:el |un )?(?:firme|pavimento|suelo) de) (.+)", text)
        if common and not _UNCERTAIN.search(common[1]) and (value := _MARKERS["material"].match(common[1])):
            ref.add_property("material", "observado", literal, turn, value[0], instance=instances[0]["id"])

    def _add_clause(self, text, literal, turn, target):
        explicit_location = _LOCATIVE_PREFIX.match(text)
        mentions = [m for m in _MENTION.finditer(text)
                    if not (m["article"] is None and (
                        m["noun"] == "camino" and text[m.end():].startswith((" por ", " hacia "))
                        or m["noun"] == "cerca" and re.match(r" de(?:l)?\b", text[m.end():])
                    ))]
        affirmed_in_clause = []
        for i, match in enumerate(mentions):
            entity, article, noun = _NOUN_INDEX[match["noun"]]
            prior_end = mentions[i-1].end() if i else 0
            next_start = mentions[i+1].start() if i+1 < len(mentions) else len(text)
            before = text[prior_end:match.start()].strip(" ,")
            segment = text[match.end():next_start].strip(" ,")
            # Una locución que termina antes del siguiente nombre no es un atributo de este.
            local_left = before.rsplit(",", 1)[-1]
            linked = _RELATION.search(before)
            direct = bool(_ANCHOR.search(local_left))
            # Una enumeración exterior afirmativa puede empezar por un lugar
            # fuera del léxico. No extender el anclaje a cláusulas dudosas.
            if (not direct and re.match(r"^(?:estoy|me encuentro) (?:cerca de|junto a|en) ", text)
                    and re.search(r", con$", text[:match.start()].strip())
                    and not _UNCERTAIN.search(text[:match.start()])):
                direct = True
            if (linked and affirmed_in_clause and re.search(r"\brodead[oa]s? de$", before)
                    and not _UNCERTAIN.search(before)):
                direct = True
            coordinated = match["article"] is not None and before.endswith((" y", " e")) and not _UNCERTAIN.search(before)
            bare_coordination = (not i and re.match(r"^(?:hay|veo|observo|se ven?) \w+.* (?:y|e)$", before)
                                 and not _UNCERTAIN.search(before))
            subject = not before or bare_coordination or bool(affirmed_in_clause) and (coordinated or before in {"y", "ademas"})
            component = bool(linked and affirmed_in_clause and
                             linked[1] not in {"de", "por"} and not _UNCERTAIN.search(before))
            grouping = _GROUP.search(before)
            if grouping and (affirmed_in_clause or _ANCHOR.search(before[:grouping.start()].strip())):
                component = True
            if not (direct or subject or component or entity in self.entities or target and target.entity == entity):
                continue
            ref = self.entities.setdefault(entity, Referent(noun, article))
            explicit = target is not None and target.entity == entity
            if direct or subject or component or explicit:
                uncertain = _UNCERTAIN.search(local_left) or _UNCERTAIN.search(segment)
                if direct and _NEGATED.search(local_left) or re.match(r"no (?:hay|se ve|existe)\b", segment):
                    ref.status.add(_observation_state(local_left) if direct else _observation_state(segment))
                elif (direct or subject or component) and uncertain and _UNCERTAIN.search(local_left):
                    ref.status.add("incierto")
                elif direct or subject or component:
                    ref.status.add("observado")
                    affirmed_in_clause.append(entity)
                    if match["article"] in {"un","una","otro","otra","unos","unas","otros","otras"} and direct:
                        ref.introduced_at.add((turn,literal))
                if component and linked[1] == "con" and len(affirmed_in_clause) >= 2:
                    ref.containers.add(affirmed_in_clause[-2])
                ref.spans.append((turn, literal))
            # Una posición del grupo ya responde en parte a una pregunta
            # genérica de disposición. Sigue siendo posible preguntar cuántos hay.
            if ":" in entity and re.search(
                    r"\b(?:en|a) (?:un|el|ambos|los dos|uno de (?:los|sus)) lados?"
                    r"(?: (?:de la|del) [a-z]+)? (?:hay|veo|se ven|estan)$", text[:match.start()].strip()):
                ref.add_property("disposición", _observation_state(local_left), literal, turn)
            if len(ref.introduced_at)>1 or match["article"] in {"otro","otra","otros","otras"}:
                ref.status.add("ambiguo")
            # El segmento de un nombre termina al comenzar la siguiente entidad.
            # Un hecho atributivo aquí solo bloquea la propiedad de este nombre.
            property_segment = re.split(
                r"\b(?:junto al?|al lado de(?:l)?|detras de(?:l)?|delante de(?:l)?|encima de(?:l)?|debajo de(?:l)?|frente al?|entre)\b",
                segment, maxsplit=1)[0].strip()
            property_segment = _GROUP.sub('', property_segment).strip()
            instance = None
            if match["article"] or direct or subject or component:
                descriptor = _MARKERS["color"].match(property_segment)
                phrase = f"{match['article'] or article} {match['noun']}"
                if label := match['order'] or (descriptor and descriptor[0]):
                    phrase += " " + label
                state = _observation_state(local_left) if direct or subject or component else None
                # La misma mención puede haberse resuelto antes al extraer una relación.
                matches = [row for row in self.instances.get(entity, ()) if (turn, literal) in row["mentions"]]
                if len(matches) == 1 and not match['order'] and not (match["article"] or "").startswith("otr"):
                    instance = matches[0]["id"]
                    self._mention_instance(matches[0], (turn, literal), state)
                else:
                    instance = self._instance(phrase, origin=(turn, literal) if direct or subject or component else None,
                                              state=state)
            if grouping and component:
                ref.add_property('disposición', _observation_state(local_left), literal, turn, grouping['group'],
                                 instance=instance)
            for prop, marker in _MARKERS.items():
                source = f"{match['article'] or ''} {property_segment}" if prop == "cantidad" else property_segment
                if value := marker.search(source):
                    ref.add_property(prop, _observation_state(source), literal, turn, value[0], instance=instance)
            ref.qualifiers.update(match[0] for match in _RELATIVE.finditer(segment))
            if explicit_location and match.start() >= explicit_location.end() and (direct or subject):
                position = explicit_location["location"].replace("a mi ", "a la ")
                ref.qualifiers.add(position)
                if position.startswith("en ") and (container := _match_entity(position[3:])):
                    ref.containers.add(container[0])
            east_west = re.search(r"a mi (izquierda|derecha)\b", local_left)
            if direct and east_west and "observado" in ref.status:
                ref.qualifiers.add("a la " + east_west[1])
        if target and target.property == "presencia" and (target.entity not in self.entities):
            for _, item in _NOUN_INDEX.items():
                if item[0] == target.entity:
                    self.entities[target.entity] = Referent(item[2], item[1])
                    break
        if target and target.entity in self.entities and not any(
                _NOUN_INDEX[m["noun"]][0] != target.entity for m in mentions):
            ref = self.entities[target.entity]
            if target.property == "presencia":
                if re.match(r"si(?:\b|,)", text) and not _NEGATED.search(text):
                    ref.status.add("observado")
                    ref.spans.append((turn,literal))
                if re.match(r"(?:no|tal vez|quizas?)\b", text):
                    state = _observation_state(text)
                    ref.status.add(state)
                    ref.spans.append((turn, literal))
            else:
                state = _observation_state(text)
                ref.add_property(target.property, "respondido" if state == "observado" else state, literal, turn,
                                 literal if state == "observado" else None)
                # La respuesta a una forma puede aportar además la orientación del mismo objeto.
                if target.property == 'forma' and (orientation := re.search(
                        r'\b(apaisad[oa]s?|horizontal(?:es)?|vertical(?:es)?)\b', text.split(',', 1)[0])):
                    ref.add_property('disposición', state, literal, turn, orientation[0])
        return tuple(dict.fromkeys(affirmed_in_clause))

    def _confirmed_qualifier(self, referent, qualifier):
        if not qualifier or qualifier in referent.qualifiers or _OBSERVER_LOCATION.fullmatch(qualifier):
            return True
        owner = _OWNER.fullmatch(qualifier)
        return owner is not None and _NOUN_INDEX[owner["noun"]][0] in referent.containers

    def _repeats_with_observed_qualifier(self, text):
        for literal in self.literals:
            base = literal.removesuffix("?")
            if not text.startswith(base + " ") or not (last := _FINAL_NOMINAL.search(base)):
                continue
            qualifier = text[len(base):-1].strip()
            if not qualifier or _NOMINAL_END.search(qualifier):
                continue
            entity = _NOUN_INDEX[last["noun"]][0]
            ref = self.entities.get(entity)
            if ref and ref.confirmed and len(self.instances.get(entity, ())) == 1:
                fragment = re.compile(rf"\b{re.escape(last['noun'] + ' ' + qualifier)}\b")
                if any(fragment.search(normalize(evidence)) for _, evidence in ref.spans):
                    return True
        return False

    def _confirmed_instances(self, entity):
        return [row for row in self.instances.get(entity, ())
                if any(obs['status'] == 'observado' for obs in row['observations'])
                and not any(obs['status'] == 'negado' for obs in row['observations'])]

    def premise_check(self, question):
        """Devuelve un veto demostrable o evidencia positiva de un alcance acotado."""
        text = normalize(question).strip('¿?')
        if _QUESTIONER_VIEW.search(_QUOTED_TEXT.sub("", text)):
            return 'P', None
        if _ACCESS.search(text) or not _EXTERIOR_VIEW.search(text) and (
                _INTERIOR_ATTRIBUTE.search(text) or _ENCLOSED_VIEW.search(text)):
            return 'H', None
        if self.corrected:
            return None, None
        # Un espacio compuesto no ofrece por sí mismo una superficie de color
        # inequívoca. Un punto acotado o un pavimento tienen otro referente.
        attribute = parse_question(question)
        if (attribute and attribute.property in {"color", "material"}
                and attribute.entity.split(":")[0] in _COMPOSITE_PLACES):
            ref = self.entities.get(attribute.entity)
            if ref and attribute.property in ref.properties:
                return None, None  # Se mantiene el veto de novedad ya documentado.
            return 'G', None
        if attribute and attribute.property == "color" and not _compatible(attribute.entity, "color"):
            return 'G', None
        if attribute and attribute.property in {"color", "material"} and " predomina" in text:
            if attribute.entity in _AREA_SURFACES - {"pavimento", "calzada", "acera"}:
                return 'G', None
        if described := _DESCRIBE_SCOPE.fullmatch(text):
            subject = _match_entity(described[1])
            if subject and subject[0] in _AREA_SURFACES - _SUPPORTED["material"]:
                return 'G', None
        if self._lateral_as_origin(text):
            return 'P', None
        if other := _OTHER.search(text):
            entity = _NOUN_INDEX.get(other['head'], (other['head'],))[0]
            if not any(row['descriptor'] == other['order'] for row in self._confirmed_instances(entity)):
                return 'P', None
            return None, None
        kind = _KIND_SCOPE.fullmatch(text)
        if kind:
            entity = _NOUN_INDEX.get(kind['head'], (kind['head'],))[0]
            scope = kind['scope']
            if self._unsupported_location(entity, scope):
                return 'P', None
            # La locución identifica el hito con independencia del verbo de percepción.
            relation = next((relative for word in re.finditer(r'\S+', scope)
                             if (relative := _relative_tail(scope[word.start():]))), None)
            if relation:
                _, _, landmark = relation
                target = _nominal(landmark)
                if (target and target[0] == entity and (kind['head'] in _NOUN_INDEX or entity in self.instances)
                        and len(self._confirmed_instances(entity)) < 2):
                    return 'P', None
            if distant := re.search(r'\bmas alla de (.+)$', re.sub(r'\bdel\b', 'de el', scope)):
                evidence = self._distal_scope(entity, distant[1])
                if evidence:
                    return None, evidence
        parsed = parse_question(question)
        # El complemento de lugar también es una premisa cuando se pide
        # un atributo o una descripción. Se mantiene la pregunta neutral de presencia.
        if parsed and parsed.property in _FORMS and parsed.qualifier:
            if self._transferred_modifier(parsed.entity, parsed.qualifier):
                return 'P', None
        elif description := _DESCRIBE_SCOPE.fullmatch(text):
            target = _match_entity(description[1])
            if target and self._transferred_modifier(*target):
                return 'P', None
        if parsed and parsed.property not in {'presencia', 'cantidad', 'tipo'} and not parsed.qualifier:
            if _FINAL_NOMINAL.search(text) and parsed.entity not in self.entities:
                # El atributo de un objeto definido presupone su presencia.
                return 'P', None
            if len(self._confirmed_instances(parsed.entity)) > 1:
                return 'G', None
        return None, None

    def _lateral_as_origin(self, text):
        verb = r"(?:sale[n]?|parte[n]?|nace[n]?|arranca[n]?)"
        head, landmark = r"(?P<head>[a-z]+)", r"(?P<anchor>[a-z]+)"
        origin = re.search(rf"\b{head} que {verb} (?:de(?:sde)? (?:la |el |los |las )?|del ){landmark}\b", text)
        if not origin:
            return False
        def arguments(match):
            return tuple(_NOUN_INDEX.get(match[k], (match[k],))[0] for k in ("head", "anchor"))
        expected = arguments(origin)
        clauses = [normalize(clause) for block in (self.original, *(row["answer"] for row in self.turns if row.get("answer")))
                   for clause in _BOUNDARY.split(block)]
        lateral, from_anchor = False, False
        for clause in clauses:
            # Conservar los argumentos y el orden del verbo. Estar junto al hito no fija el origen.
            side = re.search(rf"\b(?:a la (?:izquierda|derecha) de(?:l)?|junto a(?:l)?|al lado de(?:l)?) "
                             rf"(?:la |el |los |las )?{landmark},? {verb} "
                             rf"(?:un[ao]?s?|el|la|los|las) {head}\b", clause)
            stated = re.search(rf"\b{head}(?: que)? {verb} (?:desde |de |del )"
                               rf"(?:la |el |los |las )?{landmark}\b", clause)
            if side and arguments(side) == expected:
                lateral = True
            if stated and arguments(stated) == expected:
                from_anchor = True
        return lateral and not from_anchor

    def _transferred_modifier(self, entity, qualifier):
        # En «la fachada del edificio junto a ...» el hito podría
        # modificar al poseedor o a la parte. Se buscan ambos respaldos.
        subjects = [entity]
        owner = re.match(r"(?:del|de (?:la|los|las)) (.+)", qualifier)
        if owner and (target := _match_entity(owner[1])):
            subjects.append(target[0])
            qualifier = target[1]
        location = _POSITION_MODIFIER.sub("", qualifier, count=1)
        if not location or not _relative_tail(location):
            return False
        return all(self._unsupported_location(subject, location, modifier=True) for subject in subjects)

    def _unsupported_location(self, entity, scope, *, modifier=False):
        """Comprueba la ubicación presupuesta al identificar al sujeto de la consulta."""
        situated = re.match(r"(?:se (?:encuentra|encuentran|halla|hallan)|"
                            r"(?:esta|estan)(?: presentes?| situad[oa]s?| ubicad[oa]s?)?|"
                            r"queda[n]?) (.+)$", scope)
        located = situated or _TYPE_LOCATIVE.fullmatch(scope)
        if not located and not modifier:
            return False
        # Cada hito anidado es una premisa adicional, no un sustituto del primer hito.
        location = re.split(r"\s+(?=mas alla de\b|(?:situad[oa]|ubicad[oa])\b)", scope if modifier else located[1], maxsplit=1)[0]
        tail = _relative_tail(location)
        if not tail:
            return False
        kind, frame, landmark = tail
        destination = self._instance(landmark)
        if destination and any(edge.status == "observado" for subject in self._confirmed_instances(entity)
                               for edge in self._matching_relations((subject['id'], destination, kind, frame))):
            return False
        if situated is None:
            # Solo intervenir con una relación concreta y un hito resuelto.
            # El encuadre general en una zona no identifica al sujeto.
            if not destination or destination.startswith("@") or kind in {"at", "inside", "around", "between"}:
                return False
            reverse = kind if kind in _SYMMETRIC else _INVERSE.get(kind)
            if not any(edge.status == "observado" and edge.frame == frame and (
                    (edge.target == destination and edge.relation == kind) or
                    (edge.source == destination and edge.relation == reverse)) for edge in self.relations):
                return False
        # Buscar también una atribución literal que el índice parcial no haya resuelto.
        noun = _nominal(landmark)
        if not noun:
            return False
        for statement in (self.original, *(row.get('answer') or '' for row in self.turns)):
            for clause in _BOUNDARY.split(statement):
                parts = _spatial_parts(normalize(clause))
                if parts and parts[1:3] == (kind, frame) and parts[-1] == "observado":
                    left, right = _nominal(parts[0]), _nominal(parts[3])
                    if left and right and left[0] == entity and right[0] == noun[0] and right[2] == noun[2]:
                        return False
        return True

    def _distal_scope(self, entity, landmark):
        """Encuadre exterior coherente con un plano cercano y otro explícitamente más lejano."""
        destination = _nominal(landmark)
        if not destination:
            return None
        subjects, landmarks = self._confirmed_instances(entity), self._confirmed_instances(destination[0])
        if len(subjects) != 1 or len(landmarks) != 1 or subjects[0]['id'] == landmarks[0]['id']:
            return None
        subject, anchor = subjects[0], landmarks[0]
        noun = re.escape(normalize(subject['label'].split()[0]))
        for obs in subject['observations']:
            if obs['status'] != 'observado' or not re.search(rf'\b{noun} mas (?:lejos|alla|al fondo)\b', normalize(obs['literal'])):
                continue
            for edge in self.relations:
                if (edge.source == anchor['id'] and edge.relation == 'around' and edge.status == 'observado'
                        and edge.turn >= obs['turn']):
                    return {"property": "tipo", "entity": subject['id'], "landmark": anchor['id'],
                            "evidence": [obs, {**vars(edge), "provenance": edge.provenance}]}
        return None

    def generative_check(self, question, *, bounded_open=False, premise_control=False):
        """Interviene ante un defecto demostrable. La cobertura restante corresponde al revisor."""
        text = normalize(question)
        parsed = parse_question(question)
        if text in self.literals or any(_intent_key(text) == _intent_key(prior) for prior in self.literals):
            return parsed, "nonredundant"
        if premise_control and (code := self.premise_check(question)[0]):
            return parsed, {"P": "grounded_options_or_neutral", "G": "grounded_options_or_neutral",
                            "H": "physical_environment"}[code]
        canonical = _DEICTIC_END.sub("?", text)
        if any(canonical == _DEICTIC_END.sub("?", literal) for literal in self.literals):
            return parsed, "nonredundant"
        content = text.strip("¿?")
        if opener := _OPEN_LOCATION.match(content):
            topic = content[opener.end():].strip()
            if not topic or _GENERIC_AREA.match(topic):
                # Un lugar acotado de un objeto confirmado puede identificar un dato visible.
                scope = _relative_tail(topic)
                supported_scopes = {"center_of", "above", "below"}
                if bounded_open:
                    supported_scopes.update({"inside", "behind", "in_front_of", "opposite_side"})
                if not scope or scope[0] not in supported_scopes:
                    return parsed, "incomplete_question"
                kind, frame, landmark = scope
                target = self._instance(landmark)
                if target and not self.corrected and any(
                        edge.target == target and edge.relation == kind and edge.frame == frame
                        and edge.status in {"observado", "no_observable", "desconocido"} for edge in self.relations):
                    return parsed, "nonredundant"
        if self.corrected:
            return parsed, None
        if self._repeats_with_observed_qualifier(text):
            return parsed, "nonredundant"
        if parts := _spatial_parts(text, question=True):
            edges = [_spatial_parts(normalize(row["literal"]), question=True) for row in self.history]
            fact = self._resolve_spatial(parts)
            if parts in edges or fact and (any(row.status != "incierto" for row in self._matching_relations(fact)) or any(
                    edge and self._resolve_spatial(edge) == fact for edge in edges)):
                return parsed, "nonredundant"
        if parsed is None:
            return None, None
        entity, prop = parsed.entity, parsed.property
        if prop == "presencia":
            if parsed.additional:
                if any((old := row['target']) and old.additional and old.entity == entity for row in self.history):
                    return parsed, 'nonredundant'
                return parsed, None
            base = entity.split(":")[0]
            if any((ref := self.entities.get(key)) and ref.status.intersection(
                    {"observado", "negado", "no_observable", "desconocido"})
                    or (key, prop) in self.asked for key in (base, base + ":plural")):
                return parsed, "nonredundant"
            return parsed, None
        ref = self.entities.get(entity)
        anchored = not parsed.qualifier or ref and self._confirmed_qualifier(ref, parsed.qualifier)
        spatial_identity = None
        if ref and (tail := _relative_tail(parsed.qualifier)):
            kind, frame, destination = tail
            resolved_target = self._instance(destination)
            sources = [row["id"] for row in self.instances.get(entity, ()) if row["id"] != resolved_target]
            if resolved_target and sources:
                facts = [(source, resolved_target, kind, frame) for source in sources]
                supported = [fact[0] for fact in facts if any(
                    edge.status == "observado" for edge in self._matching_relations(fact))]
                if len(supported) == 1:
                    spatial_identity, = supported
                    anchored = True
                if len(facts) == 1:
                    fact, = facts
                    opposite = self._matching_relations((*fact[:2], _INVERSE.get(kind), frame))
                    if (any(row.status == "negado" for row in self._matching_relations(fact))
                            or any(row.status == "observado" for row in opposite)):
                        return parsed, "grounded_options_or_neutral"
        if ref and not anchored:
            owner = _OWNER.fullmatch(parsed.qualifier)
            if owner and ref.containers and _NOUN_INDEX[owner["noun"]][0] not in ref.containers:
                return parsed, "grounded_options_or_neutral"
        if ref and "negado" in ref.status and "observado" not in ref.status:
            return parsed, "grounded_options_or_neutral"
        if ref and "ambiguo" in ref.status and parsed.qualifier:
            resolved = spatial_identity or self._instance(f"{ref.article} {ref.noun} {parsed.qualifier}")
            if resolved and any(row["entity"] == resolved and row["property"] == prop and
                                row["status"] in {"observado", "respondido", "no_observable", "desconocido"}
                                for row in ref.property_observations):
                return parsed, "nonredundant"
        if ref and "ambiguo" not in ref.status and anchored:
            known = {state for state, _ in ref.properties.get(prop, ())}
            asked = any((old := row["target"]) and old.entity == entity and old.property == prop
                        and (old.qualifier == parsed.qualifier or self._confirmed_qualifier(ref, old.qualifier))
                        for row in self.history)
            if asked or known.intersection({"observado", "respondido", "no_observable", "desconocido"}):
                return parsed, "nonredundant"
            if prop == "disposición" and ':' not in entity and not parsed.qualifier:
                # La disposición genérica de un solo objeto incluye su emplazamiento.
                instances = self._confirmed_instances(entity)
                if len(instances) == 1 and any(edge.source == instances[0]['id']
                        and edge.relation in {'at', 'above', 'below', 'between', 'inside', 'on'}
                        and edge.status == 'observado' for edge in self.relations):
                    return parsed, "nonredundant"
        return parsed, None

    def scoped_type_evidence(self, question):
        """Ancla el tipo de un objeto visible o el firme de un espacio transitable."""
        if self.corrected or self.generative_check(question, bounded_open=True, premise_control=True)[1]:
            return None
        asked = _KIND_SCOPE.fullmatch(normalize(question).strip('¿?'))
        if not asked or asked['head'] not in _NOUN_INDEX:
            return None
        scope = _TYPE_LOCATIVE.fullmatch(asked['scope'])
        if not scope:
            return None
        entity = _NOUN_INDEX[asked['head']][0]
        # Admite un ámbito principal y, si figura, un único hito de proximidad.
        text = scope[1]
        if extra := re.fullmatch(r'(.+?) (en|cerca de) (el|la|los|las) (\w+)', text):
            parts = (text[:extra.end(1)], ' '.join(extra.groups()[1:]))
        else:
            parts = (text,)
        bounds = [_relative_tail(part) for part in parts]
        if not all(bounds):
            return None
        landmarks = []
        for kind, frame, phrase in bounds:
            nominal = _nominal(phrase)
            ident = self._instance(phrase)
            if not nominal or not ident:
                return None
            landmark = next((row for row in self._confirmed_instances(nominal[0]) if row['id'] == ident), None)
            if not landmark:
                return None
            landmarks.append((kind, frame, landmark))
        if len(landmarks) > 1:
            first, second = (row[2] for row in landmarks)
            if not self._related_scene_landmarks(first, second):
                return None
        if entity == "pavimento" and landmarks[0][0] == "at" and landmarks[0][2]['class'] in _AREA_SURFACES:
            ref = self.entities.get(entity)
            if ref and (ref.status.intersection({'negado', 'no_observable', 'incierto'}) or ref.properties):
                return None
            return {"property": "tipo", "entity": entity, "landmark": landmarks[0][2]['id'],
                    "evidence": [obs for _, _, row in landmarks for obs in row['observations']
                                 if obs['status'] == 'observado'], "surface": True}
        subjects = self._confirmed_instances(entity)
        if len(subjects) != 1:
            return None
        subject, = subjects
        kind, frame, landmark = landmarks[0]
        facts = list(self._matching_relations((subject['id'], landmark['id'], kind, frame)))
        if any(fact.status in {'negado', 'no_observable'} for fact in facts) or any(
                fact.status == 'observado' for fact in self._matching_relations(
                    (subject['id'], landmark['id'], _INVERSE.get(kind), frame))):
            return None
        support = [vars(fact) for fact in facts if fact.status == 'observado']
        if not support and kind in {'behind', 'in_front_of'}:
            # «Hay X e Y detrás» permite usar X como hito cuando es el único previo en esa coordinación.
            directions = {'behind': 'detras', 'in_front_of': 'delante'}
            for obs in subject['observations']:
                clause = normalize(obs['literal'])
                label = r' '.join(map(re.escape, subject['label'].split()))
                anchor = r' '.join(map(re.escape, landmark['label'].split()))
                pattern = rf'\b{anchor}\b(?:(?!\by\b).)*\by (?:los |las |unos |unas )?{label} {directions[kind]}$'
                if obs['status'] == 'observado' and re.search(pattern, clause) and any(
                        item['turn'] == obs['turn'] and item['literal'] == obs['literal']
                        for item in landmark['observations'] if item['status'] == 'observado'):
                    support.append(obs)
        if not support:
            return None
        return {"property": "tipo", "entity": subject['id'], "landmark": landmark['id'], "evidence": support}

    def _related_scene_landmarks(self, first, second):
        def clauses(row):
            return {(obs['turn'], obs['literal']) for obs in row['observations'] if obs['status'] == 'observado'}

        left, right = clauses(first), clauses(second)
        if left & right:
            return True
        for entity in self.instances:
            for row in self._confirmed_instances(entity):
                if row['id'] not in {first['id'], second['id']}:
                    shared = clauses(row)
                    if shared & left and shared & right:
                        return True
        return False

    def prompt_notes(self):
        """Resume hechos con argumentos resueltos, sin inventar pares de preguntas."""
        if self.corrected:
            return ""
        return " / ".join(dict.fromkeys(edge.literal for edge in self.relations[-6:]))

    def prompt_context(self):
        """Índice breve de evidencia explícita; la cobertura del registro es parcial."""
        if self.corrected:
            return ""
        fields = []
        for ref in self.entities.values():
            if not ref.status or "ambiguo" in ref.status:
                continue
            reference_states = [state.replace("_", " ") for state in sorted(ref.status)]
            properties = {}
            for row in ref.property_observations:
                state = {"observado": "descrito", "respondido": "respondido", "negado": "negado",
                         "incierto": "incierto", "desconocido": "pendiente según el testigo",
                         "no_observable": "no distinguible"}.get(row["status"])
                if state:
                    properties.setdefault(row["property"], set()).add(state)
            details = [f"{prop} {' o '.join(sorted(states))}" for prop, states in properties.items()]
            fields.append(f"{ref.article} {ref.noun} ({', '.join([*reference_states, *details])})")
        # Los turnos completos siguen presentes. Los fragmentos conservan su marco literal.
        lines = []
        if fields:
            lines.append("Referentes y datos tratados: " + "; ".join(fields[:6]) + ".")
        relations = list(dict.fromkeys(edge.literal for edge in self.relations if len(edge.literal) <= 100))
        if relations:
            lines.append("Ubicación según el testigo: " + " / ".join(relations[-2:]))
        return "\n".join(lines)

    def exploration_notes(self):
        """Devuelve conceptos del relato con propiedades orientativas y relaciones pendientes."""
        if self.corrected:
            return ''
        lines = []
        for entity, ref in self.entities.items():
            for instance in self._confirmed_instances(entity):
                observed = {row['property'] for row in ref.property_observations
                            if row['entity'] == instance['id'] or row['entity'] is None and ref.confirmed}
                treated = observed | {prop for key, prop in self.asked if key == entity}
                pending = [prop for prop in (*_FORMS, 'cantidad', 'tipo')
                           if prop not in treated and _compatible(entity, prop)][:4]
                fragment = next(obs['literal'] for obs in instance['observations'] if obs['status'] == 'observado')
                lines.append(f"- {ref.article} {instance['label']} — «{fragment}». "
                             f"Datos tratados: {', '.join(sorted(treated)) or 'sin atributos registrados'}. "
                             f"Rasgos posibles: {', '.join(pending) or 'otro rasgo visible'}.")
        lines = lines[:8]
        for relation in self.relations[-6:]:
            state = {'observado':'ya descrita', 'negado':'negada', 'incierto':'por aclarar',
                     'desconocido':'ya consultada', 'no_observable':'no visible'}.get(relation.status)
            if state:
                lines.append(f"- Relación {state} ({relation.frame}): «{relation.literal}».")
        return '\n'.join(lines)

    def spatial_evidence(self, literal):
        parts = _spatial_parts(normalize(literal), question=True)
        fact = self._resolve_spatial(parts) if parts else None
        return [{**vars(row), "provenance": row.provenance, "polarity": row.polarity, "certainty": row.certainty}
                for row in self._matching_relations(fact)] if fact else []

    def check(self, question):
        parsed = parse_question(question)
        if normalize(question) in self.literals:
            return None, "nonredundant"
        if parsed is None:
            return None, "incomplete_question" if _OPEN_LOCATION.match(normalize(question).lstrip("¿")) else "grounded_options_or_neutral"
        entity, prop = parsed.entity, parsed.property
        referent = self.entities.get(entity)
        if (entity, prop) in self.asked or referent and prop in referent.properties:
            return parsed, "nonredundant"
        if prop == "presencia":
            root = entity.split(":")[0]
            alternatives = (root, root + ":plural")
            if any(name in self.entities or (name, "presencia") in self.asked for name in alternatives):
                return parsed, "nonredundant"
            return parsed, None if normalize(root) in _FIXED else "physical_environment"
        if (self.corrected or not referent or not referent.confirmed or not _compatible(entity,prop)
                or not self._confirmed_qualifier(referent, parsed.qualifier)):
            return parsed, "grounded_options_or_neutral"
        return parsed, None

    def choices(self, *, reserve=False):
        questions = {}
        for entity, ref in self.entities.items():
            plural = ":" in entity
            # Primero se reservan dimensiones elementales. El respaldo abarca también cantidad y altura.
            for prop in ("color", "material", "forma", "anchura", "disposición", "plantas", "altura", "cantidad"):
                if not reserve and prop == "altura":
                    continue
                subject = f"{ref.article} {ref.noun}"
                if prop=="disposición":
                    verb = ("están dispuestas" if plural else "está dispuesta") if ref.article in {"la","las"} else ("están dispuestos" if plural else "está dispuesto")
                    literal = f"¿Cómo {verb} {subject}?"
                elif prop=="cantidad":
                    literal=f"¿Cuántas {ref.noun} ves?" if ref.article=="las" else f"¿Cuántos {ref.noun} ves?"
                else:
                    _, opening, singular, plural_verb = _FORMS[prop]
                    literal=f"{opening} {plural_verb if plural else singular} {subject}?"
                parsed, issue=self.check(literal)
                if not issue:
                    _, issue = self.generative_check(literal, bounded_open=True, premise_control=True)
                if not issue and parsed.entity == entity:
                    questions[f"{entity}|{prop}"]=literal
        return dict(list(questions.items())[:16])

    def evidence(self, question):
        ref = self.entities.get(question.entity) if question else None
        return {"entity":question.entity if question else None, "property":question.property if question else None,
                "evidence":[{"turn":i,"literal":literal} for i,literal in ref.spans] if ref else [],
                "known_properties":sorted(ref.properties) if ref else [], "status":sorted(ref.status) if ref else [],
                "property_observations":ref.property_observations if ref else [],
                "confirmed_containers":sorted(ref.containers) if ref else []}


def confirmed_attribute_premise(request, *, allow_scoped=False):
    """Acredita exclusivamente una entidad ya observada bajo una pregunta sin nueva premisa."""
    ledger = ObservationLedger(request["description"], request["turns"])
    question, issue = ledger.check(request["question"])
    if issue or question is None or (question.qualifier and not allow_scoped) or question.property not in {
        "color", "material", "forma", "anchura", "altura", "disposición", "plantas", "cantidad", "iluminación"
    }:
        return None
    if question.property == "iluminación":
        # El aspecto lumínico se ve desde fuera. No permite asumir luminarias
        # ni usar este cotejo para rescatar una pregunta con premisas extra.
        if (question.qualifier or len(ledger._confirmed_instances(question.entity)) != 1
                or ledger.generative_check(request["question"], premise_control=True)[1]):
            return None
    evidence = ledger.evidence(question)
    if not evidence["evidence"] or evidence["status"] != ["observado"]:
        return None
    return evidence


def _initial_dimension_premise(ledger, literal):
    """Prueba el calificador con la observación literal, sin inferir la respuesta."""
    if ledger.corrected:
        return None
    q, issue = ledger.generative_check(literal, bounded_open=True, premise_control=True)
    if issue or not q or q.additional or ":" in q.entity or q.property not in {"plantas", "material", "color", "forma"}:
        return None
    # Una abstención total sobre otro referente no incorpora datos. Si el
    # turno aporta una observación, mezcla sujetos o contiene aclaraciones,
    # la premisa se deja al revisor sin esta corrección.
    for turn in ledger.turns:
        previous = parse_question(turn["question"])
        answer = normalize(turn["answer"]).removesuffix(".")
        if (not previous or previous.additional or previous.qualifier or turn.get("clarifications")
                or previous.entity.split(":")[0] == q.entity
                or not (_UNKNOWN.fullmatch(answer) or _UNOBSERVABLE.fullmatch(answer.removesuffix(" ese detalle")))):
            return None
    match = re.fullmatch(r"((?:alt|baj|anch|estrech)[oa])(?: enfrente)?", q.qualifier)
    if not match:
        return None
    ref = ledger.entities.get(q.entity)
    if (not ref or not ref.confirmed or ref.status != {"observado"} or len(ref.spans) != 1
            or len(ledger.instances.get(q.entity, ())) != 1 or len(ledger._confirmed_instances(q.entity)) != 1
            or q.entity + ":plural" in ledger.entities):
        return None
    target = normalize(ref.noun) + " " + q.qualifier
    if not normalize(literal).endswith(" " + ref.article + " " + target + "?"):
        return None
    # Eliminar el calificador solo para volver a comprobar la identidad, la
    # compatibilidad y la novedad. Nunca se cambia la pregunta del testigo.
    base = normalize(literal).removesuffix(" " + q.qualifier + "?") + "?"
    unqualified, error = ledger.check(base)
    if error or unqualified != Question(q.entity, q.property):
        return None
    turn, quote = ref.spans[0]
    dimension = "altura" if match[1].startswith(("alt", "baj")) else "anchura"
    if (turn != 0 or ("observado", quote) not in ref.properties.get(dimension, ())
            or not any(row["entity"] == ledger.instances[q.entity][0]["id"]
                       and row["property"] == dimension and row["status"] == "observado"
                       and normalize(row["value"]) == match[1] and row["literal"] == quote
                       and row["provenance"] == "description" for row in ref.property_observations)):
        return None
    text = normalize(ledger.original)
    # Solo afirmaciones exteriores simples. Una segunda cláusula, una
    # atribución indirecta o un punto de referencia diferente conservan P.
    location = (r"(?:(?:estoy|me encuentro) (?:junto a|ante|frente a|en) (?:un|una|el|la) "
                r"(?:cruce(?: de calles)?|parque|calle|plaza|paseo|avenida|rotonda)\. )?")
    if (not re.fullmatch(location + re.escape(normalize(quote)) + r"\.?", text)
            or _MARKERS[q.property].search(text)):
        return None
    article, ending = ("un", "o") if ref.article == "el" else ("una", "a")
    if not match[1].endswith(ending):
        return None
    prefix = re.fullmatch(r"(?:veo|hay|observo) (?:(.+) y )?" + article + " " + re.escape(target), normalize(quote))
    if not prefix:
        return None
    # Cada miembro previo debe ser un grupo nominal plural observable.
    if prefix[1]:
        for part in prefix[1].split(", "):
            member = re.fullmatch(r"(?:(?:varios|varias|unos|unas|dos|tres|cuatro) )?([a-z]+)"
                                  r"(?: de (?:cebra|peatones|trafico|luz))?"
                                  r"(?: en (?:las aceras|la acera|la calle|la plaza|el parque|el paseo))?", part)
            if not member or member[1] not in _NOUN_INDEX or ":" not in _NOUN_INDEX[member[1]][0]:
                return None
    return {**ledger.evidence(q), "confirmed_modifier": q.qualifier, "dimension": dimension}


def literal_review_correction(request, code, *, spatial=False, premise_control=False, exterior_evidence=False):
    """Arbitra códigos incompatibles con un atributo físico simple ya anclado."""
    if premise_control:
        ledger = ObservationLedger(request['description'], request['turns'])
        veto, evidence = ledger.premise_check(request['question'])
        if veto:
            return None
        if spatial and exterior_evidence and code == "P":
            if cited := _initial_dimension_premise(ledger, request["question"]):
                return cited
        if code in {'P', 'G'} and evidence:
            return evidence
        if exterior_evidence and code == 'P' and (scoped := ledger.scoped_type_evidence(request['question'])):
            return scoped
        q = parse_question(request['question'])
        if code == 'P' and q and q.additional and ledger.generative_check(request['question'])[1] is None:
            return {'property': 'presencia', 'entity': q.entity, 'evidence': [], 'neutral': True}
    if code != "P" and not (spatial and code == "F"):
        return None
    return confirmed_attribute_premise(request, allow_scoped=spatial)


def uses_guided_exploration(recovery):
    return recovery.get('retry') == 'semantic' and not recovery.get('contingency')


INTENT_DIMENSIONS = ("color", "material", "forma", "cantidad", "altura", "anchura", "tipo",
                     "disposición", "posición", "presencia", "texto", "plantas", "otro rasgo")
INTENT_PREFIX = "<think>Foco: "


def intent_ledger(request):
    context = request.get("iterative_context")
    if context is not None:
        return ObservationLedger(context["original"], context["turns"])
    return ObservationLedger(request["history"]["native_text"].removeprefix("Witness: "))


def intent_labels(ledger):
    # Las etiquetas limitan los metadatos. La opción abierta conserva referentes fuera del índice.
    labels = [row['label'] for entity in ledger.instances for row in ledger._confirmed_instances(entity)
              if re.fullmatch(r"[\w -]{1,48}", row['label'])]
    return tuple(dict.fromkeys([*labels[:16], "entorno"]))


def intent_headers(request):
    return [label + " | " + prop for label in intent_labels(intent_ledger(request))
            for prop in INTENT_DIMENSIONS]


def effective_dimension(question):
    parsed = parse_question(question)
    if parsed:
        return parsed.property
    content = normalize(question).strip("¿?")
    if _KIND_SCOPE.fullmatch(content):
        return "tipo"
    if re.match(r"(?:donde|en que (?:lado|posicion|lugar)|a que lado)\b", content):
        return "posición"
    if re.match(r"(?:hay|ves|observas|se ve) (?:algun[oa]?|un[oa]?)\b", content):
        return "presencia"
    if re.match(r"(?:cuantos|cuantas)\b", content):
        return "cantidad"
    for prop in ("color", "material", "forma", "altura", "anchura"):
        if re.search(rf"\b(?:que|el|la|su) {prop}\b", content):
            return prop
    return None


def check_native_intent(raw, question, ledger):
    """Proyecta exclusivamente un par nominal cerrado, ligado a la salida nativa verificada."""
    header = re.match(r"\s*<think>Foco: ([\w -]{1,48}) \| ([\w ]{1,20})</think>", raw)
    if not header or header[1] not in intent_labels(ledger) or header[2] not in INTENT_DIMENSIONS:
        return None, "invalid_output"
    label, dimension = header.groups()
    declared = {"referent": label, "target_property": dimension}
    actual = effective_dimension(question)
    if actual and dimension != "otro rasgo" and actual != dimension:
        return declared, "grounded_options_or_neutral"
    if label != "entorno":
        head, *descriptor = normalize(label).split()
        entity = _NOUN_INDEX.get(head, (head,))[0]
        parsed = parse_question(question)
        nouns = {_NOUN_INDEX[m["noun"]][0] for m in _MENTION.finditer(normalize(question))}
        surface = normalize(question)
        if parsed and parsed.entity != entity or (
                entity not in nouns and not re.search(rf"\b{re.escape(head)}\b", surface)):
            return declared, "grounded_options_or_neutral"
        if descriptor and not all(re.search(rf"\b{re.escape(word)}\b", surface) for word in descriptor):
            if len(ledger._confirmed_instances(entity)) > 1:
                return declared, "grounded_options_or_neutral"
    return declared, None


def rejection_feedback(ledger, question, issue):
    parsed = parse_question(question)
    if parsed and (ref := ledger.entities.get(parsed.entity)):
        observations = [row['literal'] for row in ref.property_observations if row['property'] == parsed.property]
        anchors = observations or [literal for _, literal in ref.spans]
        if anchors:
            return (f"Revisa {parsed.property} de {ref.article} {ref.noun} frente a «{anchors[-1]}». "
                    "Cambia de dato si ya está resuelto. Si falta un vínculo, comprueba su existencia.")
    if issue == "grounded_options_or_neutral":
        return ("La ubicación y cada complemento deben corresponder al sujeto de la pregunta. "
                "Comprueba la relación de forma neutral o elige otro rasgo del referente descrito.")
    return ""


def open_observer_prompt(native, request, hints, *, semantic_context=False, premise_control=False,
                         guided_exploration=False, structured_intent=False, corrective_feedback=False):
    """Mantiene los turnos literales y deja libre el contenido de la interrogativa."""
    context = request.get("iterative_context")
    original = context["original"] if context else request["history"]["native_text"].removeprefix("Witness: ")
    turns = context["turns"] if context else ()
    recovery = request["question_recovery"]
    ledger = ObservationLedger(original, turns)
    if semantic_context:
        guidance = None
        if guided_exploration and uses_guided_exploration(recovery):
            rejected = [*recovery.get('previous_rejections', ()), recovery.get('rejected_question', '')]
            guidance = ObservationLedger(original, turns, rejected).exploration_notes()
        notes = ledger.prompt_context()
        if structured_intent:
            values = [f"{row['entity']} · {row['property']} {row['value']} ({row['status']})"
                      for ref in ledger.entities.values() for row in ref.property_observations
                      if row['entity'] and row['value'] and row['value'] != row['literal']]
            if values:
                notes += "\n" + "; ".join(dict.fromkeys(values[:8]))
        if (structured_intent or corrective_feedback) and (rejected := recovery.get('rejected_question')):
            notes += "\n" + rejection_feedback(ledger, rejected, recovery.get('review_issue'))
        return semantic_observer_prompt(native, original, turns, notes, recovery, hints,
                                        premise_control=premise_control, guidance=guidance, structured_intent=structured_intent)
    native["messages"][0]["content"] = (
        "Formula una sola pregunta breve y natural en español dentro de <question> y </question>. "
        "Preguntas a la persona que está en el lugar y que puede observar lo que tiene alrededor."
    )
    views = [item for item in native["messages"][1]["content"] if item.get("type") == "image"]
    lines = ["Descripción inicial del testigo:", original]
    for turn in turns:
        lines.extend([f"Pregunta: {turn['question']}", *turn.get("clarifications", ()), f"Testigo: {turn['answer']}"])
    if relations := ledger.prompt_notes():
        lines.append("Relaciones ya descritas por el testigo: " + relations)
    if recovery.get("retry"):
        lines.append("Pide un detalle sencillo que se vea desde allí, como un rasgo de un objeto identificado "
                     "o la presencia de un elemento fijo. Basta una observación que aclare el relato.")
    else:
        lines.append("Propón un detalle visible pendiente que ayude a distinguir los lugares posibles.")
    lines.append("Las fotos solo inspiran la pregunta. Usa el relato para identificar el objeto y su posición. "
                 "Pregunta por un solo dato nuevo. Evita referencias a las fotos, medidas exactas y preguntas generales.")
    if rejected := recovery.get("rejected_question"):
        lines.append("Pregunta descartada en esta ronda: " + rejected)
    if issue := recovery.get("review_issue"):
        lines.extend([hints[issue], "Cambia el dato o el referente de la pregunta."])
    prompt = "\n".join(lines)
    # El runtime lee la primera pieza como texto incluso con un panel visual.
    introduction = [{"type": "text", "text": "Referencias visuales privadas de lugares posibles:\n"}] if views else []
    native["messages"][1]["content"] = [*introduction, *views, {"type": "text", "text": prompt}]
    return prompt


def semantic_observer_prompt(native, original, turns, notes, recovery, hints, *, premise_control=False, guidance=None,
                             structured_intent=False):
    native["messages"][0]["content"] = (
        "Formula una sola pregunta en español y dirígete directamente al testigo presencial. "
        "Entrega la interrogativa completa entre <question> y </question>."
    )
    task = (
        "Busca un detalle fijo, visible y nuevo para el testigo. "
        "Si una diferencia clara entre las vistas puede orientar la pregunta, dale prioridad."
        if not recovery.get("retry") else
        "Pide un detalle sencillo que el testigo pueda observar desde allí. "
        "Una observación nueva que aclare el relato es suficiente."
    )
    task += (
        " Puedes pedir una propiedad, preguntar por un punto concreto de un referente claro "
        "o comprobar si se ve un elemento fijo. Si la presencia o la posición solo se sugiere "
        "en una vista, pregúntala de forma neutral. Menciona el entorno del testigo."
    )
    if premise_control:
        task = task.removesuffix(' Menciona el entorno del testigo.')
        task += (' ' + EXTERIOR_SCOPE + ' Usa la posición del testigo al dirigirte a él, por ejemplo, a tu izquierda. '
                 'Para pedir una propiedad, identifica el referente descrito por el testigo. '
                 'Para explorar otro elemento o una relación sin confirmar, pregunta de forma neutral si se observa.')
    lines = ["\nDialogue History:", f"Testigo: {original}"]
    if structured_intent:
        native["messages"][0]["content"] = (
            "Elige un foco breve como <think>Foco: referente | rasgo</think>. "
            "Luego redacta libremente una sola pregunta en español entre <question> y </question> "
            "que aclare ese foco desde la posición exterior del testigo.")
        task += (" Ejemplos de criterio: farmacia vista → aspecto exterior, no volver a confirmar la farmacia. "
                 "Monumento visto → comprobar si tiene un pedestal antes de pedir su color. "
                 "Un seto cerca de una puerta → no atribuir esa posición a otro objeto. "
                 "Una placa ilegible → forma visible. El relato completo prevalece sobre el índice parcial.")
    for turn in turns:
        lines.extend([f"Pregunta: {turn['question']}", *turn.get("clarifications", ()), f"Testigo: {turn['answer']}"])
    if notes:
        lines.extend(["Índice parcial del relato:", notes])
    if rejected := recovery.get("rejected_question"):
        lines.append("Intento rechazado: " + rejected)
    if premise_control and (prior := [literal for literal in recovery.get('previous_rejections', ()) if literal != rejected]):
        lines.extend(['Otros intentos descartados:', *prior])
    if issue := recovery.get("review_issue"):
        lines.append("Para este intento: " + hints[issue])
    if premise_control and recovery.get('retry'):
        lines.append('Cambia la propiedad, la relación o el referente. Formula una pregunta distinta de todas las anteriores.')
    if guidance is not None:
        lines.extend([
            'Redacta tu propia pregunta a partir del relato y de las vistas candidatas. '
            'Puedes explorar cualquier rasgo nuevo observable o precisar una relación. '
            'Los conceptos siguientes son orientativos. Evita los datos ya tratados y los intentos descartados.',
            guidance,
        ])
    lines.append("Pide un solo dato nuevo. Evita referirte a las imágenes o pedir una medida exacta.")
    prompt = "\n".join(lines)
    user = native["messages"][1]
    views = [item for item in user["content"] if item.get("type") == "image"]
    user["content"] = [{"type": "text", "text": task}, *views, {"type": "text", "text": prompt}]
    return prompt


def property_choices(original, turns, rejected, *, reserve=False):
    return ObservationLedger(original, turns, rejected).choices(reserve=reserve)


def native_property_choices(request):
    context = request.get("iterative_context")
    if context is None:
        original, turns = request["history"]["native_text"].removeprefix("Witness: "), ()
    else:
        original, turns = context["original"], context["turns"]
    recovery = request["question_recovery"]
    return property_choices(original, turns, [*recovery.get("previous_rejections", ()),
                                               recovery.get("rejected_question", "")])
