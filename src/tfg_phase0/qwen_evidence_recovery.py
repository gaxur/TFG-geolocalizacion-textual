"""Restitución local y trazable de hechos de un bloque de desarrollo en_cartographic.

Se opera sobre la salida ya decodificada. No se suprimen proposiciones ni se
usa la pregunta como fuente. El consumidor aún debe decodificar de nuevo,
cotejar, aceptar el bloque y auditar CLIP sobre el prefijo completo.
"""
import json
import re

from .qwen_literal_preservation import _counts, _hits, _NEGATIONS, _UNCERTAIN, clauses, compare
from .qwen_reference_continuity import reference_conflicts


# Inicio del código compartido con el perfil privado de inventario cerrado.
RECOVERY_VERSION = "qwen-evidence-recovery-dev-v2"
_ROUTES = {"sendero": "trail", "paseo": "walkway", "camino": "path"}
_ROAD_WORD = r"trail|walkway|path|pathway|footpath|promenade"
_NOUN_PAIRS = {
    "banco": "bench", "árbol": "tree", "arbusto": "bush", "fuente": "fountain",
    "puerta": "door", "edificio": "building", "farola": "streetlight", "puente": "bridge",
    "muro": "wall", "fachada": "facade", "estatua": "statue", "ventana": "window",
    "cartel": "sign", "estanque": "pond", "plaza": "square", "parque": "park",
    "calle": "street", "cruce": "intersection", "carril": "lane", **_ROUTES,
}
_PLURAL_PAIRS = {noun + ("s" if noun[-1] in "aeiou" else "es"):
                 name + ("es" if name.endswith(("ch", "sh")) else "s") for noun, name in _NOUN_PAIRS.items()}
_PLURAL_PAIRS["plátanos de sombra"] = "plane trees"
_ATTRIBUTES = {
    "rojo": "red", "verde": "green", "azul": "blue", "marrón": "brown", "amarillo": "yellow",
    "blanco": "white", "negro": "black", "gris": "gray", "gris claro": "light gray",
    "redondo": "round", "circular": "circular", "ovalado": "oval", "rectangular": "rectangular",
    "cuadrado": "square", "curvo": "curved", "recto": "straight", "ancho": "wide", "estrecho": "narrow",
}
_MATERIALS = {"madera":"wood", "piedra":"stone", "ladrillo":"brick", "hierro":"iron",
              "metal":"metal", "granito":"granite", "hormigón":"concrete", "bronce":"bronze"}
_ATTRIBUTE_FORMS = {}
for _base, _en in _ATTRIBUTES.items():
    for _form in (_base, _base[:-1]+"a") if _base.endswith("o") else (_base,):
        _plural = {"marrón":"marrones","gris claro":"grises claros"}.get(
            _form, _form + ("s" if _form[-1] in "aeiou" else "es"))
        _ATTRIBUTE_FORMS[_form] = _ATTRIBUTE_FORMS[_plural] = _en


def _route_map(original, active):
    """Solo aprende de cláusulas de E0 alineadas, singulares y sin colisiones."""
    if not original or not isinstance(active, dict):
        return {}
    pieces = list(clauses.fragments(original))
    keys = [f"0.{i+1}" for i in range(len(pieces))]
    if [k for k in active if k.startswith("0.")] != keys:
        return {}
    names = {}
    for (_, _, es), key in zip(pieces, keys, strict=True):
        en = active[key]
        left = re.findall(r"\b(sendero|paseo|camino)\b", es)
        right = re.findall(rf"\b({_ROAD_WORD})\b", en)
        if not (left or right):
            continue
        if (len(left)!=1 or len(right)!=1 or left[0] in names or right[0] in names.values()
                or not re.search(rf"\bun {left[0]}\b", es, re.I)
                or re.search(r"\b(?:sin|no|quizás?|parece|otro)\b", es, re.I)
                or re.search(r"\b(?:without|no|not|another|maybe)\b", en, re.I)):
            return {}
        names[left[0]]=right[0]
    return names


