"""Cotejo bilingüe conservador por fragmento y sintagma nominal.

Cada palabra debe tener una lectura cubierta. La reordenación de calificativos
se limita al interior de un sintagma. Relaciones, coordinaciones, modalidad e
inscripciones se comparan en orden y conservan sus argumentos.
"""

from dataclasses import dataclass
from functools import lru_cache
import re

from . import qwen_cartographic_lexicon as lexicon


def fragments(text):
    """Segmentos literales con offsets Unicode, respetando inscripciones entre comillas."""
    start = 0
    close = None
    for i, char in enumerate(text):
        if close:
            if char == close:
                close = None
        elif char in ('«', '“', '"') or (char == "'" and (i == 0 or text[i - 1].isspace())):
            close = {'«': '»', '“': '”'}.get(char, char)
        elif char in '.;!?\n' and (i + 1 == len(text) or text[i + 1].isspace()):
            piece = text[start:i + 1].strip()
            if piece:
                pos = text.index(piece, start, i + 1)
                yield pos, pos + len(piece), piece
            start = i + 1
    piece = text[start:].strip()
    if piece:
        pos = text.index(piece, start)
        yield pos, pos + len(piece), piece


# Vocabulario composicional. Cada entrada designa un operador, una entidad o
# un atributo. Los verbos conservan su fuerza epistémica y las preposiciones
# su dirección. Ninguna regla contiene una descripción ni un identificador de escena.
NOUNS = (
    ("facade", "fachada|fachadas", "facade|facades", "façade|façades"),
    ("railing", "barandilla|barandillas", "railing|railings", "balustrade|balustrades"),
    ("portico", "soportal|soportales", "portico|porticos", "portico|porticoes", "arcade|arcades"),
    ("passage", "pasaje|pasajes", "passage|passages"),
    ("sign", "cartel|carteles", "sign|signs"),
    ("sign", "letrero|letreros", "sign|signs"),
    ("person", "persona|personas", "person|people"),
    ("sidewalk", "acera|aceras", "sidewalk|sidewalks", "pavement|pavements"),
    ("bollard", "bolardo|bolardos", "bollard|bollards"),
    ("line", "línea|líneas", "line|lines"),
    ("stripe", "franja|franjas", "stripe|stripes"),
    ("roadway", "calzada|calzadas", "roadway|roadways", "carriageway|carriageways"),
    ("advertising_poster", "cartel publicitario|carteles publicitarios", "advertising poster|advertising posters"),
    ("business", "establecimiento|establecimientos", "establishment|establishments"),
    ("supermarket", "supermercado|supermercados", "supermarket|supermarkets"),
    ("vehicle", "vehículo|vehículos", "vehicle|vehicles"),
    ("vegetation", "vegetación|", "vegetation|"),
    ("water", "agua|", "water|"), ("fountain_jet", "chorro|chorros", "jet|jets"),
)
# Valores flexionados explícitos, incluidos adjetivos pospuestos y prenominales.
PROPERTIES = (
    ("material", "stone", "de piedra", "stone"), ("material", "brick", "de ladrillo", "brick"),
    ("material", "metal", "metálico|metálica|metálicos|metálicas|de metal", "metal|metallic"),
    ("material", "wood", "de madera", "wooden"),
    ("material", "asphalt", "asfaltado|asfaltada|asfaltados|asfaltadas", "asphalt|asphalted"),
    ("size", "large", "gran|grande|grandes", "large|big"), ("size", "small", "pequeño|pequeña|pequeños|pequeñas", "small"),
    ("width", "wide", "amplio|amplia|amplios|amplias|ancho|ancha|anchos|anchas", "wide|broad"),
    ("width", "narrow", "estrecho|estrecha|estrechos|estrechas", "narrow"),
    ("height", "tall", "alto|alta|altos|altas", "tall|high"),
    ("height", "low", "bajo|baja|bajos|bajas", "low"),
    ("construction", "multi_storey", "de varias plantas", "multi-story|multi-storey|multistory|multistorey"),
    ("shape", "sturdy", "robusto|robusta|robustos|robustas", "robust|sturdy"),
    ("shape", "slender", "esbelto|esbelta|esbeltos|esbeltas", "slender"),
    ("kind", "informational", "informativo|informativa|informativos|informativas", "informational|information"),
    ("kind", "pedestrian", "peatonal|peatonales", "pedestrian"),
    ("count", "numerous", "numeroso|numerosa|numerosos|numerosas", "numerous|many"),
    ("count", "several", "varios|varias", "several"),
    ("quantity", "abundant", "abundante|abundantes", "abundant"),
    ("direction", "vertical", "vertical|verticales", "vertical"),
    ("color", "reddish", "rojizo|rojiza|rojizos|rojizas", "reddish"),
    ("tone", "light", "claro|clara|claros|claras", "light-colored|light-coloured"),
)
COLORS = (("rojo","red"), ("blanco","white"), ("negro","black"), ("amarillo","yellow"),
          ("oscuro","dark"), ("verde","green"), ("azul","blue"), ("gris","gray|grey"))

