"""Cotejo por fragmento de la proyección en_cartographic de desarrollo.

La detección parcial solo produce diagnósticos. La aceptación sigue requiriendo
el comparador completo, la revisión de antecedentes y el presupuesto CLIP.
"""
from collections import Counter
import re

from . import qwen_grounded_clauses as clauses
from . import qwen_observation_frames as frames

VERSION = "qwen-literal-preservation-dev-v7"

# Correspondencias léxicas, sin frases de escena ni correcciones por expediente.
# Las formas ambiguas solo se activan en el sentido indicado por su construcción.
_TERMS = (
    (r"junto (?:a|al)", r"next to|beside|adjacent to|alongside|right by", "next to", "adjacency"),
    (r"a mi izquierda", r"(?:on|to|at) my left|(?:on|to) the left of me", "to my left", "deictic"),
    (r"a mi derecha", r"(?:on|to|at) my right|(?:on|to) the right of me", "to my right", "deictic"),
    (r"de enfrente(?! (?:de |del ))", r"in front of me|opposite me|across from me",
     "in front of me", "deictic"),
    (r"plátanos de sombra", r"(?:london )?plane trees", "plane trees", "specificity"),
    (r"plátano de sombra", r"(?:london )?plane tree", "plane tree", "specificity"),
    (r"revoco", r"rendered|render(?:ing)?|plaster(?:ed)?|stucco", "rendered", "finish"),
    (r"carril(?:es)?", r"lanes?", "lane", "referent"),
    (r"adoquinad[oa]s?", r"cobbled|cobblestone(?:s|d)?|paving stones", "cobbled", "material"),
    (r"abollad[oa]s?", r"dented|indented", "dented", "condition"),
    (r"baja(?:n)? desde", r"descend(?:s)?|go(?:es)? (?:down|downhill)|slopes? down",
     "descend from (verbo de movimiento)", "motion"),
    (r"veo", r"i (?:can )?see|i observe", "I see", "visibility"),
    (r"se ven?", r"(?:is|are|may be|might be) visible|can be seen", "visible", "visibility"),
    (r"no distingo bien", r"i (?:cannot|can't|do not|don't) (?:clearly |easily )?(?:distinguish|discern|make out|see)",
     "I cannot clearly distinguish (conserva también cada modificador del referente)", "perception"),
    (r"distingo", r"i (?:only )?(?:can )?(?:distinguish|discern|make out)", "I distinguish", "visibility"),
)
_MEASURES = {
    "es": r"(?P<floor>plantas?|pisos?|alturas?)|(?P<m>metros?|m)|(?P<km>kilómetros?|km)",
    "en": r"(?P<floor>floors?|storeys?|stories|story)|(?P<m>met(?:er|re)s?|m)|(?P<km>kilomet(?:re|er)s?|km)",
}
_UNCERTAIN = {
    "es": r"quizás?|tal vez|parece[n]?|creo|puede que|no (?:lo )?sé si",
    "en": r"perhaps|maybe|seems?|appears?|might|may|i (?:think|believe)|i (?:do not|don't) know (?:if|whether)",
}
_NEGATIONS = {"es": r"no|sin", "en": r"no|not|cannot|can't|don't|without|neither"}
_SIDES = {"es": r"izquierda|derecha", "en": r"left|right"}


def _hits(pattern, text):
    return re.finditer(r"(?<!\w)(?:" + pattern + r")(?!\w)", text, re.I)


_NUMERALS = {
    "es": "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciséis diecisiete dieciocho diecinueve veinte".split(),
    "en": "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(),
}


