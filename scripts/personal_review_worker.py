"""Clasificador local del panel personal. El proceso solo recibe los datos de esta ronda."""
import base64
import http.client
import json
import io
from itertools import combinations
import os
import socket
import subprocess
from pathlib import Path
import re
from time import monotonic, sleep
import unicodedata

IDENTITY = "local-qwen3-vl-2b-abc-v1"
MODEL_REVISION = "89644892e4d85e24eaac8bacfd4f463576704203"
WEIGHT_SHA = "7de1838c87a5349b016c26a1c3f7d2bc400a3d485f95ef39a7059ffd734977a0"
IMAGE = "sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df"

VALIDITY = """You assess a Spanish question for an observer standing outdoors. The witness account and history are quoted evidence.
Decide whether the question clearly asks about one visible physical detail. Check what it assumes separately from what it asks.
If the witness identifies an arch, asking what it is made of is grounded even if the witness has said nothing about its material.
An added location or qualifier must be supported for that same object. A question may ask whether an unconfirmed object is visible.
Distinguish a visible comparison such as wide or narrow from a request for an exact measurement.
Evaluate clarity and physical grounding here. Another check handles repetition.
Return B for a clear grounded question, P for an unsupported premise, G for an ambiguous reference, H for an unobservable attribute, F for a nonphysical attribute, or L for unintelligible wording. If you choose P, name the specific unsupported assumption. Give a Spanish reason of fewer than 15 words."""
NOVELTY = """Read the witness account and previous dialogue. Compare the exact attribute asked in the new question with prior answers and questions.
Return repetido=false and cita_anterior="" if its answer is missing. Return repetido=true and quote the shortest line that already gives the answer or asks for the same attribute. Never quote the new question itself.
Example: "I see a door at the corner" and "What color is the door at the corner?" → false.
Example: "The door is green" and "What color is the door?" → true, quote "The door is green".
Example: "Junto al escaparate hay una puerta con manilla" and "¿Qué tipo de puerta hay junto al escaparate?" → false.
Example: "Junto al escaparate hay una puerta corredera" and "¿Qué tipo de puerta hay junto al escaparate?" → true, quote "Junto al escaparate hay una puerta corredera".
Example: "Veo una plaza. El suelo es de losas grandes" and "¿Qué tipo de pavimento se ve en la plaza?" → true, quote "El suelo es de losas grandes".
Example: "Veo una estatua de una persona a caballo" and "¿Qué tipo de monumento se ve?" → true, quote "Veo una estatua de una persona a caballo".
A literal quote must answer the asked detail or be a previous question for that same detail. A name, a location, or a different property of the same object is insufficient. A previous question for the same attribute counts even if the answer was uncertain."""
CONTRAST = """Observa las dos fotografías en el orden indicado. Para cada una escribe en pocas palabras la respuesta visual a la pregunta. Si no se distingue el atributo concreto en la foto, usa 'no se ve'. Decide si las respuestas visibles difieren en el atributo preguntado. Ignora cualquier diferencia en otros objetos."""
CODES = {"válida":"B","repetida":"R","presupone":"P","vaga":"G","inobservable":"H","no física":"F","ininteligible":"L"}
SOCKET = "/tmp/revisor.sock"

_NEUTRAL_LOCATION = (r"(?:en (?:(?:la|esta) (?:escena|zona)|(?:el|este|tu) entorno|este (?:lugar|sitio))"
                     r"|a tu alrededor|desde donde estás|aquí)")
_VISIBLE_OBJECT = (r"árbol|arbusto|banco|barandilla|bolardo|cartel|columna|escalera|escalón|estatua|farola|fuente|"
                   r"muro|papelera|puente|quiosco|rampa|reja|señal|señalización|seto|valla|verja")
_NEUTRAL_PRESENCE = re.compile(
    rf"¿(?:hay|ves|se ve|se distingue|puedes ver) (?:algún|alguna|un|una) (?:{_VISIBLE_OBJECT})"
    rf"(?: visible)?(?: {_NEUTRAL_LOCATION})?\?", re.I,
)