def evidence_prompt(prompt, source, original=None, active=None):
    """Pistas separadas por fragmento. Nunca se extraen términos del enunciado de DQ."""
    routes = _route_map(original, active)
    notes = []
    for i, (_, _, text) in enumerate(clauses.fragments(source), 1):
        for name, en in {**_ROUTES, **routes}.items():
            for match in re.finditer(rf"\b{name}s?\b", text, re.I):
                if match[0].lower() in _ROUTES and re.match(r" (?:por|hacia|hasta|desde)\b", text[match.end():], re.I):
                    continue
                notes.append((i,match[0],en + ("s" if match[0].endswith("s") else "")))
        for lexicon in (_ATTRIBUTE_FORMS, _MATERIALS):
            words = "|".join(sorted(lexicon,key=len,reverse=True))
            for match in _hits(words, text):
                notes.append((i,match[0],lexicon[match[0].lower()]))
        for expression, meaning in (
                (r"cerca (?:de|del)", "near"), (r"lejos (?:de|del)", "far from"),
                (r"detrás (?:de|del)", "behind"), (r"delante (?:de|del)", "in front of"),
                (r"al lado (?:de|del)", "next to"), (r"en otr[oa]", "on another"),
                (r"no veo", "I do not see"), (r"no distingo", "I cannot distinguish"),
                (r"no se ven?", "not visible"), (r"no hay", "there is / are no"),
                (r"junto (?:a|al)", "next to"), (r"creo que", "I think that"),
                (r"quizás?|tal vez", "perhaps"), (r"parece[n]?", "seems / seem"),
                (r"césped", "grass"), (r"arbustos?", "bush / bushes")):
            for match in _hits(expression, text):
                notes.append((i,match[0],meaning))
        view = re.search(r"\b(desde (?:los|las) que se puede (observar|ver))[.]?$", text, re.I)
        if view:
            notes.append((i,view[1],"from which one can " + ("see" if view[2].lower()=="ver" else "observe")))
    if not notes:
        return prompt
    return (prompt + "\nConserva estos referentes y atributos en sus propias unidades. "
            "No intercambies paseo, camino y sendero. La falta de visibilidad no significa ausencia. "
            "Cada entrada contiene fragmento, literal y equivalente inglés.\n"
            + json.dumps(notes,ensure_ascii=False,separators=(",",":")))


def _simple_attribute(es, en):
    """Devuelve un cambio solo ante dos predicados simples del mismo referente."""
    left = re.fullmatch(r"(?:el|la|los|las) (\w+) (es|son) (de )?([\w ]+)[.]?", es, re.I)
    right = re.fullmatch(r"the (\w+) (is|are) (made of )?([a-z ]+)[.]?", en, re.I)
    if not left or not right:
        return
    plural = left[2].lower()=="son"
    nouns = _PLURAL_PAIRS if plural else _NOUN_PAIRS
    if ((right[2].lower()=="are") != plural or nouns.get(left[1].lower())!=right[1].lower()
            or bool(left[3]) != bool(right[3])):
        return
    words = _MATERIALS if left[3] else _ATTRIBUTE_FORMS
    expected = words.get(left[4].lower())
    value = right[4].lower()
    families = (set(_MATERIALS.values()), {"wide", "narrow"}, {"round", "circular", "oval", "rectangular",
                "square", "curved", "straight"}, {"red","green","blue","brown","yellow","white","black",
                "gray","light gray"})
    if expected != value and any({value,expected} <= family for family in families):
        yield left.span(4), right.span(4), expected, "material" if left[3] else "attribute"


def _visibility_or_uncertainty(es, en):
    """Recupera solo el predicado de un grupo aislado y perfectamente alineado.

    No transforma nunca la imposibilidad de ver algo en prueba de ausencia.
    Las dudas indirectas, grupos coordinados y cantidades se dejan al revisor.
    """
    left = re.fullmatch(r"(No veo|No distingo|Quizás? hay|Tal vez hay|Creo que hay) "
                        r"([a-záéíóúñ ]+)[.]?", es, re.I)
    right = re.fullmatch(r"(There are no|There are|I see|I can see) ([a-z ]+)[.]?", en, re.I)
    if not left or not right or _PLURAL_PAIRS.get(left[2].lower()) != right[2].lower():
        return
    predicate = left[1].lower()
    if predicate.startswith("no "):
        correction = {"no veo":"I do not see", "no distingo":"I cannot distinguish"}[predicate]
        yield left.span(1), right.span(1), correction, "visibility_scope"
    elif right[1].lower() == "there are":
        correction = "I think there are" if predicate == "creo que hay" else "Perhaps there are"
        yield left.span(1), right.span(1), correction, "uncertainty"


def _numbered_group(es, en):
    """Recupera un único recuento en un grupo plural sin otro grupo competidor."""
    numbers = list(_counts(es,"es"))
    if len(numbers)!=1 or numbers[0][2]!="count" or list(_counts(en,"en")):
        return
    hit, number, _ = numbers[0]
    if not number.isdigit() or not 2 <= int(number) <= 999:
        return
    if not re.search(r"\b(?:hay|veo|se ven|con|observo) $", es[:hit.start()], re.I):
        return
    for word, phrase in _PLURAL_PAIRS.items():
        noun = re.match(rf" {word}\b", es[hit.end():])
        if not noun:
            continue
        # Dos árboles reducidos a "trees" se recuperan solo si el grupo es único.
        variants = "plane trees|trees" if word=="plátanos de sombra" else phrase
        matches = list(_hits(variants,en))
        if (len(matches)!=1 or len(list(_hits(word,es)))!=1
                or re.match(r" (?:o|a|por|de entre|como) (?:unos? |unas? )?\d", es[hit.end()+noun.end():])
                or not re.search(r"\b(?:there are|i see|i can see|with|i observe) $",
                                 en[:matches[0].start()], re.I)
                or re.search(r"\b(?:between|or|and|at least|about|up to)\b", en, re.I)
                or re.search(r"\b(?:entre|o|y|al menos|unos|casi|aproximadamente)\b", es, re.I)):
            return
        yield (hit.start(),hit.end()+noun.end()), matches[0].span(), f"{number} {phrase}", "quantity"
        return


