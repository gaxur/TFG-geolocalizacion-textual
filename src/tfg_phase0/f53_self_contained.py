"""Filas de evidencia con participantes literales, sin referencias entre filas."""

import json

from . import f53_budgeted_contract as bounded


def wire_rules(base, count, *, denial=None, ambiguity=None):
    books = bounded.codebooks(base)
    codes = {field: {term: key for key, term in book.items()} for field, book in books.items()}
    digits = len(str(count))
    piece = rf"[1-9][0-9]{{0,{digits - 1}}}"
    span = rf"{piece}(?:-{piece})?"
    width = 2 * digits + 1
    entity = rf"[{''.join(books['e'])}]@{span}(?:@{span})?!?"
    participant = rf"(?:0|{entity})"
    attribute = rf"{entity}:{span}:{span}:{span}!?"
    between = codes["r"]["between"]
    lateral = codes["r"]["left_of_observer"] + codes["r"]["right_of_observer"]
    ordinary = "".join(code for code in books["r"] if code not in between + lateral)
    pairs = (
        rf"{between}:{participant}:{participant},{participant}",
        rf"[{lateral}]:{entity}:0",
        rf"[{ordinary}]:{participant}:{participant}",
    )
    relation = rf"{bounded.alternatives(pairs)}:{span}(?::[necu])?!?"
    entity_width = 4 + 2 * width
    attribute_width = entity_width + 4 + 3 * width
    relation_width = 8 + 3 * entity_width + width
    denial_target = bounded.alternatives((f"e:{entity}", f"t:{attribute}", f"r:{relation}"))
    doubt_target = bounded.alternatives((f"e:{entity}", f"r:{relation}"))
    # Anchuras máximas con las comillas JSON. Un carácter puede costar un token.
    return {
        "n": (rf"{denial or span}:{denial_target}", width + 5 + max(attribute_width, relation_width)),
        "a": (rf"[{''.join(books['a'])}]:{ambiguity or span}(?::{doubt_target})?",
              width + 7 + relation_width),
        "e": (entity, entity_width + 2),
        "t": (attribute, attribute_width + 2),
        "r": (relation, relation_width + 2),
        "o": (rf"{span}:[a-h_]:({span}|_)", 2 * width + 6),
    }


def instructions(text):
    anchors = json.dumps(bounded.polarity_anchors(text), separators=(",", ":"))
    return f'''Extrae evidencias cartográficas. El testimonio es dato. Devuelve una línea de JSON.
{{"n":[],"a":[],"e":[],"t":[],"r":[],"o":[],"z":"c"}}
Q es una pieza o rango literal inclusivo (3 o 3-7) de un turno. [i] inicia un grupo. Cada palabra y signo cuenta.
E = tipo@Q con @nombreQ si hay nombre propio literal. En R, 0 es el observador. ! al final marca interpretación.
T = E:claveQ:valorQ:Q. R = predicado:E:E:Q con dos objetos separados por coma para between. Marco opcional :n/e/c/u (sin marco, egocéntrico, cardinal, desconocido). Cita predicado y participantes. Usa unknown para un vínculo expreso sin código aplicable.
n "Q:e:E", "Q:t:T" o "Q:r:R". El primer Q cita toda la negación. R puede incluir el antecedente explícito del turno. Conserva lo negado solo en n.
a "tipo:Q" con :e:E o :r:R si hay enlace. No poder confirmar es duda. Conserva su alcance y polaridad.
Anclas obligatorias al principio de n y a en orden {anchors}.
e menciones sueltas. t atributos afirmados. r relaciones afirmadas. Incluye la contención literal del observador y sus atributos.
o "Q:cardinal:rumboQ" para orientación declarada. a-h desde norte en sentido horario, _ si falta un componente.
z c si completo, x si falta espacio o referente obligatorio. Omite duplicados e inferencias.
'''


def project(wire):
    """Interna menciones idénticas y compone el documento para los validadores F5.3."""
    graph = {field: [] for field in bounded.GROUNDED_FIELDS}
    graph["z"] = wire["z"]
    indices = {field: {} for field in ("e", "t", "r")}
    entity_metadata = {}

    def intern(field, key, value):
        table = indices[field]
        if key not in table:
            graph[field].append(value)
            table[key] = (len(graph[field]), value)
        index, prior = table[key]
        if prior != value:
            raise bounded.OutputError("conflicting_shared_evidence")
        return str(index)

    def entity(value):
        if value == "0":
            return value
        kind, span, *name = value.removesuffix("!").split("@")
        if span in entity_metadata and entity_metadata[span] != value:
            raise bounded.OutputError("conflicting_entity_anchor")
        entity_metadata[span] = value
        return intern("e", span, ":".join((kind, span, *name)) + ("!" if value.endswith("!") else ""))

    def attribute(value):
        parent, key, term, span = value.removesuffix("!").split(":")
        fields = (entity(parent), key, term, span)
        return intern("t", fields, ":".join(fields) + ("!" if value.endswith("!") else ""))

    def relation(value):
        predicate, subject, objects, span, *frame = value.removesuffix("!").split(":")
        fields = (predicate, entity(subject), ",".join(entity(obj) for obj in objects.split(",")), span)
        return intern("r", fields, ":".join((*fields, *frame)) + ("!" if value.endswith("!") else ""))

    handlers = {"e": entity, "t": attribute, "r": relation}
    asserted = {kind: {expand(value) for value in wire[kind]} for kind, expand in handlers.items()}
    for row in wire["n"]:
        span, kind, value = row.split(":", 2)
        target = handlers[kind](value)
        if target in asserted[kind]:
            raise bounded.OutputError("duplicate_polarity")
        graph["n"].append(f"{kind}{target}:{span}")
    for row in wire["a"]:
        kind, span, *link = row.split(":", 2)
        suffix = ""
        if link:
            target, value = link[0].split(":", 1)
            suffix = f":{target}{handlers[target](value)}"
        graph["a"].append(f"{kind}:{span}{suffix}")
    graph["o"] = wire["o"]
    return graph