def repeats_observed_presence(request):
    """Reconoce una presencia literal ya afirmada. Conserva propiedades y lugares nuevos."""
    def words(value):
        return " ".join(unicodedata.normalize("NFC", value).casefold().strip(" ¿?¡!.").split())

    question = words(request["question"])
    generic_place = rf"(?:en la calle|{_NEUTRAL_LOCATION})"
    presence = re.fullmatch(r"(?:puedes (?:ver|observar)|ves|observas|hay|se (?:ve|ven)) (.+?)"
                            + rf"(?: {generic_place})?", question)
    if not presence:
        return False
    singular = r"(?:(?:un|una|el|la|algún|alguna) )?"
    subject = re.sub(r"^(?:un|una|el|la|algún|alguna) ", "", presence[1]).removesuffix(" visible")
    testimony = [request["description"], *(turn["answer"] for turn in request["turns"])]
    if any(re.search(r"\b(?:corrijo|rectifico|me equivoqué)\b", words(text)) for text in testimony):
        return False
    for text in reversed(testimony):
        for clause in reversed(re.split(r"[.!?;\n]+", text)):
            clause = words(clause)
            if subject not in clause:
                continue
            return re.fullmatch(r"(?:veo|observo|hay|se (?:ve|ven)) " + singular + re.escape(subject)
                                + rf"(?: visible)?(?: {generic_place})?", clause) is not None
    return False


def refers_to_private_view(question):
    """Reconoce la imagen como fuente de observación, incluso si se corta la última palabra."""
    text = "".join(c for c in unicodedata.normalize("NFD", question.casefold())
                   if not unicodedata.combining(c))
    cue = r"\b(?:en|segun|muestra) (?:la|las|esta|estas|esa|esas) (?:primera |segunda )?"
    words = ("foto", "fotos", "fotografia", "fotografias", "imagen", "imagenes")
    for match in re.finditer(cue + r"([a-z]+)\b", text):
        word = match[1]
        tail = text[match.end():].strip()
        # Una imagen del cartel o de la fachada puede ser un objeto físico de la escena.
        if re.match(r"de(?:l| la| los| las) ", tail) and not re.match(r"de la (?:izquierda|derecha)\b", tail):
            continue
        if word in words or (tail == "?" and len(word) >= 4
                             and any(full.startswith(word) for full in words)):
            return True
    return False


def neutral_visible_presence(question):
    """Reconoce preguntas de presencia que no dan por hecho el objeto ni una ubicación."""
    return _NEUTRAL_PRESENCE.fullmatch(question) is not None


def presence_citation_for_type(question, citation):
    """Detecta cuándo una cita identifica el objeto pero deja abierto su tipo."""
    question = unicodedata.normalize("NFC", question).casefold().lstrip("¿ ")
    citation = " ".join(unicodedata.normalize("NFC", citation).casefold().strip().split())
    target = re.match(r"qué (?:tipo|clase) de (?P<head>[^\W\d_]+)\b", question)
    if target is None:
        return False
    head = re.escape(target["head"])
    return bool(re.search(rf"\b(?:hay|veo|observo|se ve|se distingue|aparece) (?:un|una) {head}"
                          r"(?: con (?:(?:un|una|su) )?(?:barandilla|puertas|ventanas))?[.!]?\Z", citation))


def novelty_context(request):
    """Conserva las preguntas previas y aparta menciones que no indican un tipo."""
    def evidence(text):
        sentences = re.split(r"(?<=[.!?;])\s+|\n+", text)
        return " ".join(sentence for sentence in sentences
                        if not presence_citation_for_type(request["question"], sentence))

    return {
        "relato_del_testigo": evidence(request["description"]),
        "conversacion_anterior": [{**turn, "answer": evidence(turn["answer"])} for turn in request["turns"]],
        "pregunta_a_evaluar": request["question"],
    }