def _impersonal_view(es, en):
    """No concretar un objeto implícito. Solo una relativa impersonal final."""
    left = re.search(r"\b(desde (?:los|las) que se puede (observar|ver))[.]?$", es, re.I)
    right = re.search(r"\b(from which it can be (observed|seen))[.]?$", en, re.I)
    if not left or not right:
        return
    verb, participle = {"observar": ("observe", "observed"), "ver": ("see", "seen")}[left[2].lower()]
    if right[2].lower() == participle and len(re.findall(r"\bdesde\b", es, re.I)) == 1:
        yield left.span(1), right.span(1), f"from which one can {verb}", "unspecified_view"


def _relation_edits(es, en):
    left = re.fullmatch(r"(?:estoy|me encuentro) (junto a|al lado de|cerca de) (?:un|una) "
                        r"([a-záéíóúñ]+)( de calles)?[.]?", es, re.I)
    right = re.fullmatch(r"(?:i am|i'm) (at|in|by|near) (?:a|an) (street )?([a-z]+)[.]?", en, re.I)
    if (left and right and _NOUN_PAIRS.get(left[2].lower()) == right[3].lower()
            and bool(left[3])==bool(right[2]) and (not left[3] or left[2].lower()=="cruce")):
        yield left.span(1), right.span(1), "near" if left[1].lower()=="cerca de" else "next to", "proximity"
    # La expresión deíctica no se atribuye al último objeto de una enumeración.
    side = re.match(r"a mi (izquierda|derecha) (?:veo|hay|observo) ",es,re.I)
    if side and len(list(_hits(r"izquierda|derecha",es)))==1 and len(list(_hits(r"left|right",en)))==1:
        target = "left" if side[1].lower()=="izquierda" else "right"
        place = re.search(rf"\b(?:to|on) (the {target})(?=[.]?$)",en,re.I)
        if place and re.match(r"(?:i see|there (?:is|are)|i observe) ",en,re.I):
            yield (0,side.end(1)), place.span(1), "my "+target, "deictic"
    other = re.search(r"\by (en otro)\b", es, re.I)
    owner = re.match(r"(en uno de sus lados) hay\b", es, re.I)
    unbound = re.match(r"(on one side) there (?:is|are)\b", en, re.I)
    if (owner and unbound and other and len(list(_hits("otro", es))) == 1
            and len(list(_hits("another", en))) == 1 and re.search(r"\band on another\b", en, re.I)):
        text = "On one of its sides" if en[0].isupper() else "on one of its sides"
        yield owner.span(1), unbound.span(1), text, "partitive_side"
    opposite = re.search(r"\band (on the other)\b",en,re.I)
    if (other and opposite and re.match(r"en uno de sus lados\b",es,re.I)
            and re.match(r"on one of its sides\b",en,re.I)
            and len(list(_hits("otro",es)))==1 and len(list(_hits("other",en)))==1):
        yield other.span(1), opposite.span(1), "on another", "nonexclusive_side"


def _split_routes(es, en):
    # Al bifurcarse, número y rol distinguen el trayecto inicial de las ramas.
    source = re.fullmatch(r"(?:estoy|me encuentro) en un (sendero|camino|paseo)(?: del parque)? "
                          r"que se divide en (?:dos|tres|[2-9]) (caminos|senderos|paseos)(?: cerca de .+)?[.]?", es, re.I)
    target = re.fullmatch(r"i am on a (path|trail|walkway)(?: in the park)? that splits into "
                          r"(?:two|three|[2-9]) (paths|trails|walkways)(?: near .+)?[.]?",en,re.I)
    if (not source or not target or source[1].lower()==source[2][:-1].lower()
            or target[1].lower()!=target[2][:-1].lower()
            or _counts_values(es,"es") != _counts_values(en,"en")):
        return
    for n in (1,2):
        noun = source[n].lower()
        expected = _ROUTES[noun.rstrip("s")] + ("s" if n==2 else "")
        yield source.span(n), target.span(n), expected, "route_split"


def _counts_values(text, lang):
    return [(number, unit) for _, number, unit in _counts(text,lang)]


