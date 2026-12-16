"""Contraste retrospectivo de referentes entre turnos literales de desarrollo.

La cobertura léxica parcial emite indicios. Nunca amplía un permiso ni sustituye
el dictamen de fidelidad. Un sinónimo fuera del vocabulario puede ser válido.
"""
from collections import defaultdict
import re

from src.tfg_phase0 import qwen_grounded_clauses as clauses
from src.tfg_phase0.qwen_literal_preservation import audit_update


def _nouns(text, language):
    lexicon, longest = clauses.vocabulary(language)
    words = clauses._words(text)
    result = set()
    index = 0
    while index < len(words):
        for size in range(min(len(words)-index, longest), 0, -1):
            symbol = lexicon.get(tuple(words[index:index + size]))
            if symbol is not None and symbol.kind == "noun":
                result.add(symbol.value)
                index += size
                break
        else:
            index += 1
    return result


def _simple_form(symbols):
    """Solo cambia el orden de un locativo con un lugar de inserción único."""
    if not symbols:
        return None

    def op(item, kind):
        return item.kind == "operator" and item.value == (kind,)

    if len(symbols) in (6, 7) and symbols[0].kind == "operator" and symbols[0].value in {
            ("behind",), ("beside",), ("in_front_of",)} and symbols[1].kind == "entity":
        tail = symbols[2:]
        if len(tail) == 5 and tail[0].kind == "comma":
            tail = tail[1:]
        if (len(tail) == 4 and op(tail[0], "observe") and tail[1].kind == "entity"
                and op(tail[2], "with") and tail[3].kind == "entity"):
            return (*symbols[:2], *tail)
    if (len(symbols) == 3 and op(symbols[0], "ahead") and op(symbols[1], "exists")
            and symbols[2].kind == "entity"):
        return symbols[1], symbols[2], symbols[0]
    return tuple(symbols)


def local_equivalence(issue):
    """Explica avisos sintácticos. Nunca sustituye un veredicto ni cambia el texto."""
    kind = issue["kind"]
    if kind not in {"binding", "attribute_review"}:
        return False
    source = clauses.parse(issue["source"], "es")
    if not source:
        return False
    target = issue["target"]
    if kind == "attribute_review":
        target, changes = re.subn(r"\b(is|are) made of wood(?=[.!]?$)", r"\1 wooden", target, flags=re.I)
        if changes != 1 or len(source) != 3 or source[-1].value != ("material", "wood"):
            return False
    else:
        if issue["detail"] != "atributo, referente o relación":
            return False
    return _simple_form(source) == _simple_form(clauses.parse(target, "en"))


def compare_prefixes(rows):
    """Recibe el literal de cada turno y el prefijo inglés que realmente llegó a CT2L."""
    previous = ()
    coverage = defaultdict(list)
    result = []
    for index, row in enumerate(rows):
        if row["round"] != index or not isinstance(row["original"], str):
            raise ValueError("Se requiere la secuencia literal desde E0 sin saltos")
        prefix = row["prefix"]
        if not isinstance(prefix, (tuple, list)) or not all(isinstance(s, str) and s.strip() for s in prefix):
            raise ValueError("El prefijo debe conservar unidades inglesas completas")
        current = tuple(prefix)
        issues = audit_update(previous, current, row["original"], protected=row.get("protected", ()))
        if current[:len(previous)] != previous:
            raise ValueError("Se necesita cotejar la rectificación del prefijo antes de continuar")
        added = current[len(previous):]
        anchors = []
        if added:
            left = _nouns(row["original"], "es")
            right = _nouns(" ".join(added), "en")
            for key in sorted(left):
                matched = key in right
                history = coverage[key]
                if not matched or any(matched != before for _, before in history):
                    anchors.append({"concept": key[0], "plural": key[1],
                                    "matched": matched, "prior": [i for i, _ in history],
                                    "kind": "coverage_changed" if history and
                                    history[-1][1] != matched else "check_reference"})
                history.append((index, matched))
        result.append({"round":index, "added":list(added), "literal_issues":issues, "equivalent_issue_indices": [
            i for i, issue in enumerate(issues) if local_equivalence(issue)], "references":anchors})
        previous = current
    return result