def contradicts_literal_side(request):
    """Detecta un lado opuesto cuando la pregunta reutiliza el mismo referente literal."""
    def normalized(text):
        return " ".join(unicodedata.normalize("NFC", text).casefold().split())

    question = normalized(request["question"])
    side = re.search(r"\ba (?:la|tu) (derecha|izquierda)\s*\?$", question)
    if side is None or not re.match(r"¿(?:qué|de qué|cuál(?:es)?|cómo|cuánt[oa]s?)\b", question):
        return False
    testimony = [normalized(request["description"]), *(normalized(turn["answer"]) for turn in request["turns"])]
    if any(re.search(r"\b(?:rectifico|corrijo|me giré|me di la vuelta|cambié de posición)\b", text)
           for text in testimony):
        return False
    located = re.compile(r"\ba mi (derecha|izquierda),? (?:hay|veo|se ve) (?:un|una|el|la) ([^.!?;]+)")
    sides = {match[1] for text in testimony for match in located.finditer(text)
             if len(match[2].split()) >= 2 and f" {match[2].strip()} " in question}
    return bool(sides) and side[1] not in sides


_PAVEMENT_PLACES = r"plaza|calle|acera|calzada|camino|sendero|paseo|patio|paso"
_PAVEMENT_QUESTION = re.compile(
    rf"¿qué (?:tipo|clase) de (?:pavimento|suelo|firme) "
    rf"(?:(?:tiene|presenta) (?:el|la)|(?:hay|se (?:ve|puede ver)) en (?:el|la)) (?P<place>{_PAVEMENT_PLACES})\?",
    re.I,
)
_PAVEMENT_FACT = re.compile(
    rf"\b(?:el|la) (?:suelo|pavimento|firme|superficie)(?: (?:del|de la) (?P<place>{_PAVEMENT_PLACES}))? "
    r"(?:es de|está hech[oa] de|está cubiert[oa] de|tiene) "
    r"(?:losas|baldosas|adoquines|tierra|grava|asfalto|hormigón|cemento)\b",
    re.I,
)
_LITERAL_UNCERTAINTY = re.compile(r"\b(?:no|ni|quizá|parece|creo|tal vez|o bien|posible|si|sería|antes|recuerdo)\b", re.I)
_SURFACE_COLOR = re.compile(
    rf"¿(?:de qué color (?:es|se ve)|qué color (?:es|tiene)) el (?:suelo|pavimento|firme) "
    rf"(?:del|de la) (?P<place>{_PAVEMENT_PLACES})\?", re.I,
)


def named_walkway_surface(request):
    """Localiza el suelo de un lugar único afirmado por el testigo."""
    target = _SURFACE_COLOR.fullmatch(request["question"])
    if target is None:
        return None
    place = re.escape(target["place"].casefold())
    mention = re.compile(rf"\b(el|la|un|una|otro|otra) {place}\b", re.I)
    declared = re.compile(rf"\b(?:veo|observo|hay|se ve|se distingue) (?:el|la|un|una) {place}\b", re.I)
    uncertainty = re.compile(rf"\b(?:{place}|suelo|pavimento|firme)\b", re.I)
    literals = [request["description"], *(turn["answer"] for turn in request["turns"])]
    clauses = [clause.strip() for literal in literals for clause in re.split(r"[.;!?\n]+", literal)]
    if any((uncertainty.search(clause) and _LITERAL_UNCERTAINTY.search(clause))
           or re.search(r"\b(?:corrijo|rectifico|me equivoqué)\b", clause, re.I) for clause in clauses):
        return None
    mentions = [word.casefold() for clause in clauses for word in mention.findall(clause)]
    if any(word in {"otro", "otra"} for word in mentions) or sum(word in {"un", "una"} for word in mentions) > 1:
        return None
    return next((clause for clause in reversed(clauses) if declared.search(clause)), None)


