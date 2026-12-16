"""Relaciones espaciales literales compartidas por el diálogo y los verificadores."""
from dataclasses import dataclass
import re
import unicodedata


def normalize(text):
    text = unicodedata.normalize("NFD", text.casefold())
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())




@dataclass(frozen=True)
class SpatialObservation:
    source: str
    target: str
    relation: str
    frame: str
    status: str
    turn: int
    literal: str

    @property
    def provenance(self):
        return "answer" if self.turn else "description"

    @property
    def polarity(self):
        if self.status == "incierto":
            return "negative" if _NEGATIVE_RELATION.search(normalize(self.literal)) else "positive"
        return {"observado": "positive", "negado": "negative"}.get(self.status)

    @property
    def certainty(self):
        return "asserted" if self.status in {"observado", "negado"} else self.status


# region lexicon
# Género, singular, plural y sinónimos que comparten referente cuando son inequívocos.
_NOUNS = (
    ("m", "arco", "arcos"), ("m", "arbusto", "arbustos"), ("m", "árbol", "árboles"),
    ("m", "banco", "bancos"), ("m", "bolardo", "bolardos", "pivote", "pivotes"),
    ("m", "camino", "caminos"), ("m", "sendero", "senderos"), ("m", "cartel", "carteles", "rótulo", "rótulos", "letrero", "letreros"),
    ("m", "edificio", "edificios"), ("m", "escalón", "escalones", "peldaño", "peldaños"),
    ("m", "estanque", "estanques"), ("m", "farol", "faroles"), ("m", "jardín", "jardines"), ("m", "muro", "muros"),
    ("m", "monumento", "monumentos"), ("m", "panel", "paneles"), ("m", "paseo", "paseos"),
    ("m", "paso", "pasos"), ("m", "pedestal", "pedestales"), ("m", "pilar", "pilares"),
    ("m", "portal", "portales"), ("m", "puente", "puentes"), ("m", "quiosco", "quioscos", "kiosco", "kioscos"),
    ("m", "remate", "remates"), ("m", "seto", "setos"), ("m", "tejado", "tejados"),
    ("m", "pavimento", "pavimentos", "suelo", "suelos", "firme", "firmes"),
    ("f", "abertura", "aberturas", "hueco", "huecos"), ("f", "acera", "aceras"),
    ("f", "barandilla", "barandillas"), ("f", "calle", "calles"), ("f", "calzada", "calzadas"),
    ("f", "columna", "columnas"), ("f", "cubierta", "cubiertas"), ("f", "escalera", "escaleras"),
    ("f", "entrada", "entradas", "acceso", "accesos"),
    ("f", "escultura", "esculturas", "estatua", "estatuas"), ("f", "fachada", "fachadas"),
    ("f", "torre", "torres"),
    ("f", "farola", "farolas", "luminaria", "luminarias"), ("f", "figura", "figuras"),
    ("f", "fuente", "fuentes", "surtidor", "surtidores"), ("f", "jardinera", "jardineras"),
    ("f", "palmera", "palmeras"), ("f", "papelera", "papeleras"), ("f", "pared", "paredes"),
    ("f", "plaza", "plazas", "plazoleta", "plazoletas"), ("f", "placa", "placas"),
    ("f", "puerta", "puertas"), ("f", "rampa", "rampas"), ("f", "rama", "ramas"),
    ("f", "reja", "rejas", "verja", "verjas", "valla", "vallas", "cerca", "cercas"),
    ("f", "señal", "señales"), ("f", "ventana", "ventanas"),
)


def make_noun_index():
    index = {}
    for gender, noun, plural, *aliases in _NOUNS:
        for i, spelling in enumerate((noun, plural, *aliases)):
            entity = f"{noun}:plural" if i % 2 else noun
            article = ("los" if gender == "m" else "las") if i % 2 else ("el" if gender == "m" else "la")
            index[normalize(spelling)] = (entity, article, plural if i % 2 else noun)
    return index