# Los operadores se comparan en su posición sintáctica, incluidas las conjunciones.
OPERATORS = (
    ("observer_location", "me encuentro|estoy", "i am located|i am"),
    ("observe", "observo|veo|puedo ver|distingo", "i observe|i see|i can see|i distinguish"),
    ("not_visible", "no veo|no puedo ver", "i do not see|i don't see|i cannot see|i can't see"),
    ("unconfirmed", "no puedo confirmar si", "i cannot confirm whether|i can't confirm whether|i cannot confirm if"),
    ("exists", "hay", "there is|there are"), ("absent", "no hay", "there is no|there are no"),
    ("ahead", "delante de mí|frente a mí", "in front of me|ahead of me|ahead"),
    ("observer_left", "a mi izquierda", "to my left|on my left"),
    ("observer_right", "a mi derecha", "to my right|on my right"),
    ("observer_both", "a mi izquierda y a mi derecha", "to my left and right|to my left and to my right"),
    ("under", "bajo|debajo de", "under|beneath"), ("above", "encima de|sobre", "above"),
    ("beside", "junto a|al lado de", "next to|beside"),
    ("behind", "detrás de", "behind"), ("in_front_of", "delante de", "in front of"),
    ("through", "a través de", "through"), ("between", "entre", "between"),
    ("inside", "en", "in"), ("with", "con", "with|featuring"),
    ("be", "es|son", "is|are"), ("not_be", "no es|no son", "is not|are not"),
    ("of", "de", "of"), ("has", "tiene|tienen", "has|have"),
    ("relative_crosses", "que atraviesa", "that spans across|that crosses|that passes through"),
    ("above_which", "sobre los que|sobre las que", "above which"),
    ("extends", "se extienden|se extiende", "extend|extends"),
    ("rises", "se levantan|se levanta", "rise|rises"),
    ("walk_through", "caminan por", "are walking through|walk through"),
    ("and", "y|e", "and"), ("or", "o", "or"),
    ("marked_by", "formado por|formada por", "formed by|made up of"),
    ("covered_with", "cubierta de|cubierto de", "covered with"),
    ("that_read", "que indican|que dicen", "indicating|that read|reading"),
)

_WORD = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*|[^\s]", re.UNICODE)
_QUOTED = re.compile(r"""«([^»]*)»|“([^”]*)”|"([^"]*)"|'([^']*)'""")
_ORIENTATION = {"observer_left", "observer_right", "observer_both", "ahead"}


@dataclass(frozen=True)
class Symbol:
    kind: str
    value: tuple


def _words(text):
    return tuple(word.group().casefold().replace("’", "'") for word in _WORD.finditer(text))


@lru_cache(maxsize=2)
def vocabulary(language):
    forms = {}

    def add(phrases, kind, *value):
        for phrase in phrases.split("|"):
            if phrase:
                forms[_words(phrase)] = Symbol(kind, value)

    for phrase, (head, plural) in {**lexicon.v4._forms(language), **lexicon.VOCABULARY[language][0]}.items():
        add(phrase, "noun", head, plural)
    for head, spanish, *english in NOUNS:
        for pair in ((spanish,) if language == "es" else english):
            for index, phrase in enumerate(pair.split("|")):
                add(phrase, "noun", head, bool(index))
    for prop, value, es, en in PROPERTIES:
        add(es if language == "es" else en, "attribute", prop, value)
    for es, en in COLORS:
        stem = es[:-1] if es.endswith("o") else None
        forms_es = [stem + end for end in ("o","a","os","as")] if stem else [es, es + ("s" if es.endswith("e") else "es")]
        add("|".join(forms_es) if language == "es" else en, "attribute", "color", en.split("|")[0])
    for key, es, en in OPERATORS:
        add(es if language == "es" else en, "operator", key)
    for phrase, number in lexicon.v4.baseline.grammar.NUMBERS[language].items():
        add(phrase, "article", "indef" if number == "1" and phrase != "one" else number)
    add("el|la|los|las" if language == "es" else "the", "article", "def")
    add(",", "comma")
    return forms, max(map(len, forms))