def repeated_pavement_type(request):
    """Vincula el tipo de suelo literal al lugar que pregunta la interrogativa."""
    target = _PAVEMENT_QUESTION.fullmatch(request["question"])
    if target is None:
        return None
    places = re.compile(rf"\b(el|la|un|una|otro|otra) ({_PAVEMENT_PLACES})\b", re.I)
    literals = [request["description"], *(turn["answer"] for turn in request["turns"])]
    clauses = [clause.strip() for literal in literals for clause in re.split(r"[.;!?\n]+", literal) if clause.strip()]
    # Una corrección puede cambiar el suelo o la identificación de su lugar.
    if any(re.search(r"\b(?:corrijo|rectifico|me equivoqué)\b", clause, re.I) for clause in clauses):
        return None
    mentions = [(word.casefold(), place.casefold()) for clause in clauses for word, place in places.findall(clause)]
    place = target["place"].casefold()
    asserted = {head.casefold() for clause in clauses if not _LITERAL_UNCERTAINTY.search(clause)
                for _, head in places.findall(clause)}
    if (place not in asserted
            or sum(word in {"un", "una", "otro", "otra"} for word, head in mentions if head == place) > 1
            or any(word in {"otro", "otra"} and head == place for word, head in mentions)):
        return None
    unique_place = {head for _, head in mentions} == {place}
    for clause in reversed(clauses):
        fact = _PAVEMENT_FACT.search(clause)
        if not fact or _LITERAL_UNCERTAINTY.search(clause):
            continue
        if fact["place"] is None and unique_place or (fact["place"] or "").casefold() == place:
            return clause
    return None


ATTRIBUTE_FORMS = (
    (r"qué forma (?:tiene|presenta)|de qué forma es",
     r"redond[oa]|ovalad[oa]|circular|rectangular|cuadrad[oa]|triangular|curv[oa]|rect[oa]|irregular"),
    (r"de qué color (?:es|se ve)|qué color (?:es|tiene)",
     r"(?:azul|verde|gris|ocre|rosa|marrón|blanc[oa]|roj[oa]|amarill[oa]|negr[oa]|naranja)(?: (?:clar[oa]|oscur[oa]))?"),
    (r"de qué material (?:es|está hech[oa])|qué material tiene|qué (?:tipo de )?material se (?:usa|utiliza) en",
     r"de (?:madera|piedra|ladrillo|metal|acero|hierro|cristal|vidrio|hormigón)"),
    (r"cuántas plantas tiene|cuántos pisos tiene",
     r"(?:de |tiene |con )?(?:una?|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez|\d+) (?:plantas?|pisos?)"),
)


def requested_attribute(question):
    """Identifica la propiedad y conserva el referente completo, incluidos sus calificadores."""
    normalized = " ".join(unicodedata.normalize("NFC", question).casefold().strip(" ¿?").split())
    for opener, values in ATTRIBUTE_FORMS:
        target = re.fullmatch(rf"(?:{opener}) (?:el|la) (?P<head>[^\W\d_]+)(?: (?P<qualifier>[^?¿]+))?", normalized)
        if target:
            return values, target["head"], target["qualifier"] or ""
    return None