_NOUN_INDEX = make_noun_index()
_NOMINAL = "|".join(sorted(_NOUN_INDEX, key=len, reverse=True))
_KNOWN_VALUES = {
    "iluminación": r"ilumin\w*|alumbr\w*|sombread\w*|a la sombra|luz (?:directa|natural|artificial)",
    "color": r"color|tonos?|clar[oa]s?|oscur[oa]s?|roj\w*|gris\w*|blanc\w*|negr\w*|azul(?:es|ad[oa]s?)?|verd\w*|amarill\w*|marron\w*|ocres?|rosad\w*|beige|dorad\w*|crema|anaranjad\w*",
    "material": r"material\w*|hech\w*|piedr\w*|mader\w*|ladrill\w*|cemento|hormigon|metal\w*|hierro|acero|bronce|cristal|vidrio|marmol|granito|adoquin\w*|tierra|ceramic\w*|asfalt\w*|azulej\w*|grava|losas?|baldosas?",
    "forma": r"formas?|redond\w*|oval\w*|circul\w*|triang\w*|rectang\w*|cuadrad\w*|curv\w*|rect[oa]s?|puntiagud\w*|arquead\w*",
    "anchura": r"anch\w*|estrech\w*|ampli[oa]s?|angost\w*",
    "altura": r"alt[oa]s?|baj[oa]s?|elevad\w*|alturas?",
    "disposición": r"aline\w*|hileras?|filas?|grupos?|parejas?|paralel\w*|zigzag|agrup\w*|dispuest\w*|distribu\w*|se cruzan|se entrecruzan|altern\w*|horizont\w*|vertical\w*|apaisad[oa]s?",
    "cantidad": r"\d+(?:[.,]\d+)?|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|once|doce|trece|varios|varias|muchos|muchas|algunos|algunas|al menos|entre|un solo|una sola",
    "plantas": r"(?:\d+|uno|una|dos|tres|cuatro|cinco|seis|varias) (?:plantas|pisos|alturas)",
    "tipo": r"ornament\w*|ecuestre\w*|residencial\w*|peatonal\w*|comercial\w*|en relieve|de medio punto|apuntad\w*|correder\w*|basculant\w*|religios\w*",
}
_MARKERS = {key: re.compile(rf"\b(?:{values})\b") for key, values in _KNOWN_VALUES.items()}
# endregion lexicon


# region negation
_NEGATED = re.compile(r"\b(?:no|ni|sin)\b")
# endregion negation


# region spatial
_UNOBSERVABLE = re.compile(r"\bno (?:(?:lo|la|los|las) )?(?:logro |puedo |se puede )?(?:ver|veo|distinguir|distingo|distingue|apreciar|aprecio|leer|leo)\b|\bno se ve\b")
_UNKNOWN = re.compile(r"\b(?:no (?:lo )?se|no sabria|desconozco|no estoy segur[oa])\b")
_HEDGE = re.compile(r"\b(?:quizas?|parec\w*|creo|puede que|tal vez|supongo|posiblemente)\b")

# Locuciones de relación, independientes del vocabulario de objetos.
_SPATIAL = (
    ("edge_of", r"en el borde de|en el margen de|al borde de", "object"),
    ("adjacent", r"junto a|al lado de|pegad[oa]s? a", "object"),
    ("near", r"cerca de|en las proximidades de", "object"),
    ("far", r"lejos de|alejad[oa]s? de", "object"),
    ("around", r"alrededor de|en torno a", "object"),
    ("between", r"entre", "object"),
    ("center_of", r"en el centro de", "object"),
    ("inside", r"dentro de|en el interior de", "object"),
    ("at", r"en", "object"),
    ("right_of", r"a la derecha de", "viewpoint"),
    ("left_of", r"a la izquierda de", "viewpoint"),
    ("in_front_of", r"delante de|frente a", "viewpoint"),
    ("behind", r"detras de", "viewpoint"),
    ("above", r"(?:por )?encima de|sobre", "object"),
    ("below", r"debajo de|bajo", "object"),
    ("opposite_side", r"al otro lado de", "viewpoint"),
    *((d, rf"al {d} de", "cardinal") for d in ("norte", "sur", "este", "oeste")),
)
_SPATIAL_EDGE = tuple((kind, re.compile(rf"\b(?:{pattern})\b"), frame)
                      for kind, pattern, frame in _SPATIAL)
_SPATIAL_VERB = re.compile(r"\b(?:no )?(?P<verb>esta|estan|queda|quedan|se encuentra|se encuentran|(?:se )?cruza(?:n)?(?: con)?|intersecta(?:n)?(?: con)?|linda(?:n)? con|colinda(?:n)? con|mira(?:n)? hacia|orientad[oa]s? hacia)\b")
_SPATIAL_EGO = re.compile(r"\b(a (?:mi|tu|la) derecha|a (?:mi|tu|la) izquierda|delante(?: de mi)?|detras(?: de mi)?|al fondo)$")
_EGO_KINDS = {"derecha": "right_of", "izquierda": "left_of", "delante": "in_front_of",
              "detras": "behind", "fondo": "background"}
_INVERSE = {"right_of": "left_of", "left_of": "right_of", "behind": "in_front_of", "in_front_of": "behind",
            "above": "below", "below": "above", "norte": "sur", "sur": "norte", "este": "oeste", "oeste": "este"}
_SYMMETRIC = {"adjacent", "near", "far", "intersects"}
_DETERMINER = re.compile(r"^(el|la|los|las|un|una|unos|unas|otro|otra|otros|otras|ambos|ambas|varios|varias|\d+) (.+)$")
_NOMINAL_END = re.compile(r"\b(?:y|o|ni|pero|que|hay|veo|es|son|esta|estan)\b|[,;:!?]")
_NEGATIVE_RELATION = re.compile(r"\bno (?=(?:est[áa]n?|queda|quedan|se encuentra|se encuentran|(?:se )?cruza|intersecta|linda|colinda|mira)\b)")
# endregion spatial