def _counts(text, lang):
    numbers = clauses.lexicon.v4.baseline.grammar.NUMBERS[lang]
    # Un artículo indefinido por sí solo no es un recuento explícito.
    numbers = {**numbers, **{word: str(n) for n, word in enumerate(_NUMERALS[lang])}}
    numbers.update({"treinta":"30","cuarenta":"40","cincuenta":"50","cien":"100"} if lang == "es"
                   else {"thirty":"30","forty":"40","fifty":"50","one hundred":"100"})
    words = sorted(numbers, key=len, reverse=True)
    pattern = r"\d+(?:[.,]\d+)?|" + "|".join(map(re.escape, words))
    for hit in _hits(pattern, text):
        unit = re.match(r"(?:\s*[-–]?\s*)(?:" + _MEASURES[lang] + r")\b", text[hit.end():], re.I)
        if not unit and hit[0].lower() in {"un", "una", "a", "an"}:
            continue
        if lang == "en" and hit[0].lower() == "one":
            # "One of" aporta un recuento partitivo. El lado adverbial
            # y el sujeto impersonal de percepción no son numerales.
            tail = text[hit.end():]
            if re.match(r"\s+(?:side|end)\b", tail, re.I):
                continue
            if (re.search(r"\b(?:which|where|there|here)\s+$", text[:hit.start()], re.I)
                    and re.match(r"\s+(?:can|could|may)\s+(?:see|observe|view|look|watch|distinguish)\b", tail, re.I)):
                continue
        yield hit, numbers.get(hit[0].lower(), hit[0].replace(",", ".")), unit.lastgroup if unit else "count"


def _quantities(text, lang):
    for _, number, unit in _counts(text, lang):
        yield number, unit


def _count_owners(text, lang):
    """Pequeños grupos nominales inequívocos, sin atravesar otra proposición."""
    lexicon = clauses.vocabulary(lang)[0]
    for hit, number, unit in _counts(text, lang):
        if unit != "count":
            continue
        tail = text[hit.end():]
        if re.match(r"\s+(?:plátanos? de sombra|(?:london )?plane trees?)\b", tail, re.I):
            yield number, "tree"
            continue
        for word in re.findall(r"\w+", re.split(r"[,.:;!?]", tail, 1)[0].lower())[:4]:
            symbol = lexicon.get((word,))
            if symbol and symbol.kind == "noun":
                yield number, symbol.value[0]
                break
            if not symbol or symbol.kind != "attribute":
                yield number, None
                break
        else:
            yield number, None


def _count_hints(text):
    for hit, number, unit in _counts(text, "es"):
        # Mantener el número junto al nombre de especie, si lo hay.
        if unit == "count":
            for (start, end), _, _, term, kind in _spans(text):
                if kind == "specificity" and start == hit.end() + 1 and text[hit.end():start] == " ":
                    yield (hit.start(), end), text[hit.start():end], None, number + " " + term, "numeral"
                    break
            else:
                yield hit.span(), hit[0], None, number, "numeral"
        else:
            yield hit.span(), hit[0], None, number, "numeral"


def _spans(es):
    for pattern, english, term, kind in _TERMS:
        for m in _hits(pattern, es):
            if kind == "visibility" and re.search(r"\b(?:no|ni)(?:\s+\w+){0,2}\s+$", es[:m.start()], re.I):
                continue
            yield m.span(), m[0], english, term, kind


_QUALIFIERS = {"width", "size", "shape", "construction", "count", "quantity", "direction"}


def _modifier_spans(es):
    # La misma tabla de equivalencias bilingües alimenta el aviso y el cotejo.
    for role, _, spanish, english in clauses.PROPERTIES:
        if role not in _QUALIFIERS:
            continue
        for match in _hits(spanish, es):
            yield match.span(), match[0], english, english.split("|")[0], role


def notes(source):
    """Pistas con offsets, sin traducción completa ni atribuciones tomadas de la pregunta."""
    records = []
    for i, (start, _, es) in enumerate(clauses.fragments(source), 1):
        for (a, b), word, _, term, kind in (*_count_hints(es), *_spans(es), *_modifier_spans(es)):
            records.append({"id": i, "span": [start+a, start+b], "literal": word, "meaning": term, "role": kind})
    return sorted(records, key=lambda row: row["span"])


def reinforce(prompt, source):
    hints = notes(source)
    if not hints:
        return prompt
    import json
    # Una sola traducción. Las notas no sustituyen ningún carácter de la fuente.
    fixed = [{"fragmento": h["id"], "literal": h["literal"], "inglés": h["meaning"]}
             for h in hints if h["role"] in {"specificity", "finish", "width", "shape", "size", "deictic", "numeral", "adjacency"}]
    glossary = ""
    if fixed:
        glossary = ("\nTerminología obligatoria para esta traducción. Incluye la expresión inglesa indicada "
                    "en su propio fragmento incluso si ya aparece antes. Un acabado se aplica a una "
                    "superficie y no describe su composición estructural.\n"
                    + json.dumps(fixed, ensure_ascii=False, separators=(",", ":")))
    other = [h for h in hints if h["role"] not in {"specificity", "finish", "width", "shape", "size", "deictic", "numeral", "adjacency"}]
    return (prompt + "\nConserva el sujeto, número, posición, perspectiva, negación y grado de certeza. "
            "No conviertas una acción en un adjetivo ni una percepción en una existencia. "
            "No copies datos de la pregunta. Devuelve únicamente el JSON solicitado."
            + ("\n" + json.dumps(other, ensure_ascii=False, separators=(",", ":")) if other else "")
            + glossary)