def recover_evidence(source, units, prior=(), active=None):
    """Propuesta atómica. Cada edición tiene dos posiciones en los textos sin editar."""
    pieces = list(clauses.fragments(source))
    if (len(pieces)!=len(units) or not units
            or any(len(list(clauses.fragments(u)))!=1 for u in units)):
        return None
    active = active or {}
    result = list(units)
    changes = []
    collision = reference_conflicts(prior,active,source,units)
    for i, ((offset, _, es), en) in enumerate(zip(pieces,units,strict=True)):
        if any(c in es+en for c in '"«»“”{}[]<>'):
            continue
        modal = any(any(_hits(patterns[lang], s)) for patterns in (_NEGATIONS, _UNCERTAIN)
                    for lang, s in (("es", es), ("en", en)))
        rules = ((_visibility_or_uncertainty,) if modal else
                 (_relation_edits, _numbered_group, _simple_attribute, _split_routes, _impersonal_view))
        edits = [edit for rule in rules for edit in rule(es, en)]
        if collision and not modal:
            subject = re.fullmatch(r"(?:El|La) (\w+) es (\w+)[.]?",es,re.I)
            translated = re.fullmatch(r"The (\w+) is (\w+)[.]?", en,re.I)
            fact = collision[0]
            if (subject and translated and _ATTRIBUTE_FORMS.get(subject[2].lower())==translated[2].lower()
                    and fact["expected_noun"] in {"walkway","path","trail","footpath","promenade","pathway"}
                    and subject[1].lower() in _ROUTES):
                edits.append((subject.span(1),translated.span(1),fact["expected_noun"],"reference"))
        end = len(en)
        for (start,stop), (a,b), word, reason in sorted(edits,key=lambda edit:edit[1],reverse=True):
            if en[a:b].lower()==word:
                continue
            if not (0 <= a < b <= end and 0 <= start < stop <= len(es)):
                return None
            result[i]=result[i][:a]+word+result[i][b:]
            end=a
            change = dict(unit=i, span=[a,b], reason=reason, to=word,
                          source=dict(span=[offset+start,offset+stop],literal=es[start:stop]))
            change["from"]=en[a:b]
            if reason=="reference":
                change["antecedent"]=fact["original_unit"]
            changes.append(change)
    if not changes or len(set(result))!=len(result) or reference_conflicts(prior,active,source,result):
        return None
    # Nunca aceptar un cambio que introduzca otra clase de pérdida.
    def issues(values):
        return {(r.get("id"), r["kind"]) for r in compare(source,values)}
    before, after = issues(units),issues(result)
    if after-before or any(kind in {"quantity_or_unit","attribution","negation","uncertainty",
                                     "visibility_scope","specificity","adjacency","direction","deictic"}
                           for _,kind in after):
        return None
    return {"policy":RECOVERY_VERSION,"changes":changes,"units":result}


def corrected_observation(request, raw, source, units, prior, active, *, turn, preserve_literal=None):
    """El JSON nativo ya superó la gramática. Editar solo los campos text exactos."""
    if ("observation_frames" in request or "observation_action" in request
            or any(request.get("placeholders",{}).values())):
        return None
    repair = recover_evidence(source, units, prior, active)
    if preserve_literal and not (turn or prior or active):
        edits = repair["changes"] if repair else []
        literal = preserve_literal(source, repair["units"] if repair else units,
                                   {edit["unit"] for edit in edits})
        if literal:
            revised, change = literal
            repair = {"policy": RECOVERY_VERSION, "changes": [*edits, change], "units": revised}
    if not repair:
        return None
    native = json.loads(raw)
    entries = native if turn else native[0]["units"]
    if (len(entries)!=len(units) or any(entry.get("replaces") or entry.get("text")!=value
                                        for entry,value in zip(entries,units,strict=True))):
        return None
    for entry, value in zip(entries, repair["units"],strict=True):
        entry["text"]=value
    return json.dumps(native, ensure_ascii=False,separators=(",",":")), repair


def independent_ambiguity(initial, revised, evidence, source):
    """El aviso debe conservarse idéntico y quedar fuera de las unidades editadas.

    La única excepción dentro de una unidad es el nombre ya alineado en E0,
    cuyo antecedente se conserva en el recibo de sustitución.
    """
    if initial!=revised or initial.get("reason")!="AMBIGUOUS_LEXEME" or not initial.get("terms"):
        return False
    pieces = list(clauses.fragments(source))
    for edit in evidence["changes"]:
        es = pieces[edit["unit"]][2]
        for word in initial["terms"]:
            if any(_hits(re.escape(word),es)) and not (
                    edit.get("antecedent") and word.casefold()==edit["source"]["literal"].casefold()):
                return False
    return True