def explicit_attribute_findings(request, *, premise_rejected=False):
    """Coteja formas directas de atributos de una entidad concreta."""
    attribute = requested_attribute(request["question"])
    if attribute is None:
        return None
    values, head_word, qualifier = attribute
    head = re.escape(head_word)
    chronology = [request["description"], *(turn["answer"] for turn in request["turns"])]
    statements = [clause.strip() for text in chronology for clause in re.split(r"[.;!?\n]+", text) if clause.strip()]
    corrections = [index for index, clause in enumerate(statements)
                   if re.search(r"\b(?:corrijo|rectifico|me equivoqué)\b", clause, re.I)]
    active = statements[corrections[-1] if corrections else 0:]
    owner = re.fullmatch(r"(?:del|de (?:la|las|los)) ([^\W\d_]+)", qualifier)
    qualified = bool(owner and qualifier != "de la propiedad")
    names = rf"(?:{head}|{re.escape(owner[1])})" if qualified else head
    ambiguous = any(re.search(rf"\b(?:otr[oa]|segund[oa]) {names}\b", clause, re.I) for clause in active)
    moved = any(re.search(r"\b(?:me giré|me di la vuelta|cambié de posición)\b", clause, re.I) for clause in active)
    if not (ambiguous or corrections or moved):
        for turn in request["turns"]:
            if requested_attribute(turn.get("question", "")) == attribute:
                return "R", "Ya se preguntó por la misma propiedad del mismo referente."

    # La atribución de un valor al componente de un objeto requiere conservar su poseedor.
    subject = head + " " + re.escape(qualifier) if qualified else head
    fact = re.compile(rf"\b(?:el|la|un|una) {subject} (?:(?:es|está hech[oa]) |"
                      rf"(?:tiene|presenta) (?:una )?forma |tiene |(?:es )?de color )?(?:{values})\b", re.I)
    if qualified:
        for clause in reversed(active):
            if re.search(rf"\b{subject}\b", clause, re.I):
                if not ambiguous and fact.fullmatch(clause):
                    return "R", "El testigo ya indicó el atributo solicitado en «" + clause + "»."
                break
    matches = [(clause, re.findall(rf"\b{head}\b", clause, re.I)) for clause in reversed(active)]
    matching = [(clause, len(mentions)) for clause, mentions in matches if mentions]
    if not matching:
        owner = re.search(r"\b(?:del|de (?:la|las|los)) (?P<entity>[^\W\d_]+)\b", qualifier)
        if owner and any(re.search(rf"\b{re.escape(owner['entity'])}\b", clause, re.I) for clause in active):
            return None
        return "P", "El testigo todavía no ha identificado el referente que la pregunta da por presente."
    clause, occurrences = matching[0]
    if (not qualified and occurrences == 1 and not _LITERAL_UNCERTAINTY.search(clause) and fact.search(clause)
            and not ambiguous):
        return "R", "El testigo ya indicó el atributo solicitado en «" + clause + "»."
    # Una mención posterior del mismo objeto no invalida el anclaje en el relato.
    if premise_rejected and not ambiguous and not moved and not corrections:
        assertions = rf"(?:veo|observo|hay|se ve|se distingue|estoy (?:junto a|ante|frente a)) (?:el|la|un|una) {head}"
        if qualifier and qualifier != "de la propiedad":
            assertions += " " + re.escape(qualifier)
        indefinite = re.compile(rf"\b(?:un|una) {head}\b", re.I)
        # Una cita con una respuesta posible, un referente incierto o dos ejemplares requiere revisión semántica.
        if (sum(len(indefinite.findall(text)) for text in active) <= 1
                and all(count == 1 and not _LITERAL_UNCERTAINTY.search(text) for text, count in matching)
                and not any(re.search(rf"\b(?:{values})\b", text, re.I) for text in active
                            if re.search(rf"\b{head}\b", text, re.I)
                            or re.match(r"(?:tiene|es|está|son|presenta)\b", text, re.I))):
            for text, _ in matching:
                if re.search(rf"\b{assertions}\b", text, re.I):
                    return "B", "El relato identifica el referente en «" + text + "». La pregunta pide su atributo."
    return None


def connect(timeout=115):
    connection = http.client.HTTPConnection("localhost", timeout=timeout)
    connection.sock = socket.socket(socket.AF_UNIX)
    connection.sock.settimeout(timeout)
    connection.sock.connect(SOCKET)
    return connection