def _features(text, lang):
    # Reconocer rasgos en fragmentos de cobertura parcial sin inventar su sujeto.
    lexicon, longest = clauses.vocabulary(lang)
    words = clauses._words(text)
    result = Counter()
    i = 0
    while i < len(words):
        for size in range(min(len(words)-i, longest), 0, -1):
            symbol = lexicon.get(tuple(words[i:i+size]))
            if symbol is not None:
                if symbol.kind == "attribute" and symbol.value[0] in {"color", "material", *_QUALIFIERS}:
                    result[symbol.value] += 1
                i += size
                break
        else:
            i += 1
    return result


def _relations(text, lang):
    """Recupera operadores espaciales incluso sin análisis completo de un sustantivo."""
    index = 1 if lang == "es" else 2
    if lang == "es":
        text = re.sub(r"\bal\b", "a el", text, flags=re.I)
        text = re.sub(r"\bdel\b", "de el", text, flags=re.I)
        text = re.sub(r"\benfrente\b(?! de)", "delante de mí", text, flags=re.I)
    elif lang == "en":
        text = re.sub(r"\bin front(?=[.!?]?$)", "in front of me", text, flags=re.I)
        text = re.sub(r"^in front,? (?=there (?:is|are)\b)", "In front of me ", text, flags=re.I)
    operators = {"ahead", "behind", "beside", "in_front_of", "between", "under", "above", "through"}
    matches = [(m.start(), -m.end(), row[0]) for row in clauses.OPERATORS if row[0] in operators
               for m in _hits(row[index], text)]
    cursor = 0
    for start, end, relation in sorted(matches):
        if start >= cursor:
            yield relation
            cursor = -end


def _owners(text, lang):
    """Coteja coordinaciones simples si cada miembro tiene un único núcleo."""
    owners = {}
    chunks = re.split(r"\s+" + ("y" if lang == "es" else "and") + r"\s+", text, flags=re.I)
    lexicon = clauses.vocabulary(lang)[0]
    for chunk in chunks:
        nuclei = [item.value for word in clauses._words(chunk)
                  if (item := lexicon.get((word,))) and item.kind == "noun"]
        if len(nuclei) != 1 or nuclei[0] in owners:
            return {}
        owners[nuclei[0]] = _features(chunk, lang)
    return owners