def _lex(text, language):
    # Las inscripciones son opacas y sensibles a mayúsculas. Se descartan las
    # abreviaturas o comillas no cerradas que no se puedan consumir enteras.
    tokens = []
    pos = 0
    for quoted in _QUOTED.finditer(text):
        tokens.extend(_words(text[pos:quoted.start()]))
        tokens.append(Symbol("inscription", (next(part for part in quoted.groups() if part is not None),)))
        pos = quoted.end()
    tokens.extend(_words(text[pos:]))
    if tokens and tokens[-1] in (".", ";"):
        tokens.pop()
    if language == "es":
        tokens = [part for token in tokens for part in {"del": ("de","el"), "al": ("a","el")}.get(token,(token,))]
    forms, longest = vocabulary(language)
    out = []
    i = 0
    while i < len(tokens):
        if isinstance(tokens[i], Symbol):
            out.append(tokens[i])
            i += 1
            continue
        for n in range(min(longest, len(tokens)-i), 0, -1):
            value = forms.get(tuple(tokens[i:i+n]))
            if value is not None:
                out.append(value)
                i += n
                break
        else:
            return None
    return out


def _op(name):
    return Symbol("operator", (name,))


def _nominals(tokens, language):
    """Un adjetivo solo puede ligarse a la cabeza nominal de su propio sintagma."""
    out, i = [], 0
    while i < len(tokens):
        start = i
        article = None
        if tokens[i].kind == "article":
            article = tokens[i].value[0]
            i += 1
        props = []
        while i < len(tokens) and tokens[i].kind == "attribute":
            props.append(tokens[i].value)
            i += 1
        if i >= len(tokens) or tokens[i].kind != "noun":
            if (article is None and len(props) == 1 and out and out[-1] in (_op("be"), _op("not_be"))):
                out.append(Symbol("attribute", props[0]))
                continue
            if start != i:
                return None
            out.append(tokens[i])
            i += 1
            continue
        noun, plural = tokens[i].value
        i += 1
        if language == "es":
            while i < len(tokens) and tokens[i].kind == "attribute":
                props.append(tokens[i].value)
                i += 1
        # Dos valores distintos de una propiedad requieren coordinación explícita.
        if len(set(p[0] for p in props)) < len(props):
            return None
        out.append(Symbol("entity", (noun, plural, article, tuple(sorted(props)))))
    return out


def parse(text, language):
    tokens = _lex(text, language)
    if not tokens:
        return None
    parts = _nominals(tokens, language)
    if not parts:
        return None
    normalized = []
    for i, part in enumerate(parts):
        last = normalized[-1] if normalized else None
        following = parts[i + 1] if i + 1 < len(parts) else None
        if part.kind == "comma":
            # Comas prosódicas de un complemento antepuesto o de la coordinación.
            if (last and last.kind == "operator" and (last.value[0] in _ORIENTATION | {"and"})) or following == _op("and"):
                continue
            if (last and last.kind == "entity" and following == _op("exists") and
                    any(x in normalized[-2:-1] for x in (_op("beside"), _op("above"), _op("under")))):
                continue
        if (part == _op("of") and following and following.kind == "entity" and last and last.kind == "entity"
                and following.value[0] == "facade" and following.value[2] is None):
            part = _op("with")
        if part.kind == "entity" and not part.value[1] and part.value[2] is None and language == "es":
            # Español permite complementos de posesión sin artículo ("con balcón").
            # Solo se suple la marca indefinida cuando el sustantivo designa una pieza contable.
            if last in (_op("with"), _op("and")) and part.value[0] in {"facade", "balcony", "railing", "window", "door"}:
                part = Symbol("entity", (*part.value[:2], "indef", part.value[3]))
        normalized.append(part)
    # "se extienden X" / "X extend". El verbo solo se mueve sobre un sintagma
    # nominal, con una posible construcción posesiva, nunca sobre otro predicado.
    if language == "es":
        for i in reversed(range(len(normalized))):
            if normalized[i] not in (_op("extends"), _op("rises")):
                continue
            j = i + 1
            if j == len(normalized) or normalized[j].kind != "entity":
                return None
            j += 1
            while j + 1 < len(normalized) and normalized[j] == _op("with") and normalized[j + 1].kind == "entity":
                j += 2
            normalized.insert(j - 1, normalized.pop(i))
    if not any(part.kind == "entity" for part in normalized) or not any(part.kind == "operator" for part in normalized):
        return None
    return tuple(normalized)