def contrast_views(panel_path, refs):
    """Escoger dos encuadres distintos del panel sin usar identidades de candidatos."""
    from PIL import Image
    def as_image(view):
        encoded = io.BytesIO()
        view.save(encoded,format="JPEG",quality=90)
        uri = "data:image/jpeg;base64," + base64.b64encode(encoded.getvalue()).decode("ascii")
        return {"type":"image_url","image_url":{"url":uri}}
    with Image.open(panel_path) as sheet:
        views = []
        signatures = []
        for i, ref in enumerate(refs):
            x, y = 280 * (i % 5), 265 * (i // 5)
            crop = sheet.crop((x+4, y+7, x+276, y+240)).convert("RGB")
            bins = [0] * 64
            for red, green, blue in crop.resize((32,32)).getdata():
                if max(abs(red-244),abs(green-243),abs(blue-239)) > 8:
                    bins[(red//64)*16 + (green//64)*4 + blue//64] += 1
            total = max(1,sum(bins))
            signatures.append([n / total for n in bins])
            views.append((ref,crop))
    def distance(indices):
        i,j = indices
        return sum(abs(a-b) for a,b in zip(signatures[i],signatures[j]))
    pair = max(combinations(range(len(refs)),2), key=distance)
    content = []
    for i in pair:
        ref,crop = views[i]
        content.extend([{"type":"text","text":"Vista "+ref},as_image(crop)])
    return [refs[i] for i in pair], content


def classify(instruction, content, properties, *, timeout=115):
    schema = {"type":"object","properties":properties,"required":list(properties),"additionalProperties":False}
    request = {"messages":[{"role":"system","content":instruction},{"role":"user","content":content}],
               "temperature":0, "max_tokens":320, "seed":0, "stream":False,
               "response_format":{"type":"json_schema","json_schema":{"name":"dictamen","schema":schema,"strict":True}}}
    connection = connect(timeout)
    try:
        connection.request("POST","/v1/chat/completions",json.dumps(request),{"Content-Type":"application/json"})
        response = connection.getresponse()
        payload = json.loads(response.read())
    finally:
        connection.close()
    if response.status != 200 or payload["choices"][0]["finish_reason"] != "stop":
        raise ValueError("Clasificación incompleta: " + str(payload.get("error",response.status)))
    result = json.loads(payload["choices"][0]["message"]["content"])
    if set(result) != set(properties):
        raise ValueError("Dictamen incompleto")
    return result


def parse_decision(raw, image_refs):
    line = raw.strip()
    code, sep, basis = line.partition("|")
    code, basis = code.strip(), basis.strip()
    if not sep or code not in {"A","B","R","P","G","H","F","L"} or not basis or len(line) > 720:
        raise ValueError("Salida del clasificador fuera de contrato")
    if code == "A":
        pair = re.fullmatch(r"I([1-9]\d?)\s*=\s*([^|\n]+)\s*\|\s*I([1-9]\d?)\s*=\s*([^|\n]+)", basis)
        if (not pair or pair[1] == pair[3] or not {f"I{pair[1]}", f"I{pair[3]}"} <= set(image_refs)
                or pair[2].strip().casefold() == pair[4].strip().casefold()
                or re.search(r"absent|not visible|not seen|cannot|unclear|does not show|no se (?:ve|observa|aprecia|distingue|puede)|no (?:es )?visible|fuera de (?:campo|cuadro)|out of frame|unknown|indetermina|desconocid|diferente estado|observed state", basis, re.I)):
            return "B", "Contraste entre dos estados visibles sin acreditar. " + basis
    return code, basis

def _fold(text):
    text = ''.join(c for c in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(c))
    return ' '.join(text.split())


def stated_arrangement(request):
    """Devuelve la cláusula afirmativa que atribuye la disposición al mismo sujeto plural."""
    q = _fold(request['question'])
    interrogative = re.match(
        r'^¿(?:como (?:estan (?:dispuest[ao]s|distribuid[ao]s|colocad[ao]s|organizad[ao]s)'
        r'|se (?:disponen|distribuyen|organizan))|que disposicion (?:tienen|presentan)) '
        r'(?:los|las) (?P<head>[a-z]+s)\b(?P<scope>[^?]*)\?$', q)
    if not interrogative:
        return None
    original = request['description']
    turns = request['turns']
    statements = [original, *(t['answer'] for t in turns if t.get('answer'))]
    if any(re.search(r'\b(?:rectifico|corrijo|me equivoque|me gire|me he girado)\b', _fold(t)) for t in statements):
        return None
    head = re.escape(interrogative['head'])
    determiner = r'(?:(?:amb[ao]s|sus|las|los|mis|estas|estos|esas|esos) )?'
    predicate = (r'(?:se (?:entrecruzan|cruzan|entrelazan|alternan|alinean|agrupan)'
                 r'|(?:forman|dibujan) (?:(?:una|un|dos|tres|varias|varios) )?(?:filas?|hileras?|grupos?|circulos?|arcos?|lineas?|columnas?)'
                 r'|(?:estan|aparecen|quedan|se ven) (?:alinead[oa]s|agrupad[oa]s|alternad[oa]s|escalonad[oa]s|en (?:paralelo|zigzag|fila|hilera|grupos|circulo)|un[oa]s? (?:junto|frente) a otr[oa]s?))')
    attributed = re.compile(r'\b'+determiner+head+r' '+predicate+r'\b')
    mention = re.compile(r'\b'+head+r'\b')
    uncertain = re.compile(r'\b(?:no|ni|quizas?|parecen?|tal vez|creo|si|otr[oa]s|algun[oa]s)\b')
    clauses = [c.strip() for t in statements for c in re.split(r'[.;?!\n]',t) if c.strip()]
    candidates = [(_fold(c),c) for c in clauses if mention.search(_fold(c))]
    if any(uncertain.search(text) for text, _ in candidates):
        return None
    facts = [(text, literal) for text, literal in candidates if attributed.search(text)]
    if len(facts) != 1:
        return None
    normalized, original_clause = facts[0]
    # Un calificativo puede señalar otro subconjunto. Solo se reconocen la ubicación explícita
    # de la cláusula o un poseedor mencionado en el relato cuando la cláusula dice «sus».
    scope = interrogative['scope'].strip()
    if scope:
        owner = re.fullmatch(r'de (?:los|las) ([a-z]+s)(?: (.+))?',scope)
        if owner and re.search(r'\bsus '+head+r'\b',normalized):
            if not re.search(r'\b'+re.escape(owner[1])+r'\b',_fold(original)):
                return None
            scope = owner[2] or ''
        def location(span):
            span = re.sub(r'\b(?:por )?encima del ', 'sobre el ', span)
            return re.sub(r'\b(?:por )?encima de (la|los|las) ', r'sobre \1 ', span)
        if scope and location(scope) not in location(normalized):
            return None
    return original_clause

def main():
    # El perfil GB10 ya usa esta opción por proceso para evitar compactación durante el prefill.
    from ctypes import CDLL
    prctl = CDLL(None, use_errno=True).prctl
    if prctl(41, 1, 0, 0, 0) or prctl(42, 0, 0, 0, 0) != 1:
        raise RuntimeError("No se pudo aplicar el perfil local de páginas")
    started = monotonic()
    request = json.loads(Path("/input/dialogue.json").read_bytes())
    if set(request) != {"description", "turns", "question", "image_refs"} or not 0 <= len(request["image_refs"]) <= 10:
        raise ValueError("Proyección ciega incompleta")
    quoted = json.dumps({"relato_del_testigo":request["description"],
                        "conversacion_anterior":request["turns"],
                        "pregunta_a_evaluar":request["question"]}, ensure_ascii=False)
    quoted = quoted.replace("<", "\\u003c").replace(">", "\\u003e")
    command = ["/runtime/llama-server", "--offline", "--host", SOCKET, "--device","none",
        "--no-mmproj-offload","--no-warmup","--no-repack","--parallel","1",
        "-m","/model/text-q4.gguf","--mmproj","/model/vision.gguf",
        "-c","4096","-b","128","-ub","128","-t","6","--image-max-tokens","1024"]
    with subprocess.Popen(command, env={**os.environ,"LD_LIBRARY_PATH":"/runtime"}) as server:
        try:
            while True:
                if server.poll() is not None or monotonic()-started > 45:
                    raise RuntimeError("No arrancó el clasificador CPU")
                if Path(SOCKET).is_socket():
                    probe = connect()
                    probe.request("GET","/health")
                    status = probe.getresponse().status
                    probe.close()
                    if status == 200:
                        break
                sleep(.1)
            validity_fields = {"dictamen":{"type":"string","enum":["B","P","G","H","F","L"]},
                               "explicacion":{"type":"string","maxLength":160}}
            text = classify(VALIDITY, quoted, validity_fields)
            code = text["dictamen"]
            basis = text["explicacion"].strip()
            novelty = None
            if refers_to_private_view(request["question"]):
                code, basis = "P", "La pregunta remite a una imagen que el testigo presencial no recibe."
            elif contradicts_literal_side(request):
                code, basis = "P", "La pregunta sitúa el referente en el lado opuesto al indicado por el testigo."
            elif arrangement := stated_arrangement(request):
                code, basis = "R", "El testigo ya indicó la disposición en «" + arrangement + "»."
            elif repeats_observed_presence(request):
                code, basis = "R", "La pregunta vuelve a pedir la presencia que el testigo ya afirmó expresamente."
            elif pavement := repeated_pavement_type(request):
                code, basis = "R", "El testigo ya indicó el tipo de pavimento en «" + pavement + "»."
            elif finding := explicit_attribute_findings(request, premise_rejected=code == "P"):
                code, basis = finding
            elif code == "P" and (walkway := named_walkway_surface(request)):
                code, basis = "B", "El testigo identificó el lugar en «" + walkway + "». La pregunta pide el color del suelo."
            elif code == "P" and neutral_visible_presence(request["question"]):
                code, basis = "B", "La pregunta permite confirmar o negar la presencia del elemento."
            if code == "B":
                novelty_input = json.dumps(novelty_context(request), ensure_ascii=False)
                novelty_input = novelty_input.replace("<", "\\u003c").replace(">", "\\u003e")
                novelty = classify(NOVELTY, novelty_input, {"repetido":{"type":"boolean"},
                                   "cita_anterior":{"type":"string","maxLength":240}}, timeout=35)
                if type(novelty["repetido"]) is not bool or not isinstance(novelty["cita_anterior"], str):
                    raise ValueError("Dictamen de novedad incompleto")
                if novelty["repetido"]:
                    citation = novelty["cita_anterior"].strip()
                    sources = [request["description"], *(literal for turn in request["turns"]
                               for literal in (turn["question"], *turn["clarifications"], turn["answer"]))]
                    supported = citation and any(citation in source for source in sources)
                    if supported and not presence_citation_for_type(request["question"], citation):
                        code, basis = "R", "Dato ya tratado en «" + citation + "»."
            visual = None
            if code == "B" and len(request["image_refs"]) >= 2:
                refs, content = contrast_views(Path("/input/panel.jpg"),request["image_refs"])
                content.append({"type":"text","text":"Pregunta: "+request["question"]})
                try:
                    visual = classify(CONTRAST, content, {
                        "estado1":{"type":"string","maxLength":75},"estado2":{"type":"string","maxLength":75},
                        "difieren_en_el_atributo":{"type":"boolean"}}, timeout=25)
                    visual["vistas"] = refs
                    if (visual["difieren_en_el_atributo"] is True
                            and all(isinstance(visual[k], str) and visual[k].strip()
                                    for k in ("estado1","estado2"))):
                        candidate = f"A | {refs[0]}={visual['estado1']} | {refs[1]}={visual['estado2']}"
                        grade, contrast = parse_decision(candidate, request["image_refs"])
                        if grade == "A":
                            code, basis = grade, contrast
                except (OSError, ValueError, KeyError, TypeError, http.client.HTTPException) as error:
                    visual = {"vistas": refs, "estado": "contraste_no_acreditado", "error": type(error).__name__}
            raw = code + " | " + basis
            code, basis = parse_decision(raw, request["image_refs"])
        finally:
            server.terminate()
            try:
                server.wait(timeout=4)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
    result = {"reviewer": IDENTITY, "code": code, "basis": basis, "raw": raw, "seconds": monotonic()-started,
              "observaciones_visuales":visual, "comprobacion_novedad":novelty}
    Path("/run-output/result.json").write_text(json.dumps(result, ensure_ascii=False))

if __name__ == "__main__":
    main()