def compare(source, units, *, protected=()):
    """No devuelve un aprobado. Un resultado vacío solo significa que no detectó un fallo."""
    es = [text for _, _, text in clauses.fragments(source)]
    en = [text for unit in units for _, _, text in clauses.fragments(unit)]
    findings = []
    if len(es) != len(en):
        findings.append({"kind": "unit_count", "source": len(es), "target": len(en)})
    for name in protected:
        if not name or name not in source or source.count(name) != " ".join(units).count(name):
            findings.append({"kind": "proper_name", "source": name})
    if len(es) != len(en) and tuple(_quantities(source, "es")) != tuple(_quantities(" ".join(units), "en")):
        findings.append({"kind":"quantity_or_unit", "detail":"recuento global sin alinear"})
    for i, (left, right) in enumerate(zip(es, en), 1):
        def flag(kind, evidence):
            findings.append({"id": i, "kind": kind, "source": left, "target": right, "detail": evidence})

        if tuple(_quantities(left, "es")) != tuple(_quantities(right, "en")):
            flag("quantity_or_unit", "cantidad, orden o unidad")
        elif any(a and b and a != b for (_, a), (_, b) in zip(
                _count_owners(left, "es"), _count_owners(right, "en"))):
            flag("attribution", "cantidad aplicada a otra entidad")
        for patterns, label in ((_NEGATIONS, "negation"), (_UNCERTAIN, "uncertainty")):
            if any(_hits(patterns["es"], left)) != any(_hits(patterns["en"], right)):
                flag(label, "modalidad no alineada")
        limited_view = any(_hits(r"no (?:(?:lo|la|los|las) )?(?:(?:puedo|puede) )?"
                                 r"(?:veo|ver|distingo|distinguir|se ve|se ven)(?:lo|la|los|las)?", left))
        if limited_view:
            visual_limit = any(_hits(r"(?:cannot|can't|do not|don't|could not|couldn't|not) "
                                     r"(?:(?:clearly|easily) )?(?:see|seen|visible|distinguish|discern|make out|view)"
                                     r"|(?:not|cannot|can't) be seen", right))
            # «No distingo si …» conserva una duda, a diferencia de «no hay …».
            indirect = any(_hits(r"no (?:puedo )?(?:distinguir|distingo|ver|veo) (?:de )?"
                                 r"(?:si|qué|cuál|cuánt[ao]s?|cómo|dónde)", left))
            unresolved = any(_hits(r"(?:cannot|can't|do not|don't) (?:tell|determine) "
                                   r"(?:whether|if|what|which|how|where)", right))
            if not visual_limit and not (indirect and unresolved):
                flag("visibility_scope", "la limitación de visión no prueba ausencia")
        a, b = frames.structure(left, "es"), frames.structure(right, "en")
        if a and b:
            if a != b:
                flag("binding", "estructura proposicional")
        else:
            a, b = clauses.parse(left, "es"), clauses.parse(right, "en")
            if a and b and a != b:
                flag("binding", "atributo, referente o relación")
        sides = [[m[0].lower() in {"izquierda", "left"} for m in _hits(_SIDES[lang], s)]
                 for lang, s in (("es", left), ("en", right))]
        if sides[0] != sides[1]:
            flag("direction", "lateralidad")
        if tuple(_relations(left, "es")) != tuple(_relations(right, "en")):
            flag("binding", "relación espacial")
        owners_es, owners_en = _owners(left, "es"), _owners(right, "en")
        if (len(owners_es) > 1 and owners_es.keys() == owners_en.keys() and owners_es != owners_en
                and _features(left, "es") == _features(right, "en")):
            flag("attribution", "propiedad vinculada a otro núcleo")
        if _features(left, "es") != _features(right, "en"):
            flag("attribute_review", "atributo sin correspondencia léxica demostrada")
        for _, word, english, _, kind in _spans(left):
            if not any(_hits(english, right)):
                flag(kind, word)
            if kind == "finish" and any(_hits(r"(?:made|built|constructed|composed) (?:out )?of (?:render|plaster|stucco)", right)):
                flag("finish_as_structure", word)
            if kind == "motion" and any(_hits(r"low|short", right)) and not any(
                    _hits(r"baj[oa]s?|cort[oa]s?", re.sub(re.escape(word), "", left, count=1))):
                flag("extra_height", word)
    return findings


def audit_update(previous, current, source, *, protected=()):
    """Solo anexado. Una rectificación requiere el flujo explícito de sustituciones."""
    previous, current = tuple(previous), tuple(current)
    if current[:len(previous)] != previous:
        return [{"kind": "prefix_changed"}]
    appended = current[len(previous):]
    if re.fullmatch(r"(?:no (?:lo )?sé|no puedo (?:verlo|verla|confirmarlo|comprobarlo)|"
                    r"no distingo ese detalle)[.!]?", source.strip(), re.I):
        return [{"kind": "uncertainty_added_fact"}] if appended else []
    if len(set(current)) != len(current):
        return [{"kind": "duplicate_unit"}]
    return compare(source, appended, protected=protected)


def annotate(observed, source, units):
    """Diagnóstico adicional sin transformar un aviso o una contradicción en admisión."""
    issues = compare(source, units)
    if not issues:
        return observed
    # Los indicios léxicos incompletos no bastan para afirmar una contradicción.
    if observed["decision"] == "terminal":
        return {**observed, "literal_review": issues}
    if observed["decision"] not in {"admit", "continue_with_warning"}:
        return observed
    return {"decision": "terminal", "reason": "UNVERIFIED", "category": "lack_of_coverage",
            "policy": VERSION, "previous": observed, "literal_review": issues}
