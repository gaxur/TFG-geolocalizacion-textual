"""Anclaje conservador de menciones compactas ligadas a una cita del sujeto."""

from collections import Counter
import json
import re


WORD = r"[^\W\d_]+"
ARTICLES = {"es|está": "el|la|un|una", "son|están": "los|las|unos|unas"}
QUALIFIERS = re.compile(
    r"\b(?:no|ni|tampoco|quizás?|posiblemente|probablemente|parecen?|podrían?|"
    r"tal vez|a lo mejor|puede[n]?|pero|aunque|sino)\b",
    re.IGNORECASE,
)


def ground_compact_subject_quotes(raw_output, text, turns):
    """Recupera citas de entidad con los mismos tokens y un ancla literal independiente.

    El llamador aplica este paso a un JSON nativo ya validado. La salida se
    vuelve a validar por el contrato ordinario antes de consumirla.
    """
    document = json.loads(raw_output)
    quotes = Counter(entity["q"].casefold() for entity in document["e"])
    negated = {(row["t"], row["i"]) for row in document.get("n", ())}
    receipts = []
    for index, entity in enumerate(document["e"], 1):
        quote = entity["q"]
        if (quote in text or quotes[quote.casefold()] != 1 or entity.get("n")
                or entity.get("a") or entity.get("u") or ("e", index) in negated):
            continue
        pair = re.fullmatch(rf"({WORD}) ({WORD})", quote)
        if pair is None:
            continue
        if any(index in row.get("e", ()) for row in document.get("a", ())):
            continue
        noun, modifier = map(re.escape, pair.groups())
        # Un segundo enunciado copulativo sobre el mismo sustantivo impide
        # resolver el referente, incluso si cambia el atributo o la polaridad.
        mentions = re.findall(rf"\b{noun}\b(?:\s+{WORD}){{0,3}}?\s+(?:es|está|son|están)\b",
                              text, re.IGNORECASE)
        if len(mentions) != 1:
            continue
        patterns = [rf"(?:{article}) +{noun} +(?:{verb}) +{modifier}"
                    for verb, article in ARTICLES.items()]
        clause = re.compile(rf"(?:{'|'.join(patterns)})(?=$|[.!?]| +y +)", re.IGNORECASE)
        candidates = {}
        for relation_id, relation in enumerate(document["r"], 1):
            anchor = relation["q"]
            if (relation["s"] != index or relation.get("u") or relation["p"] == "unknown"
                    or text.count(anchor) != 1 or ("r", relation_id) in negated):
                continue
            start = text.index(anchor)
            end = start + len(anchor)
            turn = next((row for row in turns if row["start"] <= start < end <= row["end"]), None)
            if turn is None:
                continue
            prefix = text[turn["start"]:start].rstrip()
            if prefix and prefix[-1] not in ".!?":
                continue
            sentence, *boundary = re.split(r"([.!?\n])", text[start:turn["end"]], maxsplit=1)
            match = clause.match(sentence)
            if (match is None or (boundary and boundary[0] == "?") or QUALIFIERS.search(sentence)
                    or end < start + match.end() or QUALIFIERS.search(anchor)):
                continue
            literal = match[0]
            if text.count(literal) != 1:
                continue
            candidates[(start, start + match.end(), turn["turn"])] = (literal, relation_id)
        if len(candidates) != 1:
            continue
        (start, end, turn), (literal, relation_id) = next(iter(candidates.items()))
        entity["q"] = literal
        receipts.append({"entity_id": f"e{index}", "anchor_relation_id": f"r{relation_id}", "turn": turn,
                         "span": {"start": start, "end": end}, "text": literal, "generated_text": quote})
    return (json.dumps(document, ensure_ascii=False), receipts) if receipts else (raw_output, receipts)
