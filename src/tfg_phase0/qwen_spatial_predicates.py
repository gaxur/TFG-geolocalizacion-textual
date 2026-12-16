"""Cotejo de origen, elemento que emerge y referencias de orientación en una observación."""
from functools import lru_cache
import re

from . import qwen_grounded_clauses as clauses
from .qwen_observation_frames import argument

# El castellano puede anteponer el origen. Cada grupo conserva su papel en ambas lenguas.
_SPANISH_FROM = r"de(?:l (?P<contracted>.+?)| (?P<plain>.+?))"
_ES_SOURCE_FIRST = re.compile(_SPANISH_FROM + r" (?P<verb>sale|salen|emerge|emergen) (?P<subject>.+)", re.I)
_ES_SUBJECT_FIRST = re.compile(r"(?P<subject>.+?) (?P<verb>sale|salen|emerge|emergen) " + _SPANISH_FROM, re.I)
_EN_SUBJECT_FIRST = re.compile(r"(?P<subject>.+?) (?P<verb>comes out of|come out of|emerges from|emerge from) (?P<origin>.+)", re.I)
_DIRECTIONS = {"es": {"detrás": "behind", "delante": "in_front", "al fondo": "background"},
               "en": {"behind": "behind", "in front": "in_front", "in the background": "background"}}


def _nominal(text, lang):
    parsed = argument(text, lang)
    if parsed:
        return parsed
    symbols = clauses._lex(text, lang)
    parts = clauses._nominals(symbols, lang) if symbols else None
    # El contenido explícito sigue asociado al sujeto, sin convertirlo en el origen.
    if (parts and len(parts) == 3 and parts[0].kind == parts[2].kind == "entity"
            and parts[1] == clauses._op("of") and parts[2].value == ("water", False, None, ())):
        return tuple(parts)
    return None


def _movement(text, lang):
    sentence = text.strip().removesuffix(".").removesuffix(";")
    body, separator, extra = sentence.partition(",")
    if lang == "es":
        match = _ES_SOURCE_FIRST.fullmatch(body) or _ES_SUBJECT_FIRST.fullmatch(body)
        if not match:
            return None
        origin_text = "el " + match["contracted"] if match["contracted"] else match["plain"]
        plural = match["verb"].casefold() in {"salen", "emergen"}
    else:
        match = _EN_SUBJECT_FIRST.fullmatch(body)
        if not match:
            return None
        origin_text = match["origin"]
        plural = match["verb"].casefold() in {"come out of", "emerge from"}
    subject, origin = _nominal(match["subject"], lang), _nominal(origin_text, lang)
    if not subject or not origin or subject[0].value[1] != plural:
        return None
    result = [clauses._op("emerge"), *subject, clauses._op("from"), *origin]
    if separator:
        with_word = "con " if lang == "es" else "with "
        extra = extra.strip().casefold()
        if not extra.startswith(with_word):
            return None
        for suffix, direction in _DIRECTIONS[lang].items():
            if extra.endswith(" " + suffix):
                witness = _nominal(extra[len(with_word):-(len(suffix)+1)], lang)
                if witness:
                    return tuple([*result, clauses._op("with"), *witness, clauses._op(direction)])
        return None
    return tuple(result)


@lru_cache(maxsize=2)
def _descriptors(lang):
    forms = clauses.vocabulary(lang)[0].copy()
    def register(words, key, value):
        forms[tuple(words.split())] = clauses.Symbol("attribute", (key, value))
    if lang == "es":
        for ending in ("o", "a", "os", "as"):
            register("urban" + ending, "setting", "urban")
            register("rect" + ending, "shape", "straight")
    else:
        register("urban", "setting", "urban")
        register("straight", "shape", "straight")
    for words, item in list(forms.items()):
        if item.kind == "attribute" and item.value[0] == "width":
            qualifier = "relativamente" if lang == "es" else "relatively"
            forms[(qualifier, *words)] = clauses.Symbol("attribute", ("width", "relative_" + item.value[1]))
    return forms, max(map(len, forms))


def _description(text, lang):
    words = clauses._words(text)
    forms, longest = _descriptors(lang)
    suffix = tuple("with multiple floors".split())
    floors = lang == "en" and words[-len(suffix):] == suffix
    if floors:
        words = words[:-len(suffix)]
    tokens, pos = [], 0
    while pos < len(words):
        for size in range(min(longest, len(words)-pos), 0, -1):
            item = forms.get(words[pos:pos+size])
            if item is not None:
                tokens.append(item)
                pos += size
                break
        else:
            return None
    joined = []
    for idx, token in enumerate(tokens):
        if token == clauses._op("and"):
            if not (idx and idx+1 < len(tokens) and tokens[idx-1].kind == tokens[idx+1].kind == "attribute"):
                return None
        else:
            joined.append(token)
    if floors:
        if not joined or joined[-1].kind != "noun":
            return None
        joined.insert(-1, clauses.Symbol("attribute", ("construction", "multi_storey")))
    values = clauses._nominals(joined, lang)
    if not values or len(values) != 1 or values[0].kind != "entity":
        return None
    entity, = values
    if floors and entity.value[0] != "building":
        return None
    return entity


def _setting(text, lang):
    sentence = text.strip().removesuffix(".").removesuffix(";")
    if lang == "es":
        match = re.fullmatch(r"(?:estoy|me encuentro) en (.+?), (?:con (.+?) a ambos lados|(rodeada|rodeado) de (.+))", sentence, re.I)
        if not match:
            return None
        location, sided, agreement, surrounded = match.groups()
        prep = "en"
    else:
        match = re.fullmatch(r"I am (in|on) (.+?)(?:,? with (.+?) on both sides|, surrounded by (.+))", sentence, re.I)
        if not match:
            return None
        prep, location, sided, surrounded = match.groups()
    site, companion = _description(location, lang), _description(sided or surrounded, lang)
    if not site or not companion:
        return None
    # Una construcción paralela nunca transforma «sobre el edificio» en «en el edificio».
    if prep.casefold() == "on" and site.value[0] not in {"street", "road", "avenue"}:
        return None
    if surrounded and site.value[0] not in {"street", "road", "avenue", "square"}:
        return None
    return (clauses._op("observer_location"), clauses._op("in_setting"), site,
            clauses._op("both_sides" if sided else "surrounded_by"), companion)


def structure(text, lang):
    return _movement(text, lang) or _setting(text, lang)
