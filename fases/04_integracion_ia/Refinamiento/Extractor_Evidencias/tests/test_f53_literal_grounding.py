import json

import pytest

from src.tfg_phase0.f53_literal_grounding import ground_compact_subject_quotes


def native(quote, anchor, **fields):
    return {"e": [{"t": "street", "q": quote}],
            "r": [{"p": "intersects", "s": 1, "o": [0], "q": anchor}], **fields}


def ground(document, *blocks):
    text = "\n".join(blocks)
    turns = []
    start = 0
    for turn, block in enumerate(blocks):
        turns.append({"start": start, "end": start + len(block), "turn": turn})
        start += len(block) + 1
    raw = json.dumps(document, ensure_ascii=False)
    updated, receipts = ground_compact_subject_quotes(raw, text, turns)
    return raw, updated, receipts, text


@pytest.mark.parametrize(("compact", "literal"), [
    ("calles estrechas", "Las calles son estrechas"),
    ("calle estrecha", "Una calle es estrecha"),
    ("puente elevado", "El puente está elevado"),
    ("pasos cubiertos", "Unos pasos están cubiertos"),
])
def test_recovers_exact_span_without_altering_relation(compact, literal):
    anchor = f"{literal} y llega al mercado"
    doc = native(compact, anchor)
    raw, updated, receipts, text = ground(doc, "Otro turno.", f"Primer dato. {anchor}.")
    receipt, = receipts
    span = receipt["span"]
    assert text[span["start"]:span["end"]] == receipt["text"] == literal
    assert receipt["turn"] == 1 and receipt["generated_text"] == compact
    assert receipt["entity_id"] == "e1" and receipt["anchor_relation_id"] == "r1"
    assert json.loads(raw) == doc and json.loads(updated)["r"] == doc["r"]
    assert json.loads(updated)["e"] == [{"t": "street", "q": literal}]


@pytest.mark.parametrize(("quote", "anchor", "rest"), [
    ("calles estrechas", "Las calles estrechas llegan al mercado", ""),
    ("calle estrecha", "Las calles son estrechas y llegan al mercado", ""),
    ("calles angostas", "Las calles son estrechas y llegan al mercado", ""),
    ("calles estrechas", "Las calles no son estrechas y llegan al mercado", ""),
    ("calles estrechas", "Las calles son estrechas y quizá llegan al mercado", ""),
    ("calles estrechas", "Las calles son estrechas y llegan al mercado", " Las calles son anchas."),
    ("calles estrechas", "Las calles son estrechas y llegan al mercado", " Las calles no son estrechas."),
    ("calles estrechas", "Las calles son estrechas y llegan al mercado", " Las calles son estrechas y llegan al mercado."),
    ("calles estrechas", "Las calles son estrechas", "?"),
    ("calles estrechas", "Las calles son estrechas", " y quizá me equivoco."),
])
def test_keeps_literal_or_leaves_unresolved(quote, anchor, rest):
    raw, updated, receipts, _ = ground(native(quote, anchor), anchor + rest)
    assert raw == updated and not receipts


@pytest.mark.parametrize("reason", ["ambiguous_reference", "unanchored", "duplicate", "negation", "interpretation"])
def test_does_not_choose_an_entity_without_an_independent_anchor(reason):
    anchor = "Los puentes son altos y llegan al mercado"
    document = native("puentes altos", anchor)
    if reason == "ambiguous_reference":
        document["a"] = [{"k": reason, "e": [1], "q": anchor}]
    elif reason == "unanchored":
        document["r"][0]["q"] = "Una cita que no está en el testimonio"
    elif reason == "duplicate":
        document["e"].append(document["e"][0].copy())
    elif reason == "negation":
        document["n"] = [{"t": "e", "i": 1, "q": anchor}]
    else:
        document["r"][0]["u"] = True
    raw, updated, receipts, _ = ground(document, anchor)
    assert raw == updated and not receipts