def aligned(source, units):
    """Prueba cobertura completa y devuelve la procedencia de cada par alineado."""
    target = [(i, start, end, text) for i, unit in enumerate(units) for start, end, text in fragments(unit)]
    origin = list(fragments(source))
    if not origin or len(origin) != len(target):
        return None
    rows = []
    for (a, b, es), (index, c, d, en) in zip(origin, target, strict=True):
        if lexicon._open_senses(es.casefold()):
            return None
        left, right = parse(es, "es"), parse(en, "en")
        row = {"source_span": [a, b], "source": es, "unit": index, "target_span": [c, d], "target": en}
        if left is not None and right is not None:
            if left != right:
                return None
            row["structure"] = [[s.kind, *s.value] for s in left]
        else:
            # Una cláusula que puede verificarse de forma independiente con el
            # comparador acreditado conserva sus hechos y offsets sin fusionar
            # las propiedades de otras cláusulas del mismo turno.
            check = lexicon.assess(es, [en])
            if check["decision"] != "admit" or not check.get("facts"):
                return None
            row.update(structure=[], facts=check["facts"])
        rows.append(row)
    return rows

def _scope(row):
    """Identidades y cláusulas donde es seguro distinguir información nueva."""
    return {s[1] for s in row["structure"] if s[0] == "entity"}


def _simple_update(row):
    # Solo se fusiona un atributo de una entidad definida cuando la estructura
    # previa da una única mención y no fija ya esa propiedad.
    s = row["structure"]
    if (len(s) == 3 and s[0][0] == "entity" and s[0][2:5] == [False, "def", ()]
            and s[1] == ["operator", "be"] and s[2][0] == "attribute"):
        return s[0][1], s[2][1]
    return None


def _positive_introduction(row):
    return row["structure"][:1] in ([["operator", "exists"]], [["operator", "observe"]])


def _may_append(previous, current):
    for row in current:
        others = [old for old in previous if _scope(old) & _scope(row)]
        if others:
            attribute = _simple_update(row)
            if attribute is None or len(others) != 1 or not _positive_introduction(others[0]):
                return False
            noun, prop = attribute
            entities = [s for s in others[0]["structure"] if s[0] == "entity" and s[1] == noun]
            if (len(entities) != 1 or entities[0][2] or entities[0][3] not in {"def", "indef"}
                    or prop in {key for key, _ in entities[0][4]} or len(others[0]["structure"]) != 2):
                return False
        previous = [*previous, row]
    return True


def _conflicting_statements(rows):
    # Dos predicaciones explícitas sobre el mismo referente definido no pueden
    # asignarle valores incompatibles. Una posesión anidada puede ser ambigua;
    # solo la estructura completa idéntica identifica la misma predicación.
    properties, asserted = {}, set()
    opposite = {"absent": "exists", "exists": "absent", "observe": "not_visible", "not_visible": "observe"}
    for row in rows:
        parts = row["structure"]
        if not parts:
            continue
        if _simple_update(row):
            noun, prop = _simple_update(row)
            value = parts[-1][-1]
            if properties.setdefault((noun, prop), value) != value:
                return True
        first = parts[0]
        if first[0] == "operator" and first[1] in opposite:
            key = repr(parts[1:])
            if (opposite[first[1]], key) in asserted:
                return True
            asserted.add((first[1], key))
    return False


def assess(source, units, prior, active):
    clauses = aligned(source, units)
    if clauses is None:
        return None
    if (_conflicting_statements(clauses)
            or len({repr(row.get("facts") or row["structure"]) for row in clauses}) != len(clauses)):
        return None
    if prior:
        # Verificar los literales del historial en orden antes de razonar sobre
        # el delta. Los reemplazos o elipsis fuera de esta gramática quedan en el
        # comparador contextual que ya verificaba ese historial.
        previous = aligned(" ".join(prior), active.values())
        if (previous is None or not all(row["structure"] for row in [*previous, *clauses])
                or not _may_append(previous, clauses)):
            return None
    return {"decision": "admit", "category": "faithful_translation", "policy": "source-bound-clauses-v1",
            "grounded_clauses": clauses}