# region parse
def _observation_state(text):
    if _UNOBSERVABLE.search(text):
        return "no_observable"
    if _UNKNOWN.search(text):
        return "desconocido"
    if _HEDGE.search(text):
        return "incierto"
    return "negado" if _NEGATED.search(text) else "observado"


def _nominal(text):
    """Reconoce un argumento explícito en una construcción completa."""
    text = text.strip(" ,")
    if text in {"mi", "ti", "yo"}:
        return "@observer", "", ""
    match = _DETERMINER.fullmatch(text)
    if not match or _NOMINAL_END.search(match[2]) or len(match[2].split()) > 7:
        return None
    article, label = match.groups()
    head = label.split()[0]
    entity = _NOUN_INDEX.get(head, (head,))[0]
    return entity, article, label


def _relative_tail(text):
    text = re.sub(r"\bal (?!lado\b|otro\b|fondo\b|norte\b|sur\b|este\b|oeste\b)", "a el ", text.strip())
    text = re.sub(r"\bdel\b", "de el", text)
    text = re.sub(r"\b(?:ese|este) (?=\w)", "el ", text)
    text = re.sub(r"\b(?:esa|esta) (?=\w)", "la ", text)
    if match := _SPATIAL_EGO.fullmatch(text):
        return _EGO_KINDS[match[1].split()[-1] if " de mi" not in match[1] else match[1].split()[0]], "viewpoint", "@observer"
    for kind, marker, frame in _SPATIAL_EDGE:
        if match := marker.match(text):
            destination = text[match.end():].strip()
            if _nominal(destination):
                return kind, frame, destination
    return None


def _spatial_parts(text, *, question=False):
    """Devuelve argumentos explícitos, sin resolverlos fuera de su cláusula."""
    if question:
        text = text.strip("¿?")
        verb = re.match(r"(?:esta|estan|queda|quedan|se encuentra|se encuentran|(?:se )?cruza(?:n)?|intersecta(?:n)?|linda(?:n)?|mira(?:n)?) ", text)
        if verb:
            rest = text[verb.end():]
            for cut in re.finditer(r" ", rest):
                left, tail = rest[:cut.start()], rest[cut.end():]
                if _nominal(left) and (edge := _relative_tail(tail)):
                    return left, *edge, "observado"
                if _nominal(left) and verb[0].startswith(("se cruza", "cruza", "intersecta", "linda")):
                    destination = tail.removeprefix("con ")
                    if _nominal(destination):
                        return left, "adjacent" if verb[0].startswith("linda") else "intersects", "object", destination, "observado"
                if _nominal(left) and verb[0].startswith("mira") and tail.startswith("hacia "):
                    destination = tail[6:]
                    if destination in {"norte", "sur", "este", "oeste"}:
                        return left, "faces", "cardinal", "@" + destination, "observado"
                    if _nominal(destination):
                        return left, "faces", "object", destination, "observado"
        return None
    state = _observation_state(text)
    predicate = _SPATIAL_VERB.search(text)
    if predicate:
        left, tail = text[:predicate.start()].strip(), text[predicate.end():].strip()
        left = re.sub(r"^(?:quizas?|creo que|tal vez|no se si|no distingo si) ", "", left)
        if _nominal(left):
            verb = predicate["verb"]
            if verb.startswith(("se cruza", "cruza", "intersecta", "linda", "colinda")) and _nominal(tail):
                kind = "adjacent" if verb.startswith(("linda", "colinda")) else "intersects"
                return left, kind, "object", tail, state
            if verb.startswith(("mira", "orientad")) and (_nominal(tail) or tail in {"norte", "sur", "este", "oeste"}):
                frame = "cardinal" if not _nominal(tail) else "object"
                return left, "faces", frame, tail if frame == "object" else "@" + tail, state
            if edge := _relative_tail(tail):
                return left, *edge, state
    # La relación puede preceder a una observación o seguir a lo observado.
    for match in re.finditer(r"\b(?:hay|veo|distingo|observo|se ve|se ven)\b", text):
        prefix, rest = text[:match.start()].strip(" ,"), text[match.end():].strip(" ,")
        if edge := _relative_tail(prefix):
            first = re.split(r"\s+(?:y|e)\s+(?=(?:un[ao]s?|el|la|los|las|varios|varias)\b)", rest)[0]
            if not _nominal(first):
                first = re.split(r"\s+(?:y|e)\s+|,", first, maxsplit=1)[0]
            if first in _NOUN_INDEX and _NOUN_INDEX[first][0].endswith(':plural'):
                first = f"{_NOUN_INDEX[first][1]} {first}"
            if _nominal(first):
                return first, *edge, state
        for cut in re.finditer(r" ", rest):
            left, tail = rest[:cut.start()], rest[cut.end():]
            if _nominal(left) and (edge := _relative_tail(tail)):
                return left, *edge, state
    return None
# endregion parse
